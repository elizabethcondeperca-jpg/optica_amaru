"""Rutas de los pedidos del cliente (Ciclo 2)."""

from django.urls import path

from . import views

app_name = "pedidos"

urlpatterns = [
    # Solicitar lentes en 3 pasos, firma y confirmación (HU08, HU05, HU09, HU14, HU15, HU24)
    path("solicitar/", views.solicitar_para_quien, name="solicitar"),
    path("solicitar/lente/", views.solicitar_lente, name="solicitar_lente"),
    path("solicitar/resumen/", views.solicitar_resumen, name="solicitar_resumen"),
    path("solicitar/firmar/", views.firmar_presupuesto, name="firmar"),
    path("solicitar/enviado/", views.pedido_enviado, name="enviado"),

    # Mis pedidos y estado de cada uno (HU13); decidir si la empresa rechaza (HU11)
    path("", views.mis_pedidos, name="mis_pedidos"),
    path("<str:numero>/", views.detalle_pedido, name="detalle"),
    path("<str:numero>/decidir/", views.decidir_rechazado, name="decidir"),
]
