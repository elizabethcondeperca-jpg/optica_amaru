"""Garantías y reclamos de los lentes (HU17 cliente, HU38 personal).

Del cliente:
    garantia/                   sus reclamos y en qué van
    garantia/nueva/             elegir un pedido retirado, el motivo, el
                                detalle y una foto opcional (JPG o PNG)
Del personal:
    personal/garantias/                 lista con filtros (abiertas, en
                                        laboratorio, cerradas, todas)
    personal/garantias/<numero>/        revisar, enviar a laboratorio,
                                        resolver (con la acción) o rechazar
                                        (con el motivo para el cliente)
    garantia/<numero>/foto/             la foto (solo el dueño o el personal)

Estados: recibida -> en_revision -> en_laboratorio -> resuelta | rechazada.
Cada paso queda en HistorialGarantia con fecha y responsable.

Modelos: Garantia, HistorialGarantia y ArchivoGarantia (models.py).
Los laboratorios salen del modelo Laboratorio (opciones.laboratorios()).
"""

import calendar
from pathlib import Path
from uuid import uuid4

from django.contrib import messages
from django.core.files.storage import default_storage
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from . import opciones
from .models import ArchivoGarantia, Garantia, HistorialGarantia, Pedido, PoliticaGarantia, Retiro
from .views import solo_clientes
from .views_personal import panel_de, solo_personal


MOTIVOS = [
    "Cristal rayado o dañado",
    "Armazón quebrado o suelto",
    "No veo bien con la graduación",
    "Molestia al usarlos",
    "Otro problema",
]

ESTADOS_GARANTIA = {
    "recibida": "Recibida",
    "en_revision": "En revisión",
    "en_laboratorio": "En laboratorio",
    "resuelta": "Resuelta",
    "rechazada": "Sin garantía",
}

ACCIONES = [
    "Reparación del armazón",
    "Cambio de cristales",
    "Cambio de armazón",
    "Ajuste en la óptica",
]

MESES_GARANTIA = 6          # si la gerente no ha dejado ninguna garantía activa


def meses_garantia():
    """Hasta cuántos meses desde el retiro se puede reclamar: el plazo más largo de las garantías activas."""
    return max(PoliticaGarantia.objects.filter(activa=True).values_list("meses", flat=True), default=MESES_GARANTIA)
FILTROS = [
    ("abiertas", "Abiertas"),
    ("en_laboratorio", "En laboratorio"),
    ("cerradas", "Cerradas"),
    ("todas", "Todas"),
]


def _id_desde_numero(numero, prefijo):
    """Convierte "G-0001" u "OA-0005" en su id (1, 5); None si no calza."""
    try:
        inicio, valor = numero.split("-", 1)
        if inicio == prefijo and valor.isdigit():
            return int(valor)
    except (AttributeError, ValueError):
        pass
    return None


def _buscar_garantia(numero):
    """La garantía activa con ese número (G-0001) o None."""
    pk = _id_desde_numero(numero, "G")
    if pk is None:
        return None
    return (
        Garantia.objects
        .filter(pk=pk, activa=True)
        .select_related("pedido", "pedido__cliente", "pedido__invitado")
        .first()
    )


def _hace_meses(fecha, meses):
    """La misma fecha `meses` atrás; si ese día no existe, el último del mes (31/08 → 28/02)."""
    total = fecha.year * 12 + fecha.month - 1 - meses
    anio, mes = divmod(total, 12)
    dia = min(fecha.day, calendar.monthrange(anio, mes + 1)[1])
    return fecha.replace(year=anio, month=mes + 1, day=dia)


def _fecha_texto(fecha):
    """Fecha en hora de Chile como texto: 24/11/2026."""
    if not fecha:
        return ""
    return timezone.localtime(fecha).strftime("%d/%m/%Y")


def _datos_cliente(pedido):
    """Nombre, RUT, correo y teléfono de quien pidió (cliente o invitado)."""
    comprador = pedido.comprador()
    if comprador is None:
        return {"nombre": "", "rut": "", "correo": "", "telefono": ""}

    obtener_nombre = getattr(comprador, "get_full_name", None)
    nombre = obtener_nombre().strip() if obtener_nombre else ""
    nombre = nombre or getattr(comprador, "nombre", "") or getattr(comprador, "username", "")

    return {
        "nombre": nombre,
        "rut": getattr(comprador, "username", "") or getattr(comprador, "rut", ""),
        "correo": getattr(comprador, "email", "") or getattr(comprador, "correo", ""),
        "telefono": getattr(comprador, "telefono", ""),
    }


def _descripcion_pedido(pedido):
    """Las líneas del pedido en una sola frase (armazón · cristales · ...)."""
    lineas = pedido.lineas.all()
    descripcion = " · ".join(linea.descripcion for linea in lineas)
    return descripcion or pedido.cristal or "Lentes"


def _presentar_pedido(pedido):
    """Lo que muestra la plantilla de un pedido retirado: número, detalle y fecha del retiro."""
    return {
        "numero": pedido.numero,
        "descripcion": _descripcion_pedido(pedido),
        "fecha": _fecha_texto(pedido.retiro.fecha),
    }


def _presentar_garantia(garantia):
    """Diccionario con lo que muestran las plantillas de garantías."""
    historial = [
        {
            "texto": paso.texto,
            "fecha": timezone.localtime(paso.fecha).strftime("%d/%m · %H:%M"),
            "responsable": paso.responsable,
            "estado": paso.estado,
        }
        for paso in garantia.historial.all()
    ]

    return {
        "numero": garantia.numero,
        "fecha": _fecha_texto(garantia.creada),
        "pedido": garantia.pedido.numero,
        "descripcion_pedido": _descripcion_pedido(garantia.pedido),
        "cliente": _datos_cliente(garantia.pedido),
        "motivo": garantia.motivo,
        "detalle": garantia.detalle,
        "estado": garantia.estado,
        "estado_texto": ESTADOS_GARANTIA.get(garantia.estado, garantia.estado),
        "abierta": garantia.estado not in ("resuelta", "rechazada"),
        "laboratorio": garantia.laboratorio,
        "accion": garantia.accion,
        "respuesta": garantia.respuesta,
        "foto": garantia.archivos.exists(),
        "historial": historial,
    }


def _registrar(garantia, texto, responsable, estado=""):
    """Agrega un paso al historial y, si se indica, cambia el estado."""
    if estado:
        garantia.estado = estado
        garantia.save(update_fields=["estado"])

    HistorialGarantia.objects.create(
        garantia=garantia,
        estado=estado,
        texto=texto,
        responsable=responsable,
    )


@solo_clientes
def mis_garantias(request):
    """Los reclamos del cliente, del más nuevo al más antiguo (HU17)."""
    registros = (
        Garantia.objects
        .filter(pedido__cliente=request.user, activa=True)
        .select_related("pedido", "pedido__cliente", "pedido__invitado")
        .prefetch_related("historial", "archivos")
        .order_by("-creada")
    )

    return render(request, "garantia/mis_garantias.html", {
        "garantias": [_presentar_garantia(g) for g in registros],
        "meses": meses_garantia(),
        "politicas": PoliticaGarantia.objects.filter(activa=True),
    })


@solo_clientes
def nueva_garantia(request):
    """Formulario del reclamo: solo pedidos del cliente retirados dentro del plazo de garantía."""
    meses = meses_garantia()
    pedidos_retirados = (
        Pedido.objects
        .filter(cliente=request.user, estado="retirado",
                retiro__fecha__gte=_hace_meses(timezone.localtime(), meses))
        .select_related("retiro")
        .prefetch_related("lineas")
        .order_by("-retiro__fecha")
    )
    retirados = [_presentar_pedido(p) for p in pedidos_retirados]
    errores = []

    if request.method == "POST":
        numero_pedido = request.POST.get("pedido", "")
        motivo = request.POST.get("motivo", "")
        detalle = request.POST.get("detalle", "").strip()
        foto = request.FILES.get("foto")

        pedido_pk = _id_desde_numero(numero_pedido, "OA")
        pedido = pedidos_retirados.filter(pk=pedido_pk).first() if pedido_pk else None

        if pedido is None:
            errores.append("Elige el pedido de los lentes con problemas.")
        if motivo not in MOTIVOS:
            errores.append("Elige qué le pasó a tus lentes.")
        if len(detalle) < 10:
            errores.append("Cuéntanos un poco más qué pasó (al menos 10 letras).")

        extension = Path(foto.name).suffix.lower().lstrip(".") if foto else ""
        if foto and extension not in ("jpg", "jpeg", "png"):
            errores.append("La foto debe ser JPG o PNG.")
        elif foto and foto.size > opciones.TAMANO_COMPROBANTE_MB * 1024 * 1024:
            errores.append(
                f"La foto no puede pesar más de "
                f"{opciones.TAMANO_COMPROBANTE_MB} MB."
            )

        if not errores:
            nombre = _datos_cliente(pedido)["nombre"]

            with transaction.atomic():
                garantia = Garantia.objects.create(
                    pedido=pedido,
                    tipo="garantia",
                    motivo=motivo,
                    detalle=detalle,
                    estado="recibida",
                )
                _registrar(
                    garantia,
                    f"Reclamo recibido desde la app: {motivo.lower()}",
                    nombre,
                    "recibida",
                )

                if foto:
                    ruta = default_storage.save(
                        f"garantias/{uuid4().hex}.{extension}",
                        foto,
                    )
                    ArchivoGarantia.objects.create(
                        garantia=garantia,
                        archivo=ruta,
                        tipo_archivo=extension,
                        tamano=foto.size,
                    )

            messages.success(
                request,
                f"Recibimos tu reclamo {garantia.numero}. "
                "La óptica lo revisará y te contactará.",
            )
            return redirect("pedidos:mis_garantias")

    return render(request, "garantia/nueva.html", {
        "retirados": retirados,
        "motivos": MOTIVOS,
        "errores": errores,
        "datos": request.POST,
        "elegido": request.GET.get("pedido", ""),
        "meses": meses,
    })


def ver_foto(request, numero):
    """Entrega la foto del reclamo al dueño o al personal; a nadie más."""
    if not request.user.is_authenticated:
        raise Http404("No encontramos esa foto.")

    garantia = _buscar_garantia(numero)
    archivo = garantia.archivos.order_by("-fecha_carga").first() if garantia else None

    es_dueno = garantia and garantia.pedido.cliente_id == request.user.pk
    es_personal = getattr(request.user, "rol", "") in ("trabajador", "gerente")

    if not garantia or not archivo or not (es_dueno or es_personal):
        raise Http404("No encontramos esa foto.")

    return FileResponse(archivo.archivo.open("rb"))


@solo_personal
def lista_garantias(request):
    """Reclamos de todos los clientes para el personal, con filtros (HU38)."""
    registros = list(
        Garantia.objects
        .filter(activa=True)
        .select_related("pedido", "pedido__cliente", "pedido__invitado")
        .prefetch_related("archivos", "historial")
        .order_by("-creada")
    )
    filtro = request.GET.get("estado", "abiertas")

    def filtrar(valor):
        if valor == "abiertas":
            return [g for g in registros if g.estado not in ("resuelta", "rechazada")]
        if valor == "cerradas":
            return [g for g in registros if g.estado in ("resuelta", "rechazada")]
        if valor == "en_laboratorio":
            return [g for g in registros if g.estado == "en_laboratorio"]
        return registros

    return render(request, "garantia/personal_lista.html", {
        "garantias": [_presentar_garantia(g) for g in filtrar(filtro)],
        "filtros": [
            (valor, texto, len(filtrar(valor)))
            for valor, texto in FILTROS
        ],
        "filtro": filtro,
        "panel": panel_de(request.user),
    })


@solo_personal
def detalle_garantia(request, numero):
    """Ver un reclamo y avanzar su estado (revisar, laboratorio, resolver o rechazar)."""
    garantia = _buscar_garantia(numero)
    if garantia is None:
        raise Http404("No encontramos ese reclamo.")

    if request.method == "POST":
        accion = request.POST.get("accion", "")
        responsable = request.user.get_full_name().strip() or request.user.username

        with transaction.atomic():
            garantia = Garantia.objects.select_for_update().get(pk=garantia.pk)
            estado = garantia.estado

            if accion == "revisar" and estado == "recibida":
                _registrar(
                    garantia,
                    "La óptica revisa los lentes",
                    responsable,
                    "en_revision",
                )
                messages.success(request, "El reclamo quedó en revisión.")

            elif accion == "laboratorio" and estado == "en_revision":
                laboratorio = request.POST.get("laboratorio", "")
                if laboratorio not in opciones.laboratorios():
                    messages.error(request, "Elige el laboratorio.")
                    return redirect("pedidos:personal_garantia", numero=numero)

                garantia.laboratorio = laboratorio
                garantia.save(update_fields=["laboratorio"])
                _registrar(
                    garantia,
                    f"Enviada al laboratorio {laboratorio}",
                    responsable,
                    "en_laboratorio",
                )
                messages.success(request, f"Registraste el envío a {laboratorio}.")

            elif accion in ("resolver", "rechazar") and estado in (
                "en_revision",
                "en_laboratorio",
            ):
                respuesta = request.POST.get("respuesta", "").strip()

                if accion == "resolver":
                    hecha = request.POST.get("accion_realizada", "")
                    if hecha not in ACCIONES:
                        messages.error(request, "Elige qué se hizo con los lentes.")
                        return redirect("pedidos:personal_garantia", numero=numero)

                    garantia.accion = hecha
                    garantia.respuesta = respuesta
                    garantia.save(update_fields=["accion", "respuesta"])

                    if estado == "en_laboratorio":
                        _registrar(
                            garantia,
                            f"Recibida del laboratorio {garantia.laboratorio}",
                            responsable,
                        )

                    _registrar(
                        garantia,
                        f"Resuelta: {hecha.lower()}",
                        responsable,
                        "resuelta",
                    )
                    messages.success(
                        request,
                        "Reclamo resuelto. El cliente ya lo ve en su app.",
                    )

                else:
                    if not respuesta:
                        messages.error(
                            request,
                            "Explícale al cliente por qué no corresponde la garantía.",
                        )
                        return redirect("pedidos:personal_garantia", numero=numero)

                    garantia.respuesta = respuesta
                    garantia.save(update_fields=["respuesta"])
                    _registrar(
                        garantia,
                        "No corresponde la garantía",
                        responsable,
                        "rechazada",
                    )
                    messages.success(
                        request,
                        "Registraste que no corresponde la garantía.",
                    )
            else:
                return redirect("pedidos:personal_garantia", numero=numero)

        return redirect("pedidos:personal_garantia", numero=numero)

    garantia = _buscar_garantia(numero)
    archivo = garantia.archivos.order_by("-fecha_carga").first()
    retiro = Retiro.objects.filter(pedido=garantia.pedido).first()
    pedido_contexto = {
        "retiro": {"fecha": _fecha_texto(retiro.fecha)} if retiro else None
    }

    return render(request, "garantia/personal_detalle.html", {
        "garantia": _presentar_garantia(garantia),
        "pedido": pedido_contexto,
        "laboratorios": opciones.laboratorios(),
        "acciones": ACCIONES,
        "panel": panel_de(request.user),
        "url_foto": (
            reverse("pedidos:garantia_foto", args=[numero])
            if archivo else ""
        ),
    })
