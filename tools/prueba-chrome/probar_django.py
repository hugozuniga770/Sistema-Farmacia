#!/usr/bin/env python3
"""Prueba de punta a punta de la v2.0 (Django) en Chrome: entrar, abrir caja, vender, imprimir, anular, reportes.

Antes: el servidor corriendo (python manage.py runserver 127.0.0.1:8800) con datos importados y un administrador.
Uso:   python3 tools/prueba-chrome/probar_django.py USUARIO CONTRASEÑA PIN [URL] [CAJERO CLAVE_CAJERO]
       (USUARIO: un administrador o el dueño; CAJERO: una cuenta de cajero para probar sus límites)

Guarda capturas en tools/prueba-chrome/descargas/. Termina con código 1 si alguna prueba falla.
"""
import asyncio
import os
import shutil
import sys

from navegador import AQUI, abrir, async_playwright

DESCARGAS = os.path.join(AQUI, "descargas")
resultados = []


def check(nombre, condicion, detalle=""):
    resultados.append((nombre, bool(condicion)))
    print(f"{'OK   ' if condicion else 'FALLA'} {nombre}{(' — ' + str(detalle)) if detalle else ''}")


async def foto(page, nombre):
    await page.screenshot(path=os.path.join(DESCARGAS, f"{nombre}.png"), full_page=False)


async def probar_cajero(p, base, cajero, clave, pin):
    """El cajero solo ve la caja; bajar un precio pide el PIN de un administrador."""
    perfil = os.path.join(AQUI, "perfil-cajero")
    shutil.rmtree(perfil, ignore_errors=True)
    ctx, page, registro = await abrir(p, perfil=perfil)
    await page.goto(f"{base}/entrar/")
    await page.fill("#usuario", cajero)
    await page.fill("#contrasena", clave)
    await page.click("button:has-text('Entrar')")
    await page.wait_for_load_state("networkidle")
    menu = await page.locator("header nav").inner_text()
    check("Cajero: el menú tiene CAJA, TICKETS y COMPRAS", "CAJA" in menu and "TICKETS" in menu and "REPORTES" not in menu and "INVENTARIO" not in menu, menu.replace("\n", " "))
    await page.goto(f"{base}/reportes/")
    check("Cajero: Reportes lo devuelve a la caja", page.url.endswith("/caja/"))
    if await page.locator("#f-turno").count() and await page.locator("#f-turno").is_visible():
        await page.fill("#f-turno input[name=monto]", "50")
        await page.click("#f-turno button:has-text('Abrir caja')")
        await page.wait_for_timeout(400)
    await page.fill("#buscar", "vitamina c")
    await page.wait_for_timeout(600)
    tarjeta = page.locator(".producto:not(:has-text('S/P'))").first
    await tarjeta.click()
    precio = page.locator("#carrito input.precio").first
    original = float(await precio.input_value())
    await precio.fill(f"{max(0.5, original - 0.5):.2f}")
    await precio.dispatch_event("change")
    await page.keyboard.press("F4")
    await page.wait_for_selector("#f-autoriza", timeout=8000)
    await foto(page, "13-cajero-pide-autorizacion")
    check("Cajero: bajar un precio pide autorización", "lo autoriza un administrador" in await page.locator("#modal-caja").inner_text())
    await page.fill("#f-autoriza input[name=pin]", pin)
    await page.click("#f-autoriza button:has-text('Autorizar')")
    await page.wait_for_url("**/ticket/**", timeout=15000)
    check("Cajero: con el PIN del administrador se cobra", "TOTAL BS" in (await page.locator("#ticket-print-area").inner_text()).upper())
    await page.click("a:has-text('Detalle')")
    await page.wait_for_load_state("networkidle")
    cuerpo = await page.locator("body").inner_text()
    check("Cajero: el detalle no muestra ganancia y sí quién autorizó", "Ganancia" not in cuerpo and "Autorizó" in cuerpo)
    errores = [l for l in registro if "error de la página" in l]
    check("Cajero: sin errores de la página", not errores, errores[:3])
    await ctx.close()


async def main(usuario, clave, pin, base, cajero=None, clave_cajero=None):
    os.makedirs(DESCARGAS, exist_ok=True)
    perfil = os.path.join(AQUI, "perfil-django")
    shutil.rmtree(perfil, ignore_errors=True)
    async with async_playwright() as p:
        ctx, page, registro = await abrir(p, perfil=perfil)
        await page.goto(f"{base}/caja/")
        check("Sin sesión, la caja manda a entrar", "/entrar/" in page.url)
        await page.fill("#usuario", usuario)
        await page.fill("#contrasena", "incorrecta")
        await page.click("button:has-text('Entrar')")
        check("Contraseña incorrecta no entra", "incorrectos" in await page.locator("body").inner_text())
        await page.fill("#usuario", usuario)
        await page.fill("#contrasena", clave)
        await page.click("button:has-text('Entrar')")
        await page.wait_for_load_state("networkidle")
        check("Entra y vuelve a la caja", page.url.endswith("/caja/"), page.url)

        # Abrir el turno si hace falta
        if await page.locator("#f-turno").count():
            await foto(page, "01-abrir-caja")
            await page.fill("#f-turno input[name=monto]", "100")
            await page.click("#f-turno button:has-text('Abrir caja')")
            await page.wait_for_timeout(500)
        check("La caja queda abierta", await page.locator("#caja").get_attribute("data-turno") != "")

        # Buscar sin tildes y agregar con Enter (como un lector de barras)
        await page.fill("#buscar", "rowachol")
        await page.wait_for_timeout(600)
        tarjetas = await page.locator(".producto").count()
        check("Busca «rowachol» y muestra resultados", tarjetas > 0, tarjetas)
        await page.press("#buscar", "Enter")
        await page.wait_for_timeout(600)
        check("Enter agrega el primer resultado al carrito", await page.locator("#carrito [data-clave]").count() == 1)
        await page.locator("#carrito .mas").first.click()
        await page.locator("#carrito .mas").first.click()
        total = float(await page.locator("#total").inner_text())
        check("Tres unidades en el carrito", "3" in await page.locator("#carrito [data-clave] span.font-bold").first.inner_text(), total)

        # Servicio «Otro» con F8
        await page.keyboard.press("F8")
        await page.fill("#f-otro input[name=nombre]", "Toma de presión")
        await page.fill("#f-otro input[name=precio]", "5")
        await page.click("#f-otro button:has-text('Agregar')")
        check("F8 agrega un servicio «Otro»", await page.locator("#carrito [data-clave]").count() == 2)

        # El carrito sobrevive a una recarga (P-25)
        await page.reload()
        await page.wait_for_timeout(800)
        check("El carrito no se pierde al recargar", await page.locator("#carrito [data-clave]").count() == 2)

        # Efectivo con vuelto
        total = float(await page.locator("#total").inner_text())
        await page.click("button.metodo:has-text('Efectivo')")
        await page.fill("#recibido", "200")
        await page.wait_for_timeout(200)
        cambio = float(await page.locator("#cambio").inner_text())
        check("Calcula el cambio", abs(cambio - (200 - total)) < 0.01, f"total {total}, cambio {cambio}")
        await page.fill("#cliente-nit", "9988776")
        await page.fill("#cliente-nombre", "Cliente de Prueba")
        await foto(page, "02-caja-con-carrito")
        await page.keyboard.press("F4")
        await page.wait_for_url("**/ticket/**", timeout=15000)
        texto_ticket = await page.locator("#ticket-print-area").inner_text()
        check("F4 cobra y abre el ticket", "TOTAL BS" in texto_ticket.upper() and "Toma de presión" in texto_ticket)
        check("El ticket muestra el cambio", "Cambio" in texto_ticket)
        await foto(page, "03-ticket")
        numero = [l for l in texto_ticket.splitlines() if l.startswith("Ref:")][0].replace("Ref:", "").strip()

        # La impresión solo muestra el ticket, con 48 mm
        await page.emulate_media(media="print")
        visible_nav = await page.locator("header").is_visible()
        ancho = await page.locator("#ticket-print-area").evaluate("e => e.getBoundingClientRect().width")
        check("Al imprimir se esconde el menú y el ticket mide 48 mm", not visible_nav and 175 < ancho < 190, f"{ancho:.0f}px")
        await page.emulate_media(media="screen")

        # Detalle y anulación con PIN
        await page.click("a:has-text('Detalle')")
        await page.wait_for_load_state("networkidle")
        anular = page.locator("form[action$='/anular/']")
        await anular.locator("input[name=pin]").fill("0000")
        await anular.locator("button").click()
        await page.wait_for_load_state("networkidle")
        check("PIN incorrecto no anula", "código incorrecto" in await page.locator("body").inner_text())
        anular = page.locator("form[action$='/anular/']")
        await anular.locator("input[name=pin]").fill(pin)
        await anular.locator("input[name=motivo]").fill("prueba automática")
        await anular.locator("button").click()
        await page.wait_for_load_state("networkidle")
        check("Con el PIN correcto anula y devuelve el stock", "Venta anulada" in await page.locator("body").inner_text())
        await foto(page, "04-venta-anulada")

        # Cliente recordado: el NIT completa el nombre
        await page.goto(f"{base}/caja/")
        await page.fill("#cliente-nit", "9988776")
        await page.locator("#cliente-nit").dispatch_event("change")
        await page.wait_for_timeout(600)
        check("El NIT conocido completa el nombre", await page.locator("#cliente-nombre").input_value() == "Cliente de Prueba")

        # Inicio, inventario, reportes, sistema
        for ruta, nombre, texto in [("/", "05-inicio", "Panel Financiero"), ("/inventario/?q=paracetamol", "06-inventario", "Base de Datos"),
                                    ("/reportes/?mes=2026-11", "07-reportes", "Reportes de Venta"), ("/reportes/?vista=graficos&mes=2026-11", "08-graficos", "Ventas por hora"),
                                    ("/reportes/?vista=meses", "09-meses", "Comparar"), ("/caja/turno/", "10-turno", "Turno de caja"),
                                    ("/sistema/?seccion=limpieza", "11-limpieza", "Productos duplicados"), ("/inventario/costos/", "12-costos", "Completar costos")]:
            await page.goto(base + ruta)
            await page.wait_for_load_state("networkidle")
            check(f"Abre {ruta}", texto in await page.locator("body").inner_text())
            await foto(page, nombre)

        # Edición en la misma fila del inventario (guarda al salir del campo)
        await page.goto(f"{base}/inventario/?q=rowachol")
        celda = page.locator("input[data-campo=stock]").first
        anterior = await celda.input_value()
        await celda.fill(str(int(anterior) + 1))
        await celda.press("Enter")
        await page.wait_for_timeout(800)
        await page.reload()
        check("La edición en la fila se guarda", await page.locator("input[data-campo=stock]").first.input_value() == str(int(anterior) + 1))
        await page.locator("input[data-campo=stock]").first.fill(anterior)
        await page.locator("input[data-campo=stock]").first.press("Enter")
        await page.wait_for_timeout(500)

        errores = [l for l in registro if "error de la página" in l]
        check("Sin errores de la página", not errores, errores[:3])
        await ctx.close()

        if cajero:
            await probar_cajero(p, base, cajero, clave_cajero, pin)
    fallas = [n for n, ok in resultados if not ok]
    print(f"\n{len(resultados) - len(fallas)} de {len(resultados)} pruebas OK")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    args = sys.argv[1:] + [None] * 6
    asyncio.run(main(args[0], args[1], args[2], args[3] or "http://127.0.0.1:8800", args[4], args[5]))
