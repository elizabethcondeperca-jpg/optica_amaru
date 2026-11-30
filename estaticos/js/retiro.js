/* =============================================================================
   RETIRO · Óptica Amaru (pedidos/personal/retiro.html y garantías · HU30)
   Leer el QR de la cédula de quien retira:
   1. Con un lector de QR (funciona como teclado): escribe el texto en el campo.
   2. Con la cámara del computador, teléfono o tablet: el botón "Escanear con
      la cámara" la abre y revisa la imagen hasta encontrar el QR. Usa
      BarcodeDetector si el navegador lo trae (Chrome en Android) y, si no,
      la librería jsQR (js/librerias/jsQR.js), que funciona en cualquiera.
   Después muestra el RUN leído y activa "Registrar retiro" (firma_presupuesto.js).
   El backend vuelve a revisar que el RUN sea el de quien retira.
   ============================================================================= */

const bloqueQr = document.querySelector("[data-qr]");

if (bloqueQr) {
  const campoQr = bloqueQr.querySelector("[data-qr-texto]");
  const resultado = bloqueQr.querySelector("[data-qr-resultado]");
  const botonCamara = bloqueQr.querySelector("[data-qr-camara]");
  const textoBoton = bloqueQr.querySelector("[data-qr-camara-texto]");
  const video = bloqueQr.querySelector("[data-qr-video]");
  const AYUDA = "Con un lector de QR conectado, haz clic aquí y escanea.";

  let camara = null;          // la cámara abierta (para poder apagarla)
  let revisar = null;         // el temporizador que busca el QR

  // Saca el RUN del enlace del QR (…docstatus?RUN=15234678-9&type=CEDULA…)
  function leerRun(texto) {
    const busqueda = texto.match(/RUN=([0-9]+-[0-9kK])/);
    return busqueda ? busqueda[1].toUpperCase() : "";
  }

  function mostrarRun() {
    const run = leerRun(campoQr.value);
    if (run) {
      resultado.textContent = "RUN leído: " + run;
    } else if (campoQr.value.trim()) {
      resultado.textContent = "Ese QR no es el de una cédula chilena. Prueba otra vez.";
    } else {
      resultado.textContent = AYUDA;
    }
    // Avisa a firma_presupuesto.js para que revise el botón
    campoQr.form.dispatchEvent(new Event("input"));
  }

  campoQr.addEventListener("input", mostrarRun);

  /* ---------- Leer el QR de la imagen de la cámara ---------- */
  // Devuelve una función que mira el video y entrega el texto del QR (o "")
  async function crearLector() {
    if ("BarcodeDetector" in window) {
      try {
        const formatos = await BarcodeDetector.getSupportedFormats();
        if (formatos.includes("qr_code")) {
          const detector = new BarcodeDetector({ formats: ["qr_code"] });
          return async function () {
            const codigos = await detector.detect(video);
            return codigos.length ? codigos[0].rawValue : "";
          };
        }
      } catch (error) {
        // Sigue con jsQR
      }
    }
    if (window.jsQR) {
      const lienzo = document.createElement("canvas");
      const contexto = lienzo.getContext("2d", { willReadFrequently: true });
      return async function () {
        if (!video.videoWidth) {
          return "";
        }
        lienzo.width = video.videoWidth;
        lienzo.height = video.videoHeight;
        contexto.drawImage(video, 0, 0, lienzo.width, lienzo.height);
        const imagen = contexto.getImageData(0, 0, lienzo.width, lienzo.height);
        const codigo = window.jsQR(imagen.data, imagen.width, imagen.height, { inversionAttempts: "dontInvert" });
        return codigo ? codigo.data : "";
      };
    }
    return null;
  }

  /* ---------- Abrir y apagar la cámara ---------- */
  function apagarCamara() {
    clearInterval(revisar);
    revisar = null;
    if (camara) {
      camara.getTracks().forEach(function (pista) { pista.stop(); });
      camara = null;
    }
    video.hidden = true;
    video.srcObject = null;
    textoBoton.textContent = "Escanear con la cámara";
  }

  // Un mensaje claro según por qué no se abrió la cámara
  function mensajeError(error) {
    if (error.name === "NotAllowedError") {
      return "No hay permiso para usar la cámara. Actívalo en el candado junto a la dirección de la página, o usa un lector de QR.";
    }
    if (error.name === "NotFoundError" || error.name === "OverconstrainedError") {
      return "No encontramos una cámara en este equipo. Usa un lector de QR.";
    }
    if (error.name === "NotReadableError") {
      return "Otro programa está usando la cámara. Ciérralo y prueba de nuevo.";
    }
    return "No se pudo abrir la cámara. Usa un lector de QR.";
  }

  async function abrirCamara() {
    const leer = await crearLector();
    if (!leer) {
      resultado.textContent = "Este navegador no puede leer QR con la cámara. Usa un lector de QR.";
      return;
    }
    resultado.textContent = "Abriendo la cámara… Si el navegador pregunta, permite usarla.";
    try {
      camara = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" } } });
    } catch (error) {
      resultado.textContent = mensajeError(error);
      return;
    }
    video.srcObject = camara;
    video.hidden = false;
    await video.play();
    textoBoton.textContent = "Detener cámara";
    resultado.textContent = "Apunta la cámara al QR de la parte de atrás de la cédula.";

    // Revisa la imagen cada 0,4 s hasta encontrar el QR
    revisar = setInterval(async function () {
      let texto = "";
      try {
        texto = await leer();
      } catch (error) {
        texto = "";
      }
      if (texto) {
        apagarCamara();
        campoQr.value = texto;
        mostrarRun();
      }
    }, 400);
  }

  // La cámara solo funciona en una página segura (https o el mismo computador)
  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
    botonCamara.hidden = false;
    botonCamara.addEventListener("click", function () {
      if (camara) {
        apagarCamara();
        resultado.textContent = AYUDA;
      } else {
        abrirCamara();
      }
    });
  }

  mostrarRun();
}
