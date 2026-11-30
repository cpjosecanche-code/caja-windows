// Se carga antes que la caja (lo agrega scripts/preparar-caja.js).
// La caja (caja/index.html) es el mismo archivo de Netlify: aquí se le cambian dos cosas
// solo dentro del programa de Windows, sin tocar su código.
(function () {
  'use strict';
  var app = window.cajaApp;
  if (!app) return;

  // ---------- 1. Impresión directa ----------
  // window.print() imprime directo, sin la ventana de impresión.
  if (app.imprimir) {
    window.print = function () {
      app.imprimir().then(function (r) {
        if (r && r.ok === false && typeof window.avisoImpresora === 'function') {
          window.avisoImpresora('No se pudo imprimir' + (r.motivo ? ' (' + r.motivo + ')' : '')
            + '. Revisa que la impresora esté prendida y con papel. Para elegir la impresora: Ctrl + Shift + P.');
        }
      });
    };
  }

  // ---------- 2. Base de datos local (etapa 2a) ----------
  // Lo que la caja guarda en localStorage (cola sin internet, catálogo, NIP, ventas en espera,
  // sesión) se guarda también en la base SQLite del programa, y se lee de ahí.
  // localStorage se sigue escribiendo como copia: si la base fallara, la caja sigue igual que antes.
  if (!app.db) return;
  var CLAVES = /^(caja-|espera-|sb-)/;
  var est = app.db.estado();
  if (!est || !est.ok) { console.warn('Base local no disponible:', est && est.error); return; }
  var r = app.db.todo();
  if (!r || !r.ok) { console.warn('Base local no se pudo leer:', r && r.error); return; }

  var memoria = new Map(Object.entries(r.datos || {}));
  var proto = Storage.prototype;
  var orig = { getItem: proto.getItem, setItem: proto.setItem, removeItem: proto.removeItem, key: proto.key };
  var ls = window.localStorage;

  // Primera vez con la base: se pasa lo que ya había en localStorage (no se pierde la cola de antes).
  // Si localStorage se borró, se recupera desde la base.
  try {
    var enLS = [];
    for (var i = 0; i < ls.length; i++) { var k = orig.key.call(ls, i); if (k && CLAVES.test(k)) enLS.push(k); }
    enLS.forEach(function (k) {
      if (memoria.has(k)) return;
      var v = orig.getItem.call(ls, k);
      if (v == null) return;
      var g = app.db.guardar(k, v);
      if (g && g.ok) memoria.set(k, v);
    });
    memoria.forEach(function (v, k) {
      if (orig.getItem.call(ls, k) == null) { try { orig.setItem.call(ls, k, v); } catch (e) {} }
    });
  } catch (e) { console.warn('Base local: no se pudo pasar localStorage', e); }

  proto.getItem = function (k) {
    if (this === ls && CLAVES.test(String(k))) {
      k = String(k);
      if (memoria.has(k)) return memoria.get(k);
    }
    return orig.getItem.apply(this, arguments);
  };
  proto.setItem = function (k, v) {
    if (this !== ls || !CLAVES.test(String(k))) return orig.setItem.apply(this, arguments);
    k = String(k); v = String(v);
    var g = app.db.guardar(k, v), enBase = !!(g && g.ok), errLS = null;
    if (enBase) memoria.set(k, v);
    else console.error('Base local: no se pudo guardar ' + k, g && g.error);
    try { orig.setItem.call(ls, k, v); } catch (e) { errLS = e; }
    if (!enBase) { memoria.delete(k); if (errLS) throw errLS; }   // sin base ni localStorage: la caja avisa
  };
  proto.removeItem = function (k) {
    if (this === ls && CLAVES.test(String(k))) { k = String(k); memoria.delete(k); app.db.borrar(k); }
    return orig.removeItem.apply(this, arguments);
  };
  window.cajaBaseLocal = { motor: est.motor, claves: memoria.size };
})();
