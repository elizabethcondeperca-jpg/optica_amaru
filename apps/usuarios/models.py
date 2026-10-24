"""
Modelo de usuario del sistema.

IMPORTANTE: el modelo de usuario debe quedar definido antes de la primera
migración. Si el equipo quiere cambiarlo (por ejemplo, usar una tabla ROL como
en el modelo de datos), hay que hacerlo ANTES de que alguien cargue datos reales.
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models

from .validadores import formatear_rut, validar_rut


class GestorUsuarios(BaseUserManager):
    """Crea usuarios usando el RUT como identificador en vez del nombre de usuario."""

    use_in_migrations = True

    def _crear_usuario(self, rut, email, password, **campos_extra):
        if not rut:
            raise ValueError("El RUT es obligatorio.")
        usuario = self.model(rut=formatear_rut(rut), email=self.normalize_email(email), **campos_extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, rut, email=None, password=None, **campos_extra):
        campos_extra.setdefault("is_staff", False)
        campos_extra.setdefault("is_superuser", False)
        return self._crear_usuario(rut, email, password, **campos_extra)

    def create_superuser(self, rut, email=None, password=None, **campos_extra):
        campos_extra.setdefault("is_staff", True)
        campos_extra.setdefault("is_superuser", True)
        campos_extra.setdefault("rol", Usuario.Rol.GERENTE)
        return self._crear_usuario(rut, email, password, **campos_extra)


class Usuario(AbstractUser):
    """Cuenta del sistema. El rol define qué menú y qué funciones ve cada persona."""

    class Rol(models.TextChoices):
        CLIENTE = "cliente", "Cliente"
        TRABAJADOR = "trabajador", "Trabajador de la óptica"
        GERENTE = "gerente", "Gerente/Administrador"

    # Se reemplaza el nombre de usuario de Django por el RUT
    username = None
    rut = models.CharField("RUT", max_length=12, unique=True, validators=[validar_rut])
    email = models.EmailField("correo", unique=True)
    telefono = models.CharField("teléfono", max_length=15, blank=True)
    rol = models.CharField(max_length=12, choices=Rol.choices, default=Rol.CLIENTE)

    USERNAME_FIELD = "rut"
    REQUIRED_FIELDS = ["email"]

    objects = GestorUsuarios()

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def save(self, *args, **kwargs):
        # El RUT siempre se guarda con el mismo formato: 15.234.678-9
        self.rut = formatear_rut(self.rut)
        super().save(*args, **kwargs)

    @property
    def es_cliente(self):
        return self.rol == self.Rol.CLIENTE

    @property
    def es_personal(self):
        return self.rol in (self.Rol.TRABAJADOR, self.Rol.GERENTE)

    def __str__(self):
        return f"{self.get_full_name() or self.rut} ({self.get_rol_display()})"
