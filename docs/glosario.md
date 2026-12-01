# Glosario

Para leer el código y los `docs/` sin perderse. Si algo de aquí contradice a otro documento, manda el otro documento y este se corrige.

| Término | Qué significa aquí |
|---|---|
| **Producto** | Un medicamento u otro artículo del inventario (`inventory`). |
| **Servicio** | Algo del consultorio que se cobra pero no se compra ni tiene stock: consulta, colocación de suero, ecografía, fisioterapia, curación. En la v1.0 están cargados como productos (H-02). |
| **Compuestos** | Los principios activos del producto, por ejemplo `ACETAMINOFENO = PARACETAMOL`. Sirven para buscar y, en la v2.0, para sugerir alternativas (P-35). |
| **Venta o ticket** | Una venta guardada en `Tickets`, con su ID `T-AAAAMMDD-HHMMSS`. |
| **Ticket / Recibo** | Los dos documentos que imprime la caja. El Ticket lleva el NIT de la farmacia; el Recibo dice «Documento No Fiscal». No son facturas. |
| **Anular** | Marcar una venta como `Anulada`: deja de contar en los totales. Pide el PIN de administrador. |
| **Ingreso bruto** | Lo cobrado, sin restar nada. |
| **Ganancia neta** | Lo cobrado menos el costo de lo vendido. Si un producto no tiene costo, cuenta entero como ganancia (H-01). |
| **A Comprar / re-compra** | La lista de lo vendido que hay que reponer (`restock`). |
| **Fondo de re-compra** | La suma del costo de lo vendido: el dinero que se separa de la caja para reponer. |
| **Aviso de precio** | Un producto vendido a un precio distinto del registrado o sin precio (`notifications`). |
| **S/P** | «Sin precio»: el producto tiene precio 0. |
| **PIN de administrador** | Código de 4 cifras que se crea la primera vez y protege anular y borrar. |
| **Respaldo `.sql`** | Archivo con las sentencias SQL que recrean el inventario y las ventas. Sirve para restaurar y para pasar a un servidor. |
| **IndexedDB** | La base de datos que trae el navegador. Ahí vive todo (D-02). |
| **CDN** | Servidores de internet desde donde se cargan React, Tailwind, Babel, Font Awesome y SheetJS. |
| **Kardex** | (v2.0) Historial de entradas y salidas de un producto (P-33). |
| **Lote** | (v2.0) Unidades de un producto con el mismo número de lote y la misma fecha de vencimiento (P-28). |
| **Turno / cierre de caja** | (v2.0) Desde que se abre la caja con un monto inicial hasta que se cuenta el dinero y se cierra (P-19). |
| **H-xx, P-xx, D-xx, C-xx, FAR-RF-xx** | Hallazgo del diagnóstico, mejora pendiente, decisión, cambio y requisito (lo que hace el sistema). |
