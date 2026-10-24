"""
Vistas de inicio de sesión, registro y páginas de inicio por rol.

Estado actual: solo muestran las plantillas para que el frontend se pueda
diseñar. La lógica (formularios, autenticación y permisos) la agrega el
backend donde dice PENDIENTE.
"""

from django.contrib import messages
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
    # PENDIENTE (backend): formulario con RUT y contraseña.

    def post(self, request, *args, **kwargs):
        """TEMPORAL (frontend): entra sin validar para poder navegar el diseño.

        Para probar las dos pantallas: con el RUT 11.111.111-1 va al inicio
        de gerencia; con cualquier otro, al del trabajador.
        El backend debe reemplazarlo por la autenticación y el rol real.
        """
        rut = request.POST.get("rut", "").replace(".", "").replace("-", "").upper()
        if rut == "111111111":
            return redirect("usuarios:inicio_gerencia")
        return redirect("usuarios:inicio_trabajador")


class RegistroVista(TemplateView):
    """Registro del cliente (una sola vez)."""

    template_name = "usuarios/registro.html"
    # PENDIENTE (backend): formulario de registro (RF01), validación del RUT,
    # código de verificación al correo y guardar domicilio y tipo_cliente.

    def post(self, request, *args, **kwargs):
        """TEMPORAL (frontend): no guarda la cuenta; solo permite navegar.

        Lleva al menú del cliente con el tipo elegido. El backend debe
        reemplazar este método por el registro real.
        """
        request.session["tipo_cliente"] = request.POST.get("tipo_cliente", "particular")
        request.session["correo_por_verificar"] = request.POST.get("correo", "")
        # Después de registrarse verifica el correo con un código (RF01)
        return redirect("usuarios:verificar_correo")


def enmascarar_correo(correo):
    """Oculta parte del correo: 'carlos.rojas@correo.cl' -> 'ca*********@correo.cl'."""
    if not correo or "@" not in correo:
        return "el correo de tu cuenta"
    usuario, dominio = correo.split("@", 1)
    visible = usuario[:2]
    return f"{visible}{'*' * max(len(usuario) - 2, 1)}@{dominio}"


# -----------------------------------------------------------------------------
# Verificación del correo (RF01) y recuperación de contraseña
# -----------------------------------------------------------------------------
class VerificarCorreoVista(TemplateView):
    """El cliente escribe el código de 6 dígitos que llegó a su correo."""

    template_name = "usuarios/verificar_correo.html"
    # PENDIENTE (backend): generar y enviar el código, validarlo (5 minutos,
    # máximo 3 intentos) y marcar el correo como verificado.

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["correo_enmascarado"] = enmascarar_correo(
            self.request.session.get("correo_por_verificar", "")
        )
        return contexto

    def post(self, request, *args, **kwargs):
        """TEMPORAL (frontend): no valida el código; solo permite navegar."""
        if request.POST.get("accion") == "reenviar":
            messages.info(request, "Te enviamos un código nuevo.")
            return redirect("usuarios:verificar_correo")
        return redirect("usuarios:datos_personales")


class RecuperarContrasenaVista(TemplateView):
    """Paso 1: el cliente escribe su RUT para recibir un código."""

    template_name = "usuarios/recuperar_contrasena.html"
    # PENDIENTE (backend): buscar la cuenta por RUT y enviar el código al
    # correo verificado (mismo mensaje exista o no la cuenta).

    def post(self, request, *args, **kwargs):
        """TEMPORAL (frontend): pasa directo al paso 2."""
        return redirect("usuarios:nueva_contrasena")


class NuevaContrasenaVista(TemplateView):
    """Paso 2: código recibido + nueva contraseña."""

    template_name = "usuarios/nueva_contrasena.html"
    # PENDIENTE (backend): validar el código y guardar la nueva contraseña.

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["correo_enmascarado"] = enmascarar_correo("")  # PENDIENTE: correo real de la cuenta
        return contexto

    def post(self, request, *args, **kwargs):
        """TEMPORAL (frontend): no cambia nada; vuelve al ingreso con aviso."""
        if request.POST.get("accion") == "reenviar":
            messages.info(request, "Te enviamos un código nuevo.")
            return redirect("usuarios:nueva_contrasena")
        messages.success(request, "Listo, tu contraseña se cambió. Ya puedes ingresar.")
        return redirect("usuarios:ingresar")


class CerrarSesionVista(LogoutView):
    """Cierra la sesión (solo acepta POST, por seguridad)."""


# -----------------------------------------------------------------------------
# Toma de conocimiento de la Ley N° 21.719 (HU27)
# -----------------------------------------------------------------------------
class DatosPersonalesVista(TemplateView):
    """Se muestra la primera vez que el cliente ingresa."""

    template_name = "usuarios/datos_personales.html"
    # PENDIENTE (backend): guardar la fecha y hora de la toma de conocimiento.

    def post(self, request, *args, **kwargs):
        """TEMPORAL (frontend): no guarda nada; solo pasa al menú del cliente."""
        return redirect("usuarios:inicio_cliente")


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
