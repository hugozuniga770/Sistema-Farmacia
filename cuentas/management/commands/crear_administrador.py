"""Crea el primer administrador si todavía no hay ninguno.

    python manage.py crear_administrador --usuario hugo --nombre "Hugo" --pin 1234
    (la contraseña se pregunta, o viene de FARMACIA_ADMIN_CLAVE)

En Render se corre en cada arranque con las variables FARMACIA_ADMIN_USUARIO y
FARMACIA_ADMIN_CLAVE; si ya hay un administrador, no hace nada.
"""
import getpass
import os

from django.core.management.base import BaseCommand, CommandError

from comun.rechazos import Rechazo
from cuentas.servicios import asegurar_administrador


class Command(BaseCommand):
    help = "Crea el primer administrador si no hay ninguno"

    def add_arguments(self, parser):
        parser.add_argument("--usuario", default=os.environ.get("FARMACIA_ADMIN_USUARIO", ""))
        parser.add_argument("--nombre", default=os.environ.get("FARMACIA_ADMIN_NOMBRE", "Administrador"))
        parser.add_argument("--pin", default=os.environ.get("FARMACIA_ADMIN_PIN", ""))
        parser.add_argument("--si-hay-variables", action="store_true",
                            help="No hace nada (sin error) si faltan las variables: para el arranque en Render")

    def handle(self, *args, **opciones):
        usuario = opciones["usuario"].strip()
        clave = os.environ.get("FARMACIA_ADMIN_CLAVE", "")
        if not usuario or not clave:
            if opciones["si_hay_variables"]:
                self.stdout.write("crear_administrador: sin FARMACIA_ADMIN_USUARIO/CLAVE, no se crea nada.")
                return
            usuario = usuario or input("Usuario: ").strip()
            clave = clave or getpass.getpass("Contraseña: ")
        try:
            cuenta, creada = asegurar_administrador(usuario, clave, opciones["nombre"], opciones["pin"])
        except Rechazo as rechazo:
            raise CommandError(rechazo.causa) from rechazo
        if creada:
            self.stdout.write(self.style.SUCCESS(f"Administrador «{cuenta.username}» creado."))
        else:
            self.stdout.write(f"Ya hay un administrador («{cuenta.username}»): no se cambió nada.")
