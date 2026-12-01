"""Ventas, pagos, devoluciones, turnos de caja, avisos de precio y lista «A Comprar»."""
from django.conf import settings
from django.db import models

from comun.dinero import CERO


def _dinero(**extra):
    return models.DecimalField(max_digits=12, decimal_places=2, default=0, **extra)


class Turno(models.Model):
    """Desde que se abre la caja con un monto inicial hasta que se cuenta y se cierra (P-19)."""

    abierto_en = models.DateTimeField()
    abierto_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="turnos_abiertos")
    monto_inicial = _dinero()
    cerrado_en = models.DateTimeField(null=True, blank=True)
    cerrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="turnos_cerrados")
    esperado = _dinero()
    contado = _dinero()
    diferencia = _dinero()
    notas = models.TextField(blank=True)

    class Meta:
        ordering = ["-abierto_en"]

    @property
    def abierto(self):
        return self.cerrado_en is None


class MovimientoCaja(models.Model):
    """Dinero que entra o sale de la caja sin ser una venta (pago a un proveedor, cambio)."""

    class Tipo(models.TextChoices):
        INGRESO = "ingreso", "Ingreso"
        RETIRO = "retiro", "Retiro"

    turno = models.ForeignKey(Turno, on_delete=models.CASCADE, related_name="movimientos")
    momento = models.DateTimeField()
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    monto = _dinero()
    motivo = models.CharField(max_length=200)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)


class Venta(models.Model):
    class Estado(models.TextChoices):
        COMPLETADA = "Completada", "Completada"
        ANULADA = "Anulada", "Anulada"

    class Documento(models.TextChoices):
        TICKET = "Ticket", "Ticket"
        RECIBO = "Recibo", "Recibo"

    numero = models.CharField(max_length=40, unique=True)  # T-AAAAMMDD-HHMMSS, como la v1.0
    momento = models.DateTimeField(db_index=True)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.COMPLETADA, db_index=True)
    documento = models.CharField(max_length=10, choices=Documento.choices, default=Documento.TICKET)
    cliente = models.ForeignKey("clientes.Cliente", null=True, blank=True, on_delete=models.SET_NULL, related_name="ventas")
    cliente_nombre = models.CharField(max_length=200, default="Consumidor Final")
    cliente_nit = models.CharField(max_length=30, default="0")
    subtotal = _dinero()
    descuento = _dinero()
    descuento_motivo = models.CharField(max_length=200, blank=True)
    total = _dinero()  # lo cobrado
    devuelto = _dinero()  # lo devuelto después (P-27)
    ganancia = _dinero()  # solo de lo que tiene costo, o servicios menos comisión (H-01)
    venta_sin_costo = _dinero()  # productos vendidos sin costo cargado: su ganancia no se conoce
    metodo_pago = models.CharField(max_length=12, default="Efectivo")  # Efectivo, QR, Tarjeta o Mixto
    recibido = _dinero()
    cambio = _dinero()
    receta_medico = models.CharField(max_length=150, blank=True)
    receta_numero = models.CharField(max_length=60, blank=True)
    receta_paciente_ci = models.CharField(max_length=30, blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="ventas")
    # Administrador que autorizó con su PIN un descuento alto o un precio menor hecho por un cajero
    autorizada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="ventas_autorizadas")
    turno = models.ForeignKey(Turno, null=True, blank=True, on_delete=models.SET_NULL, related_name="ventas")
    anulada_en = models.DateTimeField(null=True, blank=True)
    anulada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="anulaciones")
    motivo_anulacion = models.CharField(max_length=200, blank=True)
    legado = models.BooleanField(default=False)  # vino de un respaldo de la v1.0/v1.1
    datos_completados = models.BooleanField(default=False)  # la v1.0 no guardó el pago o el documento (H-07, P-16)

    class Meta:
        ordering = ["-momento"]

    def __str__(self):
        return self.numero

    @property
    def total_neto(self):
        return (self.total or CERO) - (self.devuelto or CERO)


class LineaVenta(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name="lineas")
    producto = models.ForeignKey("inventario.Producto", null=True, blank=True, on_delete=models.SET_NULL, related_name="lineas_venta")
    nombre = models.CharField(max_length=255)
    cantidad = models.IntegerField()
    precio = _dinero()  # precio unitario cobrado
    descuento = _dinero()  # parte del descuento de la venta que le toca a esta línea
    costo = _dinero()  # costo unitario al momento de vender
    comision = _dinero()  # del médico, si es un servicio con médico (P-38)
    es_servicio = models.BooleanField(default=False)
    descontado = models.IntegerField(default=0)  # unidades que salieron del stock (para anular sin inventar stock)
    devuelto = models.IntegerField(default=0)
    medico = models.ForeignKey("clientes.Medico", null=True, blank=True, on_delete=models.SET_NULL, related_name="lineas")
    categoria = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ["pk"]

    @property
    def total(self):
        return self.precio * self.cantidad - self.descuento


class Pago(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name="pagos")
    metodo = models.CharField(max_length=12)
    monto = _dinero()


class Devolucion(models.Model):
    """Devolución parcial (P-27). La anulación es la devolución de todo."""

    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name="devoluciones")
    momento = models.DateTimeField()
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="devoluciones")
    autorizo = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="devoluciones_autorizadas")
    turno = models.ForeignKey(Turno, null=True, blank=True, on_delete=models.SET_NULL, related_name="devoluciones")
    metodo = models.CharField(max_length=12, default="Efectivo")
    monto = _dinero()
    motivo = models.CharField(max_length=200)


class LineaDevolucion(models.Model):
    devolucion = models.ForeignKey(Devolucion, on_delete=models.CASCADE, related_name="lineas")
    linea = models.ForeignKey(LineaVenta, on_delete=models.CASCADE, related_name="devoluciones")
    cantidad = models.IntegerField()
    monto = _dinero()


class AvisoPrecio(models.Model):
    """Un aviso por producto cuando se vende a otro precio o sin precio (FAR-RF-08, P-12)."""

    producto = models.OneToOneField("inventario.Producto", on_delete=models.CASCADE, related_name="aviso_precio")
    precio_vendido = _dinero()
    veces = models.IntegerField(default=1)
    actualizado = models.DateTimeField()

    class Meta:
        ordering = ["-actualizado"]


class PorComprar(models.Model):
    """Lista «A Comprar» y fondo de re-compra (FAR-RF-07)."""

    producto = models.OneToOneField("inventario.Producto", on_delete=models.CASCADE, related_name="por_comprar")
    cantidad = models.IntegerField(default=0)
    fondo = _dinero()
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["producto__nombre"]
