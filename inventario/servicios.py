"""Servicios del inventario: leen lo necesario, preguntan a las reglas y guardan en transacciones."""
from datetime import timedelta

from django.db import transaction
from django.db.models import F, Q, Sum

from comun import tiempo
from comun.dinero import bs, entero
from comun.rechazos import NoExiste, Rechazo
from comun.texto import palabras
from cuentas.reglas import verificar_es_administrador
from cuentas.servicios import registrar

from . import reglas
from .models import Lote, Movimiento, Producto

LIMITE_RESULTADOS = 100  # como la v1.0


def obtener(producto_id):
    producto = Producto.objects.filter(pk=producto_id).first()
    if not producto:
        raise NoExiste("El producto no existe.")
    return producto


def buscar(texto="", solo_activos=True, categoria=None, limite=LIMITE_RESULTADOS, filtro=None):
    """Por nombre, compuesto o código, sin importar tildes ni mayúsculas (FAR-RF-01). Todas las palabras deben estar."""
    consulta = Producto.objects.all()
    if solo_activos:
        consulta = consulta.filter(activo=True)
    if categoria:
        consulta = consulta.filter(categoria=categoria)
    for palabra in palabras(texto)[:6]:
        consulta = consulta.filter(busqueda__contains=palabra)
    if filtro == "sin_precio":
        consulta = consulta.filter(precio__lte=0)
    elif filtro == "sin_costo":
        consulta = consulta.filter(costo__lte=0, es_servicio=False)
    elif filtro == "con_stock":
        consulta = consulta.filter(stock__gt=0)
    elif filtro == "bajo_minimo":
        consulta = consulta.filter(stock_minimo__gt=0, stock__lt=F("stock_minimo"))
    elif filtro == "servicios":
        consulta = consulta.filter(es_servicio=True)
    elif filtro == "receta":
        consulta = consulta.filter(Q(requiere_receta=True) | Q(controlado=True))
    elif filtro == "inactivos":
        consulta = Producto.objects.filter(activo=False)
        for palabra in palabras(texto)[:6]:
            consulta = consulta.filter(busqueda__contains=palabra)
    return consulta.order_by("nombre")[:limite]


def por_codigo(codigo):
    codigo = (codigo or "").strip()
    if not codigo:
        return None
    return Producto.objects.filter(codigo_barras=codigo).order_by("-activo", "pk").first()


def categorias(solo_activos=True):
    consulta = Producto.objects.all()
    if solo_activos:
        consulta = consulta.filter(activo=True)
    return list(consulta.values_list("categoria", flat=True).distinct().order_by("categoria"))


# ---- Movimientos de stock ----

def mover_stock(producto, cantidad, tipo, usuario=None, referencia="", motivo="", ahora=None):
    """Suma o resta stock con su registro en el kardex. Al restar, saca primero de los lotes que vencen antes.

    Se llama dentro de una transacción del servicio que la usa (venta, compra, ajuste).
    """
    if cantidad == 0:
        return producto
    producto = Producto.objects.select_for_update().get(pk=producto.pk)
    nuevo = producto.stock + cantidad
    if nuevo < 0:
        raise Rechazo(f"El stock de «{producto.nombre}» no puede quedar negativo.")
    if cantidad < 0:
        # Las unidades sin lote se consideran las últimas en salir: los lotes tienen vencimiento
        lotes = list(producto.lotes.filter(cantidad__gt=0).values_list("pk", "vence", "cantidad"))
        for lote_id, toma in reglas.consumo_por_vencimiento(lotes, -cantidad):
            Lote.objects.filter(pk=lote_id).update(cantidad=F("cantidad") - toma)
    producto.stock = nuevo
    producto.save(update_fields=["stock"])
    Movimiento.objects.create(producto=producto, momento=ahora or tiempo.ahora(), tipo=tipo, cantidad=cantidad,
                              stock_resultante=nuevo, referencia=referencia[:100], motivo=motivo[:200],
                              usuario=usuario if getattr(usuario, "pk", None) else None)
    return producto


@transaction.atomic
def ajustar_stock(usuario, producto_id, nuevo_stock, motivo, tipo=Movimiento.Tipo.AJUSTE):
    """Ajuste con motivo (vencido, roto, pérdida, conteo) — P-34."""
    verificar_es_administrador(usuario)
    nuevo_stock = entero(nuevo_stock, None)
    reglas.verificar_ajuste(nuevo_stock, motivo)
    producto = Producto.objects.select_for_update().get(pk=obtener(producto_id).pk)
    diferencia = nuevo_stock - producto.stock
    if diferencia:
        mover_stock(producto, diferencia, tipo, usuario, motivo=motivo)
        registrar(usuario, "ajustar_stock", f"{producto.nombre}: {producto.stock} -> {nuevo_stock} ({motivo})")
    return obtener(producto_id)


@transaction.atomic
def conteo_fisico(usuario, conteos):
    """conteos: {producto_id: contado}. Ajusta solo los que difieren (P-34). Devuelve cuántos cambiaron."""
    verificar_es_administrador(usuario)
    cambiados = 0
    for producto_id, contado in conteos.items():
        contado = entero(contado, None)
        if contado is None or contado < 0:
            continue
        producto = Producto.objects.select_for_update().filter(pk=producto_id).first()
        if producto and producto.stock != contado:
            mover_stock(producto, contado - producto.stock, Movimiento.Tipo.CONTEO, usuario, motivo="Conteo físico")
            cambiados += 1
    if cambiados:
        registrar(usuario, "conteo_fisico", f"{cambiados} productos ajustados")
    return cambiados


# ---- Alta y edición ----

CAMPOS_EDITABLES = {"nombre", "compuestos", "presentacion", "categoria", "codigo_barras", "costo", "precio", "stock_minimo",
                    "es_servicio", "requiere_receta", "controlado", "activo"}


@transaction.atomic
def crear_producto(usuario, datos):
    verificar_es_administrador(usuario)
    nombre = (datos.get("nombre") or "").strip()
    reglas.verificar_producto(nombre, datos.get("costo"), datos.get("precio"), entero(datos.get("stock")))
    producto = Producto.objects.create(
        nombre=nombre, compuestos=(datos.get("compuestos") or "").strip(), presentacion=(datos.get("presentacion") or "").strip(),
        categoria=reglas.categoria_canonica(datos.get("categoria") or "General"), codigo_barras=(datos.get("codigo_barras") or "").strip(),
        costo=bs(datos.get("costo")), precio=bs(datos.get("precio")), stock_minimo=max(0, entero(datos.get("stock_minimo"))),
        es_servicio=bool(datos.get("es_servicio")) or reglas.parece_servicio(nombre),
        requiere_receta=bool(datos.get("requiere_receta")), controlado=bool(datos.get("controlado")),
    )
    stock_inicial = max(0, entero(datos.get("stock")))
    if stock_inicial and not producto.es_servicio:
        mover_stock(producto, stock_inicial, Movimiento.Tipo.AJUSTE, usuario, motivo="Stock inicial")
        if datos.get("lote") or datos.get("vence"):
            Lote.objects.create(producto=producto, numero=(datos.get("lote") or "").strip(), vence=datos.get("vence") or None,
                                cantidad=stock_inicial)
    registrar(usuario, "crear_producto", producto.nombre)
    return obtener(producto.pk)


@transaction.atomic
def editar_campo(usuario, producto_id, campo, valor):
    """Edición en la misma fila, como en la v1.0 (FAR-RF-13). El stock se cambia con un ajuste (kardex)."""
    verificar_es_administrador(usuario)
    producto = Producto.objects.select_for_update().get(pk=obtener(producto_id).pk)
    if campo == "stock":
        return ajustar_stock(usuario, producto_id, valor, "Edición directa en el inventario")
    if campo not in CAMPOS_EDITABLES:
        raise Rechazo("Ese campo no se puede editar.")
    anterior = getattr(producto, campo)
    if campo in ("costo", "precio"):
        valor = bs(valor)
        if valor < 0:
            raise Rechazo("No puede ser negativo.")
    elif campo == "stock_minimo":
        valor = max(0, entero(valor))
    elif campo in ("es_servicio", "requiere_receta", "controlado", "activo"):
        valor = str(valor).lower() in ("1", "true", "on", "si", "sí")
    elif campo == "categoria":
        valor = reglas.categoria_canonica(valor)
    else:
        valor = (valor or "").strip()
        if campo == "nombre" and not valor:
            raise Rechazo("El nombre no puede estar vacío.")
    setattr(producto, campo, valor)
    producto.save(update_fields=[campo])
    if anterior != valor:
        registrar(usuario, f"editar_{campo}", f"{producto.nombre}: {anterior} -> {valor}")
    return producto


@transaction.atomic
def agregar_lote(usuario, producto_id, numero, vence, cantidad, sumar_al_stock=True):
    verificar_es_administrador(usuario)
    producto = obtener(producto_id)
    cantidad = entero(cantidad)
    if cantidad <= 0:
        raise Rechazo("La cantidad del lote tiene que ser mayor a 0.")
    if producto.es_servicio:
        raise Rechazo("Un servicio no tiene lotes.")
    lote = Lote.objects.create(producto=producto, numero=(numero or "").strip(), vence=vence or None, cantidad=cantidad)
    if sumar_al_stock:
        mover_stock(producto, cantidad, Movimiento.Tipo.COMPRA, usuario, referencia=f"Lote {lote.numero}", motivo="Ingreso de lote")
    registrar(usuario, "agregar_lote", f"{producto.nombre}: {cantidad} u., vence {vence or '—'}")
    return lote


# ---- Consultas para las pantallas ----

def alternativas(producto_id, limite=8):
    """Productos con los mismos compuestos y stock (P-35)."""
    producto = obtener(producto_id)
    clave = reglas.clave_de_compuestos(producto.compuestos)
    if not clave:
        return []
    candidatos = Producto.objects.filter(activo=True, stock__gt=0, es_servicio=False).exclude(pk=producto.pk)
    for compuesto in list(clave)[:3]:
        candidatos = candidatos.filter(busqueda__contains=compuesto)
    return [p for p in candidatos.order_by("precio")[:50] if reglas.clave_de_compuestos(p.compuestos) == clave][:limite]


def por_vencer(hoy=None, dias=90):
    hoy = hoy or tiempo.hoy()
    return (Lote.objects.select_related("producto").filter(cantidad__gt=0, vence__isnull=False, vence__lte=hoy + timedelta(days=dias))
            .order_by("vence"))


def bajo_minimo(limite=200):
    return Producto.objects.filter(activo=True, es_servicio=False, stock_minimo__gt=0, stock__lt=F("stock_minimo")).order_by("stock")[:limite]


@transaction.atomic
def calcular_minimos(usuario, dias_observados=60, dias_de_cobertura=14, ahora=None):
    """Pone el stock mínimo sugerido a los productos que se vendieron en los últimos días (P-32)."""
    verificar_es_administrador(usuario)
    from ventas.models import LineaVenta, Venta
    ahora = ahora or tiempo.ahora()
    vendidos = (LineaVenta.objects.filter(venta__estado=Venta.Estado.COMPLETADA, venta__momento__gte=ahora - timedelta(days=dias_observados),
                                          producto__isnull=False, es_servicio=False)
                .values("producto").annotate(unidades=Sum("cantidad")))
    cambiados = 0
    for fila in vendidos:
        minimo = reglas.minimo_sugerido(fila["unidades"], dias_observados, dias_de_cobertura)
        cambiados += Producto.objects.filter(pk=fila["producto"]).exclude(stock_minimo=minimo).update(stock_minimo=minimo)
    registrar(usuario, "calcular_minimos", f"{cambiados} productos")
    return cambiados


def valor_del_inventario():
    from django.db.models import DecimalField, ExpressionWrapper
    valor = ExpressionWrapper(F("costo") * F("stock"), output_field=DecimalField(max_digits=14, decimal_places=2))
    datos = Producto.objects.filter(stock__gt=0, es_servicio=False).aggregate(valor=Sum(valor), unidades=Sum("stock"))
    datos["productos"] = Producto.objects.filter(stock__gt=0, es_servicio=False).count()
    datos["sin_costo"] = Producto.objects.filter(stock__gt=0, es_servicio=False, costo__lte=0).count()
    return datos
