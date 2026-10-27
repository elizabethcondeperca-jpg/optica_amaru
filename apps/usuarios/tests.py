"""Pruebas del módulo usuarios."""

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Usuario
from .validadores import calcular_digito_verificador, formatear_rut, validar_rut


class RutPruebas(TestCase):
    """Pruebas del RUT chileno."""

    def test_digito_verificador(self):
        self.assertEqual(calcular_digito_verificador("11111111"), "1")
        self.assertEqual(calcular_digito_verificador("12345678"), "5")

    def test_formatear_rut(self):
        self.assertEqual(formatear_rut("123456785"), "12.345.678-5")
        self.assertEqual(formatear_rut("12.345.678-5"), "12.345.678-5")

    def test_rut_valido(self):
        validar_rut("12.345.678-5")  # No debe dar error

    def test_rut_invalido(self):
        with self.assertRaises(ValidationError):
            validar_rut("12.345.678-9")


class UsuarioPruebas(TestCase):
    """Pruebas del modelo Usuario."""

    def test_rut_se_guarda_con_formato(self):
        usuario = Usuario.objects.create_user(username="123456785", email="cliente@correo.cl",
                                              password="ClaveSegura123")
        self.assertEqual(usuario.username, "12.345.678-5")
        self.assertEqual(usuario.rol, "cliente")

    def test_superusuario_es_gerente(self):
        gerente = Usuario.objects.create_superuser(username="11111111-1", email="gerente@correo.cl",
                                                   password="ClaveSegura123")
        self.assertEqual(gerente.rol, "gerente")


class PaginasPruebas(TestCase):
    """Las páginas cargan sin errores."""

    def test_paginas_responden(self):
        nombres = ["ingresar", "ingresar_personal", "registro", "verificar_correo",
                   "recuperar_contrasena", "nueva_contrasena", "datos_personales",
                   "inicio_cliente", "inicio_trabajador", "inicio_gerencia"]
        for nombre in nombres:
            respuesta = self.client.get(reverse("usuarios:" + nombre))
            self.assertEqual(respuesta.status_code, 200, nombre)

    def test_bienvenida_solo_la_primera_vez(self):
        primera = self.client.get(reverse("usuarios:ingresar"))
        segunda = self.client.get(reverse("usuarios:ingresar"))
        self.assertContains(primera, 'class="bienvenida"')
        self.assertNotContains(segunda, 'class="bienvenida"')

    def test_ingreso_temporal_lleva_al_menu(self):
        respuesta = self.client.post(reverse("usuarios:ingresar"), {"tipo_cliente": "convenio"})
        self.assertRedirects(respuesta, reverse("usuarios:inicio_cliente"))
