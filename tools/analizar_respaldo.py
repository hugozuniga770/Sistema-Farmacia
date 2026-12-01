#!/usr/bin/env python3
"""Lee un respaldo .sql del Sistema Farmacia y muestra las cifras del diagnóstico.

Uso:  python3 tools/analizar_respaldo.py ruta/al/respaldo.sql

No modifica el archivo ni necesita navegador. Entiende el formato de la v1.0
(INSERT INTO inventario VALUES (...); e INSERT INTO tickets VALUES (...);).
"""
import collections
import datetime
import json
import re
import sys

# Mismo patrón que usa Farmacia.html para restaurar: textos entre comillas simples
# (con '' como comilla escapada) o valores sueltos sin comillas.
VALOR = re.compile(r"('(?:''|[^'])*'|[^',\s]+)(?=\s*,|\s*$)")
SERVICIO = re.compile(r"^\s*(CONSULTA|COLOCACI[OÓ]N|ECOGRAF|SESI[OÓ]N|CURACI[OÓ]N|NEBULIZACI|COMODIN)", re.I)


def valores(linea):
    cuerpo = linea[linea.index("VALUES (") + 8 : linea.rindex(");")]
    return [v[1:-1].replace("''", "'") if v.startswith("'") else v for v in VALOR.findall(cuerpo)]


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def main(ruta):
    inventario, ventas, errores = [], [], 0
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            try:
                if linea.startswith("INSERT INTO inventario"):
                    inventario.append(valores(linea))
                elif linea.startswith("INSERT INTO tickets"):
                    v = valores(linea)
                    v[10] = json.loads(v[10])
                    ventas.append(v)
            except Exception:  # una línea dañada no frena el análisis; se cuenta
                errores += 1

    print(f"Productos: {len(inventario)} · Ventas: {len(ventas)} · Líneas con error: {errores}")
    if not inventario or not ventas:
        return

    print("\n== Inventario")
    print("Sin costo:", sum(1 for r in inventario if num(r[5]) == 0))
    print("Sin precio:", sum(1 for r in inventario if num(r[6]) == 0))
    print("Con stock > 0:", sum(1 for r in inventario if num(r[7]) > 0))
    print("Valor del stock a costo: Bs", round(sum(num(r[5]) * max(0, num(r[7])) for r in inventario), 2))
    nombres = collections.Counter(r[1].strip().upper() for r in inventario)
    print("Nombres repetidos (copias de más):", sum(c - 1 for c in nombres.values() if c > 1))
    print("Categorías más usadas:", collections.Counter(r[4] for r in inventario).most_common(10))

    print("\n== Ventas")
    print("Estados:", dict(collections.Counter(v[9] for v in ventas)))
    print("Métodos de pago:", dict(collections.Counter(v[7] or "(vacío)" for v in ventas)))
    print("Sin mes guardado:", sum(1 for v in ventas if not v[3]))
    activas = [v for v in ventas if v[9] != "Anulada"]
    bruto = sum(num(v[5]) for v in activas)
    neto = sum(num(v[6]) for v in activas)
    print(f"Período: {min(v[2] for v in ventas)} a {max(v[2] for v in ventas)}")
    print(f"Vendido: Bs {bruto:.2f} · Ganancia que muestra el sistema: Bs {neto:.2f}")
    print("Anulado: Bs", round(sum(num(v[5]) for v in ventas if v[9] == "Anulada"), 2))

    por_mes = collections.defaultdict(lambda: [0.0, 0.0, 0])
    for v in activas:
        m = por_mes[v[3] or (v[2][:7] + " (sin mes guardado)")]
        m[0] += num(v[5]); m[1] += num(v[6]); m[2] += 1
    for mes in sorted(por_mes):
        b, n, c = por_mes[mes]
        print(f"  {mes}: Bs {b:.2f} vendido · Bs {n:.2f} ganancia · {c} ventas")

    lineas = [i for v in activas for i in v[10]]
    sin_costo = [i for i in lineas if num(i.get("cost")) == 0]
    print(f"\nLíneas vendidas: {len(lineas)} · sin costo: {len(sin_costo)} "
          f"(Bs {sum(num(i.get('price')) * num(i.get('qty')) for i in sin_costo):.2f})")
    print("Líneas con cantidad <= 0:", sum(1 for i in lineas if num(i.get("qty")) <= 0))

    unidades, ingreso = collections.Counter(), collections.Counter()
    for i in lineas:
        unidades[i.get("name")] += num(i.get("qty"))
        ingreso[i.get("name")] += num(i.get("price")) * num(i.get("qty"))
    servicios = sum(v for k, v in ingreso.items() if k and SERVICIO.search(k))
    print(f"Servicios del consultorio: Bs {servicios:.2f} ({servicios / bruto * 100:.1f} % de lo vendido)")
    print("Más vendidos (unidades):", unidades.most_common(8))
    print("Más ingreso:", [(k, round(v)) for k, v in ingreso.most_common(8)])

    horas = collections.Counter(v[4][:2] for v in activas)
    print("Ventas por hora:", sorted(horas.items()))
    dias = collections.Counter(datetime.date.fromisoformat(v[2]).weekday() for v in activas)
    nombres_dia = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
    print("Ventas por día:", {nombres_dia[d]: c for d, c in sorted(dias.items())})


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python3 tools/analizar_respaldo.py ruta/al/respaldo.sql")
    main(sys.argv[1])
