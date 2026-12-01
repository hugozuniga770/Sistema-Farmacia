#!/usr/bin/env python3
"""Restaura un respaldo .sql en Farmacia.html (v1.0) y cuenta lo que quedó en IndexedDB.

Uso (con `python3 -m http.server 8765` corriendo en la raíz del repo):
    python3 tools/prueba-chrome/importar_respaldo.py Farmacia.html ruta/al/respaldo.sql [PIN]

Empieza con un perfil de Chrome vacío y lo deja en tools/prueba-chrome/perfil/
para abrir después otra versión sobre los mismos datos (D-12).
"""
import asyncio
import shutil
import sys

from navegador import CONTAR, PERFIL, abrir, async_playwright


async def main(html, respaldo, pin):
    shutil.rmtree(PERFIL, ignore_errors=True)
    async with async_playwright() as p:
        ctx, page, registro = await abrir(p)
        await page.goto(f"http://localhost:8765/{html}")
        await page.wait_for_selector("text=Farmacia Sentirse Bien", timeout=30000)
        if await page.locator("text=Crear PIN Administrador").count():
            await page.fill("input[type=password]", pin)
            await page.click("text=Guardar PIN")
        await page.click("text=SISTEMA")
        await page.set_input_files("input[type=file]", respaldo)
        for _ in range(300):  # hasta 10 minutos
            await page.wait_for_timeout(2000)
            if "Importación Completa" in await page.locator("body").inner_text():
                break
        else:
            sys.exit("No terminó de importar en 10 minutos")
        await page.wait_for_timeout(4000)  # la página se recarga sola
        print("En IndexedDB:", await page.evaluate(CONTAR))
        errores = [l for l in registro if "error de la página" in l]
        print("Errores de la página:", errores or "ninguno")
        await ctx.close()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "1234"))
