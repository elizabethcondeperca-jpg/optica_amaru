/* =============================================================================
   FIRMA DEL PRESUPUESTO · Óptica Amaru (pedidos/firmar_presupuesto.html · HU24)
   1. Recuadro para dibujar la firma con el dedo o el mouse (canvas).
   2. "Borrar firma" limpia el recuadro.
   3. Guarda el dibujo como imagen en el campo oculto name="firma".
   4. Activa "Firmar y enviar pedido" solo con la casilla marcada y la
      firma dibujada (o el código de 6 dígitos completo, o el QR de la
      cédula en el retiro: pedidos/personal/retiro.html).
   Las pestañas "Dibujar firma" / "Código por correo" son solo CSS (:has).
   ============================================================================= */

const formularioFirma = document.querySelector("[data-firma]");

if (formularioFirma) {
  const lienzo = formularioFirma.querySelector("[data-firma-lienzo]");
  const pincel = lienzo.getContext("2d");
  const campoImagen = formularioFirma.querySelector("[data-firma-imagen]");
  const botonBorrar = formularioFirma.querySelector("[data-firma-borrar]");
  const casillaAcepto = formularioFirma.querySelector("[data-firma-acepto]");
  const botonEnviar = formularioFirma.querySelector("[data-firma-enviar]");
  const campoCodigo = formularioFirma.querySelector("[data-codigo-valor]");

  let dibujando = false;
  let hayFirma = false;

  // Trazo negro, redondeado y un poco grueso para que se vea bien
  pincel.lineWidth = 4;
  pincel.lineCap = "round";
  pincel.lineJoin = "round";
  pincel.strokeStyle = "#1A1A1A";

  /* ---------- 1. Dibujar ---------- */
  // Convierte la posición del dedo o mouse a coordenadas del canvas
  // (el canvas mide 600 x 260 pero en pantalla se ve más chico).
  function posicion(evento) {
    const medidas = lienzo.getBoundingClientRect();
    return {
      x: (evento.clientX - medidas.left) * (lienzo.width / medidas.width),
      y: (evento.clientY - medidas.top) * (lienzo.height / medidas.height),
    };
  }

  lienzo.addEventListener("pointerdown", function (evento) {
    dibujando = true;
    lienzo.setPointerCapture(evento.pointerId);
    const punto = posicion(evento);
    pincel.beginPath();
    pincel.moveTo(punto.x, punto.y);
  });

  lienzo.addEventListener("pointermove", function (evento) {
    if (!dibujando) return;
    const punto = posicion(evento);
    pincel.lineTo(punto.x, punto.y);
    pincel.stroke();
    hayFirma = true;
  });

  function terminarTrazo() {
    if (!dibujando) return;
    dibujando = false;
    // 3. Guarda la firma como imagen PNG para enviarla al backend
    if (hayFirma) {
      campoImagen.value = lienzo.toDataURL("image/png");
    }
    revisarBoton();
  }

  lienzo.addEventListener("pointerup", terminarTrazo);
  lienzo.addEventListener("pointerleave", terminarTrazo);

  /* ---------- 2. Borrar ---------- */
  botonBorrar.addEventListener("click", function () {
    pincel.clearRect(0, 0, lienzo.width, lienzo.height);
    hayFirma = false;
    campoImagen.value = "";
    revisarBoton();
  });

  /* ---------- 4. Activar el botón de enviar ---------- */
  function metodoElegido() {
    return formularioFirma.querySelector("[data-firma-metodo]:checked").value;
  }

  function revisarBoton() {
    let firmado;
    if (metodoElegido() === "dibujo") {
      firmado = hayFirma;
    } else if (metodoElegido() === "qr") {
      // Retiro con el QR de la cédula (js/retiro.js llena este campo)
      const campoQr = formularioFirma.querySelector("[data-qr-texto]");
      firmado = campoQr && campoQr.value.includes("RUN=");
    } else {
      firmado = campoCodigo && campoCodigo.value.length === 6;
    }
    botonEnviar.disabled = !(firmado && casillaAcepto.checked);
  }

  casillaAcepto.addEventListener("change", revisarBoton);
  formularioFirma.querySelectorAll("[data-firma-metodo]").forEach(function (opcion) {
    opcion.addEventListener("change", revisarBoton);
  });
  // Cada vez que se escribe un dígito del código
  formularioFirma.addEventListener("input", revisarBoton);
}
