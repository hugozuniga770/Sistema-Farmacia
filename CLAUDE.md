# CLAUDE.md — guía del proyecto (léela completa antes de tocar nada)

> Para cualquier IA (Claude, Claude Code u otra) que continúe este proyecto. Las reglas cortas están en
> [`AGENTS.md`](AGENTS.md). Después lee, en orden: `documentacion/02-requisitos.md` (qué hace y qué falta) →
> `documentacion/03-arquitectura.md` (capas, modelos y decisiones) → `documentacion/07-pruebas-y-trazabilidad.md`.
> `documentacion/08-registro-de-cambios.md` cuenta por qué cambió cada cosa.

## 1. Qué es esto

El sistema de caja, inventario y reportes de **Farmacia Sentirse Bien** (Santa Cruz, Bolivia), una farmacia con
consultorio. **v2.0: Django 6.1 + PostgreSQL (Neon) en Render**, código en GitHub. La versión anterior (un HTML con
los datos en el navegador, v1.1) está en `legado/` como plan B sin internet. En uso real desde el 20/01/2026.

- **Dueño:** Hugo (GitHub `hugozuniga770`, repo **público** `hugozuniga770/Sistema-Farmacia`). Escribe en español
  informal y rápido, con errores de tipeo. Responde siempre en español.
- **Método:** cascada (D-13). La documentación va en `documentacion/01` a `09`, como en su proyecto de reserva de salas.
- **Estilo de código:** el de UPBus y el proyecto de salas: `views.py` recibe y responde, `servicios.py` orquesta en
  transacciones, `reglas.py` decide y lanza `Rechazo("causa")` sin tocar la base.

## 2. Reglas que no se rompen

1. **Nunca se pierde un dato registrado (D-08).** Una migración que borra o vacía datos necesita el OK de Hugo.
   Las migraciones de datos tienen que poder correr dos veces sin daño.
2. **Lo que funciona tiene que seguir funcionando y mejor (D-08).** Si cambias una pantalla, todo lo que hacía antes
   tiene que seguir haciéndose igual o más rápido.
3. **`respaldo/legado.py` tiene que seguir leyendo los respaldos de la v1.0 y la v1.1**, y el respaldo que exporta la
   v2.0 tiene que poder abrirlo `legado/Farmacia.html` (plan B). Formato en `documentacion/03-arquitectura.md` §7.
4. **Perfiles (D-18, D-23, D-24):** cajero (caja, tickets y compras; lo grande con el PIN o el código temporal de un
   administrador; nunca ve costos del catálogo, ganancias ni el cuadre), administrador o gerente (todo el negocio; solo cuentas de cajeros) y dueño (todo). Chequea el permiso en
   la vista **y** en el servicio.
5. **La impresión no se toca sin probarla.** Las reglas `@media print` de `static/farmacia.css` y los 48 mm de
   `#ticket-print-area` están ajustados a la impresora térmica de 58 mm de la farmacia.
6. **Ningún respaldo, Excel ni `.env` con datos reales entra al repo (D-09).** El repo es público.
7. **Montos con `Decimal`** (`comun.dinero.bs`), **hora de Bolivia** (`comun.tiempo`).

## 3. Mapa

```
comun/         rechazos (Rechazo, SinPermiso, NoExiste, NecesitaAutorizacion), tiempo, dinero, texto, vistas (permisos), middleware
cuentas/       Usuario (rol + PIN con hash), IntentoFallido, Registro (auditoría); crear_administrador
inventario/    Producto, Lote, Movimiento; servicios (buscar, mover_stock FEFO, ajustes, conteo, lotes); limpieza.py
ventas/        Turno, Venta, LineaVenta, Pago, Devolucion, AvisoPrecio, PorComprar; servicios.cobrar es el corazón
compras/       Proveedor, Compra, LineaCompra; recibir()
clientes/      Cliente, Medico
reportes/      servicios (consultas) y excel.py
respaldo/      legado.py (formato v1.x), servicios (importar, exportar, copias, borrar), CopiaSeguridad, vistas de SISTEMA
static/caja.js la pantalla de caja (solo pantalla: las reglas están en Python)
tests/         pytest; conftest.py tiene los datos de ejemplo
tools/         analizar_respaldo.py; prueba-chrome/ (probar_django.py, probar_v11.py, importar_respaldo.py)
```

## 4. Cómo probar un cambio (D-12)

1. `python -m pytest` (y con `DATABASE_URL` de un PostgreSQL de prueba, como el CI).
2. Si toca la migración o la caja: importa un respaldo real **fuera del repo** (`python manage.py importar_respaldo`),
   levanta `runserver` y corre `tools/prueba-chrome/probar_django.py` con un administrador y un cajero.
3. Anota la corrida en `documentacion/07-pruebas-y-trazabilidad.md`.

## 5. Al terminar un cambio

- Fila nueva en `documentacion/08-registro-de-cambios.md` (C-xx) y, si se decidió algo, en la tabla de decisiones de
  `documentacion/03-arquitectura.md` §6 (D-xx).
- Requisito nuevo → `documentacion/02-requisitos.md` y su prueba en 07.
- Línea «Estado al …» y versión en el `README.md`.
