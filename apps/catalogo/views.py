"""Catálogo de armazones (HU34 a HU36)."""

from django.shortcuts import render


def listado(request):
    """Catálogo visible para todos."""
    # PENDIENTE (backend): modelos Armazon y ArmazonVariante, filtros por tipo, color y talla.
    return render(request, "catalogo/listado.html")


def administrar(request):
    """Agregar, editar y desactivar productos (solo gerente)."""
    # PENDIENTE (backend): listado de armazones y ModelForm para agregar y editar.
    return render(request, "catalogo/administrar.html")
