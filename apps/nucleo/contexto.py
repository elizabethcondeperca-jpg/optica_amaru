"""Procesador de contexto: datos disponibles en todas las plantillas."""


def datos_generales(request):
    """Entrega a todas las páginas los datos fijos de la óptica."""
    return {
        "nombre_optica": "Óptica Amaru",
        "ciudad_optica": "Calama",
    }
