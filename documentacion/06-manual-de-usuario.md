# 06 · Manual de usuario

| Campo | Valor |
| :-- | :-- |
| Proyecto | Sistema Farmacia (repositorio `Sistema-Farmacia`) |
| Documento | Manual de usuario |
| Versión | 2.0 |
| Fecha | 30/11/2026 |
| Responsable | Hugo Rafael Zúñiga Daza |
| Revisado por | *(pendiente)* |
| Estado | Borrador para revisión |

> Redactado con asistencia de Claude (Anthropic).

## 1. Entrar y perfiles

Abre la dirección del sistema, escribe tu usuario y contraseña. Lo que ves depende de tu perfil:

| Perfil | Ve |
| :-- | :-- |
| **Cajero** | CAJA, TICKETS y COMPRAS |
| **Administrador / Gerente** | INICIO, CAJA, TICKETS, INVENTARIO, COMPRAS, CLIENTES, REPORTES, CÓDIGO y SISTEMA |
| 👑 **Dueño** | Todo, más perfiles de administradores, copias de seguridad y zona de peligro |

Para salir, el botón de la puerta arriba a la derecha.

## 2. CAJA

1. **Abrir el turno:** la primera vez del día pide el efectivo inicial.
2. **Buscar:** escribe parte del nombre, el compuesto o el código. Las tildes no importan. **Enter** agrega el primero; con un **lector de barras**, escanea y listo. Los botones de categoría filtran; «Mostrar también los inactivos» busca en todo el catálogo.
3. **Agotado:** si un producto tiene stock 0, el botón **Alternativas** muestra otros con los mismos compuestos y con stock.
4. **Carrito:** **+** y **−** (al llegar a 0 sale), el precio se puede escribir, el tacho quita. Un producto «S/P» (sin precio) se vende escribiendo el precio. Si el carrito pide más de lo que hay en stock, avisa pero deja vender.
5. **Servicios:** consultas, sueros y demás no tienen stock. Si hay médicos cargados, se elige el médico en la línea. **Otro servicio** (F8) agrega algo que no está en la lista, escribiendo qué fue.
6. **Cliente:** nombre y NIT/CI. Si el NIT ya compró antes, el nombre se completa solo.
7. **Pago:** Efectivo (escribe lo recibido y ve el cambio, o toca un billete), QR, Tarjeta o **Mixto** (escribe cuánto va por cada método). **Ticket** o **Recibo**.
8. **Descuento:** escribe el monto y el motivo.
9. **Cobrar:** **F4** o el botón azul. Si hay medicamentos con receta, pide médico y número (y CI si es controlado). Se abre el ticket: **IMPRIMIR**, y **Nueva venta** para seguir.

**Necesita autorización:** si un cajero da más del 10 % de descuento o baja un precio, aparece «Autorización»: escribe el **PIN de un administrador** o el **código de 6 cifras** que te mandó, y la venta se cobra. Queda registrado quién autorizó.

### Código temporal (administrador)

Para que la cajera devuelva, anule o dé un descuento grande sin que vayas a la farmacia:
1. Entra al sistema desde tu teléfono. El código está arriba en **INICIO** (o en **CÓDIGO**).
2. Toca **Compartir código** y elige WhatsApp o lo que uses. Si tu teléfono no muestra el menú de compartir, el texto se copia: pégalo en el chat.
3. La cajera lo escribe donde le pide el PIN.

El código sirve **una sola vez** y vence hoy a las 23:59. Cuando se usa, en tu pantalla aparece otro (recarga la página). Si lo mandaste a quien no debías, toca **Cambiar código** y el anterior deja de servir. Abajo ves los últimos códigos usados: cuándo, quién y para qué.

**Atajos:** F2 buscar · Enter agregar · F4 cobrar · F8 otro servicio · Esc limpiar o cerrar.

**El carrito no se pierde** si se recarga la página o se corta la conexión: al volver sigue ahí.

### Turno de caja

**CAJA → Caja abierta** o el botón **Cerrar caja** (arriba a la derecha):
- **Ingreso o retiro:** efectivo que entra o sale sin ser una venta (pago a un proveedor, cambio), con motivo.
- **Ventas de este turno:** la lista de tickets del turno. Revísala antes de cerrar; si algo no está bien, ábrelo y corrígelo.
- **Cerrar la caja (al irte):** cuenta el efectivo y escribe el total. Si quieres, abre **Ayuda para contar** y escribe cuántos billetes y monedas hay de cada uno: suma sola y copia el total. El administrador ve lo esperado y la diferencia; el cajero no (cierre a ciegas). El último cierre aparece en el INICIO del administrador, y todos en REPORTES → Cierres de caja.

## 3. TICKETS: reimprimir, devolver, anular

Al entrar ves los tickets de **hoy** con lo que se llevó cada cliente. Con las flechas o el calendario ves otro día. El buscador busca en todos los días por número de ticket, NIT/CI, nombre del cliente o **producto** (por ejemplo «amoxicilina», si el cliente no tiene el ticket). En la venta:
- **Reimprimir.**
- **Devolver:** marca cuántas unidades de cada línea, el motivo, cómo se devuelve el dinero y el **PIN o el código** de un administrador. Lo que salió del stock vuelve. Si se devuelve todo, la venta queda anulada.
- **Anular venta:** con el PIN o el código de un administrador. Devuelve al stock lo que salió y lo saca de «A Comprar».

## 3 bis. COMPRAS (cajera y administrador)

1. **Nueva compra:** proveedor y número de factura.
2. En «Agregar producto» busca cada producto de la factura y escribe **cantidad, costo unitario, lote y vencimiento** tal como salen en la factura. En **Precio de venta** escribe el precio al que se va a vender; al escribir el costo aparece «Sugerido: Bs …» (costo × 1,35): tócalo si quieres usarlo. Escribir el precio no cambia el costo. Si lo dejas vacío, el producto se queda con su precio.
3. Si el producto no está en la lista, escribe el nombre como sale en la factura y elige **Crear producto nuevo**: presentación, código y precio son opcionales. Sin precio, al recibir toma el sugerido (costo × 1,35); el administrador puede cambiarlo en INVENTARIO.
4. **Guardar como pedido** y luego **Recibir mercadería**: sube el stock, actualiza los costos y carga los lotes con vencimiento.

Si la factura trae un descuento general (por ejemplo 3 %), escribe el costo ya con el descuento para que la ganancia salga real. La casilla «subir el precio al sugerido» (todo de una vez) es solo del administrador.

## 4. INICIO (administrador)

- **Ganancia de hoy (confirmada)** y lo vendido sin costo cargado.
- **Fondo re-compra:** cuánto separar para reponer lo vendido.
- Pestañas:
  - **A Comprar:** ✓ cuando lo compraste (sube el stock), o **Crear pedido con toda la lista**.
  - **Avisos de precio:** escribe el costo (el precio se sugiere solo, costo + 35 %) y **Guardar**, o **Ignorar**.
  - **Por vencer** en 90 días.
  - **Bajo mínimo**, con el botón para calcular los mínimos según lo vendido.

## 5. INVENTARIO (administrador)

- **Buscar** y filtrar: Activos, Con stock, Sin precio, Sin costo, Bajo mínimo, Servicios, Con receta, Inactivos.
- **Editar en la fila:** toca la celda, cambia y sal del campo (o Enter). Un cambio de stock queda en el historial como «Edición directa».
- **⋯ de cada producto:** todos sus datos (activo, servicio, receta, controlado, código de barras, stock mínimo), **ajuste de stock con motivo**, **lotes con vencimiento**, alternativas e **historial de movimientos** (kardex).
- **Nuevo Producto**, **Conteo** (escribe lo contado; se ajusta solo lo distinto), **Lista de precios** (Excel del distribuidor, con vista previa), **Vencimientos** y **Excel** del inventario.
- **Completar costos:** los más vendidos sin costo primero. Al guardar, puede corregir la ganancia de las ventas pasadas.

## 6. COMPRAS (administrador)

- **Pedido desde «A Comprar»** o **Nueva compra** (agrega productos buscándolos o escaneando).
- Al llegar la mercadería, abre el pedido, corrige cantidades y costos, escribe lote y vencimiento, y **Recibir mercadería**: sube el stock, actualiza el costo, crea los lotes y descuenta «A Comprar».

## 7. CLIENTES (administrador)

- Se guardan solos al cobrar con NIT/CI.
- La ficha muestra datos, compras y **servicios recibidos** (consultas, sueros, curaciones). Las notas son de contacto: sin diagnósticos.
- **Médicos:** nombre, especialidad y % de comisión.

## 8. REPORTES (administrador)

- **MES** arriba; **Excel resumen** o **Excel detallado** (con productos de cada venta y una hoja de ranking).
- Tarjetas: ingreso, **ganancia confirmada**, **vendido sin costo** (ganancia desconocida) y métodos de pago.
- Pestañas: **Resumen** (por día; toca un día para ver sus ventas), **Gráficos** (por hora, día de la semana y día del mes), **Ranking**, **Comparar meses**, **Médicos** (comisión a pagar), **Inventario** (valor a costo y lo que no se vende hace 90 días), **Cierres de caja** y **Auditoría**.

## 9. SISTEMA

- **Respaldos:** descargar el `.sql`, copias de seguridad (guardar, descargar; restaurar: solo el dueño, con PIN) e importar el respaldo de la versión HTML.
- **Usuarios:** crear cuentas, cambiar contraseña o PIN, activar y desactivar. El administrador maneja cajeros; el dueño, los tres perfiles y puede cambiar el perfil de cualquiera.
- **Limpieza de datos:** juntar duplicados, unificar categorías, recategorizar por compuestos y renombrar categorías.
- **Zona de peligro** (dueño): borra inventario y ventas con PIN y la palabra `BORRAR`, después de guardar una copia.
