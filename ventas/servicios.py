"""Servicios de la caja: cobrar, anular, devolver, turnos, avisos y «A Comprar»."""
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum

from clientes import servicios as clientes
from clientes.models import Medico
from comun import tiempo
from comun.dinero import CERO, bs, entero
from comun.rechazos import NoExiste, Rechazo
from cuentas.reglas import verificar_es_administrador
from cuentas.servicios import autorizar, registrar
from inventario import servicios as inventario
from inventario.models import Movimiento, Producto

from . import reglas
from .models import AvisoPrecio, Devolucion, LineaDevolucion, LineaVenta, MovimientoCaja, Pago, PorComprar, Turno, Venta


# ---- Turnos (P-19) ----

def turno_abierto():
    return Turno.objects.filter(cerrado_en__isnull=True).order_by("-abierto_en").first()


@transaction.atomic
def abrir_turno(usuario, monto_inicial, ahora=None):
    reglas.verificar_sin_turno_abierto(turno_abierto())
    monto = bs(monto_inicial, None)
    reglas.verificar_monto(monto, "El monto inicial")
    turno = Turno.objects.create(abierto_en=ahora or tiempo.ahora(), abierto_por=usuario, monto_inicial=monto)
    registrar(usuario, "abrir_turno", f"Bs {monto}")
    return turno


def ultimo_cierre():
    return Turno.objects.filter(cerrado_en__isnull=False).select_related("cerrado_por").order_by("-cerrado_en").first()


def ventas_del_turno(turno):
    """Los tickets del turno, para que la cajera los revise antes de cerrar."""
    return (Venta.objects.filter(turno=turno).select_related("usuario").prefetch_related("lineas", "pagos").order_by("-momento"))


def resumen_turno(turno):
    ventas = Venta.objects.filter(turno=turno, estado=Venta.Estado.COMPLETADA)
    por_metodo = {m: CERO for m in reglas.METODOS}
    for fila in Pago.objects.filter(venta__in=ventas).values("metodo").annotate(monto=Sum("monto")):
        por_metodo[fila["metodo"]] = bs(fila["monto"])
    devoluciones = Devolucion.objects.filter(turno=turno)
    dev_efectivo = bs(devoluciones.filter(metodo="Efectivo").aggregate(s=Sum("monto"))["s"])
    ingresos = bs(turno.movimientos.filter(tipo=MovimientoCaja.Tipo.INGRESO).aggregate(s=Sum("monto"))["s"])
    retiros = bs(turno.movimientos.filter(tipo=MovimientoCaja.Tipo.RETIRO).aggregate(s=Sum("monto"))["s"])
    return {
        "ventas": ventas.count(),
        "por_metodo": por_metodo,
        "total": bs(sum(por_metodo.values(), CERO)),
        "devoluciones": bs(devoluciones.aggregate(s=Sum("monto"))["s"]),
        "devoluciones_efectivo": dev_efectivo,
        "ingresos": ingresos,
        "retiros": retiros,
        "esperado": reglas.esperado_en_caja(turno.monto_inicial, por_metodo["Efectivo"], dev_efectivo, ingresos, retiros),
    }


@transaction.atomic
def movimiento_caja(usuario, tipo, monto, motivo, ahora=None):
    turno = turno_abierto()
    reglas.verificar_turno_abierto(turno)
    monto = bs(monto, None)
    if monto is None or monto <= 0:
        raise Rechazo("El monto tiene que ser mayor a 0.")
    if not (motivo or "").strip():
        raise Rechazo("Escribe el motivo.")
    if tipo not in MovimientoCaja.Tipo.values:
        raise Rechazo("Tipo no válido.")
    mov = MovimientoCaja.objects.create(turno=turno, momento=ahora or tiempo.ahora(), tipo=tipo, monto=monto, motivo=motivo.strip()[:200], usuario=usuario)
    registrar(usuario, f"caja_{tipo}", f"Bs {monto}: {motivo}")
    return mov


@transaction.atomic
def cerrar_turno(usuario, contado, notas="", ahora=None):
    turno = turno_abierto()
    reglas.verificar_turno_abierto(turno)
    contado = bs(contado, None)
    reglas.verificar_monto(contado, "Lo contado")
    resumen = resumen_turno(turno)
    turno.cerrado_en = ahora or tiempo.ahora()
    turno.cerrado_por = usuario
    turno.esperado = resumen["esperado"]
    turno.contado = contado
    turno.diferencia = contado - resumen["esperado"]
    turno.notas = (notas or "").strip()
    turno.save()
    registrar(usuario, "cerrar_turno", f"esperado Bs {turno.esperado}, contado Bs {contado}, diferencia Bs {turno.diferencia}")
    return turno


# ---- Cobrar ----

def _leer_lineas(lineas_datos):
    """Convierte lo que manda la caja en líneas con el producto leído de la base EN ESTE MOMENTO (H-15)."""
    ids = [l.get("producto_id") for l in lineas_datos if l.get("producto_id")]
    productos = {p.pk: p for p in Producto.objects.select_for_update().filter(pk__in=ids)}
    medicos = {m.pk: m for m in Medico.objects.filter(pk__in=[l.get("medico_id") for l in lineas_datos if l.get("medico_id")])}
    lineas = []
    for dato in lineas_datos:
        producto = productos.get(entero(dato.get("producto_id"), None)) if dato.get("producto_id") else None
        if dato.get("producto_id") and producto is None:
            raise NoExiste("Un producto del carrito ya no existe: quítalo y vuelve a agregarlo.")
        nombre = producto.nombre if producto else ("Otro: " + (dato.get("nombre") or "").strip()).strip()
        if not producto and nombre == "Otro:":
            nombre = ""
        lineas.append({
            "producto": producto,
            "nombre": nombre,
            "cantidad": entero(dato.get("cantidad"), 0),
            "precio": bs(dato.get("precio"), None) if dato.get("precio") not in (None, "") else (producto.precio if producto else CERO),
            "es_servicio": producto.es_servicio if producto else True,
            "medico": medicos.get(entero(dato.get("medico_id"), None)),
        })
    for linea in lineas:
        if linea["precio"] is None:
            raise Rechazo(f"El precio de «{linea['nombre']}» no es válido.")
    return lineas


def _crear_venta_con_numero_unico(datos_venta, momento_local):
    """P-04: si ya existe una venta con ese número (mismo segundo), agrega -2, -3..."""
    base = reglas.numero_de_venta(momento_local)
    for intento in range(1, 60):
        numero = base if intento == 1 else f"{base}-{intento}"
        try:
            with transaction.atomic():
                return Venta.objects.create(numero=numero, **datos_venta)
        except IntegrityError:
            continue
    raise Rechazo("No se pudo numerar la venta. Intenta de nuevo.")


@transaction.atomic
def cobrar(usuario, datos, ahora=None):
    """Guarda la venta, descuenta stock, suma a «A Comprar», deja avisos de precio y recuerda al cliente."""
    ahora = ahora or tiempo.ahora()
    turno = turno_abierto()
    reglas.verificar_turno_abierto(turno)
    lineas = _leer_lineas(datos.get("lineas") or [])
    reglas.verificar_carrito(lineas)

    # Lo grande que hace un cajero lo autoriza un administrador con su PIN o su código temporal (perfiles, P-46, D-23)
    autorizador = autorizar(datos["pin_autoriza"], usuario, "venta con descuento o precio menor", ahora) if datos.get("pin_autoriza") else None
    puede = getattr(usuario, "es_administrador", False) or autorizador is not None
    for linea in lineas:
        if linea["producto"]:
            reglas.verificar_precio_de_cajero(linea["nombre"], linea["precio"], linea["producto"].precio, puede)
    subtotal = reglas.subtotal(lineas)
    descuento = bs(datos.get("descuento"))
    motivo_descuento = (datos.get("descuento_motivo") or "").strip()
    reglas.verificar_descuento(subtotal, descuento, motivo_descuento, puede)
    total = subtotal - descuento
    pagos_datos = [(p.get("metodo"), bs(p.get("monto"))) for p in (datos.get("pagos") or [])]
    metodo, pagos, cambio = reglas.verificar_pagos(total, pagos_datos, bs(datos.get("recibido"), None))

    receta = datos.get("receta") or {}
    necesita = any(l["producto"] and (l["producto"].requiere_receta or l["producto"].controlado) for l in lineas)
    controlado = any(l["producto"] and l["producto"].controlado for l in lineas)
    reglas.verificar_receta(necesita, controlado, receta.get("medico"), receta.get("numero"), receta.get("paciente_ci"))

    cliente_nombre = (datos.get("cliente_nombre") or "").strip() or "Consumidor Final"
    cliente_nit = (datos.get("cliente_nit") or "").strip() or "0"
    cliente = clientes.recordar(cliente_nit, cliente_nombre)
    documento = datos.get("documento") if datos.get("documento") in Venta.Documento.values else Venta.Documento.TICKET

    descuentos = reglas.repartir_descuento([l["precio"] * l["cantidad"] for l in lineas], descuento)
    ganancia_total, sin_costo_total = CERO, CERO
    for linea, parte in zip(lineas, descuentos):
        linea["descuento"] = parte
        total_linea = linea["precio"] * linea["cantidad"] - parte
        linea["costo"] = linea["producto"].costo if linea["producto"] else CERO
        linea["comision"] = reglas.comision(total_linea, linea["medico"].comision) if (linea["medico"] and linea["es_servicio"]) else CERO
        ganancia, sin_costo = reglas.ganancia_de_linea(total_linea, linea["costo"], linea["cantidad"], linea["es_servicio"], linea["comision"])
        ganancia_total += ganancia
        sin_costo_total += sin_costo

    efectivo = sum((m for metodo_pago, m in pagos if metodo_pago == "Efectivo"), CERO)
    venta = _crear_venta_con_numero_unico({
        "momento": ahora, "documento": documento, "cliente": cliente, "cliente_nombre": cliente_nombre[:200], "cliente_nit": cliente_nit[:30],
        "subtotal": subtotal, "descuento": descuento, "descuento_motivo": motivo_descuento[:200], "total": total,
        "ganancia": bs(ganancia_total), "venta_sin_costo": bs(sin_costo_total), "metodo_pago": metodo,
        "recibido": bs(datos.get("recibido")) if efectivo > 0 else CERO, "cambio": cambio,
        "receta_medico": (receta.get("medico") or "").strip()[:150], "receta_numero": (receta.get("numero") or "").strip()[:60],
        "receta_paciente_ci": (receta.get("paciente_ci") or "").strip()[:30], "usuario": usuario, "turno": turno,
        "autorizada_por": autorizador,
    }, tiempo.a_hora_local(ahora))
    Pago.objects.bulk_create([Pago(venta=venta, metodo=m, monto=x) for m, x in pagos])

    for linea in lineas:
        producto = linea["producto"]
        descontado = 0
        if producto and not producto.es_servicio:
            descontado = inventario.reglas.unidades_a_descontar(producto.stock, linea["cantidad"])
            if descontado:
                producto = inventario.mover_stock(producto, -descontado, Movimiento.Tipo.VENTA, usuario, referencia=venta.numero, ahora=ahora)
            _sumar_a_comprar(producto, linea["cantidad"], linea["costo"] * linea["cantidad"])
            if reglas.precio_distinto(linea["precio"], producto.precio):
                _avisar_precio(producto, linea["precio"], ahora)
        LineaVenta.objects.create(
            venta=venta, producto=producto, nombre=linea["nombre"][:255], cantidad=linea["cantidad"], precio=linea["precio"],
            descuento=linea["descuento"], costo=linea["costo"], comision=linea["comision"], es_servicio=linea["es_servicio"],
            descontado=descontado, medico=linea["medico"], categoria=(producto.categoria if producto else "Servicios"),
        )
    registrar(usuario, "venta", f"{venta.numero} Bs {total} ({metodo})" + (f", descuento Bs {descuento}: {motivo_descuento}" if descuento else "")
              + (f", autorizó {autorizador.username}" if autorizador else ""))
    return venta


def _sumar_a_comprar(producto, cantidad, fondo):
    item, _ = PorComprar.objects.select_for_update().get_or_create(producto=producto)
    item.cantidad += cantidad
    item.fondo = bs(item.fondo + fondo)
    item.save()


def _restar_de_comprar(producto, cantidad, fondo):
    item = PorComprar.objects.select_for_update().filter(producto=producto).first()
    if not item:
        return
    item.cantidad -= cantidad
    item.fondo = max(CERO, bs(item.fondo - fondo))
    if item.cantidad <= 0:
        item.delete()
    else:
        item.save()


def _avisar_precio(producto, precio_vendido, ahora):
    aviso = AvisoPrecio.objects.select_for_update().filter(producto=producto).first()
    if aviso:
        aviso.precio_vendido, aviso.veces, aviso.actualizado = precio_vendido, aviso.veces + 1, ahora
        aviso.save()
    else:
        AvisoPrecio.objects.create(producto=producto, precio_vendido=precio_vendido, actualizado=ahora)


# ---- Anular y devolver ----

def obtener_venta(venta_id):
    venta = Venta.objects.filter(pk=venta_id).first() or Venta.objects.filter(numero=str(venta_id)).first()
    if not venta:
        raise NoExiste("La venta no existe.")
    return venta


def _devolver_lineas(venta, cantidades, usuario, autorizo, motivo, tipo_movimiento, ahora):
    """Devuelve unidades de líneas de la venta. cantidades: {linea_id: cantidad}. Devuelve el monto devuelto."""
    total_monto = CERO
    filas = []
    for linea in venta.lineas.select_for_update().all():
        pedida = cantidades.get(linea.pk, 0)
        reglas.verificar_devolucion(linea.cantidad, linea.devuelto, pedida, linea.nombre)
        if pedida <= 0:
            continue
        monto = reglas.parte_proporcional(linea.total, pedida, linea.cantidad)
        reponer = reglas.unidades_a_reponer(linea.descontado, linea.devuelto, pedida)
        if linea.producto_id and reponer:
            inventario.mover_stock(linea.producto, reponer, tipo_movimiento, usuario, referencia=venta.numero, motivo=motivo, ahora=ahora)
        if linea.producto_id and not linea.es_servicio:
            _restar_de_comprar(linea.producto, pedida, linea.costo * pedida)
        ganancia, sin_costo = reglas.ganancia_de_linea(monto, linea.costo, pedida, linea.es_servicio,
                                                      reglas.parte_proporcional(linea.comision, pedida, linea.cantidad))
        venta.ganancia -= ganancia
        venta.venta_sin_costo -= sin_costo
        linea.devuelto += pedida
        linea.save(update_fields=["devuelto"])
        total_monto += monto
        filas.append((linea, pedida, monto))
    return total_monto, filas


@transaction.atomic
def anular(usuario, venta_id, pin, motivo="", ahora=None):
    """Con el PIN o el código temporal de un administrador (FAR-RF-17, D-23). Devuelve lo que salió del stock y lo descuenta de «A Comprar» (P-02)."""
    ahora = ahora or tiempo.ahora()
    venta = Venta.objects.select_for_update().get(pk=obtener_venta(venta_id).pk)
    autorizo = autorizar(pin, usuario, f"anular {venta.numero}", ahora)
    reglas.verificar_anulable(venta.estado)
    pendientes = {l.pk: l.cantidad - l.devuelto for l in venta.lineas.all() if l.cantidad - l.devuelto > 0}
    monto, _ = _devolver_lineas(venta, pendientes, usuario, autorizo, motivo or "Anulación", Movimiento.Tipo.ANULACION, ahora)
    turno = turno_abierto()
    efectivo = bs(venta.pagos.filter(metodo="Efectivo").aggregate(s=Sum("monto"))["s"])
    if turno and venta.turno_id and venta.turno_id != turno.pk and efectivo > 0:
        # El efectivo de esa venta ya se contó en otro turno: sale de la caja de hoy
        MovimientoCaja.objects.create(turno=turno, momento=ahora, tipo=MovimientoCaja.Tipo.RETIRO, usuario=usuario,
                                      monto=min(efectivo, monto), motivo=f"Anulación de {venta.numero}")
    venta.estado = Venta.Estado.ANULADA
    venta.anulada_en, venta.anulada_por, venta.motivo_anulacion = ahora, autorizo, (motivo or "").strip()[:200]
    venta.save()
    registrar(usuario, "anular", f"{venta.numero} (autorizó {autorizo.username}){': ' + motivo if motivo else ''}")
    return venta


@transaction.atomic
def devolver(usuario, venta_id, cantidades, pin, motivo, metodo="Efectivo", ahora=None):
    """Devolución parcial (P-27): repone stock, descuenta «A Comprar» y saca el dinero de la caja del turno."""
    ahora = ahora or tiempo.ahora()
    if not (motivo or "").strip():
        raise Rechazo("Escribe el motivo de la devolución.")
    venta = Venta.objects.select_for_update().get(pk=obtener_venta(venta_id).pk)
    autorizo = autorizar(pin, usuario, f"devolución {venta.numero}", ahora)
    reglas.verificar_anulable(venta.estado)
    cantidades = {entero(k): entero(v) for k, v in (cantidades or {}).items() if entero(v) > 0}
    if not cantidades:
        raise Rechazo("Elige qué y cuánto se devuelve.")
    monto, filas = _devolver_lineas(venta, cantidades, usuario, autorizo, motivo, Movimiento.Tipo.DEVOLUCION, ahora)
    turno = turno_abierto()
    if metodo == "Efectivo":
        reglas.verificar_turno_abierto(turno)
    devolucion = Devolucion.objects.create(venta=venta, momento=ahora, usuario=usuario, autorizo=autorizo, turno=turno,
                                           metodo=metodo if metodo in reglas.METODOS else "Efectivo", monto=monto, motivo=motivo.strip()[:200])
    LineaDevolucion.objects.bulk_create([LineaDevolucion(devolucion=devolucion, linea=l, cantidad=c, monto=m) for l, c, m in filas])
    venta.devuelto += monto
    if all(l.devuelto >= l.cantidad for l in venta.lineas.all()):
        venta.estado = Venta.Estado.ANULADA
        venta.anulada_en, venta.anulada_por, venta.motivo_anulacion = ahora, autorizo, f"Devolución total: {motivo.strip()}"[:200]
    venta.save()
    registrar(usuario, "devolucion", f"{venta.numero} Bs {monto} (autorizó {autorizo.username}): {motivo}")
    return devolucion


# ---- Avisos de precio y «A Comprar» (Inicio) ----

def avisos():
    return AvisoPrecio.objects.select_related("producto").all()


@transaction.atomic
def resolver_aviso(usuario, aviso_id, costo, precio):
    verificar_es_administrador(usuario)
    aviso = AvisoPrecio.objects.select_related("producto").filter(pk=aviso_id).first()
    if not aviso:
        raise NoExiste("El aviso ya no existe.")
    costo, precio = bs(costo, None), bs(precio, None)
    if costo is None or precio is None or costo < 0 or precio < 0:
        raise Rechazo("Escribe el costo y el precio (0 o más).")
    producto = aviso.producto
    anterior = (producto.costo, producto.precio)
    producto.costo, producto.precio = costo, precio
    producto.save(update_fields=["costo", "precio"])
    aviso.delete()
    registrar(usuario, "resolver_aviso", f"{producto.nombre}: costo {anterior[0]} -> {costo}, precio {anterior[1]} -> {precio}")
    return producto


@transaction.atomic
def ignorar_aviso(usuario, aviso_id):
    AvisoPrecio.objects.filter(pk=aviso_id).delete()
    registrar(usuario, "ignorar_aviso", str(aviso_id))


def por_comprar():
    return PorComprar.objects.select_related("producto").filter(cantidad__gt=0)


@transaction.atomic
def marcar_comprado(usuario, item_id, cantidad=None, costo=None, ahora=None):
    """El ✓ de Inicio (FAR-RF-11): sube el stock y quita de la lista. Opcional: cantidad y costo reales."""
    item = PorComprar.objects.select_for_update().select_related("producto").filter(pk=item_id).first()
    if not item:
        raise NoExiste("Ese producto ya no está en la lista.")
    cantidad = entero(cantidad, item.cantidad) if cantidad not in (None, "") else item.cantidad
    if cantidad <= 0:
        raise Rechazo("La cantidad comprada tiene que ser mayor a 0.")
    producto = item.producto
    if costo not in (None, ""):
        nuevo_costo = bs(costo, None)
        if nuevo_costo is None or nuevo_costo < 0:
            raise Rechazo("El costo no es válido.")
        if nuevo_costo != producto.costo:
            producto.costo = nuevo_costo
            producto.save(update_fields=["costo"])
    inventario.mover_stock(producto, cantidad, Movimiento.Tipo.COMPRA, usuario, referencia="A Comprar", ahora=ahora)
    if cantidad >= item.cantidad:
        item.delete()
    else:
        item.fondo = bs(item.fondo * (item.cantidad - cantidad) / item.cantidad)
        item.cantidad -= cantidad
        item.save()
    registrar(usuario, "marcar_comprado", f"{producto.nombre}: {cantidad} u.")
    return producto


# ---- Consultas ----

def ventas_del_dia(fecha):
    inicio, fin = tiempo.rango_del_dia(fecha)
    return Venta.objects.filter(momento__gte=inicio, momento__lt=fin)


def ganancia_de_hoy(hoy=None):
    ventas = ventas_del_dia(hoy or tiempo.hoy()).filter(estado=Venta.Estado.COMPLETADA)
    datos = ventas.aggregate(ganancia=Sum("ganancia"), total=Sum("total"), devuelto=Sum("devuelto"), sin_costo=Sum("venta_sin_costo"))
    return {k: bs(v) for k, v in datos.items()} | {"ventas": ventas.count()}


def historial_de_cliente(cliente):
    return cliente.ventas.prefetch_related("lineas").order_by("-momento")[:200]


def buscar_ventas(texto, fecha=None):
    """Tickets para la pantalla TICKETS. Sin texto, los del día (hoy por defecto); con texto, de cualquier día:
    por número, NIT/CI, nombre del cliente o producto vendido (la cajera tiene que encontrar qué vendió para una devolución)."""
    texto = (texto or "").strip()
    ventas = Venta.objects.select_related("usuario").prefetch_related("lineas")
    if texto:
        ids = (Venta.objects.filter(Q(numero__icontains=texto) | Q(cliente_nit__icontains=texto) | Q(cliente_nombre__icontains=texto)
                                    | Q(lineas__nombre__icontains=texto)).values("pk").distinct())
        return ventas.filter(pk__in=ids).order_by("-momento")[:100]
    inicio, fin = tiempo.rango_del_dia(fecha or tiempo.hoy())
    return ventas.filter(momento__gte=inicio, momento__lt=fin).order_by("-momento")[:300]
