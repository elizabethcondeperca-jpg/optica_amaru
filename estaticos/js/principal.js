/* =============================================================================
   SCRIPT PRINCIPAL · Óptica Amaru
   Funciones comunes a todas las páginas.
   ============================================================================= */

"use strict";

/* ---------- Botón Aa+: agrandar la letra ---------- */
// Guarda la preferencia en el navegador para que se mantenga entre páginas.
(function iniciarBotonLetra() {
  const CLAVE_PREFERENCIA = "letraGrande";
  const raiz = document.documentElement;
  const boton = document.querySelector("[data-agrandar-letra]");

  function aplicarPreferencia(activar) {
    raiz.classList.toggle("letra-grande", activar);
    if (boton) boton.setAttribute("aria-pressed", String(activar));
  }

  // Lee la preferencia guardada (si el navegador lo permite)
  let preferenciaGuardada = false;
  try {
    preferenciaGuardada = localStorage.getItem(CLAVE_PREFERENCIA) === "1";
  } catch (error) {
    preferenciaGuardada = false;
  }
  aplicarPreferencia(preferenciaGuardada);

  if (!boton) return;
  boton.addEventListener("click", function () {
    const activar = !raiz.classList.contains("letra-grande");
    aplicarPreferencia(activar);
    try {
      localStorage.setItem(CLAVE_PREFERENCIA, activar ? "1" : "0");
    } catch (error) {
      /* Sin almacenamiento disponible: solo aplica en esta página */
    }
  });
})();

/* ---------- Mostrar u ocultar la contraseña ---------- */
// Botones con data-mostrar-contrasena="id-del-campo" (ícono de ojo).
(function iniciarMostrarContrasena() {
  const botones = document.querySelectorAll("[data-mostrar-contrasena]");

  botones.forEach(function (boton) {
    const campo = document.getElementById(boton.dataset.mostrarContrasena);
    if (!campo) return;

    boton.addEventListener("click", function () {
      const mostrar = campo.type === "password";
      campo.type = mostrar ? "text" : "password";
      boton.setAttribute("aria-pressed", String(mostrar));
      boton.setAttribute("aria-label", mostrar ? "Ocultar contraseña" : "Mostrar contraseña");
    });
  });
})();
