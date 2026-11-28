/* =============================================================================
   BUSCAR EN EL PANEL DE GERENCIA (usuarios/inicio_gerencia.html)
   Mientras se escribe en "¿Qué quieres hacer?", deja visibles solo las
   tarjetas cuyo título, detalle o palabras parecidas (data-buscar) contienen
   lo escrito. Oculta las categorías que quedan vacías y avisa si no hay nada.
   No distingue mayúsculas ni tildes ("catalogo" encuentra "Catálogo").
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
      tarjeta.hidden = !coincide;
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
