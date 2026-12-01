"""El formato .sql de la v1.0/v1.1 (documentacion/03-arquitectura.md, anexo A).

Leer: así se migran a Django los datos que estaban en el navegador.
Escribir: el sistema nuevo exporta en el mismo formato, para que la versión
HTML (`legado/Farmacia.html`) pueda abrir los datos si no hay internet.
Este módulo no toca la base: solo convierte texto <-> diccionarios.
"""
import json
import re
from decimal import Decimal, InvalidOperation

VALORES = re.compile(r"('(?:''|[^'])*'|[^',\s]+)(?=\s*,|\s*$)")


def _valores(linea):
    cuerpo = linea[linea.index("VALUES (") + 8: linea.rindex(");")]
    encontrados = VALORES.findall(cuerpo)
    if not encontrados:
        raise ValueError("sin valores")
    return [v[1:-1].replace("''", "'") if v.startswith("'") else v for v in encontrados]


def _numero(texto, por_defecto=0.0):
    try:
        return float(texto)
    except (TypeError, ValueError):
        return por_defecto


def _entero(texto, por_defecto=0):
    try:
        return int(float(texto))
    except (TypeError, ValueError):
        return por_defecto


def leer(texto):
    """Devuelve {inventario, ventas, recompra, avisos, configuracion, errores} sin tocar la base."""
    datos = {"inventario": [], "ventas": [], "recompra": [], "avisos": [], "configuracion": [], "errores": []}
    for n, linea in enumerate(texto.split("\n"), start=1):
        linea = linea.rstrip("\r")
        if not linea.startswith("INSERT INTO "):
            continue
        try:
            if linea.startswith("INSERT INTO inventario VALUES"):
                v = _valores(linea)
                if len(v) < 8:
                    raise ValueError(f"{len(v)} columnas")
                datos["inventario"].append({"id": v[0], "nombre": v[1], "compuestos": v[2], "tipo": v[3], "categoria": v[4],
                                            "costo": _numero(v[5]), "precio": _numero(v[6]), "stock": _entero(v[7])})
            elif linea.startswith("INSERT INTO tickets VALUES"):
                v = _valores(linea)
                if len(v) < 11:
                    raise ValueError(f"{len(v)} columnas")
                datos["ventas"].append({"id": v[0], "timestamp": _entero(v[1]), "fecha": v[2], "mes": v[3], "hora": v[4],
                                        "total": _numero(v[5]), "ganancia": _numero(v[6]), "metodo": v[7], "documento": v[8],
                                        "estado": v[9], "items": json.loads(v[10])})
            elif linea.startswith("INSERT INTO recompra VALUES"):
                v = _valores(linea)
                datos["recompra"].append({"id": v[0], "nombre": v[1], "cantidad": _entero(v[2]), "fondo": _numero(v[3])})
            elif linea.startswith("INSERT INTO avisos_precio VALUES"):
                v = _valores(linea)
                datos["avisos"].append({"id": v[0], "producto_id": v[1], "nombre": v[2], "precio": _numero(v[3]),
                                        "timestamp": _entero(v[4]), "veces": _entero(v[5], 1) if len(v) > 5 else 1})
            elif linea.startswith("INSERT INTO configuracion VALUES"):
                v = _valores(linea)
                datos["configuracion"].append({"id": v[0], "valor": json.loads(v[1])})
        except Exception as error:  # noqa: BLE001 — una línea dañada se informa, no frena la lectura
            datos["errores"].append({"linea": n, "motivo": str(error)[:120], "inicio": linea[:80]})
    return datos


def unidades_descontadas(item):
    """Lo que una venta vieja sacó del stock: la v1.1 lo guarda; la v1.0 guardaba el stock al vender y solo restaba si era > 0."""
    if isinstance(item.get("stockDeducted"), (int, float)):
        return int(item["stockDeducted"])
    stock = _entero(item.get("stock"))
    return min(stock, _entero(item.get("qty"))) if stock > 0 else 0


# ---- Escribir ----

def _sql(texto):
    return "'" + str(texto if texto is not None else "").replace("'", "''") + "'"


def _num(valor):
    """12.50 -> '12.5', 1.00 -> '1' (como los escribía la v1.0)."""
    try:
        numero = Decimal(str(valor if valor not in (None, "") else 0))
    except InvalidOperation:
        numero = Decimal(0)
    return f"{numero.normalize():f}" if numero else "0"


ENCABEZADO = (
    "CREATE TABLE IF NOT EXISTS inventario (id VARCHAR(100) PRIMARY KEY, nombre VARCHAR(255), compuestos VARCHAR(255), tipo VARCHAR(100), categoria VARCHAR(100), costo DECIMAL(10,2), precio DECIMAL(10,2), stock INT);\n"
    "CREATE TABLE IF NOT EXISTS tickets (id VARCHAR(100) PRIMARY KEY, timestamp BIGINT, fecha VARCHAR(20), mes_str VARCHAR(10), hora VARCHAR(20), total_bruto DECIMAL(10,2), ganancia_neta DECIMAL(10,2), metodo_pago VARCHAR(50), tipo_documento VARCHAR(50), estado VARCHAR(50), items JSON);\n"
    "CREATE TABLE IF NOT EXISTS recompra (id VARCHAR(100) PRIMARY KEY, nombre VARCHAR(255), cantidad INT, fondo DECIMAL(10,2));\n"
    "CREATE TABLE IF NOT EXISTS avisos_precio (id VARCHAR(150) PRIMARY KEY, producto_id VARCHAR(100), nombre VARCHAR(255), precio_vendido DECIMAL(10,2), timestamp BIGINT, veces INT);\n"
    "CREATE TABLE IF NOT EXISTS configuracion (id VARCHAR(100) PRIMARY KEY, valor TEXT);\n\n"
)


def escribir(inventario, ventas, recompra, avisos, generado):
    """Cada argumento es una lista de diccionarios con las claves de `leer`. Devuelve el texto .sql."""
    partes = ["-- ==========================================\n", "-- RESPALDO FARMACIA SENTIRSE BIEN (sistema v2.0, formato compatible con la v1.1)\n",
              f"-- Generado el: {generado}\n", f"-- Contenido: {len(inventario)} productos, {len(ventas)} ventas\n",
              "-- ==========================================\n\n", ENCABEZADO]
    for p in inventario:
        partes.append(f"INSERT INTO inventario VALUES ({_sql(p['id'])}, {_sql(p['nombre'])}, {_sql(p['compuestos'])}, {_sql(p['tipo'])}, "
                      f"{_sql(p['categoria'])}, {_num(p['costo'])}, {_num(p['precio'])}, {int(p['stock'])});\n")
    partes.append("\n")
    for v in ventas:
        items = json.dumps(v["items"], ensure_ascii=False)
        partes.append(f"INSERT INTO tickets VALUES ({_sql(v['id'])}, {int(v['timestamp'])}, {_sql(v['fecha'])}, {_sql(v['mes'])}, {_sql(v['hora'])}, "
                      f"{_num(v['total'])}, {_num(v['ganancia'])}, {_sql(v['metodo'])}, {_sql(v['documento'])}, {_sql(v['estado'])}, {_sql(items)});\n")
    partes.append("\n")
    for r in recompra:
        partes.append(f"INSERT INTO recompra VALUES ({_sql(r['id'])}, {_sql(r['nombre'])}, {int(r['cantidad'])}, {_num(r['fondo'])});\n")
    for a in avisos:
        partes.append(f"INSERT INTO avisos_precio VALUES ({_sql(a['id'])}, {_sql(a['producto_id'])}, {_sql(a['nombre'])}, {_num(a['precio'])}, "
                      f"{int(a['timestamp'])}, {int(a['veces'])});\n")
    return "".join(partes)
