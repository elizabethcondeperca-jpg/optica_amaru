"""Formularios de las cuentas del personal (HU20, HU21)."""

from django import forms
from django.contrib.auth.forms import BaseUserCreationForm

from apps.usuarios.models import Usuario
from apps.usuarios.validadores import normalizar_rut

ROLES_PERSONAL = [opcion for opcion in Usuario.ROLES if opcion[0] != "cliente"]


class EdicionCuentaForm(forms.ModelForm):
    """Datos que la gerente puede modificar. El RUT identifica la cuenta y no se cambia."""

    rol = forms.ChoiceField(label="Rol", choices=ROLES_PERSONAL)

    class Meta:
        model = Usuario
        fields = ["first_name", "last_name", "email", "telefono", "rol"]
        error_messages = {
            "username": {"unique": "Ya existe una cuenta con este RUT."},
            "email": {"unique": "Ya existe una cuenta con este correo."},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "formulario__control"


class NuevaCuentaForm(EdicionCuentaForm, BaseUserCreationForm):
    """
    Agrega el RUT y la contraseña a los datos de la cuenta.

    BaseUserCreationForm aporta password1 y password2,
    comprueba las contraseñas y prepara su hash al guardar.
    """

    class Meta(EdicionCuentaForm.Meta):
        fields = ["username", *EdicionCuentaForm.Meta.fields]

    def clean_username(self):
        """Valida y formatea el RUT antes de comprobar duplicados."""
        return normalizar_rut(self.cleaned_data["username"])
