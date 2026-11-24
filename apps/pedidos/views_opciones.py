"""Cristales, tratamientos y laboratorios que edita la gerente (antes fijos en opciones.py).

    personal/opciones/                      la lista, con "Agregar laboratorio"
    personal/opciones/nueva/?tipo=cristal   agregar un cristal o tratamiento
    personal/opciones/<pk>/editar/          editar nombre, detalle, precio y plazo
    personal/opciones/<modelo>/<pk>/estado/ desactivar o activar (no se borran)

Los pedidos ya firmados no cambian: copian el nombre y el precio al firmarse.
Lo desactivado deja de ofrecerse al pedir lentes o al elegir el laboratorio.
Modelos: OpcionLente y Laboratorio (models.py).
"""

from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from apps.usuarios.decoradores import solo_gerente

from .models import Laboratorio, OpcionLente


class OpcionLenteForm(forms.ModelForm):
    class Meta:
        model = OpcionLente
        fields = ["tipo", "nombre", "detalle", "precio", "plazo", "dias_plazo"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "formulario__control"
        if self.instance.pk:                     # el tipo no cambia después de crearla
            del self.fields["tipo"]

    def clean(self):
        datos = super().clean()
        tipo = self.instance.tipo if self.instance.pk else datos.get("tipo")
        if tipo == "cristal" and (not datos.get("plazo") or not datos.get("dias_plazo")):
            raise forms.ValidationError("Un cristal necesita su plazo de entrega y el máximo de días hábiles.")
        if tipo == "tratamiento":
            datos["plazo"], datos["dias_plazo"] = "", 0
        if not self.instance.pk:
            valor = slugify(datos.get("nombre", "")).replace("-", "_")[:20]
            if not valor or OpcionLente.objects.filter(valor=valor).exists():
                raise forms.ValidationError("Ya hay una opción con ese nombre: edítala o actívala.")
            self.instance.valor = valor
        return datos


@solo_gerente
def lista_opciones(request):
    if request.method == "POST":                 # agregar laboratorio
        nombre = request.POST.get("nombre", "").strip()[:100]
        if not nombre:
            messages.error(request, "Escribe el nombre del laboratorio.")
        elif Laboratorio.objects.filter(nombre__iexact=nombre).exists():
            messages.error(request, "Ese laboratorio ya está en la lista.")
        else:
            Laboratorio.objects.create(nombre=nombre)
            messages.success(request, f"Agregaste el laboratorio {nombre}.")
        return redirect("pedidos:opciones")

    opciones_lente = OpcionLente.objects.all()
    return render(request, "opciones/lista.html", {
        "secciones": [("Cristales", "cristal", [o for o in opciones_lente if o.tipo == "cristal"]),
                      ("Tratamientos", "tratamiento", [o for o in opciones_lente if o.tipo == "tratamiento"])],
        "laboratorios": Laboratorio.objects.all(),
    })


@solo_gerente
def formulario_opcion(request, pk=None):
    opcion = get_object_or_404(OpcionLente, pk=pk) if pk else None
    inicial = {"tipo": request.GET.get("tipo", "cristal")}
    form = OpcionLenteForm(request.POST or None, instance=opcion, initial=inicial)
    if form.is_valid():
        guardada = form.save()
        messages.success(request, f"Se guardó {guardada}.")
        return redirect("pedidos:opciones")
    return render(request, "opciones/opcion.html", {"form": form, "opcion": opcion})


@solo_gerente
@require_POST
def cambiar_estado(request, modelo, pk):
    clase = {"opcion": OpcionLente, "laboratorio": Laboratorio}.get(modelo)
    if clase is None:
        return redirect("pedidos:opciones")
    objeto = get_object_or_404(clase, pk=pk)
    objeto.activo = not objeto.activo
    objeto.save(update_fields=["activo"])
    messages.success(request, f"Se {'activó' if objeto.activo else 'desactivó'} {objeto}.")
    return redirect("pedidos:opciones")
