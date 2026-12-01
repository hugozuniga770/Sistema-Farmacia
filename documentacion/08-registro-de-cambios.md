# 08 · Registro de cambios

| Campo | Valor |
| :-- | :-- |
| Proyecto | Sistema Farmacia (repositorio `Sistema-Farmacia`) |
| Documento | Registro de cambios |
| Versión | 2.0 |
| Fecha | 30/11/2026 |
| Responsable | Hugo Rafael Zúñiga Daza |

Aquí se registra todo cambio a algo ya escrito o acordado: un requisito, una decisión, el manual o una regla. Cada cambio tiene motivo, fuente y fecha, para que nada cambie en silencio.

| ID | Fecha | Qué cambia | Antes | Después | Motivo | Fuente | Estado | Afecta |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| C-01 | 30/11/2026 | Proyecto en GitHub con documentación | `Farmacia.html` suelto en la PC | Repositorio con README, requisitos FAR-RF-01 a 21, diagnóstico (H-01 a H-20), 47 mejoras aprobadas, decisiones y herramientas de prueba | Tenerlo como proyecto, documentado como los otros de Hugo | Pedido de Hugo, 30/11/2026 | Aplicado (v1.0) | Todo el repositorio |
| C-02 | 30/11/2026 | Alcance de las mejoras | La v1.0 con los errores H-01 a H-20 | 47 mejoras aprobadas; descartados el fiado (D-05) y el WhatsApp (D-06); servidor para después (D-07) | Mucho más completo sin perder lo registrado (D-08) | Pedido de Hugo, 30/11/2026 | Aplicado | Requisitos |
| C-03 | 30/11/2026 | v1.1 (HTML): los 12 errores del bloque A | PIN sin verificar, anular sin devolver stock, mes UTC, IDs que se podían pisar, restaurar sin validar, respaldo incompleto, etc. | P-01 a P-12 arreglados sin cambiar la estructura de la base; 27 pruebas sobre el respaldo real | Arreglar primero lo que podía perder dinero o datos | Pedido de Hugo, 30/11/2026 | Aplicado (v1.1) | `legado/Farmacia.html` |
| C-04 | 30/11/2026 | Arquitectura: de HTML a Django con servidor (reemplaza a D-07) | Un HTML con los datos en un navegador | Django 6.1 + PostgreSQL (Neon) en Render, código en GitHub, capas vistas/servicios/reglas como UPBus y el proyecto de salas; la v1.1 queda en `legado/` como plan B | Usarlo en internet y pasar la lógica a Python | Pedido de Hugo, 30/11/2026 (D-14) | Aplicado (v2.0) | Todo el código |
| C-05 | 30/11/2026 | Documentación en cascada (reemplaza a `docs/`) | `docs/` con arquitectura, decisiones, cambios, pendientes, pruebas, manual y glosario | `documentacion/01` a `09` y el anexo A; las decisiones pasan a 03 §6, los pendientes a 02 §3 y al anexo A | Un solo responsable, entrega de una vez | Pedido de Hugo, 30/11/2026 (D-13) | Aplicado (v2.0) | `documentacion/` |
| C-06 | 30/11/2026 | v2.0: las 47 mejoras | — | P-13 a P-47 en Django (ver 02 §3); P-01 a P-12 rehechos en Python | Lo aprobado en C-02 | Pedido de Hugo, 30/11/2026 | Aplicado (v2.0) | Todas las apps |
| C-08 | 01/12/2026 | Despertador y espacio de trabajo de Render (D-16) | Cada 10 min de 08:00 a 00:00, en el mismo espacio de trabajo que Bots-WhatsApp | Cada 30 min de 08:00 a 22:30 (horario de ventas del respaldo real), en un espacio de trabajo propio | Las 750 horas gratis son por espacio de trabajo y el bot, que tiene prioridad, ya usa casi todas | Pedido de Hugo, 01/12/2026 00:36 | Aplicado: servicio nuevo en el espacio «Farmacia» (`https://sistema-farmacia-gug1.onrender.com`), el viejo y su Blueprint fuera del espacio del bot | `.github/workflows/despierto.yml`, 03, 05 |
| C-07 | 30/11/2026 | Perfiles (FAR-RF-60 a 66; D-18 a D-20) | Dos perfiles: administrador y cajero; el cajero veía el inventario y los clientes | Tres: cajero (solo caja; lo grande con PIN de un administrador; sin costos, ganancias ni cuadre), administrador o gerente (todo el negocio; cuentas de cajeros) y dueño (todo, incluso administradores, copias y zona de peligro). Al migrar, el primer administrador pasa a dueño | «Los cajeros solo ven caja… el administrador o gerente ve todo y yo Hugo puedo hacer y deshacer» | Pedido de Hugo, 30/11/2026 22:08 | Aplicado (v2.0) | `cuentas`, permisos de todas las vistas, caja, pruebas |
