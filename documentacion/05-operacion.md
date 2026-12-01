# 05 · Operación

| Campo | Valor |
| :-- | :-- |
| Proyecto | Sistema Farmacia (repositorio `Sistema-Farmacia`) |
| Documento | Operación: ponerlo en internet, migrar los datos, respaldos y qué hacer si algo falla |
| Versión | 2.0 |
| Fecha | 30/11/2026 |
| Responsable | Hugo Rafael Zúñiga Daza |
| Revisado por | *(pendiente)* |
| Estado | Borrador para revisión. **Los pasos de Render y Neon todavía no se hicieron**: se hacen con las cuentas de Hugo |

> Redactado con asistencia de Claude (Anthropic).

## 1. Qué hace falta

- Cuenta de **GitHub** (ya está: `hugozuniga770`), **Render** y **Neon**. Las de Render y Neon pueden ser las mismas de Bot-WhatsApp.
- El repositorio en **público** (D-10): GitHub → Settings → General → Danger Zone → Change visibility → Public.
- Un **respaldo `.sql` actual** de la versión HTML, para migrar los datos.

## 2. Ponerlo en internet (una vez, unos 20 minutos)

### Paso 1 · La base de datos en Neon

1. Entra a **console.neon.tech** → **New Project**. Nombre: `farmacia`. Región: **AWS US East (N. Virginia)**. PostgreSQL 17.
2. En **Connection Details**, copia la dirección que empieza con `postgresql://...` (la de **Pooled connection**, con `?sslmode=require`). Es tu `DATABASE_URL`: no la compartas.

### Paso 2 · El servicio en Render

1. Entra a **dashboard.render.com** → **New** → **Blueprint** → conecta el repositorio `hugozuniga770/Sistema-Farmacia`. Render lee `render.yaml`.
2. Te pide las variables que no puede inventar:

| Variable | Qué poner |
| :-- | :-- |
| `DATABASE_URL` | La dirección de Neon del paso 1 |
| `FARMACIA_ADMIN_USUARIO` | Tu usuario, por ejemplo `hugo` |
| `FARMACIA_ADMIN_CLAVE` | Tu contraseña (8 caracteres o más, que no sea común) |
| `FARMACIA_ADMIN_PIN` | Tu PIN de 4 cifras (el mismo que usabas) |

   `DJANGO_SECRET_KEY` y `COPIA_DIARIA_TOKEN` las genera Render solas.
3. **Apply**. La primera vez tarda unos 3 minutos: instala, crea las tablas en Neon y crea tu cuenta de **dueño**.
4. Abre la dirección que te da Render (la de la farmacia es `https://sistema-farmacia-gug1.onrender.com`) y entra con tu usuario y contraseña.

### Paso 3 · Mantenerlo despierto y la copia diaria (GitHub Actions)

Render gratis se duerme tras 15 minutos sin uso (D-16). Para que no tarde en la primera venta:

1. En Render → tu servicio → **Environment**, copia el valor de `COPIA_DIARIA_TOKEN`.
2. En GitHub → el repo → **Settings → Secrets and variables → Actions**:
   - pestaña **Variables** → **New repository variable**: `FARMACIA_URL` = la dirección de Render, sin `/` al final.
   - pestaña **Secrets** → **New repository secret**: `COPIA_DIARIA_TOKEN` = el valor que copiaste.
3. En **Actions → Mantener despierto y copia diaria → Run workflow**, pruébalo una vez. En SISTEMA → Respaldos aparece una «Copia diaria».

Desde ahí, GitHub visita el sistema cada 30 minutos de 08:00 a 22:30 (hora de Bolivia), el horario de ventas según el respaldo real, y guarda una copia a las 07:00.

**Horas gratis de Render:** son 750 al mes **por espacio de trabajo** y solo se gastan mientras el servidor está despierto (una pantalla abierta sin usar no lo despierta). Bots-WhatsApp se mantiene despierto todo el día y usa casi todas las de su espacio de trabajo, así que la farmacia va en un **espacio de trabajo propio** («Farmacia», servicio `sistema-farmacia`). El servicio que estuvo en el espacio del bot se borró el 01/12/2026; los datos no se movieron porque viven en Neon. Si un espacio pasa las 750 horas, Render apaga todos sus servicios gratis hasta el mes siguiente.

## 3. Migrar los datos de la versión HTML

1. En la PC de la farmacia, abre la versión HTML que usas hoy → **SISTEMA → Descargar Archivo .SQL**.
2. En el sistema nuevo, como dueño → **SISTEMA → Respaldos → Importar respaldo .SQL de la versión HTML**.
3. Elige el archivo y toca **Revisar**: dice cuántos productos y ventas trae, sin cambiar nada.
4. Elígelo de nuevo y toca **Importar**. Con el respaldo del 30/11/2026: 48.102 productos (1.029 activos en la caja) y 980 ventas.
5. Después: **SISTEMA → Limpieza de datos** (juntar duplicados, unificar categorías) e **INVENTARIO → Completar costos**.

**Si el archivo es muy grande para subirlo por la web** (Render gratis tiene 512 MB de memoria), impórtalo desde tu PC directo a Neon:

```bash
git clone https://github.com/hugozuniga770/Sistema-Farmacia.git
cd Sistema-Farmacia
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
export DATABASE_URL="postgresql://...la de Neon..."     # en Windows: $env:DATABASE_URL="..."
python manage.py migrate
python manage.py importar_respaldo ruta/al/respaldo.sql --usuario hugo
```

## 4. El día a día

| Cuándo | Quién | Qué |
| :-- | :-- | :-- |
| Al abrir | Cajero | CAJA pide abrir el turno con el efectivo inicial |
| Al vender | Cajero | Buscar o escanear, cobrar (F4), imprimir |
| Si hay que devolver o anular | Cajero + administrador | El administrador escribe su PIN en la caja |
| Al cerrar | Cajero | CAJA → Caja abierta → contar y cerrar |
| Cada día | Administrador | INICIO: «A Comprar», avisos de precio, vencimientos y bajo mínimo |
| Al llegar mercadería | Administrador | COMPRAS → recibir: sube el stock, costos y lotes |
| Cada semana | Dueño | SISTEMA → Descargar Archivo .SQL y guardarlo fuera de la computadora (USB o Drive) |
| Cada mes | Administrador | REPORTES → Excel del mes; Cierres de caja |

## 5. Copias y respaldos

| Qué | Cuándo | Dónde | Para qué |
| :-- | :-- | :-- | :-- |
| Copia de seguridad | Antes de importar, restaurar o borrar; una por día; cuando el dueño la pide | Dentro de la base (últimas 14) | Volver atrás un error de uso. Se restaura con el PIN del dueño |
| Respaldo `.sql` | Cuando el dueño lo descarga | Donde lo guardes | Plan B sin internet; llevar los datos a otra base |
| Historial de Neon | Automático | Neon (24 h en el plan gratis) | Si se rompe la base |

## 6. Si algo falla

| Qué pasa | Qué hacer |
| :-- | :-- |
| **Se cortó internet** | Abre `legado/Farmacia.html` (la v1.1) en la PC de la caja, restaura el último respaldo `.sql` y vende ahí. Al volver internet, carga a mano esas ventas en el sistema |
| La primera página tarda un minuto | Render estaba dormido. Revisa que el paso 3 esté hecho (Actions → la última corrida en verde) |
| «Demasiados intentos fallidos» | Espera 15 minutos, o el dueño cambia la contraseña en SISTEMA → Usuarios |
| Olvidaste la contraseña del dueño | Desde tu PC, con la `DATABASE_URL` de Neon (§3): `python manage.py changepassword hugo`. El plan gratis de Render no tiene consola |
| Una importación o un borrado por error | SISTEMA → Respaldos → la copia «Antes de…» → PIN → Restaurar |
| El despliegue no se actualiza | GitHub → Actions → **Pruebas**: si están en rojo, Render no despliega (a propósito) |
| El ticket sale cortado | En la ventana de impresión: tamaño 58 mm, márgenes «Ninguno», escala 100 % |

## 7. Costos

| Servicio | Plan | Costo |
| :-- | :-- | :-- |
| GitHub (repo público y Actions) | Gratis | USD 0 |
| Render | Free | USD 0 (Starter, si hace falta que nunca se duerma: USD 7 al mes) |
| Neon | Free (0,5 GB) | USD 0 |
