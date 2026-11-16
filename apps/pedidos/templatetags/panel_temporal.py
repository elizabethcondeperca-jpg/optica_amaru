"""Contadores del panel del personal (TEMPORAL).

Uso en una plantilla:
    {% load panel_temporal %}
    {% pendientes_personal as pendientes %}
    {{ pendientes.por_atender }} pedidos por atender

Se hizo como etiqueta para no tocar las vistas de inicio (apps/usuarios).
PENDIENTE (backend · Jorge): calcularlos en inicio_trabajador e
inicio_gerencia con el ORM y borrar este archivo.
"""

from django import template

from apps.pedidos import temporal
from apps.recetas.models import Receta

register = template.Library()


@register.simple_tag
def senas_pendientes(usuario):
    """Pedidos del cliente que esperan la seña del 50 % (aviso en Inicio y en el menú)."""
    if not usuario.is_authenticated:
        return 0
    return temporal.senas_pendientes(usuario.username)


@register.simple_tag
def pendientes_personal():
    datos = temporal.leer()
    pedidos = datos["pedidos"]
    return {
        "por_atender": sum(1 for p in pedidos if p["estado"] in ("recibido", "en_laboratorio")),
        "listos": sum(1 for p in pedidos if p["estado"] == "listo"),
        "sin_lote": sum(1 for p in pedidos if p["estado"] == "por_autorizar" and not p.get("lote")),
        "recetas": Receta.objects.filter(estado="por_revisar").count(),      # HU06: ya es un modelo
        "lotes_por_revisar": sum(1 for l in datos["lotes"] if l["estado"] == "por_revisar"),
        "lotes_por_responder": sum(1 for l in datos["lotes"] if l["estado"] == "enviado"),
        # Pago 50/50: pedidos con algo por cobrar y cuánto (particular y sin convenio)
        "por_cobrar": temporal.por_cobrar(temporal.todos_los_pedidos(datos)),
    }
