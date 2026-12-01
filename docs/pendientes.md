# Pendientes: mejoras de la v2.0

- Proyecto: Sistema Farmacia · Responsable: Hugo Zúñiga
- Fecha: 30/11/2026 · Versión de partida: v1.0 · Última entrega: v1.1 (bloque A)
- Relacionados: [Diagnóstico](diagnostico-2026-11-30.md) · [Decisiones](decisiones.md) · [Cambios](cambios.md)

Claude propuso 50 mejoras el 30/11/2026. Hugo aprobó 47 y descartó 3: el fiado (D-05), el comprobante por WhatsApp (D-06) y pasar a un servidor, que queda para después (D-07). La regla para todas es D-08: **lo que ya funciona tiene que seguir funcionando y funcionar mejor, sin perder ningún dato registrado.**

En «N.º» va el número que tenía cada mejora en la lista original de 50.

**Estados:** Pendiente · En curso · Hecho (versión) · Descartado.

## A. Errores que hay que arreglar primero

| ID | N.º | Mejora | Hallazgo | Estado |
|---|---|---|---|---|
| P-01 | 1 | Verificar el PIN de administrador de verdad al anular y al borrar | H-03 | Hecho (v1.1) |
| P-02 | 2 | Anular una venta devuelve el stock y descuenta la lista «A Comprar» | H-04 | Hecho (v1.1) |
| P-03 | 3 | El mes por defecto de Reportes usa la hora de Bolivia, no la UTC | H-08 | Hecho (v1.1) |
| P-04 | 4 | ID de venta que nunca se repite (dos ventas en el mismo segundo no se pisan) | H-09 | Hecho (v1.1) |
| P-05 | 5 | El «−» del carrito quita el producto al llegar a 0; nunca cantidades negativas | H-10 | Hecho (v1.1) |
| P-06 | 6 | «Hoy» en Inicio cambia solo a medianoche | H-11 | Hecho (v1.1) |
| P-07 | 7 | El ticket muestra la fecha y la hora de la venta | H-12 | Hecho (v1.1) |
| P-08 | 8 | Restaurar lee y valida el archivo entero antes de tocar la base, hace un respaldo previo y avisa los errores | H-13 | Hecho (v1.1) |
| P-09 | 9 | El respaldo guarda todas las tablas («A Comprar», avisos, configuración y las nuevas de la v2.0) | H-14 | Hecho (v1.1) |
| P-10 | 10 | El stock se descuenta leyendo la base en el momento; avisa si no alcanza, sin bloquear la venta | H-15 | Hecho (v1.1) |
| P-11 | 11 | Cada venta guarda solo lo necesario de cada producto | H-16 | Hecho (v1.1) |
| P-12 | 12 | Un solo aviso de precio por producto, con el último precio vendido | H-17, H-20 | Hecho (v1.1) |

## B. Limpieza de datos

| ID | N.º | Mejora | Hallazgo | Estado |
|---|---|---|---|---|
| P-13 | 13 | Herramienta para juntar duplicados sumando el stock; los que difieren se revisan a mano | H-05, H-19 | Pendiente |
| P-14 | 14 | Recategorizar los productos de «Dolor y fiebre» según sus compuestos activos | H-06 | Pendiente |
| P-15 | 15 | Unificar categorías repetidas (tildes, mayúsculas, sinónimos) | H-06 | Pendiente |
| P-16 | 16 | Completar las ventas antiguas sin método de pago, documento o mes | H-07 | Pendiente |
| P-17 | 17 | Filtro «solo productos activos» en Caja (con precio, con stock o servicios) y búsqueda más rápida | H-06 | Pendiente |
| P-18 | 18 | Pantalla «Completar costos»: los productos más vendidos sin costo primero, con opción de corregir la ganancia de las ventas pasadas | H-01 | Pendiente |

## C. Caja

| ID | N.º | Mejora | Estado |
|---|---|---|---|
| P-19 | 19 | Apertura y cierre de caja por turno: monto inicial, lo que debería haber, lo contado y la diferencia | Pendiente |
| P-20 | 20 | Cálculo del vuelto | Pendiente |
| P-21 | 21 | Pago mixto (por ejemplo, efectivo y QR) | Pendiente |
| P-22 | 22 | Descuentos por producto o por venta, con motivo y límite según el usuario | Pendiente |
| P-23 | 23 | Lector de código de barras: al escanear se agrega al carrito | Pendiente |
| P-24 | 24 | Atajos de teclado (F2 buscar, F4 cobrar, Esc cancelar, Enter agrega el primero) | Pendiente |
| P-25 | 25 | El carrito no se pierde si se recarga o se cierra el navegador | Pendiente |
| P-26 | 26 | Reimprimir un ticket desde Reportes | Pendiente |
| P-27 | 27 | Devoluciones parciales | Pendiente |

## D. Inventario de farmacia

| ID | N.º | Mejora | Estado |
|---|---|---|---|
| P-28 | 28 | Lotes y fechas de vencimiento, con alertas a 30, 60 y 90 días; se vende primero lo que vence antes | Pendiente |
| P-29 | 29 | Medicamentos con receta o controlados: se marcan y se piden los datos de la receta al venderlos | Pendiente |
| P-30 | 30 | Proveedores y compras: la factura del distribuidor sube el stock y actualiza el costo real | Pendiente |
| P-31 | 31 | «A Comprar» se convierte en un pedido al proveedor y se marca recibido con cantidades y costos reales | Pendiente |
| P-32 | 32 | Stock mínimo por producto, calculado según cuánto se vende | Pendiente |
| P-33 | 33 | Historial de movimientos de cada producto (kardex) | Pendiente |
| P-34 | 34 | Conteo físico y ajustes con motivo (vencido, roto, pérdida) | Pendiente |
| P-35 | 35 | Sugerir alternativas por compuesto activo cuando no hay stock | Pendiente |
| P-36 | 36 | Importar listas de precios en Excel del distribuidor | Pendiente |

## E. Consultorio y servicios

| ID | N.º | Mejora | Hallazgo | Estado |
|---|---|---|---|---|
| P-37 | 37 | Separar servicios de productos: los servicios no descuentan stock ni van a «A Comprar» | H-02 | Pendiente |
| P-38 | 38 | Registrar qué médico atendió cada servicio, con su comisión, y reporte por médico | H-02 | Pendiente |
| P-39 | 39 | Ficha simple de paciente con su historial de consultas, sueros y curaciones | H-02 | Pendiente |
| P-40 | 40 | Reemplazar «COMODIN» por un servicio «Otro» que obligue a escribir qué fue | H-02 | Pendiente |

## F. Clientes

| ID | N.º | Mejora | Estado |
|---|---|---|---|
| P-41 | 41 | Base de clientes por NIT/CI: al escribir el NIT se completa el nombre y se ve lo que compró | Pendiente |
| — | 42 | Ventas a crédito (fiado) | Descartado (D-05) |
| — | 43 | Enviar el comprobante por WhatsApp | Descartado (D-06) |

## G. Reportes

| ID | N.º | Mejora | Estado |
|---|---|---|---|
| P-42 | 44 | Gráficos de ventas por día, por hora y por día de la semana | Pendiente |
| P-43 | 45 | Ranking de productos y servicios por cantidad, ingreso y ganancia, separando la ganancia confirmada de la que no tiene costo | Pendiente |
| P-44 | 46 | Comparar meses | Pendiente |
| P-45 | 47 | Valor del inventario a costo, productos sin movimiento y exportación del inventario a Excel (H-18) | Pendiente |

## H. Seguridad y estructura

| ID | N.º | Mejora | Estado |
|---|---|---|---|
| P-46 | 48 | Usuarios y permisos (cajero, administrador) con registro de quién vendió, anuló o cambió un precio | Pendiente |
| P-47 | 49 | Respaldo automático diario y aviso cuando falta | Pendiente |
| — | 50 | Pasar a un servidor real con sincronización | Después de la v2.0 (D-07) |
