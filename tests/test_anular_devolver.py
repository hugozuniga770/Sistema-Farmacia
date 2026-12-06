"""Anular y devolver con PIN de administrador (FAR-RF-17, P-01, P-02, P-27)."""
from decimal import Decimal

import pytest

from comun.rechazos import Rechazo
from ventas import servicios as caja
from ventas.models import PorComprar, Venta

from .conftest import PIN, producto, vender


def test_pin_incorrecto_no_anula(cajero, admin, turno, paracetamol):
    venta = vender(cajero, [(paracetamol, 2)])
    with pytest.raises(Rechazo, match="PIN o código incorrecto"):
        caja.anular(cajero, venta.pk, "0000")
    venta.refresh_from_db()
    assert venta.estado == Venta.Estado.COMPLETADA


def test_anular_devuelve_lo_que_salio_del_stock_y_descuenta_a_comprar(cajero, admin, turno, paracetamol):
    venta = vender(cajero, [(paracetamol, 3)])
    caja.anular(cajero, venta.pk, PIN, "se equivocó de producto")
    paracetamol.refresh_from_db()
    venta.refresh_from_db()
    assert venta.estado == Venta.Estado.ANULADA
    assert venta.anulada_por == admin
    assert paracetamol.stock == 10
    assert not PorComprar.objects.filter(producto=paracetamol).exists()
    with pytest.raises(Rechazo, match="ya está anulada"):
        caja.anular(cajero, venta.pk, PIN)


def test_anular_no_inventa_stock_que_no_salio(admin, turno):
    p = producto(stock=1)
    venta = vender(admin, [(p, 4)])  # solo salió 1
    caja.anular(admin, venta.pk, PIN)
    p.refresh_from_db()
    assert p.stock == 1


def test_devolucion_parcial_y_luego_total(admin, turno, paracetamol):
    venta = vender(admin, [(paracetamol, 4)])
    linea = venta.lineas.get()
    dev = caja.devolver(admin, venta.pk, {linea.pk: 1}, PIN, "no lo quiso")
    venta.refresh_from_db()
    paracetamol.refresh_from_db()
    assert dev.monto == Decimal("1.00")
    assert (venta.devuelto, venta.total_neto, paracetamol.stock) == (Decimal("1.00"), Decimal("3.00"), 7)
    assert caja.resumen_turno(turno)["esperado"] == Decimal("103.00")  # 100 + 4 − 1 devuelto en efectivo
    with pytest.raises(Rechazo, match="como mucho 3"):
        caja.devolver(admin, venta.pk, {linea.pk: 5}, PIN, "otra vez")
    caja.devolver(admin, venta.pk, {linea.pk: 3}, PIN, "devolvió todo")
    venta.refresh_from_db()
    assert venta.estado == Venta.Estado.ANULADA


def test_devolucion_pide_motivo(admin, turno, paracetamol):
    venta = vender(admin, [(paracetamol, 1)])
    with pytest.raises(Rechazo, match="motivo"):
        caja.devolver(admin, venta.pk, {venta.lineas.get().pk: 1}, PIN, "")
