from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from comun.rechazos import Rechazo
from comun.vistas import solo_admin

from . import servicios


def _ip(request):
    return (request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip() or request.META.get("REMOTE_ADDR")) or None


def entrar(request):
    if request.user.is_authenticated:
        return redirect("inicio")
    error = None
    siguiente = request.GET.get("next") or request.POST.get("next") or ""
    if request.method == "POST":
        try:
            usuario = servicios.autenticar(request, request.POST.get("usuario"), request.POST.get("contrasena"), ip=_ip(request))
            login(request, usuario)
            if siguiente and url_has_allowed_host_and_scheme(siguiente, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
                return redirect(siguiente)
            return redirect("ventas:caja" if not usuario.es_administrador else "inicio")
        except Rechazo as rechazo:
            error = rechazo.causa
    return render(request, "cuentas/entrar.html", {"error": error, "siguiente": siguiente})


@require_POST
def salir(request):
    servicios.registrar(request.user, "salir")
    logout(request)
    return redirect("cuentas:entrar")


@solo_admin
def codigo(request):
    """Código temporal para autorizar a la cajera: el administrador lo ve en su teléfono y lo comparte (D-23)."""
    if request.method == "POST" and request.POST.get("accion") == "cambiar":
        servicios.cambiar_codigo(request.user)
        messages.success(request, "Código cambiado. El anterior ya no sirve.")
        return redirect(request.POST.get("volver") or "cuentas:codigo")
    return render(request, "cuentas/codigo.html", contexto_codigo(request.user))


def contexto_codigo(usuario):
    return {"codigo": servicios.codigo_vigente(usuario), "codigo_usos": servicios.usos_de_codigos(usuario)}
