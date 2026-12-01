"""Carga un respaldo .sql de la v1.0/v1.1 (lo que había en el navegador).

    python manage.py importar_respaldo ruta/al/respaldo.sql --usuario hugo [--reemplazar --pin 1234]
"""
import time

from django.core.management.base import BaseCommand, CommandError

from comun.rechazos import Rechazo
from cuentas.models import Usuario
from respaldo.servicios import importar_legado


class Command(BaseCommand):
    help = "Importa un respaldo .sql de la versión HTML (v1.0 o v1.1)"

    def add_arguments(self, parser):
        parser.add_argument("archivo")
        parser.add_argument("--usuario", required=True, help="Administrador que queda registrado como quien importó")
        parser.add_argument("--reemplazar", action="store_true", help="Reemplaza los datos que ya hay (hace una copia antes)")
        parser.add_argument("--pin", default="", help="PIN de un administrador (solo si se reemplaza)")

    def handle(self, *args, **o):
        usuario = Usuario.objects.filter(username=o["usuario"]).first()
        if not usuario:
            raise CommandError(f"No existe el usuario {o['usuario']}")
        with open(o["archivo"], encoding="utf-8") as f:
            texto = f.read()
        inicio = time.monotonic()
        try:
            resultado = importar_legado(usuario, texto, reemplazar=o["reemplazar"], pin=o["pin"])
        except Rechazo as rechazo:
            raise CommandError(rechazo.causa) from rechazo
        self.stdout.write(self.style.SUCCESS(f"Listo en {time.monotonic() - inicio:.1f} s: {resultado}"))
