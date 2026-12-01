# 01 · Visión y alcance

| Campo | Valor |
| :-- | :-- |
| Proyecto | Sistema Farmacia (repositorio `Sistema-Farmacia`) |
| Documento | Visión y alcance |
| Versión | 2.0 |
| Fecha | 30/11/2026 |
| Responsable | Hugo Rafael Zúñiga Daza |
| Revisado por | *(pendiente)* |
| Estado | Borrador para revisión |

> Redactado con asistencia de Claude (Anthropic). Las marcas **[ACUERDO]**, **[PROPUESTA]**, **[SUPUESTO]** y **[PROVISIONAL]** se usan como en el resto de la documentación (ver [09 · Glosario](09-glosario.md)).

## 1. Problema

Farmacia Sentirse Bien (Santa Cruz, Bolivia) es una farmacia con consultorio: vende medicamentos y cobra consultas, sueros, ecografías, fisioterapia y curaciones. Desde el 20/01/2026 usa un sistema propio hecho en un solo archivo HTML (v1.0), que guarda todo en el navegador de una computadora.

El 30/11/2026 se revisaron el código y un respaldo real ([anexo A](anexo-a-diagnostico-2026-11-30.md)) y aparecieron problemas que no se veían al usarlo:

- **La ganancia estaba inflada:** un producto sin costo cargado contaba como 100 % ganancia (45 % de las líneas vendidas).
- **Más de la mitad de lo que entra son servicios**, cargados como productos: aparecían en «A Comprar».
- **El PIN de administrador no se verificaba** y anular no devolvía el stock.
- **El catálogo tenía 24.061 nombres repetidos** y 46.985 productos mal categorizados.
- **Todo vivía en un solo navegador:** si se borraban sus datos, se perdía todo lo que no estuviera en un respaldo.

## 2. Objetivos

| ID | Objetivo | Medida de éxito |
| :-- | :-- | :-- |
| OBJ-01 | No perder ningún dato registrado desde enero de 2026 | El respaldo real se migra completo: 48.102 productos, 980 ventas y el total vendido idéntico al centavo |
| OBJ-02 | Que lo que ya funcionaba siga funcionando, y mejor | Cada función de la v1.0 (FAR-RF-01 a 21) tiene su equivalente en la v2.0, probado |
| OBJ-03 | Cifras reales del negocio | La ganancia separa lo confirmado de lo vendido sin costo; los servicios no van a «A Comprar» |
| OBJ-04 | Usarlo desde cualquier computadora o celular, con internet | Sistema web en Render con PostgreSQL (Neon), código en GitHub |
| OBJ-05 | Que cada persona vea solo lo que le toca | Tres perfiles: cajero, administrador o gerente, y dueño (FAR-RF-60 a 66) |
| OBJ-06 | Poder volver atrás siempre | Copias de seguridad automáticas, respaldo compatible con la versión HTML |

## 3. Alcance

**Incluye (v2.0):**

- Caja con turnos, vuelto, pago mixto, descuentos, receta, lector de barras, atajos e impresión térmica de 58 mm.
- Inventario con lotes y vencimientos, kardex, conteo físico, stock mínimo, alternativas por compuesto y listas de precios en Excel.
- Compras a proveedores, desde la lista «A Comprar».
- Clientes y pacientes por NIT/CI, médicos del consultorio con su comisión.
- Reportes del mes, gráficos, ranking, comparación de meses, inventario, cierres de caja y auditoría, con exportación a Excel.
- Tres perfiles con permisos distintos.
- Migración de los datos de la v1.0/v1.1, respaldos y limpieza de datos.
- La versión HTML (`legado/Farmacia.html`, v1.1) como plan B sin internet.

**No incluye:**

- **Ventas a crédito (fiado)** — [ACUERDO] D-05: la farmacia no fía.
- **Envío de comprobantes por WhatsApp** — [ACUERDO] D-06.
- **Facturación electrónica del SIN.** El Ticket lleva el NIT de la farmacia, pero no es una factura.
- **Datos clínicos de los pacientes.** La ficha guarda contacto e historial de compras y servicios, no diagnósticos (ver [04](04-seguridad-y-privacidad.md)).

## 4. Interesados

| Quién | Qué necesita |
| :-- | :-- |
| Hugo (dueño, responsable del sistema) | Control total, cifras reales, poder deshacer |
| Administrador o gerente | Inventario, compras, precios, reportes y ganancias |
| Cajeros | Vender rápido, sin ver costos ni ganancias |
| Médicos del consultorio | Que sus servicios y comisiones queden registrados |

## 5. Restricciones y supuestos

- [SUPUESTO] Hay internet en la farmacia en el horario de atención. Si se corta, la versión HTML funciona sin servidor ([05 · Operación](05-operacion.md), §6).
- [PROVISIONAL] Render y Neon en planes gratis (D-15, D-16). Si el servicio queda corto, el plan Starter de Render cuesta USD 7 al mes.
- La impresora térmica de la farmacia es de 58 mm.
