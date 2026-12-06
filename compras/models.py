"""Proveedores y compras: la factura del distribuidor sube el stock y actualiza el costo (P-30, P-31)."""
from django.conf import settings
from django.db import models


class Proveedor(models.Model):
    nombre = models.CharField(max_length=150, unique=True)
    telefono = models.CharField(max_length=40, blank=True)
    nit = models.CharField(max_length=30, blank=True)
    notas = models.TextField(blank=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name_plural = "proveedores"

    def __str__(self):
        return self.nombre


class Compra(models.Model):
    class Estado(models.TextChoices):
        PEDIDO = "pedido", "Pedido"
        RECIBIDA = "recibida", "Recibida"

    proveedor = models.ForeignKey(Proveedor, null=True, blank=True, on_delete=models.SET_NULL, related_name="compras")
    factura = models.CharField(max_length=60, blank=True)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PEDIDO)
    creada = models.DateTimeField()
    recibida = models.DateTimeField(null=True, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notas = models.TextField(blank=True)

    class Meta:
        ordering = ["-creada"]

    def __str__(self):
        return f"Compra {self.pk} · {self.proveedor or 'sin proveedor'}"


class LineaCompra(models.Model):
    compra = models.ForeignKey(Compra, on_delete=models.CASCADE, related_name="lineas")
    producto = models.ForeignKey("inventario.Producto", on_delete=models.PROTECT, related_name="lineas_compra")
    cantidad = models.IntegerField()
    costo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    lote = models.CharField(max_length=60, blank=True)
    vence = models.DateField(null=True, blank=True)
    # Precio de venta que se quiere poner al recibir (C-10). Vacío = el producto se queda con su precio.
    precio_venta = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["pk"]
