"""Exportar a Excel (FAR-RF-16, P-45): reporte del mes simple o detallado, ranking e inventario."""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from comun import tiempo
from inventario.models import Producto

from . import servicios

ENCABEZADO = Font(bold=True, color="FFFFFF")
FONDO = PatternFill("solid", fgColor="0F766E")


def _hoja(libro, titulo, columnas, filas, primera=False):
    hoja = libro.active if primera else libro.create_sheet()
    hoja.title = titulo[:31]
    hoja.append(columnas)
    for celda in hoja[1]:
        celda.font, celda.fill = ENCABEZADO, FONDO
    for fila in filas:
        hoja.append([float(x) if hasattr(x, "quantize") else x for x in fila])
    for i, col in enumerate(columnas, start=1):
        largo = max([len(str(col))] + [len(str(hoja.cell(row=r, column=i).value or "")) for r in range(2, min(hoja.max_row, 300) + 1)])
        hoja.column_dimensions[get_column_letter(i)].width = min(60, largo + 2)
    hoja.freeze_panes = "A2"
    return hoja


def _guardar(libro):
    salida = BytesIO()
    libro.save(salida)
    return salida.getvalue()


def reporte_mes(anio, mes, detallado):
    resumen = servicios.resumen_mes(anio, mes)
    libro = Workbook()
    _hoja(libro, "Resumen Financiero", ["Categoría", "Monto / Detalle"], [
        ("Mes reportado", f"{anio}-{mes:02d}"), ("Total ventas (sin anuladas ni devoluciones), Bs", resumen["bruto"]),
        ("Ganancia confirmada, Bs", resumen["ganancia"]), ("Vendido sin costo cargado (ganancia desconocida), Bs", resumen["sin_costo"]),
        ("Descuentos, Bs", resumen["descuentos"]), ("Devoluciones, Bs", resumen["devuelto"]), ("Ventas", resumen["ventas"]),
        ("Efectivo, Bs", resumen["por_metodo"]["Efectivo"]), ("QR, Bs", resumen["por_metodo"]["QR"]), ("Tarjeta, Bs", resumen["por_metodo"]["Tarjeta"]),
        ("Anuladas", resumen["anuladas"]), ("Monto anulado, Bs", resumen["anulado"]),
    ], primera=True)
    columnas = ["Fecha", "Hora", "N.º", "Documento", "Estado", "Método de pago", "Cliente", "NIT/CI", "Artículos", "Total (Bs)",
                "Devuelto (Bs)", "Ganancia (Bs)", "Sin costo (Bs)", "Cajero"]
    if detallado:
        columnas.append("Detalle de productos")
    filas = []
    for v in servicios.ventas_del_mes(anio, mes).prefetch_related("lineas").select_related("usuario").order_by("momento"):
        local = tiempo.a_hora_local(v.momento)
        fila = [local.strftime("%Y-%m-%d"), local.strftime("%H:%M:%S"), v.numero, v.documento, v.estado, v.metodo_pago, v.cliente_nombre,
                v.cliente_nit, sum(l.cantidad for l in v.lineas.all()), v.total, v.devuelto, v.ganancia, v.venta_sin_costo,
                str(v.usuario or "")]
        if detallado:
            fila.append(" | ".join(f"[{l.cantidad}x] {l.nombre}" for l in v.lineas.all()))
        filas.append(fila)
    _hoja(libro, "Transacciones Detalladas" if detallado else "Lista de Transacciones", columnas, filas)
    inicio, fin = tiempo.rango_del_mes(anio, mes)
    rank = servicios.ranking(inicio, fin, limite=500)
    _hoja(libro, "Ranking", ["Producto o servicio", "Tipo", "Unidades", "Ingreso (Bs)", "Ganancia confirmada (Bs)", "Sin costo (Bs)"],
          [(f["nombre"], "Servicio" if f["es_servicio"] else "Producto", f["unidades"], f["ingreso"], f["ganancia"], f["sin_costo"])
           for f in rank["por_ingreso"]])
    return _guardar(libro)


def inventario():
    libro = Workbook()
    filas = ((p.nombre, p.compuestos, p.categoria, "Servicio" if p.es_servicio else "Producto", p.codigo_barras, p.stock, p.stock_minimo,
              p.costo, p.precio, p.costo * p.stock, "Sí" if p.activo else "No", p.id_legado or f"P{p.pk}")
             for p in Producto.objects.order_by("nombre").iterator(chunk_size=5000))
    _hoja(libro, "Inventario", ["Nombre del producto", "Compuestos activos", "Categoría", "Tipo", "Código de barras", "Stock actual", "Stock mínimo",
                                "Costo compra (Bs)", "Precio venta (Bs)", "Valor a costo (Bs)", "Activo", "ID sistema"], filas, primera=True)
    return _guardar(libro)
