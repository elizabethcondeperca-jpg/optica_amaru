"""Pruebas del módulo personal."""

from django.test import TestCase
from django.urls import reverse


class PaginasPruebas(TestCase):
    """Las páginas del módulo cargan sin errores."""

    def test_paginas_responden(self):
        for nombre in "listado,nueva".split(","):
            with self.subTest(pagina=nombre):
                respuesta = self.client.get(reverse(f"personal:{nombre}"))
                self.assertEqual(respuesta.status_code, 200)
