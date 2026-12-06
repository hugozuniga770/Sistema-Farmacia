"""Cuentas del sistema: administrador y cajero (P-46), y el registro de lo que pasa."""
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    class Rol(models.TextChoices):
        DUENO = "dueno", "Dueño"  # todo, incluso administradores, copias de seguridad y zona de peligro
        ADMINISTRADOR = "administrador", "Administrador / Gerente"  # todo lo del negocio; cuentas de cajeros
        CAJERO = "cajero", "Cajero"  # solo la caja; lo grande pide el PIN de un administrador

    nombre = models.CharField(max_length=120)
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.CAJERO)
    # PIN de 4 cifras para autorizar anulaciones y devoluciones (como el PIN de la v1.0). Se guarda con hash.
    pin = models.CharField(max_length=128, blank=True)

    REQUIRED_FIELDS = ["nombre"]

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre or self.username

    @property
    def es_administrador(self):
        """Administrador o dueño: ve todo el negocio."""
        return self.rol in (self.Rol.ADMINISTRADOR, self.Rol.DUENO) and self.is_active

    @property
    def es_dueno(self):
        return self.rol == self.Rol.DUENO and self.is_active

    def poner_pin(self, pin):
        self.pin = make_password(pin)

    def pin_correcto(self, pin):
        return bool(self.pin) and check_password(str(pin or ""), self.pin)


class IntentoFallido(models.Model):
    """Para bloquear tras 5 intentos fallidos de entrar (FAR-RT-05)."""

    usuario = models.CharField(max_length=150, db_index=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    momento = models.DateTimeField(auto_now_add=True, db_index=True)


class Registro(models.Model):
    """Auditoría: quién hizo qué y cuándo (P-46)."""

    momento = models.DateTimeField(auto_now_add=True, db_index=True)
    usuario = models.ForeignKey(Usuario, null=True, blank=True, on_delete=models.SET_NULL, related_name="registros")
    accion = models.CharField(max_length=60, db_index=True)
    detalle = models.TextField(blank=True)

    class Meta:
        ordering = ["-momento"]

    def __str__(self):
        return f"{self.momento:%d/%m/%Y %H:%M} {self.usuario} {self.accion}"


class CodigoTemporal(models.Model):
    """Código de 6 cifras que un administrador comparte desde su teléfono para autorizar a la cajera (D-23).

    Sirve una sola vez y vence al terminar el día. Se guarda tal cual porque el administrador tiene que poder volver a verlo
    para compartirlo; como dura poco y se gasta al usarlo, no sirve de nada fuera de ese momento.
    """

    admin = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="codigos")
    codigo = models.CharField(max_length=6, db_index=True)
    creado = models.DateTimeField()
    vence = models.DateTimeField()
    usado_en = models.DateTimeField(null=True, blank=True)
    usado_por = models.ForeignKey(Usuario, null=True, blank=True, on_delete=models.SET_NULL, related_name="codigos_usados")
    uso = models.CharField(max_length=200, blank=True)  # para qué se usó: «devolución T-000123»
    anulado = models.BooleanField(default=False)  # el administrador pidió otro antes de que se use

    class Meta:
        ordering = ["-creado"]

    def __str__(self):
        return f"Código de {self.admin} ({self.creado:%d/%m %H:%M})"
