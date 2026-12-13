// DVR simulado con Digest (como Dahua) + pruebas de src/dvr.js
const http = require('http'), crypto = require('crypto'), fs = require('fs'), os = require('os'), path = require('path');
const { CamaraDvr, tomarFoto } = require(process.argv[2] || require('path').join(__dirname, '..', 'src', 'dvr.js'));
const md5 = s => crypto.createHash('md5').update(s).digest('hex');
const JPG = Buffer.concat([Buffer.from([0xFF, 0xD8, 0xFF, 0xE0]), crypto.randomBytes(5000)]);
let modo = 'ok';
const srv = http.createServer((req, res) => {
  if (modo === 'lento') return;   // nunca contesta
  const realm = 'Login to 9L082F6PAZC7A12', nonce = (req.headers.authorization || '').includes('otro999') ? 'otro999' : 'abc123';
  const a = req.headers.authorization || '';
  if (!a.startsWith('Digest')) { res.writeHead(401, { 'WWW-Authenticate': `Digest realm="${realm}", qop="auth", nonce="${nonce}", opaque="xyz"` }); return res.end(); }
  if (modo === 'dosVeces' && !srv.yaRechazo) { srv.yaRechazo = true; res.writeHead(401, { 'WWW-Authenticate': `Digest realm="${realm}", qop="auth", nonce="otro999", opaque="xyz"` }); return res.end(); }
  const p = {}; a.replace(/(\w+)=(?:"([^"]*)"|([^,\s]*))/g, (_, k, v1, v2) => { p[k] = v1 ?? v2; });
  const esp = md5(`${md5(`caja:${realm}:secreta`)}:${nonce}:${p.nc}:${p.cnonce}:${p.qop}:${md5('GET:' + p.uri)}`);
  if (p.response !== esp) { res.writeHead(401, { 'WWW-Authenticate': `Digest realm="${realm}", qop="auth", nonce="${nonce}"` }); return res.end(); }
  if (!/channel=1$/.test(req.url)) { res.writeHead(400); return res.end('Error'); }
  res.writeHead(200, { 'Content-Type': 'image/jpeg' }); res.end(JPG);
});
let ok = 0, mal = 0;
const ver = (c, t) => { if (c) { ok++; console.log('✔', t); } else { mal++; console.log('✘', t); } };
srv.listen(0, '127.0.0.1', async () => {
  const port = srv.address().port, base = { ip: '127.0.0.1', puerto: port, usuario: 'caja', clave: 'secreta', canal: 1 };
  const f = await tomarFoto(base); ver(f.equals(JPG), 'foto con Digest correcta');
  modo = 'dosVeces'; ver((await tomarFoto(base)).equals(JPG), 'DVR que rechaza el primer intento (como Pioneros): a la segunda sí');
  modo = 'ok';
  try { await tomarFoto({ ...base, clave: 'mala' }); ver(false, 'clave mala'); } catch (e) { ver(/incorrectos/.test(e.message), 'clave mala → ' + e.message); }
  try { await tomarFoto({ ...base, canal: 2 }); ver(false, 'canal 2'); } catch (e) { ver(/400/.test(e.message), 'canal sin cámara → ' + e.message); }
  try { await tomarFoto({ ...base, puerto: 1 }); ver(false, 'puerto'); } catch (e) { ver(true, 'DVR apagado → ' + e.message); }
  modo = 'lento'; let t = Date.now();
  try { await tomarFoto(base, 1500); ver(false, 'lento'); } catch (e) { ver(Date.now() - t < 2500, `DVR que no contesta se corta a tiempo (${Date.now() - t} ms) → ${e.message}`); }
  modo = 'ok';
  // Cola de fotos
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'cam-'));
  let cfg = null;
  const cam = new CamaraDvr(dir, () => cfg);
  t = Date.now(); cam.pedir({ tipo: 'mayoreo' }); ver(Date.now() - t < 5 && cam.lista().length === 0, 'sin cámara configurada: no hace nada');
  cfg = base;
  t = Date.now(); cam.pedir({ tipo: 'cancelar_venta', ref: 'C1-0100', turno_id: 'x', cuando: new Date().toISOString() });
  ver(Date.now() - t < 5, `pedir() regresa al instante (${Date.now() - t} ms)`);
  await new Promise(r => setTimeout(r, 300));
  const p = cam.pendientes(); ver(p.length === 1 && p[0].meta.tipo === 'cancelar_venta' && p[0].meta.ref === 'C1-0100', 'foto guardada con sus datos');
  ver(cam.leer(p[0].nombre).equals(JPG), 'se lee la foto');
  ver(cam.leer('../../etc/passwd') === null, 'no deja leer otros archivos');
  cam.borrar(p[0].nombre); ver(cam.lista().length === 0, 'al subir se borra');
  modo = 'lento'; cfg = { ...base }; 
  cam.pedir({ tipo: 'abrir_turno' }); ver(cam.lista().length === 0, 'DVR trabado: pedir no truena');
  modo = 'ok';
  // limpiar 10 días
  fs.writeFileSync(path.join(cam.carpeta, (Date.now() - 11 * 864e5) + '-aaaaaaaa.jpg'), JPG);
  fs.writeFileSync(path.join(cam.carpeta, (Date.now() - 9 * 864e5) + '-bbbbbbbb.jpg'), JPG);
  const n = cam.limpiar(); ver(n === 1 && cam.lista().length === 1, 'borra solo las de más de 10 días');
  console.log(cam.resumen());
  console.log(`\n${ok}/${ok + mal}`); process.exit(mal ? 1 : 0);
});
