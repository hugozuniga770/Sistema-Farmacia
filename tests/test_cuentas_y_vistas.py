"""Cuentas, permisos y pantallas (FAR-RF-60 a 63, P-46)."""
import json

import pytest
from django.test import Client

from comun.rechazos import Rechazo
from cuentas import servicios as cuentas
from cuentas.models import Registro

from .conftest import CLAVE, producto


def test_todo_pide_iniciar_sesion(db):
    c = Client()
    assert c.get("/caja/").status_code == 302
    assert c.get("/api/productos/?q=x", HTTP_ACCEPT="application/json").status_code == 401
    assert c.get("/salud/").status_code == 200


def test_entrar_y_bloqueo_tras_5_intentos(admin):
    c = Client()
    for _ in range(5):
        c.post("/entrar/", {"usuario": "admin", "contrasena": "mal"})
    r = c.post("/entrar/", {"usuario": "admin", "contrasena": CLAVE})
    assert "Demasiados intentos" in r.content.decode()


def test_entrar_bien(admin):
    r = Client().post("/entrar/", {"usuario": "admin", "contrasena": CLAVE})
    assert r.status_code == 302
    assert Registro.objects.filter(accion="entrar").exists()


def test_cajero_no_entra_a_reportes_ni_sistema(cliente_cajero):
    assert cliente_cajero.get("/reportes/").status_code == 302
    assert cliente_cajero.get("/sistema/").status_code == 302
    assert cliente_cajero.get("/caja/").status_code == 200


def test_no_se_desactiva_el_ultimo_dueno(dueno):
    with pytest.raises(Rechazo, match="al menos un dueño"):
        cuentas.cambiar_estado(dueno, dueno.pk, False)
    with pytest.raises(Rechazo, match="al menos un dueño"):
        cuentas.cambiar_rol(dueno, dueno.pk, "administrador")


def test_cajero_no_crea_cuentas(cajero):
    with pytest.raises(Rechazo):
        cuentas.crear_cuenta(cajero, "nuevo", "Nuevo", "cajero", "clave-segura-456")


def test_flujo_de_caja_por_la_api(cliente_admin, admin):
    p = producto()
    r = cliente_admin.post("/api/cobrar/", json.dumps({"lineas": [{"producto_id": p.pk, "cantidad": 1}], "pagos": [{"metodo": "Efectivo", "monto": "1"}]}),
                           content_type="application/json")
    assert r.status_code == 400 and "caja está cerrada" in r.json()["causa"]
    assert cliente_admin.post("/api/turno/abrir/", json.dumps({"monto_inicial": "50"}), content_type="application/json").status_code == 200
    r = cliente_admin.post("/api/cobrar/", json.dumps({"lineas": [{"producto_id": p.pk, "cantidad": 2}], "pagos": [{"metodo": "Efectivo", "monto": "2"}],
                                                       "recibido": "5"}), content_type="application/json")
    assert r.status_code == 200 and r.json()["cambio"] == "3.00"
    ticket = cliente_admin.get(r.json()["ticket"])
    assert "ticket-print-area" in ticket.content.decode() and "TOTAL Bs" in ticket.content.decode()


def test_paginas_principales_responden(cliente_admin, admin):
    producto()
    for url in ["/", "/caja/", "/caja/turno/", "/inventario/", "/inventario/nuevo/", "/inventario/costos/", "/compras/", "/clientes/",
                "/reportes/", "/reportes/?vista=graficos", "/reportes/?vista=ranking", "/reportes/?vista=meses", "/sistema/",
                "/sistema/?seccion=usuarios", "/sistema/?seccion=limpieza"]:
        assert cliente_admin.get(url).status_code == 200, url


def test_copia_diaria_solo_con_token(db, settings):
    settings.COPIA_DIARIA_TOKEN = "secreto"
    c = Client()
    assert c.post("/sistema/copia-diaria/").status_code == 403
    assert c.post("/sistema/copia-diaria/", HTTP_X_TOKEN="otro").status_code == 403
    assert c.post("/sistema/copia-diaria/", HTTP_X_TOKEN="secreto").status_code == 200
