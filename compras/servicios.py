"""Servicios de compras: pedido desde «A Comprar» y recepción con costos reales, lotes y vencimientos."""
import re
from datetime import date

from django.db import transaction

from comun import tiempo
from comun.dinero import CERO, bs, entero
from comun.rechazos import NoExiste, Rechazo
from comun.texto import normalizar
from cuentas.reglas import verificar_es_administrador, verificar_puede_cargar_compras
from cuentas.servicios import registrar
from inventario import servicios as inventario
from inventario.models import Lote, Movimiento, Producto
from ventas.models import PorComprar

from .models import Compra, LineaCompra, Proveedor


def proveedor_por_nombre(nombre):
    nombre = (nombre or "").strip()
    if not nombre:
        return None
    proveedor, _ = Proveedor.objects.get_or_create(nombre=nombre[:150])
    return proveedor


@transaction.atomic
def pedido_desde_a_comprar(usuario, proveedor_nombre="", ahora=None):
    """Convierte la lista «A Comprar» en un pedido (P-31)."""
    verificar_es_administrador(usuario)
    items = list(PorComprar.objects.select_related("producto").filter(cantidad__gt=0, producto__es_servicio=False))
    if not items:
        raise Rechazo("La lista «A Comprar» está vacía.")
    compra = Compra.objects.create(proveedor=proveedor_por_nombre(proveedor_nombre), creada=ahora or tiempo.ahora(), usuario=usuario)
    LineaCompra.objects.bulk_create([LineaCompra(compra=compra, producto=i.producto, cantidad=i.cantidad, costo=i.producto.costo) for i in items])
    compra.total = bs(sum((l.costo * l.cantidad for l in compra.lineas.all()), CERO))
    compra.save(update_fields=["total"])
    registrar(usuario, "crear_pedido", f"compra {compra.pk}: {len(items)} productos")
    return compra


@transaction.atomic
def crear_compra(usuario, proveedor_nombre, factura, lineas, ahora=None):
    """Compra cargada a mano: lineas = [{producto_id, cantidad, costo, lote, vence}]. Queda como pedido hasta recibirla.
    La carga la cajera o un administrador (D-24)."""
    verificar_puede_cargar_compras(usuario)
    compra = Compra.objects.create(proveedor=proveedor_por_nombre(proveedor_nombre), factura=(factura or "").strip()[:60],
                                   creada=ahora or tiempo.ahora(), usuario=usuario)
    _guardar_lineas(compra, lineas)
    registrar(usuario, "crear_compra", f"compra {compra.pk}")
    return compra


def _leer_fecha(texto):
    if not texto:
        return None
    try:
        return date.fromisoformat(str(texto)[:10])
    except ValueError as error:
        raise Rechazo(f"La fecha de vencimiento «{texto}» no es válida (AAAA-MM-DD).") from error


def _guardar_lineas(compra, lineas):
    compra.lineas.all().delete()
    nuevas = []
    for dato in lineas:
        cantidad = entero(dato.get("cantidad"))
        if cantidad <= 0:
            continue
        producto = Producto.objects.filter(pk=entero(dato.get("producto_id"), None)).first()
        if not producto:
            raise NoExiste("Un producto de la compra no existe.")
        if producto.es_servicio:
            raise Rechazo(f"«{producto.nombre}» es un servicio: no se compra.")
        costo = bs(dato.get("costo"), None)
        if costo is None or costo < 0:
            raise Rechazo(f"El costo de «{producto.nombre}» no es válido.")
        precio_venta = None
        if str(dato.get("precio_venta") or "").strip():
            precio_venta = bs(dato.get("precio_venta"), None)
            if precio_venta is None or precio_venta < 0:
                raise Rechazo(f"El precio de venta de «{producto.nombre}» no es válido.")
        nuevas.append(LineaCompra(compra=compra, producto=producto, cantidad=cantidad, costo=costo, precio_venta=precio_venta or None,
                                  lote=(dato.get("lote") or "").strip()[:60], vence=_leer_fecha(dato.get("vence"))))
    if not nuevas:
        raise Rechazo("La compra no tiene productos con cantidad.")
    LineaCompra.objects.bulk_create(nuevas)
    compra.total = bs(sum((l.costo * l.cantidad for l in nuevas), CERO))
    compra.save(update_fields=["total"])


@transaction.atomic
def recibir(usuario, compra_id, lineas=None, factura="", actualizar_precio=False, ahora=None):
    """Sube el stock, crea los lotes, actualiza el costo y descuenta «A Comprar» (P-30).
    La cajera también recibe (D-24). El precio de venta escrito en cada línea se aplica (C-10); la casilla de subir todo
    al sugerido es solo del administrador."""
    verificar_puede_cargar_compras(usuario)
    actualizar_precio = actualizar_precio and getattr(usuario, "es_administrador", False)
    ahora = ahora or tiempo.ahora()
    compra = Compra.objects.select_for_update().filter(pk=compra_id).first()
    if not compra:
        raise NoExiste("La compra no existe.")
    if compra.estado == Compra.Estado.RECIBIDA:
        raise Rechazo("Esta compra ya se recibió.")
    if lineas is not None:
        _guardar_lineas(compra, lineas)
    if factura:
        compra.factura = factura.strip()[:60]
    referencia = f"Compra {compra.pk}" + (f" · factura {compra.factura}" if compra.factura else "")
    for linea in compra.lineas.select_related("producto"):
        producto = linea.producto
        cambios = []
        if linea.costo > 0 and linea.costo != producto.costo:
            producto.costo = linea.costo
            cambios.append("costo")
            if actualizar_precio:
                producto.precio = max(producto.precio, inventario.reglas.precio_sugerido(linea.costo))
                cambios.append("precio")
        if linea.precio_venta and linea.precio_venta > 0:  # el precio de venta escrito en la compra manda (C-10); el costo no cambia
            if linea.precio_venta != producto.precio:
                producto.precio = linea.precio_venta
                if "precio" not in cambios:
                    cambios.append("precio")
        elif producto.precio <= 0 and linea.costo > 0:  # producto sin precio (p. ej. recién creado): el sugerido, costo × 1,35
            producto.precio = inventario.reglas.precio_sugerido(linea.costo)
            if "precio" not in cambios:
                cambios.append("precio")
        if not producto.activo:
            producto.activo = True
            cambios.append("activo")
        if cambios:
            producto.save(update_fields=cambios)
        inventario.mover_stock(producto, linea.cantidad, Movimiento.Tipo.COMPRA, usuario, referencia=referencia, ahora=ahora)
        if linea.lote or linea.vence:
            Lote.objects.create(producto=producto, numero=linea.lote, vence=linea.vence, cantidad=linea.cantidad)
        item = PorComprar.objects.select_for_update().filter(producto=producto).first()
        if item:
            if linea.cantidad >= item.cantidad:
                item.delete()
            else:
                item.fondo = bs(item.fondo * (item.cantidad - linea.cantidad) / item.cantidad)
                item.cantidad -= linea.cantidad
                item.save()
    compra.estado, compra.recibida = Compra.Estado.RECIBIDA, ahora
    compra.save()
    registrar(usuario, "recibir_compra", f"{referencia}: Bs {compra.total}")
    return compra


@transaction.atomic
def borrar_pedido(usuario, compra_id):
    verificar_puede_cargar_compras(usuario)
    compra = Compra.objects.filter(pk=compra_id).first()
    if not compra:
        raise NoExiste("La compra no existe.")
    if compra.estado == Compra.Estado.RECIBIDA:
        raise Rechazo("Una compra recibida no se borra: ya movió el stock.")
    compra.delete()
    registrar(usuario, "borrar_pedido", str(compra_id))


@transaction.atomic
def producto_nuevo(usuario, datos):
    """Un producto que llega en una factura y no está en el catálogo (D-24). Nace sin stock: lo sube la compra al recibirla.
    Si no se le pone precio, al recibir toma el sugerido (costo × 1,35)."""
    verificar_puede_cargar_compras(usuario)
    nombre = re.sub(r"\s+", " ", (datos.get("nombre") or "")).strip().upper()[:255]
    if len(nombre) < 3:
        raise Rechazo("Escribe el nombre del producto, como sale en la factura.")
    clave = normalizar(nombre)
    parecido = next((p for p in Producto.objects.filter(busqueda__startswith=clave) if normalizar(p.nombre) == clave), None)
    if parecido:
        raise Rechazo(f"«{parecido.nombre}» ya existe: búscalo en la lista.")
    precio = bs(datos.get("precio") or 0, None)
    if precio is None or precio < 0:
        raise Rechazo("El precio de venta no es válido.")
    producto = Producto.objects.create(
        nombre=nombre, presentacion=(datos.get("presentacion") or "").strip()[:100], compuestos=(datos.get("compuestos") or "").strip()[:500],
        codigo_barras=(datos.get("codigo_barras") or "").strip()[:64], categoria=inventario.reglas.categoria_canonica(datos.get("categoria") or "General"),
        precio=precio, costo=CERO, stock=0, requiere_receta=bool(datos.get("requiere_receta")), controlado=bool(datos.get("controlado")),
    )
    registrar(usuario, "crear_producto_desde_compra", producto.nombre)
    return producto
