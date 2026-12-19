'use strict';
// =====================================================================
//  Base de datos local de la caja (etapa 2a)
//  Archivo: %APPDATA%\Caja Modelorama\caja.db (SQLite)
//
//  La caja guarda en "localStorage" lo que necesita sin internet:
//    caja-cola      operaciones hechas sin internet que faltan por subir
//    caja-datos     catálogo, precios, promociones, empleados (copia de la nube)
//    caja-nips      huellas de NIP para entrar sin internet
//    caja-folios / caja-problemas / caja-folio-local, espera-* (ventas en espera)
//    sb-*           la sesión de la caja en Supabase
//  app-puente.js manda todas esas claves aquí. Así ya no dependen del navegador.
//
//  Además se lleva un registro permanente de cada operación hecha sin internet
//  (tabla operaciones): cuándo se hizo, si ya subió, con qué folio o por qué se rechazó.
//  Se guarda una copia de la base en la carpeta "respaldos": una por día (14 días), que se rehace
//  cada hora y al cerrar turno (1.15.0).
// =====================================================================
const fs = require('fs');
const path = require('path');

const CLAVES = /^(caja-|espera-|sb-)/;   // lo que se guarda en la base
const DIAS_RESPALDO = 14;
const DIAS_HISTORIAL = 120;             // operaciones ya subidas se guardan 4 meses

function abrirMotor(archivo) {
  // SQLite que ya trae Electron (node:sqlite): no hay que compilar nada.
  const { DatabaseSync } = require('node:sqlite');
  return { db: new DatabaseSync(archivo), motor: 'node:sqlite' };
}

const ahora = () => new Date().toISOString();
const hoyLocal = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
const parsear = (t, def) => { try { const v = JSON.parse(t); return v == null ? def : v; } catch (e) { return def; } };

class BaseLocal {
  constructor(carpeta) {
    this.carpeta = carpeta;
    this.archivo = path.join(carpeta, 'caja.db');
    this.carpetaRespaldos = path.join(carpeta, 'respaldos');
    this.ok = false;
    this.error = null;
    this.motor = null;
    try {
      fs.mkdirSync(carpeta, { recursive: true });
      const { db, motor } = abrirMotor(this.archivo);
      this.db = db; this.motor = motor;
      db.exec('PRAGMA journal_mode = WAL');
      db.exec('PRAGMA synchronous = FULL');   // cada venta queda escrita en el disco antes de seguir
      db.exec('PRAGMA busy_timeout = 5000');
      db.exec(`
        CREATE TABLE IF NOT EXISTS datos (
          clave TEXT PRIMARY KEY,
          valor TEXT NOT NULL,
          actualizado TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS operaciones (
          id TEXT PRIMARY KEY,
          orden INTEGER NOT NULL,
          tipo TEXT NOT NULL,
          datos TEXT NOT NULL,
          hecha_en TEXT,
          folio_local TEXT,
          estado TEXT NOT NULL DEFAULT 'pendiente',   -- pendiente | subida | rechazada
          folio_nube INTEGER,
          motivo TEXT,
          guardada_en TEXT NOT NULL,
          subida_en TEXT
        );
        CREATE INDEX IF NOT EXISTS operaciones_estado ON operaciones (estado, orden);
      `);
      this.q = {
        leer: db.prepare('SELECT valor FROM datos WHERE clave = ?'),
        todo: db.prepare('SELECT clave, valor FROM datos'),
        guardar: db.prepare(`INSERT INTO datos (clave, valor, actualizado) VALUES (?, ?, ?)
                             ON CONFLICT (clave) DO UPDATE SET valor = excluded.valor, actualizado = excluded.actualizado`),
        borrar: db.prepare('DELETE FROM datos WHERE clave = ?'),
        maxOrden: db.prepare('SELECT COALESCE(MAX(orden), 0) AS n FROM operaciones'),
        nuevaOp: db.prepare(`INSERT OR IGNORE INTO operaciones (id, orden, tipo, datos, hecha_en, folio_local, guardada_en)
                             VALUES (?, ?, ?, ?, ?, ?, ?)`),
        pendientes: db.prepare("SELECT id FROM operaciones WHERE estado = 'pendiente'"),
        marcarSubida: db.prepare("UPDATE operaciones SET estado = 'subida', subida_en = ? WHERE id = ? AND estado = 'pendiente'"),
        rechazada: db.prepare("UPDATE operaciones SET estado = 'rechazada', motivo = ?, subida_en = COALESCE(subida_en, ?) WHERE id = ?"),
        folio: db.prepare('UPDATE operaciones SET folio_nube = ? WHERE folio_local = ? AND folio_nube IS NULL'),
        limpiar: db.prepare("DELETE FROM operaciones WHERE estado = 'subida' AND subida_en < ?")
      };
      this.ok = true;
    } catch (e) {
      this.error = String(e && e.message || e);
      this.ok = false;
    }
  }

  transaccion(fn) {
    this.db.exec('BEGIN IMMEDIATE');
    try { const r = fn(); this.db.exec('COMMIT'); return r; }
    catch (e) { try { this.db.exec('ROLLBACK'); } catch (e2) {} throw e; }
  }

  // ---------- Lo que usa la caja (como localStorage) ----------
  leer(clave) {
    const r = this.q.leer.get(String(clave));
    return r ? r.valor : null;
  }
  todo() {
    const o = {};
    for (const r of this.q.todo.all()) o[r.clave] = r.valor;
    return o;
  }
  guardar(clave, valor) {
    clave = String(clave); valor = String(valor);
    this.transaccion(() => {
      this.q.guardar.run(clave, valor, ahora());
      if (clave === 'caja-cola') this.registrarCola(valor);
      else if (clave === 'caja-problemas') this.registrarProblemas(valor);
      else if (clave === 'caja-folios') this.registrarFolios(valor);
    });
    return true;
  }
  borrar(clave) {
    clave = String(clave);
    this.transaccion(() => {
      this.q.borrar.run(clave);
      if (clave === 'caja-cola') this.registrarCola('[]');
    });
    return true;
  }

  // ---------- Registro permanente de operaciones ----------
  // La cola es la lista de lo que falta subir. Lo nuevo se anota como "pendiente";
  // lo que ya no está en la lista es porque la nube ya lo recibió.
  registrarCola(texto) {
    const lista = parsear(texto, []);
    if (!Array.isArray(lista)) return;
    let orden = this.q.maxOrden.get().n;
    const enCola = new Set();
    for (const op of lista) {
      if (!op || !op.id) continue;
      enCola.add(String(op.id));
      this.q.nuevaOp.run(String(op.id), ++orden, String(op.tipo || ''), JSON.stringify(op.datos || {}),
        op.hecha_en || null, op.folio_local || null, ahora());
    }
    const t = ahora();
    for (const r of this.q.pendientes.all()) if (!enCola.has(r.id)) this.q.marcarSubida.run(t, r.id);
  }
  registrarProblemas(texto) {
    const lista = parsear(texto, []);
    if (!Array.isArray(lista)) return;
    for (const p of lista) if (p && p.id) this.q.rechazada.run(String(p.motivo || 'rechazada'), p.subida_en || ahora(), String(p.id));
  }
  registrarFolios(texto) {
    const f = parsear(texto, {});
    for (const [local, nube] of Object.entries(f || {})) {
      const n = Number(nube);
      if (Number.isFinite(n)) this.q.folio.run(n, String(local));
    }
  }

  // ---------- Para la ventana de Ctrl+Shift+U ----------
  resumen() {
    if (!this.ok) return { ok: false, error: this.error };
    const uno = (sql, ...p) => this.db.prepare(sql).get(...p);
    const d = new Date(), hoy = new Date(d.getFullYear(), d.getMonth(), d.getDate()).toISOString();
    const hace7 = new Date(Date.now() - 7 * 864e5).toISOString();
    let tam = 0;
    try { tam = fs.statSync(this.archivo).size; } catch (e) {}
    const respaldos = this.listaRespaldos();
    return {
      ok: true, motor: this.motor, archivo: this.archivo, tamano: tam,
      pendientes: uno("SELECT COUNT(*) AS n FROM operaciones WHERE estado = 'pendiente'").n,
      ventas_pendientes: uno("SELECT COUNT(*) AS n FROM operaciones WHERE estado = 'pendiente' AND tipo = 'venta'").n,
      subidas_hoy: uno("SELECT COUNT(*) AS n FROM operaciones WHERE estado = 'subida' AND subida_en >= ?", hoy).n,
      rechazadas_7d: uno("SELECT COUNT(*) AS n FROM operaciones WHERE estado = 'rechazada' AND guardada_en >= ?", hace7).n,
      total: uno('SELECT COUNT(*) AS n FROM operaciones').n,
      catalogo: (uno("SELECT actualizado FROM datos WHERE clave = 'caja-datos'") || {}).actualizado || null,
      ultimo_respaldo: respaldos.length ? respaldos[respaldos.length - 1] : null,
      ultima_copia: this.ultimaCopia || null
    };
  }

  // ---------- Respaldo (copia completa de la base; una por día, se rehace cada hora) ----------
  listaRespaldos() {
    try { return fs.readdirSync(this.carpetaRespaldos).filter(n => /^caja-\d{4}-\d{2}-\d{2}\.db$/.test(n)).sort(); }
    catch (e) { return []; }
  }
  respaldarHoy() {
    if (!this.ok) return null;
    try {
      fs.mkdirSync(this.carpetaRespaldos, { recursive: true });
      const nombre = `caja-${hoyLocal()}.db`;
      const destino = path.join(this.carpetaRespaldos, nombre);
      // 1.15.0: la copia del día se REHACE cada vez (cada hora y al cerrar turno), no solo la primera vez.
      // Se escribe primero a .tmp y luego se renombra: si se va la luz a medias, la copia anterior sigue entera.
      const tmp = destino + '.tmp';
      try { fs.rmSync(tmp, { force: true }); } catch (e) {}
      this.db.exec(`VACUUM INTO '${tmp.replace(/'/g, "''")}'`);
      fs.renameSync(tmp, destino);   // en Windows también reemplaza la que ya existía
      this.ultimaCopia = ahora();
      const lista = this.listaRespaldos();
      for (const viejo of lista.slice(0, Math.max(0, lista.length - DIAS_RESPALDO))) {
        try { fs.rmSync(path.join(this.carpetaRespaldos, viejo), { force: true }); } catch (e) {}
      }
      this.q.limpiar.run(new Date(Date.now() - DIAS_HISTORIAL * 864e5).toISOString());
      return nombre;
    } catch (e) {
      console.error('respaldo', e);
      return null;
    }
  }

  cerrar() {
    if (!this.ok) return;
    try { this.db.exec('PRAGMA wal_checkpoint(TRUNCATE)'); } catch (e) {}
    try { this.db.close(); } catch (e) {}
    this.ok = false;
  }
}

module.exports = { BaseLocal, CLAVES };
