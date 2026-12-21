// Prueba del segundo clic en el icono (versión 1.15.1), con el Electron de verdad y src/main.js sin cambios.
//   npm run preparar && xvfb-run -a node pruebas/segundo_clic.js
// No toca la nube: se bloquea todo lo que no sea app://caja.
'use strict';
const path = require('path'), fs = require('fs'), os = require('os');
if (!process.versions.electron) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'caja-prueba-'));
  const r = require('child_process').spawnSync(require('electron'), ['--no-sandbox', __filename], { stdio: 'inherit', env: { ...process.env, DIR_PRUEBA: dir } });
  process.exit(r.status === null ? 1 : r.status);
}
const { app, BrowserWindow, dialog, session } = require('electron');
app.setPath('userData', process.env.DIR_PRUEBA);
let respuesta = 0, preguntas = 0;
dialog.showMessageBoxSync = () => { preguntas++; return respuesta; };
const esperar = ms => new Promise(r => setTimeout(r, ms));
let mal = 0;
const ok = (n, c) => { if (!c) mal++; console.log((c ? '✔ ' : '✖ ') + n); };
const de = p => BrowserWindow.getAllWindows().filter(w => w.webContents.getURL().includes(p));
const caja = () => de('/index.html'), panel = () => de('/panel.html'), inicio = () => de('/inicio.html');
const clic = async () => { app.emit('second-instance'); await esperar(900); };
const js = (w, c) => w.webContents.executeJavaScript(c);
const elegir = async id => { await js(inicio()[0], `setTimeout(() => document.getElementById('${id}').click(), 0); 1`).catch(() => {}); await esperar(1800); };
app.whenReady().then(async () => {
  session.defaultSession.webRequest.onBeforeRequest({ urls: ['http://*/*', 'https://*/*', 'wss://*/*'] }, (d, cb) => cb({ cancel: true }));
  setTimeout(() => { console.log('✖ se tardó demasiado'); app.exit(1); }, 60000);
  await esperar(1500);
  ok('al abrir sale la bienvenida', inicio().length === 1 && !caja().length);
  await elegir('caja');
  ok('Caja abre la caja y quita la bienvenida', caja().length === 1 && !inicio().length);
  await js(caja()[0], 'window.MARCA = 7; 1');
  await clic();
  ok('segundo clic: sale la bienvenida con la caja abierta', inicio().length === 1 && caja().length === 1);
  ok('dice que la caja ya está abierta', /Ya está abierta/.test(await js(inicio()[0], 'document.body.innerText')));
  if (process.env.FOTO) fs.writeFileSync(process.env.FOTO, (await inicio()[0].webContents.capturePage()).toPNG());
  await clic();
  ok('otro clic no abre otra bienvenida', inicio().length === 1);
  await js(inicio()[0], `document.dispatchEvent(new KeyboardEvent('keydown', { key: '2' })); 1`); await esperar(500);
  ok('un número del lector no abre nada', inicio().length === 1 && !panel().length);
  await elegir('caja');
  ok('elegir Caja regresa a la misma (no se recarga ni se duplica)', caja().length === 1 && !inicio().length && await js(caja()[0], 'window.MARCA') === 7);
  await clic(); await elegir('panel');
  ok('Panel abre junto a la caja', panel().length === 1 && caja().length === 1 && !inicio().length);
  await clic();
  await js(inicio()[0], `document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); 1`).catch(() => {}); await esperar(500);
  ok('Esc cierra la bienvenida y todo sigue abierto', !inicio().length && caja().length === 1 && panel().length === 1);
  caja()[0].close(); await esperar(800);
  ok('se cierra la caja y el panel sigue', !caja().length && panel().length === 1 && preguntas === 1);
  await clic(); await elegir('caja');
  ok('con el panel abierto se puede abrir la caja', caja().length === 1 && panel().length === 1);
  respuesta = 1; caja()[0].close(); await esperar(500);
  ok('la caja vuelve a preguntar antes de cerrarse', preguntas === 2 && caja().length === 1);
  await js(panel()[0], "localStorage.setItem('modelorama-panel', 'x'); 1");
  panel()[0].close(); await esperar(4500);
  ok('al cerrar el panel se borra su sesión', !panel().length && await js(caja()[0], "localStorage.getItem('modelorama-panel')") === null);
  await clic(); respuesta = 0;
  let termino = false; app.on('will-quit', () => { termino = true; console.log('✔ cerrar la caja con la bienvenida abierta termina el programa'); console.log(mal ? `FALLARON ${mal}` : 'TODO BIEN'); process.exitCode = mal ? 1 : 0; if (mal) app.exit(1); });
  caja()[0].close(); await esperar(3000);
  if (!termino) { console.log('✖ el programa no terminó'); app.exit(1); }
});
require('../src/main.js');
