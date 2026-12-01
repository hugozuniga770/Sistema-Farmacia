"""Texto sin tildes ni mayúsculas, para buscar como lo hacía la v1.0 (FAR-RF-01)."""
import re
import unicodedata


def normalizar(texto):
    if not texto:
        return ""
    sin_tildes = unicodedata.normalize("NFD", str(texto))
    sin_tildes = "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sin_tildes).strip().lower()


def palabras(texto):
    return [p for p in normalizar(texto).split(" ") if p]
