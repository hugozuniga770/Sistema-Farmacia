# AGENTS.md — cómo trabajar en Sistema Farmacia

Reglas cortas para quien programa en este repositorio, persona o asistente de IA. La guía completa está en [`CLAUDE.md`](CLAUDE.md).

## Reglas

1. **Capas:** `views.py` recibe y responde; `servicios.py` orquesta y guarda en transacciones; `reglas.py` decide y lanza `Rechazo("causa")`. Las vistas no deciden reglas; las reglas no tocan la base.
2. **Rechazos con su causa**, en español y diciendo qué hacer. En las rutas `/api/` llegan como `{"causa": "..."}`; `NecesitaAutorizacion` agrega `"autorizacion": true` y la caja pide el PIN.
3. **Permisos en la vista y en el servicio:** `solo_admin` / `solo_dueno` y `verificar_es_administrador` / `verificar_es_dueno` / `verificar_puede_gestionar`.
4. **Nunca se pierde un dato** y los respaldos de la v1.x se siguen leyendo (`respaldo/legado.py`).
5. **Hora de America/La_Paz** (`comun.tiempo`); montos con `comun.dinero.bs` (Decimal).
6. **Datos de ejemplo** en las pruebas; nunca datos reales de la farmacia. Nunca subas `.sql`, `.xlsx`, `.env` ni `db.sqlite3`.
7. **Un test por regla nueva** en `tests/`; `python -m pytest` en verde antes de subir.
8. **Documentación:** fila en `documentacion/08-registro-de-cambios.md`; requisito y prueba en 02 y 07.

## Comandos

```
python -m pytest                          # pruebas
python manage.py makemigrations           # después de cambiar un modelo
python manage.py runserver                # en la PC
python manage.py importar_respaldo X.sql --usuario hugo
python manage.py exportar_respaldo X.sql  # para legado/Farmacia.html
```
