// Se carga antes que la caja (lo agrega scripts/preparar-caja.js).
// Dentro del programa de Windows, window.print() imprime directo, sin la ventana de impresión.
(function () {
  'use strict';
  if (!window.cajaApp || !window.cajaApp.imprimir) return;
  window.print = function () {
    window.cajaApp.imprimir().then(function (r) {
      if (r && r.ok === false && typeof window.avisoImpresora === 'function') {
        window.avisoImpresora('No se pudo imprimir' + (r.motivo ? ' (' + r.motivo + ')' : '')
          + '. Revisa que la impresora esté prendida y con papel. Para elegir la impresora: Ctrl + Shift + P.');
      }
    });
  };
})();
