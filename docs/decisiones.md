# Decisiones

- Proyecto: Sistema Farmacia · Responsable: Hugo Zúñiga
- Fecha: 30/11/2026 · Versión: v1.0
- Relacionados: [README](../README.md) · [Arquitectura](arquitectura.md) · [Cambios](cambios.md) · [Glosario](glosario.md)

**Marcas:**
- **[ACUERDO]:** lo decidió Hugo.
- **[HEREDADA]:** ya estaba así en la v1.0, antes de documentar el proyecto. Se mantiene mientras no se cambie.
- **[PROPUESTA]:** la propuso Claude; Hugo la confirma o la cambia al revisar (y se registra en `cambios.md`).
- **[PROVISIONAL]:** se usa mientras no se resuelva algo abierto.
- **Pendiente:** todavía no hay decisión.

| ID | Decisión | Alternativas que se miraron | Por qué | Estado |
|---|---|---|---|---|
| D-01 | Todo el sistema en un solo `Farmacia.html`, con React, Tailwind y Babel cargados desde CDN y sin compilar | Proyecto con Vite o Node; app de escritorio | Se abre con doble clic en cualquier PC y se edita con cualquier editor. Costo: necesita internet al abrir y Babel tarda un poco en cada carga | [HEREDADA] |
| D-02 | Los datos se guardan en IndexedDB del navegador | Servidor con base de datos; localStorage | Funciona sin servidor ni mensualidad y aguanta decenas de miles de productos. Costo: los datos son de un solo navegador y se pierden si se borran sus datos | [HEREDADA] |
| D-03 | El respaldo es un archivo `.sql` con `CREATE TABLE` e `INSERT` | JSON; Excel | Se puede subir tal cual a MySQL, MariaDB o PostgreSQL el día que haya servidor (D-07) | [HEREDADA] |
| D-04 | Precio sugerido = costo × 1,35; costo sugerido = precio × 0,70 | Margen fijo por categoría | Margen de referencia del negocio. Son sugerencias: se aplican con un clic, nunca solas | [HEREDADA] |
| D-05 | No hay ventas a crédito (fiado) | Cuenta corriente por cliente | La farmacia no fía | [ACUERDO] (30/11/2026) |
| D-06 | No se envía el comprobante por WhatsApp | Botón para mandarlo por WhatsApp | Hugo no lo quiere | [ACUERDO] (30/11/2026) |
| D-07 | Seguir sin servidor durante la v2.0; el servidor queda para después | Supabase o PostgreSQL con sincronización | Hugo prefiere que siga así mientras sea más rápido. El respaldo `.sql` deja la puerta abierta | [ACUERDO] (30/11/2026) |
| D-08 | Toda mejora mantiene lo que funciona y lo hace funcionar mejor; los datos registrados se migran sin perder nada | Empezar una base nueva | El sistema está en uso desde enero de 2026 con datos reales | [ACUERDO] (30/11/2026) |
| D-09 | Los respaldos con datos reales no se suben al repositorio (`.gitignore` excluye `*.sql` y los Excel) | Subirlos para probar | Tienen ventas, precios y clientes del negocio. Las pruebas se hacen con el respaldo en la PC, fuera del repo | [PROPUESTA] |
| D-10 | Repositorio privado | Público, como los otros proyectos de Hugo | Es el sistema de un negocio real con su NIT y sus márgenes | [PROPUESTA] |
| D-11 | Se puede vender aunque el stock registrado sea 0, y el stock nunca queda negativo | Bloquear la venta sin stock | El stock no siempre está al día (471 de 48.102 productos lo tienen cargado); bloquear frenaría la caja. La v2.0 avisa sin bloquear (P-10) | [HEREDADA] |
| D-12 | Las mejoras se prueban en un Chrome sin pantalla con una copia del respaldo real, abriendo primero la v1.0 y después la versión nueva sobre los mismos datos | Probar a mano | Así se comprueba que la migración no pierde nada antes de que Hugo la abra en la farmacia | [PROPUESTA] |
