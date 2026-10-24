/* =============================================================================
   CREAR CUENTA · Óptica Amaru (plantillas/usuarios/registro.html)
   - Muestra el "Código de convenio" y las ayudas de convenio solo si el
     tipo es "Empresa en convenio".
   El formato del RUT está en js/formato_rut.js.
   La validación real (dígito verificador, correo, contraseñas) la hace el
   backend; esto solo ayuda a escribir bien.
   ============================================================================= */

"use strict";

/* ---------- Elementos solo para "Empresa en convenio" (RF04) ---------- */
// Todo lo que tenga data-solo-convenio (el código de convenio y algunas
// ayudas) se oculta si el cliente es particular o empresa sin convenio.
(function iniciarElementosConvenio() {
  const selector = document.querySelector("[data-controla-convenio]");
  const elementos = document.querySelectorAll("[data-solo-convenio]");
  if (!selector || elementos.length === 0) return;

  function actualizar() {
    const esConvenio = selector.value === "convenio";
    elementos.forEach(function (elemento) {
      elemento.hidden = !esConvenio;
      // Los campos ocultos se desactivan para que no se envíen
      elemento.querySelectorAll("input").forEach(function (entrada) {
        entrada.disabled = !esConvenio;
      });
    });
  }

  selector.addEventListener("change", actualizar);
  actualizar();
})();
