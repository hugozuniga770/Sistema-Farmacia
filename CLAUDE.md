# CLAUDE.md — guía del proyecto (léela completa antes de tocar nada)

> Para cualquier IA (Claude, Claude Code u otra) que continúe este proyecto. Después de esto lee, en orden:
> `docs/pendientes.md` (qué falta y en qué estado está) → `docs/diagnostico-2026-11-30.md` (por qué existe cada mejora) →
> `docs/arquitectura.md` → `docs/decisiones.md`. `docs/cambios.md` cuenta por qué cambió cada cosa.

## 1. Qué es esto

El sistema de caja, inventario y reportes de **Farmacia Sentirse Bien** (Santa Cruz, Bolivia), una farmacia con
consultorio. Es **un solo archivo**, `Farmacia.html`: React 18 + Tailwind + Babel desde CDN, datos en IndexedDB del
navegador y respaldo en `.sql`. Está **en uso real desde el 20/01/2026**.

- **Dueño:** Hugo (GitHub `hugozuniga770`, repo **privado** `hugozuniga770/Sistema-Farmacia`). Escribe en español
  informal y rápido, con errores de tipeo. Responde siempre en español.
- **Le gusta validar cada mejora antes de pasar a la siguiente**, con él como validador.

## 2. Reglas que no se rompen

1. **Nunca se pierde un dato registrado (D-08).** Al cambiar la base:
   - Sube `DB_VERSION` y en `onupgradeneeded` **solo crea** tablas o índices nuevos. Nunca borres ni vacíes una tabla existente.
   - Las migraciones de datos corren después de abrir, una sola vez (marca en `config`), y no pueden fallar a medias.
2. **Lo que funciona tiene que seguir funcionando y mejor (D-08).** Si cambias una pantalla, todo lo que hacía antes
   tiene que seguir haciéndose igual o más rápido.
3. **La restauración tiene que leer los respaldos viejos.** El formato de la v1.0 está en `docs/arquitectura.md` §6.
4. **La impresión no se toca sin probarla.** Las reglas `@media print` y el ancho de 48 mm de `#ticket-print-area`
   están ajustados a la impresora térmica de 58 mm de la farmacia.
5. **Ningún respaldo ni Excel con datos reales entra al repo (D-09).** El `.gitignore` los excluye; no lo saltes.
6. **No escribas datos personales** de clientes ni rutas de la PC de Hugo en el repo.

## 3. Mapa del repo

```
Farmacia.html                 TODO el sistema. Secciones en el <script type="text/babel">:
                              motor de base de datos (dbHelper) → utilidades → App → HomeScreen (INICIO) →
                              PosScreen (CAJA) → HistoryScreen (REPORTES) → InventoryScreen → SystemScreen
docs/                         ver README §5
tools/analizar_respaldo.py    cifras de un respaldo .sql (sin navegador)
tools/prueba-chrome/          Chrome sin pantalla con las librerías locales; restaura un respaldo real
```

## 4. Cómo probar un cambio (D-12)

1. Pide a Hugo un respaldo `.sql` actual (SISTEMA → Descargar Archivo .SQL) y guárdalo **fuera** del repo.
2. `cd tools/prueba-chrome && npm install` (una vez) y `python3 -m http.server 8765` en la raíz del repo.
3. Restaura el respaldo con la **versión anterior**: `python3 tools/prueba-chrome/importar_respaldo.py <html viejo> <respaldo>`.
4. Abre la **versión nueva** con el mismo perfil (`tools/prueba-chrome/perfil/`) y comprueba que los conteos de
   IndexedDB no bajaron, que no hay errores de la página y que el flujo cambiado funciona.
5. Anota la corrida en `docs/pruebas.md`.

## 5. Al terminar un cambio

- Marca la mejora en `docs/pendientes.md` (Estado: «Hecho (vX.Y)»).
- Agrega una fila a `docs/cambios.md` (C-xx) y, si se decidió algo, a `docs/decisiones.md` (D-xx).
- Actualiza la línea «Estado al …» y la versión del `README.md`, y la tabla de requisitos FAR-RF si el sistema hace algo nuevo.
