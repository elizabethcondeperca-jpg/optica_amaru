"""Mi cuenta: los datos del cliente y lo que puede cambiar él mismo.

Se separó de views.py para no mezclarlo con el ingreso y el registro.
El cliente ve su nombre, RUT, correo y tipo de cliente, y puede cambiar
su teléfono y su domicilio. El nombre, el RUT y el correo no se cambian
aquí: el RUT identifica la cuenta y el correo se verifica con un código.

Convenio: el trabajador que dejó la empresa pasa su cuenta a particular
("dejar_convenio"), y el particular (o quien cambió de empresa) liga su
cuenta a un convenio vigente con el código. No se crea una segunda cuenta:
el RUT es único y así conserva sus recetas y pedidos.
"""

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache

from .forms import MENSAJE_CODIGO_CONVENIO, convenio_con_codigo
from .models import DatosEmpresa, Usuario


class ContactoClienteForm(forms.ModelForm):
    """Teléfono y domicilio: lo único que el cliente cambia desde "Mi cuenta"."""

    class Meta:
        model = Usuario
        fields = ["telefono", "domicilio"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["telefono"].required = True
        self.fields["telefono"].error_messages["required"] = "Ingresa tu teléfono."
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "formulario__control"


class CodigoConvenioForm(forms.Form):
    """Código del convenio al que se liga la cuenta (el mismo del registro)."""

    codigo = forms.CharField(label="Código de convenio", max_length=30,
                             error_messages={"required": "Ingresa el código de convenio de tu empresa o sindicato."},
                             widget=forms.TextInput(attrs={"class": "formulario__control"}))

    def clean_codigo(self):
        convenio = convenio_con_codigo(self.cleaned_data["codigo"].strip().upper())
        if convenio is None:
            raise forms.ValidationError(MENSAJE_CODIGO_CONVENIO)
        return convenio


def cambiar_convenio(usuario, convenio):
    """Liga la cuenta a "convenio", o la deja particular con None.
    Los pedidos anteriores no cambian: cada uno guarda su tipo y su convenio."""
    usuario.convenio = convenio
    usuario.tipo_cliente = "convenio" if convenio else "particular"
    usuario.save(update_fields=["convenio", "tipo_cliente"])


@never_cache
@login_required(login_url="usuarios:ingresar")
def mi_cuenta(request):
    if request.user.rol != "cliente":
        raise PermissionDenied

    # La cuenta de una empresa sin convenio no se liga a convenios
    puede_cambiar_convenio = request.user.tipo_cliente in ("convenio", "particular")
    accion = request.POST.get("accion") if puede_cambiar_convenio else None
    form_codigo = CodigoConvenioForm(request.POST if accion == "codigo_convenio" else None)

    if accion == "dejar_convenio" and request.user.tipo_cliente == "convenio":
        cambiar_convenio(request.user, None)
        messages.success(request, "Tu cuenta ahora es particular. La próxima vez ingresa como «Particular».")
        return redirect("usuarios:mi_cuenta")

    if form_codigo.is_valid():
        convenio = form_codigo.cleaned_data["codigo"]
        cambiar_convenio(request.user, convenio)
        messages.success(request, f"Tu cuenta quedó con el convenio de {convenio.empresa}. "
                                  "La próxima vez ingresa como «Empresa en convenio».")
        return redirect("usuarios:mi_cuenta")

    # Teléfono y domicilio: el formulario sin "accion"
    form = ContactoClienteForm(None if accion else (request.POST or None), instance=request.user)
    if form.is_valid():
        if form.has_changed():
            form.save()
            messages.success(request, "Guardamos tus datos de contacto.")
        return redirect("usuarios:mi_cuenta")

    return render(request, "usuarios/mi_cuenta.html", {
        "form": form,
        "form_codigo": form_codigo,
        "puede_cambiar_convenio": puede_cambiar_convenio,
        "empresa": DatosEmpresa.objects.filter(usuario=request.user).first(),
    })
