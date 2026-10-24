"""Pruebas del módulo de usuarios."""

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Usuario
from .validadores import calcular_digito_verificador, formatear_rut, validar_rut


class ValidacionRutPruebas(TestCase):
    """Pruebas del RUT chileno."""

    def test_digito_verificador(self):
        self.assertEqual(calcular_digito_verificador("11111111"), "1")
        self.assertEqual(calcular_digito_verificador("12345678"), "5")

    def test_formatear_rut(self):
        self.assertEqual(formatear_rut("123456785"), "12.345.678-5")
        self.assertEqual(formatear_rut("12.345.678-5"), "12.345.678-5")

    def test_rut_valido(self):
        validar_rut("12.345.678-5")  # No debe lanzar error

    def test_rut_invalido(self):
        with self.assertRaises(ValidationError):
            validar_rut("12.345.678-9")


class ModeloUsuarioPruebas(TestCase):
    """Pruebas del modelo Usuario."""

    def test_crear_usuario_con_rut(self):
        usuario = Usuario.objects.create_user(rut="123456785", email="cliente@correo.cl", password="ClaveSegura123")
        self.assertEqual(usuario.rut, "12.345.678-5")
        self.assertTrue(usuario.es_cliente)

    def test_crear_superusuario_es_gerente(self):
        gerente = Usuario.objects.create_superuser(rut="11111111-1", email="gerente@correo.cl", password="ClaveSegura123")
        self.assertTrue(gerente.es_personal)


class PaginasPruebas(TestCase):
    """Las páginas del frontend cargan sin errores."""

    def test_paginas_responden(self):
        nombres = ["ingresar", "ingresar_personal", "registro", "datos_personales",
                   "inicio_cliente", "inicio_trabajador", "inicio_gerencia"]
        for nombre in nombres:
            with self.subTest(pagina=nombre):
                respuesta = self.client.get(reverse(f"usuarios:{nombre}"))
                self.assertEqual(respuesta.status_code, 200)
