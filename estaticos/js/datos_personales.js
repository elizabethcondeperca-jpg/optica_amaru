/* =============================================================================
   TUS DATOS PERSONALES · Óptica Amaru (plantillas/usuarios/datos_personales.html)
   El botón "Continuar" se activa solo cuando se marca la casilla de toma de
   conocimiento (RF27). El backend igual debe validarlo.
   ============================================================================= */

"use strict";

(function iniciarTomaDeConocimiento() {
  const casilla = document.querySelector("[data-casilla-conocimiento]");
  const boton = document.querySelector("[data-boton-continuar]");
  if (!casilla || !boton) return;

  function actualizar() {
    boton.disabled = !casilla.checked;
  }

  casilla.addEventListener("change", actualizar);
  actualizar();
})();
