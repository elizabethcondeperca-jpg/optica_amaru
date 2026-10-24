"""Rutas del catálogo."""

from django.urls import path

from . import views

app_name = "catalogo"

urlpatterns = [
    path("", views.ListadoCatalogoVista.as_view(), name="listado"),
    path("administrar/", views.AdministrarCatalogoVista.as_view(), name="administrar"),
]
