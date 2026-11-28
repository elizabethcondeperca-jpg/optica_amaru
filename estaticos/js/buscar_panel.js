/* =============================================================================
   BUSCAR EN EL PANEL DE GERENCIA (usuarios/inicio_gerencia.html)
   Mientras se escribe en "¿Qué quieres hacer?", deja visibles solo las
   tarjetas cuyo título, detalle o palabras parecidas (data-buscar) contienen
   lo escrito. Oculta las categorías que quedan vacías y avisa si no hay nada.
   No distingue mayúsculas ni tildes ("catalogo" encuentra "Catálogo").
   También da vuelta las tarjetas con números (Catálogo y Cuentas del personal).
   ============================================================================= */

/* ---------- Texto sin tildes y en minúscula ---------- */
function sinTildes(texto) {
  return texto.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
}

/* ---------- Filtrar las tarjetas con lo escrito ---------- */
function filtrarPanel() {
  const campo = document.getElementById("buscar-panel");
  const buscado = sinTildes(campo.value.trim());
  const categorias = document.querySelectorAll("[data-categoria]");
  let visibles = 0;

  categorias.forEach(function (categoria) {
    let enCategoria = 0;
    categoria.querySelectorAll(".modulo").forEach(function (tarjeta) {
      const texto = sinTildes(tarjeta.textContent + " " + (tarjeta.dataset.buscar || ""));
      const coincide = buscado === "" || texto.includes(buscado);
      // Si la tarjeta se da vuelta, se esconde el contenedor completo
      (tarjeta.closest("[data-giro]") || tarjeta).hidden = !coincide;
      if (coincide) {
        enCategoria += 1;
      }
    });
    categoria.hidden = enCategoria === 0;
    visibles += enCategoria;
  });

  document.getElementById("buscar-panel-vacio").hidden = visibles > 0;
}

/* ---------- Escuchar lo que se escribe (y la tecla Esc para borrar) ---------- */
const campoBuscarPanel = document.getElementById("buscar-panel");
if (campoBuscarPanel) {
  campoBuscarPanel.addEventListener("input", filtrarPanel);
  campoBuscarPanel.addEventListener("keydown", function (evento) {
    if (evento.key === "Escape") {
      campoBuscarPanel.value = "";
      filtrarPanel();
    }
  });
}

/* ---------- Tarjetas que se dan vuelta solas (Catálogo y Cuentas del personal)
   Cada SEGUNDOS_CARA segundos cambian de cara: el frente lleva a la sección y
   el reverso muestra su número. Con el mouse o el foco encima se quedan quietas.
   "Volver" pone el frente y la deja quieta un rato. La cara que no se ve queda
   "inert" (no se puede tocar). Sin giro si la persona pidió menos movimiento. ---------- */
const SEGUNDOS_CARA = 4;

function mostrarCara(contenedor, reverso) {
  contenedor.classList.toggle("modulo-giro--vuelta", reverso);
  contenedor.querySelector(".modulo").inert = reverso;
  contenedor.querySelector(".modulo-reverso").inert = !reverso;
  contenedor.querySelector(".modulo-giro__volver").hidden = !reverso;
}

const menosMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

document.querySelectorAll("[data-giro]").forEach(function (contenedor, posicion) {
  let quieta = false;
  let pausaHasta = 0;

  contenedor.addEventListener("mouseenter", function () { quieta = true; });
  contenedor.addEventListener("mouseleave", function () { quieta = false; });
  contenedor.addEventListener("focusin", function () { quieta = true; });
  contenedor.addEventListener("focusout", function () { quieta = false; });

  contenedor.querySelector(".modulo-giro__volver").addEventListener("click", function () {
    mostrarCara(contenedor, false);
    pausaHasta = Date.now() + 10000;
  });

  if (menosMovimiento) {
    return;
  }
  // Las dos tarjetas no giran al mismo tiempo: la segunda parte un poco después
  setTimeout(function () {
    setInterval(function () {
      if (!quieta && Date.now() > pausaHasta && !contenedor.hidden) {
        mostrarCara(contenedor, !contenedor.classList.contains("modulo-giro--vuelta"));
      }
    }, SEGUNDOS_CARA * 1000);
  }, posicion * 1500);
});
