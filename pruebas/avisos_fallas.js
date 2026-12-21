// Avisos de fallas (versión 1.16.0) con el Electron de verdad y src/main.js sin cambios: cobra con Sentry bien, caído, mudo y sin internet.
//   npm run preparar && xvfb-run -a node pruebas/avisos_fallas.js
// La nube y Sentry son simulados: no sale nada a internet.
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), http = require('http');
if (!process.versions.electron) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'caja-avisos-'));
  const r = require('child_process').spawnSync(require('electron'), ['--no-sandbox', __filename], { stdio: 'inherit', env: { ...process.env, DIR_PRUEBA: dir, CAJA_AVISOS_DSN: 'http://llave@127.0.0.1:47991/1' } });
  process.exit(r.status === null ? 1 : r.status);
}
const { app, BrowserWindow, dialog, session } = require('electron');
app.setPath('userData', process.env.DIR_PRUEBA);
dialog.showMessageBoxSync = () => 0;
let boton = 4; dialog.showMessageBox = async () => ({ response: boton });
const esperar = ms => new Promise(r => setTimeout(r, ms));
let mal = 0; const ok = (n, c, i) => { if (!c) mal++; console.log((c ? '✔ ' : '✖ ') + n + (c || i === undefined ? '' : ' -> ' + JSON.stringify(i))); };
let modo = 'ok'; const llegaron = [];
const srv = http.createServer((q, r) => { let c = ''; q.on('data', d => c += d); q.on('end', () => { if (modo === 'mudo') return; if (modo === '503') { r.writeHead(503); return r.end(); } llegaron.push(JSON.parse(c.split('\n')[2])); r.end('{}'); }); });
const py = fs.readFileSync(path.join(__dirname, 'venta_local.py'), 'utf8');
const trozo = n => new RegExp(n + " = r'''([\\s\\S]*?)'''").exec(py)[1];
const de = p => BrowserWindow.getAllWindows().find(w => w.webContents.getURL().includes(p));
const js = (w, c) => w.webContents.executeJavaScript(c);
const enCola = () => { try { return fs.readdirSync(path.join(process.env.DIR_PRUEBA, 'avisos-fallas')).length; } catch (e) { return 0; } };
// 12 ventas; en las 2 primeras se provoca una falla de pantalla y una de la nube (el programa manda máximo 20 por hora)
const VENTAS = m => `(async () => { const t = []; const antes = NUBE.ventas.length, tk = TICKETS.length;
  for (let i = 0; i < 12; i++) {
    if (i < 2) { setTimeout(new Function('const o = undefined; o.falla${m}' + i), 0);
    avisarErrorSistema('operacion_${m}_' + i, { code: 'XX00' + i, message: 'Cliente JUAN INVENTADO 9810000000' }); }
    await new Promise(r => setTimeout(r, 5));
    S.ultimoCobro = null; const p = S.porId.get(i % 2 ? 'p1' : 'p2');
    S.lineas = [{ producto_id: p.id, cantidad: 1, nombre: p.nombre, precio: p.precio_venta }];
    abrirCobro(); $('cbRecibido').value = '200'; const n = TICKETS.length, t0 = performance.now(); $('cbOk').click();
    while (TICKETS.length === n && performance.now() - t0 < 5000) await new Promise(r => setTimeout(r, 1));
    t.push(performance.now() - t0); await new Promise(r => setTimeout(r, 60)); }
  await new Promise(r => setTimeout(r, 500));
  return { max: Math.max(...t), medio: t.reduce((a, b) => a + b) / t.length, tickets: TICKETS.length - tk, nube: NUBE.ventas.length - antes, cola: leerCola().length }; })()`;
app.whenReady().then(async () => {
  setTimeout(() => { console.log('✖ se tardó demasiado'); app.exit(1); }, 150000);
  await new Promise(r => srv.listen(47991, '127.0.0.1', r));
  session.defaultSession.webRequest.onBeforeRequest({ urls: ['http://*/*', 'https://*/*', 'wss://*/*'] }, (d, cb) => cb({ cancel: !d.url.startsWith('http://127.0.0.1:47991/') }));
  await esperar(1500);
  await js(de('/inicio.html'), "setTimeout(() => document.getElementById('caja').click(), 0); 1").catch(() => {});
  await esperar(2500);
  const caja = de('/index.html');
  await js(caja, trozo('NUBE') + ';1'); await js(caja, `(${trozo('PREPARAR').trim()})()`);
  await js(caja, "S.estado.caja = 'Caja 1'; S.estado.ok = true; sb.rpc = (...a) => window.__sbrpc(...a); (async () => { await actualizarFolioCaja(); return 1; })()");
  const bien = r => r.tickets === 12 && r.nube === 12 && r.cola === 0 && r.max < 250;
  for (const [m, que] of [['ok', 'Sentry bien'], ['503', 'Sentry caído'], ['mudo', 'Sentry que nunca contesta'], ['cerrado', 'sin conexión con Sentry']]) {
    modo = m; if (m === 'cerrado') { srv.closeAllConnections(); await new Promise(r => srv.close(r)); }
    const r = await js(caja, VENTAS(m === '503' ? 'c503' : m));
    ok(`12 cobros con ${que}: 12 tickets, 12 ventas, nada repetido (máx. ${Math.round(r.max)} ms, promedio ${Math.round(r.medio)} ms)`, bien(r), r);
    if (m === 'ok') { await esperar(800); ok('las fallas llegaron con tienda y caja', llegaron.length === 4 && llegaron.every(e => e.tags.tienda === 'San José' && e.tags.caja === 'Caja 1'), llegaron.length);
      ok('llegó una falla de pantalla con su renglón y una de la nube', llegaron.some(e => e.tags.parte === 'pantalla' && e.exception.values[0].stacktrace) && llegaron.some(e => e.tags.parte === 'nube' && /operacion_ok_/.test(e.tags.operacion)));
    }
  }
  await esperar(500);
  ok('lo que no salió quedó guardado', enCola() > 0, enCola());
  // Los botones del instalador de prueba (Ctrl+Shift+F)
  const tecla = async b => { boton = b; caja.webContents.sendInputEvent({ type: 'keyDown', keyCode: 'F', modifiers: ['control', 'shift'] }); await esperar(900); };
  await esperar(55000);
  const n0 = enCola(); await tecla(1); await tecla(2);
  ok('Ctrl+Shift+F provoca fallas de prueba', enCola() === n0 + 2, [n0, enCola()]);
  await tecla(3); await esperar(3500);
  ok('si la pantalla se cierra, regresa sola y queda el aviso', /index\.html/.test(caja.webContents.getURL()) && await js(caja, "!!document.getElementById('pLogin')") && fs.readdirSync(path.join(process.env.DIR_PRUEBA, 'avisos-fallas')).some(f => /"parte":"cierre"/.test(fs.readFileSync(path.join(process.env.DIR_PRUEBA, 'avisos-fallas', f), 'utf8'))));
  modo = 'ok'; await new Promise(r => srv.listen(47991, '127.0.0.1', r));
  const todo = JSON.stringify(llegaron) + fs.readdirSync(path.join(process.env.DIR_PRUEBA, 'avisos-fallas')).map(f => fs.readFileSync(path.join(process.env.DIR_PRUEBA, 'avisos-fallas', f), 'utf8')).join();
  ok('ningún dato inventado de cliente en lo enviado ni en lo guardado', !/JUAN|INVENTADO|98100|ejemplo\.com|CORONA|SABRITAS|Cajero/.test(todo));
  console.log(mal ? `FALLARON ${mal}` : 'TODO BIEN'); app.exit(mal ? 1 : 0);
});
require('../src/main.js');
