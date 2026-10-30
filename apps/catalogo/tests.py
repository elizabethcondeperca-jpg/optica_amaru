"""Pruebas del módulo catalogo."""

from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms import inlineformset_factory, modelform_factory
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .forms import ArmazonVarianteForm
from .models import Armazon, ArmazonVariante
from .validadores import TAMANO_MAXIMO_MB, validar_tamano_foto


class PaginasPruebas(TestCase):
    """Las páginas del módulo cargan sin errores."""

    def test_paginas_responden(self):
        for nombre in "listado,administrar".split(","):
            with self.subTest(pagina=nombre):
                respuesta = self.client.get(reverse(f"catalogo:{nombre}"))
                self.assertEqual(respuesta.status_code, 200)


class ArmazonPruebas(TestCase):
    """Reglas de los armazones y sus variantes (HU34, HU35)."""

    def setUp(self):
        self.armazon = Armazon.objects.create(modelo="Andes", tipo_uso="seguridad", precio=25000)

    def test_activo_por_defecto(self):
        self.assertTrue(self.armazon.activo)

    def test_tiene_stock(self):
        self.assertFalse(self.armazon.tiene_stock())

        variante = ArmazonVariante.objects.create(armazon=self.armazon, color="Negro", talla="M", stock=0)
        self.assertFalse(self.armazon.tiene_stock())

        variante.stock = 3
        variante.save()
        self.assertTrue(self.armazon.tiene_stock())

    def formset(self, filas, guardada=None):
        """Formset de variantes, como al guardar la ficha del armazón.

        Si hay una variante guardada, llega en la primera fila, igual que en la ficha.
        """
        Formset = inlineformset_factory(Armazon, ArmazonVariante, form=ArmazonVarianteForm)
        datos = {"variantes-TOTAL_FORMS": len(filas), "variantes-INITIAL_FORMS": 1 if guardada else 0}
        if guardada:
            datos["variantes-0-id"] = guardada.pk
        for i, (color, talla) in enumerate(filas):
            datos.update({f"variantes-{i}-color": color, f"variantes-{i}-talla": talla, f"variantes-{i}-stock": 1})
        return Formset(datos, instance=self.armazon)

    def test_color_y_talla_se_normalizan(self):
        formset = self.formset([("  nEGRO ", " m ")])
        self.assertTrue(formset.is_valid())
        variante = formset.save()[0]
        self.assertEqual(variante.color, "Negro")
        self.assertEqual(variante.talla, "M")

    def test_variante_repetida_en_el_mismo_guardado(self):
        self.assertFalse(self.formset([("negro", "M"), ("Negro", "m")]).is_valid())

    def test_variante_ya_guardada_se_rechaza(self):
        guardada = ArmazonVariante.objects.create(armazon=self.armazon, color="Negro", talla="M", stock=1)
        self.assertFalse(self.formset([("Negro", "M"), (" negro", "m")], guardada).is_valid())

    def test_modelo_repetido_se_rechaza(self):
        with self.assertRaises(ValidationError):
            Armazon(modelo="Andes", tipo_uso="optico", precio=30000).full_clean()


class FotoArmazonPruebas(TestCase):
    """Validación de las fotos con un formulario, como al subirlas (HU35)."""

    def formulario(self, foto):
        """Formulario del modelo con datos válidos y la foto indicada."""
        Formulario = modelform_factory(Armazon, fields=["modelo", "tipo_uso", "precio", "foto"])
        datos = {"modelo": "Andes", "tipo_uso": "seguridad", "precio": 25000}
        return Formulario(datos, {"foto": foto})

    def imagen(self, nombre="foto.png", formato="PNG"):
        """Imagen real de 1 píxel."""
        contenido = BytesIO()
        Image.new("RGB", (1, 1)).save(contenido, formato)
        return SimpleUploadedFile(nombre, contenido.getvalue())

    def test_acepta_png_y_jpg(self):
        self.assertTrue(self.formulario(self.imagen()).is_valid())
        self.assertTrue(self.formulario(self.imagen("foto.jpg", "JPEG")).is_valid())

    def test_rechaza_otro_formato(self):
        formulario = self.formulario(self.imagen("foto.gif", "GIF"))
        self.assertIn("foto", formulario.errors)

    def test_rechaza_archivo_que_no_es_imagen(self):
        formulario = self.formulario(SimpleUploadedFile("foto.png", b"esto no es una imagen"))
        self.assertIn("foto", formulario.errors)

    def test_rechaza_foto_muy_pesada(self):
        with self.assertRaises(ValidationError):
            validar_tamano_foto(SimpleUploadedFile("foto.png", b"x" * (TAMANO_MAXIMO_MB * 1024 * 1024 + 1)))
