"""
Vistas del módulo usuarios: ingreso, registro, correo, contraseña,
Ley N° 21.719 e inicio según el rol.

Estado actual: las vistas muestran las páginas del frontend. Los formularios
tienen una parte TEMPORAL que solo lleva a la página siguiente, para poder
recorrer el diseño. El backend reemplaza lo TEMPORAL por la lógica real
(formularios de Django, login, guardar datos) donde dice PENDIENTE.
"""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST

from apps.catalogo.models import Armazon

from .forms import IngresoClienteForm, IngresoPersonalForm, RegistroForm

def enmascarar_correo(correo):
    """Oculta parte del correo: 'carlos.rojas@correo.cl' -> 'ca**********@correo.cl'."""
    if not correo or "@" not in correo:
        return "el correo de tu cuenta"
    nombre, dominio = correo.split("@", 1)
    return nombre[:2] + "*" * max(len(nombre) - 2, 1) + "@" + dominio


# =============================================================================
# INGRESO Y REGISTRO (HU01, HU02, HU04)
# =============================================================================
@never_cache
@sensitive_post_parameters("password")
@require_http_methods(["GET", "POST"])
def ingresar(request):
    """Inicia sesión con una cuenta activa de cliente."""

    # Si el cliente ya ingresó, muestra directamente su menú.
    if request.user.is_authenticated and request.user.rol == "cliente":
        return redirect("usuarios:inicio_cliente")

    formulario = IngresoClienteForm(
        request=request,
        data=request.POST if request.method == "POST" else None,
    )

    if request.method == "POST" and formulario.is_valid():
        # El formulario ya comprobó las credenciales y las condiciones.
        usuario = formulario.get_user()

        # Django establece la sesión del usuario autenticado.
        login(request, usuario)

        return redirect("usuarios:inicio_cliente")

    return render(
        request,
        "usuarios/ingresar.html",
        {"formulario": formulario},
    )



@never_cache
@sensitive_post_parameters("password")
@require_http_methods(["GET", "POST"])
def ingresar_personal(request):
    """Autentica al personal y muestra el panel correspondiente a su rol."""

    destinos = {
        "trabajador": "usuarios:inicio_trabajador",
        "gerente": "usuarios:inicio_gerencia",
    }

    # Si el personal ya tiene una sesión, vuelve a su panel.
    if request.user.is_authenticated:
        destino = destinos.get(request.user.rol)

        if destino:
            return redirect(destino)

    formulario = IngresoPersonalForm(
        request=request,
        data=request.POST if request.method == "POST" else None,
    )

    if request.method == "POST" and formulario.is_valid():
        usuario = formulario.get_user()

        login(request, usuario)

        return redirect(destinos[usuario.rol])

    return render(
        request,
        "usuarios/ingresar_personal.html",
        {"formulario": formulario},
    )


@require_http_methods(["GET", "POST"])
def registro(request):
    """Crea una cuenta activa de cliente; la verificación del correo queda pendiente."""

    if request.method == "POST":
        # Recibe los datos enviados desde registro.html.
        formulario = RegistroForm(request.POST)

        if formulario.is_valid():
            # Prepara el usuario y su contraseña con hash.
            # Todavía no escribe en la base de datos.
            usuario = formulario.save(commit=False)

            # El registro público siempre crea clientes.
            usuario.rol = "cliente"

            # La verificación del correo se implementará en una etapa posterior.
            usuario.is_active = True

            try:
                with transaction.atomic():
                    usuario.save()

            except IntegrityError:
                # Puede ocurrir, por ejemplo, si dos solicitudes intentan
                # registrar el mismo RUT o correo al mismo tiempo.
                formulario.add_error(
                    None,
                    "No se pudo crear la cuenta. "
                    "Revisa los datos e inténtalo nuevamente.",
                )

            else:
                messages.success(
                    request,
                    "Cuenta creada correctamente. Ya puedes ingresar."
                )
                return redirect("usuarios:ingresar")

    else:
        # GET: muestra el formulario vacío.
        formulario = RegistroForm()

    # Se utiliza tanto al abrir la página como cuando hay errores.
    return render(
        request,
        "usuarios/registro.html",
        {"formulario": formulario},
    )


@require_POST
def salir(request):
    """Cierra la sesión mediante el formulario POST del menú."""
    logout(request)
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
@never_cache
@login_required
def inicio_cliente(request):
    """Muestra el menú de la cuenta de cliente autenticada."""

    if request.user.rol != "cliente":
        raise PermissionDenied

    tipo_cliente = request.user.tipo_cliente

    # Sugerencias del catálogo según el tipo de cliente (HU36):
    # particular -> lentes ópticos; empresa y convenio -> lentes de seguridad.
    # Solo armazones activos y con stock. Si no hay de ese tipo, cualquiera.
    tipo_uso = "optico" if tipo_cliente == "particular" else "seguridad"
    activos = Armazon.objects.filter(activo=True).prefetch_related("variantes")
    sugerencias = [a for a in activos.filter(tipo_uso=tipo_uso) if a.tiene_stock()][:6]
    if not sugerencias:
        sugerencias = [a for a in activos if a.tiene_stock()][:6]

    return render(
        request,
        "usuarios/inicio_cliente.html",
        {"tipo_cliente": tipo_cliente, "sugerencias": sugerencias, "tipo_uso": tipo_uso},
    )


@never_cache
@login_required(login_url="usuarios:ingresar_personal")
def inicio_trabajador(request):
    """Panel reservado para una cuenta de trabajador autenticada."""
    if request.user.rol != "trabajador":
        raise PermissionDenied

    return render(request, "usuarios/inicio_trabajador.html")


@never_cache
@login_required(login_url="usuarios:ingresar_personal")
def inicio_gerencia(request):
    """Panel reservado para una cuenta de gerencia autenticada."""
    if request.user.rol != "gerente":
        raise PermissionDenied

    return render(request, "usuarios/inicio_gerencia.html")
