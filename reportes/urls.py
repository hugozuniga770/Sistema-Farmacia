from django.urls import path

from . import views

app_name = "reportes"
urlpatterns = [
    path("", views.reportes, name="reportes"),
    path("excel/", views.exportar, name="exportar"),
]
