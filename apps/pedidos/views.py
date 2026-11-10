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

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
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
        "receta": None,                   # PENDIENTE (backend · Guido): última receta del cliente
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

        # TEMPORAL (frontend): no se guarda el pedido ni la firma.
        # PENDIENTE (backend · Jorge): crear el pedido "recibido" o "por
        # autorizar" (con convenio) y registrar método, fecha, hora y usuario.
        request.session["pedido_enviado"] = {
            "numero": None,
            "con_convenio": pedido["con_convenio"],
            "empresa": pedido["empresa"],
            "plazo": pedido["plazo"],
        }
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
    return render(request, "pedidos/pedido_enviado.html", {"pedido": pedido})
