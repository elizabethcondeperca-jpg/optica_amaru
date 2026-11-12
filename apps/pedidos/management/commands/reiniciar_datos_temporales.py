"""python manage.py reiniciar_datos_temporales

Vuelve los pedidos, recetas y lotes TEMPORALES a los datos de ejemplo
(sirve antes de mostrar la app). PENDIENTE: borrar junto con temporal.py.
"""

from django.core.management.base import BaseCommand

from apps.pedidos import temporal


class Command(BaseCommand):
    help = "Vuelve los datos temporales (pedidos, recetas y lotes) a los de ejemplo."

    def handle(self, *args, **opciones):
        temporal.reiniciar()
        self.stdout.write(self.style.SUCCESS(f"Datos de ejemplo listos en {temporal.ruta_archivo()}"))
