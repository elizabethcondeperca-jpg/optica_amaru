"""Formularios del catálogo (HU35)."""

from django import forms

from apps.nucleo.archivos import contenido_valido

from .models import Armazon, ArmazonVariante, Certificacion


class FormularioCatalogo(forms.ModelForm):
    """Aplica a todos los campos la clase de componentes.css."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "formulario__control"


class ArmazonForm(FormularioCatalogo):
    """Datos del armazón. El estado activo se cambia desde el listado."""

    class Meta:
        model = Armazon
        fields = ["modelo", "tipo_uso", "certificacion", "precio", "foto"]
        widgets = {"foto": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # La certificación se elige de las que cargó la gerente (Catálogo >
        # Certificaciones). Si el armazón tiene una que ya no está activa, se
        # mantiene en la lista para no perderla al editar.
        nombres = list(Certificacion.objects.filter(activa=True).values_list("nombre", flat=True))
        actual = self.instance.certificacion if self.instance.pk else ""
        if actual and actual not in nombres:
            nombres.append(actual)
        self.fields["certificacion"] = forms.ChoiceField(
            label="Certificación",
            choices=[("", "Sin certificación")] + [(nombre, nombre) for nombre in nombres],
            required=False,
            widget=forms.Select(attrs={"class": "formulario__control"}),
        )


class CertificacionForm(FormularioCatalogo):
    """Nombre y qué certifica (Catálogo > Certificaciones)."""

    class Meta:
        model = Certificacion
        fields = ["nombre", "detalle", "archivo"]
        labels = {"nombre": "Nombre de la certificación", "detalle": "Qué certifica (opcional)",
                  "archivo": "Documento (opcional)"}
        widgets = {
            "nombre": forms.TextInput(attrs={"placeholder": "Ej.: ISO 12312-1"}),
            "detalle": forms.TextInput(attrs={"placeholder": "Ej.: Lentes de sol con filtro UV"}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        repetida = Certificacion.objects.filter(nombre__iexact=nombre).exclude(pk=self.instance.pk)
        if repetida.exists():
            raise forms.ValidationError("Esa certificación ya está en la lista.")
        return nombre

    def clean_archivo(self):
        """Que el PDF o la imagen sean de verdad lo que dice su extensión (PS-09)."""
        archivo = self.cleaned_data.get("archivo")
        if archivo and hasattr(archivo, "content_type"):              # recién subido
            extension = archivo.name.rsplit(".", 1)[-1]
            if not contenido_valido(archivo, extension):
                raise forms.ValidationError("El archivo no es un PDF, JPG o PNG válido.")
        return archivo


class ArmazonVarianteForm(FormularioCatalogo):
    """Color, talla y stock de un armazón."""

    class Meta:
        model = ArmazonVariante
        fields = ["color", "talla", "stock"]

    # Se normaliza aquí y no en el modelo: el formset compara estos valores para
    # detectar variantes repetidas antes de guardar.
    def clean_color(self):
        """Mismo formato para que los filtros no separen "negro" de "Negro"."""
        return self.cleaned_data["color"].strip().capitalize()

    def clean_talla(self):
        """Quita espacios y deja la talla en mayúsculas."""
        return self.cleaned_data["talla"].strip().upper()


# Cada armazón necesita al menos una variante. Las variantes no se borran desde
# aquí: un color agotado queda con stock 0 para no afectar pedidos futuros.
ArmazonVarianteFormSet = forms.inlineformset_factory(
    Armazon, ArmazonVariante, form=ArmazonVarianteForm, extra=2, min_num=1, validate_min=True, can_delete=False
)
