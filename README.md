# Sistema Farmacia — ERP y punto de venta de Farmacia Sentirse Bien

| Campo | Valor |
| :-- | :-- |
| Proyecto | Caja, inventario, compras, clientes y reportes de Farmacia Sentirse Bien (Santa Cruz, Bolivia), farmacia con consultorio |
| Responsable | Hugo Rafael Zúñiga Daza |
| Repositorio | [hugozuniga770/Sistema-Farmacia](https://github.com/hugozuniga770/Sistema-Farmacia) |
| Versión | 2.1 |
| Fecha | 30/11/2026 |
| Tecnología | Python 3.13, Django 6.1, PostgreSQL (Neon), Render, Tailwind, GitHub Actions |
| Método | Cascada (documentación `documentacion/01` a `09`) |
| Estado | **Listo para desplegar.** Probado con el respaldo real: 74 pruebas (SQLite y PostgreSQL), 32 de punta a punta en Chrome. Falta crear el servicio en Render y la base en Neon con las cuentas de Hugo ([05 · Operación](documentacion/05-operacion.md)) y probar la impresora térmica en la farmacia |

> Redactado con asistencia de Claude (Anthropic).

- Estado al 05/12/2026 (23:00): la compra tiene **precio de venta** por línea; el costo solo lo sugiere (C-10).
- Estado al 05/12/2026 (22:30): **código temporal** para que la cajera devuelva o anule sin el administrador presente (lo comparte desde su teléfono, sirve una vez), **TICKETS** con los de hoy y búsqueda por producto, **cierre de caja** más visible con ayuda para contar, y la **cajera carga las compras** (C-09).
- Estado al 01/12/2026 (00:55): en línea en **https://sistema-farmacia-gug1.onrender.com** (espacio de trabajo de Render propio, despertador cada 30 min de 08:00 a 22:30; C-08).
- Estado al 30/11/2026 (22:30): la **v2.0** pasa el sistema a **Django con servidor**, con la estructura de UPBus y del proyecto de salas (vistas, servicios y reglas), y suma las 47 mejoras aprobadas y los **tres perfiles**: cajero, administrador o gerente, y dueño (C-04 a C-07). El respaldo real se migra en 5,6 s, completo y al centavo. La **v1.1** (HTML) queda en `legado/` como plan B sin internet y abre los respaldos que exporta la v2.0.
- Estado al 30/11/2026 (21:30): **v1.1** (HTML) con los 12 errores del bloque A arreglados (C-03).
- Estado al 30/11/2026 (21:15): repositorio creado con la v1.0, el diagnóstico de los datos reales y las mejoras aprobadas (C-01, C-02).

## 1. Qué hace

| Área | Qué hace | Requisitos |
| :-- | :-- | :-- |
| **Caja** | Busca por nombre, compuesto o código (lector de barras), carrito que no se pierde, servicios del consultorio con médico, «Otro servicio», efectivo con vuelto, QR, tarjeta o mixto, descuentos, receta para controlados, ticket térmico de 58 mm, atajos F2/F4/F8 | FAR-RF-01 a 09, 30 a 37 |
| **Turno de caja** | Apertura con monto inicial, ingresos y retiros, cierre con arqueo (a ciegas para el cajero) | FAR-RF-30 |
| **Tickets** | Reimprimir, devolver una parte, anular: con el PIN de un administrador | FAR-RF-17, 34 |
| **Inicio** | Ganancia de hoy (confirmada), fondo de re-compra, «A Comprar», avisos de precio, vencimientos y bajo mínimo | FAR-RF-10 a 12 |
| **Inventario** | Edición en la fila, lotes con vencimiento, kardex, ajustes con motivo, conteo físico, stock mínimo, alternativas por compuesto, lista de precios en Excel, completar costos | FAR-RF-13, 14, 40 a 46, 52 |
| **Compras** | Pedido desde «A Comprar»; al recibir sube el stock, actualiza el costo y crea los lotes | FAR-RF-45 |
| **Clientes** | Se recuerdan por NIT/CI; ficha con compras y servicios; médicos con su comisión | FAR-RF-37, 47 |
| **Reportes** | Mes y día, gráficos, ranking, comparar meses, médicos, valor del inventario, cierres de caja, auditoría; Excel | FAR-RF-15, 16 |
| **Sistema** | Respaldo `.sql` compatible con la versión HTML, copias de seguridad (diaria y antes de cada cambio grande), migrar desde la v1.x, usuarios, limpieza de duplicados y categorías, zona de peligro | FAR-RF-18 a 21, 50 a 54 |

**Perfiles** (FAR-RF-60 a 66):

| Perfil | Puede |
| :-- | :-- |
| **Cajero** | CAJA, TICKETS y COMPRAS (carga y recibe facturas). No ve costos del catálogo, ganancias ni el cuadre. Para devolver, anular, dar más de 10 % de descuento o bajar un precio, escribe el PIN de un administrador o el código temporal que él le comparte desde su teléfono |
| **Administrador / Gerente** | Todo el negocio: inventario, compras, clientes, reportes y ganancias. Crea y cambia cuentas de cajeros |
| 👑 **Dueño** | Todo, más los perfiles de administradores y dueños, restaurar copias, reemplazar datos y la zona de peligro |

La ganancia ahora es honesta: separa la **confirmada** (servicios menos comisión, y productos con costo) de lo **vendido sin costo**, cuya ganancia no se conoce. En la v1.0 todo producto sin costo contaba como 100 % ganancia ([anexo A](documentacion/anexo-a-diagnostico-2026-11-30.md), H-01).

## 2. Cómo funciona

```mermaid
flowchart LR
    C[Caja: PC o celular] -->|HTTPS| R[Render · Django]
    R <--> N[(PostgreSQL · Neon)]
    G[GitHub] -->|push con pruebas en verde| R
    A[GitHub Actions] -->|despierto cada 10 min · copia diaria| R
    C -.->|sin internet: respaldo .sql| L[legado/Farmacia.html]
```

Cada app sigue tres capas: `views.py` recibe y responde, `servicios.py` orquesta y guarda en transacciones, y `reglas.py` decide y lanza `Rechazo("causa")`. Detalle en [03 · Arquitectura](documentacion/03-arquitectura.md).

## 3. Ponerlo en internet

Resumen (el paso a paso está en [05 · Operación](documentacion/05-operacion.md)):

1. Repositorio en **público** (Settings → Danger Zone → Change visibility).
2. **Neon:** proyecto `farmacia` en US East; copia la `DATABASE_URL`.
3. **Render:** New → Blueprint → este repo. Pega `DATABASE_URL`, tu usuario, contraseña y PIN. Se crea tu cuenta de dueño.
4. **GitHub:** variable `FARMACIA_URL` y secreto `COPIA_DIARIA_TOKEN`, para que no se duerma y guarde una copia cada día.
5. **Migrar los datos:** en la versión HTML, SISTEMA → Descargar Archivo .SQL; en el sistema nuevo, SISTEMA → Importar.

## 4. Ponerlo a andar en tu PC

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py crear_administrador --usuario hugo --nombre Hugo --pin 1234
python manage.py importar_respaldo ruta/al/respaldo.sql --usuario hugo   # opcional: tus datos
python manage.py runserver
```

Abre <http://127.0.0.1:8000>. Sin `DATABASE_URL` usa SQLite (`db.sqlite3`, que no se sube). Pruebas: `python -m pytest`.

## 5. Estructura

```
config/            configuración de Django y URLs
comun/             Rechazo, hora de Bolivia, montos, texto sin tildes, permisos, sesión obligatoria
cuentas/           usuarios y perfiles, PIN, bloqueo por intentos, auditoría
inventario/        productos y servicios, lotes, kardex, búsqueda, limpieza de datos
ventas/            caja, turnos, ventas, pagos, devoluciones, avisos, «A Comprar», Inicio
compras/           proveedores y compras
clientes/          clientes y pacientes, médicos
reportes/          reportes y Excel
respaldo/          migrar desde la v1.x, respaldo .sql, copias de seguridad, sistema
templates/ static/ pantallas (plantillas de Django + Tailwind) y la caja (caja.js)
tests/             74 pruebas (pytest)
legado/            la versión HTML (v1.1), plan B sin internet
tools/             analizar un respaldo; pruebas en Chrome sin pantalla
documentacion/     01 visión · 02 requisitos · 03 arquitectura · 04 seguridad · 05 operación ·
                   06 manual · 07 pruebas · 08 cambios · 09 glosario · anexo A diagnóstico
render.yaml        el servicio en Render
.github/workflows/ pruebas en cada push · mantener despierto y copia diaria
```

## 6. Documentación

| Documento | Contenido |
| :-- | :-- |
| [01 · Visión y alcance](documentacion/01-vision-y-alcance.md) | Problema, objetivos, alcance, lo que no se hace |
| [02 · Requisitos](documentacion/02-requisitos.md) | FAR-RF y FAR-RT; estado de las 47 mejoras |
| [03 · Arquitectura](documentacion/03-arquitectura.md) | Capas, apps, modelos, una venta paso a paso, decisiones D-01 a D-22 |
| [04 · Seguridad y privacidad](documentacion/04-seguridad-y-privacidad.md) | Perfiles, controles, datos de pacientes |
| [05 · Operación](documentacion/05-operacion.md) | Render, Neon, migrar los datos, respaldos, qué hacer si algo falla |
| [06 · Manual de usuario](documentacion/06-manual-de-usuario.md) | Cada pantalla, por perfil |
| [07 · Pruebas y trazabilidad](documentacion/07-pruebas-y-trazabilidad.md) | Cómo se prueba, resultados, requisito ↔ prueba |
| [08 · Registro de cambios](documentacion/08-registro-de-cambios.md) | C-01 a C-07 |
| [09 · Glosario](documentacion/09-glosario.md) | Términos y marcas |
| [Anexo A · Diagnóstico](documentacion/anexo-a-diagnostico-2026-11-30.md) | Lo que mostraron los datos reales y las 50 mejoras propuestas |

## 7. Lo que no se hizo o queda provisional

- **Render y Neon todavía no se crearon:** se hacen con tus cuentas ([05](documentacion/05-operacion.md), §2).
- **La impresora térmica no se probó con un ticket real:** las reglas de impresión son las de la v1.x, y en Chrome el ticket mide 48 mm.
- **Render gratis se duerme** (D-16): GitHub Actions lo mantiene despierto de 08:00 a 00:00. Si un día tarda, el plan Starter cuesta USD 7 al mes.
- **Sin internet no hay sistema:** el plan B es la versión HTML con el último respaldo `.sql`.
- **Tailwind desde su CDN**, como en la v1.x: la consola del navegador avisa que no es para producción. Funciona igual; compilarlo queda para después.
- **Sin fiado ni WhatsApp** (D-05, D-06), y **sin facturación del SIN**.

## 8. Declaración de uso de IA

Punto de partida verificable: el diagnóstico, la v1.1, la v2.0 en Django, las pruebas y esta documentación los propuso Claude (Anthropic), en claude.ai, el 30/11/2026, a partir del `Farmacia.html` v1.0, de un respaldo real y de los pedidos de Hugo. Lo que tú revises, cambies, pruebes y subas lo cuentas en tu párrafo, solo con lo que es cierto. Guía de qué contar:

- **Qué herramienta** usaste (nombre y, si lo sabes, el modelo).
- **Para qué parte:** código, pruebas, documentación, despliegue o revisión.
- **Qué hizo la IA y qué hiciste tú:** si la IA explicó, propuso o revisó, y si tú lo escribiste, lo adaptaste, lo probaste o lo subiste.
- **Que revisaste y puedes explicar** lo que lleva tu nombre.

**Hugo Zúñiga:** *(pendiente: lo escribes tú)*
