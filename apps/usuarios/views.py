"""
Vistas de inicio de sesión, registro y páginas de inicio por rol.

Estado actual: solo muestran las plantillas para que el frontend se pueda
diseñar. La lógica (formularios, autenticación y permisos) la agrega el
backend donde dice PENDIENTE.
"""

from django.contrib.auth.views import LogoutView
from django.shortcuts import redirect
from django.views.generic import TemplateView


# -----------------------------------------------------------------------------
# Inicio de sesión y registro (HU01, HU02)
# -----------------------------------------------------------------------------
class IngresarClienteVista(TemplateView):
    """Inicio de sesión del cliente con RUT y contraseña (primera pantalla)."""

    template_name = "usuarios/ingresar.html"
    # PENDIENTE (backend): formulario con RUT, contraseña y tipo de cliente.

    def post(self, request, *args, **kwargs):
        """TEMPORAL (frontend): entra sin validar para poder navegar el diseño.

        Guarda el tipo de cliente elegido para que el menú muestre la
        ilustración que corresponde. El backend debe reemplazar este método
        por la autenticación real.
        """
        request.session["tipo_cliente"] = request.POST.get("tipo_cliente", "particular")
        return redirect("usuarios:inicio_cliente")


class IngresarPersonalVista(TemplateView):
    """Inicio de sesión del personal de la óptica (trabajador y gerente)."""

    template_name = "usuarios/ingresar_personal.html"
    # PENDIENTE (backend): formulario con correo y contraseña.

    def post(self, request, *args, **kwargs):
        """TEMPORAL (frontend): entra sin validar para poder navegar el diseño."""
        return redirect("usuarios:inicio_trabajador")


class RegistroVista(TemplateView):
    """Registro del cliente (una sola vez)."""

    template_name = "usuarios/registro.html"
    # PENDIENTE (backend): formulario de registro y validación del RUT.


class CerrarSesionVista(LogoutView):
    """Cierra la sesión (solo acepta POST, por seguridad)."""


# -----------------------------------------------------------------------------
# Toma de conocimiento de la Ley N° 21.719 (HU27)
# -----------------------------------------------------------------------------
class DatosPersonalesVista(TemplateView):
    """Se muestra la primera vez que el cliente ingresa."""

    template_name = "usuarios/datos_personales.html"
    # PENDIENTE (backend): guardar la fecha y hora de la toma de conocimiento.


# -----------------------------------------------------------------------------
# Páginas de inicio según el rol
# PENDIENTE (backend): proteger con LoginRequiredMixin y validar el rol.
# -----------------------------------------------------------------------------
class InicioClienteVista(TemplateView):
    """Menú inicial del cliente."""

    template_name = "usuarios/inicio_cliente.html"
    TIPOS_CLIENTE = ("convenio", "empresa", "particular")

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        # TEMPORAL (frontend): el tipo viene del formulario de ingreso.
        # PENDIENTE (backend): leerlo desde la cuenta del cliente.
        tipo = self.request.session.get("tipo_cliente", "particular")
        contexto["tipo_cliente"] = tipo if tipo in self.TIPOS_CLIENTE else "particular"
        return contexto


class InicioTrabajadorVista(TemplateView):
    """Panel inicial del trabajador de la óptica."""

    template_name = "usuarios/inicio_trabajador.html"


class InicioGerenciaVista(TemplateView):
    """Panel inicial de la gerente/administradora."""

    template_name = "usuarios/inicio_gerencia.html"
