"""Sección Contáctanos (HU33)."""

from django.shortcuts import render

# =============================================================================
# DATOS DE CONTACTO DE LA ÓPTICA
# Redes reales de la óptica (enlaces sin los códigos de seguimiento de Instagram).
# PENDIENTE: confirmar con la clienta el teléfono fijo, la dirección exacta
# y el horario (por ahora el teléfono es el mismo número de WhatsApp).
# PENDIENTE (backend): más adelante, leerlos desde un modelo que la gerente
# pueda editar (criterio de aceptación de la HU33).
# =============================================================================
DATOS_CONTACTO = {
    # WhatsApp: el enlace usa el número sin "+", espacios ni guiones
    "whatsapp": "+56 9 9876 1823",
    "whatsapp_enlace": "https://wa.me/56998761823",
    "instagram": "@opticaamaru",
    "instagram_enlace": "https://www.instagram.com/opticaamaru/",
    "facebook": "Óptica Amaru",
    "facebook_enlace": "https://www.facebook.com/share/19gta8rFZ4/",
    "telefonos": ["+56 9 9876 1823"],
    # Linktree: página con todos los enlaces de la óptica
    "linktree_enlace": "https://linktr.ee/amaruoptica",
    "direccion": "Calama, Región de Antofagasta",
    "horario": [
        ("Lunes a viernes", "10:00 a 19:00"),
        ("Sábado", "10:00 a 14:00"),
        ("Domingo y festivos", "Cerrado"),
    ],
}


def contacto(request):
    """WhatsApp, redes sociales, teléfonos, dirección y horario de la óptica."""
    return render(request, "contacto/contacto.html", {"datos": DATOS_CONTACTO})
