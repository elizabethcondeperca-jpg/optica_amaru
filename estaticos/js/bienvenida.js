/* =============================================================================
   PANTALLA DE BIENVENIDA
   Decide si se muestra la bienvenida con el logo y la quita al terminar.

   - Se carga en el <head> (sin "defer") para activar la pantalla ANTES de que
     se dibuje la página; así no se alcanza a ver la página de fondo.
   - Se muestra una sola vez por pestaña (sessionStorage): al navegar entre
     páginas no vuelve a aparecer.
   ============================================================================= */

"use strict";

(function iniciarBienvenida() {
  const CLAVE_SESION = "bienvenidaMostrada";
  const raiz = document.documentElement;

  // Duración total en milisegundos (debe calzar con css/bienvenida.css)
  const prefiereMenosMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const DURACION_MS = prefiereMenosMovimiento ? 1000 : 3100;
  const DURACION_SALTO_MS = 300;

  /* ---------- ¿Ya se mostró en esta pestaña? ---------- */
  let yaSeMostro = false;
  try {
    yaSeMostro = sessionStorage.getItem(CLAVE_SESION) === "1";
  } catch (error) {
    yaSeMostro = false;               // Navegador sin almacenamiento: se muestra igual
  }
  if (yaSeMostro) return;

  /* ---------- Activar la pantalla ---------- */
  raiz.classList.add("mostrar-bienvenida");
  try {
    sessionStorage.setItem(CLAVE_SESION, "1");
  } catch (error) {
    /* Sin almacenamiento: se volverá a mostrar en la próxima página */
  }

  /* ---------- Quitar la pantalla al terminar ---------- */
  function terminarBienvenida() {
    raiz.classList.remove("mostrar-bienvenida");
    const pantalla = document.querySelector("[data-bienvenida]");
    if (pantalla) pantalla.remove();
  }

  const temporizador = window.setTimeout(terminarBienvenida, DURACION_MS);

  /* ---------- Saltar la bienvenida tocando la pantalla ---------- */
  document.addEventListener("DOMContentLoaded", function () {
    const pantalla = document.querySelector("[data-bienvenida]");
    if (!pantalla) return;
    pantalla.addEventListener("click", function () {
      window.clearTimeout(temporizador);
      pantalla.classList.add("bienvenida--saltar");
      window.setTimeout(terminarBienvenida, DURACION_SALTO_MS);
    });
  });
})();
