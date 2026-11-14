"""Formulario del beneficiario (HU08)."""

from django import forms

from apps.pedidos.opciones import PARENTESCOS
from apps.usuarios.validadores import normalizar_rut


class BeneficiarioForm(forms.Form):
    """Datos de la otra persona que usará los lentes.

    Es un Form (no ModelForm) porque si el RUT ya está registrado para el
    titular no es un error: se reutiliza ese beneficiario (ver guardar).
    Los nombres de los campos son los de la plantilla solicitar_para_quien.
    """

    nombre_beneficiario = forms.CharField(max_length=150, error_messages={"required": "Escribe el nombre de la persona que usará los lentes."})
    rut_beneficiario = forms.CharField(max_length=12, error_messages={"required": "Escribe el RUT de la persona que usará los lentes."})
    parentesco = forms.ChoiceField(choices=PARENTESCOS, error_messages={"required": "Elige el parentesco.", "invalid_choice": "Elige el parentesco."})

    def clean_rut_beneficiario(self):
        # Deja el RUT como 15.234.678-9 para buscarlo igual que se guardó
        return normalizar_rut(self.cleaned_data["rut_beneficiario"])

    def guardar(self, titular):
        """Crea el beneficiario o, si el titular ya lo registró, actualiza su nombre y parentesco."""
        beneficiario, _ = titular.beneficiarios.update_or_create(
            rut=self.cleaned_data["rut_beneficiario"],
            defaults={"nombre": self.cleaned_data["nombre_beneficiario"], "parentesco": self.cleaned_data["parentesco"]},
        )
        return beneficiario
