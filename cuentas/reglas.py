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


def verificar_no_bloqueado(intentos_recientes):
    if intentos_recientes >= INTENTOS_MAXIMOS:
        raise Rechazo(f"Demasiados intentos fallidos. Espera {int(BLOQUEO.total_seconds() // 60)} minutos e intenta de nuevo.", 429)


def verificar_credenciales(usuario):
    if usuario is None:
        raise Rechazo(CREDENCIALES_INCORRECTAS)


def verificar_es_administrador(usuario):
    if not getattr(usuario, "es_administrador", False):
        raise SinPermiso(SOLO_ADMINISTRADOR)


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
