"""Código temporal del administrador para autorizar a la cajera (FAR-RF-67 a 69, D-23)."""
from datetime import timedelta
from decimal import Decimal

import pytest

from comun import tiempo
from comun.rechazos import Rechazo, SinPermiso
from cuentas import servicios as cuentas
from cuentas.models import CodigoTemporal
from ventas import servicios as caja
from ventas.models import Venta

from .conftest import PIN, momento, producto, vender


def test_el_codigo_tiene_6_cifras_es_el_mismo_hasta_usarse_y_vence_al_terminar_el_dia(admin):
    ahora = momento(2026, 12, 5, 9, 30)
    codigo = cuentas.codigo_vigente(admin, ahora)
    assert len(codigo.codigo) == 6 and codigo.codigo.isdigit()
    assert cuentas.codigo_vigente(admin, ahora + timedelta(hours=2)).pk == codigo.pk
    assert tiempo.a_hora_local(codigo.vence).strftime("%d/%m %H:%M:%S") == "05/12 23:59:59"
    otro_dia = cuentas.codigo_vigente(admin, momento(2026, 12, 6, 8))
    assert otro_dia.pk != codigo.pk


def test_la_cajera_devuelve_con_el_codigo_y_el_codigo_sirve_una_sola_vez(cajero, admin, turno, paracetamol):
    venta = vender(cajero, [(paracetamol, 3)])
    linea = venta.lineas.get()
    codigo = cuentas.codigo_vigente(admin)
    devolucion = caja.devolver(cajero, venta.pk, {linea.pk: 1}, codigo.codigo, "no lo quiso")
    assert devolucion.autorizo == admin
    codigo.refresh_from_db()
    assert codigo.usado_por == cajero and codigo.usado_en and venta.numero in codigo.uso
    with pytest.raises(Rechazo, match="ya usado o vencido"):
        caja.devolver(cajero, venta.pk, {linea.pk: 1}, codigo.codigo, "otra vez")
    nuevo = cuentas.codigo_vigente(admin)
    assert nuevo.pk != codigo.pk  # al usarse, el administrador ve otro


def test_un_codigo_vencido_no_sirve(cajero, admin, turno, paracetamol):
    venta = vender(cajero, [(paracetamol, 1)])
    codigo = cuentas.codigo_vigente(admin, momento(2026, 12, 4, 10))  # de ayer
    with pytest.raises(Rechazo, match="ya usado o vencido"):
        caja.anular(cajero, venta.pk, codigo.codigo)
    venta.refresh_from_db()
    assert venta.estado == Venta.Estado.COMPLETADA


def test_cambiar_codigo_anula_el_anterior(cajero, admin, turno, paracetamol):
    venta = vender(cajero, [(paracetamol, 1)])
    viejo = cuentas.codigo_vigente(admin)
    nuevo = cuentas.cambiar_codigo(admin)
    assert nuevo.codigo != "" and nuevo.pk != viejo.pk
    with pytest.raises(Rechazo):
        caja.anular(cajero, venta.pk, viejo.codigo)
    caja.anular(cajero, venta.pk, nuevo.codigo, "se equivocó")
    venta.refresh_from_db()
    assert venta.estado == Venta.Estado.ANULADA and venta.anulada_por == admin


def test_si_la_operacion_falla_el_codigo_no_se_gasta(cajero, admin, turno, paracetamol):
    venta = vender(cajero, [(paracetamol, 1)])
    codigo = cuentas.codigo_vigente(admin)
    with pytest.raises(Rechazo, match="Elige qué"):
        caja.devolver(cajero, venta.pk, {}, codigo.codigo, "nada marcado")
    codigo.refresh_from_db()
    assert codigo.usado_en is None


def test_el_cajero_no_tiene_codigo(cajero):
    with pytest.raises(SinPermiso):
        cuentas.codigo_vigente(cajero)


def test_descuento_grande_de_la_cajera_con_codigo(cajero, admin, turno):
    p = producto("JARABE", costo="40", precio="100")
    codigo = cuentas.codigo_vigente(admin)
    venta = vender(cajero, [(p, 1)], descuento="20", descuento_motivo="convenio", pin_autoriza=codigo.codigo)
    assert venta.total == Decimal("80.00") and venta.autorizada_por == admin


def test_cinco_fallos_bloquean_hasta_el_pin_correcto(cajero, admin, turno, paracetamol):
    venta = vender(cajero, [(paracetamol, 1)])
    for _ in range(5):
        with pytest.raises(Rechazo):
            caja.anular(cajero, venta.pk, "123456")
    with pytest.raises(Rechazo, match="Demasiados intentos"):
        caja.anular(cajero, venta.pk, PIN)


def test_el_pin_sigue_sirviendo(cajero, admin, turno, paracetamol):
    venta = vender(cajero, [(paracetamol, 1)])
    caja.anular(cajero, venta.pk, PIN)
    venta.refresh_from_db()
    assert venta.estado == Venta.Estado.ANULADA


def test_las_copias_de_seguridad_no_aceptan_codigo(dueno, admin):
    codigo = cuentas.codigo_vigente(admin)
    with pytest.raises(Rechazo, match="PIN incorrecto"):
        cuentas.autorizar_con_pin(codigo.codigo, dueno)
    assert CodigoTemporal.objects.get(pk=codigo.pk).usado_en is None


def test_pantallas_del_codigo(cliente_admin, cliente_cajero, admin):
    pagina = cliente_admin.get("/codigo/")
    codigo = CodigoTemporal.objects.get(admin=admin, usado_en__isnull=True, anulado=False)
    assert pagina.status_code == 200 and codigo.codigo in pagina.content.decode()
    assert codigo.codigo in cliente_admin.get("/").content.decode()  # también en el Inicio
    cliente_admin.post("/codigo/", {"accion": "cambiar"})
    assert CodigoTemporal.objects.get(pk=codigo.pk).anulado
    assert cliente_cajero.get("/codigo/").status_code == 302
