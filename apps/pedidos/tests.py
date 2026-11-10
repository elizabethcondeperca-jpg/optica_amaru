"""Pruebas de solicitar lentes (Ciclo 2 · frontend con vistas TEMPORALES)."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.catalogo.models import Armazon, ArmazonVariante
from apps.convenios.models import Convenio


class ClienteConConvenio(TestCase):
    """Datos comunes: un cliente con convenio y un armazón con stock."""

    def setUp(self):
        Usuario = get_user_model()
        self.convenio = Convenio.objects.create(empresa="Minera Norte", codigo="MINERA-2026", vigente_hasta="2030-12-31")
        self.cliente = Usuario.objects.create_user(
            username="15.234.678-9", password="Cliente2026!", rol="cliente", tipo_cliente="convenio",
            convenio=self.convenio, first_name="Carlos", last_name="Rojas", email="carlos@correo.cl",
        )
        self.cliente.datos_personales_leidos_en = "2026-11-01T10:00:00Z"
        self.cliente.save()
        self.armazon = Armazon.objects.create(modelo="Steelpro Spy", tipo_uso="seguridad", precio=25000)
        ArmazonVariante.objects.create(armazon=self.armazon, color="Negro", talla="M", stock=3)


class SolicitarLentesPruebas(ClienteConConvenio):
    """El cliente recorre los pasos y llega a la confirmación."""

    def test_personal_no_entra(self):
        trabajador = get_user_model().objects.create_user(
            username="12.345.678-5", password="clave12345", rol="trabajador", email="t@correo.cl")
        self.client.force_login(trabajador)
        self.assertEqual(self.client.get(reverse("pedidos:solicitar")).status_code, 403)

    def test_sin_sesion_va_al_ingreso(self):
        respuesta = self.client.get(reverse("pedidos:solicitar"))
        self.assertEqual(respuesta.status_code, 302)

    def test_recorrido_completo_con_convenio(self):
        self.client.force_login(self.cliente)
        # Desde el catálogo, con el armazón elegido
        self.assertEqual(self.client.get(reverse("pedidos:solicitar") + f"?armazon={self.armazon.pk}").status_code, 200)
        r = self.client.post(reverse("pedidos:solicitar"), {"beneficiario": "titular", "receta": "subir"})
        self.assertRedirects(r, reverse("pedidos:solicitar_lente"))
        self.assertContains(self.client.get(reverse("pedidos:solicitar_lente")), "Steelpro Spy")
        r = self.client.post(reverse("pedidos:solicitar_lente"),
                             {"color": "Negro", "talla": "M", "cristal": "monofocal", "tratamientos": ["antirreflejo"]})
        self.assertRedirects(r, reverse("pedidos:solicitar_resumen"))
        resumen = self.client.get(reverse("pedidos:solicitar_resumen"))
        # 25.000 + 29.990 + 14.990 = 69.980; cubre 50 % = 34.990
        self.assertContains(resumen, "$69.980")
        self.assertContains(resumen, "Cubre Minera Norte")
        r = self.client.post(reverse("pedidos:solicitar_resumen"), {"cuotas": "3", "mes_inicio": "Diciembre 2026"})
        self.assertRedirects(r, reverse("pedidos:firmar"))
        self.assertEqual(self.client.get(reverse("pedidos:firmar")).status_code, 200)
        r = self.client.post(reverse("pedidos:firmar"), {"metodo": "dibujo", "firma": "x", "acepto": "on"})
        self.assertRedirects(r, reverse("pedidos:enviado"))
        self.assertContains(self.client.get(reverse("pedidos:enviado")), "Por autorizar")

    def test_sin_receta_no_avanza(self):
        self.client.force_login(self.cliente)
        r = self.client.post(reverse("pedidos:solicitar"), {"beneficiario": "titular", "receta": "sin_receta"})
        self.assertRedirects(r, reverse("pedidos:solicitar"))

    def test_sin_armazon_invita_al_catalogo(self):
        self.client.force_login(self.cliente)
        self.assertContains(self.client.get(reverse("pedidos:solicitar_lente")), "Ir al catálogo")


class MisPedidosPruebas(ClienteConConvenio):
    """Después de firmar, el pedido aparece en "Mis pedidos" con su estado."""

    def enviar_pedido(self):
        self.client.force_login(self.cliente)
        self.client.get(reverse("pedidos:solicitar") + f"?armazon={self.armazon.pk}")
        self.client.post(reverse("pedidos:solicitar"), {"beneficiario": "titular", "receta": "subir"})
        self.client.post(reverse("pedidos:solicitar_lente"), {"color": "Negro", "talla": "M", "cristal": "monofocal"})
        self.client.post(reverse("pedidos:solicitar_resumen"), {"cuotas": "2", "mes_inicio": "Enero 2027"})
        self.client.post(reverse("pedidos:firmar"), {"metodo": "dibujo", "firma": "x", "acepto": "on"})

    def test_sin_pedidos(self):
        self.client.force_login(self.cliente)
        self.assertContains(self.client.get(reverse("pedidos:mis_pedidos")), "Aún no tienes pedidos")

    def test_pedido_en_la_lista_y_detalle(self):
        self.enviar_pedido()
        self.assertContains(self.client.get(reverse("pedidos:mis_pedidos")), "OA-0001")
        detalle = self.client.get(reverse("pedidos:detalle", args=["OA-0001"]))
        self.assertContains(detalle, "Esperando la autorización de Minera Norte")
        self.assertContains(detalle, "Autorizado por tu empresa")

    def test_rechazado_pagar_total(self):
        self.enviar_pedido()
        pedidos = self.client.session["pedidos"]
        pedidos[0]["estado"] = "rechazado"
        sesion = self.client.session
        sesion["pedidos"] = pedidos
        sesion.save()
        self.assertContains(self.client.get(reverse("pedidos:detalle", args=["OA-0001"])), "Pagar el 100 %")
        self.client.post(reverse("pedidos:decidir", args=["OA-0001"]), {"decision": "pagar_total"})
        self.assertEqual(self.client.session["pedidos"][0]["estado"], "en_laboratorio")

    def test_pedido_que_no_existe(self):
        self.client.force_login(self.cliente)
        self.assertEqual(self.client.get(reverse("pedidos:detalle", args=["OA-9999"])).status_code, 404)
