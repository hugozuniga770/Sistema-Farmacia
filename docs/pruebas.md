# Pruebas y trazabilidad

- Proyecto: Sistema Farmacia · Responsable: Hugo Zúñiga
- Fecha: 30/11/2026 · Versión: v1.0
- Requisitos: [README, sección 1](../README.md#1-qué-hace) · Pendientes: [pendientes.md](pendientes.md)

## 1. Cómo se ejecutan

Las pruebas abren `Farmacia.html` en un Google Chrome sin pantalla (Playwright) y cargan un **respaldo real**, que no está en el repo (D-09). Las librerías de CDN se sirven desde `node_modules`, así que no hace falta internet después de instalarlas.

```bash
# una sola vez
pip install playwright
cd tools/prueba-chrome && npm install
# servir el repo y correr la prueba
python3 -m http.server 8765 &
python3 tools/prueba-chrome/importar_respaldo.py Farmacia.html ruta/al/respaldo.sql
```

`importar_respaldo.py` crea el PIN, entra a **SISTEMA**, sube el respaldo, espera «¡Importación Completa!» y cuenta los registros que quedaron en IndexedDB. Deja el perfil de Chrome en `tools/prueba-chrome/perfil/` (fuera de git), para que la versión siguiente se abra **sobre los mismos datos**, como pasaría en la farmacia (D-12).

`tools/analizar_respaldo.py` lee un respaldo y saca las cifras del [diagnóstico](diagnostico-2026-11-30.md), sin necesitar navegador.

## 2. Estado

| Corrida | Fecha | Resultado |
|---|---|---|
| v1.0 · restaurar el respaldo del 30/11/2026 en Google Chrome for Testing 158 sin pantalla | 30/11/2026 | **48.102 productos y 980 ventas** en IndexedDB, igual que el archivo. Tardó unos 50 s. Sin errores de la página. Repetido con `importar_respaldo.py`: mismo resultado |
| v1.1 · `probar_v11.py` sobre el perfil donde la v1.0 restauró el respaldo real | 30/11/2026 | **27 de 27 OK**: abre sin perder datos; P-01 a P-12; restaurar tarda 5 s (antes ~50 s); restaura los respaldos de la v1.0; sin errores de la página |
| v1.0 restaura un respaldo hecho por la v1.1 (vuelta atrás) | 30/11/2026 | 48.102 productos y 983 ventas, sin errores |
| v1.0 · `analizar_respaldo.py` sobre el mismo respaldo | 30/11/2026 | 48.102 productos y 980 ventas leídos, 0 líneas con error |

## 3. Trazabilidad

| Requisito | Cómo se comprueba | Estado |
|---|---|---|
| FAR-RF-18, FAR-RF-19 | `importar_respaldo.py`: restaurar y contar | Comprobado (v1.0) |
| FAR-RF-01 a 17, 20, 21 | A mano en la farmacia | Sin prueba automática; se suman en la v2.0 |
