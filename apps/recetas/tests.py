"""Pruebas de Mi receta (frontend con vista TEMPORAL)."""

from datetime import date

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse


class MiRecetaPruebas(TestCase):
    def setUp(self):
        self.cliente = get_user_model().objects.create_user(
            username="15.234.678-9", password="Cliente2026!", rol="cliente",
            tipo_cliente="particular", email="carlos@correo.cl")
        self.client.force_login(self.cliente)
        self.url = reverse("recetas:mi_receta")

    def subir(self, fecha, nombre="receta.pdf"):
        archivo = SimpleUploadedFile(nombre, b"%PDF-1.4 prueba", content_type="application/pdf")
        return self.client.post(self.url, {"archivo_receta": archivo, "fecha_emision": fecha})

    def test_sin_receta_muestra_para_subir(self):
        self.assertContains(self.client.get(self.url), "Aún no subes tu receta")

    def test_receta_reciente_queda_por_revisar(self):
        self.subir(date.today().isoformat())
        self.assertContains(self.client.get(self.url), "Por revisar")

    def test_receta_de_hace_mas_de_un_anio_queda_vencida(self):
        self.subir("2020-01-15")
        self.assertContains(self.client.get(self.url), "Vencida")

    def test_rechaza_formato_no_permitido(self):
        self.subir(date.today().isoformat(), nombre="receta.docx")
        self.assertNotIn("receta", self.client.session)
