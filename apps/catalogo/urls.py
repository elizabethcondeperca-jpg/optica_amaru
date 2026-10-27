"""Rutas del catálogo."""

from django.urls import path

from . import views

app_name = "catalogo"

urlpatterns = [
    path("", views.listado, name="listado"),
    path("administrar/", views.administrar, name="administrar"),
]
