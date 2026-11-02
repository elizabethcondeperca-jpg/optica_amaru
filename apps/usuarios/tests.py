"""Pruebas del módulo usuarios."""

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from urllib.parse import urlencode
from django.contrib.auth import SESSION_KEY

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
    """Pruebas de páginas, autenticación y acceso según el rol."""

    CLAVE = "ClaveSegura123"

    @classmethod
    def setUpTestData(cls):
        """Prepara las cuentas que utilizarán las pruebas."""
        cls.cliente = Usuario.objects.create_user(
            username="12.345.678-5",
            email="cliente@ejemplo.cl",
            password=cls.CLAVE,
            first_name="Ana",
            last_name="Rojas",
            rol="cliente",
            tipo_cliente="particular",
            is_active=True,
        )

        cls.trabajador = Usuario.objects.create_user(
            username="22.222.222-2",
            email="trabajador@ejemplo.cl",
            password=cls.CLAVE,
            first_name="Pedro",
            last_name="Soto",
            rol="trabajador",
            is_active=True,
        )

        cls.gerente = Usuario.objects.create_user(
            username="11.111.111-1",
            email="gerente@ejemplo.cl",
            password=cls.CLAVE,
            first_name="Laura",
            last_name="Díaz",
            rol="gerente",
            is_active=True,
        )

    def test_paginas_publicas_responden(self):
        nombres = [
            "ingresar",
            "ingresar_personal",
            "registro",
            "verificar_correo",
            "recuperar_contrasena",
            "nueva_contrasena",
            "datos_personales",
        ]

        for nombre in nombres:
            with self.subTest(pagina=nombre):
                respuesta = self.client.get(
                    reverse("usuarios:" + nombre)
                )
                self.assertEqual(respuesta.status_code, 200)

    def test_bienvenida_cada_vez(self):
        primera = self.client.get(reverse("usuarios:ingresar"))
        segunda = self.client.get(reverse("usuarios:ingresar"))

        self.assertContains(primera, 'class="bienvenida"')
        self.assertContains(segunda, 'class="bienvenida"')

    def test_paneles_sin_sesion_redirigen_al_ingreso(self):
        destinos = {
            "inicio_cliente": "ingresar",
            "inicio_trabajador": "ingresar_personal",
            "inicio_gerencia": "ingresar_personal",
        }

        for panel, ingreso in destinos.items():
            with self.subTest(panel=panel):
                ruta_panel = reverse("usuarios:" + panel)
                ruta_ingreso = reverse("usuarios:" + ingreso)

                parametros = urlencode(
                    {"next": ruta_panel},
                    safe="/",
                )

                respuesta = self.client.get(ruta_panel)

                self.assertRedirects(
                    respuesta,
                    f"{ruta_ingreso}?{parametros}",
                )

    def test_ingreso_cliente_con_rut_en_distintos_formatos(self):
        formatos = [
            "12.345.678-5",
            "12345678-5",
            "123456785",
        ]

        for rut in formatos:
            with self.subTest(rut=rut):
                self.client.logout()

                respuesta = self.client.post(
                    reverse("usuarios:ingresar"),
                    {
                        "tipo_cliente": "particular",
                        "username": rut,
                        "password": self.CLAVE,
                    },
                )

                self.assertRedirects(
                    respuesta,
                    reverse("usuarios:inicio_cliente"),
                )
                self.assertEqual(
                    self.client.session[SESSION_KEY],
                    str(self.cliente.pk),
                )

    def test_ingreso_cliente_rechaza_datos_incorrectos(self):
        casos = [
            {
                "tipo_cliente": "particular",
                "username": self.cliente.username,
                "password": "Incorrecta",
            },
            {
                # RUT válido, pero sin una cuenta registrada.
                "tipo_cliente": "particular",
                "username": "44.444.444-4",
                "password": self.CLAVE,
            },
            {
                # La cuenta existe, pero su tipo es particular.
                "tipo_cliente": "convenio",
                "username": self.cliente.username,
                "password": self.CLAVE,
            },
        ]

        for numero, datos in enumerate(casos):
            with self.subTest(caso=numero):
                self.client.logout()

                respuesta = self.client.post(
                    reverse("usuarios:ingresar"),
                    datos,
                )

                self.assertContains(
                    respuesta,
                    "No pudimos iniciar sesión",
                    status_code=200,
                )
                self.assertNotIn(SESSION_KEY, self.client.session)

    def test_ingreso_sin_credenciales_no_abre_sesion(self):
        respuesta = self.client.post(
            reverse("usuarios:ingresar"),
            {"tipo_cliente": "convenio"},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.context["formulario"].errors)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_ingreso_personal_redirige_segun_rol(self):
        casos = [
            (self.trabajador, "inicio_trabajador"),
            (self.gerente, "inicio_gerencia"),
        ]

        for usuario, panel in casos:
            with self.subTest(rol=usuario.rol):
                self.client.logout()

                respuesta = self.client.post(
                    reverse("usuarios:ingresar_personal"),
                    {
                        "username": usuario.username,
                        "password": self.CLAVE,
                    },
                )

                self.assertRedirects(
                    respuesta,
                    reverse("usuarios:" + panel),
                )
                self.assertEqual(
                    self.client.session[SESSION_KEY],
                    str(usuario.pk),
                )

    def test_ingreso_personal_rechaza_clave_incorrecta(self):
        respuesta = self.client.post(
            reverse("usuarios:ingresar_personal"),
            {
                "username": self.trabajador.username,
                "password": "Incorrecta",
            },
        )

        self.assertContains(
            respuesta,
            "No pudimos iniciar sesión",
            status_code=200,
        )
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_cuentas_inactivas_no_ingresan(self):
        casos = [
            (self.cliente, "ingresar"),
            (self.trabajador, "ingresar_personal"),
            (self.gerente, "ingresar_personal"),
        ]

        for usuario, ingreso in casos:
            with self.subTest(rol=usuario.rol):
                self.client.logout()

                usuario.is_active = False
                usuario.save(update_fields=["is_active"])

                datos = {
                    "username": usuario.username,
                    "password": self.CLAVE,
                }

                if usuario.rol == "cliente":
                    datos["tipo_cliente"] = usuario.tipo_cliente

                respuesta = self.client.post(
                    reverse("usuarios:" + ingreso),
                    datos,
                )

                self.assertContains(
                    respuesta,
                    "No pudimos iniciar sesión",
                    status_code=200,
                )
                self.assertNotIn(SESSION_KEY, self.client.session)

    def test_formularios_rechazan_roles_ajenos(self):
        casos = [
            (self.cliente, "ingresar_personal"),
            (self.trabajador, "ingresar"),
            (self.gerente, "ingresar"),
        ]

        for usuario, ingreso in casos:
            with self.subTest(rol=usuario.rol, ingreso=ingreso):
                self.client.logout()

                respuesta = self.client.post(
                    reverse("usuarios:" + ingreso),
                    {
                        "username": usuario.username,
                        "password": self.CLAVE,
                        "tipo_cliente": "particular",
                    },
                )

                self.assertContains(
                    respuesta,
                    "No pudimos iniciar sesión",
                    status_code=200,
                )
                self.assertNotIn(SESSION_KEY, self.client.session)

    def test_paneles_permiten_solo_el_rol_correspondiente(self):
        casos = [
            (self.cliente, "inicio_cliente"),
            (self.trabajador, "inicio_trabajador"),
            (self.gerente, "inicio_gerencia"),
        ]

        paneles = [
            "inicio_cliente",
            "inicio_trabajador",
            "inicio_gerencia",
        ]

        for usuario, panel_permitido in casos:
            self.client.force_login(usuario)

            for panel in paneles:
                with self.subTest(rol=usuario.rol, panel=panel):
                    respuesta = self.client.get(
                        reverse("usuarios:" + panel)
                    )

                    esperado = 200 if panel == panel_permitido else 403
                    self.assertEqual(respuesta.status_code, esperado)

    def test_salir_requiere_post_y_cierra_la_sesion(self):
        self.client.force_login(self.cliente)

        respuesta_get = self.client.get(reverse("usuarios:salir"))

        self.assertEqual(respuesta_get.status_code, 405)
        self.assertIn(SESSION_KEY, self.client.session)

        respuesta_post = self.client.post(reverse("usuarios:salir"))

        self.assertRedirects(
            respuesta_post,
            reverse("usuarios:ingresar"),
        )
        self.assertNotIn(SESSION_KEY, self.client.session)
