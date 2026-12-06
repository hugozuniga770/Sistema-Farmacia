"""Formatos de Bolivia para las plantillas: como el español de Django, pero con punto decimal.

Sin esto, Django escribe «4,50» dentro de los <input type="number"> y el navegador los deja vacíos: el costo de una compra
no se podía recibir y los precios del inventario aparecían en blanco (C-09). Los montos ya se muestran con punto (`|bs`),
como en la v1.0.
"""
from django.conf.locale.es.formats import *  # noqa: F401,F403

DECIMAL_SEPARATOR = "."
THOUSAND_SEPARATOR = ","
NUMBER_GROUPING = 3
