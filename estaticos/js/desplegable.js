/* =============================================================================
   LISTA DESPLEGABLE PERSONALIZADA
   Reemplaza visualmente cada <select data-desplegable> por una lista con el
   diseño de la óptica. El <select> original queda oculto dentro y es el que se
   envía con el formulario, así que el backend no cambia nada.

   Teclado: Enter, Espacio o flecha abajo abren la lista; flechas para moverse;
   Enter para elegir; Escape para cerrar.
   ============================================================================= */

"use strict";

(function iniciarDesplegables() {
  const ICONO_FLECHA =
    '<svg class="desplegable__flecha" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';
  const ICONO_CHECK =
    '<svg class="desplegable__check" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5L20 7"/></svg>';

  document.querySelectorAll("select[data-desplegable]").forEach(crearDesplegable);

  function crearDesplegable(selector) {
    /* ---------- Estructura ---------- */
    const contenedor = document.createElement("div");
    contenedor.className = "desplegable";
    selector.parentNode.insertBefore(contenedor, selector);
    contenedor.appendChild(selector);

    const idBoton = selector.id + "-boton";
    const idLista = selector.id + "-lista";

    const boton = document.createElement("button");
    boton.type = "button";
    boton.id = idBoton;
    boton.className = "desplegable__boton formulario__control";
    boton.setAttribute("aria-haspopup", "listbox");
    boton.setAttribute("aria-expanded", "false");
    boton.setAttribute("aria-controls", idLista);
    contenedor.appendChild(boton);

    const lista = document.createElement("ul");
    lista.id = idLista;
    lista.className = "desplegable__lista";
    lista.setAttribute("role", "listbox");
    lista.hidden = true;
    contenedor.appendChild(lista);

    // La etiqueta del campo ahora apunta al botón
    const etiqueta = document.querySelector('label[for="' + selector.id + '"]');
    if (etiqueta) {
      etiqueta.htmlFor = idBoton;
      lista.setAttribute("aria-labelledby", etiqueta.id || "");
    }

    /* ---------- Opciones ---------- */
    const opciones = Array.from(selector.options).map(function (opcionOriginal, indice) {
      const opcion = document.createElement("li");
      opcion.id = idLista + "-" + indice;
      opcion.className = "desplegable__opcion";
      opcion.setAttribute("role", "option");
      opcion.dataset.valor = opcionOriginal.value;
      opcion.innerHTML = "<span></span>" + ICONO_CHECK;
      opcion.firstChild.textContent = opcionOriginal.textContent;
      opcion.addEventListener("click", function () {
        elegir(indice);
        cerrar(true);
      });
      lista.appendChild(opcion);
      return opcion;
    });

    let indiceActivo = selector.selectedIndex;
    actualizarVista();

    /* ---------- Funciones ---------- */
    function actualizarVista() {
      const elegida = selector.options[selector.selectedIndex];
      boton.innerHTML = "<span></span>" + ICONO_FLECHA;
      boton.firstChild.textContent = elegida ? elegida.textContent : "";
      opciones.forEach(function (opcion, indice) {
        opcion.setAttribute("aria-selected", String(indice === selector.selectedIndex));
      });
    }

    function marcarActiva(indice) {
      indiceActivo = Math.max(0, Math.min(indice, opciones.length - 1));
      opciones.forEach(function (opcion, i) {
        opcion.classList.toggle("desplegable__opcion--activa", i === indiceActivo);
      });
      boton.setAttribute("aria-activedescendant", opciones[indiceActivo].id);
    }

    function elegir(indice) {
      selector.selectedIndex = indice;
      selector.dispatchEvent(new Event("change", { bubbles: true }));
      actualizarVista();
    }

    function abrir() {
      lista.hidden = false;
      boton.setAttribute("aria-expanded", "true");
      marcarActiva(selector.selectedIndex);
    }

    function cerrar(devolverFoco) {
      lista.hidden = true;
      boton.setAttribute("aria-expanded", "false");
      boton.removeAttribute("aria-activedescendant");
      if (devolverFoco) boton.focus();
    }

    /* ---------- Eventos ---------- */
    boton.addEventListener("click", function () {
      if (lista.hidden) abrir();
      else cerrar(false);
    });

    boton.addEventListener("keydown", function (evento) {
      const abierta = !lista.hidden;
      switch (evento.key) {
        case "ArrowDown":
          evento.preventDefault();
          if (!abierta) abrir();
          else marcarActiva(indiceActivo + 1);
          break;
        case "ArrowUp":
          evento.preventDefault();
          if (abierta) marcarActiva(indiceActivo - 1);
          break;
        case "Enter":
        case " ":
          if (abierta) {
            evento.preventDefault();
            elegir(indiceActivo);
            cerrar(true);
          }
          break;
        case "Escape":
          if (abierta) cerrar(true);
          break;
        case "Tab":
          if (abierta) cerrar(false);
          break;
      }
    });

    // Cierra la lista al tocar fuera de ella
    document.addEventListener("click", function (evento) {
      if (!contenedor.contains(evento.target)) cerrar(false);
    });
  }
})();
