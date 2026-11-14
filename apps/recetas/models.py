from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.pedidos.opciones import PARENTESCOS
from apps.usuarios.validadores import formatear_rut, validar_rut


class Beneficiario(models.Model):
    """Persona que usará los lentes cuando no es el titular (HU08, RF08).

    Si el pedido es para el titular no se crea un beneficiario: el titular
    es el mismo Usuario.
    """

    titular = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="beneficiarios")
    nombre = models.CharField("nombre completo", max_length=150)
    rut = models.CharField("RUT", max_length=12, validators=[validar_rut])
    parentesco = models.CharField(max_length=10, choices=PARENTESCOS)

    class Meta:
        # Un titular no registra dos veces a la misma persona
        constraints = [models.UniqueConstraint(fields=["titular", "rut"], name="beneficiario_unico_por_titular")]

    def save(self, *args, **kwargs):
        # Mismo formato que el RUT del titular: 15.234.678-9
        self.rut = formatear_rut(self.rut)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nombre} ({self.get_parentesco_display()} de {self.titular.get_full_name()})"


def un_anio_despues(fecha):
    """Fecha en que vence la receta (un año después de la emisión)."""
    try:
        return fecha.replace(year=fecha.year + 1)
    except ValueError:                     # 29 de febrero
        return fecha.replace(year=fecha.year + 1, day=28)


def ruta_receta(receta, nombre):
    """Guarda el archivo con un nombre al azar: una receta es un dato de salud
    y su URL no debe poder adivinarse. Ej: recetas/3f9c...e1.pdf"""
    return f"recetas/{uuid4().hex}{Path(nombre).suffix.lower()}"


class Receta(models.Model):
    """Receta que sube el cliente: propia o de otro profesional (HU05, RF05).

    La óptica solo revisa que no tenga más de un año (HU06).
    """

    ESTADOS = [
        ("por_revisar", "Por revisar"),
        ("revisada", "Revisada"),
        ("vencida", "Vencida"),
    ]

    titular = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recetas")
    # Vacío si la receta es del titular
    beneficiario = models.ForeignKey(Beneficiario, on_delete=models.CASCADE, null=True, blank=True, related_name="recetas")
    archivo = models.FileField(upload_to=ruta_receta, validators=[FileExtensionValidator(["jpg", "jpeg", "png", "pdf"])])
    # El archivo se guarda con un nombre al azar; este es el que tenía al subirlo (para mostrarlo)
    nombre_original = models.CharField("nombre del archivo", max_length=255, blank=True, editable=False)
    fecha_emision = models.DateField("fecha de emisión")
    subida_en = models.DateTimeField("subida el", auto_now_add=True)
    estado = models.CharField(max_length=12, choices=ESTADOS, default="por_revisar")
    # Quién y cuándo la revisó (HU06)
    revisada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="recetas_revisadas")
    revisada_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-subida_en"]          # la más reciente primero

    def vence(self):
        return un_anio_despues(self.fecha_emision)

    def esta_vencida(self):
        return self.vence() < timezone.localdate()

    def clean(self):
        # Solo se puede asociar a un beneficiario del mismo titular
        if self.beneficiario and self.beneficiario.titular_id != self.titular_id:
            raise ValidationError({"beneficiario": "Ese beneficiario no pertenece al titular."})
        if self.fecha_emision and self.fecha_emision > timezone.localdate():
            raise ValidationError({"fecha_emision": "La fecha de emisión no puede ser futura."})

    def save(self, *args, **kwargs):
        # Al subirla con más de un año ya queda vencida: no hay nada que revisar
        if self._state.adding and self.esta_vencida():
            self.estado = "vencida"
        # Antes de super().save() el archivo todavía tiene su nombre original
        if self._state.adding and not self.nombre_original:
            self.nombre_original = Path(self.archivo.name).name
        super().save(*args, **kwargs)

    def como_dict(self):
        """Los datos que usan las plantillas (fechas como texto), con la misma
        forma que tenían las recetas TEMPORALES de apps/pedidos/temporal.py."""
        persona = self.beneficiario
        titular = self.titular.get_full_name() or self.titular.username
        return {
            "pk": self.pk,
            "archivo": self.nombre_original,
            "url": reverse("recetas:ver", args=[self.pk]),      # vista protegida (las temporales no tienen)
            "emitida": f"{self.fecha_emision:%d/%m/%Y}",
            "vence": f"{self.vence():%d/%m/%Y}",
            "vencida": self.esta_vencida(),
            "meses": (timezone.localdate() - self.fecha_emision).days // 30,
            "estado": self.estado,
            "subida": f"{timezone.localtime(self.subida_en):%d/%m/%Y}",
            "revisada_por": self.revisada_por.get_full_name() if self.revisada_por else "",
            "revisada_el": f"{timezone.localtime(self.revisada_en):%d/%m/%Y}" if self.revisada_en else "",
            # De quién es la receta: el titular o su carga
            "cliente": f"{persona.nombre} (carga de {titular})" if persona else titular,
            "rut": persona.rut if persona else self.titular.username,
        }

    def __str__(self):
        persona = self.beneficiario.nombre if self.beneficiario else self.titular.get_full_name()
        return f"Receta de {persona} (emitida {self.fecha_emision:%d/%m/%Y})"
