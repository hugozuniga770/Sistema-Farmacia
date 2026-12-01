"""Inventario: búsqueda, ajustes con kardex, lotes por vencimiento, alternativas, mínimos y compras (FAR-RF-13, P-17, P-28, P-30 a P-35)."""
from datetime import date
from decimal import Decimal

import pytest

from compras import servicios as compras
from comun.rechazos import Rechazo, SinPermiso
from inventario import reglas, servicios
from inventario.models import Lote, Movimiento
from ventas.models import PorComprar

from .conftest import producto, vender


def test_busca_sin_tildes_ni_mayusculas_y_solo_activos(db):
    producto("IBUPROFENO 400 MG", compuestos="IBUPROFENO")
    producto("ÁCIDO FÓLICO", compuestos="ACIDO FOLICO")
    producto("VIEJO SIN PRECIO", precio="0", stock=0, activo=False)
    assert [p.nombre for p in servicios.buscar("acido folico")] == ["ÁCIDO FÓLICO"]
    assert [p.nombre for p in servicios.buscar("ibu 400")] == ["IBUPROFENO 400 MG"]
    assert not list(servicios.buscar("viejo"))
    assert list(servicios.buscar("viejo", solo_activos=False))


def test_busca_por_codigo_de_barras(db):
    p = producto(codigo_barras="7790001234567")
    assert servicios.por_codigo("7790001234567") == p


def test_ajuste_pide_motivo_y_queda_en_el_kardex(admin, paracetamol):
    with pytest.raises(Rechazo, match="motivo"):
        servicios.ajustar_stock(admin, paracetamol.pk, 8, "")
    servicios.ajustar_stock(admin, paracetamol.pk, 8, "Roto o dañado")
    mov = paracetamol.movimientos.get()
    assert (mov.tipo, mov.cantidad, mov.stock_resultante, mov.motivo) == (Movimiento.Tipo.AJUSTE, -2, 8, "Roto o dañado")


def test_cajero_no_edita_precios(cajero, paracetamol):
    with pytest.raises(SinPermiso):
        servicios.editar_campo(cajero, paracetamol.pk, "precio", "5")


def test_se_vende_primero_lo_que_vence_antes(admin, turno):
    p = producto(stock=0)
    servicios.agregar_lote(admin, p.pk, "B", date(2027, 6, 1), 5)
    servicios.agregar_lote(admin, p.pk, "A", date(2027, 1, 1), 5)
    vender(admin, [(p, 7)])
    lotes = {l.numero: l.cantidad for l in Lote.objects.filter(producto=p)}
    assert lotes == {"A": 0, "B": 3}


def test_estado_de_vencimiento():
    hoy = date(2026, 12, 1)
    assert reglas.estado_de_vencimiento(date(2026, 11, 30), hoy) == "vencido"
    assert reglas.estado_de_vencimiento(date(2026, 12, 20), hoy) == 30
    assert reglas.estado_de_vencimiento(date(2027, 2, 15), hoy) == 90
    assert reglas.estado_de_vencimiento(date(2028, 1, 1), hoy) is None


def test_alternativas_por_compuesto_con_stock(db):
    sin_stock = producto("PANADOL", stock=0, compuestos="ACETAMINOFENO = PARACETAMOL")
    con_stock = producto("PARACETAMOL GENERICO", stock=5, compuestos="ACETAMINOFENO")
    producto("TACHIFLU", stock=5, compuestos="ACETAMINOFENO + CLORFENAMINA")
    assert servicios.alternativas(sin_stock.pk) == [con_stock]


def test_minimo_sugerido():
    assert reglas.minimo_sugerido(60, 60, 14) == 14
    assert reglas.minimo_sugerido(0) == 0


def test_conteo_fisico_ajusta_solo_lo_distinto(admin, paracetamol):
    otro = producto("OTRO", stock=3)
    assert servicios.conteo_fisico(admin, {paracetamol.pk: "10", otro.pk: "1"}) == 1
    otro.refresh_from_db()
    assert otro.stock == 1


def test_recibir_compra_sube_stock_costo_lote_y_descuenta_a_comprar(admin, turno, paracetamol):
    vender(admin, [(paracetamol, 4)])
    pedido = compras.pedido_desde_a_comprar(admin, "Distribuidora Sur")
    linea = pedido.lineas.get()
    compras.recibir(admin, pedido.pk, [{"producto_id": paracetamol.pk, "cantidad": 10, "costo": "0.70", "lote": "L1", "vence": "2027-05-31"}], "F-99")
    paracetamol.refresh_from_db()
    assert (paracetamol.stock, paracetamol.costo) == (16, Decimal("0.70"))
    assert Lote.objects.get(producto=paracetamol).vence == date(2027, 5, 31)
    assert not PorComprar.objects.exists()
    assert linea.cantidad == 4
    with pytest.raises(Rechazo, match="ya se recibió"):
        compras.recibir(admin, pedido.pk)


def test_categoria_canonica_y_por_compuestos():
    assert reglas.categoria_canonica("Pediatria") == reglas.categoria_canonica("Pediatría") == "Pediatría"
    assert reglas.categoria_canonica("VITAMINAS Y MINERALES") == reglas.categoria_canonica("Vitaminas")
    assert reglas.categoria_por_compuestos("AMOXICILINA") == "Antibióticos"
    assert reglas.categoria_por_compuestos("ACETAMINOFENO + CLORFENAMINA") == "Antigripales"
    assert reglas.categoria_por_compuestos("IBUPROFENO") == "Dolor y fiebre"
    assert reglas.categoria_por_compuestos("") is None


def test_parece_servicio():
    assert reglas.parece_servicio("CONSULTA ESPECIALISTA")
    assert reglas.parece_servicio("COLOCACION DE SUERO")
    assert not reglas.parece_servicio("SUERO FISIOLOGICO 1LT")
