"""Cuentas del personal de la óptica (HU20 a HU23). Solo la gerente las administra."""

from django.shortcuts import render


def listado_cuentas(request):
    """Listado de cuentas con rol y estado (HU23)."""
    # PENDIENTE (backend): Usuario.objects.exclude(rol="cliente") y enviarlas a la plantilla.
    return render(request, "personal/listado_cuentas.html")


def formulario_cuenta(request):
    """Crear o editar una cuenta del personal (HU20, HU21, HU22)."""
    # PENDIENTE (backend): ModelForm de Usuario con nombre, RUT, correo, rol y activo.
    return render(request, "personal/formulario_cuenta.html")
