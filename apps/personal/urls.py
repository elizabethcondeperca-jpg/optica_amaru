"""Rutas de las cuentas del personal."""

from django.urls import path

from . import views

app_name = "personal"

urlpatterns = [
    path("", views.listado_cuentas, name="listado"),
    path("nueva/", views.formulario_cuenta, name="nueva"),
]
