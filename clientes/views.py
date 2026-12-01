from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from comun.vistas import con_rechazo, solo_admin
from ventas.servicios import historial_de_cliente

from . import servicios
from .models import Medico


@solo_admin
def lista(request):
    return render(request, "clientes/lista.html", {"clientes": servicios.listar(request.GET.get("q", "")), "q": request.GET.get("q", "")})


@solo_admin
def detalle(request, cliente_id):
    cliente = servicios.obtener(cliente_id)
    if request.method == "POST":
        con_rechazo(request, servicios.editar, request.user, cliente_id, request.POST.get("nombre"), request.POST.get("telefono"),
                    request.POST.get("notas"), exito="Datos guardados.")
        return redirect("clientes:detalle", cliente_id)
    ventas = historial_de_cliente(cliente)
    servicios_recibidos = [(v, l) for v in ventas for l in v.lineas.all() if l.es_servicio]
    return render(request, "clientes/detalle.html", {"cliente": cliente, "ventas": ventas, "servicios": servicios_recibidos})


@solo_admin
def medicos(request):
    if request.method == "POST":
        con_rechazo(request, servicios.guardar_medico, request.user, request.POST.get("id") or None, request.POST.get("nombre"),
                    request.POST.get("especialidad"), request.POST.get("comision"), request.POST.get("activo") == "on", exito="Médico guardado.")
        return redirect("clientes:medicos")
    return render(request, "clientes/medicos.html", {"medicos": Medico.objects.all()})
