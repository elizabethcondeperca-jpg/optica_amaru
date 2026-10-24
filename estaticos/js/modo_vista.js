/* =============================================================================
   PROTECCIÓN DE LA VISTA · Óptica Amaru
   Filtro de luz azul y modo nocturno (interruptores del menú lateral).
   - Se carga en el <head> para aplicar la preferencia ANTES de dibujar la
     página (así no hay un parpadeo blanco al usar el modo nocturno).
   - La preferencia se guarda en el navegador y vale para todas las páginas.
   - Modo nocturno: si la persona nunca lo ha cambiado a mano, sigue la
     configuración del celular o computador (modo oscuro del sistema).
     Cuando lo cambia en la app, se respeta lo que eligió.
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

  // Modo oscuro del sistema (celular o computador)
  const sistemaOscuro = window.matchMedia
    ? window.matchMedia("(prefers-color-scheme: dark)")
    : null;

  // Devuelve true/false si la persona eligió algo, o null si nunca eligió
  function leerPreferencia(nombre) {
    try {
      const valor = localStorage.getItem("vista-" + nombre);
      return valor === null ? null : valor === "1";
    } catch (error) {
      return null; // sin almacenamiento disponible
    }
  }

  // Valor que se aplica: lo elegido o, si no hay, el valor por defecto
  function valorActual(nombre) {
    const elegido = leerPreferencia(nombre);
    if (elegido !== null) return elegido;
    if (nombre === "modo-nocturno" && sistemaOscuro) return sistemaOscuro.matches;
    return false;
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
    raiz.classList.toggle(PREFERENCIAS[nombre], valorActual(nombre));
  });

  // Si cambia el modo del sistema (ej.: el celular pasa a oscuro de noche)
  // y la persona no eligió a mano, la app cambia junto con él.
  if (sistemaOscuro && sistemaOscuro.addEventListener) {
    sistemaOscuro.addEventListener("change", function () {
      if (leerPreferencia("modo-nocturno") !== null) return;
      const activo = sistemaOscuro.matches;
      raiz.classList.toggle("modo-nocturno", activo);
      const interruptor = document.querySelector('[data-preferencia-vista="modo-nocturno"]');
      if (interruptor) interruptor.checked = activo;
    });
  }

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
