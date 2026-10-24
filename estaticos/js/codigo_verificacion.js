/* =============================================================================
   CÓDIGO DE VERIFICACIÓN · Óptica Amaru (parciales/_codigo_verificacion.html)
   - 6 casillas: avanza solo al escribir, retrocede con "Borrar" y acepta
     pegar el código completo.
   - Junta los 6 dígitos en el campo oculto name="codigo".
   - Activa el botón [data-boton-codigo] solo con los 6 dígitos.
   - Muestra lo marcado con [data-mostrar-con-codigo] (ej.: la nueva
     contraseña) recién cuando el código está completo.
   - Cuenta regresiva de 5 minutos y espera de 60 s para "Reenviar código".
   La validación real del código (vigencia y máximo 3 intentos) es del backend.
   ============================================================================= */

"use strict";

/* ---------- Casillas del código ---------- */
(function iniciarCasillasCodigo() {
  const bloque = document.querySelector("[data-codigo]");
  if (!bloque) return;

  const casillas = Array.from(bloque.querySelectorAll("[data-codigo-casilla]"));
  const valor = bloque.querySelector("[data-codigo-valor]");
  const boton = document.querySelector("[data-boton-codigo]");
  const ocultosHastaCodigo = document.querySelectorAll("[data-mostrar-con-codigo]");

  // Muestra u oculta lo que depende del código completo
  function mostrarSegunCodigo(completo) {
    ocultosHastaCodigo.forEach(function (elemento) {
      const estabaOculto = elemento.hidden;
      elemento.hidden = !completo;
      // Al aparecer, lleva el foco al primer campo para seguir escribiendo
      if (completo && estabaOculto) {
        const primerCampo = elemento.querySelector("input");
        if (primerCampo) primerCampo.focus();
      }
    });
  }

  // Junta los dígitos y activa el botón si están los 6
  function actualizar() {
    const codigo = casillas.map(function (casilla) { return casilla.value; }).join("");
    valor.value = codigo;
    casillas.forEach(function (casilla) {
      casilla.classList.toggle("codigo__casilla--llena", casilla.value !== "");
    });
    const completo = codigo.length === casillas.length;
    if (boton) boton.disabled = !completo || bloque.dataset.vencido === "1";
    mostrarSegunCodigo(completo);
  }

  // Reparte varios dígitos desde una casilla (al pegar o autocompletar)
  function repartir(desde, texto) {
    const digitos = texto.replace(/\D/g, "").split("");
    for (let i = desde; i < casillas.length && digitos.length; i++) {
      casillas[i].value = digitos.shift();
    }
    const siguiente = casillas.find(function (casilla) { return casilla.value === ""; });
    (siguiente || casillas[casillas.length - 1]).focus();
    actualizar();
  }

  casillas.forEach(function (casilla, indice) {
    casilla.addEventListener("input", function () {
      if (casilla.value.length > 1) {
        repartir(indice, casilla.value); // autocompletado del celular
        return;
      }
      casilla.value = casilla.value.replace(/\D/g, "");
      if (casilla.value && indice < casillas.length - 1) casillas[indice + 1].focus();
      actualizar();
    });

    casilla.addEventListener("keydown", function (evento) {
      if (evento.key === "Backspace" && casilla.value === "" && indice > 0) {
        casillas[indice - 1].value = "";
        casillas[indice - 1].focus();
        actualizar();
      } else if (evento.key === "ArrowLeft" && indice > 0) {
        casillas[indice - 1].focus();
      } else if (evento.key === "ArrowRight" && indice < casillas.length - 1) {
        casillas[indice + 1].focus();
      }
    });

    casilla.addEventListener("paste", function (evento) {
      evento.preventDefault();
      repartir(indice, (evento.clipboardData || window.clipboardData).getData("text"));
    });

    casilla.addEventListener("focus", function () { casilla.select(); });
  });

  actualizar();
})();

/* ---------- Cuenta regresiva del código (5 minutos) ---------- */
(function iniciarCuentaRegresiva() {
  const aviso = document.querySelector("[data-cuenta-regresiva]");
  if (!aviso) return;

  const bloque = document.querySelector("[data-codigo]");
  const tiempo = aviso.querySelector("[data-tiempo]");
  let segundos = parseInt(aviso.dataset.cuentaRegresiva, 10);

  function mostrar() {
    const minutos = String(Math.floor(segundos / 60)).padStart(2, "0");
    const resto = String(segundos % 60).padStart(2, "0");
    tiempo.textContent = minutos + ":" + resto;
  }

  const temporizador = setInterval(function () {
    segundos -= 1;
    if (segundos <= 0) {
      clearInterval(temporizador);
      aviso.classList.add("codigo__tiempo--vencido");
      aviso.textContent = "El código venció. Pide uno nuevo.";
      if (bloque) {
        bloque.dataset.vencido = "1";
        const boton = document.querySelector("[data-boton-codigo]");
        if (boton) boton.disabled = true;
      }
      return;
    }
    mostrar();
  }, 1000);

  mostrar();
})();

/* ---------- Botón "Reenviar código": espera 60 segundos ---------- */
(function iniciarReenvio() {
  const boton = document.querySelector("[data-reenviar]");
  if (!boton) return;

  const textoOriginal = boton.textContent.trim();
  let segundos = 60;
  boton.disabled = true;

  const temporizador = setInterval(function () {
    segundos -= 1;
    if (segundos <= 0) {
      clearInterval(temporizador);
      boton.disabled = false;
      boton.textContent = textoOriginal;
      return;
    }
    boton.textContent = textoOriginal + " (" + segundos + " s)";
  }, 1000);

  boton.textContent = textoOriginal + " (" + segundos + " s)";
})();
