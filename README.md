# Sistema Farmacia — ERP y punto de venta de Farmacia Sentirse Bien

- Responsable: Hugo Zúñiga
- Repositorio: [hugozuniga770/Sistema-Farmacia](https://github.com/hugozuniga770/Sistema-Farmacia) (privado) · Versión: v1.1
- Tecnología: un solo archivo HTML con React 18, Tailwind y Babel (desde CDN), IndexedDB del navegador, SheetJS para Excel y respaldo en SQL
- Negocio: Farmacia Sentirse Bien, Santa Cruz, Bolivia (farmacia con consultorio: consultas, sueros, ecografías, fisioterapia y curaciones)
- Estado al 30/11/2026 (21:15): **en uso con datos reales** desde el 20/01/2026. El respaldo de hoy tiene 48.102 productos y 980 ventas (958 completadas y 22 anuladas), Bs 88.473 vendidos. Se revisaron el código y los datos ([docs/diagnostico-2026-11-30.md](docs/diagnostico-2026-11-30.md)) y Hugo aprobó 47 mejoras para la **v2.0** ([docs/pendientes.md](docs/pendientes.md)). Las 3 descartadas se registran en D-05 a D-07.
- Estado al 30/11/2026 (21:30): **v1.1** con los 12 errores del bloque A arreglados (P-01 a P-12, C-03): el PIN se verifica, anular devuelve el stock, restaurar valida el archivo y hace un respaldo previo, y el respaldo guarda todas las tablas. La base no cambia de estructura: la v1.0 puede abrir los mismos datos y restaurar los respaldos de la v1.1. 27 pruebas sobre el respaldo real.

## 1. Qué hace

Es el sistema de caja, inventario y reportes de la farmacia. Se abre con doble clic en el navegador, sin instalar nada y sin servidor. Todo lo que se registra queda guardado en el propio navegador (IndexedDB) y se puede respaldar en un archivo `.sql`.

| ID | Qué hace |
|---|---|
| FAR-RF-01 | **Caja:** busca medicamentos por nombre, código o compuesto activo, sin importar tildes ni mayúsculas, y filtra por categoría. Muestra hasta 100 resultados |
| FAR-RF-02 | Carrito: suma y resta unidades, cambia el precio de una línea y quita productos |
| FAR-RF-03 | Datos del cliente: nombre y NIT/CI («Consumidor Final» y «0» por defecto) |
| FAR-RF-04 | Método de pago (Efectivo, QR o Tarjeta) y documento (Ticket o Recibo) |
| FAR-RF-05 | **Cobrar** guarda la venta con su total y su ganancia (precio − costo, por cantidad) |
| FAR-RF-06 | Descuenta el stock de lo vendido sin dejarlo en negativo |
| FAR-RF-07 | Cada producto vendido pasa a la lista **A Comprar**, con la cantidad que hay que reponer y el **fondo de re-compra** (costo × cantidad), que se separa en caja |
| FAR-RF-08 | **Avisos de precio:** si un producto se vende a un precio distinto al registrado, o no tenía precio, queda un aviso para corregirlo |
| FAR-RF-09 | Imprime el comprobante en impresora térmica de 58 mm: **Ticket** (con el NIT de la farmacia) o **Recibo** (no fiscal) |
| FAR-RF-10 | **Inicio:** ganancia neta de hoy y total del fondo de re-compra |
| FAR-RF-11 | Marcar un producto de «A Comprar» como comprado sube su stock y lo quita de la lista |
| FAR-RF-12 | Resolver un aviso de precio: se escribe el costo y el precio de venta se sugiere solo (costo × 1,35) |
| FAR-RF-13 | **Inventario:** tabla editable en la misma fila (nombre, compuestos, stock, costo y precio); guarda al salir del campo o con Enter |
| FAR-RF-14 | Nuevo producto, con precio sugerido (costo × 1,35) y costo sugerido (precio × 0,70) que se aplican con un clic |
| FAR-RF-15 | **Reportes** por mes: ingreso bruto, ganancia neta, totales por método de pago, desglose por día y lista de ventas de cada día con su detalle |
| FAR-RF-16 | Exporta el mes a Excel: resumen financiero o reporte detallado con los productos de cada venta |
| FAR-RF-17 | Anula una venta con el PIN de administrador (verificado). Devuelve al stock lo que la venta descontó y lo descuenta de «A Comprar». Una venta anulada no cuenta en los totales |
| FAR-RF-18 | **Sistema:** descarga un respaldo `.sql` con todas las tablas (inventario, ventas, «A Comprar», avisos y configuración) que se puede subir a MySQL, MariaDB o PostgreSQL |
| FAR-RF-19 | Restaura un respaldo `.sql` de la v1.0 o la v1.1: primero lo revisa y muestra qué trae, pide el PIN y descarga un respaldo de lo actual antes de reemplazar |
| FAR-RF-20 | Zona de peligro: borra inventario y ventas con el PIN (verificado) y la palabra `BORRAR`, después de descargar un respaldo automático |
| FAR-RF-21 | La primera vez que se abre pide crear un PIN de administrador de 4 cifras |

## 2. Cómo funciona

```mermaid
flowchart LR
    U[Cajero en el navegador] -->|vende| CAJA[Caja]
    CAJA -->|venta| T[(Ventas)]
    CAJA -->|resta stock| I[(Inventario)]
    CAJA -->|reponer + fondo| R[(A Comprar)]
    CAJA -->|precio distinto| N[(Avisos de precio)]
    CAJA -->|window.print| P[Impresora térmica 58 mm]
    INI[Inicio] --> R
    INI --> N
    REP[Reportes] --> T
    REP -->|SheetJS| X[Excel]
    SIS[Sistema] -->|respaldo| SQL[archivo .sql]
    SQL -->|restaurar| SIS
    subgraph Navegador [IndexedDB: FarmaciaSentirseBienDB]
      T
      I
      R
      N
    end
```

- **No hay servidor:** el HTML carga React, Tailwind, Babel, Font Awesome y SheetJS desde internet y guarda todo en IndexedDB. Sin internet no carga la primera vez.
- **Los datos son del navegador y de la computadora donde se abrió.** Otro navegador u otra PC empieza vacío hasta que se restaura un respaldo.
- **El respaldo `.sql` es la copia de seguridad.** Si se borran los datos del navegador, solo se recupera lo que esté en un respaldo.

Detalle en [docs/arquitectura.md](docs/arquitectura.md).

## 3. Cómo se usa

1. **Abrir:** doble clic en `Farmacia.html`. Conviene usar siempre el mismo navegador (Chrome o Edge) y no cambiar el archivo de lugar.
2. **Vender:** en **CAJA**, busca el producto, tócalo para sumarlo al carrito, elige el método de pago y el documento, y toca **GENERAR & COBRAR**. Después, **IMPRIMIR**.
3. **Reponer:** en **INICIO**, la pestaña **A Comprar** dice qué comprar y cuánto dinero hay separado para eso. Al comprar, toca ✓ y el stock sube.
4. **Corregir precios:** en **INICIO → Avisos de precio**, toca **Actualizar Info** y escribe el costo.
5. **Inventario:** en **INVENTARIO**, edita cualquier celda y sal del campo para guardar.
6. **Reportes:** en **REPORTES**, elige el mes, mira el desglose por día y exporta a Excel.
7. **Respaldo:** en **SISTEMA → Descargar Archivo .SQL**. Guarda el archivo fuera de la computadora (USB, Drive).

Manual completo en [docs/manual-de-usuario.md](docs/manual-de-usuario.md).

## 4. Requisitos

- Un navegador moderno: Chrome o Edge (probado con Google Chrome).
- Internet la primera vez que se abre en cada sesión (las librerías vienen de CDN).
- Impresora térmica de 58 mm configurada como impresora del sistema, sin márgenes.

## 5. Estructura del proyecto

```
Farmacia.html               el sistema completo (interfaz, lógica y base de datos)
docs/
  arquitectura.md           cómo está hecho: tablas de IndexedDB, flujo de una venta, formato del .sql
  manual-de-usuario.md      cómo se usa cada pantalla
  diagnostico-2026-11-30.md lo que mostraron el código y los datos reales al 30/11/2026
  pendientes.md             las 47 mejoras aprobadas para la v2.0 y su estado
  decisiones.md             qué se decidió y por qué (D-xx)
  cambios.md                registro de cambios (C-xx)
  pruebas.md                cómo se prueba y resultados
  glosario.md               términos del proyecto
tools/
  analizar_respaldo.py      lee un respaldo .sql y saca las cifras del diagnóstico
  prueba-chrome/            prueba el sistema en un Chrome sin pantalla con un respaldo real
CLAUDE.md                   guía para cualquier IA que siga el proyecto
```

## 6. Lo que no se hizo o queda provisional

- **Sin servidor** (D-07): los datos viven en un solo navegador. Pasar a un servidor queda para después de la v2.0.
- **Sin fiado** (D-05): la farmacia no vende a crédito.
- **Sin envío de comprobantes por WhatsApp** (D-06).
- **Los respaldos con datos reales no se suben al repo** (D-09): tienen las ventas, los precios y los clientes del negocio.
- **Errores conocidos de la v1.0** (detalle en el [diagnóstico](docs/diagnostico-2026-11-30.md)): el PIN no se verifica; anular no devuelve el stock; la ganancia está inflada por los productos sin costo; los servicios del consultorio aparecen en «A Comprar»; el catálogo tiene 24.061 nombres repetidos. Todos tienen su mejora en [pendientes.md](docs/pendientes.md).
- **Decisiones y cambios:** [docs/decisiones.md](docs/decisiones.md) y [docs/cambios.md](docs/cambios.md).

## 7. Declaración de uso de IA

Punto de partida verificable: el diagnóstico, la lista de mejoras, las herramientas de `tools/` y esta documentación los propuso Claude (Anthropic), en claude.ai, el 30/11/2026, a partir del `Farmacia.html` v1.0 y de un respaldo real que entregó Hugo. Lo que tú revises, cambies, pruebes y subas lo cuentas en tu párrafo, solo con lo que es cierto. Guía de qué contar:

- **Qué herramienta** usaste (nombre y, si lo sabes, el modelo).
- **Para qué parte:** código, pruebas, documentación o revisión.
- **Qué hizo la IA y qué hiciste tú:** si la IA explicó, propuso o revisó, y si tú lo escribiste, lo adaptaste, lo probaste o lo subiste.
- **Que revisaste y puedes explicar** lo que lleva tu nombre.

**Hugo Zúñiga:** *(pendiente: lo escribes tú)*
