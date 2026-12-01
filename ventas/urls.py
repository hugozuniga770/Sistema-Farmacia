from django.urls import path

from . import views

app_name = "ventas"
urlpatterns = [
    path("caja/", views.caja, name="caja"),
    path("caja/turno/", views.turno, name="turno"),
    path("ventas/", views.buscar, name="buscar"),
    path("ventas/<int:venta_id>/", views.detalle, name="detalle"),
    path("ventas/<int:venta_id>/ticket/", views.ticket, name="ticket"),
    path("ventas/<int:venta_id>/anular/", views.anular, name="anular"),
    path("ventas/<int:venta_id>/devolver/", views.devolver, name="devolver"),
    path("inicio/comprado/<int:item_id>/", views.marcar_comprado, name="marcar_comprado"),
    path("inicio/aviso/<int:aviso_id>/", views.resolver_aviso, name="resolver_aviso"),
    path("inicio/aviso/<int:aviso_id>/ignorar/", views.ignorar_aviso, name="ignorar_aviso"),
    path("api/productos/", views.api_productos, name="api_productos"),
    path("api/productos/<int:producto_id>/alternativas/", views.api_alternativas, name="api_alternativas"),
    path("api/cliente/", views.api_cliente, name="api_cliente"),
    path("api/turno/abrir/", views.api_abrir_turno, name="api_abrir_turno"),
    path("api/cobrar/", views.api_cobrar, name="api_cobrar"),
]
