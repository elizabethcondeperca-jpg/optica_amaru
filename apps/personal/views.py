"""Cuentas del personal de la óptica (HU20 a HU23). Solo la gerente las administra."""

from django.views.generic import TemplateView


class ListadoCuentasVista(TemplateView):
    """Listado de cuentas con rol y estado (HU23)."""

    template_name = "personal/listado_cuentas.html"
    # PENDIENTE (backend): listar usuarios del personal y filtrar por rol y estado.


class FormularioCuentaVista(TemplateView):
    """Crear o editar una cuenta del personal (HU20, HU21, HU22)."""

    template_name = "personal/formulario_cuenta.html"
    # PENDIENTE (backend): formulario, validación de correo único y desactivación.
