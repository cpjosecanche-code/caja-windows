// Prueba de la base local (src/base-local.js) y del puente (src/app-puente.js).
// Se corre con "npm run revisar" (también en GitHub Actions). Si algo falla, se detiene.
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const vm = require('vm');
const assert = require('assert');
const { BaseLocal } = require('../src/base-local');

let n = 0;
const caso = (nombre, fn) => { fn(); n++; console.log('  ✔ ' + nombre); };
const carpeta = fs.mkdtempSync(path.join(os.tmpdir(), 'caja-prueba-'));

console.log('Base local:');
let b = new BaseLocal(carpeta);
if (!b.ok) { console.error('✖ La base no abrió: ' + b.error); process.exit(1); }
console.log('  (motor: ' + b.motor + ')');

const op = (id, tipo, extra = {}) => ({ id, tipo, datos: { turno_id: 't1', total_caja: 100 }, hecha_en: new Date().toISOString(), ...extra });

caso('guarda y lee como localStorage', () => {
  b.guardar('caja-datos', JSON.stringify({ productos: [1, 2, 3] }));
  assert.deepStrictEqual(JSON.parse(b.leer('caja-datos')), { productos: [1, 2, 3] });
  assert.strictEqual(b.leer('no-existe'), null);
});

caso('lo que entra a la cola queda pendiente', () => {
  b.guardar('caja-cola', JSON.stringify([op('a', 'abrir'), op('v1', 'venta', { folio_local: 'SI-1' }), op('v2', 'venta', { folio_local: 'SI-2' })]));
  const r = b.resumen();
  assert.strictEqual(r.pendientes, 3); assert.strictEqual(r.ventas_pendientes, 2);
});

caso('al subir: folio real, rechazada y subida', () => {
  b.guardar('caja-folios', JSON.stringify({ 'SI-1': 501 }));
  b.guardar('caja-cola', JSON.stringify([op('v1', 'venta'), op('v2', 'venta')]));      // "a" ya subió
  b.guardar('caja-folios', JSON.stringify({ 'SI-1': 501 }));
  b.guardar('caja-cola', JSON.stringify([op('v2', 'venta')]));                         // v1 subió
  b.guardar('caja-problemas', JSON.stringify([{ id: 'v2', motivo: 'turno_cerrado' }]));
  b.guardar('caja-cola', '[]');
  const fila = id => b.db.prepare('SELECT * FROM operaciones WHERE id = ?').get(id);
  assert.strictEqual(fila('a').estado, 'subida');
  assert.strictEqual(fila('v1').estado, 'subida'); assert.strictEqual(Number(fila('v1').folio_nube), 501);
  assert.strictEqual(fila('v2').estado, 'rechazada'); assert.strictEqual(fila('v2').motivo, 'turno_cerrado');
  const r = b.resumen();
  assert.strictEqual(r.pendientes, 0); assert.strictEqual(r.subidas_hoy, 2); assert.strictEqual(r.rechazadas_7d, 1);
});

caso('volver a mandar la misma cola no duplica', () => {
  b.guardar('caja-cola', JSON.stringify([op('v3', 'venta')]));
  b.guardar('caja-cola', JSON.stringify([op('v3', 'venta')]));
  assert.strictEqual(b.db.prepare("SELECT COUNT(*) AS n FROM operaciones WHERE id = 'v3'").get().n, 1);
});

caso('respaldo diario', () => {
  const nombre = b.respaldarHoy();
  assert.ok(nombre && fs.existsSync(path.join(carpeta, 'respaldos', nombre)));
  assert.strictEqual(b.respaldarHoy(), nombre);   // una sola copia por día
});

caso('1.15.0: la copia del día se rehace (trae lo nuevo) y no deja .tmp', () => {
  const dir = path.join(carpeta, 'respaldos');
  b.guardar('caja-prueba-copia', 'antes');
  const nombre = b.respaldarHoy();
  b.guardar('caja-prueba-copia', 'despues');
  assert.strictEqual(b.respaldarHoy(), nombre);
  const { DatabaseSync } = require('node:sqlite');
  const c = new DatabaseSync(path.join(dir, nombre));
  assert.strictEqual(c.prepare("SELECT valor FROM datos WHERE clave = 'caja-prueba-copia'").get().valor, 'despues');
  c.close();
  assert.deepStrictEqual(fs.readdirSync(dir).filter(x => x.endsWith('.tmp')), []);
  assert.ok(b.resumen().ultima_copia);
  b.borrar('caja-prueba-copia');
});

caso('1.15.0: se quedan solo 14 copias', () => {
  const dir = path.join(carpeta, 'respaldos');
  for (let i = 1; i <= 20; i++) fs.writeFileSync(path.join(dir, `caja-2020-01-${String(i).padStart(2, '0')}.db`), 'x');
  b.respaldarHoy();
  const l = b.listaRespaldos();
  assert.strictEqual(l.length, 14);
  assert.ok(!l.includes('caja-2020-01-01.db') && l.includes('caja-2020-01-20.db'));
});

caso('sobrevive a cerrar y abrir el programa', () => {
  b.cerrar();
  b = new BaseLocal(carpeta);
  assert.ok(b.ok);
  assert.strictEqual(JSON.parse(b.leer('caja-cola'))[0].id, 'v3');
  assert.strictEqual(b.resumen().pendientes, 1);
});

caso('borrar una clave', () => {
  b.guardar('espera-1-1', '[1]'); b.borrar('espera-1-1');
  assert.strictEqual(b.leer('espera-1-1'), null);
});

// ---------- El puente: la caja usa localStorage y termina en la base ----------
console.log('Puente con la caja:');
const codigo = fs.readFileSync(path.join(__dirname, '..', 'src', 'app-puente.js'), 'utf8');
function cargarPuente(base, lsInicial) {
  // Un Storage nuevo cada vez (el puente cambia Storage.prototype, como en el navegador)
  class Storage {
    constructor(init) { this.m = new Map(Object.entries(init || {})); }
    get length() { return this.m.size; }
    key(i) { return [...this.m.keys()][i] ?? null; }
    getItem(k) { return this.m.has(String(k)) ? this.m.get(String(k)) : null; }
    setItem(k, v) { if (this.lleno) throw new Error('QuotaExceededError'); this.m.set(String(k), String(v)); }
    removeItem(k) { this.m.delete(String(k)); }
  }
  const ls = new Storage(lsInicial);
  const ses = new Storage();
  const dbApi = {
    estado: () => base.ok ? { ok: true, motor: base.motor } : { ok: false, error: 'x' },
    todo: () => ({ ok: true, datos: base.todo() }),
    guardar: (k, v) => { try { return { ok: base.guardar(k, v) }; } catch (e) { return { ok: false, error: e.message }; } },
    borrar: k => ({ ok: base.borrar(k) })
  };
  const win = { cajaApp: { programa: true, imprimir: () => Promise.resolve({ ok: true }), db: dbApi }, localStorage: ls, sessionStorage: ses };
  const ctx = vm.createContext({ window: win, Storage, console: { warn() {}, error() {}, log() {} }, Map, Object, String });
  vm.runInContext(codigo, ctx);
  return { win, ls, ses };
}

const carpeta2 = fs.mkdtempSync(path.join(os.tmpdir(), 'caja-prueba-'));
let b2 = new BaseLocal(carpeta2);
caso('al instalar la versión nueva se pasa la cola que ya había', () => {
  const cola = JSON.stringify([op('x1', 'venta', { folio_local: 'SI-7' })]);
  const { win } = cargarPuente(b2, { 'caja-cola': cola, 'caja-nips': '{"e1":"h"}', 'otra-cosa': '1', 'sb-abc-auth-token': 'tok' });
  assert.strictEqual(b2.leer('caja-cola'), cola);
  assert.strictEqual(b2.leer('caja-nips'), '{"e1":"h"}');
  assert.strictEqual(b2.leer('sb-abc-auth-token'), 'tok');
  assert.strictEqual(b2.leer('otra-cosa'), null);              // solo lo de la caja
  assert.strictEqual(b2.resumen().pendientes, 1);
  assert.strictEqual(win.localStorage.getItem('caja-cola'), cola);
});

caso('lo que guarda la caja va a la base y a localStorage', () => {
  const { win, ls } = cargarPuente(b2, {});
  win.localStorage.setItem('caja-folio-local', '8');
  assert.strictEqual(b2.leer('caja-folio-local'), '8');
  assert.strictEqual(ls.m.get('caja-folio-local'), '8');
  assert.strictEqual(win.localStorage.getItem('caja-folio-local'), '8');
  win.localStorage.setItem('caja-impresion', '{}');            // también lo de impresión (empieza con caja-)
  win.sessionStorage.setItem('caja-x', '1');                   // sessionStorage no se toca
  assert.strictEqual(b2.leer('caja-x'), null);
});

caso('si se borra localStorage, se recupera de la base', () => {
  const { win, ls } = cargarPuente(b2, {});                    // localStorage vacío
  assert.strictEqual(ls.m.get('caja-folio-local'), '8');
  assert.strictEqual(win.localStorage.getItem('sb-abc-auth-token'), 'tok');
});

caso('borrar desde la caja borra en los dos', () => {
  const { win, ls } = cargarPuente(b2, {});
  win.localStorage.removeItem('caja-folio-local');
  assert.strictEqual(b2.leer('caja-folio-local'), null);
  assert.strictEqual(ls.m.has('caja-folio-local'), false);
  assert.strictEqual(win.localStorage.getItem('caja-folio-local'), null);
});

caso('si la base falla, la caja sigue guardando como antes', () => {
  const rota = { ok: true, motor: 'x', todo: () => ({}), guardar: () => { throw new Error('disco lleno'); }, borrar: () => true };
  const { win, ls } = cargarPuente(rota, {});
  win.localStorage.setItem('caja-cola', '[1]');
  assert.strictEqual(ls.m.get('caja-cola'), '[1]');
  assert.strictEqual(win.localStorage.getItem('caja-cola'), '[1]');
});

caso('1.15.0: localStorage lleno pero la base sí guarda → no truena y se lee lo nuevo', () => {
  const { win, ls } = cargarPuente(b2, {});
  win.localStorage.setItem('caja-cola', '["A"]');
  ls.lleno = true;
  win.localStorage.setItem('caja-cola', '["A","B"]');          // no lanza error
  assert.strictEqual(win.localStorage.getItem('caja-cola'), '["A","B"]');
  assert.strictEqual(b2.leer('caja-cola'), '["A","B"]');
  assert.strictEqual(ls.m.get('caja-cola'), '["A"]');           // la copia quedó vieja
});

caso('1.15.0: sin base ni localStorage → lanza error y NO regresa la copia vieja', () => {
  let falla = false;
  const base = { ok: true, motor: 'x', todo: () => ({}), borrar: () => true,
    guardar: (k, v) => { if (falla) throw new Error('disco lleno'); return true; } };
  const { win, ls } = cargarPuente(base, {});
  win.localStorage.setItem('caja-cola', '["A"]');
  ls.lleno = true;
  win.localStorage.setItem('caja-cola', '["A","B"]');          // base sí, localStorage no
  falla = true;
  assert.throws(() => win.localStorage.setItem('caja-cola', '["A","B","C"]'));
  assert.strictEqual(win.localStorage.getItem('caja-cola'), '["A","B"]');   // lo último que sí se guardó
});

b.cerrar(); b2.cerrar();
fs.rmSync(carpeta, { recursive: true, force: true });
fs.rmSync(carpeta2, { recursive: true, force: true });
console.log(`✔ Base local: ${n} pruebas bien`);
