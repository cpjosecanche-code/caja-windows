// Prueba de los avisos de fallas (src/avisos.js) con un Sentry simulado. Se corre con "npm run revisar". Si algo falla, se detiene.
'use strict';
const http = require('http'), fs = require('fs'), os = require('os'), path = require('path');
const { Avisos, textoSeguro, pilaSegura } = require('../src/avisos');
let mal = 0, n = 0;
const ok = (t, c, info) => { n++; if (!c) mal++; console.log((c ? '✔ ' : '✖ ') + t + (c || info === undefined ? '' : '  -> ' + JSON.stringify(info))); };
const esperar = ms => new Promise(r => setTimeout(r, ms));
const hasta = async (f, ms = 3000) => { const t = Date.now(); while (Date.now() - t < ms) { if (await f()) return true; await esperar(15); } return false; };
// Datos inventados que NUNCA deben salir
const PROHIBIDO = ['JUAN', 'PEREZ', 'Danilo', 'Luis', '981', '4321', '5551234', 'correo', 'ejemplo.com', 'CAMM830813', 'usuariowin', '7500810024560', '1,250', 'eyJ'];
(async () => {
  let modo = 'ok'; const recibidos = [];
  const srv = http.createServer((q, r) => { let c = ''; q.on('data', d => c += d); q.on('end', () => {
    if (modo === 'mudo') return;                     // nunca contesta
    if (modo === '429') { r.writeHead(429, { 'retry-after': '120' }); return r.end(); }
    if (modo !== 'ok') { r.writeHead(Number(modo)); return r.end(); }
    recibidos.push({ url: q.url, cuerpo: c, h: q.headers }); r.end('{}'); }); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const dsn = `http://llave@127.0.0.1:${srv.address().port}/77`;
  const nuevo = (mas = {}) => new Avisos({ dsn, carpeta: fs.mkdtempSync(path.join(os.tmpdir(), 'avisos-')), version: '9.9.9', canal: 'tiendas', enviar: fetch, sistema: '10.0.19045',
    origen: () => ({ tienda: 'San José', caja: 'Caja 1' }), ...mas, limites: { espera: 300, ...(mas.limites || {}) } });
  const evento = i => JSON.parse(recibidos[i].cuerpo.split('\n')[2]);

  let a = nuevo();
  const e1 = new TypeError("Cannot read properties of undefined (reading 'precio')");
  e1.stack = "TypeError: x\n    at cobrar (app://caja/index.html:120:7)\n    at C:\\Users\\usuariowin\\AppData\\Local\\main.js:5:2";
  ok('se acepta la falla', a.capturar({ parte: 'pantalla', nombre: e1.name, texto: e1.message, pila: e1.stack }) === true);
  ok('llega a Sentry', await hasta(() => recibidos.length === 1));
  let ev = evento(0);
  ok('dirección y llave', recibidos[0].url === '/api/77/envelope/' && /sentry_key=llave/.test(recibidos[0].h['x-sentry-auth']));
  ok('dice tienda y caja', ev.tags.tienda === 'San José' && ev.tags.caja === 'Caja 1' && ev.exception.values[0].type === 'San José · Caja 1', ev.exception);
  ok('dice qué falló y dónde', /precio/.test(ev.exception.values[0].value) && ev.exception.values[0].stacktrace.frames[1].function === 'cobrar' && ev.exception.values[0].stacktrace.frames[1].lineno === 120, ev.exception.values[0]);
  ok('sin usuario, IP, nombre de la computadora ni historial', !ev.user && !ev.server_name && !ev.breadcrumbs && !ev.request && !ev.extra && !ev.contexts && ev.sdk.settings.infer_ip === 'never');
  ok('ya enviada, no queda guardada', await hasta(async () => (await a.archivos()).length === 0));
  ok('la misma falla no se repite en 10 min', a.capturar({ parte: 'pantalla', nombre: e1.name, texto: e1.message, pila: e1.stack }) === false);

  // --- Datos personales: por cada camino, textos con datos inventados
  a = nuevo({ limites: { porHora: 1000, cola: 1000 } }); let desde = recibidos.length;
  const trampas = ['El cliente JUAN PEREZ tel 9815551234 debe 1,250', "Cajero 'Danilo' NIP 4321", '{"nombre":"JUAN PEREZ","telefono":"9815551234"}',
    'Unexpected token \'J\', "JUAN PEREZ 981" is not valid JSON', 'duplicate key value violates unique constraint: Key (telefono)=(9815551234) already exists',
    'invalid input syntax for type uuid: "JUAN PEREZ"', 'correo juan@ejemplo.com CURP CAMM830813', "ENOENT: no such file, open 'C:\\Users\\usuariowin\\caja.db'",
    'JUAN PEREZ is not defined', "Cannot read properties of undefined (reading 'JUAN PEREZ')", 'Bearer eyJhbGciOi', 'código 7500810024560 no existe', 'JUAN PEREZ is not a function', '"Luis".x is not a function'];
  const pila = "Error: JUAN PEREZ 981\n    at JUAN PEREZ 981 (C:\\Users\\usuariowin\\x.js:1:1)\n    at f (app://caja/index.html?nip=4321&tel=981:9:9)";
  let mandadas = 0;
  for (const parte of ['pantalla', 'programa', 'base', 'impresion', 'actualizacion', 'nube', 'cierre', 'inventada'])
    for (const t of trampas) for (const codigo of ['23505', '42703', 'JUAN PEREZ', undefined])
      if (a.capturar({ parte, texto: t, nombre: 'JUAN PEREZ', codigo, operacion: 'JUAN PEREZ', pila, cliente: 'JUAN PEREZ', extra: { nip: '4321' } })) mandadas++;
  await hasta(() => recibidos.length >= desde + 1 && a.enviando === null, 5000);
  await hasta(async () => (await a.archivos()).length === 0, 8000);
  const salido = recibidos.slice(desde).map(r => { const e = JSON.parse(r.cuerpo.split('\n')[2]); delete e.event_id; delete e.timestamp; return JSON.stringify(e); }).join('\n');
  const fugas = PROHIBIDO.filter(p => salido.includes(p));
  ok(`${trampas.length} textos con datos inventados por 8 caminos: no sale ninguno (${mandadas} avisos revisados)`, mandadas > 20 && recibidos.length - desde === mandadas && salido.length > 1000 && !fugas.length, fugas);
  ok('sí deja pasar lo útil', textoSeguro('column "foo_bar" does not exist', 'nube', '42703') === 'column foo_bar does not exist' && textoSeguro('S.algo.find is not a function', 'pantalla') === 'S.algo.find is not a function'
    && textoSeguro('database or disk is full', 'base') === 'Disco lleno' && textoSeguro('la impresora no contestó (el driver)', 'impresion') === 'La impresora no contestó');
  ok('la pila no lleva carpetas ni usuario de Windows', !/usuariowin|Users/.test(JSON.stringify(pilaSegura(pila))));

  // --- Falta de internet no es falla
  a = nuevo();
  ok('sin internet no avisa', ['Failed to fetch', 'net::ERR_INTERNET_DISCONNECTED', 'getaddrinfo ENOTFOUND github.com', 'The operation was aborted'].every(t => !a.capturar({ parte: 'pantalla', texto: t })));

  // --- Sentry caído, lento, sin internet: se guarda y sale después
  for (const [m, que] of [['503', 'Sentry caído'], ['mudo', 'Sentry que nunca contesta']]) {
    modo = m; a = nuevo(); desde = recibidos.length;
    const t0 = process.hrtime.bigint(); a.capturar({ parte: 'base', texto: 'database or disk is full' }); const ms = Number(process.hrtime.bigint() - t0) / 1e6;
    ok(`${que}: capturar regresa al instante`, ms < 20, ms);
    await esperar(50); await a.enviarPendientes();
    ok(`${que}: se queda guardada`, (await a.archivos()).length === 1);
    modo = 'ok'; await a.enviarPendientes();
    ok(`${que}: sale cuando regresa, una sola vez`, await hasta(() => recibidos.length === desde + 1) && (await a.archivos()).length === 0);
  }
  a = nuevo({ enviar: () => { throw new Error('sin red'); } }); a.capturar({ parte: 'base', texto: 'x' }); await esperar(60); await a.enviarPendientes();
  ok('sin internet: se queda guardada', (await a.archivos()).length === 1);
  modo = '429'; a = nuevo(); a.capturar({ parte: 'base', texto: 'x' }); await esperar(120);
  ok('si Sentry pide esperar, espera', a.pausaHasta > Date.now() + 100000 && (await a.archivos()).length === 1);
  modo = '403'; a = nuevo(); a.capturar({ parte: 'base', texto: 'x' }); await hasta(() => a.rechazado);
  ok('llave desactivada en Sentry: se apaga solo', a.rechazado && a.capturar({ parte: 'base', texto: 'disk I/O error' }) === false);
  modo = 'ok';

  // --- Límites y seguros
  a = nuevo({ enviar: () => { throw new Error('sin red'); } }); let si = 0;
  for (let i = 0; i < 500; i++) if (a.capturar({ parte: 'nube', codigo: 'C' + i })) si++;
  ok('máximo 20 por hora', si === 20, si);
  a = nuevo({ enviar: () => { throw new Error('sin red'); }, limites: { porHora: 1000 } });
  for (let i = 0; i < 60; i++) a.capturar({ parte: 'nube', codigo: 'C' + i });
  await a.serie; await esperar(100); await a.serie; await a.enviarPendientes(); await a.enviarPendientes();
  ok('sin internet guarda máximo 30', (await a.archivos()).length <= 30, (await a.archivos()).length);
  a = nuevo({ apagado: () => true }); ok('apagado en config.json: no avisa', a.capturar({ parte: 'base', texto: 'x' }) === false);
  a = nuevo({ origen: () => { throw new Error('x'); } }); desde = recibidos.length; a.capturar({ parte: 'base', texto: 'x' });
  ok('sin saber la tienda también avisa', await hasta(() => recibidos.length === desde + 1) && evento(desde).tags.tienda === 'Sin tienda');
  a = nuevo({ canal: 'prueba' }); desde = recibidos.length; a.capturar({ parte: 'base', texto: 'x' }); await hasta(() => recibidos.length === desde + 1);
  ok('en el instalador de prueba dice PRUEBA', evento(desde).environment === 'prueba' && /^PRUEBA · San José/.test(evento(desde).exception.values[0].type));
  ok('nunca lanza error', [null, undefined, 5, { texto: { toString() { throw new Error('x'); } } }].every(x => { try { a.capturar(x); return true; } catch (e) { return false; } }));
  await esperar(200);
  const archivo = path.join(os.tmpdir(), 'avisos-no-carpeta-' + process.pid); fs.writeFileSync(archivo, '');
  a = nuevo({ carpeta: archivo }); desde = recibidos.length; a.capturar({ parte: 'base', texto: 'ENOSPC' });
  ok('si no puede guardar en disco, lo manda directo', await hasta(() => recibidos.length === desde + 1));
  srv.close(); srv.closeAllConnections();
  console.log(mal ? `\nFALLARON ${mal} de ${n}` : `\nAvisos de fallas: ${n}/${n}`);
  process.exit(mal ? 1 : 0);
})();
