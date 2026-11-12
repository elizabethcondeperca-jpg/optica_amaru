"""Pruebas de Mi receta (frontend con vista TEMPORAL)."""

from datetime import date

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.pedidos import temporal
from apps.pedidos.tests import ConDatosTemporales


class MiRecetaPruebas(ConDatosTemporales):
    def setUp(self):
        super().setUp()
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
        self.assertIsNone(temporal.receta_del_cliente("15.234.678-9"))


class RecetasPorRevisarPruebas(ConDatosTemporales):
    """La óptica revisa la fecha: revisada o vencida (HU06)."""

    def setUp(self):
        super().setUp()
        self.trabajador = get_user_model().objects.create_user(
            username="12.345.678-5", password="clave12345", rol="trabajador",
            first_name="Luis", last_name="Flores", email="t@correo.cl")
        self.client.force_login(self.trabajador)

    def test_lista_las_pendientes(self):
        respuesta = self.client.get(reverse("recetas:por_revisar"))
        self.assertContains(respuesta, "Ana Gutiérrez Soto")
        self.assertContains(respuesta, "Marcar vencida")       # la de Marta tiene más de un año

    def test_marcar_revisada(self):
        self.client.post(reverse("recetas:marcar", args=["19.654.872-6"]), {"estado": "revisada"})
        receta = temporal.receta_del_cliente("19.654.872-6")
        self.assertEqual(receta["estado"], "revisada")
        self.assertEqual(receta["revisada_por"], "Luis Flores")

    def test_no_se_puede_dar_por_revisada_una_vencida(self):
        self.client.post(reverse("recetas:marcar", args=["13.567.842-2"]), {"estado": "revisada"})
        self.assertEqual(temporal.receta_del_cliente("13.567.842-2")["estado"], "por_revisar")
