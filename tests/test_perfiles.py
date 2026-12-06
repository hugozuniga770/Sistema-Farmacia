"""Los tres perfiles (pedido de Hugo, 30/11/2026): cajero, administrador o gerente, y dueño (FAR-RF-60 a 66)."""
import json
from decimal import Decimal

import pytest

from comun.rechazos import NecesitaAutorizacion, SinPermiso
from cuentas import servicios as cuentas
from cuentas.models import Usuario
from ventas import servicios as caja

from .conftest import PIN, producto, vender


@pytest.mark.parametrize("url", ["/", "/inventario/", "/clientes/", "/reportes/", "/sistema/"])  # compras sí: D-24
def test_cajero_solo_ve_la_caja(cliente_cajero, url):
    r = cliente_cajero.get(url)
    assert r.status_code == 302 and r["Location"].endswith("/caja/")


def test_cajero_ve_caja_turno_y_tickets(cliente_cajero, admin):
    for url in ["/caja/", "/caja/turno/", "/ventas/"]:
        assert cliente_cajero.get(url).status_code == 200, url


def test_cajero_no_ve_costos(cliente_cajero, cliente_admin):
    producto("PARACETAMOL")
    assert "costo" not in cliente_cajero.get("/api/productos/?q=paracetamol").json()["productos"][0]
    assert "costo" in cliente_admin.get("/api/productos/?q=paracetamol").json()["productos"][0]


def test_cajero_no_ve_la_ganancia_de_una_venta_ni_el_cuadre(cliente_cajero, cajero, admin, turno):
    venta = vender(cajero, [(producto(), 1)])
    assert "Ganancia" not in cliente_cajero.get(f"/ventas/{venta.pk}/").content.decode()
    assert "Debería haber" not in cliente_cajero.get("/caja/turno/").content.decode()


def test_cajero_que_baja_un_precio_necesita_el_pin(cajero, admin, turno):
    p = producto(precio="10", costo="5")
    with pytest.raises(NecesitaAutorizacion, match="Bajar el precio"):
        vender(cajero, [(p, 1, "8")])
    venta = vender(cajero, [(p, 1, "8")], pin_autoriza=PIN)
    assert venta.autorizada_por == admin
    sin_precio = producto("SIN PRECIO", precio="0")
    assert vender(cajero, [(sin_precio, 1, "7")]).total == Decimal("7.00")  # poner precio a lo que no tiene, sí puede


def test_descuento_alto_de_cajero_con_pin(cajero, admin, turno):
    p = producto(precio="100", costo="50")
    with pytest.raises(NecesitaAutorizacion):
        vender(cajero, [(p, 1)], descuento="20", descuento_motivo="convenio")
    assert vender(cajero, [(p, 1)], descuento="20", descuento_motivo="convenio", pin_autoriza=PIN).total == Decimal("80.00")


def test_la_caja_pide_autorizacion_por_la_api(cliente_cajero, admin, turno):
    p = producto(precio="10")
    cuerpo = {"lineas": [{"producto_id": p.pk, "cantidad": 1, "precio": "5"}], "pagos": [{"metodo": "QR", "monto": "5"}]}
    r = cliente_cajero.post("/api/cobrar/", json.dumps(cuerpo), content_type="application/json")
    assert r.status_code == 403 and r.json()["autorizacion"] is True
    cuerpo["pin_autoriza"] = PIN
    assert cliente_cajero.post("/api/cobrar/", json.dumps(cuerpo), content_type="application/json").status_code == 200


def test_administrador_maneja_solo_cajeros(admin):
    cuentas.crear_cuenta(admin, "caja2", "Caja 2", "cajero", "clave-segura-456")
    with pytest.raises(SinPermiso, match="solo las maneja el dueño"):
        cuentas.crear_cuenta(admin, "gerente2", "Gerente 2", "administrador", "clave-segura-456")
    with pytest.raises(SinPermiso):
        cuentas.cambiar_rol(admin, admin.pk, "dueno")


def test_dueno_maneja_los_tres_perfiles(dueno, admin, cajero):
    gerente = cuentas.crear_cuenta(dueno, "gerente", "Gerente", "administrador", "clave-segura-456", pin="4321")
    assert gerente.es_administrador and not gerente.es_dueno
    cuentas.cambiar_rol(dueno, cajero.pk, "administrador")
    cajero.refresh_from_db()
    assert cajero.es_administrador
    cuentas.cambiar_estado(dueno, admin.pk, False)
    admin.refresh_from_db()
    assert not admin.is_active


def test_el_pin_del_dueno_tambien_autoriza(cajero, dueno, turno):
    venta = vender(cajero, [(producto(), 1)])
    assert caja.anular(cajero, venta.pk, "9999").anulada_por == dueno


def test_solo_el_dueno_ve_la_zona_de_peligro(cliente_admin, cliente_dueno):
    assert "Zona de Peligro" not in cliente_admin.get("/sistema/").content.decode()
    assert "Zona de Peligro" in cliente_dueno.get("/sistema/").content.decode()


def test_primer_despliegue_crea_al_dueno(db):
    cuenta, creada = cuentas.asegurar_administrador("hugo", "clave-segura-789")
    assert creada and cuenta.rol == Usuario.Rol.DUENO and cuenta.is_superuser
    assert cuentas.asegurar_administrador("otro", "clave-segura-789") == (cuenta, False)
