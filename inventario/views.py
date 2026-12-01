"""Vistas del inventario: reciben, llaman al servicio y responden."""
import json

from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from comun import tiempo
from comun.rechazos import Rechazo
from comun.vistas import api, con_rechazo, es_admin, leer_json, solo_admin
from reportes import excel

from . import limpieza, reglas, servicios
from .models import Movimiento

FILTROS = [("", "Activos"), ("con_stock", "Con stock"), ("sin_precio", "Sin precio"), ("sin_costo", "Sin costo"), ("bajo_minimo", "Bajo mínimo"),
           ("servicios", "Servicios"), ("receta", "Con receta"), ("inactivos", "Inactivos")]


@solo_admin
def lista(request):
    texto, filtro, categoria = request.GET.get("q", ""), request.GET.get("filtro", ""), request.GET.get("cat", "")
    limite = min(1000, max(100, int(request.GET.get("mas", "100") or 100)))
    productos = list(servicios.buscar(texto, solo_activos=filtro != "inactivos", categoria=categoria or None, limite=limite + 1, filtro=filtro or None))
    return render(request, "inventario/lista.html", {
        "productos": productos[:limite], "hay_mas": len(productos) > limite, "siguiente": limite + 200, "q": texto, "filtro": filtro,
        "cat": categoria, "filtros": FILTROS, "categorias": servicios.categorias(solo_activos=False), "es_admin": es_admin(request.user),
    })


@require_POST
@solo_admin
@api
def api_editar(request, producto_id):
    """Edición en la misma fila (FAR-RF-13): guarda al salir del campo."""
    datos = leer_json(request)
    producto = servicios.editar_campo(request.user, producto_id, datos.get("campo"), datos.get("valor"))
    return JsonResponse({"ok": True, "valor": str(getattr(producto, datos.get("campo"))), "stock": producto.stock})


@solo_admin
def nuevo(request):
    if request.method == "POST":
        producto, ok = con_rechazo(request, servicios.crear_producto, request.user, request.POST, exito=lambda p: f"«{p.nombre}» guardado.")
        if ok:
            return redirect("inventario:detalle", producto.pk)
    return render(request, "inventario/nuevo.html", {"categorias": servicios.categorias(solo_activos=False), "datos": request.POST})


@solo_admin
def detalle(request, producto_id):
    producto = servicios.obtener(producto_id)
    if request.method == "POST":
        if not es_admin(request.user):
            messages.error(request, "Solo el administrador puede cambiar productos.")
            return redirect("inventario:detalle", producto_id)
        accion = request.POST.get("accion")
        if accion == "ajuste":
            con_rechazo(request, servicios.ajustar_stock, request.user, producto_id, request.POST.get("stock"),
                        request.POST.get("motivo_otro") or request.POST.get("motivo"), exito="Stock ajustado.")
        elif accion == "lote":
            con_rechazo(request, servicios.agregar_lote, request.user, producto_id, request.POST.get("numero"), request.POST.get("vence") or None,
                        request.POST.get("cantidad"), request.POST.get("sumar") == "on", exito="Lote agregado.")
        elif accion == "datos":
            for campo in ("es_servicio", "requiere_receta", "controlado", "activo"):
                servicios.editar_campo(request.user, producto_id, campo, request.POST.get(campo) == "on")
            for campo in ("nombre", "compuestos", "presentacion", "categoria", "codigo_barras", "costo", "precio", "stock_minimo"):
                if campo in request.POST:
                    con_rechazo(request, servicios.editar_campo, request.user, producto_id, campo, request.POST.get(campo))
            messages.success(request, "Datos guardados.")
        return redirect("inventario:detalle", producto_id)
    hoy = tiempo.hoy()
    lotes = [(l, reglas.estado_de_vencimiento(l.vence, hoy)) for l in producto.lotes.filter(cantidad__gt=0)]
    return render(request, "inventario/detalle.html", {
        "producto": producto, "lotes": lotes, "movimientos": producto.movimientos.select_related("usuario")[:100],
        "alternativas": servicios.alternativas(producto_id), "motivos": reglas.MOTIVOS_DE_AJUSTE, "es_admin": es_admin(request.user),
        "precio_sugerido": reglas.precio_sugerido(producto.costo), "costo_sugerido": reglas.costo_sugerido(producto.precio),
        "categorias": servicios.categorias(solo_activos=False),
    })


@solo_admin
def conteo(request):
    if request.method == "POST":
        conteos = {int(k.removeprefix("contado_")): v for k, v in request.POST.items() if k.startswith("contado_") and v.strip() != ""}
        cambiados, ok = con_rechazo(request, servicios.conteo_fisico, request.user, conteos)
        if ok:
            messages.success(request, f"Conteo aplicado: {cambiados} productos ajustados.")
        return redirect(request.get_full_path())
    texto, categoria = request.GET.get("q", ""), request.GET.get("cat", "")
    productos = servicios.buscar(texto, categoria=categoria or None, limite=300, filtro=request.GET.get("filtro") or "con_stock")
    return render(request, "inventario/conteo.html", {"productos": productos, "q": texto, "cat": categoria,
                                                      "categorias": servicios.categorias(), "filtro": request.GET.get("filtro", "con_stock")})


@solo_admin
def costos(request):
    if request.method == "POST":
        resultado, ok = con_rechazo(request, limpieza.completar_costo, request.user, request.POST.get("producto"), request.POST.get("costo"),
                                    request.POST.get("corregir") == "on")
        if ok:
            producto, corregidas = resultado
            messages.success(request, f"Costo de «{producto.nombre}» guardado" + (f"; se corrigieron {corregidas} ventas pasadas." if corregidas else "."))
        return redirect("inventario:costos")
    return render(request, "inventario/costos.html", {"filas": limpieza.productos_sin_costo_mas_vendidos()})


@solo_admin
def minimos(request):
    if request.method == "POST":
        cambiados, ok = con_rechazo(request, servicios.calcular_minimos, request.user)
        if ok:
            messages.success(request, f"Stock mínimo calculado para {cambiados} productos (lo vendido en 60 días, para cubrir 14).")
    return redirect("inicio")


@solo_admin
def precios(request):
    """Importar una lista de precios en Excel o CSV (P-36): primero muestra qué encontró, después aplica."""
    contexto = {}
    if request.method == "POST" and request.FILES.get("archivo"):
        archivo = request.FILES["archivo"]
        try:
            filas = limpieza.leer_lista_de_precios(archivo.read(), archivo.name)
            encontrados, faltan = limpieza.emparejar(filas)
            request.session["lista_de_precios"] = json.dumps([{**f, "costo": str(f["costo"]) if f["costo"] is not None else None,
                                                               "precio": str(f["precio"]) if f["precio"] is not None else None} for f in filas])
            contexto = {"encontrados": encontrados[:300], "faltan": faltan[:300], "total_encontrados": len(encontrados), "total_faltan": len(faltan),
                        "nombre_archivo": archivo.name}
        except Rechazo as rechazo:
            messages.error(request, rechazo.causa)
    elif request.method == "POST" and request.POST.get("accion") == "aplicar":
        guardadas = json.loads(request.session.pop("lista_de_precios", "[]"))
        from comun.dinero import bs
        filas = [{**f, "costo": bs(f["costo"], None), "precio": bs(f["precio"], None)} for f in guardadas]
        cambiados, ok = con_rechazo(request, limpieza.aplicar_lista_de_precios, request.user, filas,
                                    request.POST.get("costo") == "on", request.POST.get("precio") == "on")
        if ok:
            messages.success(request, f"Lista aplicada: {cambiados} productos actualizados.")
        return redirect("inventario:precios")
    return render(request, "inventario/precios.html", contexto)


@solo_admin
def exportar(request):
    respuesta = HttpResponse(excel.inventario(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    respuesta["Content-Disposition"] = f'attachment; filename="Inventario_Farmacia_{tiempo.hoy():%Y-%m-%d}.xlsx"'
    return respuesta


@solo_admin
def vencimientos(request):
    hoy = tiempo.hoy()
    lotes = [(l, reglas.estado_de_vencimiento(l.vence, hoy)) for l in servicios.por_vencer(hoy, dias=int(request.GET.get("dias", 90) or 90))]
    return render(request, "inventario/vencimientos.html", {"lotes": lotes})
