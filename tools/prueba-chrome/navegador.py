"""Abre Chrome sin pantalla y sirve las librerías de CDN desde node_modules.

Así las pruebas no dependen de internet y usan las mismas versiones que Farmacia.html.
Instalar una vez:  cd tools/prueba-chrome && npm install
"""
import asyncio
import os
import shutil

from playwright.async_api import async_playwright  # noqa: F401  (lo reexporta para los scripts)

AQUI = os.path.dirname(os.path.abspath(__file__))
NM = os.path.join(AQUI, "node_modules")
PERFIL = os.path.join(AQUI, "perfil")

# final de la dirección del CDN -> archivo local
LIBRERIAS = {
    "react.production.min.js": "react/umd/react.production.min.js",
    "react-dom.production.min.js": "react-dom/umd/react-dom.production.min.js",
    "babel.min.js": "@babel/standalone/babel.min.js",
    "xlsx.full.min.js": "xlsx/dist/xlsx.full.min.js",
    "all.min.css": "@fortawesome/fontawesome-free/css/all.min.css",
}


async def _servir(route):
    url = route.request.url
    if url.startswith(("http://localhost", "http://127.0.0.1")):
        return await route.continue_()
    if "cdn.tailwindcss.com" in url:
        # tailwind-play.js: copia del Play CDN v3 (el mismo que usa el sistema), si se descargó; si no, el de npm (v4, parecido)
        propio = os.path.join(AQUI, "tailwind-play.js")
        ruta = propio if os.path.exists(propio) else os.path.join(NM, "@tailwindcss/browser/dist/index.global.js")
        return await route.fulfill(path=ruta, content_type="application/javascript")
    for final, ruta in LIBRERIAS.items():
        if url.endswith(final):
            tipo = "text/css" if ruta.endswith(".css") else "application/javascript"
            return await route.fulfill(path=os.path.join(NM, ruta), content_type=tipo)
    await route.fulfill(status=404, body="")  # fuentes de íconos y otros: no hacen falta


def chrome():
    """Ruta de Chrome: la variable CHROME o el de Playwright."""
    return os.environ.get("CHROME") or shutil.which("google-chrome") or None


async def abrir(p, perfil=PERFIL, zona="America/La_Paz"):
    """Contexto persistente (los datos de IndexedDB quedan en `perfil`), página y registro de la consola."""
    ctx = await p.chromium.launch_persistent_context(
        perfil, headless=True, executable_path=chrome(),
        viewport={"width": 1440, "height": 900}, accept_downloads=True,
        timezone_id=zona, locale="es-BO")
    await ctx.route("**/*", _servir)
    page = ctx.pages[0] if ctx.pages else await ctx.new_page()
    registro = []
    page.on("console", lambda m: registro.append(f"[{m.type}] {m.text}"))
    page.on("pageerror", lambda e: registro.append(f"[error de la página] {e}"))
    page.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
    return ctx, page, registro


CONTAR = """() => new Promise((ok, mal) => {
  const q = indexedDB.open('FarmaciaSentirseBienDB');
  q.onerror = () => mal(q.error);
  q.onsuccess = e => {
    const db = e.target.result, r = { version: db.version };
    const tx = db.transaction([...db.objectStoreNames], 'readonly');
    for (const n of db.objectStoreNames) tx.objectStore(n).count().onsuccess = x => r[n] = x.target.result;
    tx.oncomplete = () => { db.close(); ok(r); };
  };
})"""
