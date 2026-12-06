"""Datos comunes de las pruebas. Son de ejemplo: nunca datos reales de la farmacia (D-09)."""
from datetime import datetime
from decimal import Decimal

import pytest
from django.test import Client

from comun.tiempo import ZONA_HORARIA
from cuentas.models import Usuario
from inventario.models import Producto
from ventas import servicios as caja

CLAVE = "clave-segura-123"
PIN = "1234"


@pytest.fixture
def admin(db):
    u = Usuario(username="admin", nombre="Administradora", rol=Usuario.Rol.ADMINISTRADOR, is_staff=True)
    u.set_password(CLAVE)
    u.poner_pin(PIN)
    u.save()
    return u


@pytest.fixture
def dueno(db):
    u = Usuario(username="hugo", nombre="Hugo", rol=Usuario.Rol.DUENO, is_staff=True, is_superuser=True)
    u.set_password(CLAVE)
    u.poner_pin("9999")
    u.save()
    return u


@pytest.fixture
def cajero(db):
    u = Usuario(username="cajero", nombre="Cajero", rol=Usuario.Rol.CAJERO)
    u.set_password(CLAVE)
    u.save()
    return u


@pytest.fixture
def turno(admin):
    return caja.abrir_turno(admin, "100")


def producto(nombre="PARACETAMOL 500 MG", costo="0.65", precio="1.00", stock=10, **extra):
    p = Producto(nombre=nombre, costo=Decimal(costo), precio=Decimal(precio), stock=stock, **extra)
    p.save()
    return p


@pytest.fixture
def paracetamol(db):
    return producto(compuestos="ACETAMINOFENO = PARACETAMOL")


@pytest.fixture
def consulta(db):
    return producto("CONSULTA MEDICA", costo="0", precio="50", stock=0, es_servicio=True)


def vender(usuario, lineas, metodo="Efectivo", **extra):
    """lineas: [(producto, cantidad)] o [(producto, cantidad, precio)]."""
    datos = {"lineas": [{"producto_id": l[0].pk, "cantidad": l[1], "precio": str(l[2]) if len(l) > 2 else None} for l in lineas],
             "pagos": [{"metodo": metodo, "monto": "0"}], **extra}
    return caja.cobrar(usuario, datos)


@pytest.fixture
def cliente_admin(admin):
    c = Client()
    c.force_login(admin)
    return c


@pytest.fixture
def cliente_dueno(dueno):
    c = Client()
    c.force_login(dueno)
    return c


@pytest.fixture
def cliente_cajero(cajero):
    c = Client()
    c.force_login(cajero)
    return c


def momento(anio, mes, dia, hora=12, minuto=0, segundo=0):
    return datetime(anio, mes, dia, hora, minuto, segundo, tzinfo=ZONA_HORARIA)


@pytest.fixture(autouse=True)
def _cache_limpia():
    """Los intentos fallidos de autorizar viven en la caché: cada prueba empieza de cero."""
    from django.core.cache import cache
    cache.clear()
    yield
    cache.clear()
