/* =============================================================================
   AGENDAR CITA · Óptica Amaru (citas/nueva.html · HU07)
   Muestra solo las horas libres del día elegido y, al cambiar de día,
   desmarca la hora elegida antes (para no enviar la hora de otro día).
   ============================================================================= */

const formularioCita = document.querySelector("[data-agendar]");

if (formularioCita) {
  const ayuda = formularioCita.querySelector(".horas__ayuda");

  function mostrarHoras() {
    const elegido = formularioCita.querySelector("[data-dia]:checked");
    formularioCita.querySelectorAll("[data-horas-de]").forEach(function (bloque) {
      bloque.hidden = !elegido || bloque.dataset.horasDe !== elegido.value;
    });
    ayuda.hidden = Boolean(elegido);
  }

  formularioCita.querySelectorAll("[data-dia]").forEach(function (dia) {
    dia.addEventListener("change", function () {
      formularioCita.querySelectorAll("input[name='hora']:checked").forEach(function (hora) {
        hora.checked = false;
      });
      mostrarHoras();
    });
  });

  mostrarHoras();
}
