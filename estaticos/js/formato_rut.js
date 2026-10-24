/* =============================================================================
   FORMATO DEL RUT · Óptica Amaru
   Da formato a los campos con data-formato-rut mientras se escribe.
   Se usa en Crear cuenta y Recuperar contraseña. La validación del dígito
   verificador la hace el backend (apps/usuarios/validadores.py).
   ============================================================================= */

"use strict";

/* ---------- Formato del RUT ---------- */
// Deja solo números y K, y agrega puntos y guion: 152346789 → 15.234.678-9
(function iniciarFormatoRut() {
  const campos = document.querySelectorAll("[data-formato-rut]");

  function formatearRut(valor) {
    const limpio = valor.replace(/[^0-9kK]/g, "").toUpperCase();
    if (limpio.length < 2) return limpio;
    const cuerpo = limpio.slice(0, -1);
    const digito = limpio.slice(-1);
    const cuerpoConPuntos = cuerpo.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return cuerpoConPuntos + "-" + digito;
  }

  campos.forEach(function (campo) {
    campo.addEventListener("input", function () {
      campo.value = formatearRut(campo.value);
    });
  });
})();
