from django.conf import settings
from django.db import models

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
