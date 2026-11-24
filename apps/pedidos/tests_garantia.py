"""Pruebas de garantía y reclamos (HU17, HU38)."""

import shutil
import tempfile
from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import opciones
from .models import Pedido, Garantia, PoliticaGarantia, Retiro
from .views_garantia import _hace_meses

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

        self.retiro = Retiro.objects.create(pedido=self.pedido, quien="titular", nombre="Ana", rut="33.333.333-3",
                                            metodo="dibujo", responsable="Luis")
        self.numero = self.pedido.numero

    def retirado_hace(self, dias):
        Retiro.objects.filter(pk=self.retiro.pk).update(fecha=timezone.now() - timedelta(days=dias))

    def test_hace_meses(self):
        self.assertEqual(_hace_meses(datetime(2026, 8, 31), 6), datetime(2026, 2, 28))
        self.assertEqual(_hace_meses(datetime(2026, 3, 15), 6), datetime(2025, 9, 15))
        self.assertEqual(_hace_meses(datetime(2026, 6, 10), 6), datetime(2025, 12, 10))

    def test_dentro_de_los_6_meses_se_puede_reclamar(self):
        self.retirado_hace(170)
        self.assertRedirects(self.reclamar(), reverse("pedidos:mis_garantias"))

    def test_pasados_los_6_meses_no_se_puede_reclamar(self):
        self.retirado_hace(200)
        self.assertContains(self.reclamar(), "lentes que ya retiraste")
        self.assertFalse(Garantia.objects.exists())

    def test_el_cliente_ve_las_garantias_de_la_optica(self):
        PoliticaGarantia.objects.create(nombre="Armazón", cobertura="Soldaduras y bisagras.", meses=12)
        PoliticaGarantia.objects.create(nombre="Antigua", cobertura="x", meses=24, activa=False)
        self.client.force_login(self.cliente)
        respuesta = self.client.get(reverse("pedidos:mis_garantias"))
        self.assertContains(respuesta, "Soldaduras y bisagras.")
        self.assertNotContains(respuesta, "Antigua")
        self.assertEqual(respuesta.context["meses"], 12)

    def test_una_garantia_mas_larga_alarga_el_plazo(self):
        self.retirado_hace(300)
        self.assertContains(self.reclamar(), "lentes que ya retiraste")         # con la de 6 meses
        PoliticaGarantia.objects.create(nombre="Armazón", cobertura="Soldaduras.", meses=12)
        self.assertRedirects(self.reclamar(), reverse("pedidos:mis_garantias"))

    def test_muestra_la_fecha_del_retiro(self):
        self.retirado_hace(10)
        fecha = timezone.localtime(Retiro.objects.get(pk=self.retiro.pk).fecha).strftime("%d/%m/%Y")
        self.client.force_login(self.cliente)
        self.assertContains(self.client.get(reverse("pedidos:nueva_garantia")), fecha)
        self.reclamar()
        numero = Garantia.objects.get(pedido=self.pedido).numero
        self.client.force_login(self.trabajador)
        self.assertContains(self.client.get(reverse("pedidos:personal_garantia", args=[numero])), f"Retirado el {fecha}")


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
            laboratorio=opciones.laboratorios()[0],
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
