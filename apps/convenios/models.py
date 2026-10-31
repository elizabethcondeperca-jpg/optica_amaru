from django.db import models
from django.utils import timezone


class Convenio(models.Model):
    """Convenio con una empresa. Todos sus trabajadores usan el mismo código (HU04)."""

    empresa = models.CharField(max_length=100)
    codigo = models.CharField("código", max_length=30, unique=True)
    vigente_hasta = models.DateField("vigente hasta")

    def clean(self):
        self.codigo = self.codigo.strip().upper()

    def esta_vigente(self):
        """True si el convenio todavía no vence."""
        return self.vigente_hasta >= timezone.localdate()

    def __str__(self):
        return f"{self.empresa} ({self.codigo})"