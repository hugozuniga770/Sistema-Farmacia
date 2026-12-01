"""Limpieza de datos: duplicados, categorías, completar costos y listas de precios (P-13 a P-15, P-18, P-36)."""
from collections import defaultdict
from io import BytesIO

from django.db import transaction
from django.db.models import Count, Sum

from comun.dinero import CERO, bs, entero
from comun.rechazos import Rechazo
from comun.texto import normalizar
from cuentas.reglas import verificar_es_administrador
from cuentas.servicios import registrar

from . import reglas
from .models import Lote, Movimiento, Producto


# ---- Duplicados (P-13) ----

def grupos_duplicados():
    """Grupos de productos con el mismo nombre (sin tildes ni mayúsculas). Separa los idénticos de los que difieren."""
    por_clave = defaultdict(list)
    repetidos = Producto.objects.values("nombre").annotate(n=Count("pk")).filter(n__gt=1).values_list("nombre", flat=True)
    nombres = set(repetidos)
    for p in Producto.objects.filter(nombre__in=nombres).only("pk", "nombre", "compuestos", "categoria", "costo", "precio", "stock",
                                                              "es_servicio", "activo", "codigo_barras"):
        por_clave[reglas.clave_de_duplicado(p.nombre)].append(p)
    identicos, distintos = [], []
    for clave, productos in por_clave.items():
        if len(productos) < 2:
            continue
        firma = {(p.costo, p.precio, normalizar(p.compuestos), p.es_servicio) for p in productos}
        (identicos if len(firma) == 1 else distintos).append(sorted(productos, key=lambda p: p.pk))
    return identicos, distintos


def _elegir_principal(productos):
    """El que más se vendió; si empatan, el que tiene precio y el más antiguo."""
    from ventas.models import LineaVenta
    ventas = dict(LineaVenta.objects.filter(producto__in=productos).values("producto").annotate(n=Count("pk")).values_list("producto", "n"))
    return max(productos, key=lambda p: (ventas.get(p.pk, 0), p.precio > 0, p.stock, -p.pk))


def _fusionar(principal, otros, usuario):
    from compras.models import LineaCompra
    from ventas.models import AvisoPrecio, LineaVenta, PorComprar
    ids = [o.pk for o in otros]
    stock_extra = sum(max(0, o.stock) for o in otros)
    LineaVenta.objects.filter(producto_id__in=ids).update(producto=principal)
    LineaCompra.objects.filter(producto_id__in=ids).update(producto=principal)
    Lote.objects.filter(producto_id__in=ids).update(producto=principal)
    Movimiento.objects.filter(producto_id__in=ids).update(producto=principal)
    pendientes = PorComprar.objects.filter(producto_id__in=ids)
    if pendientes.exists():
        suma = pendientes.aggregate(c=Sum("cantidad"), f=Sum("fondo"))
        item, _ = PorComprar.objects.get_or_create(producto=principal)
        item.cantidad += suma["c"] or 0
        item.fondo = bs(item.fondo + (suma["f"] or CERO))
        item.save()
        pendientes.delete()
    avisos = AvisoPrecio.objects.filter(producto_id__in=ids)
    if avisos.exists():
        ultimo = avisos.order_by("-actualizado").first()
        veces = avisos.aggregate(v=Sum("veces"))["v"] or 0
        aviso, creado = AvisoPrecio.objects.get_or_create(producto=principal, defaults={"precio_vendido": ultimo.precio_vendido, "veces": veces,
                                                                                         "actualizado": ultimo.actualizado})
        if not creado:
            aviso.veces += veces
            aviso.save()
        avisos.delete()
    cambios = []
    for campo in ("compuestos", "codigo_barras"):
        if not getattr(principal, campo):
            valor = next((getattr(o, campo) for o in otros if getattr(o, campo)), "")
            if valor:
                setattr(principal, campo, valor)
                cambios.append(campo)
    if principal.costo <= 0:
        costo = next((o.costo for o in otros if o.costo > 0), CERO)
        if costo:
            principal.costo = costo
            cambios.append("costo")
    if any(o.activo for o in otros) and not principal.activo:
        principal.activo = True
        cambios.append("activo")
    if cambios:
        principal.save(update_fields=cambios)
    Producto.objects.filter(pk__in=ids).delete()
    if stock_extra:
        from .servicios import mover_stock
        mover_stock(principal, stock_extra, Movimiento.Tipo.FUSION, usuario, motivo=f"Fusión de {len(ids)} duplicados")
    return len(ids)


@transaction.atomic
def fusionar_identicos(usuario):
    """Junta automáticamente los grupos cuyas copias tienen el mismo costo, precio y compuestos."""
    verificar_es_administrador(usuario)
    identicos, _ = grupos_duplicados()
    borrados = 0
    for grupo in identicos:
        principal = _elegir_principal(grupo)
        borrados += _fusionar(principal, [p for p in grupo if p.pk != principal.pk], usuario)
    registrar(usuario, "fusionar_duplicados", f"{len(identicos)} grupos, {borrados} copias")
    return {"grupos": len(identicos), "borrados": borrados}


@transaction.atomic
def fusionar_grupo(usuario, ids, principal_id, costo=None, precio=None):
    """Para los grupos que difieren: se elige cuál queda y con qué costo y precio."""
    verificar_es_administrador(usuario)
    productos = list(Producto.objects.filter(pk__in=[entero(i) for i in ids]))
    principal = next((p for p in productos if p.pk == entero(principal_id)), None)
    if len(productos) < 2 or principal is None:
        raise Rechazo("Elige al menos dos productos y cuál queda.")
    if costo not in (None, ""):
        principal.costo = bs(costo)
    if precio not in (None, ""):
        principal.precio = bs(precio)
    principal.save()
    borrados = _fusionar(principal, [p for p in productos if p.pk != principal.pk], usuario)
    registrar(usuario, "fusionar_grupo", f"{principal.nombre}: {borrados} copias")
    return principal


# ---- Categorías (P-14, P-15) ----

def categorias_con_cantidad():
    return list(Producto.objects.values("categoria").annotate(n=Count("pk")).order_by("-n"))


def vista_previa_categorias():
    """Cuántos productos cambiarían al unificar nombres y al recategorizar «Dolor y fiebre» por compuestos."""
    unificar = defaultdict(int)
    for fila in categorias_con_cantidad():
        canonica = reglas.categoria_canonica(fila["categoria"])
        if canonica != fila["categoria"]:
            unificar[(fila["categoria"], canonica)] += fila["n"]
    recategorizar = defaultdict(int)
    for compuestos, nombre in Producto.objects.filter(categoria__in=["Dolor y fiebre", "General", ""]).values_list("compuestos", "nombre").iterator(chunk_size=5000):
        nueva = reglas.categoria_por_compuestos(compuestos, nombre) or "Sin clasificar"
        recategorizar[nueva] += 1
    return dict(unificar), dict(sorted(recategorizar.items(), key=lambda x: -x[1]))


@transaction.atomic
def unificar_categorias(usuario):
    verificar_es_administrador(usuario)
    cambiados = 0
    for fila in categorias_con_cantidad():
        canonica = reglas.categoria_canonica(fila["categoria"])
        if canonica != fila["categoria"]:
            cambiados += Producto.objects.filter(categoria=fila["categoria"]).update(categoria=canonica)
    registrar(usuario, "unificar_categorias", f"{cambiados} productos")
    return cambiados


@transaction.atomic
def recategorizar_por_compuestos(usuario):
    """Los de «Dolor y fiebre» o «General» pasan a la categoría de sus compuestos; si no se reconoce, «Sin clasificar»."""
    verificar_es_administrador(usuario)
    por_categoria = defaultdict(list)
    for pk, compuestos, nombre, actual in Producto.objects.filter(categoria__in=["Dolor y fiebre", "General", ""]).values_list(
            "pk", "compuestos", "nombre", "categoria").iterator(chunk_size=5000):
        nueva = reglas.categoria_por_compuestos(compuestos, nombre) or "Sin clasificar"
        if nueva != actual:
            por_categoria[nueva].append(pk)
    cambiados = 0
    for categoria, ids in por_categoria.items():
        for i in range(0, len(ids), 5000):
            cambiados += Producto.objects.filter(pk__in=ids[i:i + 5000]).update(categoria=categoria)
    registrar(usuario, "recategorizar", f"{cambiados} productos")
    return cambiados


@transaction.atomic
def renombrar_categoria(usuario, actual, nueva):
    verificar_es_administrador(usuario)
    nueva = (nueva or "").strip()
    if not nueva:
        raise Rechazo("Escribe el nombre nuevo.")
    cambiados = Producto.objects.filter(categoria=actual).update(categoria=nueva[:100])
    registrar(usuario, "renombrar_categoria", f"{actual} -> {nueva}: {cambiados}")
    return cambiados


# ---- Completar costos (P-18) ----

def productos_sin_costo_mas_vendidos(limite=150):
    from ventas.models import LineaVenta, Venta
    filas = (LineaVenta.objects.filter(venta__estado=Venta.Estado.COMPLETADA, producto__isnull=False, es_servicio=False, producto__costo__lte=0)
             .values("producto").annotate(unidades=Sum("cantidad"), ventas=Count("venta", distinct=True)).order_by("-unidades")[:limite])
    productos = Producto.objects.in_bulk([f["producto"] for f in filas])
    return [{"producto": productos[f["producto"]], "unidades": f["unidades"], "ventas": f["ventas"],
             "sugerido": reglas.costo_sugerido(productos[f["producto"]].precio)} for f in filas if f["producto"] in productos]


@transaction.atomic
def completar_costo(usuario, producto_id, costo, corregir_ventas_pasadas=True):
    """Pone el costo y, si se pide, corrige la ganancia de las ventas pasadas que lo vendieron sin costo."""
    verificar_es_administrador(usuario)
    from ventas.models import LineaVenta
    from ventas import reglas as reglas_ventas
    costo = bs(costo, None)
    if costo is None or costo <= 0:
        raise Rechazo("El costo tiene que ser mayor a 0.")
    producto = Producto.objects.select_for_update().get(pk=producto_id)
    producto.costo = costo
    producto.save(update_fields=["costo"])
    corregidas = 0
    if corregir_ventas_pasadas:
        for linea in LineaVenta.objects.select_related("venta").filter(producto=producto, costo__lte=0, es_servicio=False):
            vendidas = linea.cantidad - linea.devuelto
            venta = linea.venta
            total_linea = linea.total
            parte = bs(total_linea * vendidas / linea.cantidad) if linea.cantidad else CERO
            linea.costo = costo
            linea.save(update_fields=["costo"])
            ganancia, _ = reglas_ventas.ganancia_de_linea(parte, costo, vendidas, False)
            venta.venta_sin_costo = max(CERO, venta.venta_sin_costo - parte)
            venta.ganancia += ganancia
            venta.save(update_fields=["venta_sin_costo", "ganancia"])
            corregidas += 1
    registrar(usuario, "completar_costo", f"{producto.nombre}: Bs {costo}; {corregidas} líneas de ventas pasadas")
    return producto, corregidas


# ---- Lista de precios en Excel (P-36) ----

ALIAS = {
    "nombre": ("nombre", "producto", "descripcion", "descripción", "articulo", "artículo", "nombre del producto", "detalle"),
    "codigo": ("codigo", "código", "codigo de barras", "código de barras", "cod", "barcode", "ean"),
    "costo": ("costo", "precio compra", "precio de compra", "p. compra", "costo unitario", "p/u", "precio unitario", "precio farmacia"),
    "precio": ("precio", "precio venta", "precio de venta", "p. venta", "pvp", "precio publico", "precio público"),
}


def leer_lista_de_precios(contenido, nombre_archivo):
    """Lee un .xlsx o .csv y devuelve filas {nombre, codigo, costo, precio}."""
    filas = []
    if nombre_archivo.lower().endswith(".csv"):
        import csv
        texto = contenido.decode("utf-8-sig", errors="replace")
        separador = ";" if texto.count(";") > texto.count(",") else ","
        filas = list(csv.reader(texto.splitlines(), delimiter=separador))
    else:
        from openpyxl import load_workbook
        try:
            libro = load_workbook(BytesIO(contenido), read_only=True, data_only=True)
        except Exception as error:  # noqa: BLE001
            raise Rechazo("No se pudo leer el Excel. Guárdalo como .xlsx o .csv.") from error
        filas = [list(f) for f in libro.active.iter_rows(values_only=True)]
    if not filas:
        raise Rechazo("El archivo está vacío.")
    encabezado_i, columnas = None, {}
    for i, fila in enumerate(filas[:15]):
        encontrados = {}
        for j, celda in enumerate(fila):
            texto = normalizar(celda)
            for campo, alias in ALIAS.items():
                if campo not in encontrados and texto in {normalizar(a) for a in alias}:
                    encontrados[campo] = j
        if "nombre" in encontrados or "codigo" in encontrados:
            encabezado_i, columnas = i, encontrados
            break
    if encabezado_i is None or not ({"costo", "precio"} & set(columnas)):
        raise Rechazo("No encontré las columnas. La primera fila debe tener «Nombre» o «Código», y «Costo» o «Precio».")
    resultado = []
    for fila in filas[encabezado_i + 1:]:
        def celda(campo):
            j = columnas.get(campo)
            return fila[j] if j is not None and j < len(fila) else None
        nombre, codigo = str(celda("nombre") or "").strip(), str(celda("codigo") or "").strip()
        if not nombre and not codigo:
            continue
        resultado.append({"nombre": nombre, "codigo": codigo.removesuffix(".0"), "costo": bs(celda("costo"), None), "precio": bs(celda("precio"), None)})
    return resultado


def emparejar(filas):
    """Busca cada fila por código y, si no, por nombre exacto (sin tildes). Devuelve (encontrados, no_encontrados)."""
    por_codigo = dict(Producto.objects.exclude(codigo_barras="").values_list("codigo_barras", "pk"))
    por_nombre = {}
    for pk, nombre in Producto.objects.values_list("pk", "nombre").iterator(chunk_size=5000):
        por_nombre.setdefault(normalizar(nombre), pk)
    encontrados, faltan = [], []
    for fila in filas:
        pk = por_codigo.get(fila["codigo"]) if fila["codigo"] else None
        pk = pk or por_nombre.get(normalizar(fila["nombre"]))
        (encontrados if pk else faltan).append({**fila, "producto_id": pk})
    productos = Producto.objects.in_bulk([f["producto_id"] for f in encontrados])
    for f in encontrados:
        f["producto"] = productos.get(f["producto_id"])
    return encontrados, faltan


@transaction.atomic
def aplicar_lista_de_precios(usuario, filas, actualizar_costo=True, actualizar_precio=True):
    verificar_es_administrador(usuario)
    encontrados, _ = emparejar(filas)
    cambiados = 0
    for f in encontrados:
        producto = f["producto"]
        campos = []
        if actualizar_costo and f["costo"] is not None and f["costo"] > 0 and f["costo"] != producto.costo:
            producto.costo = f["costo"]
            campos.append("costo")
        if actualizar_precio and f["precio"] is not None and f["precio"] > 0 and f["precio"] != producto.precio:
            producto.precio = f["precio"]
            campos.append("precio")
        if campos:
            if not producto.activo:
                producto.activo = True
                campos.append("activo")
            producto.save(update_fields=campos)
            cambiados += 1
    registrar(usuario, "lista_de_precios", f"{cambiados} productos actualizados de {len(filas)} filas")
    return cambiados
