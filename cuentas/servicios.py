"""Servicios de las cuentas: leen lo necesario, preguntan a las reglas y guardan."""
from django.contrib.auth import authenticate
from django.db import transaction

from comun import tiempo
from comun.rechazos import NoExiste, Rechazo

from . import reglas
from .models import IntentoFallido, Registro, Usuario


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


def autorizar_con_pin(pin):
    """Devuelve el administrador o dueño cuyo PIN coincide (anular, devolver, autorizar a un cajero). Si ninguno, rechaza."""
    for admin in Usuario.objects.filter(rol__in=ROLES_QUE_AUTORIZAN, is_active=True).exclude(pin=""):
        if admin.pin_correcto(pin):
            return admin
    raise Rechazo(reglas.PIN_INCORRECTO)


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
