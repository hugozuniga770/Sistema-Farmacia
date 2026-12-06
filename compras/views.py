from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from comun.vistas import api, con_rechazo, es_admin, leer_json, solo_admin

from . import servicios
from .models import Compra, Proveedor


def _lineas_del_formulario(post):
    ids, ventas = post.getlist("producto_id"), post.getlist("precio_venta")
    return [{"producto_id": ids[i], "cantidad": post.getlist("cantidad")[i], "costo": post.getlist("costo")[i],
             "lote": post.getlist("lote")[i], "vence": post.getlist("vence")[i], "precio_venta": ventas[i] if i < len(ventas) else ""}
            for i in range(len(ids))]


def lista(request):  # la cajera también carga las facturas de compra (D-24)
    return render(request, "compras/lista.html", {"compras": Compra.objects.select_related("proveedor", "usuario")[:200],
                                                  "proveedores": Proveedor.objects.all()})


@require_POST
@solo_admin
def desde_a_comprar(request):
    compra, ok = con_rechazo(request, servicios.pedido_desde_a_comprar, request.user, request.POST.get("proveedor"),
                             exito="Pedido creado desde «A Comprar». Revisa cantidades y costos al recibirlo.")
    return redirect("compras:detalle", compra.pk) if ok else redirect("compras:lista")


def nueva(request):
    if request.method == "POST":
        compra, ok = con_rechazo(request, servicios.crear_compra, request.user, request.POST.get("proveedor"), request.POST.get("factura"),
                                 _lineas_del_formulario(request.POST), exito="Compra guardada como pedido.")
        if ok:
            return redirect("compras:detalle", compra.pk)
    return render(request, "compras/nueva.html", {"proveedores": Proveedor.objects.all()})


def detalle(request, compra_id):
    compra = get_object_or_404(Compra.objects.select_related("proveedor"), pk=compra_id)
    if request.method == "POST":
        if request.POST.get("accion") == "borrar":
            _, ok = con_rechazo(request, servicios.borrar_pedido, request.user, compra_id, exito="Pedido borrado.")
            return redirect("compras:lista") if ok else redirect("compras:detalle", compra_id)
        con_rechazo(request, servicios.recibir, request.user, compra_id, _lineas_del_formulario(request.POST), request.POST.get("factura", ""),
                    request.POST.get("actualizar_precio") == "on", exito="Compra recibida: el stock, los costos y los lotes se actualizaron.")
        return redirect("compras:detalle", compra_id)
    return render(request, "compras/detalle.html", {"compra": compra, "lineas": compra.lineas.select_related("producto"),
                                                    "editable": compra.estado == Compra.Estado.PEDIDO, "es_admin": es_admin(request.user)})


@require_POST
@api
def producto_nuevo(request):
    """Desde la compra: crea un producto que no está en el catálogo y lo devuelve para agregarlo a la factura."""
    p = servicios.producto_nuevo(request.user, leer_json(request))
    return JsonResponse({"producto": {"id": p.pk, "nombre": p.nombre, "stock": p.stock, "precio": f"{p.precio:.2f}", "servicio": False}})
