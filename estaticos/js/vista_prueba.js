/* =============================================================================
   VISTA DE PRUEBA DEL DISEÑO (parciales/_vista_prueba.html)
   Solo en desarrollo. El botón "Vista" abre la misma página dentro de un
   marco del ancho elegido: celular chico (360), celular (390), tablet (768)
   o computador (1280). Si el marco no cabe en la pantalla, se achica para
   verlo completo. Recuerda el último ancho elegido. Esc cierra.
   ============================================================================= */

const vistaPrueba = document.querySelector("[data-vista-prueba]");

if (vistaPrueba && window.self !== window.top) {
  // Dentro del marco no se muestra otro botón
  vistaPrueba.remove();
} else if (vistaPrueba) {
  const botonVista = vistaPrueba.querySelector(".vista-prueba__boton");
  const capa = vistaPrueba.querySelector(".vista-prueba__capa");
  const marco = vistaPrueba.querySelector("[data-vista-marco]");
  const pantalla = vistaPrueba.querySelector(".vista-prueba__pantalla");
  const medida = vistaPrueba.querySelector("[data-vista-medida]");
  const botonesAncho = vistaPrueba.querySelectorAll("[data-ancho]");
  let anchoElegido = 390;

  // El último ancho elegido (puede no estar disponible en el navegador)
  try {
    anchoElegido = Number(localStorage.getItem("vista-prueba-ancho")) || 390;
  } catch (error) {
    anchoElegido = 390;
  }

  /* ---------- Ajustar el marco al ancho elegido ---------- */
  function ajustarMarco() {
    const espacioAncho = marco.clientWidth - 32;
    const espacioAlto = marco.clientHeight - 32;
    // Si no cabe a lo ancho, se achica (escala) para verlo completo
    const escala = Math.min(1, espacioAncho / anchoElegido);
    pantalla.style.width = anchoElegido + "px";
    pantalla.style.height = Math.round(espacioAlto / escala) + "px";
    pantalla.style.transform = "scale(" + escala + ")";
    medida.textContent = anchoElegido + " px" + (escala < 1 ? " (achicado al " + Math.round(escala * 100) + " %)" : "");
    botonesAncho.forEach(function (boton) {
      boton.setAttribute("aria-pressed", Number(boton.dataset.ancho) === anchoElegido ? "true" : "false");
    });
  }

  /* ---------- Abrir y cerrar ---------- */
  function abrirVista() {
    capa.hidden = false;
    botonVista.setAttribute("aria-expanded", "true");
    document.body.style.overflow = "hidden";
    pantalla.src = window.location.href;
    ajustarMarco();
  }

  function cerrarVista() {
    capa.hidden = true;
    botonVista.setAttribute("aria-expanded", "false");
    document.body.style.overflow = "";
    pantalla.src = "about:blank";
    botonVista.focus();
  }

  botonVista.addEventListener("click", abrirVista);
  vistaPrueba.querySelector(".vista-prueba__cerrar").addEventListener("click", cerrarVista);

  botonesAncho.forEach(function (boton) {
    boton.addEventListener("click", function () {
      anchoElegido = Number(boton.dataset.ancho);
      try {
        localStorage.setItem("vista-prueba-ancho", String(anchoElegido));
      } catch (error) {
        // Sin guardar: igual cambia el ancho
      }
      ajustarMarco();
    });
  });

  window.addEventListener("resize", function () {
    if (!capa.hidden) {
      ajustarMarco();
    }
  });

  document.addEventListener("keydown", function (evento) {
    if (evento.key === "Escape" && !capa.hidden) {
      cerrarVista();
    }
  });
}
