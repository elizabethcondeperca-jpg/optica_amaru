"""Rutas de los pedidos: del cliente y del panel del personal (Ciclo 2)."""

from django.urls import path

from . import views, views_empresa, views_invitado, views_personal

app_name = "pedidos"

urlpatterns = [
    # Solicitar lentes en 3 pasos, firma y confirmación (HU08, HU05, HU09, HU14, HU15, HU24)
    path("solicitar/", views.solicitar_para_quien, name="solicitar"),
    path("solicitar/lente/", views.solicitar_lente, name="solicitar_lente"),
    path("solicitar/resumen/", views.solicitar_resumen, name="solicitar_resumen"),
    path("solicitar/firmar/", views.firmar_presupuesto, name="firmar"),
    path("solicitar/enviado/", views.pedido_enviado, name="enviado"),

    # Empresa sin convenio: un pedido con varios trabajadores y factura a la empresa
    path("solicitar/empresa/", views_empresa.pedido_empresa, name="empresa"),
    path("solicitar/empresa/resumen/", views_empresa.resumen_empresa, name="empresa_resumen"),

    # Modo invitado: pedir o revisar el estado sin crear una cuenta (HU32, HU39)
    # (van antes de "<str:numero>/" para que "invitado" no se lea como un número)
    path("invitado/", views_invitado.inicio_invitado, name="invitado"),
    path("invitado/estado/", views_invitado.consultar_estado, name="invitado_estado"),
    path("invitado/estado/<str:numero>/", views_invitado.estado_pedido, name="invitado_estado_pedido"),
    path("invitado/estado/<str:numero>/pago/", views_invitado.pago_invitado, name="invitado_pago"),
    path("invitado/pedido/", views_invitado.datos_pedido, name="invitado_pedido"),
    path("invitado/pedido/verificar/", views_invitado.verificar_correo, name="invitado_verificar"),
    path("invitado/pedido/lente/", views_invitado.lente_invitado, name="invitado_lente"),
    path("invitado/pedido/resumen/", views_invitado.resumen_invitado, name="invitado_resumen"),
    path("invitado/pedido/firmar/", views_invitado.firmar_invitado, name="invitado_firmar"),
    path("invitado/pedido/enviado/", views_invitado.enviado_invitado, name="invitado_enviado"),
    path("invitado/<str:numero>/receta/", views_invitado.receta_invitado, name="invitado_receta"),   # solo personal

    # Panel del personal: lista, detalle, acciones y orden de trabajo (HU10-HU12)
    # (van antes de "<str:numero>/" para que "personal" no se lea como un número)
    path("personal/", views_personal.lista_pedidos, name="personal_lista"),
    path("personal/<str:numero>/", views_personal.detalle_pedido, name="personal_detalle"),
    path("personal/<str:numero>/accion/", views_personal.accion_pedido, name="personal_accion"),
    path("personal/<str:numero>/orden/", views_personal.imprimir_orden, name="personal_orden"),

    # Mis pedidos y estado de cada uno (HU13); decidir si la empresa rechaza (HU11)
    path("", views.mis_pedidos, name="mis_pedidos"),
    path("<str:numero>/", views.detalle_pedido, name="detalle"),
    path("<str:numero>/decidir/", views.decidir_rechazado, name="decidir"),
    path("<str:numero>/imprimir/", views.imprimir_pedido, name="imprimir"),

    # Seña del 50 %: pagar en la óptica o subir el comprobante de transferencia
    path("<str:numero>/pago/", views.elegir_pago, name="pago"),
    path("<str:numero>/comprobante/", views.ver_comprobante, name="comprobante"),
]
