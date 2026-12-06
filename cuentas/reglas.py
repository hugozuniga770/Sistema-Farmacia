"""Reglas de las cuentas: deciden y, si no se permite, lanzan `Rechazo`. No tocan la base."""
import re
from datetime import timedelta

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from comun.rechazos import Rechazo, SinPermiso

INTENTOS_MAXIMOS = 5
BLOQUEO = timedelta(minutes=15)
CREDENCIALES_INCORRECTAS = "Usuario o contraseña incorrectos."
SOLO_ADMINISTRADOR = "Solo el administrador puede hacer esto."
SOLO_DUENO = "Solo el dueño puede hacer esto."
PIN_INCORRECTO = "PIN incorrecto."
CLAVE_INCORRECTA = "PIN o código incorrecto, ya usado o vencido. Pide al administrador un código nuevo."
DEMASIADOS_INTENTOS_DE_AUTORIZAR = "Demasiados intentos con un PIN o código equivocado. Espera 15 minutos o pide ayuda al administrador."


def verificar_no_bloqueado(intentos_recientes):
    if intentos_recientes >= INTENTOS_MAXIMOS:
        raise Rechazo(f"Demasiados intentos fallidos. Espera {int(BLOQUEO.total_seconds() // 60)} minutos e intenta de nuevo.", 429)


def verificar_credenciales(usuario):
    if usuario is None:
        raise Rechazo(CREDENCIALES_INCORRECTAS)


def verificar_es_administrador(usuario):
    if not getattr(usuario, "es_administrador", False):
        raise SinPermiso(SOLO_ADMINISTRADOR)


def verificar_puede_cargar_compras(usuario):
    """La cajera carga y recibe las facturas de compra; un administrador o el dueño también (D-24)."""
    if not (getattr(usuario, "is_authenticated", False) and getattr(usuario, "is_active", False)):
        raise SinPermiso("Entra con tu usuario para cargar compras.")


def verificar_es_dueno(usuario):
    if not getattr(usuario, "es_dueno", False):
        raise SinPermiso(SOLO_DUENO)


def verificar_puede_gestionar(actor, rol_de_la_cuenta):
    """El dueño maneja los 3 perfiles; un administrador, solo cajeros; un cajero, ninguno."""
    if getattr(actor, "es_dueno", False):
        return
    if getattr(actor, "es_administrador", False) and rol_de_la_cuenta == "cajero":
        return
    if getattr(actor, "es_administrador", False):
        raise SinPermiso("Las cuentas de administradores y dueños solo las maneja el dueño.")
    raise SinPermiso(SOLO_ADMINISTRADOR)


def verificar_puede_autorizar(usuario):
    """Solo un administrador o el dueño tienen código temporal para autorizar a la cajera (D-23)."""
    verificar_es_administrador(usuario)


def es_codigo_temporal(clave):
    """6 cifras = código temporal; 4 cifras = PIN (D-23)."""
    return bool(re.fullmatch(r"\d{6}", str(clave or "").strip()))


def fin_del_dia(momento):
    """El código vence a las 23:59:59 del día en que se creó (hora de Bolivia)."""
    return momento.replace(hour=23, minute=59, second=59, microsecond=0)


def verificar_no_bloqueado_para_autorizar(intentos_fallidos):
    if intentos_fallidos >= INTENTOS_MAXIMOS:
        raise Rechazo(DEMASIADOS_INTENTOS_DE_AUTORIZAR, 429)


def verificar_pin_formato(pin):
    if not re.fullmatch(r"\d{4}", str(pin or "")):
        raise Rechazo("El PIN tiene que tener 4 cifras.")


def verificar_contrasena(contrasena, usuario):
    try:
        validate_password(contrasena, user=usuario)
    except ValidationError as error:
        raise Rechazo(" ".join(error.messages)) from error


def verificar_nombre_de_usuario(nombre_usuario, ya_existe):
    if not re.fullmatch(r"[\w.@+-]{3,150}", nombre_usuario or ""):
        raise Rechazo("El usuario debe tener de 3 a 150 letras, números o . @ + - _ (sin espacios).")
    if ya_existe:
        raise Rechazo("Ese usuario ya existe.")


def verificar_no_se_quita_el_ultimo_dueno(es_el_ultimo_dueno_activo):
    if es_el_ultimo_dueno_activo:
        raise Rechazo("Tiene que quedar al menos un dueño activo.")
