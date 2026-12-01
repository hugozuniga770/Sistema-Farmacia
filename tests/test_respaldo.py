"""Migrar desde la v1.x, exportar compatible, copias de seguridad, limpieza y reportes (P-08, P-09, P-13 a P-18, P-42 a P-47)."""
import json
from decimal import Decimal

import pytest

from comun.rechazos import Rechazo
from inventario import limpieza
from inventario.models import Producto
from reportes import servicios as reportes
from respaldo import legado, servicios
from respaldo.models import CopiaSeguridad
from ventas import servicios as caja
from ventas.models import LineaVenta, PorComprar, Venta

from .conftest import PIN, producto, vender


def _items(*items):
    return json.dumps(list(items)).replace("'", "''")


# Respaldo con el formato exacto de la v1.0 (datos de ejemplo)
RESPALDO_V10 = f"""-- RESPALDO FARMACIA SENTIRSE BIEN
CREATE TABLE IF NOT EXISTS inventario (id VARCHAR(100) PRIMARY KEY, nombre VARCHAR(255));
INSERT INTO inventario VALUES ('p1', 'PARACETAMOL 500', 'ACETAMINOFENO = PARACETAMOL', 'Unidades', 'Dolor y fiebre', 0.65, 1, 20);
INSERT INTO inventario VALUES ('p2', 'CONSULTA MEDICA', '', 'Unidades', 'General', 0, 50, 0);
INSERT INTO inventario VALUES ('p3', 'SIN USO', '', 'Unidades', 'Dolor y fiebre', 0, 0, 0);
INSERT INTO inventario VALUES ('p4', 'D''ALESSANDRO JARABE', 'AMBROXOL', 'Unidades', 'Pediatria', 0, 12, 0);
INSERT INTO inventario VALUES ('p5', 'COMODIN', '', 'Unidades', 'General', 0, 0, 0);
INSERT INTO tickets VALUES ('T-20260315-101500', 1773584100000, '2026-03-15', '', '10:15:00', 52, 50.35, '', '', 'Completada', '{_items({"id": "p1", "name": "PARACETAMOL 500", "qty": 2, "price": 1, "cost": 0.65, "stock": 20}, {"id": "p2", "name": "CONSULTA MEDICA", "qty": 1, "price": 50, "cost": 0, "stock": 0})}');
INSERT INTO tickets VALUES ('T-20261130-205700', 1796086620000, '2026-11-30', '2026-11', '20:57:00', 24, 24, 'QR', 'Ticket', 'Completada', '{_items({"id": "p4", "name": "D''ALESSANDRO JARABE", "qty": 2, "price": 12, "cost": 0, "stock": 0})}');
INSERT INTO tickets VALUES ('T-20261101-090000', 1793970000000, '2026-11-01', '2026-11', '09:00:00', 5, 5, 'Efectivo', 'Recibo', 'Anulada', '{_items({"id": "p1", "name": "PARACETAMOL 500", "qty": 5, "price": 1, "cost": 0.65, "stock": 3})}');
INSERT INTO tickets VALUES ('dañado', 'esto no es una venta');
"""


def test_leer_respaldo_v10_sin_tocar_la_base():
    datos = legado.leer(RESPALDO_V10)
    assert len(datos["inventario"]) == 5 and len(datos["ventas"]) == 3
    assert datos["inventario"][3]["nombre"] == "D'ALESSANDRO JARABE"
    assert len(datos["errores"]) == 1


def test_unidades_descontadas_de_ventas_viejas():
    assert legado.unidades_descontadas({"qty": 3, "stock": 10}) == 3
    assert legado.unidades_descontadas({"qty": 3, "stock": 2}) == 2
    assert legado.unidades_descontadas({"qty": 3, "stock": 0}) == 0
    assert legado.unidades_descontadas({"qty": 3, "stockDeducted": 1}) == 1


def test_importar_respaldo_v10(admin):
    resultado = servicios.importar_legado(admin, RESPALDO_V10)
    assert (resultado["productos"], resultado["ventas"], resultado["errores"]) == (5, 3, 1)
    consulta = Producto.objects.get(id_legado="p2")
    assert consulta.es_servicio and consulta.activo
    assert not Producto.objects.get(id_legado="p3").activo  # sin precio, sin stock, nunca vendido
    assert not Producto.objects.get(id_legado="p5").activo  # COMODIN se reemplaza por «Otro servicio» (P-40)
    vieja = Venta.objects.get(numero="T-20260315-101500")
    assert (vieja.metodo_pago, vieja.documento, vieja.datos_completados) == ("Efectivo", "Ticket", True)
    assert vieja.ganancia == Decimal("50.70")  # 2×(1−0,65) + la consulta (servicio)
    sin_costo = Venta.objects.get(numero="T-20261130-205700")
    assert (sin_costo.ganancia, sin_costo.venta_sin_costo) == (Decimal("0.00"), Decimal("24.00"))
    assert sin_costo.momento.astimezone().strftime("%Y-%m") is not None
    assert LineaVenta.objects.get(venta__numero="T-20261101-090000").descontado == 3


def test_importar_con_datos_pide_reemplazar_pin_y_hace_copia(admin, dueno):
    servicios.importar_legado(admin, RESPALDO_V10)
    with pytest.raises(Rechazo, match="Reemplazar"):
        servicios.importar_legado(admin, RESPALDO_V10)
    with pytest.raises(Rechazo, match="dueño"):
        servicios.importar_legado(admin, RESPALDO_V10, reemplazar=True, pin=PIN)
    with pytest.raises(Rechazo, match="PIN"):
        servicios.importar_legado(dueno, RESPALDO_V10, reemplazar=True, pin="0000")
    servicios.importar_legado(dueno, RESPALDO_V10, reemplazar=True, pin=PIN)
    assert Producto.objects.count() == 5
    assert CopiaSeguridad.objects.filter(motivo="Antes de importar un respaldo").exists()


def test_archivo_que_no_es_respaldo_no_cambia_nada(admin, paracetamol):
    with pytest.raises(Rechazo, match="No se cambió nada"):
        servicios.importar_legado(admin, "hola\nno soy un respaldo")
    assert Producto.objects.count() == 1


def test_exportar_e_importar_da_lo_mismo(admin, turno):
    servicios.importar_legado(admin, RESPALDO_V10)
    texto = servicios.exportar_legado()
    datos = legado.leer(texto)
    assert len(datos["inventario"]) == 5 and len(datos["ventas"]) == 3 and not datos["errores"]
    assert texto.count("INSERT INTO inventario VALUES ('p4', 'D''ALESSANDRO JARABE'") == 1


def test_mes_de_las_ventas_en_hora_de_bolivia(admin):
    servicios.importar_legado(admin, RESPALDO_V10)
    noviembre = reportes.resumen_mes(2026, 11)
    assert noviembre["ventas"] == 1  # la de las 20:57 del 30/11 es de noviembre, no de diciembre (H-08)
    assert noviembre["anuladas"] == 1


def test_copia_y_restaurar_solo_el_dueno(admin, dueno, turno, paracetamol):
    vender(admin, [(paracetamol, 2)])
    copia = servicios.crear_copia(admin, "prueba")
    vender(admin, [(paracetamol, 1)])
    with pytest.raises(Rechazo, match="dueño"):
        servicios.restaurar_copia(admin, copia.pk, PIN)
    servicios.restaurar_copia(dueno, copia.pk, PIN)
    assert Venta.objects.count() == 1
    assert Producto.objects.get().stock == 8


def test_borrar_todo_solo_el_dueno_con_la_palabra_y_copia(admin, dueno, paracetamol):
    with pytest.raises(Rechazo, match="dueño"):
        servicios.borrar_todo(admin, PIN, "BORRAR")
    with pytest.raises(Rechazo, match="BORRAR"):
        servicios.borrar_todo(dueno, PIN, "borrar")
    servicios.borrar_todo(dueno, PIN, "BORRAR")
    assert not Producto.objects.exists()
    assert CopiaSeguridad.objects.filter(motivo="Antes de borrar todo").exists()


def test_copia_diaria_una_por_dia(db):
    a = servicios.copia_diaria()
    b = servicios.copia_diaria()
    assert a.pk == b.pk


def test_juntar_duplicados_identicos_suma_stock_y_repunta_ventas(admin, turno):
    a = producto("ROWACHOL", costo="4", precio="5", stock=2, compuestos="X")
    b = producto("ROWACHOL", costo="4", precio="5", stock=3, compuestos="X")
    vender(admin, [(b, 1)])
    resultado = limpieza.fusionar_identicos(admin)
    assert resultado == {"grupos": 1, "borrados": 1}
    queda = Producto.objects.get(nombre="ROWACHOL")
    assert queda.pk == b.pk and queda.stock == 4  # el que se vendió queda; 2 + (3 − 1)
    assert LineaVenta.objects.get().producto == queda
    assert PorComprar.objects.get().producto == queda


def test_completar_costo_corrige_ventas_pasadas(admin, turno):
    p = producto(costo="0", precio="10")
    venta = vender(admin, [(p, 2)])
    limpieza.completar_costo(admin, p.pk, "6")
    venta.refresh_from_db()
    assert (venta.ganancia, venta.venta_sin_costo) == (Decimal("8.00"), Decimal("0.00"))


def test_recategorizar_por_compuestos(admin):
    producto("AMOXIL", compuestos="AMOXICILINA", categoria="Dolor y fiebre")
    producto("RARO", compuestos="XYZ", categoria="Dolor y fiebre")
    limpieza.recategorizar_por_compuestos(admin)
    assert dict(Producto.objects.values_list("nombre", "categoria")) == {"AMOXIL": "Antibióticos", "RARO": "Sin clasificar"}


def test_reportes_restan_devoluciones_y_separan_sin_costo(admin, turno):
    con_costo = producto("A", costo="5", precio="10")
    sin_costo = producto("B", costo="0", precio="20")
    venta = vender(admin, [(con_costo, 2), (sin_costo, 1)])
    caja.devolver(admin, venta.pk, {venta.lineas.get(producto=con_costo).pk: 1}, PIN, "devolvió uno")
    from comun import tiempo
    hoy = tiempo.ahora()
    resumen = reportes.resumen_mes(hoy.year, hoy.month)
    assert (resumen["bruto"], resumen["ganancia"], resumen["sin_costo"]) == (Decimal("30.00"), Decimal("5.00"), Decimal("20.00"))


def test_producto_sin_nombre_queda_inactivo(admin):
    servicios.importar_legado(admin, RESPALDO_V10.replace("'SIN USO', '', 'Unidades', 'Dolor y fiebre', 0, 0, 0", "'', '', 'Unidades', 'Dolor y fiebre', 0, 3, 0"))
    sin_nombre = Producto.objects.get(id_legado="p3")
    assert sin_nombre.nombre == "(sin nombre)" and not sin_nombre.activo
