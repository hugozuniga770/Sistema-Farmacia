"""Reglas de la caja: deciden y, si no se permite, lanzan `Rechazo`. No tocan la base."""
from decimal import Decimal

from comun.dinero import CERO, CENTAVO, bs
from comun.rechazos import NecesitaAutorizacion, Rechazo

METODOS = ("Efectivo", "QR", "Tarjeta")
DESCUENTO_MAXIMO_CAJERO = Decimal("0.10")  # P-22: un cajero descuenta hasta 10 %; más, el administrador


def numero_de_venta(momento_local):
    return momento_local.strftime("T-%Y%m%d-%H%M%S")


def verificar_turno_abierto(turno):
    if turno is None:
        raise Rechazo("La caja está cerrada: abre el turno con el monto inicial.")


def verificar_sin_turno_abierto(turno):
    if turno is not None:
        raise Rechazo("Ya hay un turno abierto: ciérralo antes de abrir otro.")


def verificar_carrito(lineas):
    if not lineas:
        raise Rechazo("Agrega al menos un producto antes de cobrar.")
    for linea in lineas:
        if not isinstance(linea["cantidad"], int) or linea["cantidad"] <= 0:
            raise Rechazo(f"La cantidad de «{linea['nombre']}» tiene que ser 1 o más.")
        if linea["precio"] < 0:
            raise Rechazo(f"El precio de «{linea['nombre']}» no puede ser negativo.")
        if not linea["nombre"].strip():
            raise Rechazo("Escribe qué es el servicio «Otro».")


def subtotal(lineas):
    return bs(sum((l["precio"] * l["cantidad"] for l in lineas), CERO))


def verificar_descuento(subtotal_venta, descuento, motivo, es_admin):
    if descuento < 0:
        raise Rechazo("El descuento no puede ser negativo.")
    if descuento > subtotal_venta:
        raise Rechazo("El descuento no puede ser mayor que el total.")
    if descuento > 0 and not (motivo or "").strip():
        raise Rechazo("Escribe el motivo del descuento.")
    if not es_admin and subtotal_venta > 0 and descuento > bs(subtotal_venta * DESCUENTO_MAXIMO_CAJERO):
        raise NecesitaAutorizacion("Un descuento de más del 10 % lo autoriza un administrador con su PIN o su código temporal.")


def verificar_precio_de_cajero(nombre, precio, precio_registrado, es_admin):
    """Un cajero puede poner precio a lo que no tiene, pero bajar un precio registrado lo autoriza un administrador."""
    if not es_admin and precio_registrado > 0 and precio < precio_registrado:
        raise NecesitaAutorizacion(f"Bajar el precio de «{nombre}» (Bs {precio_registrado:.2f}) lo autoriza un administrador con su PIN o su código temporal.")


def repartir_descuento(totales_de_linea, descuento):
    """Reparte el descuento de la venta entre las líneas, proporcional, y la suma da exacta."""
    base = sum(totales_de_linea, CERO)
    if descuento <= 0 or base <= 0:
        return [CERO for _ in totales_de_linea]
    partes = [bs(t * descuento / base) for t in totales_de_linea]
    diferencia = descuento - sum(partes, CERO)
    if partes and diferencia:
        mayor = max(range(len(partes)), key=lambda i: totales_de_linea[i])
        partes[mayor] += diferencia
    return partes


def comision(total_linea, porcentaje):
    return bs(total_linea * bs(porcentaje) / Decimal(100)) if porcentaje else CERO


def ganancia_de_linea(total_linea, costo_unitario, cantidad, es_servicio, comision_linea=CERO):
    """Devuelve (ganancia conocida, monto vendido sin costo).

    Un servicio no tiene costo de compra: su ganancia es lo cobrado menos la comisión del médico.
    Un producto sin costo cargado NO cuenta como 100 % ganancia (era el error H-01): queda aparte.
    """
    if es_servicio:
        return total_linea - comision_linea, CERO
    if costo_unitario > 0:
        return total_linea - costo_unitario * cantidad, CERO
    return CERO, total_linea


def verificar_pagos(total, pagos, recibido):
    """pagos: [(metodo, monto)]. La suma tiene que dar el total. Devuelve (metodo_resumen, cambio)."""
    if not pagos:
        raise Rechazo("Elige cómo paga el cliente.")
    for metodo, monto in pagos:
        if metodo not in METODOS:
            raise Rechazo(f"Método de pago no válido: {metodo}.")
        if monto < 0:
            raise Rechazo("Un pago no puede ser negativo.")
    pagos = [(m, x) for m, x in pagos if x > 0] or pagos[:1]
    suma = bs(sum((x for _, x in pagos), CERO))
    if len(pagos) == 1 and suma != total:
        pagos = [(pagos[0][0], total)]  # un solo método paga todo
        suma = total
    if suma != total:
        raise Rechazo(f"Los pagos suman Bs {suma:.2f} y el total es Bs {total:.2f}.")
    efectivo = bs(sum((x for m, x in pagos if m == "Efectivo"), CERO))
    cambio = CERO
    if recibido is not None and recibido > 0 and efectivo > 0:
        if recibido < efectivo:
            raise Rechazo(f"Recibiste Bs {recibido:.2f} y en efectivo se cobran Bs {efectivo:.2f}.")
        cambio = recibido - efectivo
    metodo = pagos[0][0] if len({m for m, _ in pagos}) == 1 else "Mixto"
    return metodo, pagos, cambio


def verificar_receta(necesita_receta, es_controlado, medico, numero, paciente_ci):
    if not necesita_receta:
        return
    if not (medico or "").strip() or not (numero or "").strip():
        raise Rechazo("Hay medicamentos con receta: escribe el médico y el número de receta.")
    if es_controlado and not (paciente_ci or "").strip():
        raise Rechazo("Hay un medicamento controlado: escribe el CI del paciente.")


def verificar_anulable(venta_estado):
    if venta_estado == "Anulada":
        raise Rechazo("Esta venta ya está anulada.")


def verificar_devolucion(cantidad_vendida, ya_devuelta, pedida, nombre):
    if pedida <= 0:
        return
    if pedida > cantidad_vendida - ya_devuelta:
        raise Rechazo(f"De «{nombre}» se pueden devolver como mucho {cantidad_vendida - ya_devuelta}.")


def unidades_a_reponer(descontado, devuelto_antes, devolver_ahora):
    """Vuelve al stock solo lo que salió del stock (D-11): lo devuelto se repone primero de lo descontado."""
    repuesto_antes = min(devuelto_antes, descontado)
    repuesto_despues = min(devuelto_antes + devolver_ahora, descontado)
    return max(0, repuesto_despues - repuesto_antes)


def parte_proporcional(monto, parte, total):
    if not total:
        return CERO
    return bs(monto * Decimal(parte) / Decimal(total))


def esperado_en_caja(inicial, efectivo_ventas, devoluciones_efectivo, ingresos, retiros):
    return bs(inicial + efectivo_ventas - devoluciones_efectivo + ingresos - retiros)


def verificar_monto(monto, nombre="El monto"):
    if monto is None or monto < 0:
        raise Rechazo(f"{nombre} tiene que ser 0 o más.")


def precio_distinto(precio_vendido, precio_registrado):
    """Para el aviso de precio (FAR-RF-08): sin precio registrado o vendido a otro precio."""
    return precio_registrado <= 0 or abs(precio_vendido - precio_registrado) >= CENTAVO
