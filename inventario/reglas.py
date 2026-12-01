"""Reglas del inventario: deciden y, si no se permite, lanzan `Rechazo`. No tocan la base."""
import math
import re
from datetime import timedelta
from decimal import Decimal

from comun.dinero import CERO, bs
from comun.rechazos import Rechazo
from comun.texto import normalizar

MARGEN_SUGERIDO = Decimal("1.35")  # D-04: precio = costo × 1,35
COSTO_SUGERIDO = Decimal("0.70")  # D-04: costo = precio × 0,70
DIAS_DE_ALERTA = (30, 60, 90)  # P-28
MOTIVOS_DE_AJUSTE = ("Vencido", "Roto o dañado", "Pérdida", "Corrección de stock", "Conteo físico", "Otro")

# Nombres que son servicios del consultorio, no productos (H-02, P-37)
_SERVICIO = re.compile(r"^\s*(CONSULTA|COLOCACI[OÓ]N|ECOGRAF|SESI[OÓ]N|CURACI[OÓ]N|NEBULIZACI|INYECCI[OÓ]N|APLICACI[OÓ]N DE|"
                       r"CONTROL DE|TOMA DE|SUTURA|RETIRO DE PUNTOS|LAVADO DE O[IÍ]DO|ELECTROCARDIO|SERVICIO|COMODIN|OTRO:)", re.I)


def precio_sugerido(costo):
    costo = bs(costo)
    return bs(costo * MARGEN_SUGERIDO) if costo > 0 else CERO


def costo_sugerido(precio):
    precio = bs(precio)
    return bs(precio * COSTO_SUGERIDO) if precio > 0 else CERO


def parece_servicio(nombre):
    return bool(_SERVICIO.search(nombre or ""))


def verificar_producto(nombre, costo, precio, stock):
    if not (nombre or "").strip():
        raise Rechazo("El nombre no puede estar vacío.")
    if bs(costo) < 0 or bs(precio) < 0:
        raise Rechazo("El costo y el precio no pueden ser negativos.")
    if int(stock or 0) < 0:
        raise Rechazo("El stock no puede ser negativo.")


def unidades_a_descontar(stock_actual, cantidad, es_servicio=False):
    """D-11: se puede vender sin stock registrado, pero el stock nunca queda negativo. Los servicios no tienen stock."""
    if es_servicio or stock_actual <= 0 or cantidad <= 0:
        return 0
    return min(stock_actual, cantidad)


def verificar_ajuste(nuevo_stock, motivo):
    if nuevo_stock is None or nuevo_stock < 0:
        raise Rechazo("El stock nuevo tiene que ser 0 o más.")
    if not (motivo or "").strip():
        raise Rechazo("Escribe el motivo del ajuste.")


def consumo_por_vencimiento(lotes, cantidad):
    """Primero lo que vence antes (P-28). lotes: [(id, vence, cantidad)]. Devuelve [(id, cuánto sacar)]."""
    pendiente = max(0, int(cantidad))
    tomas = []
    orden = sorted(lotes, key=lambda l: (l[1] is None, l[1] or "", l[0]))
    for lote_id, _vence, disponible in orden:
        if pendiente <= 0:
            break
        toma = min(disponible, pendiente)
        if toma > 0:
            tomas.append((lote_id, toma))
            pendiente -= toma
    return tomas


def estado_de_vencimiento(vence, hoy):
    """'vencido', 30, 60, 90 o None según cuánto falta."""
    if not vence:
        return None
    if vence < hoy:
        return "vencido"
    for dias in DIAS_DE_ALERTA:
        if vence <= hoy + timedelta(days=dias):
            return dias
    return None


def clave_de_compuestos(compuestos):
    """'ACETAMINOFENO = PARACETAMOL + CAFEINA' -> {'acetaminofeno', 'cafeina'} (para alternativas, P-35)."""
    partes = re.split(r"[+/,;]| y ", normalizar(compuestos))
    clave = set()
    for parte in partes:
        nombre = parte.split("=")[0].strip()
        nombre = re.sub(r"\d+([.,]\d+)?\s*(mg|g|mcg|ml|ui|%)\b", "", nombre).strip()
        if len(nombre) > 2 and nombre not in ("varias", "varios"):
            clave.add(nombre)
    return frozenset(clave)


def minimo_sugerido(unidades_vendidas, dias_observados=60, dias_de_cobertura=14):
    """Stock mínimo para cubrir `dias_de_cobertura` al ritmo de venta observado (P-32)."""
    if unidades_vendidas <= 0 or dias_observados <= 0:
        return 0
    return max(1, math.ceil(unidades_vendidas / dias_observados * dias_de_cobertura))


def cantidad_a_pedir(stock, minimo):
    return max(0, minimo * 2 - stock) if minimo > 0 and stock < minimo else 0


# ---- Limpieza de datos (P-13 a P-15) ----

def clave_de_duplicado(nombre):
    return normalizar(nombre)


def categoria_canonica(categoria):
    """Une variantes: 'Pediatria' y 'Pediatría', 'VITAMINAS Y MINERALES' y 'Vitaminas' (H-06, P-15)."""
    base = normalizar(categoria)
    if not base:
        return "General"
    sinonimos = {
        "vitaminas": "Vitaminas y minerales", "vitaminas y minerales": "Vitaminas y minerales",
        "antibioticos": "Antibióticos", "gastroenterologia": "Gastroenterología", "pediatria": "Pediatría",
        "cardiologia": "Cardiología", "neurologia": "Neurología", "endocrinologia": "Endocrinología",
        "dermatologia": "Dermatología", "ginecologia": "Ginecología", "urologia": "Urología",
        "sueroterapia": "Sueroterapia", "antigripales": "Antigripales", "dolor y fiebre": "Dolor y fiebre",
        "general": "General",
    }
    if base in sinonimos:
        return sinonimos[base]
    return base[:1].upper() + base[1:]


# Compuesto (sin tildes, en minúsculas) -> categoría. El primero que coincide gana (P-14).
_CATEGORIAS_POR_COMPUESTO = [
    ("Antigripales", ("clorfenamina", "clorfeniramina", "fenilefrina", "pseudoefedrina")),
    ("Antibióticos", ("amoxicilina", "azitromicina", "ciprofloxacin", "cefalexina", "ceftriaxona", "claritromicina", "clindamicina",
                      "levofloxacin", "cefixima", "sulfametoxazol", "trimetoprima", "gentamicina", "doxiciclina", "eritromicina",
                      "penicilina", "ampicilina", "cefuroxima", "cefadroxilo", "meropenem", "tobramicina", "neomicina", "nitrofurantoina")),
    ("Antiparasitarios", ("albendazol", "mebendazol", "nitazoxanida", "metronidazol", "tinidazol", "ivermectina", "secnidazol")),
    ("Antimicóticos", ("clotrimazol", "ketoconazol", "fluconazol", "terbinafina", "miconazol", "nistatina", "itraconazol")),
    ("Gastroenterología", ("omeprazol", "esomeprazol", "pantoprazol", "ranitidina", "lansoprazol", "simeticona", "domperidona",
                           "metoclopramida", "butilhioscina", "loperamida", "magaldrato", "propinoxato", "trimebutina", "lactobacil",
                           "bisacodilo", "lactulosa", "rowachol", "hidroxido de aluminio")),
    ("Cardiología", ("losartan", "enalapril", "amlodipin", "atenolol", "valsartan", "carvedilol", "telmisartan", "olmesartan",
                     "hidroclorotiazida", "furosemida", "atorvastatina", "rosuvastatina", "rivaroxaban", "clopidogrel", "bisoprolol")),
    ("Endocrinología", ("metformina", "glibenclamida", "sitagliptina", "insulina", "levotiroxina", "gliclazida", "empagliflozina")),
    ("Neurología y psiquiatría", ("clonazepam", "alprazolam", "diazepam", "lorazepam", "sertralina", "fluoxetina", "quetiapina",
                                  "pregabalina", "gabapentina", "levetiracetam", "carbamazepina", "risperidona", "escitalopram")),
    ("Respiratorio", ("salbutamol", "ambroxol", "bromhexina", "dextrometorfano", "guaifenesina", "acetilcisteina", "montelukast",
                      "fluticasona", "budesonida", "codeina")),
    ("Antialérgicos", ("loratadina", "cetirizina", "levocetirizina", "desloratadina", "fexofenadina", "difenhidramina")),
    ("Corticoides", ("dexametasona", "betametasona", "prednisona", "hidrocortisona", "prednisolona", "metilprednisolona")),
    ("Ginecología", ("etinilestradiol", "levonorgestrel", "estradiol", "progesterona", "medroxiprogesterona", "drospirenona")),
    ("Urología", ("sildenafil", "tadalafil", "tamsulosina", "finasterida")),
    ("Sueroterapia", ("cloruro de sodio", "sodio cloruro", "dextrosa", "ringer", "glucosa", "agua destilada", "cloruro de potasio")),
    ("Dermatología y cuidado", ("factor de proteccion solar", "glicerina", "vaselina", "aloe", "hialuronico", "oxido de zinc",
                                "pantenol", "urea", "salicilico", "alantoina", "colageno")),
    ("Vitaminas y minerales", ("vitamina", "complejo b", "acido ascorbico", "hierro", "calcio", "zinc", "magnesio", "acido folico",
                               "folico", "minerales", "multivitamin")),
    ("Dolor y fiebre", ("acetaminofeno", "paracetamol", "ibuprofeno", "diclofenac", "ketorolac", "naproxeno", "metamizol", "meloxicam",
                        "ketoprofeno", "etoricoxib", "tramadol", "aspirina", "acido acetilsalicilico", "nimesulida", "dexketoprofeno",
                        "ergotamina", "orfenadrina", "celecoxib")),
]
CONTROLADOS = ("clonazepam", "alprazolam", "diazepam", "lorazepam", "midazolam", "tramadol", "morfina", "codeina", "fenobarbital",
               "metilfenidato", "zolpidem", "bromazepam", "ketamina", "fentanilo", "petidina")


def categoria_por_compuestos(compuestos, nombre=""):
    texto = normalizar(f"{compuestos} {nombre}")
    if not texto:
        return None
    for categoria, claves in _CATEGORIAS_POR_COMPUESTO:
        if any(clave in texto for clave in claves):
            return categoria
    return None


def parece_controlado(compuestos):
    texto = normalizar(compuestos)
    return any(c in texto for c in CONTROLADOS)
