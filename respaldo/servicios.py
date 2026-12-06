"""Respaldo y restauración: migrar los datos de la v1.x, exportar compatible y copias de seguridad (P-08, P-09, P-47)."""
import gzip
from datetime import datetime, timezone as tz
from decimal import Decimal

from django.core import serializers
from django.db import transaction
from django.db.models import Count, Sum

from clientes.models import Cliente, Medico
from comun import tiempo
from comun.dinero import CERO, bs
from comun.rechazos import NoExiste, Rechazo
from comun.texto import normalizar
from compras.models import Compra, LineaCompra, Proveedor
from cuentas.reglas import verificar_es_administrador, verificar_es_dueno
from cuentas.servicios import autorizar_con_pin, registrar
from cuentas.models import Usuario
from inventario import reglas as reglas_inventario
from inventario.models import Lote, Movimiento, Producto
from ventas import reglas as reglas_ventas
from ventas.models import AvisoPrecio, Devolucion, LineaDevolucion, LineaVenta, MovimientoCaja, Pago, PorComprar, Turno, Venta

from . import legado
from .models import CopiaSeguridad

COPIAS_QUE_SE_GUARDAN = 14
PALABRA_DE_BORRADO = "BORRAR"
LOTE = 2000

# Orden para guardar y restaurar: primero lo que no depende de nada
MODELOS_DEL_NEGOCIO = [Medico, Cliente, Proveedor, Producto, Lote, Movimiento, Turno, MovimientoCaja, Venta, LineaVenta, Pago,
                       Devolucion, LineaDevolucion, AvisoPrecio, PorComprar, Compra, LineaCompra]


def resumen_de_la_base():
    return {"productos": Producto.objects.count(), "ventas": Venta.objects.count(), "compras": Compra.objects.count()}


# ---- Copias de seguridad dentro de la base ----

def _volcar():
    partes = []
    for modelo in MODELOS_DEL_NEGOCIO:
        partes.append(serializers.serialize("json", modelo.objects.order_by("pk").iterator(chunk_size=5000)))
    return "[" + ",".join(p.strip()[1:-1] for p in partes if p.strip() not in ("[]", "")) + "]"


@transaction.atomic
def crear_copia(usuario, motivo, ahora=None):
    resumen = resumen_de_la_base()
    contenido = gzip.compress(_volcar().encode("utf-8"), compresslevel=6)
    copia = CopiaSeguridad.objects.create(creada=ahora or tiempo.ahora(), motivo=motivo[:120], contenido=contenido, tamano=len(contenido),
                                          resumen=f"{resumen['productos']} productos, {resumen['ventas']} ventas, {resumen['compras']} compras",
                                          usuario=usuario if getattr(usuario, "pk", None) else None)
    viejas = CopiaSeguridad.objects.order_by("-creada").values_list("pk", flat=True)[COPIAS_QUE_SE_GUARDAN:]
    CopiaSeguridad.objects.filter(pk__in=list(viejas)).delete()
    return copia


def copia_diaria(ahora=None):
    """Una copia por día (la pide GitHub Actions cada mañana). Si ya hay una de hoy, no hace otra."""
    ahora = ahora or tiempo.ahora()
    inicio, fin = tiempo.rango_del_dia(ahora.date())
    existente = CopiaSeguridad.objects.filter(creada__gte=inicio, creada__lt=fin, motivo="Copia diaria").first()
    return existente or crear_copia(None, "Copia diaria", ahora)


def _vaciar_negocio(incluir_turnos_y_personas):
    LineaCompra.objects.all().delete()
    Compra.objects.all().delete()
    LineaDevolucion.objects.all().delete()
    Devolucion.objects.all().delete()
    Pago.objects.all().delete()
    LineaVenta.objects.all().delete()
    Venta.objects.all().delete()
    AvisoPrecio.objects.all().delete()
    PorComprar.objects.all().delete()
    Movimiento.objects.all().delete()
    Lote.objects.all().delete()
    Producto.objects.all().delete()
    if incluir_turnos_y_personas:
        MovimientoCaja.objects.all().delete()
        Turno.objects.all().delete()
        Cliente.objects.all().delete()
        Proveedor.objects.all().delete()
        Medico.objects.all().delete()


@transaction.atomic
def restaurar_copia(usuario, copia_id, pin):
    verificar_es_dueno(usuario)
    autorizar_con_pin(pin, usuario)
    copia = CopiaSeguridad.objects.filter(pk=copia_id).first()
    if not copia:
        raise NoExiste("La copia no existe.")
    texto = gzip.decompress(bytes(copia.contenido)).decode("utf-8")
    objetos = list(serializers.deserialize("json", texto, ignorenonexistent=True))
    usuarios = set(Usuario.objects.values_list("pk", flat=True))
    crear_copia(usuario, f"Antes de restaurar la copia del {tiempo.a_hora_local(copia.creada):%d/%m/%Y %H:%M}")
    _vaciar_negocio(incluir_turnos_y_personas=True)
    for objeto in objetos:
        for campo in ("usuario_id", "abierto_por_id", "cerrado_por_id", "anulada_por_id", "autorizo_id"):
            if hasattr(objeto.object, campo) and getattr(objeto.object, campo) not in usuarios and getattr(objeto.object, campo) is not None:
                setattr(objeto.object, campo, usuario.pk)  # una cuenta borrada pasa a quien restaura
        objeto.save()
    _reiniciar_secuencias()
    registrar(usuario, "restaurar_copia", f"{copia.pk} ({copia.resumen})")
    return copia


def _reiniciar_secuencias():
    """En PostgreSQL, después de insertar con id fijo, las secuencias tienen que seguir desde el mayor id."""
    from django.core.management.color import no_style
    from django.db import connection
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        for sql in connection.ops.sequence_reset_sql(no_style(), MODELOS_DEL_NEGOCIO):
            cursor.execute(sql)


@transaction.atomic
def borrar_todo(usuario, pin, palabra):
    """Zona de peligro (FAR-RF-20): solo el dueño, con PIN y la palabra BORRAR, después de una copia de seguridad."""
    verificar_es_dueno(usuario)
    autorizar_con_pin(pin, usuario)
    if palabra != PALABRA_DE_BORRADO:
        raise Rechazo(f"Escribe la palabra {PALABRA_DE_BORRADO} en mayúsculas.")
    copia = crear_copia(usuario, "Antes de borrar todo")
    _vaciar_negocio(incluir_turnos_y_personas=False)
    registrar(usuario, "borrar_todo", f"copia {copia.pk}")
    return copia


# ---- Migrar desde la v1.0 / v1.1 ----

def vista_previa(texto):
    datos = legado.leer(texto)
    return datos, {"productos": len(datos["inventario"]), "ventas": len(datos["ventas"]), "recompra": len(datos["recompra"]),
                   "avisos": len(datos["avisos"]), "errores": len(datos["errores"])}


def _momento(ms):
    return datetime.fromtimestamp(ms / 1000, tz=tz.utc) if ms else tiempo.ahora()


@transaction.atomic
def importar_legado(usuario, texto, reemplazar=False, pin=None):
    """Carga un respaldo .sql de la v1.0/v1.1. Con datos ya cargados, solo reemplazando (con PIN y copia previa)."""
    verificar_es_administrador(usuario)
    datos = legado.leer(texto)
    if not datos["inventario"] and not datos["ventas"]:
        raise Rechazo("El archivo no tiene productos ni ventas de este sistema. No se cambió nada.")
    hay_datos = Producto.objects.exists() or Venta.objects.exists()
    if hay_datos:
        if not reemplazar:
            raise Rechazo("Ya hay datos cargados. Para reemplazarlos marca «Reemplazar todo» y escribe el PIN.")
        verificar_es_dueno(usuario)
        autorizar_con_pin(pin, usuario)
        crear_copia(usuario, "Antes de importar un respaldo")
        _vaciar_negocio(incluir_turnos_y_personas=False)

    vendidos = {item.get("id") for v in datos["ventas"] for item in v["items"]}
    productos = []
    for p in datos["inventario"]:
        nombre = (p["nombre"] or "").strip() or "(sin nombre)"
        servicio = reglas_inventario.parece_servicio(nombre)
        costo, precio, stock = bs(p["costo"]), bs(p["precio"]), max(0, int(p["stock"]))
        # Activo = aparece en Caja. Sin nombre, o el «COMODIN» (reemplazado por «Otro servicio»), queda inactivo pero no se borra.
        activo = (precio > 0 or stock > 0 or servicio or p["id"] in vendidos) and normalizar(nombre) not in ("comodin", "(sin nombre)")
        producto = Producto(id_legado=p["id"][:100], nombre=nombre[:255], compuestos=(p["compuestos"] or "")[:500], presentacion=(p["tipo"] or "")[:100],
                            categoria=(p["categoria"] or "General")[:100], costo=costo, precio=precio, stock=0 if servicio else stock,
                            es_servicio=servicio, activo=activo, controlado=reglas_inventario.parece_controlado(p["compuestos"]))
        producto.armar_busqueda()
        productos.append(producto)
    for i in range(0, len(productos), LOTE):
        Producto.objects.bulk_create(productos[i:i + LOTE], batch_size=LOTE)
    por_legado = dict(Producto.objects.exclude(id_legado=None).values_list("id_legado", "pk"))
    servicios_ids = set(Producto.objects.filter(es_servicio=True).values_list("pk", flat=True))
    costo_por_id = dict(Producto.objects.values_list("pk", "costo"))

    completadas = 0
    for v in datos["ventas"]:
        momento = _momento(v["timestamp"])
        metodo = v["metodo"] if v["metodo"] in reglas_ventas.METODOS else "Efectivo"
        documento = v["documento"] if v["documento"] in Venta.Documento.values else Venta.Documento.TICKET
        incompleta = v["metodo"] not in reglas_ventas.METODOS or v["documento"] not in Venta.Documento.values
        estado = Venta.Estado.ANULADA if v["estado"] == "Anulada" else Venta.Estado.COMPLETADA
        lineas, ganancia, sin_costo = [], CERO, CERO
        for item in v["items"]:
            producto_pk = por_legado.get(item.get("id"))
            nombre = (item.get("name") or "").strip() or "(sin nombre)"
            es_servicio = producto_pk in servicios_ids if producto_pk else reglas_inventario.parece_servicio(nombre)
            cantidad = int(float(item.get("qty") or 0))
            precio, costo = bs(item.get("price")), bs(item.get("cost"))
            total_linea = precio * cantidad
            g, sc = reglas_ventas.ganancia_de_linea(total_linea, costo, cantidad, es_servicio)
            ganancia += g
            sin_costo += sc
            lineas.append(LineaVenta(producto_id=producto_pk, nombre=nombre[:255], cantidad=cantidad, precio=precio, costo=costo,
                                     es_servicio=es_servicio, descontado=0 if es_servicio else max(0, legado.unidades_descontadas(item)),
                                     categoria=(item.get("category") or "")[:100]))
        total = bs(v["total"])
        venta = Venta.objects.create(numero=v["id"][:40], momento=momento, estado=estado, documento=documento, subtotal=total, total=total,
                                     ganancia=bs(ganancia), venta_sin_costo=bs(sin_costo), metodo_pago=metodo, legado=True,
                                     datos_completados=incompleta)
        for linea in lineas:
            linea.venta = venta
        LineaVenta.objects.bulk_create(lineas)
        Pago.objects.create(venta=venta, metodo=metodo, monto=total)
        completadas += estado == Venta.Estado.COMPLETADA

    for r in datos["recompra"]:
        pk = por_legado.get(r["id"])
        if pk and pk not in servicios_ids and r["cantidad"] > 0:
            PorComprar.objects.update_or_create(producto_id=pk, defaults={"cantidad": r["cantidad"], "fondo": bs(r["fondo"])})
    for a in sorted(datos["avisos"], key=lambda x: x["timestamp"]):
        pk = por_legado.get(a["producto_id"])
        if pk and pk not in servicios_ids:
            existente = AvisoPrecio.objects.filter(producto_id=pk).first()
            veces = (existente.veces if existente else 0) + max(1, a["veces"])
            AvisoPrecio.objects.update_or_create(producto_id=pk, defaults={"precio_vendido": bs(a["precio"]), "veces": veces, "actualizado": _momento(a["timestamp"])})
    for c in datos["configuracion"]:
        if c["id"] == "admin_pin" and not usuario.pin and isinstance(c["valor"], str) and len(c["valor"]) == 4 and c["valor"].isdigit():
            usuario.poner_pin(c["valor"])
            usuario.save(update_fields=["pin"])
    _reiniciar_secuencias()
    resultado = {"productos": len(productos), "activos": sum(p.activo for p in productos), "servicios": len(servicios_ids),
                 "ventas": len(datos["ventas"]), "completadas": completadas, "errores": len(datos["errores"]),
                 "completadas_con_supuestos": Venta.objects.filter(datos_completados=True).count()}
    registrar(usuario, "importar_respaldo", str(resultado))
    return resultado


def exportar_legado(ahora=None):
    """Todo en el formato .sql de la v1.1 (lo abre la versión HTML sin internet y se puede subir a MySQL o PostgreSQL)."""
    ahora = ahora or tiempo.ahora()

    def id_de(pk, id_legado):
        return id_legado or f"P{pk}"

    inventario = [{"id": id_de(p.pk, p.id_legado), "nombre": p.nombre, "compuestos": p.compuestos, "tipo": p.presentacion,
                   "categoria": p.categoria, "costo": p.costo, "precio": p.precio, "stock": p.stock}
                  for p in Producto.objects.order_by("pk").iterator(chunk_size=5000)]
    ids_legado = dict(Producto.objects.values_list("pk", "id_legado"))
    ventas = []
    for v in Venta.objects.prefetch_related("lineas").order_by("momento").iterator(chunk_size=500):
        local = tiempo.a_hora_local(v.momento)
        items = [{"id": id_de(l.producto_id, ids_legado.get(l.producto_id)) if l.producto_id else f"OTRO-{l.pk}", "name": l.nombre,
                  "qty": l.cantidad - l.devuelto, "price": float(l.precio), "cost": float(l.costo), "category": l.categoria or "General",
                  "stockDeducted": max(0, l.descontado - min(l.devuelto, l.descontado))} for l in v.lineas.all()]
        ventas.append({"id": v.numero, "timestamp": int(v.momento.timestamp() * 1000), "fecha": local.strftime("%Y-%m-%d"),
                       "mes": local.strftime("%Y-%m"), "hora": local.strftime("%H:%M:%S"), "total": v.total_neto, "ganancia": v.ganancia,
                       "metodo": v.metodo_pago, "documento": v.documento, "estado": v.estado, "items": items})
    recompra = [{"id": id_de(r.producto_id, ids_legado.get(r.producto_id)), "nombre": r.producto.nombre, "cantidad": r.cantidad, "fondo": r.fondo}
                for r in PorComprar.objects.select_related("producto")]
    avisos = [{"id": f"N-{id_de(a.producto_id, ids_legado.get(a.producto_id))}", "producto_id": id_de(a.producto_id, ids_legado.get(a.producto_id)),
               "nombre": a.producto.nombre, "precio": a.precio_vendido, "timestamp": int(a.actualizado.timestamp() * 1000), "veces": a.veces}
              for a in AvisoPrecio.objects.select_related("producto")]
    return legado.escribir(inventario, ventas, recompra, avisos, f"{ahora.isoformat()} (hora de Bolivia)")
