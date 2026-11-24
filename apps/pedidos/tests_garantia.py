"""Pruebas de garantía y reclamos (HU17, HU38)."""

import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from . import opciones
from .models import Pedido, Garantia

class GarantiaPruebas(TestCase):
    def setUp(self):
        carpeta = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, carpeta, ignore_errors=True)

        ajuste = override_settings(MEDIA_ROOT=carpeta)
        ajuste.enable()
        self.addCleanup(ajuste.disable)

        Usuario = get_user_model()

        self.cliente = Usuario.objects.create_user(
            username="33.333.333-3",
            password="x",
            rol="cliente",
            tipo_cliente="particular",
            email="c@correo.cl",
            first_name="Ana",
        )

        self.trabajador = Usuario.objects.create_user(
            username="22.222.222-2",
            password="x",
            rol="trabajador",
            email="t@optica.cl",
            first_name="Luis",
        )

        # Pedido real registrado en la base de datos.
        self.pedido = Pedido.objects.create(
            cliente=self.cliente,
            tipo_cliente="particular",
            cristal="monofocal",
            plazo="5 días hábiles",
            total=50000,
            metodo_firma="dibujo",
            estado="retirado",
        )

        self.numero = self.pedido.numero


    def reclamar(self, **cambios):
        self.client.force_login(self.cliente)
        datos = {"pedido": self.numero, "motivo": "Cristal rayado o dañado",
                 "detalle": "Se rayó el cristal derecho sin golpes.", **cambios}
        return self.client.post(reverse("pedidos:nueva_garantia"), datos)

    def accion(self, numero, **datos):
        self.client.force_login(self.trabajador)
        return self.client.post(reverse("pedidos:personal_garantia", args=[numero]), datos)

    def test_el_cliente_hace_un_reclamo_con_foto(self):
        foto = SimpleUploadedFile("foto.jpg", b"\xff\xd8\xff prueba", content_type="image/jpeg")
        self.assertRedirects(self.reclamar(foto=foto), reverse("pedidos:mis_garantias"))
        # El número lo da la base (en MariaDB no vuelve atrás entre pruebas)
        numero = Garantia.objects.get(pedido=self.pedido).numero
        respuesta = self.client.get(reverse("pedidos:mis_garantias"))
        self.assertContains(respuesta, numero)
        self.assertContains(respuesta, "Recibida")
        self.assertEqual(self.client.get(reverse("pedidos:garantia_foto", args=[numero])).status_code, 200)

    def test_sin_detalle_no_se_guarda(self):
        self.assertContains(self.reclamar(detalle="malo"), "Cuéntanos un poco más")

    def test_solo_pedidos_retirados(self):
        self.pedido.estado = "listo"
        self.pedido.save(update_fields=["estado"])

        self.client.force_login(self.cliente)

        respuesta = self.client.get(
            reverse("pedidos:nueva_garantia")
        )

        self.assertContains(
            respuesta,
            "lentes que ya retiraste"
        )


    def test_seguimiento_con_el_laboratorio(self):
        self.reclamar()

        garantia = Garantia.objects.get(pedido=self.pedido)

        self.accion(garantia.numero, accion="revisar")
        self.accion(
            garantia.numero,
            accion="laboratorio",
            laboratorio=opciones.LABORATORIOS[0],
        )

        garantia.refresh_from_db()
        self.assertEqual(garantia.estado, "en_laboratorio")

        self.accion(
            garantia.numero,
            accion="resolver",
            accion_realizada="Cambio de cristales",
            respuesta="Listos para retirar.",
        )

        garantia.refresh_from_db()

        self.assertEqual(garantia.estado, "resuelta")

        ultimo = garantia.historial.last()
        self.assertEqual(ultimo.responsable, "Luis")

        self.client.force_login(self.cliente)

        self.assertContains(
            self.client.get(reverse("pedidos:mis_garantias")),
            "Listos para retirar.",
        )



    def test_rechazar_pide_explicacion(self):
        self.reclamar()

        garantia = Garantia.objects.get(pedido=self.pedido)

        self.accion(garantia.numero, accion="revisar")

        self.accion(
            garantia.numero,
            accion="rechazar",
            respuesta="",
        )

        garantia.refresh_from_db()
        self.assertEqual(garantia.estado, "en_revision")

        self.accion(
            garantia.numero,
            accion="rechazar",
            respuesta="El daño es por un golpe.",
        )

        garantia.refresh_from_db()
        self.assertEqual(garantia.estado, "rechazada")


    def test_el_cliente_no_entra_al_panel(self):
        self.client.force_login(self.cliente)
        self.assertEqual(self.client.get(reverse("pedidos:personal_garantias")).status_code, 403)

    def test_otro_cliente_no_ve_la_foto(self):
        foto = SimpleUploadedFile(
            "foto.jpg",
            b"\xff\xd8\xff prueba",
            content_type="image/jpeg",
        )

        self.reclamar(foto=foto)
        garantia = Garantia.objects.get(pedido=self.pedido)

        otro = get_user_model().objects.create_user(
            username="44.444.444-4",
            password="x",
            rol="cliente",
            tipo_cliente="particular",
            email="o@o.cl",
        )

        self.client.force_login(otro)

        respuesta = self.client.get(
            reverse("pedidos:garantia_foto", args=[garantia.numero])
        )

        self.assertEqual(respuesta.status_code, 404)

    def test_panel_lista_y_detalle(self):
        self.assertRedirects(
            self.reclamar(),
            reverse("pedidos:mis_garantias"),
        )

        garantia = Garantia.objects.get(pedido=self.pedido)

        self.client.force_login(self.trabajador)

        respuesta_lista = self.client.get(
            reverse("pedidos:personal_garantias")
        )

        self.assertContains(
            respuesta_lista,
            garantia.numero,
        )

        respuesta_detalle = self.client.get(
            reverse(
                "pedidos:personal_garantia",
                args=[garantia.numero],
            )
        )

        self.assertContains(
            respuesta_detalle,
            "Empezar la revisión",
        )
