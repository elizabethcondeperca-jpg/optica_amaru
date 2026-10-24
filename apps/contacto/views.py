"""Sección Contáctanos (HU33)."""

from django.views.generic import TemplateView


class ContactoVista(TemplateView):
    """WhatsApp, redes sociales, teléfonos, dirección y horario de la óptica."""

    template_name = "contacto/contacto.html"
    # PENDIENTE (backend): leer los datos desde el modelo DatoContacto (editable por la gerente).
