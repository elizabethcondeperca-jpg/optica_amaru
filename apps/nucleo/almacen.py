"""Carpeta privada para los archivos con datos personales.

Recetas (dato de salud), comprobantes de pago, autorizaciones escaneadas y
fotos de garantía se guardan en privado/archivos/ (settings.CARPETA_PRIVADA),
como ya pasaba con las firmas, y no en multimedia/. Esa carpeta no tiene URL:
solo se entregan por las vistas que revisan quién los pide (ver_receta,
ver_comprobante, ver_autorizacion, archivo de garantía).

Evaluación 4 (OWASP A01, ISO/IEC 27002 8.3, Ley N° 21.719): con DEBUG activo,
/multimedia/ entregaba cualquier receta a quien tuviera el enlace, sin sesión.

Archivos antiguos: si un archivo todavía está en multimedia/ (bases y
carpetas de muestra anteriores a este cambio), la primera vez que se abre se
mueve solo a privado/archivos/. No hay que hacer nada a mano.
"""

import os
import shutil

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible(path="apps.nucleo.almacen.AlmacenPrivado")
class AlmacenPrivado(FileSystemStorage):
    """FileSystemStorage en settings.CARPETA_PRIVADA, sin URL pública."""

    def __init__(self):
        super().__init__(base_url=None)

    @property
    def base_location(self):
        return settings.CARPETA_PRIVADA          # se lee siempre: las pruebas la cambian

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def url(self, name):
        raise ValueError("Los archivos privados no tienen URL: se entregan por su vista.")

    def path(self, name):
        ruta = super().path(name)
        if not os.path.exists(ruta):
            antigua = os.path.join(settings.MEDIA_ROOT, name)
            if os.path.isfile(antigua):          # archivo de antes del cambio: se mueve una vez
                os.makedirs(os.path.dirname(ruta), exist_ok=True)
                shutil.move(antigua, ruta)
        return ruta


almacen_privado = AlmacenPrivado()
