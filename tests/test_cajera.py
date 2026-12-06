"""Lo que hace la cajera sin llamar al administrador: compras, tickets y cierre de caja (FAR-RF-70 a 74, D-24)."""
import json
from decimal import Decimal

import pytest

from comun.rechazos import Rechazo, SinPermiso
from compras import servicios as compras
from compras.models import Compra
from inventario.models import Lote
from ventas import servicios as caja

from .conftest import momento, producto, vender


# ---- Compras (D-24) ----

def test_la_cajera_carga_y_recibe_una_factura_sin_tocar_precios(cajero, paracetamol):
    compra = compras.crear_compra(cajero, "Importadora Ejemplo", "9640", [
        {"producto_id": paracetamol.pk, "cantidad": 50, "costo": "0.70", "lote": "E07250602", "vence": "2028-05-31"}])
    compras.recibir(cajero, compra.pk, actualizar_precio=True)  # aunque lo pida, ella no sube precios
    paracetamol.refresh_from_db()
    compra.refresh_from_db()
    assert compra.estado == Compra.Estado.RECIBIDA and compra.usuario == cajero
    assert (paracetamol.stock, paracetamol.costo, paracetamol.precio) == (60, Decimal("0.70"), Decimal("1.00"))
    assert Lote.objects.get(producto=paracetamol).numero == "E07250602"


def test_producto_nuevo_desde_la_compra_toma_el_precio_sugerido_al_recibir(cajero):
    nuevo = compras.producto_nuevo(cajero, {"nombre": "ceftriaxona 1 gr x 1 vial", "presentacion": "Vial"})
    assert (nuevo.nombre, nuevo.stock, nuevo.precio) == ("CEFTRIAXONA 1 GR X 1 VIAL", 0, Decimal("0"))
    compra = compras.crear_compra(cajero, "", "", [{"producto_id": nuevo.pk, "cantidad": 50, "costo": "7.37", "lote": "", "vence": ""}])
    compras.recibir(cajero, compra.pk)
    nuevo.refresh_from_db()
    assert (nuevo.stock, nuevo.costo, nuevo.precio) == (50, Decimal("7.37"), Decimal("9.95"))  # 7,37 × 1,35


def test_producto_nuevo_con_precio_y_sin_duplicados(cajero, paracetamol):
    nuevo = compras.producto_nuevo(cajero, {"nombre": "Ibusec 600", "precio": "1.50"})
    assert nuevo.precio == Decimal("1.50")
    with pytest.raises(Rechazo, match="ya existe"):
        compras.producto_nuevo(cajero, {"nombre": "paracetamol  500 mg"})
    with pytest.raises(Rechazo, match="nombre"):
        compras.producto_nuevo(cajero, {"nombre": "x"})


def test_el_pedido_desde_a_comprar_sigue_siendo_del_administrador(cajero):
    with pytest.raises(SinPermiso):
        compras.pedido_desde_a_comprar(cajero)


def test_pantallas_de_compras_para_la_cajera(cliente_cajero, paracetamol):
    assert cliente_cajero.get("/compras/").status_code == 200
    assert cliente_cajero.get("/compras/nueva/").status_code == 200
    r = cliente_cajero.post("/compras/producto-nuevo/", json.dumps({"nombre": "Metformina 850 mg x 100 tab"}),
                            content_type="application/json")
    assert r.status_code == 200 and r.json()["producto"]["nombre"] == "METFORMINA 850 MG X 100 TAB"
    detalle = cliente_cajero.post("/compras/nueva/", {"proveedor": "Prov", "factura": "1", "producto_id": [paracetamol.pk], "cantidad": ["2"],
                                                       "costo": ["0.70"], "lote": [""], "vence": [""]})
    hecha = Compra.objects.get(factura="1")
    assert detalle.status_code == 302
    pagina = cliente_cajero.get(f"/compras/{hecha.pk}/").content.decode()
    assert "costo actual Bs 0.65" not in pagina and "actualizar_precio" not in pagina


# ---- Tickets ----

def test_tickets_muestra_los_de_hoy_y_busca_por_producto(cliente_cajero, cajero, admin, turno, paracetamol):
    vieja = caja.cobrar(cajero, {"lineas": [{"producto_id": paracetamol.pk, "cantidad": 1}], "pagos": [{"metodo": "Efectivo", "monto": "0"}]},
                        ahora=momento(2026, 11, 20, 10))
    hoy = vender(cajero, [(paracetamol, 2)])
    pagina = cliente_cajero.get("/ventas/").content.decode()
    assert hoy.numero in pagina and vieja.numero not in pagina and "PARACETAMOL" in pagina
    assert "cobrados" not in pagina  # la cajera no ve la suma del día (arqueo a ciegas)
    busqueda = cliente_cajero.get("/ventas/?q=paracet").content.decode()
    assert hoy.numero in busqueda and vieja.numero in busqueda
    dia = cliente_cajero.get("/ventas/?fecha=2026-11-20").content.decode()
    assert vieja.numero in dia and hoy.numero not in dia


def test_el_administrador_ve_lo_cobrado_del_dia(cliente_admin, admin, turno, paracetamol):
    vender(admin, [(paracetamol, 2)])
    assert "Bs 2.00 cobrados" in cliente_admin.get("/ventas/").content.decode()


# ---- Cierre de caja ----

def test_la_cajera_revisa_las_ventas_del_turno_y_cierra_a_ciegas(cliente_cajero, cajero, turno, paracetamol):
    venta = vender(cajero, [(paracetamol, 3)])
    pagina = cliente_cajero.get("/caja/turno/").content.decode()
    assert venta.numero in pagina and "Ventas de este turno (1)" in pagina and "Debería haber" not in pagina
    r = cliente_cajero.post("/caja/turno/", {"accion": "cerrar", "contado": "103", "notas": ""}, follow=True)
    texto = r.content.decode()
    assert "El administrador ve el cuadre" in texto and "Faltan" not in texto
    turno.refresh_from_db()
    assert turno.diferencia == Decimal("0") and turno.cerrado_por == cajero


def test_el_inicio_del_administrador_muestra_el_ultimo_cierre(cliente_admin, cajero, turno, paracetamol):
    vender(cajero, [(paracetamol, 3)])
    caja.cerrar_turno(cajero, "100")
    pagina = cliente_admin.get("/").content.decode()
    assert "Último cierre de caja" in pagina and "Faltan Bs 3.00" in pagina


def test_los_montos_van_con_punto_en_los_campos_de_numero(cliente_admin, admin, paracetamol):
    """Con «0,70» el navegador deja vacío el <input type="number"> y la compra no se podía recibir (C-09)."""
    compra = compras.crear_compra(admin, "", "", [{"producto_id": paracetamol.pk, "cantidad": 2, "costo": "0.70", "lote": "", "vence": ""}])
    assert 'value="0.70"' in cliente_admin.get(f"/compras/{compra.pk}/").content.decode()
    assert 'value="1.00"' in cliente_admin.get(f"/inventario/{paracetamol.pk}/").content.decode()


def test_el_precio_de_venta_de_la_compra_cambia_el_precio_y_no_el_costo(cajero, paracetamol):
    """C-10: el costo sugiere un precio, pero el precio escrito no toca el costo; vacío deja el precio como estaba."""
    otro = producto_suelto = producto("IBUSEC 600", costo="40", precio="60")
    compra = compras.crear_compra(cajero, "", "", [
        {"producto_id": paracetamol.pk, "cantidad": 10, "costo": "0.70", "precio_venta": "90", "lote": "", "vence": ""},
        {"producto_id": otro.pk, "cantidad": 1, "costo": "46.08", "precio_venta": "", "lote": "", "vence": ""}])
    compras.recibir(cajero, compra.pk)
    paracetamol.refresh_from_db()
    producto_suelto.refresh_from_db()
    assert (paracetamol.costo, paracetamol.precio) == (Decimal("0.70"), Decimal("90.00"))
    assert (producto_suelto.costo, producto_suelto.precio) == (Decimal("46.08"), Decimal("60.00"))
    with pytest.raises(Rechazo, match="precio de venta"):
        compras.crear_compra(cajero, "", "", [{"producto_id": paracetamol.pk, "cantidad": 1, "costo": "1", "precio_venta": "abc"}])


def test_el_formulario_de_compra_guarda_el_precio_de_venta(cliente_cajero, paracetamol):
    cliente_cajero.post("/compras/nueva/", {"proveedor": "", "factura": "PV-1", "producto_id": [paracetamol.pk], "cantidad": ["2"],
                                             "costo": ["0.70"], "precio_venta": ["1.20"], "lote": [""], "vence": [""]})
    linea = Compra.objects.get(factura="PV-1").lineas.get()
    assert linea.precio_venta == Decimal("1.20") and linea.costo == Decimal("0.70")
    assert 'value="1.20"' in cliente_cajero.get(f"/compras/{linea.compra_id}/").content.decode()
