"""Pruebas de los lotes y la autorización de descuento (HU28, HU37).

Usan el script de datos ficticios: esperan autorización, sin lote, OA-0011
(Empresa Vigente, 55.555.555-5) y OA-0012 (Minera Ejemplo, 77.777.777-7).
"""

from django.core import mail
from django.urls import reverse

from apps.pedidos.models import Lote
from apps.pedidos.tests import ConDatosDelScript, cuenta, guardado


class LotesPruebas(ConDatosDelScript):
    def setUp(self):
        super().setUp()
        self.trabajador = cuenta("22.222.222-2")
        self.gerente = cuenta("11.111.111-1")
        self.client.force_login(self.trabajador)

    def armar_lote(self, empresa, *pedidos):
        """Arma el lote y lo devuelve (el número lo da la base)."""
        self.client.force_login(self.trabajador)
        respuesta = self.client.post(reverse("lotes:lista"), {"empresa": empresa, "pedidos": list(pedidos)})
        lote = Lote.objects.latest("pk")
        self.assertRedirects(respuesta, reverse("lotes:detalle", args=[lote.numero]))
        return lote

    def enviar(self, lote):
        self.client.force_login(self.gerente)
        self.client.post(reverse("lotes:accion", args=[lote.numero]), {"accion": "enviar"})
        self.client.force_login(self.trabajador)

    def test_lista_agrupa_por_empresa(self):
        respuesta = self.client.get(reverse("lotes:lista"))
        self.assertContains(respuesta, "Armar lote de Empresa Vigente")
        self.assertContains(respuesta, "Armar lote de Minera Ejemplo")
        for numero in ("L-0001", "L-0002", "L-0003"):              # los respondidos del script
            self.assertContains(respuesta, numero)

    def test_armar_lote(self):
        lote = self.armar_lote("Empresa Vigente", "OA-0011")
        self.assertEqual(lote.estado, "por_revisar")
        self.assertEqual(guardado("OA-0011")["folio"], f"{lote.numero}/01")
        self.assertEqual(guardado("OA-0011")["lote"], lote.numero)
        self.assertEqual(guardado("OA-0011")["historial"][-1]["texto"], f"Agregado al lote {lote.numero}")

    def test_no_mezcla_empresas(self):
        lote = self.armar_lote("Empresa Vigente", "OA-0011", "OA-0012")
        self.assertEqual([p.numero for p in lote.pedidos.all()], ["OA-0011"])
        self.assertEqual(guardado("OA-0012")["lote"], "")

    def test_solo_la_gerente_envia(self):
        lote = self.armar_lote("Empresa Vigente", "OA-0011")
        url = reverse("lotes:accion", args=[lote.numero])
        self.assertEqual(self.client.post(url, {"accion": "enviar"}).status_code, 403)
        self.enviar(lote)
        lote.refresh_from_db()
        self.assertEqual((lote.estado, lote.enviado_por), ("enviado", "Gerente Prueba"))

    def test_respuestas_de_la_empresa(self):
        vigente = self.armar_lote("Empresa Vigente", "OA-0011")
        minera = self.armar_lote("Minera Ejemplo", "OA-0012")
        self.enviar(vigente)
        self.enviar(minera)
        self.client.post(reverse("lotes:accion", args=[vigente.numero]),
                         {"accion": "responder", "pedido": "OA-0011", "respuesta": "autorizado"})
        self.client.post(reverse("lotes:accion", args=[minera.numero]),
                         {"accion": "responder", "pedido": "OA-0012", "respuesta": "rechazado"})
        self.assertEqual(guardado("OA-0011")["estado"], "recibido")
        self.assertEqual(guardado("OA-0011")["historial"][-1]["estado"], "autorizado")
        self.assertEqual(guardado("OA-0012")["estado"], "rechazado")
        vigente.refresh_from_db()
        self.assertEqual(vigente.estado, "respondido")
        # HU19: solo el no autorizado recibe correo, con el enlace para decidir
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [cuenta("77.777.777-7").email])
        self.assertIn("OA-0012", mail.outbox[0].subject)
        self.assertIn("Minera Ejemplo no autorizó", mail.outbox[0].body)
        self.assertIn(reverse("pedidos:detalle", args=["OA-0012"]), mail.outbox[0].body)

    def test_quitar_el_ultimo_pedido_borra_el_lote(self):
        lote = self.armar_lote("Empresa Vigente", "OA-0011")
        self.client.post(reverse("lotes:accion", args=[lote.numero]), {"accion": "quitar", "pedido": "OA-0011"})
        self.assertEqual(guardado("OA-0011")["lote"], "")
        self.assertFalse(Lote.objects.filter(pk=lote.pk).exists())

    def test_pdf_y_autorizacion(self):
        respuesta = self.client.get(reverse("lotes:imprimir", args=["L-0003"]))
        self.assertContains(respuesta, "Autorización de descuento por planilla", count=1)     # un pedido: OA-0006
        autorizacion = self.client.get(reverse("lotes:autorizacion", args=["OA-0011"]))
        self.assertContains(autorizacion, "55.555.555-5")
        self.assertContains(autorizacion, "Empresa Vigente")
        # Un pedido particular no tiene autorización de descuento
        self.assertEqual(self.client.get(reverse("lotes:autorizacion", args=["OA-0013"])).status_code, 404)
