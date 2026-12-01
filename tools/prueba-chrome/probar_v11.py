#!/usr/bin/env python3
"""Prueba la v1.1 (P-01 a P-12) sobre los datos que dejó la v1.0 en tools/prueba-chrome/perfil/.

Antes: python3 tools/prueba-chrome/importar_respaldo.py Farmacia_v1.0.html respaldo.sql
Uso:   python3 tools/prueba-chrome/probar_v11.py Farmacia.html respaldo.sql [PIN]

Cada prueba imprime OK o FALLA con el motivo. Termina con código 1 si alguna falla.
Las descargas (respaldos generados) quedan en tools/prueba-chrome/descargas/.
"""
import asyncio
import datetime
import os
import re
import sys

from navegador import AQUI, CONTAR, abrir, async_playwright

DESCARGAS = os.path.join(AQUI, "descargas")
resultados = []


def check(nombre, condicion, detalle=""):
    resultados.append((nombre, bool(condicion)))
    print(f"{'OK   ' if condicion else 'FALLA'} {nombre}{(' — ' + str(detalle)) if detalle else ''}")


async def js(page, codigo):
    return await page.evaluate(codigo)


async def ir(page, seccion):
    await page.click(f"button:has-text('{seccion}')")
    await page.wait_for_timeout(400)


async def descargar(page, accion, timeout=120000):
    async with page.expect_download(timeout=timeout) as d:
        await accion()
    dl = await d.value
    ruta = os.path.join(DESCARGAS, dl.suggested_filename)
    await dl.save_as(ruta)
    return ruta


async def esperar_texto(page, texto, segundos=600):
    for _ in range(segundos * 2):
        if texto in await page.locator("body").inner_text():
            return True
        await page.wait_for_timeout(500)
    return False


async def main(html, respaldo, pin):
    os.makedirs(DESCARGAS, exist_ok=True)
    url = f"http://localhost:8765/{html}"
    async with async_playwright() as p:
        ctx, page, registro = await abrir(p)
        await page.goto(url)
        await page.wait_for_selector("text=Farmacia Sentirse Bien", timeout=30000)
        await page.wait_for_timeout(1500)

        # --- Abrir sobre los datos de la v1.0
        antes = await js(page, CONTAR)
        check("Abre sobre la base de la v1.0 sin perder datos", antes.get("inventory", 0) > 0 and antes.get("Tickets", 0) > 0, antes)
        check("Muestra la versión v1.1", "v1.1" in await page.locator("body").inner_text())

        # --- P-05: el «−» del carrito quita el producto al llegar a 0
        await ir(page, "CAJA")
        await page.fill("input[placeholder*='Buscar medicamento']", "rowachol")
        await page.wait_for_timeout(300)
        await page.locator("div.cursor-pointer").first.click()
        await page.locator("button:has(i.fa-minus)").first.click()
        await page.wait_for_timeout(300)
        check("P-05 el carrito queda vacío al restar hasta 0", await page.locator("button:has(i.fa-minus)").count() == 0)

        # --- Venta de un producto con stock (P-04, P-07, P-10, P-11)
        prod = await js(page, """async () => { const all = await window.__farmacia.dbHelper.getAll('inventory');
            const c = all.filter(i => (parseInt(i.stock)||0) >= 3 && i.price > 0).sort((a,b)=>a.name.localeCompare(b.name));
            return c[0] || null; }""")
        check("Hay un producto con stock para probar", prod is not None)
        await page.fill("input[placeholder*='Buscar medicamento']", prod["name"])
        await page.wait_for_timeout(300)
        card = page.locator("div.cursor-pointer", has_text=prod["name"]).first
        await card.click(); await card.click()
        await page.click("button:has-text('QR')")
        restock_antes = await js(page, f"() => window.__farmacia.dbHelper.getFromStore('restock', {prod['id']!r})")
        await page.click("button:has-text('GENERAR & COBRAR')")
        await page.wait_for_selector("text=IMPRIMIR", timeout=10000)
        ticket = await js(page, "async () => { const t = await window.__farmacia.dbHelper.getAllTickets(); return t.sort((a,b)=>b.timestamp-a.timestamp)[0]; }")
        item = ticket["items"][0]
        check("P-11 la venta guarda solo lo necesario", set(item.keys()) == {"id", "name", "qty", "price", "cost", "category", "stockDeducted"}, sorted(item.keys()))
        check("P-10 la venta anota cuánto stock descontó", item["stockDeducted"] == 2, item["stockDeducted"])
        prod_despues = await js(page, f"() => window.__farmacia.dbHelper.getFromStore('inventory', {prod['id']!r})")
        check("El stock bajó 2", int(prod_despues["stock"]) == int(prod["stock"]) - 2, f"{prod['stock']} -> {prod_despues['stock']}")
        restock = await js(page, f"() => window.__farmacia.dbHelper.getFromStore('restock', {prod['id']!r})")
        check("A Comprar sumó 2", restock and restock["qtyToBuy"] == (restock_antes or {}).get("qtyToBuy", 0) + 2, restock)
        hora_ticket = await js(page, f"() => new Date({ticket['timestamp']}).toLocaleTimeString('es-BO', {{hour:'2-digit', minute:'2-digit'}})")
        area = await page.locator("#ticket-print-area").inner_text()
        check("P-07 el ticket muestra la hora de la venta", hora_ticket in area, hora_ticket)
        await page.click("button:has-text('Volver')")

        # --- P-04: dos ventas con el mismo ID no se pisan
        ids = await js(page, """async () => { const h = window.__farmacia.dbHelper; const base = {id:'T-PRUEBA-MISMO-SEGUNDO', timestamp: 1, date:'2000-01-01', monthStr:'2000-01', time:'00:00:00', items:[], totalGross:0, totalNetProfit:0, status:'Anulada'};
            const a = await h.addUnique('Tickets', base); const b = await h.addUnique('Tickets', base);
            await h.deleteFromStore('Tickets', a.id); await h.deleteFromStore('Tickets', b.id); return [a.id, b.id]; }""")
        check("P-04 la segunda venta con el mismo ID recibe otro", ids[0] != ids[1], ids)

        # --- P-01 y P-02: anular con PIN verificado y devolución de stock
        await ir(page, "REPORTES")
        await page.locator("tbody tr").first.click()
        await page.wait_for_timeout(300)
        await page.locator(f"tr:has-text('{ticket['id']}')").first.click()
        await page.click("button:has-text('Anular Venta')")
        malo = "0000" if pin != "0000" else "1111"
        await page.fill("input[placeholder='0000']", malo)
        await page.click("button:has-text('Confirmar')")
        await page.wait_for_timeout(500)
        estado = await js(page, f"async () => (await window.__farmacia.dbHelper.getFromStore('Tickets', {ticket['id']!r})).status")
        check("P-01 un PIN incorrecto no anula", estado == "Completada" and "PIN incorrecto" in await page.locator("body").inner_text(), estado)
        await page.fill("input[placeholder='0000']", pin)
        await page.click("button:has-text('Confirmar')")
        await page.wait_for_timeout(1000)
        estado = await js(page, f"async () => (await window.__farmacia.dbHelper.getFromStore('Tickets', {ticket['id']!r})).status")
        check("P-01 con el PIN correcto anula", estado == "Anulada", estado)
        prod_anulado = await js(page, f"() => window.__farmacia.dbHelper.getFromStore('inventory', {prod['id']!r})")
        check("P-02 anular devuelve el stock", int(prod_anulado["stock"]) == int(prod["stock"]), prod_anulado["stock"])
        restock2 = await js(page, f"() => window.__farmacia.dbHelper.getFromStore('restock', {prod['id']!r})")
        check("P-02 anular descuenta A Comprar", (restock2 or {}).get("qtyToBuy", 0) == (restock_antes or {}).get("qtyToBuy", 0), restock2)
        await page.click("button:has(i.fa-times)")

        # Ventas de la v1.0: se devuelve solo lo que se descontó (copia del stock al vender)
        calc = await js(page, """() => { const f = window.__farmacia.unitsDeductedBySale;
            return [f({qty: 3, stock: 10}), f({qty: 3, stock: 2}), f({qty: 3, stock: 0}), f({qty: 3}), f({qty: 3, stockDeducted: 1})]; }""")
        check("P-02 ventas viejas: devuelve solo lo que se descontó", calc == [3, 2, 0, 0, 1], calc)

        # --- P-12: un solo aviso por producto
        sin_precio = await js(page, """async () => { const all = await window.__farmacia.dbHelper.getAll('inventory');
            const n = new Map(); for (const i of all) n.set(i.name, (n.get(i.name)||0) + 1);
            return all.filter(i => !(i.price > 0) && i.name && i.name.trim().length > 5 && n.get(i.name) === 1).sort((a,b)=>a.name.localeCompare(b.name))[0]; }""")
        await ir(page, "CAJA")
        for _ in range(2):
            await page.fill("input[placeholder*='Buscar medicamento']", sin_precio["name"])
            await page.wait_for_timeout(300)
            await page.locator("div.cursor-pointer", has_text=sin_precio["name"]).first.click()
            await page.locator("input[type=number]").first.fill("5")
            await page.click("button:has-text('GENERAR & COBRAR')")
            await page.wait_for_selector("text=IMPRIMIR")
            await page.click("button:has-text('Volver')")
        avisos = await js(page, f"async () => (await window.__farmacia.dbHelper.getAll('notifications')).filter(n => n.productId === {sin_precio['id']!r})")
        check("P-12 dos ventas sin precio dejan un solo aviso", len(avisos) == 1 and avisos[0].get("count") == 2, avisos)
        await ir(page, "INICIO")
        await page.click("button:has-text('Avisos de Precio')")
        check("P-12 Inicio muestra «2 ventas» en el aviso", "2 ventas" in await page.locator("body").inner_text())

        # --- P-09: respaldo con todas las tablas
        await ir(page, "SISTEMA")
        ruta_respaldo = await descargar(page, lambda: page.click("button:has-text('Descargar Archivo .SQL')"))
        texto = open(ruta_respaldo, encoding="utf-8").read()
        check("P-03 el respaldo usa la fecha de Bolivia", re.search(r"Backup_SQL_\d{4}-\d{2}-\d{2}_\d{6}\.sql$", ruta_respaldo), os.path.basename(ruta_respaldo))
        check("P-09 el respaldo trae A Comprar, avisos y configuración",
              "INSERT INTO recompra VALUES" in texto and "INSERT INTO avisos_precio VALUES" in texto and "INSERT INTO configuracion VALUES" in texto)
        conteo = await js(page, CONTAR)

        # --- P-08: un archivo que no es un respaldo no toca nada
        basura = os.path.join(DESCARGAS, "no-es-respaldo.sql")
        open(basura, "w").write("hola\nesto no es un respaldo\n")
        await page.set_input_files("input[type=file]", basura)
        await page.wait_for_timeout(1500)
        check("P-08 un archivo inválido no cambia nada", await js(page, CONTAR) == conteo)

        # --- P-08: restaurar el respaldo recién hecho (PIN, respaldo previo automático)
        await page.set_input_files("input[type=file]", ruta_respaldo)
        await page.wait_for_selector("text=Restaurar respaldo", timeout=60000)
        check("P-08 muestra qué trae el archivo antes de reemplazar", f"{conteo['inventory']:,}".replace(",", ".") in await page.locator("body").inner_text())
        await page.fill("input[placeholder='0000']", malo)
        await page.click("form button:has-text('Restaurar')")
        await page.wait_for_timeout(300)
        check("P-08 restaurar pide el PIN correcto", "PIN incorrecto" in await page.locator("body").inner_text())
        await page.fill("input[placeholder='0000']", pin)
        t0 = datetime.datetime.now()
        previo = await descargar(page, lambda: page.click("form button:has-text('Restaurar')"))
        check("P-08 descarga un respaldo de seguridad antes de restaurar", "_antes_de_restaurar" in previo, os.path.basename(previo))
        ok = await esperar_texto(page, "Importación Completa")
        segundos = (datetime.datetime.now() - t0).total_seconds()
        await page.wait_for_timeout(4500)
        despues = await js(page, CONTAR)
        check(f"P-08 restaura todo ({segundos:.0f} s)", ok and despues["inventory"] == conteo["inventory"] and despues["Tickets"] == conteo["Tickets"]
              and despues["restock"] == conteo["restock"] and despues["notifications"] == conteo["notifications"], despues)

        # --- Respaldos de la v1.0 se siguen restaurando
        await page.wait_for_selector("text=Farmacia Sentirse Bien")
        await ir(page, "SISTEMA")
        await page.set_input_files("input[type=file]", respaldo)
        await page.wait_for_selector("text=Restaurar respaldo", timeout=60000)
        await page.fill("input[placeholder='0000']", pin)
        await descargar(page, lambda: page.click("form button:has-text('Restaurar')"))
        ok = await esperar_texto(page, "Importación Completa")
        await page.wait_for_timeout(4500)
        final = await js(page, CONTAR)
        check("Restaura el respaldo original de la v1.0", ok and final["inventory"] == antes["inventory"] and final["Tickets"] == antes["Tickets"], final)

        errores = [l for l in registro if "error de la página" in l]
        check("Sin errores de la página", not errores, errores[:3])
        await ctx.close()

        # --- P-03: el mes de Reportes a las 20:57 del último día del mes, hora de Bolivia
        ctx, page, _ = await abrir(p)
        await page.clock.install(time=datetime.datetime(2026, 12, 1, 0, 57, tzinfo=datetime.timezone.utc))
        await page.goto(url)
        await page.wait_for_selector("text=Farmacia Sentirse Bien", timeout=30000)
        await ir(page, "REPORTES")
        mes = await page.locator("input[type=month]").input_value()
        check("P-03 el 30/11 a las 20:57 Reportes abre noviembre", mes == "2026-11", mes)
        await ctx.close()

    fallas = [n for n, ok in resultados if not ok]
    print(f"\n{len(resultados) - len(fallas)} de {len(resultados)} pruebas OK")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "1234"))
