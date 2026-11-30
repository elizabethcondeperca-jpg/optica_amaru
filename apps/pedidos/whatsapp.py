"""Aviso al cliente por WhatsApp (HU19).

WhatsApp no deja enviar mensajes automáticos sin una cuenta de empresa
pagada, así que la óptica avisa a mano: el botón "Avisar por WhatsApp" del
detalle del pedido (personal) abre WhatsApp con el número del cliente y un
mensaje listo según el estado del pedido. La persona lo revisa y lo envía.

El enlace es https://wa.me/<número>?text=<mensaje>: el número va con el
código de Chile (56) y sin "+" ni espacios.
"""

import re
from urllib.parse import quote

from django.urls import reverse

from apps.contacto.models import DatosContacto


def numero_whatsapp(telefono):
    """El celular chileno como lo pide wa.me (56 + 9 dígitos), o "" si no sirve."""
    digitos = re.sub(r"\D", "", telefono or "")
    if digitos.startswith("56"):
        digitos = digitos[2:]
    if len(digitos) == 9 and digitos.startswith("9"):
        return "56" + digitos
    return ""


def mensaje_estado(pedido, url_estado, contacto):
    """El mensaje para el cliente según el estado del pedido (pedido: pedido_dict)."""
    nombre = pedido["cliente"]["nombre"].split(" ")[0] or "Hola"
    numero = pedido["numero"]
    estado = pedido["estado"]
    pago = pedido.get("pago") or {}

    if estado == "recibido" and pago.get("estado") == "falta_adelanto":
        texto = (f"recibimos tu pedido {numero}. Para empezar a fabricar tus lentes falta la seña del 50 % "
                 f"({pago.get('adelanto_clp', '')}). Puedes pagarla en la óptica o por transferencia desde la app.")
    elif estado == "recibido":
        texto = f"recibimos tu pedido {numero} y pronto enviaremos tus lentes a fabricar."
    elif estado == "por_autorizar":
        texto = f"tu pedido {numero} está esperando la autorización de {pedido['empresa']}. Te avisaremos apenas responda."
    elif estado == "en_laboratorio":
        plazo = f" Estarán listos en aproximadamente {pedido['plazo']}." if pedido.get("plazo") else ""
        texto = f"tus lentes del pedido {numero} ya se están fabricando.{plazo}"
    elif estado == "listo":
        saldo = (f" Al retirar pagas el saldo de {pago['saldo_clp']}."
                 if pago and pago.get("estado") != "pagado" and pago.get("saldo_clp") else "")
        texto = (f"¡tus lentes del pedido {numero} están listos! Puedes retirarlos con tu cédula en "
                 f"{contacto.direccion}, de lunes a viernes de {contacto.horario_semana}.{saldo}")
    elif estado == "retirado":
        texto = f"gracias por retirar tus lentes del pedido {numero}. Si necesitas algo, escríbenos por aquí."
    elif estado == "rechazado":
        texto = (f"{pedido['empresa']} no autorizó el descuento de tu pedido {numero}. "
                 f"Entra a la app para elegir si pagas el total o cancelas.")
    else:                                                     # cancelado
        texto = f"tu pedido {numero} fue cancelado. Si quieres hacer uno nuevo, te ayudamos por aquí."

    return f"Hola {nombre}, te escribimos de Óptica Amaru: {texto}\n\nVer tu pedido: {url_estado}"


def aviso_whatsapp(request, pedido):
    """
    {"url", "mensaje", "telefono"} para el botón "Avisar por WhatsApp", o
    None si el cliente no tiene un celular válido. pedido: pedido_dict.
    """
    numero = numero_whatsapp(pedido["cliente"]["telefono"])
    if not numero:
        return None
    # Sin cuenta, el estado se ve con el N° del pedido y el RUT
    ruta = reverse("pedidos:invitado_estado") if pedido["invitado"] \
        else reverse("pedidos:detalle", args=[pedido["numero"]])
    mensaje = mensaje_estado(pedido, request.build_absolute_uri(ruta), DatosContacto.obtener())
    return {"url": f"https://wa.me/{numero}?text={quote(mensaje)}", "mensaje": mensaje,
            "telefono": pedido["cliente"]["telefono"]}
