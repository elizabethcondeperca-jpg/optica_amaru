"""Formulario de registro de clientes de Óptica Amaru."""

from django import forms
from django.contrib.auth.forms import BaseUserCreationForm

from .models import Usuario
from .validadores import normalizar_rut


class RegistroForm(BaseUserCreationForm):
    """
    Valida los datos del registro de clientes.

    BaseUserCreationForm aporta password1 y password2,
    comprueba las contraseñas y prepara su hash al guardar.
    """

    tipo_cliente = forms.ChoiceField(
        label="¿Cómo compras tus lentes?",
        choices=Usuario.TIPOS_CLIENTE,
        required=True,
        error_messages={
            "required": "Selecciona un tipo de cliente.",
            "invalid_choice": "Selecciona un tipo de cliente válido.",
        },
    )

    # Es un campo del formulario, no una columna del modelo Usuario.
    codigo_convenio = forms.CharField(
        label="Código de convenio",
        max_length=30,
        required=False,
    )

    class Meta:
        model = Usuario

        # Solo estos campos del modelo se aceptan desde el formulario.
        # password1 y password2 ya vienen del formulario heredado.
        fields = [
            "tipo_cliente",
            "first_name",
            "last_name",
            "username",
            "telefono",
            "domicilio",
            "email",
        ]

        error_messages = {
            "username": {
                "required": "Ingresa tu RUT.",
                "unique": "Ya existe una cuenta con este RUT.",
            },
            "email": {
                "required": "Ingresa tu correo.",
                "invalid": "Ingresa un correo válido.",
                "unique": "Ya existe una cuenta con este correo.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Estos datos son obligatorios en el registro de clientes.
        for campo in (
            "first_name",
            "last_name",
            "telefono",
            "domicilio",
            "email",
        ):
            self.fields[campo].required = True

    def clean_username(self):
        """Valida y formatea el RUT antes de comprobar duplicados."""
        rut = self.cleaned_data["username"]
        return normalizar_rut(rut)

    def clean_codigo_convenio(self):
        """Quita espacios exteriores y convierte el código a mayúsculas."""
        codigo = self.cleaned_data["codigo_convenio"]
        return codigo.strip().upper()

    def clean(self):
        """Comprueba la relación entre tipo de cliente y código."""
        datos = super().clean()

        tipo_cliente = datos.get("tipo_cliente")
        codigo_convenio = datos.get("codigo_convenio")

        if tipo_cliente == "convenio":
            # Si el campo ya tiene un error, no agregamos otro.
            if self.has_error("codigo_convenio"):
                return datos

            if not codigo_convenio:
                self.add_error(
                    "codigo_convenio",
                    "Ingresa el código de convenio de tu empresa o sindicato.",
                )
            else:
                # TEMPORAL: reemplazar por la búsqueda y comprobación
                # de vigencia cuando exista el modelo Convenio.
                self.add_error(
                    "codigo_convenio",
                    "El registro con convenio no está disponible por el momento.",
                )

        elif tipo_cliente in ("empresa", "particular"):
            # Estos tipos de cliente no deben conservar un código.
            datos["codigo_convenio"] = ""

        return datos