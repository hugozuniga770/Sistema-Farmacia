"""Reportes: mes, días, horas, ranking, comparación de meses, médicos e inventario (FAR-RF-15, P-42 a P-45).

Las ventas anuladas no cuentan. Las devoluciones se restan. La ganancia es la confirmada: los productos
sin costo cargado se muestran aparte («vendido sin costo»), porque su ganancia no se conoce (H-01).
"""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Max, Q, Sum
from django.db.models.functions import TruncMonth

from comun import tiempo
from comun.dinero import CERO, bs
from cuentas.models import Registro
from inventario.models import Producto
from ventas.models import Devolucion, LineaVenta, Pago, Turno, Venta

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


def ventas_del_mes(anio, mes):
    inicio, fin = tiempo.rango_del_mes(anio, mes)
    return Venta.objects.filter(momento__gte=inicio, momento__lt=fin)


def resumen_mes(anio, mes):
    todas = ventas_del_mes(anio, mes)
    activas = todas.filter(estado=Venta.Estado.COMPLETADA)
    datos = activas.aggregate(total=Sum("total"), devuelto=Sum("devuelto"), ganancia=Sum("ganancia"), sin_costo=Sum("venta_sin_costo"),
                              descuentos=Sum("descuento"), ventas=Count("pk"))
    por_metodo = {"Efectivo": CERO, "QR": CERO, "Tarjeta": CERO}
    for fila in Pago.objects.filter(venta__in=activas).values("metodo").annotate(m=Sum("monto")):
        por_metodo[fila["metodo"]] = por_metodo.get(fila["metodo"], CERO) + bs(fila["m"])
    bruto = bs(datos["total"]) - bs(datos["devuelto"])
    return {
        "bruto": bruto, "ganancia": bs(datos["ganancia"]), "sin_costo": bs(datos["sin_costo"]), "descuentos": bs(datos["descuentos"]),
        "devuelto": bs(datos["devuelto"]), "ventas": datos["ventas"] or 0, "por_metodo": por_metodo,
        "promedio": bs(bruto / datos["ventas"]) if datos["ventas"] else CERO,
        "anuladas": todas.filter(estado=Venta.Estado.ANULADA).count(),
        "anulado": bs(todas.filter(estado=Venta.Estado.ANULADA).aggregate(s=Sum("total"))["s"]),
    }


def por_dia(anio, mes):
    filas = defaultdict(lambda: {"bruto": CERO, "ganancia": CERO, "sin_costo": CERO, "ventas": 0, "anuladas": 0})
    for v in ventas_del_mes(anio, mes).only("momento", "estado", "total", "devuelto", "ganancia", "venta_sin_costo"):
        dia = tiempo.a_hora_local(v.momento).date()
        fila = filas[dia]
        if v.estado == Venta.Estado.ANULADA:
            fila["anuladas"] += 1
            continue
        fila["bruto"] += v.total_neto
        fila["ganancia"] += v.ganancia
        fila["sin_costo"] += v.venta_sin_costo
        fila["ventas"] += 1
    return [{"fecha": d, **f} for d, f in sorted(filas.items(), reverse=True)]


def por_hora_y_semana(anio, mes):
    horas = {h: {"ventas": 0, "bruto": CERO} for h in range(24)}
    semana = {d: {"ventas": 0, "bruto": CERO} for d in range(7)}
    for v in ventas_del_mes(anio, mes).filter(estado=Venta.Estado.COMPLETADA).only("momento", "total", "devuelto"):
        local = tiempo.a_hora_local(v.momento)
        horas[local.hour]["ventas"] += 1
        horas[local.hour]["bruto"] += v.total_neto
        semana[local.weekday()]["ventas"] += 1
        semana[local.weekday()]["bruto"] += v.total_neto
    return ([{"etiqueta": f"{h:02d}", **d} for h, d in horas.items()],
            [{"etiqueta": DIAS[d][:3], **x} for d, x in semana.items()])


def ranking(desde, hasta, limite=50):
    """Productos y servicios por unidades, ingreso y ganancia (P-43). desde/hasta: datetimes."""
    filas = {}
    lineas = (LineaVenta.objects.filter(venta__estado=Venta.Estado.COMPLETADA, venta__momento__gte=desde, venta__momento__lt=hasta)
              .only("nombre", "producto_id", "cantidad", "devuelto", "precio", "descuento", "costo", "comision", "es_servicio"))
    for l in lineas:
        clave = l.producto_id or l.nombre
        fila = filas.setdefault(clave, {"nombre": l.nombre, "producto_id": l.producto_id, "unidades": 0, "ingreso": CERO, "ganancia": CERO,
                                        "sin_costo": CERO, "es_servicio": l.es_servicio})
        vendidas = l.cantidad - l.devuelto
        if vendidas <= 0 or l.cantidad <= 0:
            continue
        ingreso = bs(l.total * Decimal(vendidas) / Decimal(l.cantidad))
        fila["unidades"] += vendidas
        fila["ingreso"] += ingreso
        if l.es_servicio:
            fila["ganancia"] += ingreso - bs(l.comision * Decimal(vendidas) / Decimal(l.cantidad))
        elif l.costo > 0:
            fila["ganancia"] += ingreso - l.costo * vendidas
        else:
            fila["sin_costo"] += ingreso
    lista = list(filas.values())
    return {
        "por_unidades": sorted(lista, key=lambda f: -f["unidades"])[:limite],
        "por_ingreso": sorted(lista, key=lambda f: -f["ingreso"])[:limite],
        "por_ganancia": sorted(lista, key=lambda f: -f["ganancia"])[:limite],
        "servicios": bs(sum((f["ingreso"] for f in lista if f["es_servicio"]), CERO)),
        "productos": bs(sum((f["ingreso"] for f in lista if not f["es_servicio"]), CERO)),
    }


def comparar_meses():
    """Todos los meses con ventas (P-44)."""
    filas = (Venta.objects.filter(estado=Venta.Estado.COMPLETADA).annotate(mes=TruncMonth("momento", tzinfo=tiempo.ZONA_HORARIA))
             .values("mes").annotate(total=Sum("total"), devuelto=Sum("devuelto"), ganancia=Sum("ganancia"), sin_costo=Sum("venta_sin_costo"),
                                     ventas=Count("pk")).order_by("mes"))
    resultado = []
    for f in filas:
        bruto = bs(f["total"]) - bs(f["devuelto"])
        resultado.append({"mes": f["mes"], "bruto": bruto, "ganancia": bs(f["ganancia"]), "sin_costo": bs(f["sin_costo"]), "ventas": f["ventas"],
                          "promedio": bs(bruto / f["ventas"]) if f["ventas"] else CERO})
    return resultado


def medicos(desde, hasta):
    """Servicios por médico y su comisión (P-38)."""
    filas = (LineaVenta.objects.filter(venta__estado=Venta.Estado.COMPLETADA, venta__momento__gte=desde, venta__momento__lt=hasta, medico__isnull=False)
             .values("medico__nombre", "medico__comision").annotate(servicios=Sum("cantidad"), comision=Sum("comision")).order_by("medico__nombre"))
    resultado = []
    for f in filas:
        ingreso = sum((l.total for l in LineaVenta.objects.filter(venta__estado=Venta.Estado.COMPLETADA, venta__momento__gte=desde,
                                                                   venta__momento__lt=hasta, medico__nombre=f["medico__nombre"])), CERO)
        resultado.append({"medico": f["medico__nombre"], "porcentaje": f["medico__comision"], "servicios": f["servicios"], "ingreso": bs(ingreso),
                          "comision": bs(f["comision"])})
    return resultado


def sin_movimiento(dias=90, ahora=None, limite=200):
    """Productos con stock que no se vendieron en `dias` días (P-45)."""
    ahora = ahora or tiempo.ahora()
    vendidos = LineaVenta.objects.filter(venta__momento__gte=ahora - timedelta(days=dias), producto__isnull=False).values("producto_id")
    return (Producto.objects.filter(stock__gt=0, es_servicio=False).exclude(pk__in=vendidos)
            .annotate(ultima=Max("lineas_venta__venta__momento")).order_by("ultima", "nombre")[:limite])


def turnos(limite=60):
    return Turno.objects.select_related("abierto_por", "cerrado_por").all()[:limite]


def auditoria(texto="", limite=300):
    consulta = Registro.objects.select_related("usuario")
    if texto:
        consulta = consulta.filter(Q(accion__icontains=texto) | Q(detalle__icontains=texto) | Q(usuario__username__icontains=texto))
    return consulta[:limite]


def escala(valores):
    """Para dibujar barras: el máximo, mínimo 1."""
    maximo = max((float(v) for v in valores), default=0)
    return maximo or 1
