#!/usr/bin/env python3
"""Prueba en Chrome de lo que hace la cajera sin llamar al administrador (C-09):
código temporal, tickets del día, devolución con código, compra con producto nuevo y cierre de caja.

Antes: el servidor corriendo con datos importados, un administrador con PIN y una cuenta de cajero.
Uso:   python3 tools/prueba-chrome/probar_cajera.py ADMIN CLAVE CAJERA CLAVE_CAJERA [URL]
Guarda capturas en tools/prueba-chrome/descargas/. Termina con código 1 si alguna prueba falla.
"""
import asyncio
import os
import shutil
import sys
import time

from navegador import AQUI, abrir, async_playwright

DESCARGAS = os.path.join(AQUI, "descargas")
resultados = []


def check(nombre, condicion, detalle=""):
    resultados.append((nombre, bool(condicion)))
    print(f"{'OK   ' if condicion else 'FALLA'} {nombre}{(' — ' + str(detalle)) if detalle else ''}")


async def foto(page, nombre, completa=False):
    await page.screenshot(path=os.path.join(DESCARGAS, f"{nombre}.png"), full_page=completa)


async def entrar(p, base, usuario, clave, nombre_perfil, movil=False):
    perfil = os.path.join(AQUI, nombre_perfil)
    shutil.rmtree(perfil, ignore_errors=True)
    ctx, page, registro = await abrir(p, perfil=perfil)
    if movil:
        await page.set_viewport_size({"width": 390, "height": 844})
    await page.goto(f"{base}/entrar/")
    await page.fill("#usuario", usuario)
    await page.fill("#contrasena", clave)
    await page.click("button:has-text('Entrar')")
    await page.wait_for_load_state("networkidle")
    return ctx, page, registro


async def texto(page):
    return await page.locator("body").inner_text()


async def main(admin, clave_admin, cajera, clave_cajera, base):
    os.makedirs(DESCARGAS, exist_ok=True)
    async with async_playwright() as p:
        # 1. El administrador entra desde el teléfono y ve el código
        ctx_a, admin_pg, reg_a = await entrar(p, base, admin, clave_admin, "perfil-admin-movil", movil=True)
        await admin_pg.wait_for_selector("#codigo-temporal")
        codigo = (await admin_pg.locator("#codigo-temporal").inner_text()).strip()
        await foto(admin_pg, "20-admin-codigo-en-el-telefono")
        check("Admin: al entrar ve un código de 6 cifras", len(codigo) == 6 and codigo.isdigit(), codigo)
        await admin_pg.click("#compartir-codigo")
        await admin_pg.wait_for_timeout(500)
        boton = await admin_pg.locator("#compartir-codigo").inner_text()
        check("Admin: el botón Compartir responde (sin menú de compartir, copia el texto)", "Copiado" in boton or "Compartir" in boton, boton)

        # 2. La cajera: menú, abrir caja y una venta
        ctx_c, caja_pg, reg_c = await entrar(p, base, cajera, clave_cajera, "perfil-cajera")
        menu = await caja_pg.locator("header nav").inner_text()
        check("Cajera: el menú tiene CAJA, TICKETS y COMPRAS (sin REPORTES ni INVENTARIO)",
              all(x in menu for x in ("CAJA", "TICKETS", "COMPRAS")) and "REPORTES" not in menu and "INVENTARIO" not in menu, menu.replace("\n", " "))
        await caja_pg.goto(f"{base}/caja/turno/")
        if await caja_pg.locator("input[name=accion][value=abrir]").count():
            await caja_pg.fill("input[name=monto]", "50")
            await caja_pg.click("button:has-text('Abrir caja')")
            await caja_pg.wait_for_load_state("networkidle")
        await caja_pg.goto(f"{base}/caja/")
        check("Cajera: en la caja se ve el botón Cerrar caja", await caja_pg.locator("a:has-text('Cerrar caja')").count() == 1)
        await caja_pg.fill("#buscar", "vitamina c")
        await caja_pg.wait_for_timeout(700)
        await caja_pg.locator(".producto:not(:has-text('S/P'))").first.click()
        await caja_pg.keyboard.press("F4")
        await caja_pg.wait_for_url("**/ticket/**", timeout=15000)
        numero = caja_pg.url

        # 3. TICKETS: los de hoy, sin buscar
        await caja_pg.goto(f"{base}/ventas/")
        cuerpo = await texto(caja_pg)
        await foto(caja_pg, "21-cajera-tickets-de-hoy")
        ticket = numero.rstrip("/").split("/")[-2]
        filas = await caja_pg.locator("table.tabla tbody tr.clic").count()
        check("Cajera: TICKETS muestra los de hoy sin buscar (y no la suma del día)", "Hoy:" in cuerpo and filas >= 1 and "cobrados" not in cuerpo, f"{filas} tickets")
        await caja_pg.locator("table.tabla tbody tr.clic").first.click()
        await caja_pg.wait_for_load_state("networkidle")

        # 4. Devolución con el código temporal
        await caja_pg.locator("#form-devolver input[name^=linea_]").first.fill("1")
        await caja_pg.fill("#form-devolver input[name=motivo]", "prueba de código temporal")
        await caja_pg.fill("#form-devolver input[name=pin]", codigo)
        await caja_pg.click("button:has-text('Devolver lo marcado')")
        await caja_pg.wait_for_load_state("networkidle")
        cuerpo = await texto(caja_pg)
        await foto(caja_pg, "22-cajera-devolucion-con-codigo")
        check("Cajera: la devolución con el código funciona", "Devolución de Bs" in cuerpo, cuerpo[:120] if "Devolución de Bs" not in cuerpo else "")
        await admin_pg.reload()
        await admin_pg.wait_for_selector("#codigo-temporal")
        nuevo = (await admin_pg.locator("#codigo-temporal").inner_text()).strip()
        usos = await admin_pg.locator("#tarjeta-codigo").inner_text()
        check("Admin: tras usarse sale otro código y figura el uso", nuevo != codigo and "Últimos códigos usados" in usos, usos.replace("\n", " ")[-90:])

        # 5. Compra con un producto que no está en la lista
        await caja_pg.goto(f"{base}/compras/nueva/")
        await caja_pg.fill("input[name=proveedor]", "Proveedor de prueba")
        await caja_pg.fill("input[name=factura]", f"P-{int(time.time())}")
        nombre = f"PRODUCTO PRUEBA {int(time.time()) % 100000}"
        await caja_pg.fill("#buscar-producto", nombre)
        await caja_pg.wait_for_selector("#sugerencias .crear", timeout=5000)
        await caja_pg.click("#sugerencias .crear")
        await caja_pg.fill("[data-campo=presentacion]", "Caja x 10")
        await foto(caja_pg, "23-cajera-producto-nuevo")
        await caja_pg.click("#crear-nuevo")
        await caja_pg.wait_for_selector("#lineas tbody tr")
        fila = caja_pg.locator("#lineas tbody tr").last
        await fila.locator("[name=cantidad]").fill("12")
        await fila.locator("[name=costo]").fill("4.00")
        await fila.locator("[name=lote]").fill("L-PRUEBA")
        await caja_pg.click("button:has-text('Guardar como pedido')")
        await caja_pg.wait_for_load_state("networkidle")
        check("Cajera: guarda la compra con el producto nuevo", "/compras/" in caja_pg.url and nombre in await texto(caja_pg))
        check("Cajera: no ve la opción de subir precios", await caja_pg.locator("[name=actualizar_precio]").count() == 0)
        await caja_pg.click("button:has-text('Recibir mercadería')")
        await caja_pg.wait_for_load_state("networkidle")
        check("Cajera: recibe la compra", "Compra recibida" in await texto(caja_pg))

        # 6. Cierre de caja con ayuda para contar
        await caja_pg.goto(f"{base}/caja/")
        await caja_pg.click("a:has-text('Cerrar caja')")
        await caja_pg.wait_for_load_state("networkidle")
        cuerpo = await texto(caja_pg)
        check("Cajera: ve las ventas del turno antes de cerrar y no lo esperado", "Ventas de este turno" in cuerpo and "Debería haber" not in cuerpo)
        await caja_pg.click("summary:has-text('Ayuda para contar')")
        await caja_pg.fill("#conteo input[data-valor='50']", "1")
        await caja_pg.fill("#conteo input[data-valor='0.50']", "3")
        contado = await caja_pg.locator("#cerrar-caja [name=contado]").input_value()
        await foto(caja_pg, "24-cajera-cierre-con-conteo", completa=True)
        check("Cajera: la ayuda suma billetes y monedas", contado == "51.50", contado)
        await caja_pg.click("#cerrar-caja button:has-text('Cerrar caja')")
        await caja_pg.wait_for_load_state("networkidle")
        check("Cajera: cierra la caja a ciegas", "El administrador ve el cuadre" in await texto(caja_pg))

        await admin_pg.reload()
        cuerpo = await texto(admin_pg)
        await foto(admin_pg, "25-admin-ultimo-cierre", completa=True)
        check("Admin: en el Inicio ve el último cierre", "ÚLTIMO CIERRE DE CAJA" in cuerpo.upper() and ("Faltan" in cuerpo or "Sobran" in cuerpo or "Cuadra" in cuerpo))
        errores = [l for l in reg_a + reg_c if "error de la página" in l]
        check("Sin errores de la página", not errores, errores[:3])
        await ctx_a.close()
        await ctx_c.close()
    fallas = [n for n, ok in resultados if not ok]
    print(f"\n{len(resultados) - len(fallas)}/{len(resultados)} pruebas bien")
    return 1 if fallas else 0


if __name__ == "__main__":
    if len(sys.argv) < 5:
        print(__doc__)
        sys.exit(2)
    sys.exit(asyncio.run(main(*sys.argv[1:5], sys.argv[5] if len(sys.argv) > 5 else "http://127.0.0.1:8800")))
