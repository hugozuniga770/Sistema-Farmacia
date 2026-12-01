"""SISTEMA: respaldos, copias de seguridad, usuarios, médicos, limpieza de datos y zona de peligro."""
import gzip
import hmac

from django.conf import settings
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from comun import tiempo
from comun.rechazos import Rechazo
from comun.vistas import con_rechazo, solo_admin, solo_dueno
from cuentas import servicios as cuentas
from cuentas.models import Usuario
from inventario import limpieza

from . import servicios
from .models import CopiaSeguridad


@solo_admin
def sistema(request):
    seccion = request.GET.get("seccion", "respaldo")
    contexto = {"seccion": seccion, "base": servicios.resumen_de_la_base()}
    if seccion == "respaldo":
        contexto["copias"] = CopiaSeguridad.objects.select_related("usuario").defer("contenido")
    elif seccion == "usuarios":
        contexto["usuarios"] = Usuario.objects.order_by("-is_active", "rol", "nombre")
        contexto["roles"] = Usuario.Rol.choices
    elif seccion == "limpieza":
        identicos, distintos = limpieza.grupos_duplicados()
        unificar, recategorizar = limpieza.vista_previa_categorias()
        contexto.update({"identicos": len(identicos), "copias_identicas": sum(len(g) - 1 for g in identicos), "distintos": distintos[:40],
                         "total_distintos": len(distintos), "unificar": unificar, "recategorizar": recategorizar,
                         "categorias": limpieza.categorias_con_cantidad()[:60]})
    return render(request, "respaldo/sistema.html", contexto)


@solo_admin
def exportar(request):
    texto = servicios.exportar_legado()
    respuesta = HttpResponse(texto, content_type="application/sql; charset=utf-8")
    ahora = tiempo.ahora()
    respuesta["Content-Disposition"] = f'attachment; filename="Farmacia_Backup_SQL_{ahora:%Y-%m-%d_%H%M%S}.sql"'
    cuentas.registrar(request.user, "exportar_respaldo")
    return respuesta


@require_POST
@solo_admin
def importar(request):
    archivo = request.FILES.get("archivo")
    if not archivo:
        messages.error(request, "Elige el archivo .sql.")
        return redirect("respaldo:sistema")
    texto = archivo.read().decode("utf-8", errors="replace")
    if request.POST.get("paso") == "revisar":
        _, conteo = servicios.vista_previa(texto)
        messages.info(request, f"El archivo trae {conteo['productos']} productos, {conteo['ventas']} ventas, {conteo['recompra']} por comprar y "
                               f"{conteo['avisos']} avisos ({conteo['errores']} líneas con error). Si es el correcto, súbelo de nuevo con «Importar».")
        return redirect("respaldo:sistema")
    resultado, ok = con_rechazo(request, servicios.importar_legado, request.user, texto, request.POST.get("reemplazar") == "on", request.POST.get("pin"))
    if ok:
        messages.success(request, f"Importado: {resultado['productos']} productos ({resultado['activos']} activos, {resultado['servicios']} servicios) y "
                                  f"{resultado['ventas']} ventas. Líneas con error: {resultado['errores']}.")
    return redirect("respaldo:sistema")


@require_POST
@solo_admin
def crear_copia(request):
    copia = servicios.crear_copia(request.user, "Copia manual")
    messages.success(request, f"Copia guardada: {copia.resumen}.")
    return redirect("respaldo:sistema")


@solo_admin
def descargar_copia(request, copia_id):
    copia = get_object_or_404(CopiaSeguridad, pk=copia_id)
    respuesta = HttpResponse(bytes(copia.contenido), content_type="application/gzip")
    respuesta["Content-Disposition"] = f'attachment; filename="Farmacia_copia_{tiempo.a_hora_local(copia.creada):%Y-%m-%d_%H%M}.json.gz"'
    return respuesta


@require_POST
@solo_dueno
def restaurar_copia(request, copia_id):
    con_rechazo(request, servicios.restaurar_copia, request.user, copia_id, request.POST.get("pin"),
                exito="Copia restaurada. Antes se guardó una copia de lo que había.")
    return redirect("respaldo:sistema")


@require_POST
@solo_dueno
def borrar_todo(request):
    con_rechazo(request, servicios.borrar_todo, request.user, request.POST.get("pin"), request.POST.get("palabra"),
                exito="Inventario y ventas borrados. Se guardó una copia de seguridad antes.")
    return redirect("respaldo:sistema")


@require_POST
@solo_admin
def usuarios(request):
    accion = request.POST.get("accion")
    if accion == "crear":
        con_rechazo(request, cuentas.crear_cuenta, request.user, request.POST.get("usuario"), request.POST.get("nombre"), request.POST.get("rol"),
                    request.POST.get("contrasena"), request.POST.get("pin", ""), exito="Cuenta creada.")
    elif accion in ("activar", "desactivar"):
        con_rechazo(request, cuentas.cambiar_estado, request.user, request.POST.get("id"), accion == "activar", exito="Cuenta actualizada.")
    elif accion == "rol":
        con_rechazo(request, cuentas.cambiar_rol, request.user, request.POST.get("id"), request.POST.get("rol"), exito="Perfil cambiado.")
    elif accion == "clave":
        con_rechazo(request, cuentas.cambiar_clave, request.user, request.POST.get("id"), request.POST.get("contrasena") or None,
                    request.POST.get("pin") or None, exito="Clave actualizada.")
    return redirect("/sistema/?seccion=usuarios")


@require_POST
@solo_admin
def limpiar(request):
    accion = request.POST.get("accion")
    if accion == "identicos":
        resultado, ok = con_rechazo(request, limpieza.fusionar_identicos, request.user)
        if ok:
            messages.success(request, f"Se juntaron {resultado['grupos']} grupos ({resultado['borrados']} copias). El stock se sumó.")
    elif accion == "grupo":
        con_rechazo(request, limpieza.fusionar_grupo, request.user, request.POST.getlist("ids"), request.POST.get("principal"),
                    request.POST.get("costo"), request.POST.get("precio"), exito="Grupo fusionado.")
    elif accion == "unificar":
        n, ok = con_rechazo(request, limpieza.unificar_categorias, request.user)
        if ok:
            messages.success(request, f"Categorías unificadas: {n} productos.")
    elif accion == "recategorizar":
        n, ok = con_rechazo(request, limpieza.recategorizar_por_compuestos, request.user)
        if ok:
            messages.success(request, f"Recategorizados por compuestos: {n} productos.")
    elif accion == "renombrar":
        con_rechazo(request, limpieza.renombrar_categoria, request.user, request.POST.get("actual"), request.POST.get("nueva"),
                    exito="Categoría renombrada.")
    return redirect("/sistema/?seccion=limpieza")


@csrf_exempt
@require_POST
def copia_diaria(request):
    """La llama GitHub Actions cada día con el token secreto (P-47). Sin token configurado, no existe."""
    token = settings.COPIA_DIARIA_TOKEN
    if not token or not hmac.compare_digest(request.headers.get("X-Token", ""), token):
        return JsonResponse({"causa": "no autorizado"}, status=403)
    copia = servicios.copia_diaria()
    return JsonResponse({"copia": copia.pk, "resumen": copia.resumen})


def salud(request):
    return JsonResponse({"ok": True})
