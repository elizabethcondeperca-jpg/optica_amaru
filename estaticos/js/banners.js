/* =============================================================================
   BANNERS · Óptica Amaru
   Carrusel de publicidad (parciales/_banners.html). El deslizamiento con el
   dedo lo hace el CSS (scroll-snap); aquí van:
   - las flechas y los puntos (ir al banner anterior, siguiente o a uno),
   - marcar el punto del banner que se ve,
   - pasar solo cada 6 segundos (se detiene con el mouse encima, al tocarlo o
     si la persona pidió menos movimiento en su equipo).
   ============================================================================= */

document.querySelectorAll("[data-banners]").forEach(function (carrusel) {
  const pista = carrusel.querySelector("[data-banners-pista]");
  const puntos = carrusel.querySelectorAll("[data-banners-punto]");
  const total = pista.children.length;
  if (total < 2) {
    return;
  }

  // Cuál banner se ve (0, 1, 2...)
  function actual() {
    return Math.round(pista.scrollLeft / pista.clientWidth);
  }

  function irA(numero) {
    const destino = (numero + total) % total;          // del último vuelve al primero
    pista.scrollTo({ left: destino * pista.clientWidth });
  }

  carrusel.querySelector("[data-banners-anterior]").addEventListener("click", function () {
    irA(actual() - 1);
  });
  carrusel.querySelector("[data-banners-siguiente]").addEventListener("click", function () {
    irA(actual() + 1);
  });
  puntos.forEach(function (punto) {
    punto.addEventListener("click", function () {
      irA(Number(punto.dataset.bannersPunto));
    });
  });

  // Al deslizar, se marca el punto del banner que quedó a la vista
  pista.addEventListener("scroll", function () {
    const visible = actual();
    puntos.forEach(function (punto, numero) {
      if (numero === visible) {
        punto.setAttribute("aria-current", "true");
      } else {
        punto.removeAttribute("aria-current");
      }
    });
  });

  // Paso automático
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    return;
  }
  let pausado = false;
  carrusel.addEventListener("mouseenter", function () { pausado = true; });
  carrusel.addEventListener("mouseleave", function () { pausado = false; });
  carrusel.addEventListener("focusin", function () { pausado = true; });
  carrusel.addEventListener("focusout", function () { pausado = false; });
  pista.addEventListener("touchstart", function () { pausado = true; }, { passive: true });
  window.setInterval(function () {
    if (!pausado && !document.hidden) {
      irA(actual() + 1);
    }
  }, 6000);
});
