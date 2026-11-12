"""Recetas: la del cliente (HU05) y la revisión de la óptica (HU06).

TEMPORAL (frontend): mientras no exista el modelo Receta, la receta se
guarda en el archivo de datos temporales (apps/pedidos/temporal.py), una
por cliente (la última que subió). El archivo NO se guarda.
PENDIENTE (backend · Guido): modelo Receta (archivo, fecha de emisión,
beneficiario, estado por revisar / revisada / vencida, quién la revisó y
cuándo) y reemplazar temporal.py por el ORM.
"""

from datetime import date

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache

from apps.pedidos import temporal
from apps.pedidos.views_personal import panel_de, solo_personal

FORMATOS = (".jpg", ".jpeg", ".png", ".pdf")
TAMANO_MAXIMO_MB = 5


def un_anio_despues(fecha):
    """Fecha en que vence la receta (un año después de la emisión)."""
    try:
        return fecha.replace(year=fecha.year + 1)
    except ValueError:                     # 29 de febrero
        return fecha.replace(year=fecha.year + 1, day=28)


def leer_fecha(texto):
    """"31/12/2026" -> date(2026, 12, 31)."""
    dia, mes, anio = texto.split("/")
    return date(int(anio), int(mes), int(dia))


# =============================================================================
# MI RECETA (cliente · HU05)
# =============================================================================
@never_cache
@login_required(login_url="usuarios:ingresar")
def mi_receta(request):
    if request.user.rol != "cliente":
        raise PermissionDenied

    if request.method == "POST":
        archivo = request.FILES.get("archivo_receta")
        texto_fecha = request.POST.get("fecha_emision", "")

        # TEMPORAL (frontend): validación mínima; el backend usará un formulario
        try:
            emitida = date.fromisoformat(texto_fecha)
        except ValueError:
            emitida = None
        if not archivo or not archivo.name.lower().endswith(FORMATOS):
            messages.error(request, "Elige una foto (JPG o PNG) o un PDF de tu receta.")
        elif archivo.size > TAMANO_MAXIMO_MB * 1024 * 1024:
            messages.error(request, f"El archivo no puede pesar más de {TAMANO_MAXIMO_MB} MB.")
        elif emitida is None or emitida > date.today():
            messages.error(request, "Escribe la fecha de emisión que aparece en la receta.")
        else:
            vence = un_anio_despues(emitida)
            temporal.guardar_receta(request.user.username, {
                "archivo": archivo.name,
                "emitida": emitida.strftime("%d/%m/%Y"),
                "vence": vence.strftime("%d/%m/%Y"),
                # Más de un año: vencida. Si no, la vendedora la revisa (HU06).
                "estado": "vencida" if vence < date.today() else "por_revisar",
                "subida": date.today().strftime("%d/%m/%Y"),
                "revisada_por": "",
                "revisada_el": "",
            })
            messages.success(request, "Recibimos tu receta. La óptica revisará su fecha.")
        return redirect("recetas:mi_receta")

    return render(request, "recetas/mi_receta.html", {
        "receta": temporal.receta_del_cliente(request.user.username),
    })


# =============================================================================
# RECETAS POR REVISAR (personal · HU06)
# La óptica no aprueba ni rechaza la receta: solo revisa que no tenga más
# de un año. Si la tiene, la marca vencida y el cliente debe agendar.
# =============================================================================
def nombres_de_clientes(datos):
    """RUT -> nombre: de las cuentas de clientes y de los pedidos de ejemplo (TEMPORAL)."""
    nombres = {p["cliente"]["rut"]: p["cliente"]["nombre"] for p in datos["pedidos"]}
    for cliente in get_user_model().objects.filter(username__in=datos["recetas"].keys()):
        nombres[cliente.username] = cliente.get_full_name() or cliente.username
    return nombres


@solo_personal
def por_revisar(request):
    datos = temporal.leer()
    nombres = nombres_de_clientes(datos)
    hoy = date.today()

    pendientes, revisadas = [], []
    for rut, receta in datos["recetas"].items():
        vence = leer_fecha(receta["vence"])
        fila = dict(receta, rut=rut, cliente=nombres.get(rut, "Cliente"),
                    meses=(hoy - leer_fecha(receta["emitida"])).days // 30,
                    vencida=vence < hoy)
        (pendientes if receta["estado"] == "por_revisar" else revisadas).append(fila)

    return render(request, "recetas/por_revisar.html", {
        "pendientes": pendientes,
        "revisadas": revisadas,
        "panel": panel_de(request.user),
    })


@solo_personal
def marcar_receta(request, rut):
    """Marca la receta como revisada o vencida, con quién y cuándo."""
    if request.method != "POST":
        return redirect("recetas:por_revisar")
    datos = temporal.leer()
    receta = datos["recetas"].get(rut)
    if receta is None:
        raise Http404("No encontramos esa receta.")

    estado = request.POST.get("estado")
    if estado not in ("revisada", "vencida"):
        messages.error(request, "Elige si la receta está revisada o vencida.")
        return redirect("recetas:por_revisar")
    if estado == "revisada" and leer_fecha(receta["vence"]) < date.today():
        messages.error(request, "Esta receta tiene más de un año: márcala como vencida.")
        return redirect("recetas:por_revisar")

    receta.update(estado=estado, revisada_por=temporal.nombre_de(request.user), revisada_el=temporal.hoy())
    temporal.guardar(datos)
    nombre = nombres_de_clientes(datos).get(rut, rut)
    if estado == "revisada":
        messages.success(request, f"La receta de {nombre} quedó revisada.")
    else:
        # PENDIENTE (backend · Guido): avisar al cliente por correo para que agende (HU07, HU19)
        messages.info(request, f"La receta de {nombre} quedó vencida. El cliente verá el aviso para agendar.")
    return redirect("recetas:por_revisar")
