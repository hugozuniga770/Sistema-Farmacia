"""Productos, servicios, lotes con vencimiento y movimientos de stock (kardex)."""
from django.conf import settings
from django.db import models

from comun.texto import normalizar


class Producto(models.Model):
    # id de la v1.0/v1.1 (IndexedDB), para que las ventas y los respaldos viejos sigan apuntando al mismo producto
    id_legado = models.CharField(max_length=100, unique=True, null=True, blank=True)
    nombre = models.CharField(max_length=255)
    compuestos = models.CharField(max_length=500, blank=True)
    presentacion = models.CharField(max_length=100, blank=True)  # el campo «tipo» de la v1.0
    categoria = models.CharField(max_length=100, default="General", db_index=True)
    codigo_barras = models.CharField(max_length=64, blank=True, db_index=True)
    costo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    precio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    stock = models.IntegerField(default=0)
    stock_minimo = models.IntegerField(default=0)
    es_servicio = models.BooleanField(default=False, db_index=True)  # consulta, suero, ecografía (P-37)
    requiere_receta = models.BooleanField(default=False)  # P-29
    controlado = models.BooleanField(default=False)  # P-29: psicotrópicos y estupefacientes
    activo = models.BooleanField(default=True, db_index=True)  # P-17: aparece en Caja
    busqueda = models.TextField(blank=True, editable=False)  # nombre + compuestos + código, sin tildes
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre"]
        indexes = [models.Index(fields=["activo", "nombre"])]

    def __str__(self):
        return self.nombre

    def armar_busqueda(self):
        self.busqueda = normalizar(f"{self.nombre} {self.compuestos} {self.codigo_barras}")

    def save(self, *args, **kwargs):
        self.armar_busqueda()
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"busqueda", "actualizado"}
        super().save(*args, **kwargs)

    @property
    def sin_precio(self):
        return not self.precio or self.precio <= 0


class Lote(models.Model):
    """Unidades de un producto con el mismo lote y vencimiento (P-28). El total sigue en Producto.stock."""

    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="lotes")
    numero = models.CharField(max_length=60, blank=True)
    vence = models.DateField(null=True, blank=True, db_index=True)
    cantidad = models.IntegerField(default=0)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["vence", "pk"]

    def __str__(self):
        return f"{self.producto} · lote {self.numero or 's/n'} · vence {self.vence or '—'}"


class Movimiento(models.Model):
    """Cada entrada o salida de stock (kardex, P-33)."""

    class Tipo(models.TextChoices):
        VENTA = "venta", "Venta"
        ANULACION = "anulacion", "Anulación"
        DEVOLUCION = "devolucion", "Devolución"
        COMPRA = "compra", "Compra"
        AJUSTE = "ajuste", "Ajuste"
        CONTEO = "conteo", "Conteo físico"
        FUSION = "fusion", "Fusión de duplicados"

    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name="movimientos")
    momento = models.DateTimeField(db_index=True)
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    cantidad = models.IntegerField()  # + entra, − sale
    stock_resultante = models.IntegerField()
    referencia = models.CharField(max_length=100, blank=True)
    motivo = models.CharField(max_length=200, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["-momento", "-pk"]
