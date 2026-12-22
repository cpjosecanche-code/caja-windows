// Se carga antes que la caja (lo agrega scripts/preparar-caja.js).
// La caja (caja/index.html) es el mismo archivo de Netlify: aquí se le cambian dos cosas
// solo dentro del programa de Windows, sin tocar su código.
(function () {
  'use strict';
  var app = window.cajaApp;
  if (!app) return;

  // ---------- 0. Avisos de fallas (versión 1.16.0) ----------
  // Solo escucha: no cambia lo que hace la caja ni espera respuesta. La limpieza de datos se hace en src/avisos.js.
  if (app.falla) {
    var mandadas = [];
    var avisar = function (d) {
      try {
        var t = Date.now();
        mandadas = mandadas.filter(function (x) { return t - x < 60000; });
        if (mandadas.length >= 10) return;   // un error que se repite sin parar no debe estorbar
        mandadas.push(t);
        try { if (typeof S !== 'undefined' && S && S.estado) { d.tienda = S.estado.tienda; d.caja = S.estado.caja; } } catch (e) {}
        app.falla(d);
      } catch (e) {}
    };
    window.addEventListener('error', function (e) {
      var x = e && e.error;
      avisar({ parte: 'pantalla', nombre: x && x.name, texto: (x && x.message) || (e && e.message), codigo: x && x.code, pila: x && x.stack });
    });
    window.addEventListener('unhandledrejection', function (e) {
      var x = e && e.reason;
      avisar({ parte: 'pantalla', nombre: x && x.name, texto: (x && x.message) || x, codigo: x && x.code, pila: x && x.stack });
    });
    // Error de la nube: la caja ya le avisa al propietario con avisarErrorSistema; aquí además se manda a Sentry.
    document.addEventListener('DOMContentLoaded', function () {
      var antes = window.avisarErrorSistema;
      if (typeof antes !== 'function') return;
      window.avisarErrorSistema = function (nombre, error) {
        avisar({ parte: 'nube', operacion: nombre, codigo: error && error.code, texto: error && error.message });
        return antes.apply(this, arguments);
      };
    });
  }

  // ---------- 1. Impresión directa ----------
  // window.print() imprime directo, sin la ventana de impresión.
  if (app.imprimir) {
    // Además se manda el ticket ya armado para impresora térmica (ESC/POS, con las funciones de la caja):
    // el programa lo usa si en 🖨 Impresora se eligió "Directo a la impresora de tickets" (versión 1.5.1).
    var ticketTermico = function () {
      try {
        var el = document.getElementById('ticket');
        if (!el || typeof window.ticketEscPos !== 'function') return null;
        var c = typeof window.confImp === 'function' ? window.confImp() : { papel: 58 };
        return window.ticketEscPos(el, c.papel === 80 ? 48 : 32);
      } catch (e) { console.error('ticket ESC/POS', e); return null; }
    };
    window.print = function () {
      app.imprimir(ticketTermico()).then(function (r) {
        if (!r || typeof window.avisoImpresora !== 'function') return;
        if (r.ok === false) {
          window.avisoImpresora('No se pudo imprimir' + (r.motivo ? ' (' + r.motivo + ')' : '')
            + '. Revisa que la impresora esté prendida y con papel, y elígela en el botón 🖨 Impresora.');
        } else if (r.aviso) {
          window.avisoImpresora(r.aviso);
        }
      });
    };
  }

  // ---------- 1b. Elegir, predefinir y probar la impresora (versión 1.5.0) ----------
  // Se agrega una sección a la ventana 🖨 Impresora de la caja (sin tocar caja/index.html).
  if (app.impresoras) {
    var escH = function (t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var papelElegido = function (modal) {
      var r = modal.querySelector('[name=imPapel]:checked');
      return r ? Number(r.value) : 58;
    };
    var ponerSeccion = function (modal) {
      var prueba = modal.querySelector('#imPrueba');
      if (!prueba || modal.querySelector('#imWin')) return;
      var pie = prueba.closest('.pie');
      var caja = document.createElement('div');
      caja.id = 'imWin';
      caja.style.cssText = 'border:1px solid var(--borde);border-radius:10px;padding:10px 12px;margin:10px 0;background:var(--hov)';
      caja.innerHTML = '<label style="margin-top:0">Impresora de Windows para los tickets</label>'
        + '<select id="imWinSel" style="width:100%;font-size:16px;padding:6px"><option>Buscando impresoras…</option></select>'
        + '<div id="imWinEdo" class="suave" style="margin:6px 0"></div>'
        + '<div style="margin:4px 0 8px"><b style="font-weight:600">Cómo mandarle el ticket</b>'
        + '<label style="display:flex;gap:8px;align-items:center;font-weight:400;margin:4px 0"><input type="radio" name="imWinForma" value="directo" style="width:auto"> '
        + 'Directo a la impresora de tickets (recomendado: corta el papel y abre el cajón)</label>'
        + '<label style="display:flex;gap:8px;align-items:center;font-weight:400;margin:4px 0"><input type="radio" name="imWinForma" value="driver" style="width:auto"> '
        + 'Con el driver de Windows (como antes)</label></div>'
        + '<div style="display:flex;gap:8px;flex-wrap:wrap">'
        + '<button type="button" class="sec" id="imWinProbar">🧾 Probar esta impresora</button>'
        + '<button type="button" class="verde" id="imWinFijar">⭐ Dejarla predefinida</button>'
        + '<button type="button" class="sec" id="imWinRecargar" title="Volver a buscar impresoras">🔄</button></div>'
        + '<div id="imWinMsg" style="margin-top:8px"></div>'
        + '<div id="imWinUsb" class="msg aviso" style="display:none">En esta computadora con Windows elige arriba "Cómo imprime: Normal". '
        + 'El modo "Directo por USB" es solo para la tablet Android y en Windows no imprime.</div>';
      pie.parentNode.insertBefore(caja, pie);

      var sel = caja.querySelector('#imWinSel'), edo = caja.querySelector('#imWinEdo'), msg = caja.querySelector('#imWinMsg');
      var datos = { lista: [], elegida: '', forma: 'driver' };
      var forma = function () { var r = caja.querySelector('[name=imWinForma]:checked'); return r ? r.value : 'driver'; };
      var mensaje = function (t, tipo) {
        msg.className = t ? 'msg ' + (tipo || '') : '';
        msg.textContent = t;
      };
      var pintarEstado = function () {
        var n = sel.value, p = null;
        for (var i = 0; i < datos.lista.length; i++) if (datos.lista[i].nombre === n) p = datos.lista[i];
        if (!n) { var d = datos.lista.filter(function (x) { return x.predeterminada; })[0]; p = d || null; }
        var t = (n === datos.elegida && forma() === datos.forma ? '⭐ Así está predefinida en esta caja. ' : 'Todavía no está guardada así. ');
        if (p) t += 'Estado en Windows: ' + p.estado + (p.problema ? ' ⚠' : '') + '.';
        edo.textContent = t;
      };
      var cargar = function () {
        mensaje('');
        app.impresoras().then(function (r) {
          datos = r || datos;
          var pred = datos.lista.filter(function (x) { return x.predeterminada; })[0];
          var ops = '<option value="">La predeterminada de Windows' + (pred ? ' (' + escH(pred.nombre) + ')' : '') + '</option>';
          datos.lista.forEach(function (p) {
            ops += '<option value="' + escH(p.nombre) + '">' + escH(p.nombre) + (p.estado !== 'Lista' ? ' — ' + escH(p.estado) : '') + '</option>';
          });
          if (datos.elegida && !datos.existe) {
            ops += '<option value="' + escH(datos.elegida) + '">' + escH(datos.elegida) + ' — YA NO EXISTE</option>';
          }
          sel.innerHTML = ops;
          sel.value = datos.elegida || '';
          var rf = caja.querySelector('[name=imWinForma][value=' + (datos.forma === 'directo' ? 'directo' : 'driver') + ']');
          if (rf) rf.checked = true;
          if (!datos.lista.length) mensaje('Windows no tiene ninguna impresora instalada. Revisa el driver en Configuración → Impresoras.', 'err');
          else if (datos.elegida && !datos.existe) mensaje('La impresora guardada "' + datos.elegida + '" ya no existe en Windows (pasa al actualizar el driver). Elige la nueva de la lista, pruébala y déjala predefinida.', 'err');
          pintarEstado();
        });
      };
      sel.onchange = function () { mensaje(''); pintarEstado(); };
      caja.querySelectorAll('[name=imWinForma]').forEach(function (r) { r.onchange = function () { mensaje(''); pintarEstado(); }; });
      caja.querySelector('#imWinRecargar').onclick = cargar;
      caja.querySelector('#imWinFijar').onclick = function () {
        var r = app.impresoraGuardar(sel.value, forma());
        if (r && r.ok) {
          datos.elegida = sel.value; datos.forma = forma(); datos.existe = true;
          mensaje('Listo: los tickets de esta caja saldrán en ' + (sel.value || 'la predeterminada de Windows')
            + (forma() === 'directo' ? ', directo a la impresora de tickets.' : ', con el driver de Windows.'), 'ok');
        } else mensaje('No se pudo guardar.', 'err');
        pintarEstado();
      };
      caja.querySelector('#imWinProbar').onclick = function () {
        var b = this; b.disabled = true;
        mensaje('Mandando la prueba a ' + (sel.value || 'la predeterminada de Windows') + '…');
        app.impresoraPrueba(sel.value, papelElegido(modal), forma()).then(function (r) {
          b.disabled = false;
          if (r && r.ok) mensaje('Windows recibió la prueba. Si salió el papel, toca "⭐ Dejarla predefinida". Si NO salió nada: revisa que esté prendida y con papel, y en Windows → Impresoras → esa impresora → "Abrir cola" que no esté en pausa ni "Sin conexión".', 'ok');
          else mensaje('No se pudo imprimir' + (r && r.motivo ? ': ' + r.motivo : '') + '.'
            + (forma() === 'driver' ? ' Prueba con "Directo a la impresora de tickets".' : ' Prueba con otra de la lista.'), 'err');
        });
      };
      // "Guardar" e "Imprimir prueba" de la caja también dejan predefinida la impresora elegida
      pie.addEventListener('click', function (ev) {
        if (ev.target && (ev.target.id === 'imOk' || ev.target.id === 'imPrueba') && sel.options.length
            && (sel.value !== datos.elegida || forma() !== datos.forma)
            && !/YA NO EXISTE/.test(sel.options[sel.selectedIndex].text)) {
          var r = app.impresoraGuardar(sel.value, forma());
          if (r && r.ok) { datos.elegida = sel.value; datos.forma = forma(); datos.existe = true; }
        }
      }, true);
      var revisarUsb = function () {
        var u = modal.querySelector('[name=imModo][value=usb]');
        caja.querySelector('#imWinUsb').style.display = u && u.checked ? '' : 'none';
      };
      modal.querySelectorAll('[name=imModo]').forEach(function (r) { r.addEventListener('change', revisarUsb); });
      revisarUsb();
      cargar();
    };
    var vigilar = function () {
      var modal = document.getElementById('modal');
      if (!modal) return false;
      new MutationObserver(function () { ponerSeccion(modal); }).observe(modal, { childList: true });
      return true;
    };
    if (!vigilar()) document.addEventListener('DOMContentLoaded', vigilar);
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
    // 1.15.0: sin base ni localStorage NO se borra lo que había en memoria (es lo último que sí quedó en la base);
    // si se borrara, la caja leería la copia vieja de localStorage y en la siguiente escritura podría perder operaciones.
    // Se lanza el error para que la caja sepa que NO se guardó (encolar → "No se guardó").
    if (!enBase) { if (errLS) throw errLS; memoria.delete(k); }
  };
  proto.removeItem = function (k) {
    if (this === ls && CLAVES.test(String(k))) { k = String(k); memoria.delete(k); app.db.borrar(k); }
    return orig.removeItem.apply(this, arguments);
  };
  window.cajaBaseLocal = { motor: est.motor, claves: memoria.size };
})();
