"""Sección Contáctanos (HU33)."""

from django.shortcuts import render


def contacto(request):
    """WhatsApp, redes sociales, teléfonos, dirección y horario de la óptica."""
    # PENDIENTE (backend): leer los datos desde un modelo editable por la gerente.
    return render(request, "contacto/contacto.html")
