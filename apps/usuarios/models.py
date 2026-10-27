"""
Modelo de usuario del sistema Óptica Amaru.

Usuario hereda de AbstractUser (el usuario que ya trae Django, con contraseña,
nombre, apellido, correo, etc.) y le agrega los datos de la óptica.

El RUT se guarda en el campo "username" de Django: así se inicia sesión con el
RUT sin tener que programar nada extra.

IMPORTANTE: si se cambia este modelo hay que borrar la base de datos, crearla
de nuevo y ejecutar makemigrations y migrate (todavía no hay datos reales).
"""

from django.contrib.auth.models import AbstractUser
from django.db import models

from .validadores import formatear_rut, validar_rut


class Usuario(AbstractUser):
    """Cuenta del sistema: cliente, trabajador o gerente."""

    # Opciones de rol: (valor que se guarda, texto que se muestra)
    ROLES = [
        ("cliente", "Cliente"),
        ("trabajador", "Trabajador de la óptica"),
        ("gerente", "Gerente/Administrador"),
    ]

    # Opciones de tipo de cliente (RF01)
    TIPOS_CLIENTE = [
        ("convenio", "Empresa en convenio"),
        ("empresa", "Empresa (sin convenio)"),
        ("particular", "Particular"),
    ]

    # El "nombre de usuario" de Django es el RUT (ej.: 15.234.678-9)
    username = models.CharField("RUT", max_length=12, unique=True, validators=[validar_rut])
    email = models.EmailField("correo", unique=True)
    telefono = models.CharField("teléfono", max_length=15, blank=True)
    domicilio = models.CharField(max_length=150, blank=True)
    rol = models.CharField(max_length=12, choices=ROLES, default="cliente")
    tipo_cliente = models.CharField("tipo de cliente", max_length=12, choices=TIPOS_CLIENTE, blank=True)

    def save(self, *args, **kwargs):
        # El RUT siempre se guarda con el mismo formato: 15.234.678-9
        self.username = formatear_rut(self.username)
        # El superusuario (createsuperuser) es la gerente
        if self.is_superuser:
            self.rol = "gerente"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.first_name or self.username} ({self.get_rol_display()})"
