"""Ayudas para las vistas: permisos, respuestas JSON y rechazos.

Las vistas solo reciben y responden: leen el formulario, llaman a un servicio y
muestran el resultado. Las decisiones están en `reglas.py` y el guardado en
`servicios.py` de cada app.
"""
import json
from functools import wraps

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect

from .rechazos import NecesitaAutorizacion, Rechazo, SinPermiso


def es_admin(usuario):
    return bool(usuario and usuario.is_authenticated and getattr(usuario, "es_administrador", False))


def es_dueno(usuario):
    return bool(usuario and usuario.is_authenticated and getattr(usuario, "es_dueno", False))


def solo_admin(vista):
    """Solo el administrador entra. A un cajero le avisa y lo devuelve al inicio."""
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not es_admin(request.user):
            if request.path.startswith("/api/"):
                return JsonResponse({"causa": "Solo el administrador puede hacer esto."}, status=403)
            messages.error(request, "Solo el administrador puede entrar ahí.")
            return redirect("ventas:caja")
        return vista(request, *args, **kwargs)
    return envoltura


def solo_dueno(vista):
    """Solo el dueño: copias de seguridad, reemplazar datos, zona de peligro."""
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not es_dueno(request.user):
            messages.error(request, "Solo el dueño puede hacer esto.")
            return redirect("respaldo:sistema" if es_admin(request.user) else "ventas:caja")
        return vista(request, *args, **kwargs)
    return envoltura


def leer_json(request):
    try:
        return json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError) as error:
        raise Rechazo("Los datos enviados no tienen un formato válido.") from error


def api(vista):
    """Para las rutas /api/: convierte un Rechazo en {"causa": ...} con su código HTTP."""
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        try:
            return vista(request, *args, **kwargs)
        except NecesitaAutorizacion as rechazo:
            return JsonResponse({"causa": rechazo.causa, "autorizacion": True}, status=rechazo.codigo_http)
        except Rechazo as rechazo:
            return JsonResponse({"causa": rechazo.causa}, status=rechazo.codigo_http)
    return envoltura


def con_rechazo(request, funcion, *args, exito=None, **kwargs):
    """Ejecuta un servicio desde una vista con formulario. Devuelve (resultado, ok)."""
    try:
        resultado = funcion(*args, **kwargs)
    except SinPermiso as rechazo:
        messages.error(request, rechazo.causa)
        return None, False
    except Rechazo as rechazo:
        messages.error(request, rechazo.causa)
        return None, False
    if exito:
        messages.success(request, exito if isinstance(exito, str) else exito(resultado))
    return resultado, True
