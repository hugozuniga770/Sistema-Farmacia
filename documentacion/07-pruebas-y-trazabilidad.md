# 07 · Pruebas y trazabilidad

| Campo | Valor |
| :-- | :-- |
| Proyecto | Sistema Farmacia (repositorio `Sistema-Farmacia`) |
| Documento | Pruebas y trazabilidad |
| Versión | 2.0 |
| Fecha | 30/11/2026 |
| Responsable | Hugo Rafael Zúñiga Daza |
| Revisado por | *(pendiente)* |
| Estado | Borrador para revisión |

> Redactado con asistencia de Claude (Anthropic). Las pruebas usan datos de ejemplo; el respaldo real se usa solo en la PC, fuera del repositorio (D-09, D-12).

## 1. Cómo se ejecutan

**Pruebas del servidor (pytest):**

```bash
pip install -r requirements.txt
python -m pytest                       # con SQLite
DATABASE_URL=postgresql://... python -m pytest   # con PostgreSQL (como en GitHub Actions)
```

**Prueba de punta a punta en Chrome** (sobre una base con el respaldo real importado):

```bash
cd tools/prueba-chrome && npm install          # una vez: copias locales de las librerías
python manage.py runserver 127.0.0.1:8800      # en otra terminal, en la raíz
python3 tools/prueba-chrome/probar_django.py USUARIO CLAVE PIN http://127.0.0.1:8800 CAJERO CLAVE_CAJERO
```

**Versión HTML** (`legado/`): `importar_respaldo.py` (v1.0) y `probar_v11.py` (v1.1), con `python3 -m http.server 8765` en la raíz.

## 2. Resultados

| Corrida | Fecha | Resultado |
| :-- | :-- | :-- |
| v2.0 · pytest con SQLite | 30/11/2026 | **74 passed** |
| v2.0 · pytest con PostgreSQL 16 real | 30/11/2026 | **74 passed** (el CI usa PostgreSQL 17) |
| v2.0 · `makemigrations --check` y `check --deploy` | 30/11/2026 | Sin migraciones pendientes; avisos solo de HSTS para subdominios y precarga (a propósito: `onrender.com` no es nuestro) |
| v2.0 · migrar el respaldo real del 30/11/2026 a PostgreSQL | 30/11/2026 | **5,6 s**: 48.102 productos (1.029 activos, 9 servicios), 980 ventas, 0 errores. Total vendido **Bs 88.473,15**, igual al centavo que el respaldo. Ganancia confirmada Bs 54.278,27 y Bs 17.911,70 vendidos sin costo (antes figuraban Bs 69.273,72 de ganancia) |
| v2.0 · las 38 pantallas con los datos reales | 30/11/2026 | Todas 200. La más lenta, el Excel del inventario completo: 5,3 s |
| v2.0 · punta a punta en Chrome (administrador y cajero) | 30/11/2026 | **32 de 32 OK**: entrar, abrir caja, buscar, Enter, F8, carrito tras recargar, vuelto, F4, ticket de 48 mm al imprimir, PIN incorrecto y correcto al anular, NIT recordado, edición en la fila; el cajero solo ve CAJA y TICKETS, bajar un precio pide autorización y con el PIN se cobra; sin errores de la página |
| v2.0 · modo producción (gunicorn, `DJANGO_DEBUG=0`) | 30/11/2026 | Archivos estáticos con versión (WhiteNoise), HTTP redirige a HTTPS |
| C-09 · pytest con SQLite y con PostgreSQL 16 | 05/12/2026 | **94 passed** en los dos (20 nuevas: `test_codigo_temporal.py`, `test_cajera.py`) |
| C-09 · punta a punta en Chrome, `probar_cajera.py` | 05/12/2026 | **15 de 15 OK** con el respaldo del 30/11 importado: el administrador ve el código en el teléfono y lo comparte; la cajera ve CAJA, TICKETS y COMPRAS, los tickets de hoy sin buscar, devuelve con el código; el administrador ve otro código y el uso; la cajera crea un producto nuevo en una compra, la guarda y la recibe sin opción de subir precios; ve las ventas del turno, cuenta billetes y monedas (51,50) y cierra a ciegas; el administrador ve el último cierre; sin errores de la página |
| C-09 · `probar_django.py` (regresión) | 05/12/2026 | **32 de 32 OK** |
| Plan B · la v1.1 restaura el respaldo que exporta la v2.0 | 30/11/2026 | 48.102 productos y 981 ventas en el navegador, sin errores |
| v1.1 · `probar_v11.py` | 30/11/2026 | 27 de 27 OK |
| **Render y Neon reales** | — | **Pendiente**: se hace con las cuentas de Hugo (05 · Operación, §2) |
| **Impresora térmica real** | — | **Pendiente**: las reglas de impresión son las de la v1.x; falta imprimir un ticket en la farmacia |

## 3. Trazabilidad

| Requisito | Pruebas (pytest, en `tests/`) | Punta a punta |
| :-- | :-- | :-- |
| FAR-RF-01 búsqueda | `test_inventario.py::test_busca_sin_tildes_ni_mayusculas_y_solo_activos`, `test_busca_por_codigo_de_barras` | Busca «rowachol», Enter |
| FAR-RF-02 carrito | `test_caja.py::test_cantidad_cero_o_negativa_se_rechaza` | Carrito tras recargar |
| FAR-RF-03, 47 clientes | `test_caja.py::test_cliente_con_nit_se_recuerda` | NIT recordado |
| FAR-RF-04, 30 pagos y turno | `test_caja.py::test_pago_mixto_tiene_que_sumar_el_total`, `test_vuelto`, `test_sin_turno_abierto_no_se_cobra`, `test_turno_esperado_y_cierre_con_diferencia` | Abrir caja, vuelto |
| FAR-RF-05 ganancia | `test_caja.py::test_producto_sin_costo_no_cuenta_como_ganancia`, `test_servicio_no_descuenta_stock_ni_va_a_comprar_y_cuenta_como_ganancia` | — |
| FAR-RF-06, 07 stock y «A Comprar» | `test_caja.py::test_cobrar_guarda_venta_descuenta_stock_y_suma_a_comprar`, `test_stock_nunca_queda_negativo_y_se_puede_vender_sin_stock` | — |
| FAR-RF-08 avisos | `test_caja.py::test_un_solo_aviso_por_producto_vendido_a_otro_precio` | — |
| FAR-RF-09 ticket | `test_cuentas_y_vistas.py::test_flujo_de_caja_por_la_api` | Ticket de 48 mm |
| FAR-RF-13 edición en la fila | `test_inventario.py::test_cajero_no_edita_precios` | Edición en la fila |
| FAR-RF-15, 16 reportes | `test_respaldo.py::test_reportes_restan_devoluciones_y_separan_sin_costo`, `test_mes_de_las_ventas_en_hora_de_bolivia` | Reportes, gráficos, meses |
| FAR-RF-17, 34 anular y devolver | `test_anular_devolver.py` (5 pruebas) | PIN incorrecto y correcto |
| FAR-RF-18, 19, 53 migrar y exportar | `test_respaldo.py::test_leer_respaldo_v10_sin_tocar_la_base`, `test_importar_respaldo_v10`, `test_exportar_e_importar_da_lo_mismo`, `test_archivo_que_no_es_respaldo_no_cambia_nada`, `test_producto_sin_nombre_queda_inactivo` | Plan B |
| FAR-RF-20, 54 zona de peligro y copias | `test_respaldo.py::test_borrar_todo_solo_el_dueno_con_la_palabra_y_copia`, `test_copia_y_restaurar_solo_el_dueno`, `test_copia_diaria_una_por_dia`, `test_cuentas_y_vistas.py::test_copia_diaria_solo_con_token` | — |
| FAR-RF-31, 62 descuentos y autorización | `test_caja.py::test_descuento_de_cajero_hasta_10_por_ciento`, `test_perfiles.py::test_cajero_que_baja_un_precio_necesita_el_pin`, `test_descuento_alto_de_cajero_con_pin`, `test_la_caja_pide_autorizacion_por_la_api` | Autorización del cajero |
| FAR-RF-35 receta | `test_caja.py::test_receta_obligatoria_para_controlados` | — |
| FAR-RF-36 otro servicio | `test_caja.py::test_otro_servicio_obliga_a_escribir_que_fue` | F8 |
| FAR-RF-37 médicos | `test_caja.py::test_comision_del_medico_se_resta_de_la_ganancia` | — |
| FAR-RF-40 lotes | `test_inventario.py::test_se_vende_primero_lo_que_vence_antes`, `test_estado_de_vencimiento` | — |
| FAR-RF-41, 42 kardex, ajustes, conteo | `test_inventario.py::test_ajuste_pide_motivo_y_queda_en_el_kardex`, `test_conteo_fisico_ajusta_solo_lo_distinto` | — |
| FAR-RF-43, 44 mínimos y alternativas | `test_inventario.py::test_minimo_sugerido`, `test_alternativas_por_compuesto_con_stock` | — |
| FAR-RF-45 compras | `test_inventario.py::test_recibir_compra_sube_stock_costo_lote_y_descuenta_a_comprar` | — |
| FAR-RF-50 a 52 limpieza | `test_respaldo.py::test_juntar_duplicados_identicos_suma_stock_y_repunta_ventas`, `test_recategorizar_por_compuestos`, `test_completar_costo_corrige_ventas_pasadas`, `test_inventario.py::test_categoria_canonica_y_por_compuestos`, `test_parece_servicio` | — |
| FAR-RF-60 entrar | `test_cuentas_y_vistas.py::test_todo_pide_iniciar_sesion`, `test_entrar_y_bloqueo_tras_5_intentos`, `test_entrar_bien` | Entrar |
| FAR-RF-61 cajero | `test_perfiles.py::test_cajero_solo_ve_la_caja` (5; compras sí, D-24), `test_cajero_ve_caja_turno_y_tickets`, `test_cajero_no_ve_costos`, `test_cajero_no_ve_la_ganancia_de_una_venta_ni_el_cuadre` | Menú del cajero |
| FAR-RF-63, 64, 66 administrador y dueño | `test_perfiles.py::test_administrador_maneja_solo_cajeros`, `test_dueno_maneja_los_tres_perfiles`, `test_el_pin_del_dueno_tambien_autoriza`, `test_solo_el_dueno_ve_la_zona_de_peligro`, `test_primer_despliegue_crea_al_dueno`, `test_cuentas_y_vistas.py::test_no_se_desactiva_el_ultimo_dueno`, `test_importar_con_datos_pide_reemplazar_pin_y_hace_copia` | — |
| FAR-RF-67 a 69 código temporal | `test_codigo_temporal.py` (11 pruebas: 6 cifras y fin del día, un solo uso, vencido, cambiar, no se gasta si falla, el cajero no tiene, descuento con código, bloqueo tras 5 fallos, el PIN sigue, copias solo con PIN, pantallas) | `probar_cajera.py` |
| FAR-RF-70, 71 compras de la cajera | `test_cajera.py::test_la_cajera_carga_y_recibe_una_factura_sin_tocar_precios`, `test_producto_nuevo_desde_la_compra_toma_el_precio_sugerido_al_recibir`, `test_producto_nuevo_con_precio_y_sin_duplicados`, `test_el_pedido_desde_a_comprar_sigue_siendo_del_administrador`, `test_pantallas_de_compras_para_la_cajera` | `probar_cajera.py` |
| FAR-RF-72 tickets | `test_cajera.py::test_tickets_muestra_los_de_hoy_y_busca_por_producto`, `test_el_administrador_ve_lo_cobrado_del_dia` | `probar_cajera.py` |
| FAR-RF-73 cierre de caja | `test_cajera.py::test_la_cajera_revisa_las_ventas_del_turno_y_cierra_a_ciegas`, `test_el_inicio_del_administrador_muestra_el_ultimo_cierre` | `probar_cajera.py` |
| FAR-RF-74 punto decimal | `test_cajera.py::test_los_montos_van_con_punto_en_los_campos_de_numero` | Recibir una compra en Chrome |
| FAR-RF-75 precio de venta en la compra | `test_cajera.py::test_el_precio_de_venta_de_la_compra_cambia_el_precio_y_no_el_costo`, `test_el_formulario_de_compra_guarda_el_precio_de_venta` | En Chrome (05/12/2026): costo 10 sugiere 13,50 sin llenar el precio; con 90 el costo sigue en 10; tocar el sugerido pone 13,50; guarda costo 10 y precio 90 |
| FAR-RT-07 velocidad | — | Búsqueda < 0,1 s (38 pantallas medidas) |
| FAR-RT-09 CI | `.github/workflows/pruebas.yml` | — |
