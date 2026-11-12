from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Convenio(models.Model):
    """Convenio con una empresa. Todos sus trabajadores usan el mismo código (HU04)."""

    empresa = models.CharField(max_length=100)
    codigo = models.CharField("código", max_length=30, unique=True)
    vigente_hasta = models.DateField("vigente hasta")

    # Descuento del convenio (HU14, RF14): cuánto paga la empresa y en cuántas
    # cuotas como máximo se descuenta el resto por planilla.
    COBERTURAS = [
        (100, "100 %: la empresa paga todo"),
        (50, "50 %: la empresa paga la mitad"),
        (0, "0 %: el trabajador paga todo por planilla"),
    ]
    porcentaje_cobertura = models.PositiveSmallIntegerField(
        "cobertura de la empresa", choices=COBERTURAS, default=50,
        help_text="Parte del total que paga la empresa cuando autoriza el pedido.")
    cuotas_maximo = models.PositiveSmallIntegerField(
        "máximo de cuotas", default=6, validators=[MinValueValidator(1), MaxValueValidator(12)],
        help_text="Cuotas en que se puede descontar lo que paga el trabajador (de 1 a 12).")

    def clean(self):
        self.codigo = self.codigo.strip().upper()

    def esta_vigente(self):
        """True si el convenio todavía no vence."""
        return self.vigente_hasta >= timezone.localdate()

    def __str__(self):
        return f"{self.empresa} ({self.codigo})"