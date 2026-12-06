"""Vistas de Inicio y Caja: reciben, llaman al servicio y responden."""
from datetime import date, timedelta

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from clientes import servicios as clientes
from cuentas import servicios as cuentas
from comun import tiempo
from comun.dinero import entero
from comun.rechazos import Rechazo
from comun.vistas import api, con_rechazo, es_admin, leer_json, solo_admin
from inventario import servicios as inventario

from . import servicios
from .models import Venta


# ---- INICIO ----

def inicio(request):
    if not es_admin(request.user):
        return redirect("ventas:caja")  # el cajero solo ve la caja
    hoy = tiempo.hoy()
    por_comprar = list(servicios.por_comprar())
    avisos = list(servicios.avisos())
    por_vencer = list(inventario.por_vencer(hoy)[:50])
    bajo_minimo = list(inventario.bajo_minimo(50))
    return render(request, "ventas/inicio.html", {
        "hoy": servicios.ganancia_de_hoy(hoy),
        "por_comprar": por_comprar,
        "fondo_total": sum((i.fondo for i in por_comprar), 0),
        "avisos": avisos,
        "por_vencer": por_vencer,
        "bajo_minimo": bajo_minimo,
        "turno": servicios.turno_abierto(),
        "pestana": request.GET.get("pestana", "comprar"),
        "pestanas": [("comprar", "🛒 A Comprar", "fa-cart-shopping", "amber", len(por_comprar)),
                     ("avisos", "🔔 Avisos de Precio", "fa-bell", "red", len(avisos)),
                     ("vencer", "Por vencer", "fa-hourglass-half", "orange", len(por_vencer)),
                     ("minimo", "Bajo mínimo", "fa-arrow-down-short-wide", "purple", len(bajo_minimo))],
        "hoy_fecha": hoy,
        "codigo": cuentas.codigo_vigente(request.user),
        "codigo_usos": cuentas.usos_de_codigos(request.user, 3),
        "ultimo_cierre": servicios.ultimo_cierre(),
    })


@require_POST
@solo_admin
def marcar_comprado(request, item_id):
    con_rechazo(request, servicios.marcar_comprado, request.user, item_id, request.POST.get("cantidad"), request.POST.get("costo"),
                exito=lambda p: f"Stock de «{p.nombre}» actualizado: {p.stock}.")
    return redirect(f"{reverse('inicio')}?pestana=comprar")


@require_POST
@solo_admin
def resolver_aviso(request, aviso_id):
    con_rechazo(request, servicios.resolver_aviso, request.user, aviso_id, request.POST.get("costo"), request.POST.get("precio"),
                exito=lambda p: f"Precio de «{p.nombre}» guardado.")
    return redirect(f"{reverse('inicio')}?pestana=avisos")


@require_POST
@solo_admin
def ignorar_aviso(request, aviso_id):
    servicios.ignorar_aviso(request.user, aviso_id)
    return redirect(f"{reverse('inicio')}?pestana=avisos")


# ---- CAJA ----

def caja(request):
    return render(request, "ventas/caja.html", {
        "categorias": inventario.categorias(),
        "medicos_json": [{"id": m.pk, "nombre": m.nombre} for m in clientes.medicos_activos()],
        "turno": servicios.turno_abierto(),
        "es_admin": es_admin(request.user),
    })


def _producto_json(p, con_costo=False):
    datos = {"id": p.pk, "nombre": p.nombre, "compuestos": p.compuestos, "precio": f"{p.precio:.2f}", "stock": p.stock,
             "categoria": p.categoria, "codigo": p.codigo_barras, "servicio": p.es_servicio, "receta": p.requiere_receta,
             "controlado": p.controlado, "activo": p.activo}
    if con_costo:  # el cajero no ve costos ni ganancias
        datos["costo"] = f"{p.costo:.2f}"
    return datos


@require_GET
def api_productos(request):
    texto = request.GET.get("q", "")
    exacto = inventario.por_codigo(texto)
    productos = inventario.buscar(texto, solo_activos=request.GET.get("todos") != "1", categoria=request.GET.get("cat") or None)
    admin = es_admin(request.user)
    return JsonResponse({"exacto": _producto_json(exacto, admin) if exacto else None, "productos": [_producto_json(p, admin) for p in productos]})


@require_GET
@api
def api_alternativas(request, producto_id):
    return JsonResponse({"productos": [_producto_json(p, es_admin(request.user)) for p in inventario.alternativas(producto_id)]})


@require_GET
def api_cliente(request):
    cliente = clientes.buscar_por_nit(request.GET.get("nit"))
    return JsonResponse({"cliente": {"nombre": cliente.nombre, "nit": cliente.nit} if cliente else None})


@require_POST
@api
def api_abrir_turno(request):
    turno = servicios.abrir_turno(request.user, leer_json(request).get("monto_inicial"))
    return JsonResponse({"turno": turno.pk})


@require_POST
@api
def api_cobrar(request):
    venta = servicios.cobrar(request.user, leer_json(request))
    return JsonResponse({"venta": venta.pk, "numero": venta.numero, "cambio": f"{venta.cambio:.2f}",
                         "ticket": reverse("ventas:ticket", args=[venta.pk]) + "?nueva=1"})


# ---- Turno de caja ----

def turno(request):
    actual = servicios.turno_abierto()
    if request.method == "POST":
        accion = request.POST.get("accion")
        if accion == "abrir":
            con_rechazo(request, servicios.abrir_turno, request.user, request.POST.get("monto"), exito="Caja abierta.")
        elif accion in ("ingreso", "retiro"):
            con_rechazo(request, servicios.movimiento_caja, request.user, accion, request.POST.get("monto"), request.POST.get("motivo"),
                        exito="Movimiento anotado.")
        elif accion == "cerrar":
            cerrado, ok = con_rechazo(request, servicios.cerrar_turno, request.user, request.POST.get("contado"), request.POST.get("notas"))
            if ok and es_admin(request.user):
                signo = "sobran" if cerrado.diferencia > 0 else "faltan"
                texto = "La caja cuadra." if not cerrado.diferencia else f"Diferencia: {signo} Bs {abs(cerrado.diferencia):.2f}."
                messages.success(request, f"Caja cerrada. Esperado Bs {cerrado.esperado:.2f}, contado Bs {cerrado.contado:.2f}. {texto}")
            elif ok:
                messages.success(request, "Caja cerrada. El administrador ve el cuadre.")  # arqueo a ciegas para el cajero
        return redirect("ventas:turno")
    return render(request, "ventas/turno.html", {"turno": actual, "resumen": servicios.resumen_turno(actual) if actual else None,
                                                 "movimientos": actual.movimientos.order_by("-momento") if actual else [],
                                                 "ventas": servicios.ventas_del_turno(actual) if actual else [],
                                                 "ultimo_cierre": servicios.ultimo_cierre() if not actual else None,
                                                 "es_admin": es_admin(request.user)})


# ---- Ventas: detalle, ticket, anular, devolver ----

def detalle(request, venta_id):
    venta = get_object_or_404(Venta.objects.select_related("usuario", "anulada_por", "cliente"), pk=venta_id)
    return render(request, "ventas/detalle.html", {"venta": venta, "lineas": venta.lineas.select_related("medico"), "es_admin": es_admin(request.user),
                                                   "pagos": venta.pagos.all(), "devoluciones": venta.devoluciones.prefetch_related("lineas__linea")})


def ticket(request, venta_id):
    venta = get_object_or_404(Venta, pk=venta_id)
    return render(request, "ventas/ticket.html", {"venta": venta, "lineas": venta.lineas.all(), "pagos": venta.pagos.all(),
                                                  "nueva": request.GET.get("nueva") == "1"})


@require_POST
def anular(request, venta_id):
    con_rechazo(request, servicios.anular, request.user, venta_id, request.POST.get("pin"), request.POST.get("motivo", ""),
                exito="Venta anulada. El stock volvió al inventario.")
    return redirect("ventas:detalle", venta_id)


@require_POST
def devolver(request, venta_id):
    cantidades = {k.removeprefix("linea_"): request.POST.get(k) for k in request.POST if k.startswith("linea_")}
    con_rechazo(request, servicios.devolver, request.user, venta_id, cantidades, request.POST.get("pin"), request.POST.get("motivo"),
                request.POST.get("metodo", "Efectivo"), exito=lambda d: f"Devolución de Bs {d.monto:.2f} registrada.")
    return redirect("ventas:detalle", venta_id)


def buscar(request):
    """TICKETS: los de hoy al entrar; se puede elegir otro día o buscar por número, cliente o producto."""
    texto = request.GET.get("q", "").strip()
    try:
        fecha = date.fromisoformat(request.GET.get("fecha", ""))
    except ValueError:
        fecha = tiempo.hoy()
    ventas = list(servicios.buscar_ventas(texto, fecha))
    return render(request, "ventas/buscar.html", {
        "q": texto, "fecha": fecha, "hoy": tiempo.hoy(), "anterior": fecha - timedelta(days=1), "siguiente": fecha + timedelta(days=1),
        "ventas": ventas, "total_dia": sum((v.total for v in ventas if v.estado != Venta.Estado.ANULADA), 0) if es_admin(request.user) else None,
    })
