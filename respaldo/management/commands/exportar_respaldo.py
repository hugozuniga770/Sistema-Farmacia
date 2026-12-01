"""Escribe todos los datos en el formato .sql de la v1.1 (lo abre legado/Farmacia.html).

    python manage.py exportar_respaldo ruta/salida.sql
"""
from django.core.management.base import BaseCommand

from respaldo.servicios import exportar_legado


class Command(BaseCommand):
    help = "Exporta los datos en el formato .sql compatible con la versión HTML"

    def add_arguments(self, parser):
        parser.add_argument("archivo")

    def handle(self, *args, **o):
        texto = exportar_legado()
        with open(o["archivo"], "w", encoding="utf-8") as f:
            f.write(texto)
        self.stdout.write(self.style.SUCCESS(f"Escrito {o['archivo']} ({len(texto) // 1024} KB)"))
