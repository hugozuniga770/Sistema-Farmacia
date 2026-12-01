"""Clientes y pacientes por NIT/CI (P-39, P-41) y médicos del consultorio (P-38)."""
from django.db import models


class Cliente(models.Model):
    nit = models.CharField("NIT/CI", max_length=30, unique=True)
    nombre = models.CharField(max_length=200)
    telefono = models.CharField(max_length=40, blank=True)
    notas = models.TextField(blank=True)  # sin datos clínicos: ver documentacion/04
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.nit})"


class Medico(models.Model):
    nombre = models.CharField(max_length=150)
    especialidad = models.CharField(max_length=120, blank=True)
    comision = models.DecimalField("Comisión %", max_digits=5, decimal_places=2, default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre
