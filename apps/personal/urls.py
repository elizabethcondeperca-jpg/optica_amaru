"""Rutas de las cuentas del personal."""

from django.urls import path

from . import views

app_name = "personal"

urlpatterns = [
    path("", views.ListadoCuentasVista.as_view(), name="listado"),
    path("nueva/", views.FormularioCuentaVista.as_view(), name="nueva"),
]
