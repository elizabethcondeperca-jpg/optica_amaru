"""Registro del modelo Usuario en el panel de administración."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    ordering = ("rut",)
    list_display = ("rut", "first_name", "last_name", "email", "rol", "is_active")
    list_filter = ("rol", "is_active")
    search_fields = ("rut", "first_name", "last_name", "email")
    fieldsets = (
        (None, {"fields": ("rut", "password")}),
        ("Datos personales", {"fields": ("first_name", "last_name", "email", "telefono")}),
        ("Rol y permisos", {"fields": ("rol", "is_active", "is_staff", "is_superuser", "groups")}),
        ("Fechas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("rut", "email", "rol", "password1", "password2")}),
    )
