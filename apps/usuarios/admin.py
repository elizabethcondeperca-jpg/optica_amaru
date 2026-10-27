"""Registro del modelo Usuario en el panel de administración (/administracion/)."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    # Columnas del listado
    list_display = ["username", "first_name", "last_name", "email", "rol", "is_active"]
    list_filter = ["rol", "is_active"]
    search_fields = ["username", "first_name", "last_name", "email"]

    # Se agregan los campos de la óptica al formulario de edición
    fieldsets = UserAdmin.fieldsets + (
        ("Datos de la óptica", {"fields": ["rol", "telefono", "domicilio", "tipo_cliente"]}),
    )
