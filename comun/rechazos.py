"""El rechazo de una operación, con su causa (igual que en UPBus y en el proyecto de salas).

Las reglas lanzan `Rechazo("causa")`; la vista lo muestra a la persona. Un rechazo
nunca deja datos a medias: los servicios que escriben usan transacciones.
"""


class Rechazo(Exception):
    """La operación no se permite. `causa` es el mensaje que ve la persona."""

    codigo_http = 400

    def __init__(self, causa, codigo_http=None):
        super().__init__(causa)
        self.causa = causa
        if codigo_http is not None:
            self.codigo_http = codigo_http


class SinPermiso(Rechazo):
    """El rol de la cuenta no permite la operación (FAR-RF-60)."""

    codigo_http = 403


class NecesitaAutorizacion(Rechazo):
    """Un cajero quiere hacer algo grande (descuento alto, bajar un precio): lo autoriza un administrador con su PIN."""

    codigo_http = 403


class NoExiste(Rechazo):
    """Lo pedido no existe."""

    codigo_http = 404
