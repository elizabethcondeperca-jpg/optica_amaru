"""Cuentas del personal de la óptica (HU20 a HU23). Solo la gerente las administra."""

from django.contrib import messages
from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.usuarios.decoradores import solo_gerente
from apps.usuarios.models import Usuario

from .forms import ROLES_PERSONAL, EdicionCuentaForm, NuevaCuentaForm


def cuentas_personal():
    """Cuentas que se administran aquí: los clientes quedan fuera."""
    return Usuario.objects.exclude(rol="cliente")


def registrar_cambio(request, cuenta, accion, detalle):
    """Guarda quién hizo el cambio y cuándo; se ve en el historial de la cuenta en /administracion/ (HU21)."""
    LogEntry.objects.log_actions(request.user.pk, [cuenta], accion, change_message=detalle)


@solo_gerente
def listado_cuentas(request):
    """Listado de cuentas con rol y estado, con filtros (HU23)."""
    cuentas = cuentas_personal().order_by("first_name", "last_name")

    rol = request.GET.get("rol", "")
    estado = request.GET.get("estado", "")

    if rol:
        cuentas = cuentas.filter(rol=rol)
    if estado in ("activa", "inactiva"):
        cuentas = cuentas.filter(is_active=estado == "activa")

    contexto = {"cuentas": cuentas, "roles": ROLES_PERSONAL, "rol": rol, "estado": estado}
    return render(request, "personal/listado_cuentas.html", contexto)


@solo_gerente
def formulario_cuenta(request, pk=None):
    """Crear o editar una cuenta del personal (HU20, HU21)."""
    cuenta = get_object_or_404(cuentas_personal(), pk=pk) if pk else None
    Formulario = EdicionCuentaForm if pk else NuevaCuentaForm
    form = Formulario(request.POST or None, instance=cuenta)

    # Un campo disabled ignora lo que llegue en el POST. El superusuario siempre es
    # gerente (Usuario.save) y la gerente perdería el acceso si cambia su propio rol.
    if cuenta and (cuenta.is_superuser or cuenta == request.user):
        form.fields["rol"].disabled = True
        form.fields["rol"].help_text = "El rol de esta cuenta no se puede cambiar."

    if form.is_valid():
        with transaction.atomic():
            guardada = form.save()
            if form.has_changed():
                registrar_cambio(request, guardada, CHANGE if pk else ADDITION, f"Campos: {', '.join(form.changed_data)}")
        messages.success(request, "La cuenta se guardó correctamente.")
        return redirect("personal:listado")

    return render(request, "personal/formulario_cuenta.html", {"form": form, "cuenta": cuenta})


@solo_gerente
@require_POST
def cambiar_estado(request, pk):
    """Desactivar o reactivar una cuenta. No se borra, para conservar su historial (HU22)."""
    cuenta = get_object_or_404(cuentas_personal(), pk=pk)

    # Quien desactiva sigue activa, así que nunca se queda la óptica sin gerente.
    if cuenta == request.user:
        messages.error(request, "No puedes desactivar tu propia cuenta.")
        return redirect("personal:listado")

    cuenta.is_active = not cuenta.is_active
    estado = "activó" if cuenta.is_active else "desactivó"
    with transaction.atomic():
        cuenta.save(update_fields=["is_active"])
        registrar_cambio(request, cuenta, CHANGE, f"Se {estado} la cuenta")
    messages.success(request, f"Se {estado} la cuenta de {cuenta.get_full_name() or cuenta.username}.")
    return redirect("personal:listado")
