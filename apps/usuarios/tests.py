"""Pruebas del módulo usuarios."""

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from urllib.parse import urlencode
from django.contrib.auth import SESSION_KEY

from django.conf import settings
from django.test import override_settings
from django.utils import timezone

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
            datos_personales_leidos_en=timezone.now(),
            datos_personales_version=settings.VERSION_AVISO_DATOS,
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
            "datos_personales": "ingresar",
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

class AvisoDatosPruebas(TestCase):
    """Pruebas del aviso obligatorio para clientes."""

    @classmethod
    def setUpTestData(cls):
        cls.usuario = Usuario.objects.create_user(
            username="12.345.678-5",
            email="aviso@ejemplo.cl",
            password="ClaveSegura123",
            first_name="Ana",
            last_name="Rojas",
            rol="cliente",
            tipo_cliente="particular",
            is_active=True,
        )

    def test_primer_ingreso_lleva_al_aviso(self):
        respuesta = self.client.post(
            reverse("usuarios:ingresar"),
            {
                "username": self.usuario.username,
                "password": "ClaveSegura123",
                "tipo_cliente": "particular",
            },
        )

        self.assertRedirects(
            respuesta,
            reverse("usuarios:datos_personales"),
        )

    def test_no_puede_saltar_el_aviso(self):
        self.client.force_login(self.usuario)

        respuesta = self.client.get(
            reverse("usuarios:inicio_cliente")
        )

        self.assertRedirects(
            respuesta,
            reverse("usuarios:datos_personales"),
        )

    def test_sin_casilla_no_guarda_confirmacion(self):
        self.client.force_login(self.usuario)

        respuesta = self.client.post(
            reverse("usuarios:datos_personales"),
            {"version_aviso": settings.VERSION_AVISO_DATOS},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn(
            "toma_conocimiento",
            respuesta.context["formulario"].errors,
        )

        self.usuario.refresh_from_db()
        self.assertIsNone(self.usuario.datos_personales_leidos_en)
        self.assertEqual(self.usuario.datos_personales_version, "")

    def test_confirmar_guarda_fecha_version_y_permite_menu(self):
        self.client.force_login(self.usuario)

        respuesta = self.client.post(
            reverse("usuarios:datos_personales"),
            {
                "toma_conocimiento": "on",
                "version_aviso": settings.VERSION_AVISO_DATOS,
            },
        )

        self.assertRedirects(
            respuesta,
            reverse("usuarios:inicio_cliente"),
        )

        self.usuario.refresh_from_db()
        self.assertIsNotNone(self.usuario.datos_personales_leidos_en)
        self.assertEqual(
            self.usuario.datos_personales_version,
            settings.VERSION_AVISO_DATOS,
        )

        # Volver al aviso no vuelve a exigirlo ni cambia la fecha.
        fecha = self.usuario.datos_personales_leidos_en

        respuesta = self.client.get(
            reverse("usuarios:datos_personales")
        )

        self.assertRedirects(
            respuesta,
            reverse("usuarios:inicio_cliente"),
        )

        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.datos_personales_leidos_en, fecha)

    def test_version_nueva_vuelve_a_exigir_el_aviso(self):
        self.usuario.datos_personales_leidos_en = timezone.now()
        self.usuario.datos_personales_version = settings.VERSION_AVISO_DATOS
        self.usuario.save()

        self.client.force_login(self.usuario)

        nueva_version = settings.VERSION_AVISO_DATOS + "-nueva"

        with override_settings(VERSION_AVISO_DATOS=nueva_version):
            respuesta = self.client.get(
                reverse("usuarios:inicio_cliente")
            )

            self.assertRedirects(
                respuesta,
                reverse("usuarios:datos_personales"),
            )

            # Una pestaña con el formulario antiguo no puede confirmar.
            respuesta = self.client.post(
                reverse("usuarios:datos_personales"),
                {
                    "toma_conocimiento": "on",
                    "version_aviso": self.usuario.datos_personales_version,
                },
            )

            self.assertEqual(respuesta.status_code, 200)
            self.assertIn(
                "version_aviso",
                respuesta.context["formulario"].errors,
            )

            self.usuario.refresh_from_db()
            self.assertNotEqual(
                self.usuario.datos_personales_version,
                nueva_version,
            )

    def test_personal_no_puede_confirmar_aviso_de_cliente(self):
        self.usuario.rol = "trabajador"
        self.usuario.save(update_fields=["rol"])
        self.client.force_login(self.usuario)

        ruta = reverse("usuarios:datos_personales")

        self.assertEqual(self.client.get(ruta).status_code, 403)
        self.assertEqual(
            self.client.post(
                ruta,
                {
                    "toma_conocimiento": "on",
                    "version_aviso": settings.VERSION_AVISO_DATOS,
                },
            ).status_code,
            403,
        )