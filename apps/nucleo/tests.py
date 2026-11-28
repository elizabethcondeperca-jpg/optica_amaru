"""Pruebas del núcleo."""

from django.test import TestCase
from django.urls import reverse


class RedireccionInicioPruebas(TestCase):
    """La ruta /inicio/ envía al inicio de sesión si no hay sesión iniciada."""

    def test_sin_sesion_va_a_ingresar(self):
        respuesta = self.client.get(reverse("nucleo:inicio"))
        self.assertRedirects(respuesta, reverse("usuarios:ingresar"))


class FranjaYAcercaPruebas(TestCase):
    """La franja de abajo sale en todas las páginas y lleva a Acerca de."""

    def test_la_franja_sale_aunque_la_pagina_no_tenga_pie(self):
        # El ingreso no tiene pie propio, pero la franja igual aparece
        respuesta = self.client.get(reverse("usuarios:ingresar"))
        self.assertContains(respuesta, 'class="creditos"')
        self.assertContains(respuesta, "Desarrollado por")
        self.assertContains(respuesta, "Grupo JEG")
        self.assertContains(respuesta, reverse("nucleo:acerca"))

    def test_acerca_de_se_abre_sin_sesion(self):
        respuesta = self.client.get(reverse("nucleo:acerca"))
        self.assertEqual(respuesta.status_code, 200)
        for texto in ("Qué puedes hacer", "Para quién es", "Tus datos", "Ley N° 21.719"):
            self.assertContains(respuesta, texto)
        self.assertContains(respuesta, "Desarrollada por Grupo JEG")
