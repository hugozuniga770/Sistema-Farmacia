"""Servicios de las cuentas: leen lo necesario, preguntan a las reglas y guardan."""
import secrets

from django.contrib.auth import authenticate
from django.core.cache import cache
from django.db import transaction

from comun import tiempo
from comun.rechazos import NoExiste, Rechazo

from . import reglas
from .models import CodigoTemporal, IntentoFallido, Registro, Usuario


def registrar(usuario, accion, detalle=""):
    """Anota una acción en la auditoría. Nunca hace fallar la operación principal."""
    try:
        Registro.objects.create(usuario=usuario if getattr(usuario, "pk", None) else None, accion=accion, detalle=str(detalle)[:4000])
    except Exception:  # noqa: BLE001 — la auditoría no puede tumbar una venta
        pass


def autenticar(request, nombre_usuario, contrasena, ip=None, ahora=None):
    ahora = ahora or tiempo.ahora()
    nombre_usuario = (nombre_usuario or "").strip()
    recientes = IntentoFallido.objects.filter(usuario__iexact=nombre_usuario, momento__gte=ahora - reglas.BLOQUEO).count()
    reglas.verificar_no_bloqueado(recientes)
    usuario = authenticate(request, username=nombre_usuario, password=contrasena)
    if usuario is None:
        IntentoFallido.objects.create(usuario=nombre_usuario[:150], ip=ip)
    reglas.verificar_credenciales(usuario)
    IntentoFallido.objects.filter(usuario__iexact=nombre_usuario).delete()
    registrar(usuario, "entrar")
    return usuario


ROLES_QUE_AUTORIZAN = (Usuario.Rol.ADMINISTRADOR, Usuario.Rol.DUENO)


def _clave_de_intentos(solicitante):
    return f"autorizar:{getattr(solicitante, 'pk', None) or 'anonimo'}"


def _anotar_fallo(solicitante):
    # Va en la caché y no en la base: la operación que pedía permiso se deshace entera al fallar, y el conteo no tiene que deshacerse.
    clave = _clave_de_intentos(solicitante)
    cache.add(clave, 0, timeout=int(reglas.BLOQUEO.total_seconds()))
    try:
        cache.incr(clave)
    except ValueError:
        cache.set(clave, 1, timeout=int(reglas.BLOQUEO.total_seconds()))


def autorizar(clave, solicitante=None, para="", ahora=None):
    """Devuelve el administrador o dueño que autoriza (anular, devolver, descuentos y precios de un cajero).

    La clave puede ser su PIN de 4 cifras o un código temporal de 6 (D-23). El código se gasta al usarlo, pero solo si la
    operación termina bien: corre dentro de la transacción de quien lo llama. Tras 5 fallos seguidos se bloquea 15 minutos.
    """
    ahora = ahora or tiempo.ahora()
    clave = str(clave or "").strip()
    reglas.verificar_no_bloqueado_para_autorizar(cache.get(_clave_de_intentos(solicitante), 0))
    if reglas.es_codigo_temporal(clave):
        codigo = (CodigoTemporal.objects.select_for_update().select_related("admin")
                  .filter(codigo=clave, usado_en__isnull=True, anulado=False, vence__gt=ahora,
                          admin__is_active=True, admin__rol__in=ROLES_QUE_AUTORIZAN).first())
        if codigo:
            codigo.usado_en, codigo.uso = ahora, (para or "")[:200]
            codigo.usado_por = solicitante if getattr(solicitante, "pk", None) else None
            codigo.save(update_fields=["usado_en", "usado_por", "uso"])
            cache.delete(_clave_de_intentos(solicitante))
            registrar(solicitante, "usar_codigo", f"de {codigo.admin.username}{': ' + para if para else ''}")
            return codigo.admin
    elif clave:
        for admin in Usuario.objects.filter(rol__in=ROLES_QUE_AUTORIZAN, is_active=True).exclude(pin=""):
            if admin.pin_correcto(clave):
                cache.delete(_clave_de_intentos(solicitante))
                return admin
    _anotar_fallo(solicitante)
    raise Rechazo(reglas.CLAVE_INCORRECTA)


def autorizar_con_pin(pin, solicitante=None):
    """Solo el PIN de un administrador o dueño, sin código temporal: copias de seguridad, reemplazar y borrar datos."""
    reglas.verificar_no_bloqueado_para_autorizar(cache.get(_clave_de_intentos(solicitante), 0))
    for admin in Usuario.objects.filter(rol__in=ROLES_QUE_AUTORIZAN, is_active=True).exclude(pin=""):
        if admin.pin_correcto(pin):
            cache.delete(_clave_de_intentos(solicitante))
            return admin
    _anotar_fallo(solicitante)
    raise Rechazo(reglas.PIN_INCORRECTO)


def _nuevo_codigo(admin, ahora):
    vigentes = set(CodigoTemporal.objects.filter(usado_en__isnull=True, anulado=False, vence__gt=ahora).values_list("codigo", flat=True))
    while True:
        codigo = f"{secrets.randbelow(1_000_000):06d}"
        if codigo not in vigentes:
            break
    return CodigoTemporal.objects.create(admin=admin, codigo=codigo, creado=ahora, vence=reglas.fin_del_dia(tiempo.a_hora_local(ahora)))


@transaction.atomic
def codigo_vigente(admin, ahora=None):
    """El código que el administrador ve en su teléfono. Si el anterior ya se usó o venció, sale uno nuevo."""
    reglas.verificar_puede_autorizar(admin)
    ahora = ahora or tiempo.ahora()
    Usuario.objects.select_for_update().filter(pk=admin.pk).first()  # dos pestañas abiertas no crean dos códigos
    actual = CodigoTemporal.objects.filter(admin=admin, usado_en__isnull=True, anulado=False, vence__gt=ahora).first()
    return actual or _nuevo_codigo(admin, ahora)


@transaction.atomic
def cambiar_codigo(admin, ahora=None):
    """Anula el código que no se usó y da otro (si se lo mandó a quien no debía)."""
    reglas.verificar_puede_autorizar(admin)
    ahora = ahora or tiempo.ahora()
    CodigoTemporal.objects.filter(admin=admin, usado_en__isnull=True, anulado=False).update(anulado=True)
    registrar(admin, "cambiar_codigo")
    return _nuevo_codigo(admin, ahora)


def usos_de_codigos(admin, limite=5):
    return CodigoTemporal.objects.filter(admin=admin, usado_en__isnull=False).select_related("usado_por").order_by("-usado_en")[:limite]


@transaction.atomic
def crear_cuenta(administrador, nombre_usuario, nombre, rol, contrasena, pin=""):
    if rol not in Usuario.Rol.values:
        raise Rechazo("Rol no válido.")
    reglas.verificar_puede_gestionar(administrador, rol)
    nombre_usuario = (nombre_usuario or "").strip()
    reglas.verificar_nombre_de_usuario(nombre_usuario, Usuario.objects.filter(username__iexact=nombre_usuario).exists())
    cuenta = Usuario(username=nombre_usuario, nombre=(nombre or nombre_usuario).strip(), rol=rol)
    reglas.verificar_contrasena(contrasena, cuenta)
    cuenta.set_password(contrasena)
    if pin:
        reglas.verificar_pin_formato(pin)
        cuenta.poner_pin(pin)
    cuenta.is_staff = cuenta.is_superuser = rol == Usuario.Rol.DUENO  # el panel técnico de Django, solo el dueño
    cuenta.save()
    registrar(administrador, "crear_usuario", f"{cuenta.username} ({cuenta.rol})")
    return cuenta


def _ultimo_dueno_activo(cuenta):
    return cuenta.es_dueno and Usuario.objects.filter(rol=Usuario.Rol.DUENO, is_active=True).exclude(pk=cuenta.pk).count() == 0


@transaction.atomic
def cambiar_estado(administrador, cuenta_id, activo):
    cuenta = Usuario.objects.filter(pk=cuenta_id).first()
    if not cuenta:
        raise NoExiste("La cuenta no existe.")
    reglas.verificar_puede_gestionar(administrador, cuenta.rol)
    if not activo:
        reglas.verificar_no_se_quita_el_ultimo_dueno(_ultimo_dueno_activo(cuenta))
    cuenta.is_active = activo
    cuenta.save(update_fields=["is_active"])
    registrar(administrador, "activar_usuario" if activo else "desactivar_usuario", cuenta.username)
    return cuenta


@transaction.atomic
def cambiar_clave(administrador, cuenta_id, contrasena=None, pin=None):
    """El administrador cambia la contraseña o el PIN de cualquiera; cada uno puede cambiar los suyos."""
    cuenta = Usuario.objects.filter(pk=cuenta_id).first()
    if not cuenta:
        raise NoExiste("La cuenta no existe.")
    if cuenta.pk != administrador.pk:
        reglas.verificar_puede_gestionar(administrador, cuenta.rol)
    if contrasena:
        reglas.verificar_contrasena(contrasena, cuenta)
        cuenta.set_password(contrasena)
    if pin:
        reglas.verificar_pin_formato(pin)
        cuenta.poner_pin(pin)
    cuenta.save()
    registrar(administrador, "cambiar_clave", f"{cuenta.username}{' contraseña' if contrasena else ''}{' PIN' if pin else ''}")
    return cuenta


@transaction.atomic
def cambiar_rol(dueno, cuenta_id, rol):
    """Solo el dueño cambia perfiles (cajero, administrador, dueño)."""
    reglas.verificar_es_dueno(dueno)
    if rol not in Usuario.Rol.values:
        raise Rechazo("Rol no válido.")
    cuenta = Usuario.objects.filter(pk=cuenta_id).first()
    if not cuenta:
        raise NoExiste("La cuenta no existe.")
    if rol != Usuario.Rol.DUENO:
        reglas.verificar_no_se_quita_el_ultimo_dueno(_ultimo_dueno_activo(cuenta))
    anterior = cuenta.rol
    cuenta.rol = rol
    cuenta.is_staff = cuenta.is_superuser = rol == Usuario.Rol.DUENO
    cuenta.save(update_fields=["rol", "is_staff", "is_superuser"])
    registrar(dueno, "cambiar_rol", f"{cuenta.username}: {anterior} -> {rol}")
    return cuenta


def asegurar_administrador(nombre_usuario, contrasena, nombre="Dueño", pin=""):
    """Crea el dueño si todavía no hay ninguno (para el primer despliegue). Devuelve (cuenta, creada)."""
    if Usuario.objects.filter(rol=Usuario.Rol.DUENO).exists():
        return Usuario.objects.filter(rol=Usuario.Rol.DUENO).order_by("pk").first(), False
    cuenta = Usuario(username=nombre_usuario, nombre=nombre, rol=Usuario.Rol.DUENO, is_staff=True, is_superuser=True)
    reglas.verificar_contrasena(contrasena, cuenta)
    cuenta.set_password(contrasena)
    if pin:
        reglas.verificar_pin_formato(pin)
        cuenta.poner_pin(pin)
    cuenta.save()
    return cuenta, True
