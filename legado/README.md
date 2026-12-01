# legado/ — la versión HTML (v1.1)

`Farmacia.html` es el sistema anterior: un solo archivo que guarda todo en el navegador (IndexedDB). Tiene los 12 errores del bloque A arreglados (C-03).

**Para qué queda:** plan B si se corta internet ([05 · Operación](../documentacion/05-operacion.md), §6).

1. En el sistema nuevo (con internet), el dueño descarga **SISTEMA → Descargar Archivo .SQL** cada tanto y lo guarda en la PC de la caja.
2. Sin internet: abre `Farmacia.html` en Chrome → **SISTEMA → Subir Archivo** → el respaldo → PIN → Restaurar.
3. Vende ahí. Al volver internet, carga esas ventas en el sistema nuevo.

Probado el 30/11/2026: restauró el respaldo exportado por la v2.0 con los datos reales (48.102 productos y 981 ventas), sin errores.
