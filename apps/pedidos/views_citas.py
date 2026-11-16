"""Agendar una cita para el examen visual (HU07 · Ciclo 3).

Cuando el cliente no tiene una receta vigente, agenda su examen visual en
la óptica (para él o para una de sus cargas).

Del cliente:
    citas/              sus citas (próximas y pasadas) y cancelar
    citas/nueva/        elegir el día, la hora y para quién
Del personal:
    personal/citas/     la agenda de los próximos días: marcar "Atendida" o
                        "No asistió"

Horario: de lunes a viernes, de 10:00 a 18:30, cada 30 minutos, con una
cita por hora. Se puede agendar desde mañana y hasta 30 días después.
Al agendar le llega un correo con el día y la hora.

TEMPORAL (frontend): las citas se guardan en temporal.py (datos["citas"]).
PENDIENTE (backend · Guido): modelo Cita y el horario de atención que
define la gerente.
"""

from datetime import date, datetime, time, timedelta

from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone

from . import correos, temporal
from .views import solo_clientes
from .views_personal import panel_de, solo_personal

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]

ESTADOS_CITA = {"agendada": "Agendada", "atendida": "Atendida", "no_asistio": "No asistió", "cancelada": "Cancelada"}
DIAS_ADELANTE = 30


def horas_del_dia():
    """10:00, 10:30, ..., 18:30."""
    inicio = datetime.combine(date.today(), time(10, 0))
    return [(inicio + timedelta(minutes=30 * i)).strftime("%H:%M") for i in range(18)]


def texto_dia(dia):
    """Ej.: "jueves 19 de noviembre"."""
    return f"{DIAS[dia.weekday()]} {dia.day} de {MESES[dia.month - 1]}"


def citas(datos):
    return datos.setdefault("citas", [])


def con_textos(cita):
    dia = date.fromisoformat(cita["dia"])
    cita["dia_texto"] = texto_dia(dia)
    cita["estado_texto"] = ESTADOS_CITA[cita["estado"]]
    cita["proxima"] = cita["estado"] == "agendada" and dia >= timezone.localdate()
    return cita


def ocupadas(datos):
    """Las horas ya tomadas: {(dia, hora)}."""
    return {(c["dia"], c["hora"]) for c in citas(datos) if c["estado"] == "agendada"}


def dias_disponibles(datos):
    """Los días hábiles desde mañana, con sus horas libres."""
    tomadas = ocupadas(datos)
    hoy = timezone.localdate()
    dias = []
    for n in range(1, DIAS_ADELANTE + 1):
        dia = hoy + timedelta(days=n)
        if dia.weekday() >= 5:
            continue
        libres = [h for h in horas_del_dia() if (dia.isoformat(), h) not in tomadas]
        if libres:
            dias.append({"valor": dia.isoformat(), "texto": texto_dia(dia), "corto": f"{DIAS[dia.weekday()][:3]} {dia.day}",
                         "horas": libres})
    return dias


def siguiente_numero(datos):
    numeros = [int(c["numero"].split("-")[1]) for c in citas(datos)]
    return f"C-{max(numeros, default=0) + 1:04d}"


# =============================================================================
# CLIENTE
# =============================================================================
@solo_clientes
def mis_citas(request):
    datos = temporal.leer()
    mias = [con_textos(c) for c in citas(datos) if c["cliente"]["rut"] == request.user.username]
    mias.sort(key=lambda c: (c["dia"], c["hora"]), reverse=True)

    # Cancelar una cita próxima (POST)
    if request.method == "POST":
        cita = next((c for c in mias if c["numero"] == request.POST.get("cita") and c["proxima"]), None)
        if cita:
            cita["estado"] = "cancelada"
            temporal.guardar(datos)
            messages.success(request, f"Cancelaste tu cita del {cita['dia_texto']} a las {cita['hora']}.")
        return redirect("pedidos:mis_citas")

    return render(request, "citas/mis_citas.html", {
        "proximas": [c for c in reversed(mias) if c["proxima"]],      # la más cercana primero
        "pasadas": [c for c in mias if not c["proxima"]],
    })


@solo_clientes
def nueva_cita(request):
    datos = temporal.leer()
    dias = dias_disponibles(datos)
    cargas = list(request.user.beneficiarios.all())
    errores = []

    if request.method == "POST":
        dia = request.POST.get("dia", "")
        hora = request.POST.get("hora", "")
        para = request.POST.get("para", "titular")
        elegido = next((d for d in dias if d["valor"] == dia), None)
        carga = next((c for c in cargas if str(c.pk) == para), None)

        if elegido is None:
            errores.append("Elige un día.")
        elif hora not in elegido["horas"]:
            errores.append("Esa hora ya no está disponible. Elige otra.")
        if para != "titular" and carga is None:
            errores.append("Elige para quién es la cita.")

        if not errores:
            nombre = temporal.nombre_de(request.user)
            cita = {
                "numero": siguiente_numero(datos),
                "dia": dia,
                "hora": hora,
                "cliente": {"nombre": nombre, "rut": request.user.username, "correo": request.user.email,
                            "telefono": request.user.telefono},
                "para": carga.nombre if carga else nombre,
                "motivo": "Examen visual (receta nueva)",
                "estado": "agendada",
                "creada": temporal.ahora(),
            }
            citas(datos).append(cita)
            temporal.guardar(datos)
            con_textos(cita)
            if request.user.email:
                correos.enviar("Tu cita en Óptica Amaru", "correos/cita.txt", {"cita": cita}, request.user.email)
            messages.success(request, f"Listo, te esperamos el {cita['dia_texto']} a las {hora}.")
            return redirect("pedidos:mis_citas")

    return render(request, "citas/nueva.html", {
        "dias": dias,
        "cargas": cargas,
        "errores": errores,
        "datos": request.POST,
    })


# =============================================================================
# PERSONAL: agenda
# =============================================================================
@solo_personal
def agenda(request):
    datos = temporal.leer()
    if request.method == "POST":
        cita = next((c for c in citas(datos) if c["numero"] == request.POST.get("cita")), None)
        estado = request.POST.get("estado")
        if cita is None:
            raise Http404("No encontramos esa cita.")
        if cita["estado"] == "agendada" and estado in ("atendida", "no_asistio"):
            cita["estado"] = estado
            cita["registrada_por"] = temporal.nombre_de(request.user)
            temporal.guardar(datos)
            messages.success(request, f"Cita {cita['numero']}: {ESTADOS_CITA[estado].lower()}.")
        return redirect("pedidos:agenda")

    hoy = timezone.localdate().isoformat()
    proximas = sorted((con_textos(c) for c in citas(datos) if c["dia"] >= hoy and c["estado"] == "agendada"),
                      key=lambda c: (c["dia"], c["hora"]))
    # Agrupadas por día
    por_dia = []
    for cita in proximas:
        if not por_dia or por_dia[-1]["dia"] != cita["dia"]:
            por_dia.append({"dia": cita["dia"], "texto": cita["dia_texto"], "hoy": cita["dia"] == hoy, "citas": []})
        por_dia[-1]["citas"].append(cita)

    return render(request, "citas/agenda.html", {"por_dia": por_dia, "panel": panel_de(request.user)})
