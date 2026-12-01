"""Montos en bolivianos con Decimal: nunca se suman precios con float."""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CERO = Decimal("0.00")
CENTAVO = Decimal("0.01")


def bs(valor, por_defecto=CERO):
    """Convierte cualquier cosa razonable ("12,5", 12.5, None) en Decimal con 2 decimales."""
    if valor is None or valor == "":
        return por_defecto
    if isinstance(valor, Decimal):
        numero = valor
    else:
        try:
            numero = Decimal(str(valor).strip().replace(",", "."))
        except (InvalidOperation, ValueError):
            return por_defecto
    if not numero.is_finite():
        return por_defecto
    return numero.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def entero(valor, por_defecto=0):
    try:
        return int(Decimal(str(valor).strip().replace(",", ".")))
    except (InvalidOperation, ValueError, TypeError):
        return por_defecto


def formato(monto):
    """12.5 -> '12.50' (como lo mostraba la v1.0)."""
    return f"{bs(monto):.2f}"
