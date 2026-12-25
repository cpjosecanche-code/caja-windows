// El panel dentro del programa imprime los tickets sin ventana (1.18.0). Electron de verdad y src/main.js sin cambios;
// la nube es simulada y la impresora también (se captura lo que se le manda).
//   npm run preparar && xvfb-run -a node pruebas/panel_imprime.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os');
if (!process.versions.electron) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'caja-panelimp-'));
  const r = require('child_process').spawnSync(require('electron'), ['--no-sandbox', __filename], { stdio: 'inherit', env: { ...process.env, DIR_PRUEBA: dir } });
  process.exit(r.status === null ? 1 : r.status);
}
const { app, BrowserWindow, dialog, session } = require('electron');
app.setPath('userData', process.env.DIR_PRUEBA);
dialog.showMessageBoxSync = () => 0;
const esperar = ms => new Promise(r => setTimeout(r, ms));
let mal = 0; const ok = (n, c, i) => { if (!c) mal++; console.log((c ? '✔ ' : '✖ ') + n + (c || i === undefined ? '' : ' -> ' + JSON.stringify(i))); };
const driver = [], crudo = []; let falla = false;
app.on('web-contents-created', (e, wc) => {
  wc.print = (op, cb) => {   // la ventana del ticket no ejecuta JavaScript: se lee el archivo que cargó
    const t = fs.readFileSync(require('url').fileURLToPath(wc.getURL()), 'utf8');
    driver.push({ op, t }); setImmediate(() => cb(!falla, falla ? 'failed' : ''));
  };
});
const cp = require('child_process');
cp.execFile = (prog, args, op, cb) => { crudo.push([...fs.readFileSync(op.env.CAJA_ARCHIVO)]); cb(null, 'OK', ''); };
require('../src/main.js');
const de = p => BrowserWindow.getAllWindows().find(w => w.webContents.getURL().includes(p));
const js = (w, c) => w.webContents.executeJavaScript(c);
const tiene = (b, s) => Buffer.from(b).includes(Buffer.from(s));
const NUBE = `window.ABIERTAS = 0; window.PREGUNTAS = []; const abrir = window.open.bind(window);
  window.open = (...a) => { ABIERTAS++; return { document: { write() {}, open() {}, close() {} }, close() {} }; };
  window.alert = () => {}; window.confirm = t => { PREGUNTAS.push(t); return true; };
  window.rpc = async n => n === 'rep_ticket' ? { ok: true, folio: 15, caja_num: 1, fecha: new Date().toISOString(), cajero: 'Alan', total: 58, total_productos: 58, efectivo: 58, recibido: 100, cambio: 42, renglones: [{ nombre: 'CORONA MEGA', cantidad: 1, precio: 58, importe: 58 }] } : n === 'reimprimir_retiro' ? { ok: true, empresa: { nombre_comercial: 'Modelorama' }, tienda: { nombre: 'Pioneros', municipio: 'Hecelchakán' },
    retiro: { codigo: '123456789012', tipo: 'seguridad', monto: 3000, creado_en: new Date().toISOString(), caja: 'Caja 1', cajero: 'Danilo', desglose: { 500: 6 } } } : { ok: false }; 1`;
app.whenReady().then(async () => {
  const reloj = setTimeout(() => { console.log('✖ se tardó demasiado'); app.exit(1); }, 60000);
  session.defaultSession.webRequest.onBeforeRequest({ urls: ['http://*/*', 'https://*/*', 'wss://*/*'] }, (d, cb) => cb({ cancel: true }));
  await esperar(1500);
  await js(de('/inicio.html'), "setTimeout(() => document.getElementById('panel').click(), 0); 1").catch(() => {});
  await esperar(3000);
  const p = de('/panel.html');
  ok('el panel tiene el puente de impresión', await js(p, "!!(window.panelApp && window.panelApp.imprimirTicket)"));
  await js(p, NUBE);
  await js(p, "reimprimirRetiro('123456789012')"); await esperar(300);
  ok('con el driver: sale solo, sin ventana', driver.length === 1 && driver[0].op.silent === true && await js(p, 'ABIERTAS') === 0, driver);
  const t = driver[0] ? driver[0].t : '';
  ok('el ticket trae reimpresión, monto, cajero y código de barras', /REIMPRESIÓN/.test(t) && /3,000\.00/.test(t) && /Danilo/.test(t) && (t.match(/<rect/g) || []).length > 20 && !/<script/.test(t), t);
  await Promise.all([js(p, "reimprimirRetiro('123456789012'); reimprimirRetiro('123456789012'); 1"), esperar(800)]);
  ok('doble clic: un solo ticket', driver.length === 2, driver.length);
  falla = true; await js(p, "reimprimirRetiro('123456789012')"); await esperar(300);
  ok('si falla, pregunta y abre la ventana de siempre', await js(p, 'PREGUNTAS.length === 1 && ABIERTAS === 1'));
  falla = false;
  await js(p, "document.body.insertAdjacentHTML('beforeend', '<div id=tkVista></div>'); verTicket('v1')"); await esperar(300);
  await js(p, "$('tkImprimir').click()"); await esperar(800);
  const v = driver[driver.length - 1];
  ok('reimprimir una venta del panel: sale sola', driver.length === 4 && /CORONA MEGA/.test(v.t) && /Alan/.test(v.t), { n: driver.length, t: v && v.t.slice(0, 200) });
  // Modo "Directo a la impresora de tickets" (Xprinter)
  fs.writeFileSync(path.join(process.env.DIR_PRUEBA, 'config.json'), JSON.stringify({ impresora: '', forma: 'directo' }));
  const antes = process.platform; Object.defineProperty(process, 'platform', { value: 'win32' });
  p.webContents.getPrintersAsync = async () => [{ name: 'XP-80', isDefault: true, status: 0 }];
  await js(p, "ABIERTAS = 0; reimprimirRetiro('123456789012')"); await esperar(500);
  Object.defineProperty(process, 'platform', { value: antes });
  const b = crudo[0] || [];
  ok('directo: manda el ticket a la impresora, sin ventana', crudo.length === 1 && await js(p, 'ABIERTAS') === 0, crudo.length);
  ok('directo: lleva el código de barras y corta el papel', tiene(b, [0x1D, 0x6B, 73]) && tiene(b, [0x1D, 0x56, 0x42]) && tiene(b, 'Danilo'));
  ok('directo: NO abre el cajón', !tiene(b, [0x1B, 0x70, 0x00]));
  ok('directo: no sale el texto del script', !tiene(b, 'window.print'));
  console.log(mal ? `✖ ${mal} fallaron` : '✔ todo bien'); clearTimeout(reloj); process.reallyExit(mal ? 1 : 0);
});
