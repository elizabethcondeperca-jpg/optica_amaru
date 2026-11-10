"""Rutas de la receta del cliente (HU05, HU06)."""

from django.urls import path

from . import views

app_name = "recetas"

urlpatterns = [
    path("", views.mi_receta, name="mi_receta"),
]
