"""Filtros para mostrar montos y fechas como los mostraba la v1.0."""
from django import template

from comun import dinero, tiempo

register = template.Library()


@register.filter
def bs(valor):
    return dinero.formato(valor)


@register.filter
def hora_local(momento, formato="%d/%m/%Y %H:%M"):
    if not momento:
        return ""
    return tiempo.a_hora_local(momento).strftime(formato)


@register.filter
def porcentaje(valor, total):
    try:
        return round(float(valor) / float(total) * 100) if float(total) else 0
    except (TypeError, ValueError, ZeroDivisionError):
        return 0


@register.filter
def get(diccionario, clave):
    return diccionario.get(clave) if hasattr(diccionario, "get") else None


@register.filter
def por(valor, factor):
    """precio|por:cantidad -> subtotal de la línea (como la columna Total del ticket de la v1.x)."""
    try:
        return dinero.bs(valor) * int(factor)
    except (TypeError, ValueError):
        return dinero.CERO


@register.filter
def absoluto(valor):
    """Para «Faltan Bs 12,50» sin el signo menos."""
    try:
        return abs(valor)
    except TypeError:
        return valor


@register.filter
def cortar(texto, separador=" "):
    """'200 100 50' -> ['200', '100', '50'] (para listas fijas en plantillas)."""
    return str(texto).split(separador)
