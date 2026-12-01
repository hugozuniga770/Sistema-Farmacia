"""Copias de seguridad guardadas en la propia base (P-47): antes de restaurar o borrar, y una por día."""
from django.conf import settings
from django.db import models


class CopiaSeguridad(models.Model):
    creada = models.DateTimeField(db_index=True)
    motivo = models.CharField(max_length=120)
    contenido = models.BinaryField()  # JSON de todos los datos del negocio, comprimido con gzip
    tamano = models.IntegerField(default=0)
    resumen = models.CharField(max_length=200, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["-creada"]
