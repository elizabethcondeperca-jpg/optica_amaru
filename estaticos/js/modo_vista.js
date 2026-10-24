/* =============================================================================
   PROTECCIÓN DE LA VISTA · Óptica Amaru
   Filtro de luz azul y modo nocturno (interruptores del menú lateral).
   - Se carga en el <head> para aplicar la preferencia ANTES de dibujar la
     página (así no hay un parpadeo blanco al usar el modo nocturno).
   - La preferencia se guarda en el navegador y vale para todas las páginas.
   - Interruptores: <input type="checkbox" data-preferencia-vista="...">
   ============================================================================= */

"use strict";

(function iniciarProteccionVista() {
  const raiz = document.documentElement;

  // Preferencia (valor de data-preferencia-vista) → clase que se pone en <html>
  const PREFERENCIAS = {
    "filtro-luz-azul": "filtro-luz-azul",
    "modo-nocturno": "modo-nocturno",
  };

  function leerPreferencia(nombre) {
    try {
      return localStorage.getItem("vista-" + nombre) === "1";
    } catch (error) {
      return false; // sin almacenamiento disponible
    }
  }

  function guardarPreferencia(nombre, activa) {
    try {
      localStorage.setItem("vista-" + nombre, activa ? "1" : "0");
    } catch (error) {
      /* sin almacenamiento: solo aplica en esta página */
    }
  }

  // 1) Aplicar de inmediato lo que el cliente eligió antes
  Object.keys(PREFERENCIAS).forEach(function (nombre) {
    raiz.classList.toggle(PREFERENCIAS[nombre], leerPreferencia(nombre));
  });

  // 2) Conectar los interruptores cuando la página termine de cargar
  document.addEventListener("DOMContentLoaded", function () {
    const interruptores = document.querySelectorAll("[data-preferencia-vista]");

    interruptores.forEach(function (interruptor) {
      const nombre = interruptor.dataset.preferenciaVista;
      if (!PREFERENCIAS[nombre]) return;

      interruptor.checked = raiz.classList.contains(PREFERENCIAS[nombre]);

      interruptor.addEventListener("change", function () {
        raiz.classList.toggle(PREFERENCIAS[nombre], interruptor.checked);
        guardarPreferencia(nombre, interruptor.checked);
      });
    });
  });
})();
