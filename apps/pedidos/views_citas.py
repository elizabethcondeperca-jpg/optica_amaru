"""Agendar una cita para el examen visual (HU07 · Ciclo 3).

Cuando el cliente no tiene una receta vigente, agenda su examen visual en
la óptica (para él o para una de sus cargas).

Del cliente:
    citas/                  sus citas (próximas y pasadas) y cancelar
    citas/nueva/            elegir el día, la hora y para quién
Del personal:
    personal/citas/         la agenda de los próximos días: marcar "Atendida",
                            "No asistió" o "Cancelada"
De la gerente:
    personal/citas/horario/     desactivar y volver a activar días u horas, o
                                cambiar a qué hora empiezan y terminan las citas de un día
    personal/citas/operativos/  programar operativos en terreno (Operativo)

Horario: de lunes a viernes sin feriados, de 10:00 a 18:30, cada 30
minutos, con una cita por hora. Se puede agendar desde mañana y hasta 30 días después, menos
los días y horas que desactivó la gerente (HoraBloqueada).
Operativo en terreno: el cliente con convenio ve los de su convenio y puede
agendar ahí (citas/nueva/?operativo=<id>), hasta "cupo" citas por hora.
Al agendar le llega un correo con el día y la hora.

Modelos: Cita, HoraBloqueada y Operativo (apps/recetas/models.py).
"""

from collections import Counter
from datetime import date, datetime, time, timedelta

from django import forms
from django.contrib import messages
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.recetas.forms import BeneficiarioForm
from apps.recetas.models import MESES, Cita, HoraBloqueada, Operativo, texto_dia
from apps.usuarios.decoradores import solo_gerente
from apps.usuarios.validadores import normalizar_rut

from . import correos, opciones, presentar
from .models import LineaPedido
from .views import solo_clientes
from .views_personal import panel_de, solo_personal

DIAS_ADELANTE = 30


def horas_del_dia():
    """10:00, 10:30, ..., 18:30."""
    inicio = datetime.combine(date.today(), time(10, 0))
    return [(inicio + timedelta(minutes=30 * i)).strftime("%H:%M") for i in range(18)]


def hhmm(hora):
    """La hora como texto ("10:30"), o None si no hay (día completo)."""
    return hora.strftime("%H:%M") if hora else None


def dias_habiles():
    """De lunes a viernes sin feriados, desde mañana hasta DIAS_ADELANTE días después."""
    hoy = timezone.localdate()
    dias = (hoy + timedelta(days=n) for n in range(1, DIAS_ADELANTE + 1))
    return [dia for dia in dias if presentar.es_dia_habil(dia)]


def citas_en_la_optica():
    """Las citas agendadas en la óptica (no en un operativo en terreno)."""
    return Cita.objects.filter(estado="agendada", operativo__isnull=True)


def ocupadas():
    """Las horas ya tomadas en la óptica desde mañana: {(dia, "HH:MM")}."""
    agendadas = citas_en_la_optica().filter(dia__gt=timezone.localdate())
    return {(dia, hhmm(hora)) for dia, hora in agendadas.values_list("dia", "hora")}


def bloqueadas():
    """Lo que desactivó la gerente: {(dia, "HH:MM")} o (dia, None) si es el día completo."""
    bloqueos = HoraBloqueada.objects.filter(dia__gt=timezone.localdate())
    return {(dia, hhmm(hora)) for dia, hora in bloqueos.values_list("dia", "hora")}


def dias_disponibles():
    """Los días hábiles desde mañana, con sus horas libres y activas."""
    tomadas = ocupadas() | bloqueadas()
    dias = []
    for dia in dias_habiles():
        if (dia, None) in tomadas:
            continue
        libres = [h for h in horas_del_dia() if (dia, h) not in tomadas]
        if libres:
            dias.append(dia_para_elegir(dia, libres))
    return dias


def dia_para_elegir(dia, horas):
    return {"valor": dia.isoformat(), "texto": texto_dia(dia), "corto": f"{texto_dia(dia)[:3]} {dia.day}", "horas": horas}


def operativos_de(usuario):
    """Los próximos operativos en terreno de su convenio (dentro de lo que se puede agendar)."""
    if usuario.tipo_cliente != "convenio" or not usuario.convenio_id:
        return []
    hoy = timezone.localdate()
    return list(Operativo.objects.filter(convenio_id=usuario.convenio_id, dia__gt=hoy,
                                         dia__lte=hoy + timedelta(days=DIAS_ADELANTE)))


def dias_del_operativo(operativo):
    """El día del operativo con sus horas que aún tienen cupo (lista vacía si se llenó)."""
    tomadas = Counter(hhmm(h) for h in operativo.citas.filter(estado="agendada").values_list("hora", flat=True))
    libres = [h for h in operativo.horas() if tomadas[h] < operativo.cupo]
    return [dia_para_elegir(operativo.dia, libres)] if libres else []


def calendario(dias):
    """
    Los días para elegir como un calendario de lunes a viernes, mes por mes.
    Cada semana tiene 5 casillas: {numero, valor, texto, libre, hoy} o None
    (día de otro mes). "libre" = tiene horas disponibles (se puede elegir).
    """
    libres = {d["valor"]: d for d in dias}
    hoy = timezone.localdate()
    fin = hoy + timedelta(days=DIAS_ADELANTE)
    meses = []
    # Desde el lunes de esta semana hasta el último día que se puede agendar
    dia = hoy - timedelta(days=hoy.weekday())
    while dia <= fin:
        for n in range(5):                      # lunes a viernes
            fecha = dia + timedelta(days=n)
            # Después del último día, o de un mes anterior: casilla vacía
            if fecha > fin or (fecha < hoy and fecha.month != hoy.month):
                continue
            nombre = f"{MESES[fecha.month - 1].capitalize()} {fecha.year}"
            if not meses or meses[-1]["nombre"] != nombre:
                meses.append({"nombre": nombre, "semanas": []})
            mes = meses[-1]
            # Semana nueva del mes: 5 casillas vacías
            if not mes["semanas"] or mes["semanas"][-1]["lunes"] != dia:
                mes["semanas"].append({"lunes": dia, "dias": [None] * 5})
            mes["semanas"][-1]["dias"][n] = {
                "numero": fecha.day,
                "valor": fecha.isoformat(),
                "texto": texto_dia(fecha),
                "libre": fecha.isoformat() in libres,
                "hoy": fecha == hoy,
            }
        dia += timedelta(days=7)
    return meses


class TrabajadorForm(forms.Form):
    """
    Empresa sin convenio: el trabajador para quien el encargado agenda la
    cita. Solo nombre y RUT (no es una carga familiar, no se guarda como
    Beneficiario). Mismos nombres de campo que BeneficiarioForm.
    """
    nombre_beneficiario = forms.CharField(max_length=150, error_messages={"required": "Escribe el nombre del trabajador."})
    rut_beneficiario = forms.CharField(max_length=12, error_messages={"required": "Escribe el RUT del trabajador."})

    def clean_rut_beneficiario(self):
        return normalizar_rut(self.cleaned_data["rut_beneficiario"])


def trabajadores_de(usuario):
    """Los trabajadores de sus pedidos grupales anteriores (sin repetir y sin el encargado)."""
    lineas = (LineaPedido.objects.filter(pedido__cliente=usuario, pedido__tipo_cliente="empresa")
              .exclude(trabajador_rut__in=["", usuario.username]).order_by("trabajador_nombre"))
    vistos = {}
    for linea in lineas:
        vistos.setdefault(linea.trabajador_rut, {"nombre": linea.trabajador_nombre, "rut": linea.trabajador_rut})
    return list(vistos.values())


def buscar_cita(citas, numero):
    """La cita por su número ("C-0007") dentro de citas (un QuerySet), o None."""
    try:
        return citas.filter(pk=int(str(numero).removeprefix("C-"))).first()
    except ValueError:
        return None


# =============================================================================
# CLIENTE
# =============================================================================
@solo_clientes
def mis_citas(request):
    # Cancelar una cita próxima (POST)
    if request.method == "POST":
        cita = buscar_cita(request.user.citas.all(), request.POST.get("cita"))
        if cita and cita.proxima:
            cita.estado = "cancelada"
            cita.save(update_fields=["estado"])
            messages.success(request, f"Cancelaste tu cita del {cita.dia_texto} a las {cita.hora:%H:%M}.")
        return redirect("pedidos:mis_citas")

    mias = list(request.user.citas.all())          # de la más antigua a la más nueva
    return render(request, "citas/mis_citas.html", {
        "proximas": [c for c in mias if c.proxima],                    # la más cercana primero
        "pasadas": [c for c in reversed(mias) if not c.proxima],
    })


@solo_clientes
def nueva_cita(request):
    # Dónde: en la óptica o en un operativo en terreno de su convenio (?operativo=<id>)
    operativos = operativos_de(request.user)
    operativo = next((o for o in operativos if str(o.pk) == request.GET.get("operativo")), None)
    dias = dias_del_operativo(operativo) if operativo else dias_disponibles()
    # Empresa sin convenio: agenda para sus trabajadores, no para cargas familiares
    es_empresa = request.user.tipo_cliente == "empresa"
    cargas = [] if es_empresa else list(request.user.beneficiarios.all())
    trabajadores = trabajadores_de(request.user) if es_empresa else []
    errores = []
    formulario = None           # datos de "Otra persona" / "Otro trabajador"

    if request.method == "POST":
        dia = request.POST.get("dia", "")
        hora = request.POST.get("hora", "")
        para = request.POST.get("para", "titular")
        elegido = next((d for d in dias if d["valor"] == dia), None)
        carga = next((c for c in cargas if str(c.pk) == para), None)
        trabajador = next((x for x in trabajadores if f"trabajador:{x['rut']}" == para), None)

        # Solo días y horas libres y activas (dias_disponibles ya quita las desactivadas)
        if elegido is None:
            errores.append("Elige un día.")
        elif hora not in elegido["horas"]:
            errores.append("Esa hora ya no está disponible. Elige otra.")
        # Otra persona (aún no es su carga): nombre, RUT y parentesco (HU08).
        # En una empresa, otro trabajador: solo nombre y RUT.
        if para == "otra":
            formulario = (TrabajadorForm if es_empresa else BeneficiarioForm)(request.POST)
            if not formulario.is_valid():
                errores.append(f"Revisa los datos {'del trabajador' if es_empresa else 'de la otra persona'}.")
        elif para != "titular" and carga is None and trabajador is None:
            errores.append("Elige para quién es la cita.")

        if not errores:
            # Para quién es: el mismo cliente, una carga o un trabajador de la empresa
            para_nombre, para_rut = presentar.nombre_de(request.user), request.user.username
            if para == "otra" and es_empresa:
                para_nombre, para_rut = formulario.cleaned_data["nombre_beneficiario"], formulario.cleaned_data["rut_beneficiario"]
            elif para == "otra":
                # La otra persona queda guardada como su carga (para la próxima vez y su receta)
                carga = formulario.guardar(request.user)
            if carga:
                para_nombre, para_rut = carga.nombre, carga.rut
            elif trabajador:
                para_nombre, para_rut = trabajador["nombre"], trabajador["rut"]
            # ponytail: si dos clientes envían la misma hora en el mismo instante, ambos pasan la
            # revisión de arriba; si llega a pasar, bloquear la fila con select_for_update.
            cita = Cita.objects.create(titular=request.user, beneficiario=carga, para=para_nombre, para_rut=para_rut,
                                       operativo=operativo, dia=date.fromisoformat(dia), hora=time.fromisoformat(hora))
            if request.user.email:
                correos.enviar("Tu cita en Óptica Amaru", "correos/cita.txt", {"cita": cita}, request.user.email)
            messages.success(request, f"Listo, te esperamos el {cita.dia_texto} a las {hora} en {cita.lugar}.")
            return redirect("pedidos:mis_citas")

    return render(request, "citas/nueva.html", {
        "dias": dias,
        "calendario": calendario(dias),
        "operativos": operativos,
        "operativo": operativo,
        "cargas": cargas,
        "trabajadores": trabajadores,
        "es_empresa": es_empresa,
        "form": formulario,
        "parentescos": opciones.PARENTESCOS,
        "errores": errores,
        "datos": request.POST,
    })


# =============================================================================
# PERSONAL: agenda
# =============================================================================
@solo_personal
def agenda(request):
    if request.method == "POST":
        cita = buscar_cita(Cita.objects.all(), request.POST.get("cita"))
        estado = request.POST.get("estado")
        if cita is None:
            raise Http404("No encontramos esa cita.")
        # "cancelada": para liberar un día u hora que la gerente quiere desactivar
        if cita.estado == "agendada" and estado in ("atendida", "no_asistio", "cancelada"):
            cita.estado = estado
            cita.registrada_por = request.user
            cita.save(update_fields=["estado", "registrada_por"])
            messages.success(request, f"Cita {cita.numero}: {cita.estado_texto.lower()}.")
        return redirect("pedidos:agenda")

    hoy = timezone.localdate()
    proximas = Cita.objects.filter(dia__gte=hoy, estado="agendada").select_related("titular", "operativo")
    # Agrupadas por día
    por_dia = []
    for cita in proximas:
        if not por_dia or por_dia[-1]["dia"] != cita.dia:
            por_dia.append({"dia": cita.dia, "texto": cita.dia_texto, "hoy": cita.dia == hoy, "citas": []})
        por_dia[-1]["citas"].append(cita)

    return render(request, "citas/agenda.html", {"por_dia": por_dia, "panel": panel_de(request.user)})


# =============================================================================
# GERENCIA: desactivar y activar días u horas
# =============================================================================
def ajustar_horario(request):
    """Un día que se abre más tarde o se cierra más temprano: desactiva las horas antes de
    "desde" y después de "hasta" (la última hora con citas). Las de en medio no se tocan."""
    dia = next((d for d in dias_habiles() if d.isoformat() == request.POST.get("dia")), None)
    horas = horas_del_dia()
    desde, hasta = request.POST.get("desde"), request.POST.get("hasta")
    if dia is None or desde not in horas or hasta not in horas or desde > hasta:
        messages.error(request, "Elige un día y una primera cita que no sea posterior a la última.")
        return redirect("pedidos:horario_citas")

    fuera = [time.fromisoformat(h) for h in horas if h < desde or h > hasta]
    cuantas = citas_en_la_optica().filter(dia=dia, hora__in=fuera).count()
    if cuantas:
        messages.error(request, f"No se puede cambiar el horario del {texto_dia(dia)}: tiene {cuantas} cita(s) "
                                "fuera de ese horario. Cancélalas primero desde la agenda.")
    else:
        motivo = request.POST.get("motivo", "").strip()[:100] or f"Atención de {desde} a {hasta}"
        for hora in fuera:
            HoraBloqueada.objects.get_or_create(dia=dia, hora=hora, defaults={"motivo": motivo, "creada_por": request.user})
        messages.success(request, f"El {texto_dia(dia)} se agendan citas de {desde} a {hasta}.")
    return redirect(f"{reverse('pedidos:horario_citas')}?dia={dia.isoformat()}#dia-{dia.isoformat()}")


@solo_gerente
def horario_citas(request):
    if request.method == "POST" and request.POST.get("accion") == "ajustar":
        return ajustar_horario(request)
    if request.method == "POST":
        accion = request.POST.get("accion")
        dia = next((d for d in dias_habiles() if d.isoformat() == request.POST.get("dia")), None)
        texto_hora = request.POST.get("hora", "")
        hora = time.fromisoformat(texto_hora) if texto_hora in horas_del_dia() else None
        que = f"las {texto_hora}" if hora else "el día"

        if dia is None or (texto_hora and hora is None) or accion not in ("desactivar", "activar"):
            messages.error(request, "Elige un día y una hora del horario de citas.")
        elif accion == "activar":
            HoraBloqueada.objects.filter(dia=dia, hora=hora).delete()
            messages.success(request, f"Activaste {que} del {texto_dia(dia)}.")
        else:
            agendadas = citas_en_la_optica().filter(dia=dia)
            if hora:
                agendadas = agendadas.filter(hora=hora)
            cuantas = agendadas.count()
            if cuantas:
                messages.error(request, f"No se puede desactivar {que} del {texto_dia(dia)}: tiene {cuantas} "
                                        "cita(s) agendada(s). Cancélalas primero desde la agenda.")
            else:
                HoraBloqueada.objects.get_or_create(dia=dia, hora=hora, defaults={
                    "motivo": request.POST.get("motivo", "").strip()[:100], "creada_por": request.user})
                messages.success(request, f"Desactivaste {que} del {texto_dia(dia)}.")
        # Vuelve con el mismo día abierto
        if dia is None:
            return redirect("pedidos:horario_citas")
        return redirect(f"{reverse('pedidos:horario_citas')}?dia={dia.isoformat()}#dia-{dia.isoformat()}")

    citas_por_hora = {}
    for dia, hora in citas_en_la_optica().filter(dia__gt=timezone.localdate()).values_list("dia", "hora"):
        citas_por_hora[(dia, hhmm(hora))] = citas_por_hora.get((dia, hhmm(hora)), 0) + 1
    apagadas = bloqueadas()
    dias = []
    for dia in dias_habiles():
        horas = [{"hora": h, "activa": (dia, h) not in apagadas, "citas": citas_por_hora.get((dia, h), 0)}
                 for h in horas_del_dia()]
        dias.append({"valor": dia.isoformat(), "texto": texto_dia(dia), "activo": (dia, None) not in apagadas,
                     "citas": sum(h["citas"] for h in horas), "apagadas": sum(not h["activa"] for h in horas),
                     "horas": horas})
    return render(request, "citas/horario.html", {"dias": dias, "abierto": request.GET.get("dia"),
                                                  "horas": horas_del_dia(), "panel": panel_de(request.user)})


# =============================================================================
# GERENCIA: operativos en terreno
# =============================================================================
class OperativoForm(forms.ModelForm):
    class Meta:
        model = Operativo
        fields = ["convenio", "dia", "desde", "hasta", "lugar", "cupo"]
        widgets = {"dia": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                   "desde": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
                   "hasta": forms.TimeInput(attrs={"type": "time"}, format="%H:%M")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "formulario__control"
        # Solo convenios vigentes
        self.fields["convenio"].queryset = self.fields["convenio"].queryset.filter(vigente_hasta__gte=timezone.localdate())
        self.fields["convenio"].empty_label = "Elige el convenio"

    def clean_dia(self):
        # Mismos días que ve el cliente en el calendario: de lunes a viernes, de mañana a 30 días
        dia = self.cleaned_data["dia"]
        if dia not in dias_habiles():
            raise forms.ValidationError(f"Elige un día de lunes a viernes, desde mañana y hasta {DIAS_ADELANTE} días más.")
        return dia


@solo_gerente
def operativos_citas(request):
    formulario = OperativoForm()
    if request.method == "POST" and request.POST.get("accion") == "eliminar":
        operativo = Operativo.objects.filter(pk=request.POST.get("operativo")).first()
        if operativo is None:
            raise Http404("No encontramos ese operativo.")
        # Las canceladas se borran con él; las demás obligan a cancelarlas antes
        cuantas = operativo.citas.exclude(estado="cancelada").count()
        if cuantas:
            messages.error(request, f"No se puede eliminar: tiene {cuantas} cita(s). Cancélalas primero desde la agenda.")
        else:
            operativo.delete()
            messages.success(request, "Eliminaste el operativo.")
        return redirect("pedidos:operativos_citas")
    if request.method == "POST":
        formulario = OperativoForm(request.POST)
        if formulario.is_valid():
            operativo = formulario.save(commit=False)
            operativo.creado_por = request.user
            operativo.save()
            messages.success(request, f"Programaste el operativo del {operativo.dia_texto} en {operativo.lugar}.")
            return redirect("pedidos:operativos_citas")

    proximos = (Operativo.objects.filter(dia__gt=timezone.localdate()).select_related("convenio")
                .annotate(agendadas=Count("citas", filter=Q(citas__estado="agendada"))))
    return render(request, "citas/operativos.html", {"operativos": proximos, "form": formulario,
                                                     "panel": panel_de(request.user)})
