/* =============================================================================
   MENÚ LATERAL · Óptica Amaru
   Abre y cierra el panel lateral (plantillas/parciales/_menu_lateral_cliente.html).
   - Botón ☰ con [data-abrir-menu] lo abre.
   - [data-cerrar-menu], el fondo oscuro o la tecla Escape lo cierran.
   - Mientras está cerrado queda "inert" (no se puede enfocar con Tab).
   - Mientras está abierto, Tab recorre solo las opciones del menú.
   ============================================================================= */

"use strict";

(function iniciarMenuLateral() {
  const raiz = document.documentElement;
  const menu = document.getElementById("menu-lateral");
  const botonAbrir = document.querySelector("[data-abrir-menu]");
  if (!menu || !botonAbrir) return;

  const elementosCerrar = document.querySelectorAll("[data-cerrar-menu]");

  function abrirMenu() {
    raiz.classList.add("menu-abierto");
    menu.inert = false;
    botonAbrir.setAttribute("aria-expanded", "true");
    // Lleva el foco a la primera opción para quien usa teclado
    const primerEnlace = menu.querySelector(".menu-lateral__lista a");
    if (primerEnlace) primerEnlace.focus();
  }

  function cerrarMenu() {
    raiz.classList.remove("menu-abierto");
    menu.inert = true;
    botonAbrir.setAttribute("aria-expanded", "false");
    botonAbrir.focus(); // devuelve el foco al botón ☰
  }

  botonAbrir.addEventListener("click", abrirMenu);
  elementosCerrar.forEach(function (elemento) {
    elemento.addEventListener("click", cerrarMenu);
  });

  document.addEventListener("keydown", function (evento) {
    if (!raiz.classList.contains("menu-abierto")) return;

    if (evento.key === "Escape") {
      cerrarMenu();
      return;
    }

    // Mantiene el foco dentro del menú (del último vuelve al primero y al revés)
    if (evento.key === "Tab") {
      const enfocables = menu.querySelectorAll("a[href], button, input");
      const primero = enfocables[0];
      const ultimo = enfocables[enfocables.length - 1];
      if (evento.shiftKey && document.activeElement === primero) {
        evento.preventDefault();
        ultimo.focus();
      } else if (!evento.shiftKey && document.activeElement === ultimo) {
        evento.preventDefault();
        primero.focus();
      }
    }
  });
})();
