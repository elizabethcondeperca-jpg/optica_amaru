"""Solicitar lentes: 3 pasos, firma del presupuesto y confirmación (Ciclo 2).

Historias: HU08 (beneficiario), HU05 (receta), HU09 (solicitar lentes),
HU14 y HU15 (cobertura, cuotas y montos) y HU24 (firmar el presupuesto).

TEMPORAL (frontend): mientras no existan los modelos Pedido, Receta y
Beneficiario, lo que elige el cliente se guarda en la sesión
(request.session["solicitud"]) para pasarlo de un paso a otro. Al firmar,
el pedido se guarda en el archivo de datos temporales (temporal.py) para
que el personal lo vea en su panel.
PENDIENTE (backend · Jorge y Guido): guardar el pedido, la receta, el
beneficiario y la firma; asignar el número del pedido.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404, FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.cache import never_cache

from apps.catalogo.models import Armazon
from apps.recetas.forms import BeneficiarioForm, RecetaForm
from apps.recetas.models import un_anio_despues
from apps.usuarios.views import enmascarar_correo

import base64
import binascii
import re

from io import BytesIO
from PIL import Image, UnidentifiedImageError
from .firma import (comprobar_codigo_firma, enviar_codigo_firma, huella_presupuesto, estado_codigo_firma,)
from . import opciones, temporal
from .archivos_firma import carpeta_firmas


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


def receta_vigente(usuario, persona):
    """Última receta con menos de un año del titular (persona=None) o de su carga."""
    receta = usuario.recetas.filter(beneficiario=persona).exclude(estado="vencida").first()
    return receta if receta and not receta.esta_vencida() else None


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
    # Cobertura (porcentaje o monto fijo) y cuotas del convenio: los define la gerente
    cubre = usuario.convenio.cobertura(total) if con_convenio else 0
    cuotas_maximo = usuario.convenio.cuotas_maximo if con_convenio else 1
    paga = total - cubre

    return {
        "numero": None,                       # PENDIENTE (backend): número del pedido
        "con_convenio": con_convenio,
        "empresa": usuario.convenio.empresa if con_convenio else "",
        "lineas": [(texto, opciones.pesos(monto)) for texto, monto in lineas],
        "total_clp": opciones.pesos(total),
        "descuento_texto": usuario.convenio.descuento_texto() if con_convenio else "",   # "50 %" o "$30.000"
        "cubre": cubre,
        "cubre_clp": opciones.pesos(cubre),
        "paga": paga,
        "paga_clp": opciones.pesos(paga),
        "cuotas_maximo": cuotas_maximo,
        "cuotas_opciones": list(range(1, cuotas_maximo + 1)),
        "cuotas": min(int(solicitud.get("cuotas", 3)), cuotas_maximo),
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
    # Empresa sin convenio: pide para varios trabajadores (views_empresa.py)
    if usuario.tipo_cliente == "empresa":
        destino = reverse("pedidos:empresa")
        if request.GET.get("armazon", "").isdigit():
            destino += f"?armazon={request.GET['armazon']}"
        return redirect(destino)
    armazon_elegido(request)            # si viene ?armazon=<id> desde el catálogo
    seleccion = leer_solicitud(request)
    formulario = None                   # datos de la otra persona (HU08)

    if request.method == "POST":
        beneficiario = request.POST.get("beneficiario", "titular")
        receta = request.POST.get("receta", "")

        # Sin receta no se puede pedir: primero el examen visual
        if receta == "sin_receta":
            messages.info(request, "Primero necesitas una receta. Agenda tu examen visual y vuelve a solicitar tus lentes.")
            return redirect("pedidos:solicitar")
        # HU08: datos de la otra persona (si es para el titular no se piden)
        if beneficiario == "otra":
            formulario = BeneficiarioForm(request.POST)

        if formulario and not formulario.is_valid():
            # Se vuelve a mostrar la página con lo escrito y el error bajo cada campo
            seleccion = dict(seleccion, beneficiario="otra")
        elif receta not in ("guardada", "subir"):
            messages.error(request, "Elige qué receta vas a usar.")
            return redirect("pedidos:solicitar")
        else:
            # Hubo un error en la receta: se vuelve a mostrar la página sin perder lo demás
            seleccion = dict(seleccion, beneficiario=beneficiario)
            # HU05: la receta que se usará es la de quien usará los lentes
            if formulario:
                persona = usuario.beneficiarios.filter(rut=formulario.cleaned_data["rut_beneficiario"]).first()
                nombre = formulario.cleaned_data["nombre_beneficiario"]
            else:
                persona, nombre = None, "ti"
            receta_form = RecetaForm(request.POST, request.FILES) if receta == "subir" else None
            # "Usar la receta cargada": la última vigente de esa persona (una carga nueva aún no tiene)
            usada = receta_vigente(usuario, persona) if receta == "guardada" and (persona or not formulario) else None

            if receta_form and not receta_form.is_valid():
                for errores in receta_form.errors.values():
                    messages.error(request, errores[0])
            elif receta_form and un_anio_despues(receta_form.cleaned_data["fecha_emision"]) < timezone.localdate():
                messages.error(request, "Esa receta tiene más de un año. Necesitas un examen visual nuevo antes de pedir lentes.")
            elif receta == "guardada" and usada is None:
                messages.error(request, f"No tenemos una receta vigente de {nombre}. Sube una foto o PDF de la receta.")
            else:
                # Si la carga ya estaba registrada (mismo RUT) se reutiliza: no se duplica.
                # Para el titular no se crea beneficiario: beneficiario_id queda en None.
                # PENDIENTE (Jorge, HU10): Pedido.beneficiario y Pedido.receta a partir de la sesión.
                with transaction.atomic():
                    otra_persona = formulario.guardar(usuario) if formulario else None
                    if receta_form:
                        usada = receta_form.guardar(usuario, otra_persona)
                guardar_solicitud(request, {
                    "beneficiario": beneficiario,
                    "beneficiario_id": otra_persona.pk if otra_persona else None,
                    "beneficiario_texto": otra_persona.nombre if otra_persona else f"{usuario.get_full_name()} (titular)",
                    "receta": receta,
                    "receta_id": usada.pk,
                    "receta_texto": "Receta subida hoy (por revisar)" if receta_form else f"Receta emitida el {usada.fecha_emision:%d/%m/%Y}",
                })
                return redirect("pedidos:solicitar_lente")

    else:
        # Al volver desde el paso 2: los datos de la persona que ya había elegido.
        # Se busca entre los beneficiarios del titular (nunca los de otro cliente).
        elegido = usuario.beneficiarios.filter(pk=seleccion.get("beneficiario_id")).first()
        if elegido:
            formulario = BeneficiarioForm(initial={
                "nombre_beneficiario": elegido.nombre,
                "rut_beneficiario": elegido.rut,
                "parentesco": elegido.parentesco,
            })

    ultima = usuario.recetas.filter(beneficiario=None).first()
    return render(request, "pedidos/solicitar_para_quien.html", {
        "form": formulario,
        "titular": {"nombre": usuario.get_full_name(), "rut": usuario.username},
        # La última receta del titular (la que subió en "Mi receta")
        "receta": ultima.como_dict() if ultima else None,
        "parentescos": opciones.PARENTESCOS,
        "seleccion": seleccion,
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

def validar_firma_dibujada(valor):
    """Valida el PNG del canvas y devuelve una imagen normalizada."""
    prefijo = "data:image/png;base64,"

    if not isinstance(valor, str) or not valor.startswith(prefijo):
        raise ValidationError("Dibuja tu firma antes de continuar.")

    if len(valor) > 500_000:
        raise ValidationError("La imagen de la firma es demasiado grande.")

    try:
        contenido = base64.b64decode(
            valor[len(prefijo):],
            validate=True,
        )

        with Image.open(BytesIO(contenido)) as imagen:
            if imagen.format != "PNG" or imagen.size != (600, 260):
                raise ValidationError("La imagen de la firma no es válida.")

            imagen.load()
            rgba = imagen.convert("RGBA")

            # El canvas vacío es transparente. También rechazamos
            # imágenes blancas o con una cantidad insignificante de tinta.
            pixeles_visibles = sum(
                1
                for rojo, verde, azul, alfa in rgba.getdata()
                if alfa > 30 and min(rojo, verde, azul) < 230
            )

            if pixeles_visibles < 20:
                raise ValidationError(
                    "El recuadro está vacío o el trazo es demasiado pequeño."
                )

            salida = BytesIO()
            rgba.save(salida, format="PNG")

    except (
        binascii.Error,
        ValueError,
        OSError,
        UnidentifiedImageError,
        Image.DecompressionBombError,
    ) as error:
        raise ValidationError(
            "No pudimos leer tu firma. Bórrala y vuelve a dibujarla."
        ) from error

    return prefijo + base64.b64encode(
        salida.getvalue()
    ).decode("ascii")

@solo_clientes
def firmar_presupuesto(request):
    """Acepta el presupuesto mediante dibujo o código por correo."""
    pedido = armar_resumen(request)

    if pedido is None:
        return redirect("pedidos:solicitar_lente")

    huella = huella_presupuesto(request, pedido)
    pendiente = request.session.get("firma_presupuesto", {})

    # Un código solicitado para otro presupuesto no sirve para este.
    if pendiente.get("huella") != huella:
        request.session.pop("firma_presupuesto", None)
        pendiente = {}

    if request.method == "POST":
        accion = request.POST.get("accion", "confirmar")
        metodo_elegido = request.POST.get("metodo", "")
        url_codigo = reverse("pedidos:firmar") + "?metodo=codigo"

        # Solicitar un código no acepta ni crea el pedido.
        if accion == "reenviar":
            enviado, mensaje, registro_id = enviar_codigo_firma(
                request.user.pk,
                huella,
            )

            if enviado:
                request.session["firma_presupuesto"] = {
                    "registro_id": registro_id,
                    "huella": huella,
                }
                messages.success(request, mensaje)
            else:
                messages.error(request, mensaje)

            return redirect(url_codigo)

        if accion != "confirmar":
            messages.error(request, "La acción indicada no es válida.")
            return redirect("pedidos:firmar")

        if metodo_elegido not in ("dibujo", "codigo"):
            messages.error(request, "Selecciona cómo quieres firmar.")
            return redirect("pedidos:firmar")

        destino_error = (
            url_codigo
            if metodo_elegido == "codigo"
            else reverse("pedidos:firmar")
        )

        if request.POST.get("acepto") not in ("on", "1"):
            messages.error(
                request,
                "Marca la casilla para aceptar el presupuesto.",
            )
            return redirect(destino_error)

        solicitud = leer_solicitud(request)
        usuario = request.user

        # Prepara las cuotas antes de consumir el código.
        cuotas = 0

        if pedido["con_convenio"] and pedido["paga"]:
            try:
                cuotas = int(solicitud.get("cuotas", 1))
            except (TypeError, ValueError):
                messages.error(
                    request,
                    "Selecciona una cantidad de cuotas válida.",
                )
                return redirect("pedidos:solicitar_resumen")

            if not 1 <= cuotas <= pedido["cuotas_maximo"]:
                messages.error(
                    request,
                    "Selecciona una cantidad de cuotas válida.",
                )
                return redirect("pedidos:solicitar_resumen")

        firma_imagen = ""
        codigo_firma_id = None

        # Alternativa 1: firma dibujada.
        if metodo_elegido == "dibujo":
            try:
                firma_imagen = validar_firma_dibujada(
                    request.POST.get("firma", "")
                )
            except ValidationError as error:
                messages.error(request, " ".join(error.messages))
                return redirect(destino_error)

            metodo = "firma dibujada"

        # Alternativa 2: código enviado al correo.
        else:
            if not pendiente.get("registro_id"):
                messages.error(
                    request,
                    "Solicita un código para este presupuesto.",
                )
                return redirect(url_codigo)

            correcto, mensaje = comprobar_codigo_firma(
                usuario_id=usuario.pk,
                registro_id=pendiente["registro_id"],
                huella=huella,
                codigo=request.POST.get("codigo", ""),
            )

            if not correcto:
                messages.error(request, mensaje)
                return redirect(url_codigo)

            codigo_firma_id = pendiente["registro_id"]
            metodo = "código por correo"

        receta = usuario.recetas.filter(
            pk=solicitud.get("receta_id")
        ).first()

        nombre = usuario.get_full_name() or usuario.username

        # Guarda el pedido temporal. Si se eligió dibujo,
        # temporal.agregar_pedido() guarda la imagen como archivo PNG.
        nuevo = temporal.agregar_pedido({
            "fecha": temporal.hoy(),
            "cliente": {
                "nombre": nombre,
                "rut": usuario.username,
                "correo": usuario.email,
                "domicilio": usuario.domicilio,
                "telefono": usuario.telefono,
            },
            "beneficiario": pedido["beneficiario"],
            "estado": (
                "por_autorizar"
                if pedido["con_convenio"]
                else "recibido"
            ),
            "descripcion": (
                pedido["lineas"][0][0].replace("Armazón ", "")
                + " · "
                + pedido["lineas"][1][0]
            ),
            "con_convenio": pedido["con_convenio"],
            "empresa": pedido["empresa"],
            "sindicato": (
                f"Sindicato de Trabajadores {pedido['empresa']}"
                if pedido["con_convenio"]
                else ""
            ),
            "plazo": pedido["plazo"],
            "lineas": pedido["lineas"],
            "total_clp": pedido["total_clp"],
            "descuento_texto": pedido["descuento_texto"],
            "cubre": pedido["cubre"],
            "cubre_clp": pedido["cubre_clp"],
            "paga_clp": pedido["paga_clp"],
            "cuotas": cuotas,
            "valor_cuota_clp": (
                opciones.pesos(-(-pedido["paga"] // cuotas))
                if cuotas
                else ""
            ),
            "mes_inicio": (
                solicitud.get("mes_inicio", "")
                if cuotas
                else ""
            ),
            "metodo_firma": metodo.capitalize(),
            "firma_imagen": firma_imagen,
            "codigo_firma_id": codigo_firma_id,
            "aceptado_en": timezone.now().isoformat(),
            "aceptado_por_id": usuario.pk,
            "presupuesto_huella": huella,
            "receta": receta.nombre_original if receta else "",
            "receta_id": receta.pk if receta else None,
            "historial": [
                {
                    "estado": "recibido",
                    "texto": "Pedido recibido desde la app",
                    "fecha": temporal.ahora(),
                    "responsable": nombre,
                },
                {
                    "estado": "firmado",
                    "texto": f"Presupuesto aceptado con {metodo}",
                    "fecha": temporal.ahora(),
                    "responsable": nombre,
                },
            ],
            "orden": None,
            "lote": "",
            "respuesta_empresa": "",
            "boleta": "",
            "notas": "",
        })

        request.session["pedido_enviado"] = nuevo
        request.session.pop("solicitud", None)
        request.session.pop("firma_presupuesto", None)

        return redirect("pedidos:enviado")

    # Al abrir o recargar, consulta los tiempos reales del servidor.
    estado_codigo = estado_codigo_firma(
        usuario=request.user,
        pendiente=pendiente,
        huella=huella,
    )

    return render(
        request,
        "pedidos/firmar_presupuesto.html",
        {
            "pedido": pedido,
            "titular": {
                "rut": request.user.username,
                "correo_enmascarado": enmascarar_correo(
                    request.user.email
                ),
            },
            "paso_anterior": reverse("pedidos:solicitar_resumen"),
            "metodo_seleccionado": (
                "codigo"
                if request.GET.get("metodo") == "codigo"
                else "dibujo"
            ),
            **estado_codigo,
        },
    )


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

ESTADOS = temporal.ESTADOS


def mis_pedidos_guardados(request):
    """TEMPORAL: pedidos de este cliente en temporal.py. PENDIENTE (backend · Jorge): Pedido."""
    return temporal.pedidos_del_cliente(request.user.username)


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
    # Autorizado por la empresa, pero aún sin enviar a laboratorio
    if pedido["estado"] == "recibido" and pedido.get("respuesta_empresa") == "autorizado" and "autorizado" in claves:
        alcanzada = claves.index("autorizado")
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
    datos = temporal.leer()
    pedido = temporal.buscar_pedido(datos, numero)
    if pedido is None or pedido["cliente"]["rut"] != request.user.username:
        raise Http404("No encontramos ese pedido.")
    if pedido["estado"] != "rechazado":
        return redirect("pedidos:detalle", numero=numero)

    # TEMPORAL (frontend): cambia el estado en temporal.py.
    # PENDIENTE (backend · Jorge): registrar la decisión con fecha, hora y usuario.
    nombre = temporal.nombre_de(request.user)
    if request.POST.get("decision") == "pagar_total":
        pedido.update(estado="recibido", con_convenio=False, cubre=0, cubre_clp="$0",
                      paga_clp=pedido["total_clp"], cuotas=0, descuento_texto="")
        temporal.registrar(pedido, "El cliente pagará el 100 %", nombre, "pago_total")
        messages.success(request, "Listo: pagarás el valor completo y la óptica sigue con tu pedido.")
    elif request.POST.get("decision") == "cancelar":
        pedido["estado"] = "cancelado"
        temporal.registrar(pedido, "El cliente canceló el pedido", nombre, "cancelado")
        messages.info(request, "Cancelamos tu pedido.")
    temporal.guardar(datos)
    return redirect("pedidos:detalle", numero=numero)

@never_cache
@login_required(login_url="usuarios:ingresar_personal")
def ver_firma_pedido(request, numero):
    """Muestra la imagen únicamente a personal activo de la óptica."""
    if (
        not request.user.is_active
        or request.user.rol not in ("trabajador", "gerente")
    ):
        raise PermissionDenied

    pedido = temporal.buscar_pedido(temporal.leer(), numero)

    if pedido is None:
        raise Http404("No encontramos ese pedido.")

    nombre = pedido.get("firma_archivo", "")

    # Solo permite nombres generados por guardar_imagen_firma.
    if not re.fullmatch(r"[0-9a-f]{32}\.png", nombre):
        raise Http404("Este pedido no tiene una firma dibujada guardada.")

    ruta = carpeta_firmas() / nombre

    try:
        archivo = ruta.open("rb")
    except FileNotFoundError:
        raise Http404("No encontramos la imagen de la firma.")

    respuesta = FileResponse(
        archivo,
        content_type="image/png",
    )
    respuesta["Cache-Control"] = "private, no-store"
    respuesta["X-Content-Type-Options"] = "nosniff"
    return respuesta