/* =============================================================================
   SCRIPT PRINCIPAL · Óptica Amaru
   Funciones comunes a todas las páginas:
   1. Botón Aa+ para agrandar la letra.
   2. Botón con ojo para mostrar u ocultar la contraseña.
   3. Saltar la pantalla de bienvenida tocándola.
   ============================================================================= */

/* ---------- 1. Botón Aa+: agrandar la letra ---------- */
// La clase "letra-grande" en <html> agranda todo el texto (base.css).
// La elección se guarda en el navegador para las otras páginas.

const botonesLetra = document.querySelectorAll(".boton-letra");

function aplicarLetraGrande(activada) {
  if (activada) {
    document.documentElement.classList.add("letra-grande");
  } else {
    document.documentElement.classList.remove("letra-grande");
  }
  // Marca el botón como presionado o no (para lectores de pantalla y el CSS)
  botonesLetra.forEach(function (boton) {
    boton.setAttribute("aria-pressed", activada);
  });
}

function cambiarLetra() {
  const activada = !document.documentElement.classList.contains("letra-grande");
  aplicarLetraGrande(activada);
  localStorage.setItem("letraGrande", activada ? "1" : "0");
}

// Al abrir la página: aplicar lo que se eligió antes
aplicarLetraGrande(localStorage.getItem("letraGrande") === "1");

botonesLetra.forEach(function (boton) {
  boton.addEventListener("click", cambiarLetra);
});


/* ---------- 2. Mostrar u ocultar la contraseña ---------- */
// El botón con el ojo está dentro de .campo-con-boton, junto al campo.

const botonesOjo = document.querySelectorAll(".campo-con-boton__boton");

botonesOjo.forEach(function (boton) {
  boton.addEventListener("click", function () {
    const campo = boton.parentElement.querySelector("input");

    if (campo.type === "password") {
      campo.type = "text";
      boton.setAttribute("aria-label", "Ocultar contraseña");
    } else {
      campo.type = "password";
      boton.setAttribute("aria-label", "Mostrar contraseña");
    }
  });
});


/* ---------- 3. Saltar la pantalla de bienvenida tocándola ---------- */
// La animación es CSS (bienvenida.css). Al tocarla se agrega una clase
// que la hace desaparecer de inmediato.

const pantallaBienvenida = document.querySelector(".bienvenida");

// Solo existe en el ingreso, la primera vez de la sesión
if (pantallaBienvenida) {
  pantallaBienvenida.addEventListener("click", function () {
    pantallaBienvenida.classList.add("bienvenida--saltar");
  });
}
