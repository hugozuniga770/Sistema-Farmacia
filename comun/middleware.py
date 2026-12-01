"""Todo el sistema pide iniciar sesión, salvo la pantalla de entrada y lo técnico (FAR-RF-60)."""
from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse

RUTAS_LIBRES = ("/entrar/", "/static/", "/salud/", "/sistema/copia-diaria/")


class SesionObligatoria:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        ruta = request.path
        if not request.user.is_authenticated and not ruta.startswith(RUTAS_LIBRES):
            if ruta.startswith("/api/") or request.headers.get("Accept", "").startswith("application/json"):
                from django.http import JsonResponse
                return JsonResponse({"causa": "La sesión se cerró: vuelve a entrar."}, status=401)
            return redirect(f"{reverse(settings.LOGIN_URL)}?next={ruta}")
        return self.get_response(request)
