"""
Vistas del módulo usuarios: ingreso, registro, correo, contraseña,
Ley N° 21.719 e inicio según el rol.

Estado actual: las vistas muestran las páginas del frontend. Los formularios
tienen una parte TEMPORAL que solo lleva a la página siguiente, para poder
recorrer el diseño. El backend reemplaza lo TEMPORAL por la lógica real
(formularios de Django, login, guardar datos) donde dice PENDIENTE.
"""

from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect, render


def enmascarar_correo(correo):
    """Oculta parte del correo: 'carlos.rojas@correo.cl' -> 'ca**********@correo.cl'."""
    if not correo or "@" not in correo:
        return "el correo de tu cuenta"
    nombre, dominio = correo.split("@", 1)
    return nombre[:2] + "*" * max(len(nombre) - 2, 1) + "@" + dominio


# =============================================================================
# INGRESO Y REGISTRO (HU01, HU02, HU04)
# =============================================================================
def ingresar(request):
    """Ingreso del cliente: tipo de cliente, RUT y contraseña."""
    if request.method == "POST":
        # TEMPORAL (frontend): entra sin validar para poder navegar el diseño.
        # Guarda el tipo de cliente para que el menú muestre la foto que corresponde.
        # PENDIENTE (backend): validar con AuthenticationForm y hacer login(request, usuario).
        request.session["tipo_cliente"] = request.POST.get("tipo_cliente", "particular")
        return redirect("usuarios:inicio_cliente")

    # La pantalla de bienvenida con el logo se muestra solo la primera vez en la sesión
    mostrar_bienvenida = not request.session.get("bienvenida_vista", False)
    request.session["bienvenida_vista"] = True

    return render(request, "usuarios/ingresar.html", {"mostrar_bienvenida": mostrar_bienvenida})


def ingresar_personal(request):
    """Ingreso del personal de la óptica (trabajador y gerente) con RUT y contraseña."""
    if request.method == "POST":
        # TEMPORAL (frontend): con el RUT 11.111.111-1 entra a gerencia;
        # con cualquier otro, al panel del trabajador.
        # PENDIENTE (backend): validar el RUT y la contraseña y revisar el rol de la cuenta.
        rut = request.POST.get("rut", "").replace(".", "").replace("-", "")
        if rut == "111111111":
            return redirect("usuarios:inicio_gerencia")
        return redirect("usuarios:inicio_trabajador")

    return render(request, "usuarios/ingresar_personal.html")


def registro(request):
    """Crear cuenta del cliente (RF01, RF04)."""
    if request.method == "POST":
        # TEMPORAL (frontend): no guarda la cuenta; solo pasa a verificar el correo.
        # PENDIENTE (backend): formulario (ModelForm de Usuario) que valide el RUT,
        # guarde nombre, teléfono, domicilio, correo, tipo de cliente y código de convenio.
        request.session["tipo_cliente"] = request.POST.get("tipo_cliente", "particular")
        request.session["correo_por_verificar"] = request.POST.get("correo", "")
        return redirect("usuarios:verificar_correo")

    return render(request, "usuarios/registro.html")


def salir(request):
    """Cerrar sesión (el botón del menú envía un POST)."""
    if request.method == "POST":
        logout(request)
        # Al volver al ingreso no se repite la pantalla de bienvenida
        request.session["bienvenida_vista"] = True
    return redirect("usuarios:ingresar")


# =============================================================================
# VERIFICAR CORREO (RF01) Y RECUPERAR CONTRASEÑA
# =============================================================================
def verificar_correo(request):
    """El cliente escribe el código de 6 dígitos que llegó a su correo."""
    if request.method == "POST":
        # TEMPORAL (frontend): no valida el código.
        # PENDIENTE (backend): enviar el código, validarlo (5 minutos, máximo 3 intentos).
        if request.POST.get("accion") == "reenviar":
            messages.info(request, "Te enviamos un código nuevo.")
            return redirect("usuarios:verificar_correo")
        return redirect("usuarios:datos_personales")

    correo = request.session.get("correo_por_verificar", "")
    return render(request, "usuarios/verificar_correo.html", {"correo_enmascarado": enmascarar_correo(correo)})


def recuperar_contrasena(request):
    """Paso 1: el cliente escribe su RUT para recibir un código."""
    if request.method == "POST":
        # TEMPORAL (frontend): pasa directo al paso 2.
        # PENDIENTE (backend): buscar la cuenta por RUT y enviar el código al correo.
        return redirect("usuarios:nueva_contrasena")

    return render(request, "usuarios/recuperar_contrasena.html")


def nueva_contrasena(request):
    """Paso 2: código recibido + nueva contraseña."""
    if request.method == "POST":
        # TEMPORAL (frontend): no cambia la contraseña.
        # PENDIENTE (backend): validar el código y guardar la contraseña con set_password().
        if request.POST.get("accion") == "reenviar":
            messages.info(request, "Te enviamos un código nuevo.")
            return redirect("usuarios:nueva_contrasena")
        messages.success(request, "Listo, tu contraseña se cambió. Ya puedes ingresar.")
        return redirect("usuarios:ingresar")

    # PENDIENTE (backend): mostrar el correo real de la cuenta
    return render(request, "usuarios/nueva_contrasena.html", {"correo_enmascarado": enmascarar_correo("")})


# =============================================================================
# LEY N° 21.719 (HU27)
# =============================================================================
def datos_personales(request):
    """Toma de conocimiento de la Ley N° 21.719 (primer ingreso del cliente)."""
    if request.method == "POST":
        # TEMPORAL (frontend): no guarda nada.
        # PENDIENTE (backend): guardar la fecha y hora de la toma de conocimiento.
        return redirect("usuarios:inicio_cliente")

    return render(request, "usuarios/datos_personales.html")


# =============================================================================
# INICIO SEGÚN EL ROL
# PENDIENTE (backend): proteger con @login_required y revisar el rol.
# =============================================================================
def inicio_cliente(request):
    """Menú inicial del cliente."""
    # TEMPORAL (frontend): el tipo de cliente viene del formulario de ingreso.
    # PENDIENTE (backend): usar request.user.tipo_cliente.
    tipo_cliente = request.session.get("tipo_cliente", "particular")
    if tipo_cliente not in ["convenio", "empresa", "particular"]:
        tipo_cliente = "particular"

    return render(request, "usuarios/inicio_cliente.html", {"tipo_cliente": tipo_cliente})


def inicio_trabajador(request):
    """Panel inicial del trabajador de la óptica."""
    return render(request, "usuarios/inicio_trabajador.html")


def inicio_gerencia(request):
    """Panel inicial de la gerente/administradora."""
    return render(request, "usuarios/inicio_gerencia.html")
