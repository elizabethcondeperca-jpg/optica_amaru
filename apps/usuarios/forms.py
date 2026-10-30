from django import forms
from django.contrib.auth.forms import BaseUserCreationForm
from .validadores import normalizar_rut

from .models import Usuario


class RegistroForm(BaseUserCreationForm):
    """Formulario de registro de clientes."""

    tipo_cliente = forms.ChoiceField(
        label="¿Cómo compras tus lentes?",
        choices=Usuario.TIPOS_CLIENTE,
        required=True,
    )

    codigo_convenio = forms.CharField(
        label="Código de convenio",
        max_length=30,
        required=False,
    )
 
    class Meta:
        model = Usuario
        fields = [
            "tipo_cliente",
            "first_name",
            "last_name",
            "username",
            "telefono",
            "domicilio",
            "email",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["telefono"].required = True
        self.fields["domicilio"].required = True

    def clean_username(self):
        rut = self.cleaned_data["username"]
        return normalizar_rut(rut)