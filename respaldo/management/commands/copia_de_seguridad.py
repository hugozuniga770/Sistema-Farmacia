"""Guarda una copia de seguridad dentro de la base (la diaria la dispara GitHub Actions por la web)."""
from django.core.management.base import BaseCommand

from respaldo.servicios import crear_copia


class Command(BaseCommand):
    help = "Crea una copia de seguridad completa dentro de la base"

    def add_arguments(self, parser):
        parser.add_argument("--motivo", default="Copia manual (comando)")

    def handle(self, *args, **o):
        copia = crear_copia(None, o["motivo"])
        self.stdout.write(self.style.SUCCESS(f"Copia {copia.pk}: {copia.resumen} ({copia.tamano // 1024} KB)"))
