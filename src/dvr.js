'use strict';
// =====================================================================
//  Versión 1.11.0: foto de la cámara de la caja (DVR Dahua) en 8 momentos.
//  REGLA: nada de esto detiene ni cambia el cobro. La caja solo avisa "toma foto"
//  (sin esperar respuesta). Si no hay DVR, está apagado o contesta mal, no pasa nada:
//  solo se anota el último error para verlo en Ctrl+Shift+C / Ctrl+Shift+U.
//
//  - Foto: http://IP/cgi-bin/snapshot.cgi?channel=N (Digest o Basic), máximo 5 s en total.
//  - Se guarda en %APPDATA%\Caja Modelorama\fotos-camara\ (foto .jpg + datos .json)
//    hasta que la caja la sube a Supabase (Storage "fotos-caja"); al subir se borra de aquí.
//  - Lo que lleve más de 10 días aquí se borra solo (decisión del propietario: 10 días).
// =====================================================================
const http = require('http');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const DIAS = 10;
const ESPERA_MS = 5000;          // tiempo máximo para que el DVR conteste
const MAX_BYTES = 4 * 1024 * 1024;
const MAX_ARCHIVOS = 600;        // si nunca hay internet, no se llena el disco
const NOMBRE_OK = /^[0-9]{13}-[a-f0-9]{8}$/;

class CamaraDvr {
  constructor(carpetaDatos, leerConfig, opciones = {}) {
    this.carpeta = path.join(carpetaDatos, 'fotos-camara');
    this.leerConfig = leerConfig;            // () => {ip, puerto, usuario, clave, canal} o null
    this.achicar = opciones.achicar || null; // (Buffer) => Buffer (en Electron: nativeImage)
    this.ocupada = false;
    this.fila = [];
    this.ultimo = null;                       // {cuando, ok, error, tipo}
    try { fs.mkdirSync(this.carpeta, { recursive: true }); } catch (e) {}
  }

  // La caja avisa "toma foto". Nunca lanza error ni hace esperar a nadie.
  pedir(meta) {
    try {
      const cfg = this.leerConfig();
      if (!cfg || !cfg.ip) return;                      // sin cámara configurada: no hace nada
      if (this.fila.length >= 5) return;                // algo raro (muchas seguidas): no se amontonan
      this.fila.push({ meta: limpiarMeta(meta), cfg });
      this._siguiente();
    } catch (e) { this._anotar(false, e, meta && meta.tipo); }
  }

  async _siguiente() {
    if (this.ocupada) return;
    const t = this.fila.shift();
    if (!t) return;
    this.ocupada = true;
    try {
      let foto = await tomarFoto(t.cfg, ESPERA_MS);
      if (this.achicar) { try { const ch = this.achicar(foto); if (ch && ch.length > 1000) foto = ch; } catch (e) {} }
      this._guardar(foto, t.meta);
      this._anotar(true, null, t.meta.tipo);
    } catch (e) {
      this._anotar(false, e, t.meta.tipo);
    } finally {
      this.ocupada = false;
      if (this.fila.length) setImmediate(() => this._siguiente());
    }
  }

  // 1.18.0: foto de prueba pedida desde el panel. Nunca lanza error: regresa { prueba, ok, error, cuando }.
  async probar(numero) {
    const r = { prueba: Number(numero) || 0, ok: false, error: null, cuando: new Date().toISOString() };
    try {
      const cfg = this.leerConfig();
      if (!cfg || !cfg.ip) throw new Error('esta caja no tiene cámara configurada');
      let foto = await tomarFoto(cfg, 8000);
      if (this.achicar) { try { const ch = this.achicar(foto); if (ch && ch.length > 1000) foto = ch; } catch (e) {} }
      this._guardar(foto, limpiarMeta({ tipo: 'otro', ref: 'prueba ' + r.prueba }));
      r.ok = true; this._anotar(true, null, 'prueba');
    } catch (e) { r.error = textoError(e); this._anotar(false, e, 'prueba'); }
    return r;
  }

  _guardar(foto, meta) {
    if (this.lista().length >= MAX_ARCHIVOS) throw new Error('Hay demasiadas fotos sin subir');
    const nombre = Date.now() + '-' + crypto.randomBytes(4).toString('hex');
    fs.writeFileSync(path.join(this.carpeta, nombre + '.jpg'), foto);
    fs.writeFileSync(path.join(this.carpeta, nombre + '.json'), JSON.stringify(meta));
  }

  _anotar(ok, err, tipo) {
    this.ultimo = { cuando: new Date().toISOString(), ok, tipo: tipo || null, error: ok ? null : textoError(err) };
  }

  // Nombres de las fotos que faltan por subir (más viejas primero)
  lista() {
    try {
      return fs.readdirSync(this.carpeta).filter(f => f.endsWith('.jpg')).map(f => f.slice(0, -4)).filter(n => NOMBRE_OK.test(n)).sort();
    } catch (e) { return []; }
  }
  pendientes(max = 10) {
    return this.lista().slice(0, max).map(nombre => {
      let meta = {};
      try { meta = JSON.parse(fs.readFileSync(path.join(this.carpeta, nombre + '.json'), 'utf8')); } catch (e) {}
      return { nombre, meta };
    });
  }
  leer(nombre) {
    if (!NOMBRE_OK.test(String(nombre))) return null;
    try { return fs.readFileSync(path.join(this.carpeta, nombre + '.jpg')); } catch (e) { return null; }
  }
  borrar(nombre) {
    if (!NOMBRE_OK.test(String(nombre))) return false;
    for (const ext of ['.jpg', '.json']) { try { fs.unlinkSync(path.join(this.carpeta, nombre + ext)); } catch (e) {} }
    return true;
  }
  // Borra lo que tenga más de 10 días (también datos sueltos)
  limpiar(ahora = Date.now()) {
    let n = 0;
    try {
      for (const f of fs.readdirSync(this.carpeta)) {
        const ms = Number(f.split('-')[0]);
        const viejo = Number.isFinite(ms) && ms > 0 ? ahora - ms > DIAS * 864e5
          : (() => { try { return ahora - fs.statSync(path.join(this.carpeta, f)).mtimeMs > DIAS * 864e5; } catch (e) { return false; } })();
        if (viejo) { try { fs.unlinkSync(path.join(this.carpeta, f)); n++; } catch (e) {} }
      }
    } catch (e) {}
    return n;
  }
  resumen() {
    const cfg = (() => { try { return this.leerConfig(); } catch (e) { return null; } })();
    if (!cfg || !cfg.ip) return 'Cámara (DVR): no está configurada (Ctrl+Shift+C)';
    const u = this.ultimo;
    return `Cámara (DVR): ${cfg.ip}, cámara ${cfg.canal || 1}\n`
      + `· Última foto: ${u ? new Date(u.cuando).toLocaleString('es-MX') + (u.ok ? ' (bien)' : ' (falló: ' + u.error + ')') : 'todavía no'}\n`
      + `· Fotos por subir a la nube: ${this.lista().length}`;
  }
}

function limpiarMeta(m) {
  m = m || {};
  const txt = (v, n) => v == null ? null : String(v).slice(0, n);
  return { tipo: txt(m.tipo, 30), ref: txt(m.ref, 60), turno_id: txt(m.turno_id, 40), empleado_id: txt(m.empleado_id, 40),
           empleado: txt(m.empleado, 80), cuando: txt(m.cuando, 40) || new Date().toISOString() };
}

function textoError(e) {
  const m = String((e && e.message) || e || 'error');
  if (/ECONNREFUSED/.test(m)) return 'el DVR no aceptó la conexión (revisa la IP y el puerto)';
  if (/EHOSTUNREACH|ENETUNREACH|ETIMEDOUT|tardó/i.test(m)) return 'el DVR no contestó (¿apagado o en otra red?)';
  return m.slice(0, 160);
}

// ---------- Pedir la foto al DVR ----------
function pedirHttp(opciones, limite) {
  return new Promise((resolve, reject) => {
    const req = http.get(opciones, res => {
      const partes = []; let total = 0;
      res.on('data', d => { total += d.length; if (total > MAX_BYTES) { req.destroy(new Error('La foto es demasiado grande')); return; } partes.push(d); });
      res.on('end', () => resolve({ status: res.statusCode, headers: res.headers, body: Buffer.concat(partes) }));
      res.on('error', reject);
    });
    req.on('error', reject);
    const t = setTimeout(() => req.destroy(new Error('El DVR tardó demasiado en contestar')), Math.max(300, limite - Date.now()));
    req.on('close', () => clearTimeout(t));
  });
}

const md5 = s => crypto.createHash('md5').update(s).digest('hex');
function parametros(h) {
  const p = {}; const re = /(\w+)=(?:"([^"]*)"|([^,\s]*))/g; let m;
  while ((m = re.exec(h))) p[m[1].toLowerCase()] = m[2] != null ? m[2] : m[3];
  return p;
}
function digest(h, usuario, clave, metodo, uri) {
  const p = parametros(h);
  const qop = p.qop ? p.qop.split(',').map(s => s.trim()).find(q => q === 'auth') : null;
  const nc = '00000001', cnonce = crypto.randomBytes(8).toString('hex');
  let ha1 = md5(`${usuario}:${p.realm}:${clave}`);
  if (/md5-sess/i.test(p.algorithm || '')) ha1 = md5(`${ha1}:${p.nonce}:${cnonce}`);
  const ha2 = md5(`${metodo}:${uri}`);
  const resp = qop ? md5(`${ha1}:${p.nonce}:${nc}:${cnonce}:${qop}:${ha2}`) : md5(`${ha1}:${p.nonce}:${ha2}`);
  return `Digest username="${usuario}", realm="${p.realm}", nonce="${p.nonce}", uri="${uri}", response="${resp}"`
    + (p.algorithm ? `, algorithm=${p.algorithm}` : '') + (p.opaque != null ? `, opaque="${p.opaque}"` : '')
    + (qop ? `, qop=${qop}, nc=${nc}, cnonce="${cnonce}"` : '');
}

async function tomarFoto(cfg, esperaMs = ESPERA_MS) {
  const limite = Date.now() + esperaMs;
  const host = String(cfg.ip || '').trim();
  if (!/^[A-Za-z0-9.\-]{3,100}$/.test(host)) throw new Error('La IP del DVR no es válida');
  const port = Number(cfg.puerto) || 80;
  const canal = Math.max(1, Math.min(64, Number(cfg.canal) || 1));
  const uri = `/cgi-bin/snapshot.cgi?channel=${canal}`;
  const base = { host, port, path: uri, headers: { Connection: 'close' } };
  let r = await pedirHttp(base, limite);
  // Algunos Dahua rechazan el primer intento con contraseña y mandan un código (nonce) nuevo:
  // se intenta hasta 2 veces con el código que mande (en Chrome pasa lo mismo: pide la contraseña dos veces)
  for (let i = 0; i < 2 && r.status === 401; i++) {
    const h = String(r.headers['www-authenticate'] || '');
    const auth = /^digest/i.test(h) ? digest(h, cfg.usuario || '', cfg.clave || '', 'GET', uri)
      : 'Basic ' + Buffer.from(`${cfg.usuario || ''}:${cfg.clave || ''}`).toString('base64');
    r = await pedirHttp({ ...base, headers: { ...base.headers, Authorization: auth } }, limite);
  }
  if (r.status === 401) throw new Error('usuario o contraseña del DVR incorrectos');
  if (r.status === 403) throw new Error('ese usuario del DVR no tiene permiso para ver la cámara');
  if (r.status !== 200) throw new Error('el DVR contestó ' + r.status);
  if (!(r.body.length > 1000 && r.body[0] === 0xFF && r.body[1] === 0xD8)) throw new Error('el DVR no mandó una foto');
  return r.body;
}

module.exports = { CamaraDvr, tomarFoto, DIAS };
