'use strict';
// =====================================================================
//  Avisos de fallas a Sentry (versión 1.16.0)
//  Reglas del propietario: sin datos de clientes ni empleados, NUNCA afecta el cobro, y dice de qué tienda viene.
//   · No se usa el paquete de Sentry (junta datos por su cuenta: pantalla, consola, direcciones, memoria). Aquí se arma
//     el aviso a mano y solo lleva lo que está en `armar()`.
//   · Todo texto pasa por `textoSeguro()`: solo salen mensajes conocidos del motor. Lo desconocido sale "(texto omitido)".
//   · `capturar()` regresa de inmediato y nunca lanza error. El envío va aparte, con tiempo límite.
//   · Sin internet se guardan en avisos-fallas\ (máx. 30, 7 días) y salen después.
//  Apagar en una computadora: config.json → "avisosFallas": false. Apagar en todas: desactivar la llave (DSN) en Sentry.
// =====================================================================
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

// Dirección de envío del proyecto modeloramas-tenabo/caja-windows. Solo sirve para MANDAR avisos (no para leerlos).
const DSN = 'https://ded93dfb0a6e75e5aea07e8f2e6bb986@o4512641417084928.ingest.us.sentry.io/4512641478688768';

const MIN = 60 * 1000;
const LIMITES = { repetida: 10 * MIN, porHora: 20, cola: 30, dias: 7, espera: 8000, reintento: 5 * MIN };

// Las únicas partes que puede llevar un aviso
const PARTES = {
  pantalla: 'Error en la pantalla de la caja',
  programa: 'Error en el programa de Windows',
  cierre: 'La pantalla se cerró sola',
  base: 'No se pudo guardar en la computadora',
  impresion: 'No se pudo imprimir',
  actualizacion: 'No se pudo actualizar el programa',
  nube: 'Error de la nube',
  prueba: 'Aviso de prueba'
};
const ARCHIVOS = new Set(['index.html', 'panel.html', 'revision.html', 'inicio.html', 'app-puente.js', 'supabase.js',
  'main.js', 'preload.js', 'base-local.js', 'dvr.js', 'avisos.js']);
const TIPOS_JS = new Set(['Error', 'TypeError', 'ReferenceError', 'RangeError', 'SyntaxError', 'EvalError', 'URIError',
  'QuotaExceededError', 'InvalidStateError', 'NotFoundError', 'DataCloneError', 'SecurityError', 'NotAllowedError']);

// Lo que es falta de internet no es una falla
const DE_RED = /failed to fetch|networkerror|network request failed|load failed|net::ERR_(?!FILE|INVALID)|ENOTFOUND|ECONN|ETIMEDOUT|EAI_AGAIN|EHOSTUNREACH|ENETUNREACH|EPIPE|socket hang up|abort|timed? ?out|AuthRetryableFetchError/i;
const esDeRed = t => DE_RED.test(String(t || ''));

const NOMBRE = '[A-Za-z_$][\\w$]{0,40}';
const CADENA = `(?:${NOMBRE}|\\(intermediate value\\))(?:\\.${NOMBRE}|\\(\\.\\.\\.\\)){0,6}`;
// Mensajes del motor de JavaScript: se reconocen completos y se vuelven a escribir. Nada más pasa.
const CONOCIDOS = [
  [new RegExp(`^Cannot (read|set) properties of (undefined|null)(?: \\((?:reading|setting) '(${NOMBRE})'\\))?$`), m => `Cannot ${m[1]} properties of ${m[2]}${m[3] ? ` ('${m[3]}')` : ''}`],
  [new RegExp(`^(${CADENA}) is not (a function|defined|iterable|a constructor)$`), m => `${m[1]} is not ${m[2]}`],
  [new RegExp(`^(?:undefined|null) is not iterable`), () => 'undefined is not iterable'],
  [new RegExp(`^Cannot access '(${NOMBRE})' before initialization$`), m => `Cannot access '${m[1]}' before initialization`],
  [/^Assignment to constant variable\.?$/, () => 'Assignment to constant variable'],
  [/^Maximum call stack size exceeded$/, () => 'Maximum call stack size exceeded'],
  [/^Invalid (array length|time value|date)$/i, m => 'Invalid ' + m[1].toLowerCase()],
  [/JSON/, () => 'Datos con formato JSON no válido'],
  [/quota/i, () => 'Se llenó el espacio de guardado (quota)'],
  [/database or disk is full|SQLITE_FULL|ENOSPC/i, () => 'Disco lleno'],
  [/database is locked|SQLITE_BUSY/i, () => 'Base de datos ocupada'],
  [/malformed|not a database|SQLITE_CORRUPT|SQLITE_NOTADB/i, () => 'Base de datos dañada'],
  [/disk I\/O error|SQLITE_IOERR/i, () => 'Error de lectura o escritura del disco'],
  [/readonly database|SQLITE_READONLY|EACCES|EPERM/i, () => 'Sin permiso para escribir'],
  [/sha512|checksum/i, () => 'La descarga llegó dañada'],
  [/ENOENT/, () => 'No se encontró un archivo'],
  [/EBUSY/, () => 'Archivo ocupado por otro programa']
];
const IMPRESORA = [
  [/ya no existe/i, 'La impresora elegida ya no existe en Windows'],
  [/no contest/i, 'La impresora no contestó'],
  [/cancel/i, 'Windows canceló la impresión'],
  [/no se pudo abrir la impresora/i, 'No se pudo abrir la impresora'],
  [/no aceptó el trabajo/i, 'Windows no aceptó el trabajo'],
  [/no se pudo mandar todo/i, 'No se pudo mandar todo a la impresora'],
  [/no se pudo preparar/i, 'No se pudo preparar el ticket'],
  [/no hay impresora/i, 'No hay impresora elegida'],
  [/no había nada/i, 'No había nada que imprimir'],
  [/no pudo mandar el trabajo/i, 'Windows no pudo mandar el trabajo']
];
const OMITIDO = '(texto omitido)';

function textoSeguro(texto, parte, codigo) {
  const t = String(texto == null ? '' : texto).trim().slice(0, 600);
  if (parte === 'impresion') { const r = IMPRESORA.find(x => x[0].test(t)); return r ? r[1] : OMITIDO; }
  if (parte === 'nube') {
    // Solo los errores 42xxx (algo mal escrito en la función) hablan de tablas y columnas; los demás pueden traer datos.
    const m = /^42/.test(codigo || '') && /^(column|relation|function|operator|type|schema) "?([a-z_][a-z0-9_.]{0,60})"?.* (does not exist|is ambiguous)$/s.exec(t);
    const a = /^42/.test(codigo || '') && /^column reference "([a-z_][a-z0-9_.]{0,60})" is ambiguous$/.exec(t);
    return a ? `column ${a[1]} is ambiguous` : m ? `${m[1]} ${m[2]} ${m[3]}` : '';
  }
  const limpio = t.replace(/^Uncaught (?:\(in promise\) )?/, '').replace(/^(\w*Error): /, '');
  for (const [re, fn] of CONOCIDOS) { const m = re.exec(limpio); if (m) return fn(m); }
  return OMITIDO;
}
const palabra = (v, largo = 40) => { const t = String(v == null ? '' : v); return new RegExp(`^[A-Za-z0-9_.-]{1,${largo}}$`).test(t) ? t : ''; };
const lugar = v => String(v == null ? '' : v).replace(/[^\p{L}\p{N} .-]/gu, '').trim().slice(0, 30);

// De la pila solo salen: archivo del programa (sin carpeta, que lleva el usuario de Windows), función, renglón y columna.
function pilaSegura(pila) {
  const salida = [];
  for (const r of String(pila || '').slice(0, 8000).split('\n')) {
    const m = /^\s*at (?:(.*?) \()?(.*?):(\d+):(\d+)\)?$/.exec(r);
    if (!m) continue;
    const archivo = (m[2].split(/[?#]/)[0].split(/[\\/]/).pop() || '');
    const f = (m[1] || '').replace(/^async /, '').replace(/ \[as .*\]$/, '');
    salida.push({ filename: ARCHIVOS.has(archivo) ? archivo : 'otro', function: /^(?:new )?[A-Za-z_$<][\w$.<>]{0,59}$/.test(f) ? f : '?',
      lineno: Number(m[3]), colno: Number(m[4]), in_app: ARCHIVOS.has(archivo) && archivo !== 'supabase.js' });
    if (salida.length >= 15) break;
  }
  return salida.reverse();   // Sentry las quiere de la más vieja a la más nueva
}

class Avisos {
  // op: { carpeta, version, canal: 'prueba' | 'tiendas', enviar: fetch, origen: () => ({tienda, caja}), apagado: () => bool, sistema }
  constructor(op) {
    this.op = op;
    this.carpeta = path.join(op.carpeta, 'avisos-fallas');
    this.limites = Object.assign({}, LIMITES, op.limites || {});
    const u = new URL(op.dsn || DSN);
    this.url = `${u.protocol}//${u.host}/api${u.pathname}/envelope/`;
    this.dsn = op.dsn || DSN;
    this.llave = u.username;
    this.vistas = new Map(); this.recientes = [];
    this.enviados = 0; this.ultimo = 'todavía no se manda ninguno'; this.rechazado = false;
    this.enviando = null; this.pausaHasta = 0; this.pendientes = [];
    this.serie = Promise.resolve();
  }

  // Se puede llamar desde cualquier lado: regresa al instante y nunca lanza error.
  capturar(d) {
    try {
      if (this.rechazado || (this.op.apagado && this.op.apagado())) return false;
      d = d || {};
      const parte = PARTES[d.parte] ? d.parte : 'programa';
      const junto = `${d.nombre || ''} ${d.texto || ''}`;
      if (parte !== 'impresion' && esDeRed(junto)) return false;
      if (/ResizeObserver loop/.test(junto)) return false;
      const datos = { parte, texto: d.texto, nombre: d.nombre, codigo: d.codigo, operacion: d.operacion, pila: String(d.pila || '').slice(0, 8000), cuando: Date.now() };
      const firma = [parte, palabra(d.codigo), palabra(d.operacion), textoSeguro(d.texto, parte, d.codigo), (/:(\d+:\d+)/.exec(datos.pila) || [])[1] || ''].join('|');
      const t = Date.now();
      if (t - (this.vistas.get(firma) || -Infinity) < this.limites.repetida) return false;
      this.recientes = this.recientes.filter(x => t - x < 60 * MIN);
      if (this.recientes.length >= this.limites.porHora) return false;
      if (this.vistas.size > 200) this.vistas.clear();
      this.vistas.set(firma, t); this.recientes.push(t);
      setImmediate(() => { this.serie = this.serie.then(() => this.guardarYMandar(datos)).catch(() => {}); });
      return true;
    } catch (e) { return false; }
  }

  // Lo ÚNICO que sale de la computadora
  armar(d) {
    let o = {};
    try { o = (this.op.origen && this.op.origen()) || {}; } catch (e) {}
    const tienda = lugar(o.tienda) || 'Sin tienda', caja = lugar(o.caja) || 'sin caja';
    const prueba = this.op.canal !== 'tiendas';
    const codigo = palabra(d.codigo), operacion = palabra(d.operacion, 60);
    const nombre = TIPOS_JS.has(d.nombre) ? d.nombre : '';
    const detalle = [operacion, codigo, nombre, textoSeguro(d.texto, d.parte, d.codigo)].filter(Boolean).join(' · ');
    const frames = pilaSegura(d.pila);
    const sitio = frames.length ? frames[frames.length - 1] : null;
    const tags = { tienda, caja, parte: d.parte, origen: prueba ? 'PRUEBA' : 'tienda' };
    if (codigo) tags.codigo = codigo;
    if (operacion) tags.operacion = operacion;
    if (this.op.sistema) tags.windows = palabra(this.op.sistema);
    return {
      event_id: crypto.randomUUID().replace(/-/g, ''),
      timestamp: d.cuando / 1000,
      platform: 'node', level: d.parte === 'prueba' ? 'info' : 'error', logger: 'caja',
      environment: prueba ? 'prueba' : 'tiendas',
      release: 'caja-windows@' + this.op.version,
      tags,
      // La tienda va en la huella: la misma falla en la otra tienda es otro aviso, con su propio correo.
      fingerprint: [prueba ? 'prueba' : 'tiendas', tienda, d.parte, codigo, operacion, nombre, textoSeguro(d.texto, d.parte, d.codigo), sitio ? sitio.filename + ':' + sitio.function : ''],
      exception: { values: [Object.assign({ type: `${prueba ? 'PRUEBA · ' : ''}${tienda} · ${caja}`, value: PARTES[d.parte] + (detalle ? ': ' + detalle : '') },
        frames.length ? { stacktrace: { frames } } : {})] },
      sdk: { name: 'caja.avisos', version: '1.0.0', settings: { infer_ip: 'never' } }
    };
  }

  async archivos() {
    try { return (await fs.promises.readdir(this.carpeta)).filter(n => /^\d+-[0-9a-f]{32}\.json$/.test(n)).sort(); } catch (e) { return []; }
  }
  async guardarYMandar(d) {
    const ev = this.armar(d);
    const nombre = `${d.cuando}-${ev.event_id}.json`;
    try {
      await fs.promises.mkdir(this.carpeta, { recursive: true });
      await fs.promises.writeFile(path.join(this.carpeta, nombre), JSON.stringify(ev));
    } catch (e) {   // disco lleno: se intenta mandar sin guardarlo
      if (await this.mandar(ev).catch(() => 'red') === 'ok') this.anotar();
      return;
    }
    this.enviarPendientes();   // sin esperar
  }
  anotar() { this.enviados++; this.ultimo = 'enviado ' + new Date().toLocaleString('es-MX'); }

  // Uno por uno. Nunca hay dos envíos a la vez.
  enviarPendientes() {
    if (this.enviando) { this.otraVuelta = true; return this.enviando; }
    this.enviando = this.vuelta().catch(() => {}).then(() => {
      this.enviando = null;
      if (this.otraVuelta) { this.otraVuelta = false; if (Date.now() >= this.pausaHasta) this.enviarPendientes(); }
    });
    return this.enviando;
  }
  async vuelta() {
    const lista = await this.archivos();
    const viejo = Date.now() - this.limites.dias * 24 * 60 * MIN;
    const quitar = n => fs.promises.unlink(path.join(this.carpeta, n)).catch(() => {});
    const sirven = [];
    for (const n of lista) { if (Number(n.split('-')[0]) < viejo) await quitar(n); else sirven.push(n); }
    while (sirven.length > this.limites.cola) await quitar(sirven.shift());
    if (this.op.apagado && this.op.apagado()) return;
    for (const n of sirven) {
      if (this.rechazado || Date.now() < this.pausaHasta) return;
      let ev = null;
      try { ev = JSON.parse(await fs.promises.readFile(path.join(this.carpeta, n), 'utf8')); } catch (e) { await quitar(n); continue; }
      const r = await this.mandar(ev);
      if (r === 'ok') { this.anotar(); await quitar(n); }
      else if (r === 'no') await quitar(n);        // Sentry no lo quiso: no se insiste
      else return;                                 // sin internet o Sentry caído: se queda para después
    }
  }
  async mandar(ev) {
    const corte = new AbortController();
    const reloj = setTimeout(() => corte.abort(), this.limites.espera);
    try {
      const cuerpo = JSON.stringify({ event_id: ev.event_id, dsn: this.dsn, sent_at: new Date().toISOString() }) + '\n{"type":"event"}\n' + JSON.stringify(ev) + '\n';
      const pedido = Promise.resolve(this.op.enviar(this.url, { method: 'POST', body: cuerpo, signal: corte.signal, credentials: 'omit',
        headers: { 'content-type': 'application/x-sentry-envelope', 'x-sentry-auth': `Sentry sentry_version=7, sentry_client=caja.avisos/1.0.0, sentry_key=${this.llave}` } }));
      const r = await Promise.race([pedido, new Promise((_, no) => corte.signal.addEventListener('abort', () => no(new Error('tardó'))))]);
      if (r.ok) return 'ok';
      if (r.status === 401 || r.status === 403) { this.rechazado = true; this.ultimo = 'Sentry tiene apagada la llave'; return 'no'; }
      if (r.status === 429) { this.pausaHasta = Date.now() + Math.min(Math.max(Number(r.headers.get('retry-after')) || 60, 60), 3600) * 1000; this.ultimo = 'Sentry pidió esperar'; return 'despues'; }
      if (r.status >= 500) { this.ultimo = 'Sentry no contesta bien (' + r.status + ')'; return 'despues'; }
      this.ultimo = 'Sentry no lo aceptó (' + r.status + ')';
      return 'no';
    } catch (e) { this.ultimo = 'sin conexión con Sentry'; return 'despues'; }
    finally { clearTimeout(reloj); }
  }
  iniciar() {
    const v = () => { try { this.enviarPendientes(); } catch (e) {} };
    setTimeout(v, 20 * 1000).unref();
    setInterval(v, this.limites.reintento).unref();
  }
  resumen() {
    let n = 0;
    try { n = fs.readdirSync(this.carpeta).filter(x => x.endsWith('.json')).length; } catch (e) {}
    const apagado = this.op.apagado && this.op.apagado();
    return `Avisos de fallas${this.op.canal !== 'tiendas' ? ' (PRUEBA)' : ''}: ${apagado ? 'apagados' : 'prendidos'} · por enviar: ${n} · enviados desde que abrió: ${this.enviados}\n· Último: ${this.ultimo}`;
  }
}

module.exports = { Avisos, textoSeguro, pilaSegura, esDeRed, PARTES, OMITIDO };
