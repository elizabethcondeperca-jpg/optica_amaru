"""Rutas de inicio de sesión, registro e inicio por rol."""

from django.urls import path

from . import views

app_name = "usuarios"

urlpatterns = [
    # Acceso
    path("", views.IngresarClienteVista.as_view(), name="ingresar"),
    path("ingresar/personal/", views.IngresarPersonalVista.as_view(), name="ingresar_personal"),
    path("registro/", views.RegistroVista.as_view(), name="registro"),
    path("salir/", views.CerrarSesionVista.as_view(), name="salir"),
    path("verificar-correo/", views.VerificarCorreoVista.as_view(), name="verificar_correo"),
    path("recuperar-contrasena/", views.RecuperarContrasenaVista.as_view(), name="recuperar_contrasena"),
    path("recuperar-contrasena/nueva/", views.NuevaContrasenaVista.as_view(), name="nueva_contrasena"),

    # Ley N° 21.719
    path("datos-personales/", views.DatosPersonalesVista.as_view(), name="datos_personales"),

    # Inicio según el rol
    path("cliente/inicio/", views.InicioClienteVista.as_view(), name="inicio_cliente"),
    path("trabajador/inicio/", views.InicioTrabajadorVista.as_view(), name="inicio_trabajador"),
    path("gerencia/inicio/", views.InicioGerenciaVista.as_view(), name="inicio_gerencia"),
]
