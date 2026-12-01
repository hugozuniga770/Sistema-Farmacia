"""Caja: cobrar, stock, «A Comprar», avisos, pagos, descuentos, receta y turno (FAR-RF-01 a 09, P-04, P-10 a P-12, P-19 a P-22, P-29, P-37, P-40)."""
from decimal import Decimal

import pytest

from comun.rechazos import Rechazo
from ventas import servicios as caja
from ventas.models import AvisoPrecio, PorComprar, Venta

from .conftest import momento, producto, vender


def test_cobrar_guarda_venta_descuenta_stock_y_suma_a_comprar(admin, turno, paracetamol):
    venta = vender(admin, [(paracetamol, 3)])
    paracetamol.refresh_from_db()
    assert venta.total == Decimal("3.00")
    assert paracetamol.stock == 7
    linea = venta.lineas.get()
    assert linea.descontado == 3
    item = PorComprar.objects.get(producto=paracetamol)
    assert (item.cantidad, item.fondo) == (3, Decimal("1.95"))
    assert venta.ganancia == Decimal("1.05")
    assert paracetamol.movimientos.get().cantidad == -3


def test_stock_nunca_queda_negativo_y_se_puede_vender_sin_stock(admin, turno):
    p = producto(stock=2)
    venta = vender(admin, [(p, 5)])
    p.refresh_from_db()
    assert p.stock == 0
    assert venta.lineas.get().descontado == 2  # D-11: solo se anota lo que salió del stock


def test_servicio_no_descuenta_stock_ni_va_a_comprar_y_cuenta_como_ganancia(admin, turno, consulta):
    venta = vender(admin, [(consulta, 1)])
    assert not PorComprar.objects.exists()
    assert venta.ganancia == Decimal("50.00")
    assert venta.venta_sin_costo == 0


def test_producto_sin_costo_no_cuenta_como_ganancia(admin, turno):
    p = producto(costo="0", precio="8")
    venta = vender(admin, [(p, 2)])
    assert venta.ganancia == 0  # era el error H-01: antes contaba como 100 % ganancia
    assert venta.venta_sin_costo == Decimal("16.00")


def test_un_solo_aviso_por_producto_vendido_a_otro_precio(admin, turno, paracetamol):
    vender(admin, [(paracetamol, 1, "1.50")])
    vender(admin, [(paracetamol, 1, "2.00")])
    aviso = AvisoPrecio.objects.get(producto=paracetamol)
    assert (aviso.veces, aviso.precio_vendido) == (2, Decimal("2.00"))


def test_dos_ventas_en_el_mismo_segundo_no_se_pisan(admin, turno, paracetamol):
    ahora = momento(2026, 11, 30, 20, 57, 0)
    datos = {"lineas": [{"producto_id": paracetamol.pk, "cantidad": 1}], "pagos": [{"metodo": "Efectivo", "monto": "1"}]}
    a = caja.cobrar(admin, datos, ahora=ahora)
    b = caja.cobrar(admin, datos, ahora=ahora)
    assert a.numero == "T-20261130-205700"
    assert b.numero == "T-20261130-205700-2"


def test_pago_mixto_tiene_que_sumar_el_total(admin, turno, paracetamol):
    datos = {"lineas": [{"producto_id": paracetamol.pk, "cantidad": 10}], "pagos": [{"metodo": "Efectivo", "monto": "4"}, {"metodo": "QR", "monto": "5"}]}
    with pytest.raises(Rechazo, match="suman"):
        caja.cobrar(admin, datos)
    datos["pagos"][1]["monto"] = "6"
    venta = caja.cobrar(admin, datos)
    assert venta.metodo_pago == "Mixto"
    assert sorted((p.metodo, p.monto) for p in venta.pagos.all()) == [("Efectivo", Decimal("4.00")), ("QR", Decimal("6.00"))]


def test_vuelto(admin, turno, paracetamol):
    venta = vender(admin, [(paracetamol, 7)], recibido="10")
    assert venta.cambio == Decimal("3.00")
    with pytest.raises(Rechazo, match="Recibiste"):
        vender(admin, [(paracetamol, 7)], recibido="5")


def test_descuento_de_cajero_hasta_10_por_ciento(cajero, turno):
    p = producto(precio="100", costo="50")
    with pytest.raises(Rechazo, match="10 %"):
        vender(cajero, [(p, 1)], descuento="15", descuento_motivo="cliente frecuente")
    with pytest.raises(Rechazo, match="motivo"):
        vender(cajero, [(p, 1)], descuento="5")
    venta = vender(cajero, [(p, 1)], descuento="10", descuento_motivo="cliente frecuente")
    assert (venta.total, venta.ganancia) == (Decimal("90.00"), Decimal("40.00"))


def test_receta_obligatoria_para_controlados(admin, turno):
    p = producto("CLONAZEPAM 2MG", precio="20", costo="10", requiere_receta=True, controlado=True)
    with pytest.raises(Rechazo, match="receta"):
        vender(admin, [(p, 1)])
    with pytest.raises(Rechazo, match="CI del paciente"):
        vender(admin, [(p, 1)], receta={"medico": "Dra. Rojas", "numero": "R-1"})
    venta = vender(admin, [(p, 1)], receta={"medico": "Dra. Rojas", "numero": "R-1", "paciente_ci": "1234567"})
    assert venta.receta_paciente_ci == "1234567"


def test_sin_turno_abierto_no_se_cobra(admin, paracetamol):
    with pytest.raises(Rechazo, match="caja está cerrada"):
        vender(admin, [(paracetamol, 1)])


def test_otro_servicio_obliga_a_escribir_que_fue(admin, turno):
    with pytest.raises(Rechazo, match="Otro"):
        caja.cobrar(admin, {"lineas": [{"producto_id": None, "nombre": "", "cantidad": 1, "precio": "10"}], "pagos": [{"metodo": "QR", "monto": "10"}]})
    venta = caja.cobrar(admin, {"lineas": [{"producto_id": None, "nombre": "toma de presión", "cantidad": 1, "precio": "10"}], "pagos": [{"metodo": "QR", "monto": "10"}]})
    linea = venta.lineas.get()
    assert (linea.nombre, linea.es_servicio) == ("Otro: toma de presión", True)


def test_cantidad_cero_o_negativa_se_rechaza(admin, turno, paracetamol):
    with pytest.raises(Rechazo, match="cantidad"):
        vender(admin, [(paracetamol, 0)])


def test_cliente_con_nit_se_recuerda(admin, turno, paracetamol):
    vender(admin, [(paracetamol, 1)], cliente_nombre="Juana Pérez", cliente_nit="555123")
    from clientes.servicios import buscar_por_nit
    assert buscar_por_nit("555123").nombre == "Juana Pérez"
    assert buscar_por_nit("0") is None


def test_comision_del_medico_se_resta_de_la_ganancia(admin, turno, consulta):
    from clientes.models import Medico
    medico = Medico.objects.create(nombre="Dr. Vaca", comision=Decimal("40"))
    venta = caja.cobrar(admin, {"lineas": [{"producto_id": consulta.pk, "cantidad": 1, "medico_id": medico.pk}], "pagos": [{"metodo": "Efectivo", "monto": "50"}]})
    assert venta.lineas.get().comision == Decimal("20.00")
    assert venta.ganancia == Decimal("30.00")


def test_turno_esperado_y_cierre_con_diferencia(admin, turno, paracetamol):
    vender(admin, [(paracetamol, 10)])  # Bs 10 en efectivo
    vender(admin, [(paracetamol, 5)], metodo="QR")
    caja.movimiento_caja(admin, "retiro", "3", "pago de agua")
    resumen = caja.resumen_turno(turno)
    assert resumen["esperado"] == Decimal("107.00")  # 100 + 10 − 3; el QR no entra a la caja
    cerrado = caja.cerrar_turno(admin, "105")
    assert cerrado.diferencia == Decimal("-2.00")
    assert caja.turno_abierto() is None
