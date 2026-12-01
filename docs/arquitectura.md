# Arquitectura

- Proyecto: Sistema Farmacia · Responsable: Hugo Zúñiga
- Fecha: 30/11/2026 · Versión: v1.0
- Relacionados: [README](../README.md) · [Decisiones](decisiones.md) · [Glosario](glosario.md)

## 1. Piezas

| Pieza | Para qué | De dónde viene |
|---|---|---|
| React 18 (UMD) | Pantallas y estado | `unpkg.com` |
| Babel standalone 7.23.1 | Traduce el JSX del `<script type="text/babel">` en el navegador, al abrir | `unpkg.com` |
| Tailwind (Play CDN) | Estilos | `cdn.tailwindcss.com` |
| Font Awesome 6.4.0 | Íconos | `cdnjs.cloudflare.com` |
| SheetJS 0.20.1 | Exportar a Excel | `cdn.sheetjs.com` |
| IndexedDB | Base de datos local del navegador | El navegador |

Todo el código está en un `<script type="text/babel">` dentro de `Farmacia.html` (D-01).

## 2. Pantallas

```mermaid
flowchart TB
    App --> HomeScreen[INICIO · HomeScreen]
    App --> PosScreen[CAJA · PosScreen]
    App --> InventoryScreen[INVENTARIO · InventoryScreen]
    App --> HistoryScreen[REPORTES · HistoryScreen]
    App --> SystemScreen[SISTEMA · SystemScreen]
    App -.primera vez.-> PIN[Crear PIN]
    HistoryScreen -.anular.-> AdminPinActionModal
    SystemScreen -.borrar todo.-> AdminPinActionModal
```

`App` carga el inventario y el PIN al abrir, guarda el carrito y el cliente mientras la pestaña está abierta y avisa a las demás pantallas con `globalRefreshKey` cuando algo cambia.

## 3. Base de datos

IndexedDB `FarmaciaSentirseBienDB`, versión 4. Cada tabla («object store») usa `id` como clave.

| Tabla | Qué guarda | Campos |
|---|---|---|
| `inventory` | Productos | `id`, `name`, `compounds` (compuestos activos), `type`, `category`, `cost`, `price`, `stock`, `code` (opcional) |
| `Tickets` | Ventas | `id` (`T-AAAAMMDD-HHMMSS`), `timestamp`, `date` (`AAAA-MM-DD`), `monthStr` (`AAAA-MM`), `time`, `items` (copia de cada producto con `qty` y el `price` cobrado), `totalGross`, `totalNetProfit`, `status` (`Completada` o `Anulada`), `paymentMethod`, `docType` |
| `restock` | Lista «A Comprar» | `id` (el del producto), `name`, `qtyToBuy`, `accumulatedFund` |
| `notifications` | Avisos de precio | `id` (`N-<timestamp>-<producto>`), `productId`, `name`, `soldPrice`, `timestamp` |
| `config` | Configuración | `{ id: 'admin_pin', value: '1234' }` |

`dbHelper` abre la base en cada operación y tiene `getAll`, `get`, `save` (`put`), `delete` y `clear` por tabla.

## 4. Una venta, paso a paso

```mermaid
sequenceDiagram
    participant C as Cajero
    participant P as PosScreen
    participant DB as IndexedDB
    C->>P: GENERAR & COBRAR
    P->>DB: Tickets.put(venta con ganancia = Σ (precio − costo) × cantidad)
    loop cada producto
        P->>DB: inventory.put(stock − cantidad, mínimo 0), solo si tenía stock
        P->>DB: restock: suma cantidad y costo × cantidad
        P->>DB: notifications.put si el precio cobrado ≠ precio registrado o era 0
    end
    P->>C: muestra el ticket
    C->>P: IMPRIMIR (window.print)
```

## 5. Impresión

El ticket es el elemento `#ticket-print-area`, de 48 mm de ancho. Las reglas `@media print` ponen la página en 58 mm sin márgenes, esconden lo marcado con `.no-print` y fuerzan todo a negro. Están ajustadas a la impresora térmica de la farmacia: cualquier cambio tiene que imprimir igual.

## 6. Formato del respaldo `.sql`

```sql
CREATE TABLE IF NOT EXISTS inventario (id VARCHAR(100) PRIMARY KEY, nombre VARCHAR(255), compuestos VARCHAR(255), tipo VARCHAR(100), categoria VARCHAR(100), costo DECIMAL(10,2), precio DECIMAL(10,2), stock INT);
CREATE TABLE IF NOT EXISTS tickets (id VARCHAR(100) PRIMARY KEY, timestamp BIGINT, fecha VARCHAR(20), mes_str VARCHAR(10), hora VARCHAR(20), total_bruto DECIMAL(10,2), ganancia_neta DECIMAL(10,2), metodo_pago VARCHAR(50), tipo_documento VARCHAR(50), estado VARCHAR(50), items JSON);
INSERT INTO inventario VALUES ('id', 'nombre', 'compuestos', 'tipo', 'categoria', costo, precio, stock);
INSERT INTO tickets VALUES ('id', timestamp, 'fecha', 'mes', 'hora', bruto, neta, 'pago', 'documento', 'estado', '[...items en JSON...]');
```

- Una sentencia por línea; las comillas simples se escriben dobles (`''`).
- La restauración lee línea por línea las que empiezan con `INSERT INTO inventario VALUES` o `INSERT INTO tickets VALUES`, en lotes de 1.500, con 20 ms de pausa entre lotes.
- Cualquier versión nueva **tiene que seguir leyendo este formato** (D-08): es el de todos los respaldos que ya existen.
