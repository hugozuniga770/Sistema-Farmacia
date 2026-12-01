# 04 · Seguridad y privacidad

| Campo | Valor |
| :-- | :-- |
| Proyecto | Sistema Farmacia (repositorio `Sistema-Farmacia`) |
| Documento | Seguridad y privacidad |
| Versión | 2.0 |
| Fecha | 30/11/2026 |
| Responsable | Hugo Rafael Zúñiga Daza |
| Revisado por | *(pendiente)* |
| Estado | Borrador para revisión |

> Redactado con asistencia de Claude (Anthropic).

## 1. Qué se protege

| Dato | Dónde está | Quién lo ve |
| :-- | :-- | :-- |
| Ventas, costos, ganancias | PostgreSQL (Neon) | Administrador y dueño |
| Precios y stock | PostgreSQL | Todos los que entran (el cajero no ve costos) |
| Clientes y pacientes (nombre, NIT/CI, teléfono, notas) | PostgreSQL | Administrador y dueño; el cajero solo ve el nombre al escribir el NIT |
| Receta (médico, n.º, CI del paciente si es controlado) | En la venta | Administrador y dueño |
| Contraseñas y PIN | Con hash (PBKDF2 de Django) | Nadie, ni el dueño |
| Respaldos `.sql` y copias | Descargas del dueño o administrador; copias dentro de la base | Quien los tenga: guárdalos en un lugar seguro |

**El repositorio es público (D-10) y no tiene datos del negocio (D-09):** solo código y datos de ejemplo. El `.gitignore` deja fuera los `.sql`, los Excel, `.env` y `db.sqlite3`.

## 2. Controles

| ID | Control |
| :-- | :-- |
| SEG-01 | Todo pide iniciar sesión (`comun/middleware.py`), salvo `/entrar/`, `/salud/` y la copia diaria con token |
| SEG-02 | 5 intentos fallidos de entrar bloquean ese usuario 15 minutos |
| SEG-03 | Contraseñas de 8 caracteres o más, que no sean comunes ni solo números (validadores de Django) |
| SEG-04 | Permisos por perfil en cada vista (`solo_admin`, `solo_dueno`) **y** en cada servicio (`verificar_es_administrador`, `verificar_es_dueno`, `verificar_puede_gestionar`). Si una vista se olvida de chequear, el servicio igual rechaza |
| SEG-05 | Anular, devolver y lo grande de un cajero piden el PIN de un administrador o del dueño. Queda quién autorizó |
| SEG-06 | Restaurar, reemplazar datos y borrar todo: solo el dueño, con PIN, y siempre después de una copia de seguridad |
| SEG-07 | En el servidor: HTTPS obligatorio, HSTS 30 días, cookies de sesión y CSRF solo por HTTPS, protección contra clickjacking |
| SEG-08 | La copia diaria se pide con un token secreto en la cabecera `X-Token`, comparado en tiempo constante. Sin token configurado, la ruta no responde |
| SEG-09 | La auditoría registra quién hizo qué, sin guardar contraseñas ni PIN |
| SEG-10 | La IP para el bloqueo se toma del último valor de `X-Forwarded-For` (el que agrega Render), no del primero, que lo escribe quien hace la petición |

## 3. Privacidad de pacientes

- La ficha del paciente guarda **contacto e historial de compras y servicios**. Las notas dicen «sin diagnósticos ni datos clínicos».
- El CI del paciente solo se pide para medicamentos controlados.
- Si un cliente pide borrar sus datos, el dueño puede borrar el cliente desde el panel técnico (`/admin/`); sus ventas quedan sin cliente asociado, con el nombre que se escribió en ese momento.

## 4. Riesgos que quedan

| Riesgo | Qué hacer |
| :-- | :-- |
| Alguien ve un PIN al escribirlo en la caja | Cambiar el PIN en SISTEMA → Usuarios. Cada administrador tiene el suyo |
| Se pierde la contraseña del dueño | Desde la PC, con la `DATABASE_URL` de Neon: `python manage.py changepassword hugo` (05 · Operación, §6) |
| Se filtra un respaldo `.sql` | Tiene todo el negocio: no lo compartas ni lo subas a ningún repositorio |
| Neon o Render caen | Restaurar el último respaldo en `legado/Farmacia.html` y seguir vendiendo (05 · Operación, §6) |
