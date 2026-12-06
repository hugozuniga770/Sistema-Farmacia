# 03 · Arquitectura

| Campo | Valor |
| :-- | :-- |
| Proyecto | Sistema Farmacia (repositorio `Sistema-Farmacia`) |
| Documento | Arquitectura y decisiones |
| Versión | 2.0 |
| Fecha | 30/11/2026 |
| Responsable | Hugo Rafael Zúñiga Daza |
| Revisado por | *(pendiente)* |
| Estado | Borrador para revisión |

> Redactado con asistencia de Claude (Anthropic).

## 1. Vista general

```mermaid
flowchart LR
    C[Caja, PC o celular<br/>navegador] -->|HTTPS| R[Render<br/>Django + gunicorn]
    R <-->|SQL| N[(PostgreSQL<br/>Neon)]
    G[GitHub] -->|push con pruebas en verde| R
    A[GitHub Actions] -->|cada 10 min: /salud/| R
    A -->|07:00: copia diaria con token| R
    C -.->|sin internet: respaldo .sql| L[legado/Farmacia.html<br/>v1.1 en el navegador]
    P[Impresora térmica 58 mm] --- C
```

- **GitHub** guarda el código y corre las pruebas contra PostgreSQL en cada push.
- **Render** corre Django 24/7 y se actualiza solo cuando las pruebas pasan.
- **Neon** guarda los datos en PostgreSQL (con su propio historial de 24 h en el plan gratis).
- **La versión HTML** queda como plan B: abre el respaldo `.sql` que exporta el sistema (probado con los datos reales).

## 2. Capas (igual que UPBus y el proyecto de salas)

| Capa | Archivo | Hace | No hace |
| :-- | :-- | :-- | :-- |
| Vista | `views.py` | Lee el formulario o el JSON, llama a un servicio y responde (página, JSON o mensaje) | No decide reglas ni guarda directamente |
| Servicio | `servicios.py` | Lee lo necesario, pregunta a las reglas y guarda dentro de una transacción | No arma HTML |
| Regla | `reglas.py` | Decide con lo que recibe y lanza `Rechazo("causa")` | No toca la base |

`comun/` tiene lo compartido: `Rechazo`, `SinPermiso`, `NoExiste` y `NecesitaAutorizacion` (`rechazos.py`), la hora de Bolivia (`tiempo.py`), los montos con `Decimal` (`dinero.py`), el texto sin tildes (`texto.py`), los permisos por perfil (`vistas.py`) y el inicio de sesión obligatorio (`middleware.py`).

## 3. Apps

| App | Modelos | Qué cubre |
| :-- | :-- | :-- |
| `cuentas` | `Usuario` (perfil y PIN), `IntentoFallido`, `Registro` | Entrar, perfiles, PIN, auditoría |
| `inventario` | `Producto`, `Lote`, `Movimiento` | Productos y servicios, lotes, kardex, búsqueda, limpieza (`limpieza.py`) |
| `ventas` | `Turno`, `MovimientoCaja`, `Venta`, `LineaVenta`, `Pago`, `Devolucion`, `LineaDevolucion`, `AvisoPrecio`, `PorComprar` | Caja, Inicio, tickets, anular, devolver |
| `compras` | `Proveedor`, `Compra`, `LineaCompra` | Pedidos y recepción |
| `clientes` | `Cliente`, `Medico` | Clientes y pacientes, médicos |
| `reportes` | — | Consultas de reportes y Excel (`excel.py`) |
| `respaldo` | `CopiaSeguridad` | Migrar desde la v1.x (`legado.py`), exportar, copias, zona de peligro, usuarios |

```mermaid
erDiagram
    Producto ||--o{ Lote : tiene
    Producto ||--o{ Movimiento : "kardex"
    Producto ||--o| PorComprar : "A Comprar"
    Producto ||--o| AvisoPrecio : aviso
    Venta ||--|{ LineaVenta : lineas
    Venta ||--|{ Pago : pagos
    Venta ||--o{ Devolucion : devoluciones
    LineaVenta }o--o| Producto : producto
    LineaVenta }o--o| Medico : medico
    Venta }o--o| Cliente : cliente
    Venta }o--o| Turno : turno
    Venta }o--o| Usuario : "cajero / autorizó / anuló"
    Compra ||--|{ LineaCompra : lineas
    LineaCompra }o--|| Producto : producto
```

## 4. Una venta, paso a paso

```mermaid
sequenceDiagram
    participant C as Caja (caja.js)
    participant V as ventas/views.py
    participant S as ventas/servicios.py
    participant R as ventas/reglas.py
    participant DB as PostgreSQL
    C->>V: POST /api/cobrar/ (líneas, pagos, descuento, receta, PIN si hace falta)
    V->>S: cobrar(usuario, datos)
    S->>DB: turno abierto; productos con SELECT FOR UPDATE
    S->>R: precio de cajero, descuento, pagos, receta
    R-->>S: Rechazo / NecesitaAutorizacion (la caja pide el PIN y reintenta)
    S->>DB: Venta (número único), Pagos, Líneas
    S->>DB: stock − lo que hay (kardex, lotes por vencimiento)
    S->>DB: «A Comprar» y aviso de precio (solo productos)
    S-->>V: venta
    V-->>C: {ticket} → página del ticket para imprimir
```

## 5. La ganancia

| Línea | Ganancia | Va a «vendido sin costo» |
| :-- | :-- | :-- |
| Servicio | Lo cobrado − comisión del médico | No |
| Producto con costo | Lo cobrado − costo × cantidad | No |
| Producto sin costo | Desconocida (0) | Sí, lo cobrado |

Los descuentos se reparten entre las líneas en proporción. Las devoluciones restan su parte. Al completar un costo, se puede corregir la ganancia de las ventas pasadas (FAR-RF-52).

## 6. Decisiones

**Marcas:** [ACUERDO] lo decidió Hugo · [HEREDADA] venía de la v1.0 · [PROPUESTA] la propuso Claude y Hugo la confirma al revisar · [PROVISIONAL] mientras no se resuelva algo · Reemplazada.

| ID | Decisión | Alternativas | Por qué | Estado |
| :-- | :-- | :-- | :-- | :-- |
| D-01 | La v1.x era un solo HTML con React, Tailwind y Babel desde CDN | — | Abrir con doble clic, sin servidor | [HEREDADA] → queda como `legado/` |
| D-02 | Los datos de la v1.x en IndexedDB del navegador | — | Sin servidor ni mensualidad | [HEREDADA] → Reemplazada por D-15 |
| D-03 | El respaldo es un `.sql` con `INSERT` | JSON, Excel | Se sube a MySQL o PostgreSQL | [HEREDADA]; la v2.0 exporta en el mismo formato |
| D-04 | Precio sugerido = costo × 1,35; costo sugerido = precio × 0,70 | Margen por categoría | Margen de referencia del negocio; nunca se aplica solo | [HEREDADA] |
| D-05 | Sin ventas a crédito | Cuenta corriente | La farmacia no fía | [ACUERDO] (30/11/2026) |
| D-06 | Sin comprobante por WhatsApp | Botón de WhatsApp | Hugo no lo quiere | [ACUERDO] (30/11/2026) |
| D-07 | Seguir sin servidor durante la v2.0 | — | — | Reemplazada por D-14 (C-04) |
| D-08 | Lo que funciona sigue funcionando y mejor; los datos se migran sin perder nada | Empezar de cero | En uso desde enero de 2026 | [ACUERDO] (30/11/2026) |
| D-09 | Los respaldos y Excel con datos reales no se suben al repositorio | — | Tienen ventas, precios y clientes | [PROPUESTA] |
| D-10 | Repositorio público | Privado con GitHub Pro | Como los otros proyectos de Hugo; los datos no están en el repo | [ACUERDO] (30/11/2026) |
| D-11 | Se puede vender sin stock registrado y el stock nunca queda negativo; la caja avisa | Bloquear la venta | Solo 471 de 48.102 productos tienen stock cargado | [HEREDADA] |
| D-12 | Probar con una copia del respaldo real, en Chrome sin pantalla y en PostgreSQL | Probar a mano | La migración se comprueba antes de que Hugo la use | [PROPUESTA] |
| D-13 | Documentación en cascada (01 a 09), como el proyecto de salas | Por sesiones (Scrum), como UPBus | Un solo responsable; se entrega de una vez | [ACUERDO] (30/11/2026) |
| D-14 | Django con servidor real (estilo UPBus), en vez de Python en el navegador | Pyodide en GitHub Pages | Hugo eligió el servidor: varias PC y celular, datos centralizados | [ACUERDO] (30/11/2026) |
| D-15 | PostgreSQL en Neon, plan gratis | Postgres de Render (vence a los 30 días); Supabase (pausa por inactividad) | Igual que Bot-WhatsApp; 0,5 GB alcanzan (el respaldo pesa 8 MB) | [PROPUESTA] |
| D-16 | Render plan gratis + GitHub Actions que lo visita cada 30 min de 08:00 a 22:30, el horario de ventas según el respaldo real (09:00 a 22:59 = 99 % de las ventas) | Cada 10 min todo el día; Render Starter (USD 7/mes) | Hugo no quiere pagar. Las 750 horas gratis son por espacio de trabajo y Bots-WhatsApp, que tiene prioridad, ya usa casi todas: la farmacia va en su propio espacio de trabajo. Costo: fuera de la ventana, o entre visitas, la primera venta puede tardar ~50 s | [ACUERDO] (01/12/2026) |
| D-17 | Páginas hechas en el servidor (plantillas de Django) con Tailwind; JavaScript solo en la caja | React con Vite, como UPBus | Nada que compilar; la lógica queda en Python. La caja necesita JavaScript para ser rápida | [PROPUESTA] |
| D-18 | Tres perfiles: cajero, administrador o gerente, dueño | Dos perfiles | Pedido de Hugo | [ACUERDO] (30/11/2026) |
| D-19 | Lo grande de un cajero se autoriza con el PIN de un administrador en el momento, sin cambiar de sesión | Que el administrador entre con su cuenta | Más rápido en la caja; queda quién autorizó | [PROPUESTA] |
| D-20 | El cajero cierra la caja «a ciegas»: cuenta y escribe; el cuadre lo ve el administrador | Mostrarle lo esperado | Evita que ajuste lo contado al número esperado | [PROPUESTA] |
| D-21 | Los productos sin precio, sin stock y nunca vendidos se importan como inactivos (no aparecen en la caja), no se borran | Borrarlos | D-08; se reactivan desde Inventario → Inactivos | [PROPUESTA] |
| D-22 | Copias de seguridad dentro de la misma base (las últimas 14), además del historial de Neon | Guardarlas en GitHub | El repo es público; protegen contra errores de uso (importar o borrar por error) | [PROPUESTA] |
| D-23 | Código temporal del administrador: 6 cifras al azar, un solo uso, vence a las 23:59; se comparte desde el teléfono. El PIN sigue sirviendo. Los fallos de autorizar se cuentan en la caché (la transacción que pedía permiso se deshace entera) | Solo el PIN; un código que cambia cada X minutos (tipo autenticador) | Que el administrador no tenga que ir a la farmacia y que la cajera no reutilice una clave fija | [ACUERDO] (05/12/2026, pedido de Hugo y su padre); vence al final del día: [PROPUESTA] |
| D-24 | La cajera carga y recibe las facturas de compra y crea productos que no existen. Ve los costos de la factura que carga, pero no los costos del catálogo, ganancias ni el cuadre. Pone el precio de venta línea por línea al cargar la factura (C-10); la casilla de subir todo al sugerido es solo del administrador | Que las compras las haga el administrador | «Ella va a ingresar las facturas manualmente, ese es su trabajo» | [ACUERDO] (05/12/2026); precio sugerido para productos sin precio: [PROPUESTA] |

## 7. Anexo: formato del respaldo `.sql` de la v1.x

```sql
CREATE TABLE IF NOT EXISTS inventario (id VARCHAR(100) PRIMARY KEY, nombre VARCHAR(255), compuestos VARCHAR(255), tipo VARCHAR(100), categoria VARCHAR(100), costo DECIMAL(10,2), precio DECIMAL(10,2), stock INT);
CREATE TABLE IF NOT EXISTS tickets (id VARCHAR(100) PRIMARY KEY, timestamp BIGINT, fecha VARCHAR(20), mes_str VARCHAR(10), hora VARCHAR(20), total_bruto DECIMAL(10,2), ganancia_neta DECIMAL(10,2), metodo_pago VARCHAR(50), tipo_documento VARCHAR(50), estado VARCHAR(50), items JSON);
-- desde la v1.1 también: recompra, avisos_precio, configuracion
INSERT INTO inventario VALUES ('id', 'nombre', 'compuestos', 'tipo', 'categoria', costo, precio, stock);
INSERT INTO tickets VALUES ('id', timestamp_ms, 'fecha', 'mes', 'hora', bruto, neta, 'pago', 'documento', 'estado', '[items en JSON]');
```

- Una sentencia por línea; las comillas simples se escriben dobles (`''`).
- `respaldo/legado.py` lee y escribe este formato. **Tiene que seguir leyendo los respaldos que ya existen** (D-08).
- Al migrar, el `id` de cada producto se guarda en `Producto.id_legado`, para que las ventas viejas sigan apuntando a su producto y el respaldo que exporta la v2.0 lo pueda abrir la v1.1.
