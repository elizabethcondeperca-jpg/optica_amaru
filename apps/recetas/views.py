"""Mi receta: ver la receta cargada y subir una nueva (HU05, HU06).

TEMPORAL (frontend): mientras no exista el modelo Receta, la receta subida
se guarda en la sesión (request.session["receta"]) con su fecha de emisión
y estado. El archivo NO se guarda.
PENDIENTE (backend · Guido): modelo Receta (archivo, fecha de emisión,
beneficiario, estado vigente / por revisar / vencida) y revisión de la
vendedora (HU06).
"""

from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache

FORMATOS = (".jpg", ".jpeg", ".png", ".pdf")
TAMANO_MAXIMO_MB = 5


def un_anio_despues(fecha):
    """Fecha en que vence la receta (un año después de la emisión)."""
    try:
        return fecha.replace(year=fecha.year + 1)
    except ValueError:                     # 29 de febrero
        return fecha.replace(year=fecha.year + 1, day=28)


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
            request.session["receta"] = {
                "archivo": archivo.name,
                "emitida": emitida.strftime("%d/%m/%Y"),
                "vence": vence.strftime("%d/%m/%Y"),
                # Más de un año: vencida. Si no, la vendedora la revisa (HU06).
                "estado": "vencida" if vence < date.today() else "por_revisar",
                "subida": date.today().strftime("%d/%m/%Y"),
            }
            messages.success(request, "Recibimos tu receta. La óptica revisará su fecha.")
        return redirect("recetas:mi_receta")

    return render(request, "recetas/mi_receta.html", {"receta": request.session.get("receta")})
