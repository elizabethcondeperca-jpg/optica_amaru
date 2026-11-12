"""Formulario de convenios."""

from django import forms

from .models import Convenio


class ConvenioForm(forms.ModelForm):
    """Empresa, código, vigencia y descuento. Convenio.clean deja el código en mayúsculas."""

    class Meta:
        model = Convenio
        fields = ["empresa", "codigo", "vigente_hasta", "porcentaje_cobertura", "cuotas_maximo"]
        # format: type="date" solo acepta AAAA-MM-DD; con el formato de es-cl
        # la fecha aparecería vacía al editar.
        widgets = {
            "vigente_hasta": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "cuotas_maximo": forms.NumberInput(attrs={"min": 1, "max": 12}),
        }
        error_messages = {
            "codigo": {"unique": "Ya existe un convenio con este código."},
            "cuotas_maximo": {"min_value": "Debe ser al menos 1 cuota.", "max_value": "No pueden ser más de 12 cuotas."},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "formulario__control"
