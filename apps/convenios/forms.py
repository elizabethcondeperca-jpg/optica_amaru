"""Formulario de convenios."""

from django import forms

from .models import Convenio


class ConvenioForm(forms.ModelForm):
    """Empresa, código y vigencia. Convenio.clean deja el código en mayúsculas."""

    class Meta:
        model = Convenio
        fields = ["empresa", "codigo", "vigente_hasta"]
        # format: type="date" solo acepta AAAA-MM-DD; con el formato de es-cl
        # la fecha aparecería vacía al editar.
        widgets = {"vigente_hasta": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}
        error_messages = {"codigo": {"unique": "Ya existe un convenio con este código."}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "formulario__control"
