# Registro de cambios

Aquí se registra todo cambio a algo ya escrito o acordado: un requisito, una decisión, el manual o una regla. Cada cambio tiene motivo, fuente y fecha, para que nada cambie en silencio.

- Decisiones: [decisiones.md](decisiones.md) · Pendientes: [pendientes.md](pendientes.md) · Glosario: [glosario.md](glosario.md)

| ID | Fecha | Qué cambia | Antes | Después | Motivo | Fuente | Estado | Afecta |
|---|---|---|---|---|---|---|---|---|
| C-01 | 30/11/2026 | Proyecto en GitHub con documentación | `Farmacia.html` suelto en la PC, sin documentación | Repositorio privado `Sistema-Farmacia` con README, requisitos FAR-RF-01 a 21, arquitectura, manual, diagnóstico, decisiones, pendientes, pruebas, glosario y herramientas de prueba | Tenerlo como proyecto, con historial y documentado como los otros proyectos de Hugo | Pedido de Hugo, 30/11/2026 | Aplicado (v1.0) | Todo el repositorio |
| C-03 | 30/11/2026 | v1.1: los 12 errores del bloque A (P-01 a P-12) | PIN sin verificar; anular no devolvía stock; mes UTC; IDs que se podían pisar; cantidades en 0; «hoy» fijo; hora de impresión; restaurar borraba antes de leer; respaldo incompleto; stock leído de una copia vieja; ventas con el producto entero; avisos repetidos | PIN verificado al anular, restaurar y borrar; anular devuelve lo descontado y descuenta «A Comprar»; hora de Bolivia; ID único (`-2`, `-3`); el «−» quita al llegar a 0; «hoy» cambia a medianoche; el ticket imprime la hora de la venta; restaurar valida, muestra qué trae, pide PIN y descarga un respaldo previo (5 s en vez de 50 s); el respaldo trae todas las tablas sin romper la compatibilidad con la v1.0; un aviso por producto con «N ventas»; aviso de stock en el carrito; borrar descarga un respaldo antes | Hallazgos H-03 a H-17 | Pedido de Hugo, 30/11/2026 | Aplicado (v1.1) | `Farmacia.html` |
| C-02 | 30/11/2026 | Alcance de la v2.0 | La v1.0 con los errores H-01 a H-20 | 47 mejoras aprobadas (P-01 a P-47); descartadas el fiado (D-05) y el WhatsApp (D-06); el servidor queda para después (D-07) | Hacer el sistema mucho más completo sin perder lo registrado (D-08) | Pedido de Hugo, 30/11/2026 | En curso | `Farmacia.html`, docs |
