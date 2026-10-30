"""Formularios del catálogo (HU35)."""

from django import forms

from .models import ArmazonVariante


class ArmazonVarianteForm(forms.ModelForm):
    """Color, talla y stock de un armazón."""

    class Meta:
        model = ArmazonVariante
        fields = ["color", "talla", "stock"]

    # Se normaliza aquí y no en el modelo: el formset compara estos valores para
    # detectar variantes repetidas antes de guardar.
    def clean_color(self):
        """Mismo formato para que los filtros no separen "negro" de "Negro"."""
        return self.cleaned_data["color"].strip().capitalize()

    def clean_talla(self):
        """Quita espacios y deja la talla en mayúsculas."""
        return self.cleaned_data["talla"].strip().upper()
