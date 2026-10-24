"""Rutas de la sección Contáctanos."""

from django.urls import path

from . import views

app_name = "contacto"

urlpatterns = [
    path("", views.ContactoVista.as_view(), name="contacto"),
]
