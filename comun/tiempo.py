"""La hora del proyecto: siempre la de Bolivia (corrige el error H-08 de la v1.0).

Los servicios reciben `ahora` como parámetro, con este valor por defecto, para
que las pruebas no dependan del reloj.
"""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone

ZONA_HORARIA = ZoneInfo("America/La_Paz")


def ahora():
    return timezone.now().astimezone(ZONA_HORARIA)


def hoy():
    return ahora().date()


def a_hora_local(momento):
    return momento.astimezone(ZONA_HORARIA)


def inicio_del_dia(fecha):
    return datetime.combine(fecha, time.min, tzinfo=ZONA_HORARIA)


def rango_del_dia(fecha):
    inicio = inicio_del_dia(fecha)
    return inicio, inicio + timedelta(days=1)


def rango_del_mes(anio, mes):
    inicio = datetime(anio, mes, 1, tzinfo=ZONA_HORARIA)
    siguiente = datetime(anio + (mes == 12), mes % 12 + 1, 1, tzinfo=ZONA_HORARIA)
    return inicio, siguiente


def mes_actual():
    """'AAAA-MM' de hoy en Bolivia."""
    return ahora().strftime("%Y-%m")


def leer_mes(texto):
    """'AAAA-MM' -> (anio, mes). Si no es válido, el mes actual."""
    try:
        anio, mes = (int(x) for x in str(texto).split("-")[:2])
        if 2000 <= anio <= 2100 and 1 <= mes <= 12:
            return anio, mes
    except (TypeError, ValueError):
        pass
    actual = ahora()
    return actual.year, actual.month
