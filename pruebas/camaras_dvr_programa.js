// Cámaras (DVR) desde el panel (versión 1.18.0): los avisos entre la caja y el programa, con el Electron de verdad, src/main.js
// sin cambios y un DVR simulado que pide usuario y contraseña.  npm run preparar && xvfb-run -a node pruebas/camaras_dvr_programa.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), http = require('http');
if (!process.versions.electron) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'caja-prueba-'));
  const r = require('child_process').spawnSync(require('electron'), ['--no-sandbox', __filename], { stdio: 'inherit', env: { ...process.env, DIR_PRUEBA: dir } });
  process.exit(r.status === null ? 1 : r.status);
}
const { app, BrowserWindow, session, nativeImage } = require('electron');
app.setPath('userData', process.env.DIR_PRUEBA);
const esperar = ms => new Promise(r => setTimeout(r, ms));
let mal = 0; const ok = (n, c, i) => { if (!c) mal++; console.log((c ? '✔ ' : '✖ ') + n + (c ? '' : ' -> ' + JSON.stringify(i))); };
const cfg = () => JSON.parse(fs.readFileSync(path.join(process.env.DIR_PRUEBA, 'config.json'), 'utf8'));
app.whenReady().then(async () => {
  session.defaultSession.webRequest.onBeforeRequest({ urls: ['http://*/*', 'https://*/*', 'wss://*/*'] }, (d, cb) => cb({ cancel: true }));
  setTimeout(() => { console.log('✖ se tardó demasiado'); app.exit(1); }, 60000);
  const px = Buffer.alloc(1280 * 720 * 4); for (let i = 0; i < px.length; i++) px[i] = (i * 7919) % 251;
  const jpg = nativeImage.createFromBitmap(px, { width: 1280, height: 720 }).toJPEG(80);
  const srv = http.createServer((q, r) => { if (q.headers.authorization !== 'Basic ' + Buffer.from('caja:Clave#ñ1').toString('base64')) { r.writeHead(401, { 'WWW-Authenticate': 'Basic realm="x"' }); return r.end(); }
    r.writeHead(200); r.end(jpg); }).listen(0, '127.0.0.1');
  await esperar(1500);
  const ini = BrowserWindow.getAllWindows().find(w => w.webContents.getURL().includes('inicio.html'));
  await ini.webContents.executeJavaScript("setTimeout(() => document.getElementById('caja').click(), 0); 1").catch(() => {}); await esperar(1800);
  const w = BrowserWindow.getAllWindows().find(x => x.webContents.getURL().includes('/index.html')), js = c => w.webContents.executeJavaScript(c);
  const port = srv.address().port, d = `{ ip: '127.0.0.1', puerto: ${port}, canal: 3, usuario: 'caja', encendida: true`;
  let e = await js('cajaApp.dvrEstado()'); ok('sin configurar', e && !e.local && e.version === 0, e);
  let r = await js('cajaApp.dvrProbar(1)'); ok('probar sin cámara: lo dice', r && !r.ok && /no tiene cámara/.test(r.error), r);
  ok('IP mala no se guarda', await js("cajaApp.dvrAplicar({ ip: 'http://x' }, 1, 1)") === false);
  ok('guarda los datos del panel', await js(`cajaApp.dvrAplicar(${d}, clave: 'mala' }, 1, 1)`) === true);
  r = await js('cajaApp.dvrProbar(2)'); ok('contraseña mala', !r.ok && /incorrectos/.test(r.error), r);
  await js(`cajaApp.dvrAplicar(${d}, clave: 'Clave#ñ1' }, 2, 1)`); r = await js('cajaApp.dvrProbar(3)'); ok('foto de prueba', r.ok, r);
  let f = await js('cajaApp.dvrPendientes()'); ok('la foto queda lista para subir', f.length === 1 && f[0].meta.tipo === 'otro' && f[0].meta.ref === 'prueba 3', f);
  e = await js('cajaApp.dvrEstado()'); ok('estado: versión, resultado y datos, SIN contraseña', e.version === 2 && e.prueba === 3 && e.resultado.ok && e.local.canal === 3 && !/Clave|clave/.test(JSON.stringify(e)), e);
  ok('en el archivo no está escrita tal cual', !fs.readFileSync(path.join(process.env.DIR_PRUEBA, 'config.json'), 'utf8').includes('Clave#'));
  await js(`cajaApp.dvrAplicar(${d}, clave: null }, 3, 1)`); r = await js('cajaApp.dvrProbar(4)'); ok('sin contraseña nueva conserva la de antes', r.ok, r);
  await js(`cajaApp.dvrAplicar({ ...${d} }, encendida: false, clave: null }, 4, 1)`);
  await js("cajaApp.dvrFoto({ tipo: 'mayoreo' }); 1"); await esperar(600); f = await js('cajaApp.dvrPendientes()');
  ok('apagada: no toma fotos y conserva los datos', f.length === 2 && cfg().camara.apagada === true && (await js('cajaApp.dvrEstado()')).local.apagada, f);
  await js(`cajaApp.dvrAplicar(${d}, clave: null }, 5, 1)`); await js("cajaApp.dvrFoto({ tipo: 'mayoreo' }); 1"); await esperar(600);
  ok('prendida otra vez: toma fotos', (await js('cajaApp.dvrPendientes()')).length === 3);
  await js(`cajaApp.dvrAplicar(${d}, clave: null }, 1, 3)`); e = await js('cajaApp.dvrEstado()'); ok('otra caja en esta computadora: empieza de nuevo', e.caja_id === 3 && e.version === 1 && e.prueba === 0, e);
  ok('lo demás de config.json sigue', typeof cfg() === 'object' && cfg().camaraNube.caja_id === 3);
  console.log(mal ? `FALLARON ${mal}` : 'TODO BIEN'); app.exit(mal ? 1 : 0);
});
require('../src/main.js');
