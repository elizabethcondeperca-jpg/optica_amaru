"""python manage.py reiniciar_datos_temporales

Deja los pedidos y lotes TEMPORALES con los datos de muestra de las cuentas
de prueba (apps/pedidos/datos_muestra.py) y crea en la base la cita de
mañana de 33.333.333-3. Va después de importar el script de datos ficticios,
el mismo día (las fechas se cuentan desde hoy en los dos).
PENDIENTE: borrar junto con temporal.py.
"""

from django.core.management.base import BaseCommand

from apps.pedidos import temporal
from apps.pedidos.datos_muestra import crear_cita_de_muestra


class Command(BaseCommand):
    help = "Deja los datos temporales con la muestra de las cuentas de prueba."

    def handle(self, *args, **opciones):
        temporal.reiniciar()
        crear_cita_de_muestra()
        self.stdout.write(self.style.SUCCESS(f"Datos de muestra listos en {temporal.ruta_archivo()}"))
