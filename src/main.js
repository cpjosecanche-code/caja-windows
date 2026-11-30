'use strict';
// =====================================================================
//  Caja Modelorama — programa de Windows (etapa 1)
//  Trae dentro la misma caja de Netlify (caja/index.html) y le agrega:
//   · impresión directa del ticket, sin ventana
//   · arranque automático al prender la computadora
//   · actualizaciones automáticas desde GitHub Releases
//  Teclas del programa (no chocan con las de la caja):
//   Ctrl+Shift+P  elegir la impresora de tickets
//   Ctrl+Shift+U  versión y actualizaciones
//   Ctrl+Shift+R  recargar la caja
//   Ctrl+Shift+I  herramientas de desarrollo (para revisar fallas)
// =====================================================================
const { app, BrowserWindow, protocol, ipcMain, dialog, shell, powerMonitor } = require('electron');
const path = require('path');
const fs = require('fs');

const ORIGEN = 'app://caja';                       // la caja siempre vive en esta dirección (ahí guarda sus datos)
const CARPETA_CAJA = path.join(__dirname, '..', 'app', 'caja');
const ICONO = path.join(CARPETA_CAJA, 'icono-192.png');
// Dirección del panel en Netlify. Si queda vacía, el enlace "Panel" avisa que se abra desde el navegador.
// También se puede poner en config.json ("urlPanel") sin sacar versión nueva.
const URL_PANEL = 'https://caja-modelorama-sanjose.netlify.app';

const TIPOS = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.ico': 'image/x-icon',
  '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.woff': 'font/woff'
};

protocol.registerSchemesAsPrivileged([{
  scheme: 'app',
  privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true }
}]);

let ventana = null;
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

// ---------- Una sola caja abierta a la vez ----------
if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (!ventana) return;
    if (ventana.isMinimized()) ventana.restore();
    ventana.show(); ventana.focus();
  });
  app.whenReady().then(arrancar);
}

app.on('window-all-closed', () => app.quit());

function arrancar() {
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

  crearVentana();
  iniciarActualizaciones();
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
    if (!saliendo) setTimeout(() => { if (ventana && !ventana.isDestroyed()) ventana.webContents.reload(); }, 1500);
  });

  ventana.webContents.on('before-input-event', (e, i) => {
    if (i.type !== 'keyDown' || !i.control || !i.shift || i.alt) return;
    const k = (i.key || '').toLowerCase();
    if (k === 'p') { e.preventDefault(); elegirImpresora(); }
    else if (k === 'u') { e.preventDefault(); verVersion(); }
    else if (k === 'r') { e.preventDefault(); ventana.webContents.reload(); }
    else if (k === 'i') { e.preventDefault(); ventana.webContents.toggleDevTools(); }
  });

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
      if (actualizacion.lista && actualizacion.updater) actualizacion.updater.quitAndInstall(true, true);
      else ventana.close();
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
  if (url.startsWith(ORIGEN + '/')) {
    const resto = url.slice(ORIGEN.length);   // ej. /panel.html#promociones
    const base = (leerConfig().urlPanel || URL_PANEL || '').replace(/\/+$/, '');
    if (base) { shell.openExternal(base + resto); return; }
    dialog.showMessageBox(ventana, {
      type: 'info', title: 'Panel', buttons: ['Entendido'],
      message: 'El panel se abre en el navegador',
      detail: 'Abre Chrome y entra a la dirección de Netlify de siempre (la del panel).'
    });
  }
}

// ---------- Impresión directa (sin ventana) ----------
// La caja llama a window.print(); app-puente.js lo cambia por esto.
let colaImpresion = Promise.resolve();
ipcMain.handle('imprimir', e => {
  const wc = e.sender;
  const trabajo = colaImpresion.then(() => new Promise(resolve => {
    const c = leerConfig();
    const op = { silent: true, printBackground: true, margins: { marginType: 'none' } };
    if (c.impresora) op.deviceName = c.impresora;
    try {
      wc.print(op, (ok, motivo) => resolve({ ok: !!ok, motivo: ok ? null : String(motivo || '') }));
    } catch (err) {
      resolve({ ok: false, motivo: String(err && err.message || err) });
    }
  }));
  colaImpresion = trabajo.catch(() => {});
  return trabajo;
});

async function elegirImpresora() {
  if (!ventana) return;
  let lista = [];
  try { lista = await ventana.webContents.getPrintersAsync(); } catch (e) { console.error(e); }
  const c = leerConfig();
  const nombres = lista.map(p => p.name);
  const botones = ['Usar la predeterminada de Windows', ...nombres.map(n => (n === c.impresora ? '✔ ' : '') + n), 'Cancelar'];
  const { response } = await dialog.showMessageBox(ventana, {
    type: 'question', title: 'Impresora de tickets', buttons: botones, cancelId: botones.length - 1, defaultId: botones.length - 1,
    message: 'Elige la impresora de tickets de esta caja',
    detail: 'Ahora imprime en: ' + (c.impresora || 'la impresora predeterminada de Windows')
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
  if (!actualizacion.lista || !ventana || saliendo) return;
  if (powerMonitor.getSystemIdleTime() < 600) return;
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

async function verVersion() {
  if (!ventana) return;
  const botones = actualizacion.lista ? ['Instalar ahora', 'Cerrar'] : ['Buscar versión nueva', 'Cerrar'];
  const c = leerConfig();
  const { response } = await dialog.showMessageBox(ventana, {
    type: 'info', title: 'Caja Modelorama', buttons: botones, cancelId: 1, defaultId: 1, noLink: true,
    message: `Caja Modelorama — versión ${app.getVersion()}`,
    detail: `Actualizaciones: ${actualizacion.estado}\n`
      + `Impresora de tickets: ${c.impresora || 'la predeterminada de Windows'} (Ctrl+Shift+P para cambiarla)\n`
      + `Arranque automático: ${c.arranqueAutomatico === false ? 'apagado' : 'prendido'}`
  });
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
