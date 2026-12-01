# Anexo A · Diagnóstico al 30/11/2026 y mejoras aprobadas

- Proyecto: Sistema Farmacia · Responsable: Hugo Zúñiga
- Fecha: 30/11/2026 · Versión revisada: v1.0
- Fuentes: `Farmacia.html` v1.0 y el respaldo `Farmacia_Backup_SQL_2026-12-01.sql`, generado el 30/11/2026 a las 20:51 (hora de Bolivia). El respaldo **no** está en el repo (D-09).
- Relacionados: [README](../README.md) · [02 · Requisitos](02-requisitos.md) · [03 · Arquitectura](03-arquitectura.md)

Las cifras salen de `tools/analizar_respaldo.py`. Para repetirlas con un respaldo nuevo:

```bash
python3 tools/analizar_respaldo.py ruta/al/respaldo.sql
```

## 1. Los datos

| Qué | Valor |
|---|---|
| Productos en el inventario | 48.102 |
| Ventas registradas | 980 (958 completadas, 22 anuladas por Bs 3.939) |
| Período | 20/01/2026 al 30/11/2026, con 175 días con ventas |
| Vendido (sin anuladas) | Bs 88.473 · promedio Bs 92 por venta y Bs 506 por día con ventas |
| «Ganancia neta» que muestra el sistema | Bs 69.273 (78 % de lo vendido) |
| Líneas de venta | 2.352 (2,5 productos por venta), con 611 productos o servicios distintos |
| Productos con stock mayor a 0 | 471; su valor a costo es Bs 25.963 |

Ventas por mes (sin anuladas):

| Mes | Vendido (Bs) | Ganancia que muestra el sistema (Bs) | Ventas |
|---|---|---|---|
| 01/2026 | 650 | 650 | 3 |
| 03 a 06/2026, sin mes guardado (ver hallazgo 6) | 33.082 | 31.038 | 185 |
| 06/2026 | 3.908 | 3.664 | 42 |
| 07/2026 | 14.082 | 11.410 | 145 |
| 08/2026 | 5.550 | 4.124 | 55 |
| 09/2026 | 2.704 | 1.376 | 52 |
| 10/2026 | 13.399 | 7.974 | 241 |
| 11/2026 | 14.649 | 8.586 | 233 |

## 2. Hallazgos

| # | Hallazgo | Evidencia | Mejora |
|---|---|---|---|
| H-01 | **La ganancia está inflada.** Un producto sin costo cuenta como 100 % ganancia | 1.066 de 2.352 líneas (45 %) se vendieron con costo 0, y suman Bs 61.229 (69 % de lo vendido) | P-18, P-37, P-43 |
| H-02 | **Más de la mitad de lo que entra son servicios del consultorio**, cargados como productos | Consulta médica (Bs 16.194), consulta especialista (Bs 14.342), colocación de suero (Bs 8.223), ecografía, fisioterapia, curaciones y «COMODIN»: cerca del 52 % de lo vendido. Aparecen en «A Comprar» | P-37 a P-40 |
| H-03 | **El PIN de administrador no se verifica** | `handleAnnulTicket` y `handleProtectedDeleteSubmit` no comparan lo escrito con el PIN guardado: cualquier número de 4 cifras anula ventas o borra la base | P-01 |
| H-04 | **Anular no devuelve el stock** ni descuenta la lista «A Comprar» | 22 ventas anuladas por Bs 3.939 | P-02 |
| H-05 | **El catálogo está duplicado** | 24.061 productos repiten el nombre de otro (23.644 grupos, hasta 40 copias). En 298 grupos las copias tienen precio, costo o stock distintos | P-13 |
| H-06 | **Categorías y campos mal cargados** | 46.985 productos en «Dolor y fiebre»; 47.338 sin precio y 47.447 sin costo; categorías repetidas con y sin tilde (Pediatria/Pediatría, Gastroenterologia/Gastroenterología) o con otro nombre (Vitaminas / VITAMINAS Y MINERALES) | P-14, P-15, P-17 |
| H-07 | **Ventas antiguas incompletas** | 192 ventas (13/03 al 15/06/2026) sin método de pago, sin tipo de documento y sin el mes guardado (la pantalla deduce el mes de la fecha, el respaldo no) | P-16 |
| H-08 | **El mes de Reportes usa la hora UTC** | `new Date().toISOString()`: el último día de cada mes, desde las 20:00 de Bolivia, Reportes abre el mes siguiente vacío. Es el horario de más ventas (20:00 a 21:59 concentran 393 de 958 ventas). El respaldo de hoy salió con fecha «2026-12-01» por el mismo motivo | P-03 |
| H-09 | **Dos ventas en el mismo segundo se pisan** | El ID es `T-AAAAMMDD-HHMMSS` y se guarda con `put`, que reemplaza. No pasó todavía (0 repetidos) | P-04 |
| H-10 | **Cantidades en 0 o negativas** | El botón «−» del carrito no quita el producto al llegar a 0. Hay 1 línea guardada con cantidad ≤ 0 | P-05 |
| H-11 | «Hoy» no cambia a medianoche si el sistema queda abierto | `useMemo(..., [])` en Inicio | P-06 |
| H-12 | El ticket impreso muestra la hora en que se imprime, no la de la venta | `new Date()` dentro del ticket | P-07 |
| H-13 | **Restaurar un respaldo borra todo antes de leerlo** | `clearStore` antes de procesar; los errores de cada línea se ignoran sin aviso | P-08 |
| H-14 | El respaldo no guarda «A Comprar», los avisos de precio ni el PIN | `generateSQLExport` solo exporta inventario y ventas | P-09 |
| H-15 | El stock se descuenta con datos viejos y no avisa si no hay | Usa el inventario cargado al abrir la pantalla; con stock 0 vende sin avisar. 384 de los productos vendidos tienen hoy stock 0 | P-10 |
| H-16 | Cada venta guarda el producto entero | Las líneas guardan stock, categoría, compuestos, tipo y código, que no hacen falta | P-11 |
| H-17 | Avisos de precio repetidos | Un producto sin precio genera un aviso nuevo en cada venta | P-12 |
| H-18 | Exportar el inventario a Excel no tiene botón | La función `exportInventoryToExcel` existe pero ninguna pantalla la llama | P-45 |
| H-19 | Productos que se venden y no están en el inventario | 2 líneas de venta con un `id` que ya no existe | P-13 |
| H-20 | Precio de venta distinto al del inventario | 472 líneas se vendieron a un precio distinto al que tiene hoy el producto | P-12 |

## 3. Cómo vende la farmacia

- **Horario:** el pico es de 18:00 a 22:59 (618 de 958 ventas); casi no se vende los domingos (6 ventas en 11 meses).
- **Lo más vendido en unidades:** Rowachol cápsulas (210), Vitamina C (200), Rowachol perla (180), Rowatinex perla (163), Prandial (153), Viadil compuesto (135) y Consulta médica (123).
- **Lo que más ingresa:** consulta médica, consulta especialista, colocación de suero, ecografía y «COMODIN».
- **Septiembre bajó a Bs 2.704**, frente a unos Bs 14.000 en julio, octubre y noviembre.

## 4. Las 50 mejoras propuestas y su estado

Claude propuso 50 mejoras el 30/11/2026; Hugo aprobó 47. En «N.º» va el número de la lista original.

### A. Errores que hay que arreglar primero

| ID | N.º | Mejora | Hallazgo | Estado |
|---|---|---|---|---|
| P-01 | 1 | Verificar el PIN de administrador de verdad al anular y al borrar | H-03 | Hecho (v1.1 y v2.0) |
| P-02 | 2 | Anular una venta devuelve el stock y descuenta la lista «A Comprar» | H-04 | Hecho (v1.1 y v2.0) |
| P-03 | 3 | El mes por defecto de Reportes usa la hora de Bolivia, no la UTC | H-08 | Hecho (v1.1 y v2.0) |
| P-04 | 4 | ID de venta que nunca se repite (dos ventas en el mismo segundo no se pisan) | H-09 | Hecho (v1.1 y v2.0) |
| P-05 | 5 | El «−» del carrito quita el producto al llegar a 0; nunca cantidades negativas | H-10 | Hecho (v1.1 y v2.0) |
| P-06 | 6 | «Hoy» en Inicio cambia solo a medianoche | H-11 | Hecho (v1.1 y v2.0) |
| P-07 | 7 | El ticket muestra la fecha y la hora de la venta | H-12 | Hecho (v1.1 y v2.0) |
| P-08 | 8 | Restaurar lee y valida el archivo entero antes de tocar la base, hace un respaldo previo y avisa los errores | H-13 | Hecho (v1.1 y v2.0) |
| P-09 | 9 | El respaldo guarda todas las tablas («A Comprar», avisos, configuración y las nuevas de la v2.0) | H-14 | Hecho (v1.1 y v2.0) |
| P-10 | 10 | El stock se descuenta leyendo la base en el momento; avisa si no alcanza, sin bloquear la venta | H-15 | Hecho (v1.1 y v2.0) |
| P-11 | 11 | Cada venta guarda solo lo necesario de cada producto | H-16 | Hecho (v1.1 y v2.0) |
| P-12 | 12 | Un solo aviso de precio por producto, con el último precio vendido | H-17, H-20 | Hecho (v1.1 y v2.0) |

### B. Limpieza de datos

| ID | N.º | Mejora | Hallazgo | Estado |
|---|---|---|---|---|
| P-13 | 13 | Herramienta para juntar duplicados sumando el stock; los que difieren se revisan a mano | H-05, H-19 | Hecho (v2.0) |
| P-14 | 14 | Recategorizar los productos de «Dolor y fiebre» según sus compuestos activos | H-06 | Hecho (v2.0) |
| P-15 | 15 | Unificar categorías repetidas (tildes, mayúsculas, sinónimos) | H-06 | Hecho (v2.0) |
| P-16 | 16 | Completar las ventas antiguas sin método de pago, documento o mes | H-07 | Hecho (v2.0) |
| P-17 | 17 | Filtro «solo productos activos» en Caja (con precio, con stock o servicios) y búsqueda más rápida | H-06 | Hecho (v2.0) |
| P-18 | 18 | Pantalla «Completar costos»: los productos más vendidos sin costo primero, con opción de corregir la ganancia de las ventas pasadas | H-01 | Hecho (v2.0) |

### C. Caja

| ID | N.º | Mejora | Estado |
|---|---|---|---|
| P-19 | 19 | Apertura y cierre de caja por turno: monto inicial, lo que debería haber, lo contado y la diferencia | Hecho (v2.0) |
| P-20 | 20 | Cálculo del vuelto | Hecho (v2.0) |
| P-21 | 21 | Pago mixto (por ejemplo, efectivo y QR) | Hecho (v2.0) |
| P-22 | 22 | Descuentos por producto o por venta, con motivo y límite según el usuario | Hecho (v2.0) |
| P-23 | 23 | Lector de código de barras: al escanear se agrega al carrito | Hecho (v2.0) |
| P-24 | 24 | Atajos de teclado (F2 buscar, F4 cobrar, Esc cancelar, Enter agrega el primero) | Hecho (v2.0) |
| P-25 | 25 | El carrito no se pierde si se recarga o se cierra el navegador | Hecho (v2.0) |
| P-26 | 26 | Reimprimir un ticket desde Reportes | Hecho (v2.0) |
| P-27 | 27 | Devoluciones parciales | Hecho (v2.0) |

### D. Inventario de farmacia

| ID | N.º | Mejora | Estado |
|---|---|---|---|
| P-28 | 28 | Lotes y fechas de vencimiento, con alertas a 30, 60 y 90 días; se vende primero lo que vence antes | Hecho (v2.0) |
| P-29 | 29 | Medicamentos con receta o controlados: se marcan y se piden los datos de la receta al venderlos | Hecho (v2.0) |
| P-30 | 30 | Proveedores y compras: la factura del distribuidor sube el stock y actualiza el costo real | Hecho (v2.0) |
| P-31 | 31 | «A Comprar» se convierte en un pedido al proveedor y se marca recibido con cantidades y costos reales | Hecho (v2.0) |
| P-32 | 32 | Stock mínimo por producto, calculado según cuánto se vende | Hecho (v2.0) |
| P-33 | 33 | Historial de movimientos de cada producto (kardex) | Hecho (v2.0) |
| P-34 | 34 | Conteo físico y ajustes con motivo (vencido, roto, pérdida) | Hecho (v2.0) |
| P-35 | 35 | Sugerir alternativas por compuesto activo cuando no hay stock | Hecho (v2.0) |
| P-36 | 36 | Importar listas de precios en Excel del distribuidor | Hecho (v2.0) |

### E. Consultorio y servicios

| ID | N.º | Mejora | Hallazgo | Estado |
|---|---|---|---|---|
| P-37 | 37 | Separar servicios de productos: los servicios no descuentan stock ni van a «A Comprar» | H-02 | Hecho (v2.0) |
| P-38 | 38 | Registrar qué médico atendió cada servicio, con su comisión, y reporte por médico | H-02 | Hecho (v2.0) |
| P-39 | 39 | Ficha simple de paciente con su historial de consultas, sueros y curaciones | H-02 | Hecho (v2.0) |
| P-40 | 40 | Reemplazar «COMODIN» por un servicio «Otro» que obligue a escribir qué fue | H-02 | Hecho (v2.0) |

### F. Clientes

| ID | N.º | Mejora | Estado |
|---|---|---|---|
| P-41 | 41 | Base de clientes por NIT/CI: al escribir el NIT se completa el nombre y se ve lo que compró | Hecho (v2.0) |
| — | 42 | Ventas a crédito (fiado) | Descartado (D-05) |
| — | 43 | Enviar el comprobante por WhatsApp | Descartado (D-06) |

### G. Reportes

| ID | N.º | Mejora | Estado |
|---|---|---|---|
| P-42 | 44 | Gráficos de ventas por día, por hora y por día de la semana | Hecho (v2.0) |
| P-43 | 45 | Ranking de productos y servicios por cantidad, ingreso y ganancia, separando la ganancia confirmada de la que no tiene costo | Hecho (v2.0) |
| P-44 | 46 | Comparar meses | Hecho (v2.0) |
| P-45 | 47 | Valor del inventario a costo, productos sin movimiento y exportación del inventario a Excel (H-18) | Hecho (v2.0) |

### H. Seguridad y estructura

| ID | N.º | Mejora | Estado |
|---|---|---|---|
| P-46 | 48 | Usuarios y permisos (cajero, administrador) con registro de quién vendió, anuló o cambió un precio | Hecho (v2.0) |
| P-47 | 49 | Respaldo automático diario y aviso cuando falta | Hecho (v2.0) |
| — | 50 | Pasar a un servidor real | Hecho (v2.0), por pedido de Hugo (C-04) |
