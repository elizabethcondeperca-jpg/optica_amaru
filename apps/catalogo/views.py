"""Catálogo de armazones (HU34 a HU36)."""

from django.views.generic import TemplateView


class ListadoCatalogoVista(TemplateView):
    """Catálogo visible para todos, con sugerencias según el tipo de cliente."""

    template_name = "catalogo/listado.html"
    # PENDIENTE (backend): modelos Armazon y ArmazonVariante, filtros por tipo, color y talla.


class AdministrarCatalogoVista(TemplateView):
    """Agregar, editar y desactivar productos (solo gerente)."""

    template_name = "catalogo/administrar.html"
