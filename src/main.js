'use strict';
// =====================================================================
//  Caja Modelorama — programa de Windows (etapas 1 y 2a)
//  Trae dentro la misma caja de Netlify (caja/index.html) y le agrega:
//   · impresión directa del ticket, sin ventana
//   · base de datos local SQLite (lo hecho sin internet, catálogo, NIP) con respaldo diario
//   · arranque automático al prender la computadora
//   · actualizaciones automáticas desde GitHub Releases
//  Teclas del programa (no chocan con las de la caja):
//   Ctrl+Shift+P  elegir la impresora de tickets (también en el botón 🖨 Impresora de la caja, versión 1.5.0)
//   Ctrl+Shift+U  versión y actualizaciones
//   Ctrl+Shift+R  recargar la caja
//   Ctrl+Shift+I  herramientas de desarrollo (para revisar fallas): SOLO con el correo y la contraseña del PROPIETARIO
//                 (versión 1.4.1: así un cajero no puede ver lo que la caja guarda, como el efectivo que debe haber)
//   Ctrl+Shift+F  provocar fallas de prueba (SOLO en el instalador de prueba, versión 1.16.0)
//   Ctrl+Shift+C  cámara de la caja (DVR Dahua, versión 1.11.0): IP, usuario y contraseña. Guardar pide al PROPIETARIO.
// =====================================================================
const { app, BrowserWindow, protocol, ipcMain, dialog, shell, powerMonitor, nativeImage, safeStorage, net } = require('electron');
const path = require('path');
const fs = require('fs');
const { BaseLocal } = require('./base-local');
const { CamaraDvr, tomarFoto } = require('./dvr');
const { Avisos } = require('./avisos');

const ORIGEN = 'app://caja';                       // la caja siempre vive en esta dirección (ahí guarda sus datos)
const CARPETA_CAJA = path.join(__dirname, '..', 'app', 'caja');
const ICONO = path.join(CARPETA_CAJA, 'icono-192.png');
// Dirección del panel en Cloudflare (hasta la 1.16.0 era Netlify). Si queda vacía, el enlace "Panel" avisa que se abra desde el navegador.
// También se puede poner en config.json ("urlPanel") sin sacar versión nueva.
const URL_PANEL = 'https://caja-modelorama.modeloramas-tenabo.workers.dev';

const TIPOS = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.ico': 'image/x-icon',
  '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.woff': 'font/woff'
};

protocol.registerSchemesAsPrivileged([{
  scheme: 'app',
  privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true }
}]);

let ventana = null;        // la caja
let ventanaPanel = null;   // el panel (versión 1.7.0)
let ventanaInicio = null;  // pantalla para elegir Caja o Panel (versión 1.7.0)
let base = null;   // base de datos local (src/base-local.js)
let camara = null; // foto de la cámara de la caja (src/dvr.js, versión 1.11.0)
let saliendo = false;
const actualizacion = { estado: 'Todavía no se revisa', version: null, lista: false, updater: null };

// ---------- Configuración de esta computadora ----------
const archivoConfig = () => path.join(app.getPath('userData'), 'config.json');
function leerConfig() {
  try { return JSON.parse(fs.readFileSync(archivoConfig(), 'utf8')) || {}; } catch (e) { return {}; }
}
function guardarConfig(c) {
  try { fs.writeFileSync(archivoConfig(), JSON.stringify(c, null, 2)); } catch (e) { console.error('config', e); }
}

// ---------- Avisos de fallas a Sentry (versión 1.16.0, src/avisos.js) ----------
// Nunca afecta el cobro: `falla()` regresa al instante y no lanza error. "canal": lo pone el armado del instalador de prueba.
const CANAL = (() => { try { return require('../package.json').canal === 'prueba' || !app.isPackaged ? 'prueba' : 'tiendas'; } catch (e) { return 'tiendas'; } })();
let avisos = null;
let origenPagina = null;   // tienda y caja que dijo la pantalla (solo esos dos nombres)
function origenFalla() {
  if (origenPagina && origenPagina.tienda) return origenPagina;
  try { const e = (JSON.parse(base.leer('caja-datos') || '{}') || {}).estado || {}; return { tienda: e.tienda, caja: e.caja }; } catch (e) { return {}; }
}
function falla(parte, error, mas) {
  try {
    if (!avisos) return;
    const e = error && typeof error === 'object' ? error : { message: error };
    avisos.capturar(Object.assign({ parte, nombre: e.name, texto: e.message, codigo: e.code, pila: e.stack }, mas || {}));
  } catch (x) {}
}
try {
  // Sin empaquetar (desarrollo) no se manda nada, salvo que la prueba ponga su propia dirección.
  if (app.isPackaged || process.env.CAJA_AVISOS_DSN) {
    avisos = new Avisos({ carpeta: app.getPath('userData'), version: app.getVersion(), canal: CANAL, dsn: app.isPackaged ? undefined : process.env.CAJA_AVISOS_DSN,
      enviar: (u, o) => net.fetch(u, o), origen: origenFalla, sistema: require('os').release(), apagado: () => leerConfig().avisosFallas === false });
    app.whenReady().then(() => { try { avisos.iniciar(); } catch (e) {} });
  }
} catch (e) { avisos = null; }
// "Monitor": solo mira el error; Electron hace lo mismo de siempre.
process.on('uncaughtExceptionMonitor', e => falla('programa', e));
process.on('unhandledRejection', e => { console.error('unhandledRejection', e); falla('programa', e); });
// Lo que manda la pantalla de la caja (app-puente.js), sin esperar respuesta
ipcMain.on('falla', (e, d) => {
  try {
    if (!d || !ventana || e.sender !== ventana.webContents) return;
    if (d.tienda) origenPagina = { tienda: d.tienda, caja: d.caja };
    if (!['pantalla', 'nube', 'prueba'].includes(d.parte)) return;
    falla(d.parte, null, { nombre: d.nombre, texto: d.texto, codigo: d.codigo, operacion: d.operacion, pila: d.pila });
  } catch (x) {}
});

// ---------- Una sola caja abierta a la vez ----------
if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  // Versión 1.15.1: otro clic en el icono siempre muestra la bienvenida (Caja / Panel), como en Akasia.
  // Si la caja o el panel ya están abiertos, elegirlos solo regresa a esa ventana: nunca se abren dos cajas.
  app.on('second-instance', () => { if (!saliendo) crearInicio(); });
  app.whenReady().then(arrancar);
}

app.on('window-all-closed', () => app.quit());

// ---------- Base de datos local ----------
// La página la usa a través de preload.js / app-puente.js (llamadas inmediatas).
const sinBase = () => ({ ok: false, error: base ? base.error : 'La base todavía no abre' });
ipcMain.on('db-estado', e => { e.returnValue = base && base.ok ? { ok: true, motor: base.motor } : sinBase(); });
ipcMain.on('db-todo', e => {
  try { e.returnValue = base && base.ok ? { ok: true, datos: base.todo() } : sinBase(); }
  catch (err) { e.returnValue = { ok: false, error: String(err && err.message || err) }; }
});
ipcMain.on('db-guardar', (e, k, v) => {
  try { e.returnValue = base && base.ok ? { ok: base.guardar(k, v) } : sinBase(); }
  catch (err) { falla('base', err); console.error('db-guardar', k, err); e.returnValue = { ok: false, error: String(err && err.message || err) }; }
});
ipcMain.on('db-borrar', (e, k) => {
  try { e.returnValue = base && base.ok ? { ok: base.borrar(k) } : sinBase(); }
  catch (err) { e.returnValue = { ok: false, error: String(err && err.message || err) }; }
});
app.on('will-quit', () => { if (base) base.cerrar(); });
let respaldoEspera = null;
function respaldoPronto() {
  if (!base || !base.ok || respaldoEspera) return;
  respaldoEspera = setTimeout(() => { respaldoEspera = null; try { if (base && base.ok) base.respaldarHoy(); } catch (e) {} }, 5000);
}

// ---------- Cámara de la caja (versión 1.11.0) ----------
// La caja manda 'dvr-foto' SIN esperar respuesta (ipcRenderer.send): nunca detiene el cobro.
ipcMain.on('dvr-foto', (e, meta) => {
  try { if (camara) camara.pedir(meta); } catch (x) {}
  // 1.15.0: la caja avisa 'cerrar_turno' (con y sin internet) después de guardar el corte → copia de la base al cerrar turno.
  // Se hace unos segundos después, para no estorbar la impresión del corte.
  try { if (meta && meta.tipo === 'cerrar_turno') respaldoPronto(); } catch (x) {}
});
ipcMain.handle('dvr-pendientes', () => { try { return camara ? camara.pendientes(10) : []; } catch (x) { return []; } });
ipcMain.handle('dvr-leer', (e, nombre) => { try { return camara ? camara.leer(nombre) : null; } catch (x) { return null; } });
ipcMain.handle('dvr-subida', (e, nombre) => { try { return camara ? camara.borrar(nombre) : false; } catch (x) { return false; } });

// Datos del DVR en config.json → "camara": {ip, puerto, usuario, canal, clave (cifrada con Windows)}
// 1.18.0: "apagada": true = el propietario la apagó desde el panel (se conservan los datos, no se toman fotos)
function configCamara() {
  const c = leerConfig().camara;
  return c && c.apagada ? null : datosCamara();
}
function datosCamara() {
  const c = leerConfig().camara;
  if (!c || !c.ip) return null;
  let clave = '';
  try {
    if (c.clave_cifrada && safeStorage.isEncryptionAvailable()) clave = safeStorage.decryptString(Buffer.from(c.clave_cifrada, 'base64'));
    else if (c.clave_b64) clave = Buffer.from(c.clave_b64, 'base64').toString('utf8');
  } catch (e) { clave = ''; }
  return { ip: c.ip, puerto: c.puerto || 80, usuario: c.usuario || '', clave, canal: c.canal || 1 };
}
function guardarCamara(d) {
  const c = leerConfig();
  if (!d || !d.ip) { delete c.camara; guardarConfig(c); return; }
  const cam = { ip: d.ip, puerto: Number(d.puerto) || 80, usuario: d.usuario || '', canal: Number(d.canal) || 1 };
  try {
    if (safeStorage.isEncryptionAvailable()) cam.clave_cifrada = safeStorage.encryptString(d.clave || '').toString('base64');
    else cam.clave_b64 = Buffer.from(d.clave || '', 'utf8').toString('base64');
  } catch (e) { cam.clave_b64 = Buffer.from(d.clave || '', 'utf8').toString('base64'); }
  c.camara = cam;
  guardarConfig(c);
}
// ---------- Datos del DVR desde el panel (versión 1.18.0, paso 85) ----------
// La pantalla de la caja pregunta a la nube cada minuto; aquí solo se guarda lo que llegó y se toma la foto de prueba.
// config.json → "camaraNube": {caja_id, version, prueba, resultado}. Nada de esto detiene el cobro.
ipcMain.handle('dvr-estado', () => {
  try {
    const c = leerConfig(), n = c.camaraNube || {}, k = c.camara;
    return { caja_id: n.caja_id || 0, version: n.version || 0, prueba: n.prueba || 0, resultado: n.resultado || null,
      local: k && k.ip ? { ip: k.ip, puerto: k.puerto || 80, canal: k.canal || 1, usuario: k.usuario || '', apagada: !!k.apagada } : null,
      ultima: camara && camara.ultimo ? { cuando: camara.ultimo.cuando, ok: camara.ultimo.ok, error: camara.ultimo.error } : null };
  } catch (x) { return null; }
});
ipcMain.handle('dvr-aplicar', (e, d, version, cajaId) => {
  try {
    if (!d || !/^\d{1,3}(\.\d{1,3}){3}$/.test(String(d.ip || ''))) return false;
    const antes = datosCamara();
    guardarCamara({ ip: String(d.ip), puerto: d.puerto, canal: d.canal, usuario: String(d.usuario || '').slice(0, 60),
      clave: d.clave != null ? String(d.clave).slice(0, 200) : (antes ? antes.clave : '') });   // sin contraseña nueva: se queda la de antes
    const c = leerConfig(), n = c.camaraNube || {};
    if (d.encendida === false) c.camara.apagada = true;
    c.camaraNube = { ...(n.caja_id === cajaId ? n : {}), caja_id: cajaId, version };
    guardarConfig(c);
    return ((leerConfig().camaraNube || {}).version || 0) === version;
  } catch (x) { return false; }
});
ipcMain.handle('dvr-probar', async (e, numero) => {
  try {
    const r = camara ? await camara.probar(numero) : { prueba: numero, ok: false, error: 'la cámara no está disponible en este programa', cuando: new Date().toISOString() };
    const c = leerConfig();
    c.camaraNube = { ...(c.camaraNube || {}), prueba: numero, resultado: r };
    guardarConfig(c);
    return r;
  } catch (x) { return null; }
});
// Foto a 960 px de ancho (≈ 40-80 KB): sube rápido y cabe de sobra
function achicarFoto(buf) {
  const img = nativeImage.createFromBuffer(buf);
  if (img.isEmpty()) return buf;
  const { width } = img.getSize();
  return (width > 960 ? img.resize({ width: 960, quality: 'good' }) : img).toJPEG(72);
}

function arrancar() {
  base = new BaseLocal(app.getPath('userData'));
  // 1.11.0: cámara de la caja. Si algo falla aquí, la caja sigue igual (sin fotos).
  try {
    camara = new CamaraDvr(app.getPath('userData'), configCamara, { achicar: achicarFoto });
    camara.limpiar();
    setInterval(() => { try { camara.limpiar(); } catch (e) {} }, 60 * 60 * 1000);
  } catch (e) { console.error('Cámara:', e); camara = null; }
  if (base.ok) {
    base.respaldarHoy();
    setInterval(() => base.respaldarHoy(), 60 * 60 * 1000);   // 1.15.0: rehace la copia del día cada hora
  } else {
    console.error('Base local:', base.error);
    falla('base', base.error);
  }

  // Los archivos de la caja se sirven desde dentro del programa (funciona sin internet)
  protocol.handle('app', async req => {
    try {
      const u = new URL(req.url);
      if (u.host !== 'caja') return new Response('No encontrado', { status: 404 });
      let rel = decodeURIComponent(u.pathname);
      if (!rel || rel === '/') rel = '/index.html';
      const archivo = path.normalize(path.join(CARPETA_CAJA, rel));
      if (!archivo.startsWith(CARPETA_CAJA + path.sep)) return new Response('', { status: 403 });
      const datos = await fs.promises.readFile(archivo);
      return new Response(datos, { headers: { 'content-type': TIPOS[path.extname(archivo).toLowerCase()] || 'application/octet-stream' } });
    } catch (e) {
      return new Response('No encontrado', { status: 404 });
    }
  });

  // Arranca sola al prender la computadora (se puede apagar con "arranqueAutomatico": false en config.json)
  if (app.isPackaged) {
    const c = leerConfig();
    try { app.setLoginItemSettings({ openAtLogin: c.arranqueAutomatico !== false }); } catch (e) { console.error(e); }
  }

  crearInicio();
  iniciarActualizaciones();
}

// ---------- Pantalla de inicio: elegir Caja o Panel (versión 1.7.0) ----------
function crearInicio() {
  if (ventanaInicio) { if (ventanaInicio.isMinimized()) ventanaInicio.restore(); ventanaInicio.show(); ventanaInicio.focus(); return; }
  ventanaInicio = new BrowserWindow({
    width: 620, height: 420, resizable: false, maximizable: false, show: false, title: 'Modelorama', icon: ICONO,
    backgroundColor: '#EEF2F8', autoHideMenuBar: true,
    webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true, spellcheck: false }
  });
  ventanaInicio.setMenu(null);
  ventanaInicio.once('ready-to-show', () => { ventanaInicio.show(); ventanaInicio.focus(); });
  ventanaInicio.loadURL(ORIGEN + '/inicio.html?v=' + encodeURIComponent(app.getVersion()) + (ventana ? '&caja=1' : '') + (ventanaPanel ? '&panel=1' : ''));
  ventanaInicio.on('page-title-updated', e => e.preventDefault());
  // Si el programa se cerró con el panel abierto (al apagar Windows o al instalar una versión nueva), la sesión del panel
  // pudo quedar guardada: se borra aquí (mismo sitio app://caja), para que en una caja nadie entre con esa cuenta.
  ventanaInicio.webContents.on('did-finish-load', () => {
    if (!ventanaPanel && ventanaInicio) ventanaInicio.webContents.executeJavaScript("try { localStorage.removeItem('modelorama-panel') } catch (e) {}").catch(() => {});
  });
  ventanaInicio.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  ventanaInicio.webContents.on('will-navigate', (e, url) => {
    e.preventDefault();
    if (url.startsWith(ORIGEN + '/abrir-caja')) abrirCaja();
    else if (url.startsWith(ORIGEN + '/abrir-panel')) abrirPanel();
    else if (url.startsWith(ORIGEN + '/cerrar-inicio') && (ventana || ventanaPanel)) cerrarInicio();   // Esc: regresar a lo que estaba abierto
  });
  ventanaInicio.webContents.on('devtools-opened', () => ventanaInicio.webContents.closeDevTools());
  ventanaInicio.on('closed', () => { ventanaInicio = null; });
}
function cerrarInicio() {
  if (ventanaInicio && !ventanaInicio.isDestroyed()) ventanaInicio.destroy();
  ventanaInicio = null;
}
function abrirCaja() {
  if (ventana) { if (ventana.isMinimized()) ventana.restore(); ventana.show(); ventana.focus(); }
  else crearVentana();
  cerrarInicio();
}

// ---------- Panel dentro del programa (versión 1.7.0) ----------
// Es el mismo panel.html de Netlify. Vive en app://caja/panel.html (mismo sitio que la caja) y usa su propia sesión
// (modelorama-panel). Necesita internet. Al cerrar la ventana se cierra la sesión: en una computadora de caja
// nadie puede entrar después al panel con la cuenta del propietario o del encargado.
const PAGINAS_PANEL = ['/panel.html', '/revision.html'];
const esPaginaPanel = url => url.startsWith(ORIGEN + '/') && PAGINAS_PANEL.some(p => url.slice(ORIGEN.length).startsWith(p));
function abrirPanel(resto) {
  const url = ORIGEN + (resto && esPaginaPanel(ORIGEN + resto) ? resto : '/panel.html');
  if (ventanaPanel) {
    if (resto) ventanaPanel.loadURL(url);
    if (ventanaPanel.isMinimized()) ventanaPanel.restore();
    ventanaPanel.show(); ventanaPanel.focus();
  } else {
    crearPanel(url);
  }
  cerrarInicio();
}
function crearPanel(url) {
  const w = ventanaPanel = new BrowserWindow({
    width: 1366, height: 768, minWidth: 900, minHeight: 600, show: false, title: 'Panel — Modelorama', icon: ICONO,
    backgroundColor: '#EEF2F8', autoHideMenuBar: true,
    webPreferences: { preload: path.join(__dirname, 'preload-panel.js'), contextIsolation: true, nodeIntegration: false, sandbox: true, spellcheck: true }
  });
  w.setMenu(null);
  w.once('ready-to-show', () => { w.maximize(); w.show(); });
  w.loadURL(url);
  w.on('page-title-updated', e => { e.preventDefault(); w.setTitle((w.webContents.getTitle() || 'Panel — Modelorama') + '   ·   versión ' + app.getVersion()); });

  // Ventanas que abre el panel: las de imprimir (reportes, etiquetas) se quedan dentro del programa;
  // la Revisión de cobros se abre en esta misma ventana; "Punto de venta" del propietario y páginas de fuera, en el navegador.
  w.webContents.setWindowOpenHandler(({ url: u }) => {
    if (!u || u === 'about:blank') {
      return { action: 'allow', overrideBrowserWindowOptions: { autoHideMenuBar: true, icon: ICONO,
        webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true } } };
    }
    if (esPaginaPanel(u)) { w.loadURL(u); return { action: 'deny' }; }
    abrirFuera(u);
    return { action: 'deny' };
  });
  w.webContents.on('will-navigate', (e, u) => {
    if (esPaginaPanel(u)) return;
    e.preventDefault();
    abrirFuera(u);
  });
  w.webContents.on('before-input-event', (e, i) => {
    if (i.type === 'keyDown' && i.control && i.shift && !i.alt && (i.key || '').toLowerCase() === 'r') { e.preventDefault(); w.webContents.reload(); }
  });
  w.webContents.on('devtools-opened', () => w.webContents.closeDevTools());
  w.webContents.on('render-process-gone', (e, d) => { if (!saliendo && d && d.reason !== 'clean-exit') falla('cierre', null, { codigo: d.reason, operacion: 'panel' }); if (!w.isDestroyed()) setTimeout(() => { if (!w.isDestroyed()) w.webContents.reload(); }, 1500); });

  // Al cerrar: cerrar la sesión del panel en esta computadora (solo aquí: el celular sigue dentro)
  let sesionCerrada = false;
  w.on('close', e => {
    if (sesionCerrada || saliendo) return;
    e.preventDefault();
    const salir = `(async () => {
      try { if (typeof sb !== 'undefined') await Promise.race([sb.auth.signOut({ scope: 'local' }), new Promise(r => setTimeout(r, 3000))]); } catch (x) {}
      try { localStorage.removeItem('modelorama-panel'); } catch (x) {}
    })()`;
    Promise.race([w.webContents.executeJavaScript(salir).catch(() => {}), new Promise(r => setTimeout(r, 4000))])
      .finally(() => { sesionCerrada = true; if (!w.isDestroyed()) w.close(); });
  });
  w.on('closed', () => {
    ventanaPanel = null;
    if (!ventana && !saliendo) crearInicio();   // sin caja abierta: se regresa a elegir Caja o Panel
  });
}

function crearVentana() {
  ventana = new BrowserWindow({
    width: 1366, height: 768, minWidth: 1000, minHeight: 640,
    show: false, title: 'Caja — Modelorama', icon: ICONO, backgroundColor: '#EEF2F8', autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true, nodeIntegration: false, sandbox: true,
      spellcheck: false, backgroundThrottling: false
    }
  });
  ventana.setMenu(null);   // sin menú: así Alt + letra y las teclas F llegan completas a la caja
  ventana.once('ready-to-show', () => { ventana.maximize(); ventana.show(); });
  ventana.loadURL(ORIGEN + '/index.html');

  // Título con la versión (y aviso cuando ya se descargó una nueva)
  ventana.on('page-title-updated', e => { e.preventDefault(); ponerTitulo(); });

  // Enlaces (Panel, Promociones) y páginas de fuera: se abren en el navegador
  ventana.webContents.setWindowOpenHandler(({ url }) => { abrirFuera(url); return { action: 'deny' }; });
  ventana.webContents.on('will-navigate', (e, url) => {
    if (url.startsWith(ORIGEN + '/index.html') || url === ORIGEN + '/') return;
    e.preventDefault();
    abrirFuera(url);
  });

  // Si la página se cae, se vuelve a cargar sola (lo hecho sin internet está guardado y no se pierde)
  ventana.webContents.on('render-process-gone', (e, d) => {
    console.error('render-process-gone', d && d.reason);
    if (!saliendo && d && d.reason !== 'clean-exit') falla('cierre', null, { codigo: d.reason, operacion: 'caja' });
    if (!saliendo) setTimeout(() => { if (ventana && !ventana.isDestroyed()) ventana.webContents.reload(); }, 1500);
  });

  ventana.webContents.on('before-input-event', (e, i) => {
    if (i.type !== 'keyDown' || !i.control || !i.shift || i.alt) return;
    const k = (i.key || '').toLowerCase();
    if (k === 'p') { e.preventDefault(); elegirImpresora(); }
    else if (k === 'u') { e.preventDefault(); verVersion(); }
    else if (k === 'r') { e.preventDefault(); ventana.webContents.reload(); }
    else if (k === 'i') { e.preventDefault(); herramientasConClave(); }
    else if (k === 'c') { e.preventDefault(); ventanaCamara(); }
    else if (k === 'f' && CANAL === 'prueba') { e.preventDefault(); fallasDePrueba(); }
  });
  // Herramientas de desarrollo: si se abren por cualquier otro camino sin la clave del propietario, se cierran
  ventana.webContents.on('devtools-opened', () => { if (!herramientasPermitidas) ventana.webContents.closeDevTools(); });
  ventana.webContents.on('devtools-closed', () => { herramientasPermitidas = false; });

  // Al apagar Windows no se pregunta nada
  ventana.on('query-session-end', () => { saliendo = true; });
  ventana.on('session-end', () => { saliendo = true; });

  ventana.on('close', e => {
    if (saliendo) return;
    e.preventDefault();
    const r = dialog.showMessageBoxSync(ventana, {
      type: 'question', title: 'Cerrar la caja', buttons: ['Cerrar el programa', 'Regresar'], defaultId: 1, cancelId: 1, noLink: true,
      message: '¿Cerrar el programa de la caja?',
      detail: (actualizacion.lista ? `Al cerrar se instala la versión nueva (${actualizacion.version}) y se vuelve a abrir sola.\n\n` : '')
        + 'El turno sigue abierto y lo hecho sin internet queda guardado en esta computadora.'
    });
    if (r === 0) {
      saliendo = true;
      cerrarInicio();   // 1.15.1: la bienvenida puede estar abierta junto con la caja
      if (actualizacion.lista && actualizacion.updater) actualizacion.updater.quitAndInstall(true, true);
      else {
        const quedaPanel = !!ventanaPanel;
        ventana.close();
        // 1.15.1: si el panel sigue abierto el programa no termina. Sin esto, al cerrar el panel no se cerraba su sesión
        // y una caja abierta después ya no preguntaba antes de cerrarse.
        if (quedaPanel) saliendo = false;
      }
    }
  });
  ventana.on('closed', () => { ventana = null; });
}

function ponerTitulo() {
  if (!ventana || ventana.isDestroyed()) return;
  const t = ventana.webContents.getTitle() || 'Caja — Modelorama';
  ventana.setTitle(`${t}   ·   versión ${app.getVersion()}` + (actualizacion.lista ? `   ·   versión ${actualizacion.version} lista: se instala al cerrar el programa` : ''));
}

function abrirFuera(url) {
  if (/^https?:\/\//i.test(url)) { shell.openExternal(url); return; }
  if (esPaginaPanel(url)) { abrirPanel(url.slice(ORIGEN.length)); return; }   // versión 1.7.0: el panel se abre dentro del programa
  if (url.startsWith(ORIGEN + '/')) {
    const resto = url.slice(ORIGEN.length);   // ej. /index.html?dueno&caja=1 (Punto de venta del propietario: en el navegador)
    const base = (leerConfig().urlPanel || URL_PANEL || '').replace(/\/+$/, '');
    if (base) { shell.openExternal(base + resto); return; }
    dialog.showMessageBox(ventana, {
      type: 'info', title: 'Panel', buttons: ['Entendido'],
      message: 'El panel se abre en el navegador',
      detail: 'Abre Chrome y entra a la dirección del panel.'
    });
  }
}

// ---------- Impresión directa (sin ventana) ----------
// La caja llama a window.print(); app-puente.js lo cambia por esto.
// Versión 1.5.0: la impresora se elige, se predefine y se prueba desde el botón 🖨 Impresora de la caja.
// Si la impresora guardada ya no existe (p. ej. al actualizar el driver Windows la reinstala con otro nombre),
// se imprime en la predeterminada de Windows y se avisa.

// Estado de la impresora según Windows (banderas PRINTER_STATUS_*)
function textoEstado(st) {
  const n = Number(st) || 0;
  if (!n) return 'Lista';
  const t = [];
  if (n & 0x1) t.push('En pausa');
  if (n & 0x2) t.push('Con error');
  if (n & 0x80) t.push('Sin conexión');
  if (n & 0x10) t.push('Sin papel');
  if (n & 0x8) t.push('Papel atorado');
  if (n & 0x400000) t.push('Tapa abierta');
  if (n & 0x1000) t.push('No disponible');
  if (n & 0x400) t.push('Imprimiendo');
  if (n & 0x4) t.push('Borrando trabajos');
  if (n & 0x200) t.push('Ocupada');
  return t.length ? t.join(', ') : 'Revisar (' + n + ')';
}
async function listaImpresoras(wc) {
  let lista = [];
  try { lista = await (wc || ventana.webContents).getPrintersAsync(); } catch (e) { console.error('impresoras', e); }
  return lista.map(p => ({ nombre: p.name, mostrar: p.displayName || p.name, predeterminada: !!p.isDefault,
    estado: textoEstado(p.status), problema: !['Lista', 'Imprimiendo'].includes(textoEstado(p.status)) }));
}
function motivoEnEspanol(m) {
  const t = String(m || '');
  if (/invalid device ?name/i.test(t)) return 'esa impresora ya no existe en Windows';
  if (/cancel/i.test(t)) return 'Windows canceló la impresión';
  if (/fail/i.test(t)) return 'Windows no pudo mandar el trabajo a la impresora';
  return t;
}
// A qué impresora mandar: la guardada si todavía existe; si no, la predeterminada de Windows.
async function impresoraParaImprimir(wc) {
  const c = leerConfig();
  if (!c.impresora) return { nombre: '', aviso: null };
  const lista = await listaImpresoras(wc);
  if (!lista.length || lista.some(p => p.nombre === c.impresora)) return { nombre: c.impresora, aviso: null };
  const pred = lista.find(p => p.predeterminada);
  return { nombre: '', aviso: `La impresora "${c.impresora}" ya no existe en Windows (¿se actualizó el driver?). `
    + `Se imprimió en la predeterminada${pred ? ' (' + pred.nombre + ')' : ''}. Elige la correcta en 🖨 Impresora.` };
}
// Con el driver de Windows (como hasta la 1.5.0). Con algunos drivers (p. ej. Xprinter) Chromium se queda esperando
// para siempre: se corta a los 25 s para que no se trabe la fila de impresión.
function mandarAImprimir(wc, nombre) {
  return new Promise(resolve => {
    let listo = false;
    const fin = r => { if (!listo) { listo = true; clearTimeout(t); resolve(r); } };
    const t = setTimeout(() => fin({ ok: false, motivo: 'la impresora no contestó (el driver de Windows se trabó). '
      + 'En 🖨 Impresora elige "Directo a la impresora de tickets"' }), 25000);
    const op = { silent: true, printBackground: true, margins: { marginType: 'none' } };
    if (nombre) op.deviceName = nombre;
    try {
      wc.print(op, (ok, motivo) => fin({ ok: !!ok, motivo: ok ? null : motivoEnEspanol(motivo) }));
    } catch (err) {
      fin({ ok: false, motivo: motivoEnEspanol(err && err.message || err) });
    }
  });
}

// ---------- Directo a la impresora de tickets (versión 1.5.1) ----------
// Manda el ticket ya armado en el lenguaje de las impresoras térmicas (ESC/POS, el mismo de la tablet) a la fila de
// Windows como RAW: el driver no lo dibuja, solo lo pasa. Corta el papel y abre el cajón. Usa winspool desde PowerShell.
const PS_CRUDO = `$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class CajaRaw {
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
  public class DOCINFO { [MarshalAs(UnmanagedType.LPWStr)] public string pDocName; [MarshalAs(UnmanagedType.LPWStr)] public string pOutputFile; [MarshalAs(UnmanagedType.LPWStr)] public string pDataType; }
  [DllImport("winspool.drv", CharSet = CharSet.Unicode, SetLastError = true)] public static extern bool OpenPrinter(string n, out IntPtr h, IntPtr d);
  [DllImport("winspool.drv", SetLastError = true)] public static extern bool ClosePrinter(IntPtr h);
  [DllImport("winspool.drv", CharSet = CharSet.Unicode, SetLastError = true)] public static extern int StartDocPrinter(IntPtr h, int nivel, [In, MarshalAs(UnmanagedType.LPStruct)] DOCINFO di);
  [DllImport("winspool.drv", SetLastError = true)] public static extern bool EndDocPrinter(IntPtr h);
  [DllImport("winspool.drv", SetLastError = true)] public static extern bool StartPagePrinter(IntPtr h);
  [DllImport("winspool.drv", SetLastError = true)] public static extern bool EndPagePrinter(IntPtr h);
  [DllImport("winspool.drv", SetLastError = true)] public static extern bool WritePrinter(IntPtr h, byte[] b, int n, out int escritos);
  public static string Mandar(string impresora, byte[] datos) {
    IntPtr h;
    if (!OpenPrinter(impresora, out h, IntPtr.Zero)) return "no se pudo abrir la impresora (" + Marshal.GetLastWin32Error() + ")";
    try {
      DOCINFO di = new DOCINFO(); di.pDocName = "Ticket caja"; di.pDataType = "RAW";
      if (StartDocPrinter(h, 1, di) == 0) return "Windows no aceptó el trabajo (" + Marshal.GetLastWin32Error() + ")";
      try {
        StartPagePrinter(h);
        int escritos;
        bool ok = WritePrinter(h, datos, datos.Length, out escritos);
        EndPagePrinter(h);
        if (!ok || escritos != datos.Length) return "no se pudo mandar todo a la impresora (" + Marshal.GetLastWin32Error() + ")";
      } finally { EndDocPrinter(h); }
      return "OK";
    } finally { ClosePrinter(h); }
  }
}
"@
$nombre = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($env:CAJA_IMPRESORA))
$datos = [IO.File]::ReadAllBytes($env:CAJA_ARCHIVO)
[Console]::Out.Write([CajaRaw]::Mandar($nombre, $datos))
`;
async function nombreReal(nombre, wc) {
  if (nombre) return nombre;
  const pred = (await listaImpresoras(wc)).find(p => p.predeterminada);
  return pred ? pred.nombre : '';
}
async function mandarCrudo(nombre, bytes) {
  if (process.platform !== 'win32') return { ok: false, motivo: 'solo funciona en Windows' };
  const dest = await nombreReal(nombre);
  if (!dest) return { ok: false, motivo: 'no hay impresora elegida ni predeterminada en Windows' };
  if (!bytes || !bytes.length) return { ok: false, motivo: 'no había nada que imprimir' };
  const os = require('os'), { execFile } = require('child_process');
  const dir = path.join(os.tmpdir(), 'caja-modelorama');
  const id = Date.now() + '-' + Math.random().toString(36).slice(2, 8);
  const script = path.join(dir, 'imprimir-crudo.ps1'), archivo = path.join(dir, 'ticket-' + id + '.bin');
  try {
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(script, '\ufeff' + PS_CRUDO, 'utf8');
    fs.writeFileSync(archivo, Buffer.from(bytes));
  } catch (e) { return { ok: false, motivo: 'no se pudo preparar el ticket: ' + (e && e.message || e) }; }
  return new Promise(resolve => {
    execFile('powershell.exe', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', script], {
      windowsHide: true, timeout: 30000,
      env: Object.assign({}, process.env, { CAJA_IMPRESORA: Buffer.from(dest, 'utf8').toString('base64'), CAJA_ARCHIVO: archivo })
    }, (err, salida, errores) => {
      try { fs.unlinkSync(archivo); } catch (e) {}
      const out = String(salida || '').trim();
      if (out === 'OK') return resolve({ ok: true, motivo: null });
      resolve({ ok: false, motivo: out || String(errores || (err && err.message) || 'no contestó').trim().slice(0, 200) });
    });
  });
}
// Hoja de prueba en ESC/POS (acentos en la página de códigos 850)
function pruebaEscPos(nombre, papel) {
  const cols = Number(papel) === 80 ? 48 : 32;
  const CP = { 'á': 0xA0, 'é': 0x82, 'í': 0xA1, 'ó': 0xA2, 'ú': 0xA3, 'ñ': 0xA4, 'Ñ': 0xA5, '¿': 0xA8, '¡': 0xAD };
  const b = [0x1B, 0x40, 0x1B, 0x74, 0x02];
  const txt = t => { for (const ch of String(t)) { const c = ch.charCodeAt(0); b.push(c >= 32 && c < 127 ? c : (CP[ch] || 63)); } b.push(0x0A); };
  b.push(0x1B, 0x61, 1, 0x1D, 0x21, 0x11); txt('PRUEBA'); b.push(0x1D, 0x21, 0, 0x1B, 0x45, 1);
  txt('Impresora de la caja'); b.push(0x1B, 0x45, 0, 0x1B, 0x61, 0);
  txt('-'.repeat(cols));
  txt((nombre || 'Predeterminada de Windows').slice(0, cols));
  txt(new Date().toLocaleString('es-MX').slice(0, cols));
  txt('Programa ' + app.getVersion());
  txt('Acentos: á é í ó ú ñ Ñ ¿? ¡!');
  txt('|' + '.'.repeat(cols - 2) + '|');
  txt('-'.repeat(cols));
  b.push(0x1B, 0x61, 1); txt('Si lees esto, la impresora'); txt('funciona con la caja.');
  b.push(0x1B, 0x61, 0, 0x1B, 0x64, 0x04, 0x1D, 0x56, 0x42, 0x00, 0x1B, 0x70, 0x00, 0x19, 0xFA);
  return Uint8Array.from(b);
}
let colaImpresion = Promise.resolve();
ipcMain.handle('imprimir', (e, escpos) => {
  const wc = e.sender;
  const trabajo = colaImpresion.then(async () => {
    const dest = await impresoraParaImprimir(wc);
    const directo = leerConfig().forma === 'directo' && escpos && escpos.length;
    const r = directo ? await mandarCrudo(dest.nombre, escpos) : await mandarAImprimir(wc, dest.nombre);
    if (!r.ok) falla('impresion', r.motivo, { operacion: directo ? 'directo' : 'driver' });
    if (r.ok && dest.aviso) { r.aviso = dest.aviso; falla('impresion', dest.aviso, { operacion: 'cambio_de_impresora' }); }
    if (!r.ok && dest.aviso) r.motivo = (r.motivo ? r.motivo + '. ' : '') + dest.aviso;
    return r;
  });
  colaImpresion = trabajo.catch(() => {});
  return trabajo;
});

// Tickets del panel (retiros y reimpresión de ventas): salen en la misma impresora y de la misma forma que los de la caja.
// Con el driver se imprimen en una ventana escondida (sin JavaScript); en modo directo van los bytes ESC/POS.
async function imprimirHtmlOculto(html, nombre) {
  const os = require('os');
  const archivo = path.join(os.tmpdir(), 'ticket-panel-' + Date.now() + '-' + Math.random().toString(36).slice(2, 8) + '.html');
  const w = new BrowserWindow({ show: false, width: 400, height: 600, webPreferences: { sandbox: true, contextIsolation: true, javascript: false } });
  try {
    fs.writeFileSync(archivo, html, 'utf8');
    await w.loadFile(archivo);
    return await mandarAImprimir(w.webContents, nombre);
  } catch (err) {
    return { ok: false, motivo: motivoEnEspanol(err && err.message || err) };
  } finally {
    try { fs.unlinkSync(archivo); } catch (e) {}
    setTimeout(() => { if (!w.isDestroyed()) w.destroy(); }, 3000);
  }
}
ipcMain.handle('imprimir-panel', (e, html, escpos) => {
  if (!ventanaPanel || e.sender !== ventanaPanel.webContents) return { ok: false, motivo: 'solo desde el panel' };
  const trabajo = colaImpresion.then(async () => {
    const dest = await impresoraParaImprimir(e.sender);
    const directo = leerConfig().forma === 'directo' && escpos && escpos.length;
    const r = directo ? await mandarCrudo(await nombreReal(dest.nombre, e.sender), escpos) : await imprimirHtmlOculto(String(html || ''), dest.nombre);
    if (!r.ok) falla('impresion', r.motivo, { operacion: directo ? 'directo' : 'driver' });
    if (r.ok && dest.aviso) r.aviso = dest.aviso;
    if (!r.ok && dest.aviso) r.motivo = (r.motivo ? r.motivo + '. ' : '') + dest.aviso;
    return r;
  });
  colaImpresion = trabajo.catch(() => {});
  return trabajo;
});

// Lista para el botón 🖨 Impresora de la caja
ipcMain.handle('impresoras', async e => {
  const lista = await listaImpresoras(e.sender);
  const c = leerConfig(), elegida = c.impresora || '';
  return { lista, elegida, forma: c.forma === 'directo' ? 'directo' : 'driver', existe: !elegida || lista.some(p => p.nombre === elegida) };
});
// Predefinir la impresora de esta caja ('' = la predeterminada de Windows). Inmediata, para que la siguiente
// impresión ya salga por ella.
ipcMain.on('impresora-guardar', (e, nombre, forma) => {
  const c = leerConfig();
  c.impresora = String(nombre || '');
  if (forma === 'directo' || forma === 'driver') c.forma = forma;
  guardarConfig(c);
  e.returnValue = { ok: true, impresora: c.impresora, forma: c.forma };
});
// Prueba directa a una impresora (sin guardarla): una hoja sencilla en una ventana escondida.
ipcMain.handle('impresora-prueba', (e, nombre, papel, forma) => {
  const trabajo = colaImpresion.then(async () => {
    if (forma === 'directo') return mandarCrudo(nombre, pruebaEscPos(nombre, papel));
    const ancho = Number(papel) === 80 ? 72 : 48;
    const ahora = new Date().toLocaleString('es-MX');
    const esc = t => String(t).replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
    const html = `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
      @page { margin: 0; } body { margin: 0; font-family: Consolas, "Lucida Console", monospace; font-weight: 700; color: #000; }
      .t { width: ${ancho}mm; padding: 2mm 1mm 2mm 4mm; font-size: 12px; line-height: 1.3; }
      .c { text-align: center; } .g { font-size: 18px; } hr { border: 0; border-top: 2px dashed #000; }
      </style></head><body><div class="t">
      <div class="c g">PRUEBA DE IMPRESORA</div><hr>
      <div>Impresora: ${esc(nombre || 'predeterminada de Windows')}</div>
      <div>${esc(ahora)}</div>
      <div>Programa de la caja ${esc(app.getVersion())}</div><hr>
      <div>Acentos: á é í ó ú ñ Ñ ¿? ¡!</div>
      <div>|orilla izquierda ....... derecha|</div><hr>
      <div class="c">Si lees esto, la impresora</div><div class="c">funciona con la caja.</div><br><br>
      </div></body></html>`;
    const w = new BrowserWindow({ show: false, width: 400, height: 600, webPreferences: { sandbox: true, contextIsolation: true, javascript: false } });
    try {
      await w.loadURL('data:text/html;charset=utf-8,' + encodeURIComponent(html));
      return await mandarAImprimir(w.webContents, nombre);
    } catch (err) {
      return { ok: false, motivo: motivoEnEspanol(err && err.message || err) };
    } finally {
      setTimeout(() => { if (!w.isDestroyed()) w.destroy(); }, 3000);
    }
  });
  colaImpresion = trabajo.catch(() => {});
  return trabajo;
});

// Ctrl+Shift+P: lo mismo que el botón 🖨 Impresora de la caja (se deja por costumbre)
async function elegirImpresora() {
  if (!ventana) return;
  const lista = await listaImpresoras();
  const c = leerConfig();
  const nombres = lista.map(p => p.nombre);
  const botones = ['Usar la predeterminada de Windows', ...lista.map(p => (p.nombre === c.impresora ? '✔ ' : '') + p.nombre + (p.estado !== 'Lista' ? ' — ' + p.estado : '')), 'Cancelar'];
  const { response } = await dialog.showMessageBox(ventana, {
    type: 'question', title: 'Impresora de tickets', buttons: botones, cancelId: botones.length - 1, defaultId: botones.length - 1,
    message: 'Elige la impresora de tickets de esta caja',
    detail: 'Ahora imprime en: ' + (c.impresora || 'la impresora predeterminada de Windows')
      + (c.impresora && !nombres.includes(c.impresora) ? '\n\n⚠ Esa impresora ya no existe en Windows.' : '')
  });
  if (response === botones.length - 1) return;
  c.impresora = response === 0 ? '' : nombres[response - 1];
  guardarConfig(c);
  dialog.showMessageBox(ventana, {
    type: 'info', title: 'Impresora de tickets', buttons: ['Entendido'], message: 'Listo',
    detail: 'Los tickets saldrán en: ' + (c.impresora || 'la impresora predeterminada de Windows')
      + '.\n\nHaz una prueba en la caja: botón 🖨 Impresora → Imprimir prueba.'
  });
}

// ---------- Actualizaciones automáticas (GitHub Releases) ----------
function iniciarActualizaciones() {
  if (!app.isPackaged) { actualizacion.estado = 'Modo de prueba: no se buscan actualizaciones'; return; }
  let autoUpdater;
  try { ({ autoUpdater } = require('electron-updater')); } catch (e) { actualizacion.estado = 'No se pudo cargar el actualizador'; return; }
  actualizacion.updater = autoUpdater;
  autoUpdater.autoDownload = true;
  autoUpdater.autoInstallOnAppQuit = true;
  autoUpdater.on('checking-for-update', () => { if (!actualizacion.lista) actualizacion.estado = 'Buscando versión nueva…'; });
  autoUpdater.on('update-available', i => { actualizacion.version = i.version; actualizacion.estado = `Descargando la versión ${i.version}…`; });
  autoUpdater.on('update-not-available', () => { if (!actualizacion.lista) actualizacion.estado = 'Está al día'; });
  autoUpdater.on('download-progress', p => { actualizacion.estado = `Descargando la versión ${actualizacion.version || ''}… ${Math.round(p.percent || 0)}%`; });
  autoUpdater.on('error', err => {
    falla('actualizacion', err);
    if (!actualizacion.lista) actualizacion.estado = 'No se pudo revisar (¿sin internet?): ' + String(err && err.message || err).slice(0, 160);
  });
  autoUpdater.on('update-downloaded', i => {
    actualizacion.lista = true; actualizacion.version = i.version;
    actualizacion.estado = `Versión ${i.version} descargada: se instala al cerrar el programa o cuando la caja esté sin usar`;
    ponerTitulo();
  });
  const revisar = () => { autoUpdater.checkForUpdates().catch(() => {}); };
  setTimeout(revisar, 15 * 1000);
  setInterval(revisar, 2 * 60 * 60 * 1000);
  setInterval(instalarEnReposo, 60 * 1000);
}

// Instala sola la versión nueva solo si nadie está usando la caja:
// pantalla "¿Quién eres?" o de entrada, sin ventanas abiertas y 10 minutos sin tocar teclado ni ratón.
async function instalarEnReposo() {
  if (!actualizacion.lista || saliendo || ventanaPanel) return;
  if (powerMonitor.getSystemIdleTime() < 600) return;
  if (!ventana) {   // solo está la pantalla de elegir Caja o Panel: nadie la está usando
    saliendo = true;
    actualizacion.updater.quitAndInstall(true, true);
    return;
  }
  let libre = false;
  try {
    libre = await ventana.webContents.executeJavaScript(`(() => {
      const activa = id => { const e = document.getElementById(id); return !!e && e.classList.contains('activa'); };
      const m = document.getElementById('fondoModal');
      return (activa('pEmpleado') || activa('pLogin')) && !(m && m.classList.contains('activo'));
    })()`);
  } catch (e) { libre = false; }
  if (libre && powerMonitor.getSystemIdleTime() >= 600) {
    saliendo = true;
    actualizacion.updater.quitAndInstall(true, true);
  }
}

// ---------- Herramientas de desarrollo solo con el propietario (versión 1.4.1) ----------
// Se pide el correo y la contraseña del propietario (los del panel) y se revisan en Supabase: la cuenta debe ser de un
// empleado activo con puesto de propietario. Necesita internet. No se guarda nada.
const SUPABASE_URL = 'https://jzcmrayjrasehkqjuqbw.supabase.co';
const SUPABASE_KEY = 'sb_publishable_1r7ml7Uw9-tWAV2pSwNUUw_9Xihgqvq';
let herramientasPermitidas = false, pidiendoClave = false;
async function esPropietario(correo, clave) {
  const ctl = AbortSignal.timeout(15000);
  const r = await fetch(SUPABASE_URL + '/auth/v1/token?grant_type=password', { method: 'POST', signal: ctl,
    headers: { apikey: SUPABASE_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify({ email: correo, password: clave }) });
  if (!r.ok) return 'Correo o contraseña incorrectos.';
  const s = await r.json();
  try {
    const q = await fetch(SUPABASE_URL + '/rest/v1/rpc/es_dueno', { method: 'POST', signal: AbortSignal.timeout(15000),
      headers: { apikey: SUPABASE_KEY, Authorization: 'Bearer ' + s.access_token, 'Content-Type': 'application/json' }, body: '{}' });
    return q.ok && (await q.json()) === true ? true : 'Esa cuenta no es la del propietario.';
  } finally {   // se cierra esa sesión (solo esta: no saca al propietario de su celular ni del panel)
    fetch(SUPABASE_URL + '/auth/v1/logout?scope=local', { method: 'POST', headers: { apikey: SUPABASE_KEY, Authorization: 'Bearer ' + s.access_token } }).catch(() => {});
  }
}
function herramientasConClave() {
  if (ventana.webContents.isDevToolsOpened()) { ventana.webContents.closeDevTools(); return; }
  if (pidiendoClave) return;
  pidiendoClave = true;
  const w = new BrowserWindow({ parent: ventana, modal: true, width: 440, height: 340, resizable: false, minimizable: false, maximizable: false,
    title: 'Herramientas de desarrollo', icon: ICONO, autoHideMenuBar: true, show: false,
    webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true, spellcheck: false } });
  w.setMenu(null);
  const html = `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>-</title><style>
    body{font:15px 'Segoe UI',sans-serif;margin:18px;color:#1B1F1D} h3{margin:0 0 6px} p{color:#5A625E;margin:0 0 10px;font-size:13px}
    input{width:100%;box-sizing:border-box;padding:8px;margin:4px 0 10px;border:1px solid #BDB9AE;border-radius:8px;font:inherit}
    button{padding:8px 16px;border:0;border-radius:8px;background:#1B5FC1;color:#fff;font:inherit;font-weight:600;cursor:pointer}
    .sec{background:#fff;color:#1B1F1D;border:1px solid #BDB9AE} .pie{display:flex;gap:8px;justify-content:flex-end}</style></head><body>
    <h3>Solo el propietario</h3><p>Para abrir las herramientas de desarrollo escribe el correo y la contraseña del propietario (los del panel). Necesita internet.</p>
    <form id="f"><label>Correo</label><input id="c" type="email" autofocus><label>Contraseña</label><input id="p" type="password">
    <div class="pie"><button type="button" class="sec" id="no">Cancelar</button><button>Abrir</button></div></form>
    <script>
      document.getElementById('f').onsubmit = e => { e.preventDefault();
        document.title = 'CLAVE:' + JSON.stringify({ c: document.getElementById('c').value.trim(), p: document.getElementById('p').value }); };
      document.getElementById('no').onclick = () => { document.title = 'CANCELAR'; };
      document.onkeydown = e => { if (e.key === 'Escape') document.title = 'CANCELAR'; };
    </script></body></html>`;
  w.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  w.webContents.on('will-navigate', e => e.preventDefault());
  w.on('page-title-updated', async (e, t) => {
    e.preventDefault();
    if (t === 'CANCELAR') { w.close(); return; }
    if (!t.startsWith('CLAVE:')) return;
    let d = {}; try { d = JSON.parse(t.slice(6)); } catch (x) {}
    w.close();
    let r;
    try { r = d.c && d.p ? await esPropietario(d.c, d.p) : 'Escribe el correo y la contraseña.'; }
    catch (x) { r = 'No se pudo revisar: se necesita internet.'; }
    if (r === true) { herramientasPermitidas = true; ventana.webContents.openDevTools(); }
    else dialog.showMessageBox(ventana, { type: 'warning', buttons: ['Entendido'], message: 'No se abrieron las herramientas de desarrollo', detail: r });
  });
  w.on('closed', () => { pidiendoClave = false; });
  w.once('ready-to-show', () => w.show());
  w.loadURL('data:text/html;charset=utf-8,' + encodeURIComponent(html));
}

async function verVersion() {
  if (!ventana) return;
  const botones = [actualizacion.lista ? 'Instalar ahora' : 'Buscar versión nueva', 'Abrir carpeta de datos', 'Cerrar'];
  const c = leerConfig();
  const { response } = await dialog.showMessageBox(ventana, {
    type: 'info', title: 'Caja Modelorama', buttons: botones, cancelId: 2, defaultId: 2, noLink: true,
    message: `Caja Modelorama — versión ${app.getVersion()}`,
    detail: `Actualizaciones: ${actualizacion.estado}\n`
      + `Impresora de tickets: ${c.impresora || 'la predeterminada de Windows'} (Ctrl+Shift+P para cambiarla)\n`
      + `Arranque automático: ${c.arranqueAutomatico === false ? 'apagado' : 'prendido'}\n\n`
      + textoBase() + '\n\n' + (camara ? camara.resumen() : 'Cámara (DVR): no disponible')
      + '\n\n' + (avisos ? avisos.resumen() : 'Avisos de fallas: no disponibles')
  });
  if (response === 1) { shell.openPath(app.getPath('userData')); return; }
  if (response !== 0) return;
  if (actualizacion.lista) {
    const ok = dialog.showMessageBoxSync(ventana, {
      type: 'warning', title: 'Instalar ahora', buttons: ['Instalar y volver a abrir', 'Después'], cancelId: 1, defaultId: 1, noLink: true,
      message: '¿Instalar la versión nueva ahora?',
      detail: 'El programa se cierra unos segundos y se vuelve a abrir solo. Si hay una venta en pantalla sin cobrar, se pierde: primero cóbrala o ponla en espera.'
    });
    if (ok === 0) { saliendo = true; actualizacion.updater.quitAndInstall(true, true); }
  } else if (actualizacion.updater) {
    actualizacion.estado = 'Buscando versión nueva…';
    actualizacion.updater.checkForUpdates().catch(() => {});
    setTimeout(verVersion, 4000);
  } else {
    dialog.showMessageBox(ventana, { type: 'info', buttons: ['Entendido'], message: actualizacion.estado });
  }
}

function textoBase() {
  if (!base) return 'Base de datos local: todavía no abre';
  const r = base.resumen();
  if (!r.ok) return 'Base de datos local: NO FUNCIONA (' + (r.error || '').slice(0, 160) + ').\nLa caja guarda como antes, en el navegador del programa.';
  const fecha = t => t ? new Date(t).toLocaleString('es-MX') : 'todavía no';
  return 'Base de datos local: funcionando\n'
    + `· Por subir a la nube: ${r.pendientes}${r.ventas_pendientes ? ` (${r.ventas_pendientes} venta${r.ventas_pendientes === 1 ? '' : 's'})` : ''}\n`
    + `· Subidas hoy (hechas sin internet): ${r.subidas_hoy}\n`
    + (r.rechazadas_7d ? `· Rechazadas por la nube en 7 días: ${r.rechazadas_7d} (revísalas en el Panel → Inicio)\n` : '')
    + `· Catálogo y precios guardados: ${fecha(r.catalogo)}\n`
    + `· Copia de respaldo: ${r.ultima_copia ? fecha(r.ultima_copia) : (r.ultimo_respaldo ? r.ultimo_respaldo.replace(/^caja-|\.db$/g, '') : 'todavía no')}`
    + ' (se rehace cada hora y al cerrar turno; se guardan 14 días)';
}

// ---------- Ctrl+Shift+C: cámara de la caja (versión 1.11.0) ----------
// "Probar foto" lo puede hacer cualquiera (no guarda nada). "Guardar" y "Quitar la cámara" piden el correo y la
// contraseña del PROPIETARIO (así un cajero no puede apagar las fotos). La contraseña del DVR se guarda cifrada con Windows.
let ventanaCam = null;
function ventanaCamara() {
  if (!ventana) return;
  if (ventanaCam && !ventanaCam.isDestroyed()) { ventanaCam.focus(); return; }
  const c = datosCamara() || {};
  const w = ventanaCam = new BrowserWindow({ parent: ventana, modal: true, width: 560, height: 720, resizable: true, minimizable: false, maximizable: false,
    title: 'Cámara de la caja', icon: ICONO, autoHideMenuBar: true, show: false,
    webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true, spellcheck: false } });
  w.setMenu(null);
  const v = x => String(x == null ? '' : x).replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
  const html = `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>-</title><style>
    body{font:14px 'Segoe UI',sans-serif;margin:16px;color:#1B1F1D} h3{margin:0 0 4px} p{color:#5A625E;margin:0 0 10px;font-size:13px}
    label{font-size:13px;color:#5A625E} input{width:100%;box-sizing:border-box;padding:7px;margin:2px 0 8px;border:1px solid #BDB9AE;border-radius:8px;font:inherit}
    .fila{display:flex;gap:8px} .fila>div{flex:1} button{padding:8px 14px;border:0;border-radius:8px;background:#1B5FC1;color:#fff;font:inherit;font-weight:600;cursor:pointer}
    .sec{background:#fff;color:#1B1F1D;border:1px solid #BDB9AE} .rojo{background:#fff;color:#B3261E;border:1px solid #B3261E}
    .pie{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap;margin-top:6px} #msg{margin:8px 0;font-weight:600}
    .ok{color:#1E7B3A} .err{color:#B3261E} img{max-width:100%;border-radius:8px;margin-top:6px} fieldset{border:1px solid #DDD;border-radius:8px;margin:8px 0}
  </style></head><body>
    <h3>📷 Cámara de la caja (DVR)</h3>
    <p>La caja toma una foto de esta cámara al abrir turno, cancelar una venta, canjear premio Modelo, hacer un retiro voluntario o de seguridad,
       vender a mayoreo, devolver productos y cerrar turno. <b>Si el DVR falla, la caja cobra igual.</b></p>
    <div class="fila"><div><label>IP del DVR</label><input id="ip" value="${v(c.ip)}" placeholder="192.168.1.108"></div>
      <div style="flex:.45"><label>Puerto</label><input id="puerto" value="${v(c.puerto || 80)}"></div>
      <div style="flex:.45"><label>Cámara</label><input id="canal" value="${v(c.canal || 1)}"></div></div>
    <div class="fila"><div><label>Usuario del DVR (solo ver)</label><input id="usuario" value="${v(c.usuario)}" placeholder="caja"></div>
      <div><label>Contraseña del DVR</label><input id="clave" type="password" placeholder="${c.ip ? '(guardada: déjala vacía para no cambiarla)' : ''}"></div></div>
    <div class="pie"><button type="button" class="sec" id="probar">Probar foto</button></div>
    <div id="msg"></div><img id="foto" alt="" style="display:none">
    <fieldset><legend>Para guardar: propietario</legend>
      <label>Correo</label><input id="pc" type="email"><label>Contraseña</label><input id="pp" type="password"></fieldset>
    <div class="pie"><button type="button" class="rojo" id="quitar">Quitar la cámara</button><button type="button" class="sec" id="no">Cerrar</button><button type="button" id="guardar">Guardar</button></div>
    <script>
      const $ = id => document.getElementById(id);
      const datos = () => ({ ip: $('ip').value.trim(), puerto: $('puerto').value.trim(), canal: $('canal').value.trim(),
        usuario: $('usuario').value.trim(), clave: $('clave').value, pc: $('pc').value.trim(), pp: $('pp').value });
      const enviar = (accion) => { $('msg').className = ''; $('msg').textContent = 'Un momento…'; document.title = accion + ':' + Date.now() + ':' + JSON.stringify(datos()); };
      window.resultado = (ok, texto, foto) => { $('msg').className = ok ? 'ok' : 'err'; $('msg').textContent = texto;
        if (foto) { $('foto').src = foto; $('foto').style.display = 'block'; } };
      $('probar').onclick = () => enviar('PROBAR');
      $('guardar').onclick = () => enviar('GUARDAR');
      $('quitar').onclick = () => { if (confirm('¿Quitar la cámara? La caja dejará de tomar fotos.')) enviar('QUITAR'); };
      $('no').onclick = () => { document.title = 'CERRAR'; };
      document.onkeydown = e => { if (e.key === 'Escape') document.title = 'CERRAR'; };
    </script></body></html>`;
  const responder = (ok, texto, foto) => {
    if (w.isDestroyed()) return;
    w.webContents.executeJavaScript(`resultado(${ok ? 'true' : 'false'}, ${JSON.stringify(texto)}, ${foto ? JSON.stringify(foto) : 'null'})`).catch(() => {});
  };
  w.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  w.webContents.on('will-navigate', e => e.preventDefault());
  w.on('page-title-updated', async (e, t) => {
    e.preventDefault();
    if (t === 'CERRAR') { w.close(); return; }
    const m = /^(PROBAR|GUARDAR|QUITAR):\d+:(.*)$/s.exec(t);
    if (!m) return;
    let d = {}; try { d = JSON.parse(m[2]); } catch (x) { return; }
    if (!d.clave) { const g = datosCamara(); if (g) d.clave = g.clave; }   // la contraseña guardada no se muestra
    if (m[1] === 'PROBAR') {
      try {
        const f = achicarFoto(await tomarFoto(d, 6000));
        responder(true, '✔ Funciona: así se verá la foto.', 'data:image/jpeg;base64,' + f.toString('base64'));
      } catch (x) { responder(false, 'No se pudo tomar la foto: ' + String(x && x.message || x)); }
      return;
    }
    if (m[1] === 'GUARDAR' && !d.ip) { responder(false, 'Escribe la IP del DVR.'); return; }
    let r;
    try { r = d.pc && d.pp ? await esPropietario(d.pc, d.pp) : 'Escribe el correo y la contraseña del propietario.'; }
    catch (x) { r = 'No se pudo revisar al propietario: se necesita internet.'; }
    if (r !== true) { responder(false, r); return; }
    if (m[1] === 'QUITAR') { guardarCamara(null); responder(true, 'Listo: la caja ya no toma fotos.'); return; }
    guardarCamara(d);
    try {
      const f = achicarFoto(await tomarFoto(d, 6000));
      responder(true, '✔ Guardado. La foto de prueba salió bien.', 'data:image/jpeg;base64,' + f.toString('base64'));
    } catch (x) { responder(true, 'Guardado, pero la foto de prueba falló: ' + String(x && x.message || x) + '. Revisa los datos.'); }
  });
  w.on('closed', () => { ventanaCam = null; });
  w.once('ready-to-show', () => w.show());
  w.loadURL('data:text/html;charset=utf-8,' + encodeURIComponent(html));
}

// ---------- Ctrl+Shift+F: fallas de prueba (solo en el instalador de prueba) ----------
// Ninguna toca ventas, dinero ni la nube. Los nombres y teléfonos son inventados: sirven para ver que NO salgan.
async function fallasDePrueba() {
  if (!ventana || CANAL !== 'prueba') return;
  const botones = ['1. Error en la pantalla', '2. Error con datos inventados', '3. Falla al imprimir', '4. Se cierra la pantalla', 'Cerrar'];
  const { response } = await dialog.showMessageBox(ventana, {
    type: 'info', title: 'Fallas de prueba', buttons: botones, cancelId: 4, defaultId: 4, noLink: true,
    message: 'Provocar una falla de prueba',
    detail: 'No toca ventas ni dinero. Cada falla se avisa una vez cada 10 minutos.\n\n' + (avisos ? avisos.resumen() : '')
  });
  const js = c => ventana.webContents.executeJavaScript(c).catch(() => {});
  if (response === 0) js("setTimeout(() => { const prueba = undefined; prueba.fallaDePrueba; }, 0); 1");
  if (response === 1) js("setTimeout(() => { throw new Error('El cliente JUAN INVENTADO tel 9810000000 correo inventado@ejemplo.com NIP 0000'); }, 0); 1");
  if (response === 2) falla('impresion', 'la impresora no contestó', { operacion: 'prueba' });
  if (response === 3) ventana.webContents.forcefullyCrashRenderer();
}
