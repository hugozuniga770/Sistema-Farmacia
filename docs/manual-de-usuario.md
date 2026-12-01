# Manual de usuario

- Proyecto: Sistema Farmacia · Responsable: Hugo Zúñiga
- Fecha: 30/11/2026 · Versión: v1.0
- Relacionados: [README](../README.md) · [Glosario](glosario.md)

## 1. Antes de empezar

- Abre `Farmacia.html` siempre **en el mismo navegador y desde la misma ubicación**. Los datos quedan guardados en ese navegador; otro navegador empieza vacío.
- La primera vez pide crear un **PIN de administrador** de 4 cifras. Anótalo: se pide para anular ventas y para borrar la base.
- **Haz un respaldo al cerrar cada día** (sección 6) y guárdalo fuera de la computadora.

## 2. INICIO

- **Ganancia Neta (Hoy):** lo que se ganó hoy, sin las ventas anuladas. Ojo: un producto sin costo cargado cuenta como si todo fuera ganancia.
- **Fondo Re-compra:** cuánto hay que separar de la caja para reponer lo vendido.
- **🛒 A Comprar:** cada producto vendido, con cuántas unidades reponer y su presupuesto. Al comprarlo, toca ✓: el stock sube y sale de la lista.
- **🔔 Avisos de Precio:** productos que se vendieron a un precio distinto del registrado o que no tenían precio.
  - **Actualizar Info:** escribe el costo de compra; el precio de venta se sugiere solo (costo + 35 %) y se puede cambiar. **Guardar**.
  - **Ignorar:** borra el aviso sin cambiar nada.

## 3. CAJA

1. **Buscar:** escribe parte del nombre, el código o el compuesto (por ejemplo, «paracetamol»). Las tildes no importan. Los botones de categoría filtran.
2. **Agregar:** toca el producto. Cada toque suma una unidad. «S/P» significa sin precio.
3. **Carrito:** **+** y **−** cambian la cantidad; el precio se puede editar en la misma línea; el tacho quita el producto.
4. **Cliente:** nombre y NIT/CI. Si no hace falta, deja «Consumidor Final» y «0».
5. **Pago y documento:** Efectivo, QR o Tarjeta; Ticket (con el NIT de la farmacia) o Recibo (no fiscal).
6. **GENERAR & COBRAR:** guarda la venta, descuenta el stock y muestra el comprobante.
7. **IMPRIMIR** lo manda a la impresora térmica. **Volver** limpia el carrito para la próxima venta.

## 4. INVENTARIO

- **Buscar** por nombre, código o compuesto. Se muestran hasta 100 productos.
- **Editar:** toca una celda (nombre, compuestos, stock, costo o venta), cámbiala y sal del campo o pulsa Enter. Se guarda solo.
- **Nuevo Producto:** nombre, compuestos, stock inicial, costo y precio. Debajo del costo y del precio aparece un valor **Sugerido**; tócalo para usarlo.

## 5. REPORTES

- Elige el **MES** arriba a la derecha.
- Tarjetas: **Ingreso Mensual (Bruto)**, **Ganancia Mensual (Neta)** y **Métodos de Pago**.
- **Desglose Operativo por Día:** toca un día para ver sus ventas; toca una venta para ver su detalle.
- **Anular Venta:** dentro del detalle. Pide el PIN. La venta queda en rojo y no cuenta en los totales.
- **Exportar a Excel:** **Resumen Financiero** (montos y totales) o **Reporte Detallado** (con los productos de cada venta).

## 6. SISTEMA

- **Descargar Archivo .SQL:** respaldo del inventario y de las ventas. Guárdalo en un USB o en Drive.
- **Subir Archivo:** restaura un respaldo hecho por este sistema. **Reemplaza todo lo que hay.** Al terminar, la página se recarga sola.
- **Zona de Peligro:** **Desbloquear** → **DESTRUIR BASE DE DATOS**, con el PIN y la palabra `BORRAR`. Borra el inventario y las ventas para siempre: haz un respaldo antes.

## 7. Si algo sale mal

| Problema | Qué hacer |
|---|---|
| La pantalla queda en blanco o girando | Revisa que haya internet y recarga (F5): las librerías vienen de internet |
| No aparecen los datos | ¿Es el mismo navegador de siempre? Si no, ábrelo en el de siempre o restaura el último respaldo |
| Reportes muestra un mes vacío de noche | Es el error H-08: elige el mes correcto en el selector |
| El ticket sale cortado o con márgenes | En la ventana de impresión: tamaño 58 mm, márgenes «Ninguno», escala 100 % |
