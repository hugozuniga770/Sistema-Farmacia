"""Servicios de clientes y médicos."""
from django.db import transaction
from django.db.models import Count, Sum

from comun.dinero import bs
from comun.rechazos import NoExiste, Rechazo
from cuentas.reglas import verificar_es_administrador
from cuentas.servicios import registrar

from .models import Cliente, Medico

NIT_CONSUMIDOR_FINAL = ("", "0", "00", "000")


def es_consumidor_final(nit):
    return (nit or "").strip() in NIT_CONSUMIDOR_FINAL


def buscar_por_nit(nit):
    if es_consumidor_final(nit):
        return None
    return Cliente.objects.filter(nit=(nit or "").strip()).first()


def recordar(nit, nombre):
    """Al cobrar con un NIT/CI, guarda o actualiza el nombre del cliente (P-41)."""
    nit = (nit or "").strip()
    nombre = (nombre or "").strip()
    if es_consumidor_final(nit) or not nombre or nombre.lower() == "consumidor final":
        return None
    cliente, creado = Cliente.objects.get_or_create(nit=nit[:30], defaults={"nombre": nombre[:200]})
    if not creado and cliente.nombre != nombre[:200]:
        cliente.nombre = nombre[:200]
        cliente.save(update_fields=["nombre", "actualizado"])
    return cliente


def listar(texto=""):
    consulta = Cliente.objects.annotate(compras=Count("ventas"), gastado=Sum("ventas__total"))
    texto = (texto or "").strip()
    if texto:
        consulta = consulta.filter(nombre__icontains=texto) | consulta.filter(nit__icontains=texto)
    return consulta.order_by("-actualizado")[:200]


def obtener(cliente_id):
    cliente = Cliente.objects.filter(pk=cliente_id).first()
    if not cliente:
        raise NoExiste("El cliente no existe.")
    return cliente


@transaction.atomic
def editar(usuario, cliente_id, nombre, telefono, notas):
    cliente = obtener(cliente_id)
    if not (nombre or "").strip():
        raise Rechazo("El nombre no puede estar vacío.")
    cliente.nombre, cliente.telefono, cliente.notas = nombre.strip()[:200], (telefono or "").strip()[:40], (notas or "").strip()
    cliente.save()
    registrar(usuario, "editar_cliente", cliente.nit)
    return cliente


def medicos_activos():
    return Medico.objects.filter(activo=True)


@transaction.atomic
def guardar_medico(usuario, medico_id, nombre, especialidad, comision, activo=True):
    verificar_es_administrador(usuario)
    if not (nombre or "").strip():
        raise Rechazo("Escribe el nombre del médico.")
    comision = bs(comision)
    if comision < 0 or comision > 100:
        raise Rechazo("La comisión va de 0 a 100 %.")
    medico = Medico.objects.filter(pk=medico_id).first() if medico_id else Medico()
    if medico_id and not medico:
        raise NoExiste("El médico no existe.")
    medico.nombre, medico.especialidad, medico.comision, medico.activo = nombre.strip(), (especialidad or "").strip(), comision, activo
    medico.save()
    registrar(usuario, "guardar_medico", medico.nombre)
    return medico
