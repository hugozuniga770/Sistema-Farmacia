# 09 · Glosario

| Campo | Valor |
| :-- | :-- |
| Proyecto | Sistema Farmacia (repositorio `Sistema-Farmacia`) |
| Documento | Glosario |
| Versión | 2.0 |
| Fecha | 30/11/2026 |
| Responsable | Hugo Rafael Zúñiga Daza |

Si algo de aquí contradice a otro documento, manda el otro documento y este se corrige.

## Marcas

| Marca | Significado |
| :-- | :-- |
| **[ACUERDO]** | Lo decidió Hugo |
| **[PROPUESTA]** | Lo propuso Claude; Hugo lo confirma o lo cambia al revisar (y se registra en 08) |
| **[SUPUESTO]** | Se da por cierto sin haberlo comprobado |
| **[PROVISIONAL]** | Se usa mientras no se resuelva algo abierto |
| **[HEREDADA]** | Ya estaba así en la v1.0 |

## Términos

| Término | Qué significa aquí |
| :-- | :-- |
| **Producto** | Un medicamento u otro artículo con stock. |
| **Servicio** | Algo del consultorio que se cobra pero no tiene stock ni se compra: consulta, colocación de suero, ecografía, fisioterapia, curación. |
| **Activo / inactivo** | Activo: aparece en la caja. Inactivo: no aparece, pero sigue en la base (D-21). |
| **Compuestos** | Principios activos, por ejemplo `ACETAMINOFENO = PARACETAMOL`. Sirven para buscar, sugerir alternativas y recategorizar. |
| **Venta / ticket** | Una venta con su número `T-AAAAMMDD-HHMMSS` (con `-2`, `-3` si coincide el segundo). |
| **Ticket / Recibo** | Los dos comprobantes. El Ticket lleva el NIT de la farmacia; el Recibo dice «Documento No Fiscal». No son facturas. |
| **Anular** | Dejar sin efecto una venta entera, con PIN. Devuelve lo que salió del stock. |
| **Devolución** | Devolver parte de una venta, con PIN y motivo. |
| **Ganancia confirmada** | Lo cobrado menos el costo, en productos con costo cargado; en servicios, lo cobrado menos la comisión del médico. |
| **Vendido sin costo** | Lo cobrado por productos que no tienen costo cargado. Su ganancia no se conoce (en la v1.0 contaba como 100 % ganancia). |
| **A Comprar / fondo de re-compra** | Lo vendido que hay que reponer y la suma de su costo, para separarlo de la caja. |
| **Aviso de precio** | Un producto vendido a otro precio o sin precio. Uno por producto, con cuántas veces pasó. |
| **Turno** | Desde que se abre la caja con un monto inicial hasta que se cuenta y se cierra. |
| **Arqueo / cuadre** | Comparar lo contado con lo esperado: inicial + ventas en efectivo + ingresos − retiros − devoluciones en efectivo. |
| **Cierre a ciegas** | El cajero cuenta sin ver lo esperado; el cuadre lo ve el administrador (D-20). |
| **Lote** | Unidades de un producto con el mismo número de lote y vencimiento. Se vende primero lo que vence antes. |
| **Kardex** | Historial de entradas y salidas de un producto: venta, anulación, devolución, compra, ajuste, conteo, fusión. |
| **Stock mínimo** | Debajo de esto, el producto aparece en «Bajo mínimo». Se calcula con lo vendido en 60 días para cubrir 14. |
| **Perfil** | Cajero, Administrador / Gerente o Dueño (FAR-RF-61 a 64). |
| **PIN** | 4 cifras de un administrador o del dueño para autorizar en la caja. Se guarda con hash. |
| **Autorización** | Cuando un cajero hace algo grande (descuento de más del 10 %, bajar un precio), un administrador escribe su PIN en la caja. |
| **Copia de seguridad** | Todos los datos del negocio, comprimidos, guardados dentro de la base. Se guardan las últimas 14. |
| **Respaldo `.sql`** | Archivo con el formato de la v1.x. Lo abre la versión HTML sin internet. |
| **Versión HTML / legado** | `legado/Farmacia.html` (v1.1): el sistema anterior, para usar sin internet. |
| **Neon** | Servicio de PostgreSQL en internet donde viven los datos. |
| **Render** | Servicio donde corre el sistema Django. |
| **GitHub Actions** | Robots de GitHub: corren las pruebas en cada cambio, visitan el sistema para que no se duerma y piden la copia diaria. |
| **H-xx, P-xx, D-xx, C-xx, FAR-RF-xx, FAR-RT-xx, SEG-xx** | Hallazgo, mejora, decisión, cambio, requisito funcional, requisito técnico y control de seguridad. |
