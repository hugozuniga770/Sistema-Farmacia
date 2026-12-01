from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from comun.rechazos import Rechazo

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
