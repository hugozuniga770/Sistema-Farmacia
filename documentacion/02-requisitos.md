# 02 · Requisitos

| Campo | Valor |
| :-- | :-- |
| Proyecto | Sistema Farmacia (repositorio `Sistema-Farmacia`) |
| Documento | Requisitos |
| Versión | 2.0 |
| Fecha | 30/11/2026 |
| Responsable | Hugo Rafael Zúñiga Daza |
| Revisado por | *(pendiente)* |
| Estado | Borrador para revisión |

> Redactado con asistencia de Claude (Anthropic). Cada requisito tiene su prueba en [07 · Pruebas y trazabilidad](07-pruebas-y-trazabilidad.md).

## 1. Requisitos funcionales

### 1.1 Lo que ya hacía la v1.0 (se mantiene y mejora)

| ID | Requisito | En la v2.0 |
| :-- | :-- | :-- |
| FAR-RF-01 | Buscar por nombre, código o compuesto, sin tildes ni mayúsculas, con filtro por categoría | Igual, en el servidor; todas las palabras deben estar; solo productos activos salvo que se pida (P-17) |
| FAR-RF-02 | Carrito: sumar, restar, cambiar precio, quitar | El «−» quita al llegar a 0 (P-05); el carrito sobrevive a una recarga (P-25) |
| FAR-RF-03 | Cliente y NIT/CI | Se recuerda: el NIT conocido completa el nombre (P-41) |
| FAR-RF-04 | Pago Efectivo, QR o Tarjeta; Ticket o Recibo | Más pago mixto (P-21) y vuelto (P-20) |
| FAR-RF-05 | Cobrar guarda la venta y su ganancia | La ganancia separa lo confirmado de lo vendido sin costo (H-01) |
| FAR-RF-06 | Descontar stock sin dejarlo negativo | Leído de la base en el momento (P-10); los servicios no tienen stock (P-37); primero los lotes que vencen antes (P-28) |
| FAR-RF-07 | Lista «A Comprar» y fondo de re-compra | Sin servicios (P-37); se convierte en pedido al proveedor (P-31) |
| FAR-RF-08 | Avisos de precio | Uno por producto, con cuántas veces pasó (P-12) |
| FAR-RF-09 | Ticket térmico de 58 mm | Mismo diseño; imprime la hora de la venta (P-07); reimprimir (P-26) |
| FAR-RF-10 | Inicio: ganancia de hoy y fondo de re-compra | Más alertas: vencimientos, bajo mínimo, costos por completar |
| FAR-RF-11 | Marcar comprado sube el stock | Igual, con historial (kardex) |
| FAR-RF-12 | Resolver aviso con precio sugerido (costo × 1,35) | Igual |
| FAR-RF-13 | Inventario editable en la fila | Igual; un cambio de stock queda como ajuste en el kardex (P-33) |
| FAR-RF-14 | Nuevo producto con sugerencias | Más código de barras, stock mínimo, lote, vencimiento, receta y servicio |
| FAR-RF-15 | Reportes por mes y por día | Más gráficos, ranking, comparación de meses, médicos, inventario, cierres y auditoría (P-42 a P-45) |
| FAR-RF-16 | Excel simple o detallado | Más hoja de ranking; Excel del inventario (P-45) |
| FAR-RF-17 | Anular con PIN | PIN verificado (P-01); devuelve el stock y descuenta «A Comprar» (P-02) |
| FAR-RF-18 | Respaldo .sql | Mismo formato, compatible con la versión HTML |
| FAR-RF-19 | Restaurar respaldo | Migra los datos de la v1.0/v1.1; revisa antes de importar; copia previa (P-08) |
| FAR-RF-20 | Zona de peligro | Solo el dueño, con PIN y `BORRAR`, después de una copia de seguridad |
| FAR-RF-21 | PIN de administrador | Cada administrador y el dueño tienen su PIN (con hash) |

### 1.2 Nuevo en la v2.0

| ID | Requisito | Mejora |
| :-- | :-- | :-- |
| FAR-RF-30 | Abrir la caja con monto inicial, anotar ingresos y retiros, y cerrar con arqueo: lo esperado, lo contado y la diferencia | P-19 |
| FAR-RF-31 | Descuento por venta con motivo, repartido entre las líneas | P-22 |
| FAR-RF-32 | Lector de código de barras: escanear agrega al carrito | P-23 |
| FAR-RF-33 | Atajos: F2 buscar, Enter agregar, F4 cobrar, F8 otro servicio, Esc cancelar | P-24 |
| FAR-RF-34 | Devolución parcial con PIN y motivo; si se devuelve todo, la venta queda anulada | P-27 |
| FAR-RF-35 | Productos con receta o controlados: la caja pide médico, n.º de receta y, si es controlado, el CI del paciente | P-29 |
| FAR-RF-36 | Servicio «Otro» que obliga a escribir qué fue (reemplaza al «COMODIN») | P-40 |
| FAR-RF-37 | Médico por servicio, con su comisión, y reporte por médico | P-38 |
| FAR-RF-40 | Lotes con vencimiento; alertas a 30, 60 y 90 días | P-28 |
| FAR-RF-41 | Kardex: cada entrada y salida de stock con fecha, tipo, usuario y referencia | P-33 |
| FAR-RF-42 | Ajuste con motivo y conteo físico | P-34 |
| FAR-RF-43 | Stock mínimo calculado según lo vendido (60 días para cubrir 14) | P-32 |
| FAR-RF-44 | Alternativas con los mismos compuestos y con stock | P-35 |
| FAR-RF-45 | Compras: pedido desde «A Comprar» o a mano; al recibir, sube el stock, actualiza el costo, crea los lotes y descuenta «A Comprar» | P-30, P-31 |
| FAR-RF-46 | Importar lista de precios en Excel o CSV, con vista previa | P-36 |
| FAR-RF-47 | Ficha de cliente o paciente: datos, compras y servicios recibidos | P-39, P-41 |
| FAR-RF-50 | Limpieza: juntar duplicados (idénticos de una vez, los distintos a mano) | P-13 |
| FAR-RF-51 | Limpieza: unificar categorías y recategorizar por compuestos | P-14, P-15 |
| FAR-RF-52 | Completar costos: los más vendidos sin costo primero, con opción de corregir las ventas pasadas | P-18 |
| FAR-RF-53 | Las ventas viejas sin pago o documento se completan como Efectivo y Ticket, y quedan marcadas | P-16 |
| FAR-RF-54 | Copias de seguridad dentro de la base: antes de importar, restaurar o borrar, y una por día | P-47 |

### 1.3 Perfiles (pedido de Hugo, 30/11/2026)

| ID | Requisito |
| :-- | :-- |
| FAR-RF-60 | Todo pide iniciar sesión con usuario y contraseña; 5 intentos fallidos bloquean 15 minutos |
| FAR-RF-61 | **Cajero:** ve CAJA, TICKETS y COMPRAS (D-24). No ve costos del catálogo, ganancias ni el cuadre esperado de la caja |
| FAR-RF-62 | Lo grande que hace un cajero lo autoriza un administrador con su PIN o con su código temporal (FAR-RF-67): anular, devolver, descuento de más del 10 % y bajar un precio registrado. La venta guarda quién autorizó |
| FAR-RF-63 | **Administrador / Gerente:** ve y hace todo lo del negocio. Solo crea y cambia cuentas de cajeros |
| FAR-RF-64 | **Dueño:** todo, más crear y cambiar administradores y dueños, cambiar perfiles, restaurar copias, reemplazar los datos y la zona de peligro. Siempre queda al menos un dueño activo |
| FAR-RF-65 | Auditoría: entrar, vender, anular, devolver, cambiar precios y costos, ajustar stock, importar y restaurar quedan registrados con usuario y hora |
| FAR-RF-66 | En el primer arranque se crea el dueño con las variables `FARMACIA_ADMIN_*`; al migrar, el primer administrador pasa a dueño |
| FAR-RF-67 | **Código temporal (D-23):** cada administrador y el dueño ven al entrar (INICIO o CÓDIGO, también en el teléfono) un código de 6 cifras con el botón **Compartir código**. Sirve **una sola vez** y vence a las 23:59 del día; al usarse sale otro. **Cambiar código** anula el que no se usó |
| FAR-RF-68 | Donde se pide autorización (caja, devolver, anular) se acepta el PIN de 4 cifras o el código de 6. El código se gasta solo si la operación termina bien. 5 intentos equivocados bloquean 15 minutos. Copias de seguridad, reemplazar y borrar datos siguen pidiendo el PIN, no el código |
| FAR-RF-69 | El administrador ve en su tarjeta los últimos códigos usados: cuándo, quién y para qué |
| FAR-RF-70 | **Compras para la cajera (D-24):** carga la factura (proveedor, número, productos, cantidad, costo, lote, vencimiento), la guarda como pedido y la recibe. No puede subir precios de venta; el pedido desde «A Comprar» sigue siendo del administrador |
| FAR-RF-71 | Si un producto de la factura no está en el catálogo, se crea ahí mismo (nombre, presentación, código, compuesto, precio opcional). Nace sin stock; si no tiene precio, al recibir toma el sugerido (costo × 1,35). No deja crear un nombre que ya existe |
| FAR-RF-72 | **TICKETS** muestra al entrar los tickets de hoy (hora, número, cliente, productos, pago, total, estado), con flechas y calendario para otro día, y busca en todos los días por número, NIT/CI, cliente o **producto**. Al cajero no le muestra la suma del día |
| FAR-RF-73 | **Cerrar caja:** botón visible en la caja; antes de cerrar se ven las ventas del turno; ayuda opcional para contar billetes y monedas que suma sola. El administrador ve el último cierre (contado, esperado y si faltó o sobró) en su INICIO |
| FAR-RF-75 | **Precio de venta en la compra (C-10):** cada línea tiene «Precio de venta». Al escribir el costo se muestra el sugerido (costo × 1,35) y se usa solo si se toca; escribir el precio nunca cambia el costo. Al recibir, el precio escrito pasa al producto; vacío lo deja como estaba |
| FAR-RF-74 | Los montos en los campos de número usan punto decimal (antes «4,50» dejaba el campo vacío y la compra no se podía recibir) |

## 2. Requisitos no funcionales

| ID | Requisito |
| :-- | :-- |
| FAR-RT-01 | Python 3.13 y Django 6.1, con las capas de UPBus y del proyecto de salas: `views.py` recibe y responde, `servicios.py` orquesta en transacciones, `reglas.py` decide y lanza `Rechazo` |
| FAR-RT-02 | PostgreSQL en producción (Neon); SQLite para probar en la PC |
| FAR-RT-03 | Hora de Bolivia (America/La_Paz) en todo: fechas, meses y nombres de archivo |
| FAR-RT-04 | Montos con `Decimal` y 2 decimales; nunca `float` |
| FAR-RT-05 | HTTPS obligatorio, cookies seguras, CSRF, contraseñas y PIN con hash |
| FAR-RT-06 | Ninguna operación deja datos a medias: transacciones |
| FAR-RT-07 | La búsqueda de la caja responde en menos de 0,1 s con 48.000 productos |
| FAR-RT-08 | La migración del respaldo real tarda segundos (5,6 s medidos en PostgreSQL) |
| FAR-RT-09 | Pruebas automáticas en cada push, contra PostgreSQL; Render despliega solo si pasan |
| FAR-RT-10 | Interfaz en español, pensada para la pantalla de la caja; los textos de error dicen qué hacer |

## 3. Estado de las mejoras aprobadas

Las 47 mejoras aprobadas el 30/11/2026 (P-01 a P-47) y su número en la lista original de 50:

| Bloque | Mejoras | Estado |
| :-- | :-- | :-- |
| A. Errores | P-01 a P-12 | Hecho en la v1.1 (HTML) y en la v2.0 |
| B. Limpieza | P-13 a P-18 | Hecho (v2.0) |
| C. Caja | P-19 a P-27 | Hecho (v2.0) |
| D. Inventario | P-28 a P-36 | Hecho (v2.0) |
| E. Consultorio | P-37 a P-40 | Hecho (v2.0) |
| F. Clientes | P-41 | Hecho (v2.0). N.º 42 fiado y n.º 43 WhatsApp: descartados (D-05, D-06) |
| G. Reportes | P-42 a P-45 | Hecho (v2.0) |
| H. Estructura | P-46, P-47 | Hecho (v2.0). N.º 50 servidor: hecho en la v2.0 por pedido de Hugo (C-04, reemplaza a D-07) |

El detalle de cada una está en el [anexo A](anexo-a-diagnostico-2026-11-30.md).
