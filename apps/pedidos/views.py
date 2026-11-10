"""Solicitar lentes: 3 pasos, firma del presupuesto y confirmación (Ciclo 2).

Historias: HU08 (beneficiario), HU05 (receta), HU09 (solicitar lentes),
HU14 y HU15 (cobertura, cuotas y montos) y HU24 (firmar el presupuesto).

TEMPORAL (frontend): mientras no existan los modelos Pedido, Receta y
Beneficiario, lo que elige el cliente se guarda en la sesión
(request.session["solicitud"]) para pasarlo de un paso a otro. Al firmar
NO se crea el pedido: solo se muestra la confirmación.
PENDIENTE (backend · Jorge y Guido): guardar el pedido, la receta, el
beneficiario y la firma; asignar el número del pedido.
"""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.cache import never_cache

from apps.catalogo.models import Armazon
from apps.usuarios.views import enmascarar_correo

from . import opciones


# =============================================================================
# AYUDAS
# =============================================================================
def solo_clientes(vista):
    """Solo clientes con sesión iniciada (el personal recibe 403)."""
    @never_cache
    @login_required(login_url="usuarios:ingresar")
    def envoltura(request, *args, **kwargs):
        if request.user.rol != "cliente":
            raise PermissionDenied
        return vista(request, *args, **kwargs)
    return envoltura


def leer_solicitud(request):
    """Lo que el cliente lleva elegido en esta solicitud (TEMPORAL: sesión)."""
    return request.session.get("solicitud", {})


def guardar_solicitud(request, datos):
    solicitud = leer_solicitud(request)
    solicitud.update(datos)
    request.session["solicitud"] = solicitud


def armazon_elegido(request):
    """El armazón de la solicitud. Se elige en el catálogo con ?armazon=<id>."""
    if request.GET.get("armazon"):
        armazon = get_object_or_404(Armazon, pk=request.GET["armazon"], activo=True)
        guardar_solicitud(request, {"armazon_id": armazon.pk})
        return armazon
    armazon_id = leer_solicitud(request).get("armazon_id")
    if armazon_id:
        return Armazon.objects.filter(pk=armazon_id, activo=True).prefetch_related("variantes").first()
    return None


def datos_armazon(armazon):
    """Colores y tallas con stock, para las fichas del paso 2."""
    variantes = [v for v in armazon.variantes.all() if v.stock > 0]
    return {
        "pk": armazon.pk,
        "modelo": armazon.modelo,
        "tipo": armazon.get_tipo_uso_display(),
        "certificacion": armazon.certificacion,
        "precio_clp": armazon.precio_clp(),
        "foto": armazon.foto,
        "colores": sorted({v.color for v in variantes}),
        "tallas": sorted({v.talla for v in variantes}),
    }


def armar_resumen(request):
    """Desglose del pedido con la cobertura del convenio (HU14 y HU15)."""
    solicitud = leer_solicitud(request)
    armazon = armazon_elegido(request)
    cristal = opciones.buscar(opciones.CRISTALES, solicitud.get("cristal"))
    if not armazon or not cristal:
        return None

    lineas = [
        (f"Armazón {armazon.modelo} · {solicitud.get('color')} · {solicitud.get('talla')}", armazon.precio),
        (f"Cristales {cristal['nombre'].lower()}", cristal["precio"]),
    ]
    for valor in solicitud.get("tratamientos", []):
        tratamiento = opciones.buscar(opciones.TRATAMIENTOS, valor)
        if tratamiento:
            lineas.append((tratamiento["nombre"], tratamiento["precio"]))

    total = sum(monto for _, monto in lineas)
    usuario = request.user
    con_convenio = usuario.tipo_cliente == "convenio" and usuario.convenio is not None
    porcentaje = opciones.PORCENTAJE_COBERTURA if con_convenio else 0
    cubre = total * porcentaje // 100
    paga = total - cubre

    return {
        "numero": None,                       # PENDIENTE (backend): número del pedido
        "con_convenio": con_convenio,
        "empresa": usuario.convenio.empresa if con_convenio else "",
        "lineas": [(texto, opciones.pesos(monto)) for texto, monto in lineas],
        "total_clp": opciones.pesos(total),
        "porcentaje": porcentaje,
        "cubre_clp": opciones.pesos(cubre),
        "paga": paga,
        "paga_clp": opciones.pesos(paga),
        "cuotas_maximo": opciones.CUOTAS_MAXIMO,
        "cuotas_opciones": list(range(1, opciones.CUOTAS_MAXIMO + 1)),
        "cuotas": int(solicitud.get("cuotas", 3)),
        "meses_inicio": opciones.meses_inicio(),
        "plazo": cristal["plazo"],
        "beneficiario": solicitud.get("beneficiario_texto", usuario.get_full_name()),
        "receta": solicitud.get("receta_texto", "Receta por revisar"),
    }


# =============================================================================
# PASO 1: para quién y receta (HU08, HU05)
# =============================================================================
@solo_clientes
def solicitar_para_quien(request):
    usuario = request.user
    armazon_elegido(request)            # si viene ?armazon=<id> desde el catálogo

    if request.method == "POST":
        beneficiario = request.POST.get("beneficiario", "titular")
        receta = request.POST.get("receta", "")
        nombre = request.POST.get("nombre_beneficiario", "").strip()

        # Sin receta no se puede pedir: primero el examen visual
        if receta == "sin_receta":
            messages.info(request, "Primero necesitas una receta. Agenda tu examen visual y vuelve a solicitar tus lentes.")
            return redirect("pedidos:solicitar")
        # TEMPORAL (frontend): validación mínima; el backend usará un formulario
        if beneficiario == "otra" and not nombre:
            messages.error(request, "Escribe el nombre de la persona que usará los lentes.")
            return redirect("pedidos:solicitar")
        if receta not in ("guardada", "subir"):
            messages.error(request, "Elige qué receta vas a usar.")
            return redirect("pedidos:solicitar")

        # PENDIENTE (backend · Guido): guardar la receta subida y el beneficiario
        guardar_solicitud(request, {
            "beneficiario": beneficiario,
            "beneficiario_texto": nombre if beneficiario == "otra" else f"{usuario.get_full_name()} (titular)",
            "receta": receta,
            "receta_texto": "Receta subida hoy (por revisar)" if receta == "subir" else "Receta cargada",
        })
        return redirect("pedidos:solicitar_lente")

    return render(request, "pedidos/solicitar_para_quien.html", {
        "titular": {"nombre": usuario.get_full_name(), "rut": usuario.username},
        # TEMPORAL: la receta subida en "Mi receta" (sesión).
        # PENDIENTE (backend · Guido): última receta del cliente.
        "receta": request.session.get("receta"),
        "parentescos": opciones.PARENTESCOS,
        "seleccion": leer_solicitud(request),
    })


# =============================================================================
# PASO 2: armazón, cristal y tratamientos (HU09)
# =============================================================================
@solo_clientes
def solicitar_lente(request):
    armazon = armazon_elegido(request)

    if request.method == "POST":
        datos = {
            "color": request.POST.get("color", ""),
            "talla": request.POST.get("talla", ""),
            "cristal": request.POST.get("cristal", ""),
            "tratamientos": request.POST.getlist("tratamientos"),
        }
        if not armazon or not datos["color"] or not datos["talla"] or not opciones.buscar(opciones.CRISTALES, datos["cristal"]):
            messages.error(request, "Elige el armazón, el color, la talla y el tipo de cristal.")
            return redirect("pedidos:solicitar_lente")
        guardar_solicitud(request, datos)
        return redirect("pedidos:solicitar_resumen")

    return render(request, "pedidos/solicitar_lente.html", {
        "armazon": datos_armazon(armazon) if armazon else None,
        "cristales": opciones.CRISTALES,
        "tratamientos": opciones.TRATAMIENTOS,
        "seleccion": leer_solicitud(request),
        "paso_anterior": reverse("pedidos:solicitar"),
    })


# =============================================================================
# PASO 3: resumen, cobertura y cuotas (HU14, HU15)
# =============================================================================
@solo_clientes
def solicitar_resumen(request):
    pedido = armar_resumen(request)
    if pedido is None:
        return redirect("pedidos:solicitar_lente")

    if request.method == "POST":
        guardar_solicitud(request, {
            "cuotas": request.POST.get("cuotas", "1"),
            "mes_inicio": request.POST.get("mes_inicio", ""),
        })
        return redirect("pedidos:firmar")

    return render(request, "pedidos/solicitar_resumen.html", {
        "pedido": pedido,
        "paso_anterior": reverse("pedidos:solicitar_lente"),
    })


# =============================================================================
# FIRMAR EL PRESUPUESTO (HU24)
# =============================================================================
@solo_clientes
def firmar_presupuesto(request):
    pedido = armar_resumen(request)
    if pedido is None:
        return redirect("pedidos:solicitar_lente")

    if request.method == "POST":
        if request.POST.get("accion") == "reenviar":
            # PENDIENTE (backend): enviar un código nuevo al correo
            messages.info(request, "Te enviamos un código nuevo.")
            return redirect("pedidos:firmar")
        if not request.POST.get("acepto"):
            messages.error(request, "Marca la casilla para aceptar el presupuesto.")
            return redirect("pedidos:firmar")

        # TEMPORAL (frontend): el pedido se guarda en la sesión para poder
        # verlo en "Mis pedidos". No se guarda la firma.
        # PENDIENTE (backend · Jorge): crear el pedido "recibido" o "por
        # autorizar" (con convenio), asignar su número y registrar método,
        # fecha, hora y usuario de la firma.
        solicitud = leer_solicitud(request)
        cuotas = int(solicitud.get("cuotas", 1)) if pedido["con_convenio"] else 0
        pedidos = request.session.get("pedidos", [])
        nuevo = {
            "numero": f"OA-{len(pedidos) + 1:04d}",
            "fecha": timezone.localtime().strftime("%d/%m/%Y"),
            "estado": "por_autorizar" if pedido["con_convenio"] else "recibido",
            "descripcion": pedido["lineas"][0][0].replace("Armazón ", "") + " · " + pedido["lineas"][1][0],
            "con_convenio": pedido["con_convenio"],
            "empresa": pedido["empresa"],
            "plazo": pedido["plazo"],
            "lineas": pedido["lineas"],
            "total_clp": pedido["total_clp"],
            "porcentaje": pedido["porcentaje"],
            "cubre_clp": pedido["cubre_clp"],
            "paga_clp": pedido["paga_clp"],
            "cuotas": cuotas,
            "valor_cuota_clp": opciones.pesos(-(-pedido["paga"] // cuotas)) if cuotas else "",
            "mes_inicio": solicitud.get("mes_inicio", ""),
            "beneficiario": pedido["beneficiario"],
            "metodo_firma": "Firma dibujada" if request.POST.get("metodo") == "dibujo" else "Código por correo",
            "historial": [
                {"estado": "recibido", "fecha": timezone.localtime().strftime("%d/%m · %H:%M")},
                {"estado": "firmado", "fecha": timezone.localtime().strftime("%d/%m · %H:%M")},
            ],
        }
        pedidos.insert(0, nuevo)
        request.session["pedidos"] = pedidos
        request.session["pedido_enviado"] = nuevo
        request.session.pop("solicitud", None)
        return redirect("pedidos:enviado")

    return render(request, "pedidos/firmar_presupuesto.html", {
        "pedido": pedido,
        "titular": {"rut": request.user.username, "correo_enmascarado": enmascarar_correo(request.user.email)},
        "paso_anterior": reverse("pedidos:solicitar_resumen"),
    })


# =============================================================================
# PEDIDO ENVIADO
# =============================================================================
@solo_clientes
def pedido_enviado(request):
    pedido = request.session.get("pedido_enviado")
    if not pedido:
        return redirect("usuarios:inicio_cliente")
    return render(request, "pedidos/pedido_enviado.html", {
        "pedido": pedido,
        "url_estado": reverse("pedidos:detalle", args=[pedido["numero"]]) if pedido.get("numero") else "",
    })


# =============================================================================
# MIS PEDIDOS Y ESTADO DEL PEDIDO (HU13, HU11, HU14)
# =============================================================================
# Etapas del pedido en orden. "autorizado" solo existe con convenio.
ETAPAS = [
    ("recibido", "Pedido recibido"),
    ("firmado", "Presupuesto aceptado"),
    ("autorizado", "Autorizado por tu empresa"),
    ("en_laboratorio", "En laboratorio"),
    ("listo", "Listo para retiro"),
    ("retirado", "Retirado"),
]

# Etapa a la que llega cada estado del pedido (RF11)
ETAPA_DEL_ESTADO = {
    "recibido": "firmado",
    "por_autorizar": "firmado",
    "en_laboratorio": "en_laboratorio",
    "listo": "listo",
    "retirado": "retirado",
}

ESTADOS = {
    "recibido": "Recibido",
    "por_autorizar": "Por autorizar",
    "en_laboratorio": "En laboratorio",
    "listo": "Listo para retiro",
    "retirado": "Retirado",
    "rechazado": "Rechazado",
    "cancelado": "Cancelado",
}


def mis_pedidos_guardados(request):
    """TEMPORAL: los pedidos de esta sesión. PENDIENTE (backend · Jorge): Pedido."""
    pedidos = request.session.get("pedidos", [])
    for pedido in pedidos:
        pedido["estado_texto"] = ESTADOS.get(pedido["estado"], pedido["estado"])
    return pedidos


def buscar_pedido(request, numero):
    pedido = next((p for p in mis_pedidos_guardados(request) if p["numero"] == numero), None)
    if pedido is None:
        raise Http404("No encontramos ese pedido.")
    return pedido


def linea_de_tiempo(pedido):
    """Etapas del pedido marcadas como hecha, actual o pendiente.

    - Las etapas hasta la que alcanzó el estado quedan "hecha".
    - En laboratorio y listo: esa etapa es la "actual" (está pasando ahora).
    - Recibido y por autorizar: la "actual" es la etapa que sigue.
    """
    etapas = [e for e in ETAPAS if pedido["con_convenio"] or e[0] != "autorizado"]
    claves = [clave for clave, _ in etapas]
    fechas = {h["estado"]: h["fecha"] for h in pedido.get("historial", [])}

    alcanzada = claves.index(ETAPA_DEL_ESTADO.get(pedido["estado"], "firmado"))
    if pedido["estado"] in ("en_laboratorio", "listo"):
        actual = alcanzada
        alcanzada -= 1
    elif pedido["estado"] in ("recibido", "por_autorizar"):
        actual = alcanzada + 1
    else:                                   # retirado, rechazado o cancelado
        actual = None

    resultado = []
    for indice, (clave, texto) in enumerate(etapas):
        if indice <= alcanzada:
            estado = "hecha"
        elif indice == actual:
            estado = "actual"
        else:
            estado = "pendiente"
        resultado.append({"clave": clave, "texto": texto, "estado": estado, "fecha": fechas.get(clave, "")})
    return resultado


@solo_clientes
def mis_pedidos(request):
    return render(request, "pedidos/mis_pedidos.html", {"pedidos": mis_pedidos_guardados(request)})


@solo_clientes
def detalle_pedido(request, numero):
    pedido = buscar_pedido(request, numero)

    # TEMPORAL (frontend, solo en desarrollo): ?estado=rechazado (u otro)
    # permite ver cómo se ve cada estado mientras el personal no puede
    # cambiarlo. Se borra cuando exista el backend de pedidos.
    if settings.DEBUG and request.GET.get("estado") in ESTADOS:
        pedido = dict(pedido, estado=request.GET["estado"], estado_texto=ESTADOS[request.GET["estado"]])

    return render(request, "pedidos/detalle_pedido.html", {
        "pedido": pedido,
        "etapas": linea_de_tiempo(pedido),
        "volver_url": reverse("pedidos:mis_pedidos"),
    })


@solo_clientes
def decidir_rechazado(request, numero):
    """Si la empresa rechaza, el cliente paga el 100 % o cancela (HU11, RF11)."""
    if request.method != "POST":
        return redirect("pedidos:detalle", numero=numero)
    pedidos = request.session.get("pedidos", [])
    pedido = next((p for p in pedidos if p["numero"] == numero), None)
    if pedido is None:
        raise Http404("No encontramos ese pedido.")

    # TEMPORAL (frontend): cambia el estado en la sesión.
    # PENDIENTE (backend · Jorge): registrar la decisión con fecha, hora y usuario.
    ahora = timezone.localtime().strftime("%d/%m · %H:%M")
    if request.POST.get("decision") == "pagar_total":
        pedido.update(estado="en_laboratorio", con_convenio=False, cubre_clp="$0", paga_clp=pedido["total_clp"], cuotas=0)
        pedido["historial"].append({"estado": "en_laboratorio", "fecha": ahora})
        messages.success(request, "Listo: pagarás el valor completo y seguimos con tu pedido.")
    elif request.POST.get("decision") == "cancelar":
        pedido["estado"] = "cancelado"
        messages.info(request, "Cancelamos tu pedido.")
    request.session["pedidos"] = pedidos
    return redirect("pedidos:detalle", numero=numero)
