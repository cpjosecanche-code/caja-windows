"""Pruebas de "Recoger retiros" en el panel (paso 65): escanear sobres, sin internet, quitar, terminar.
Corre el panel en Chrome (tamaño celular) con la nube simulada:  python3 pruebas/recoger_retiros.py [ruta a caja/panel.html]"""
import asyncio, sys
from playwright.async_api import async_playwright

ARCHIVO = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/caja-windows/caja/panel.html'

FALSO_SUPABASE = '''window.supabase = { createClient: () => { const q = new Proxy(function(){}, { get: (t,k) => k==='then' ? undefined : q, apply: () => q });
  return { auth: { getSession: async () => ({ data: { session: null } }), onAuthStateChange: () => ({ data: {} }), signOut: async()=>({}) },
           rpc: async () => ({ data: null, error: { message: 'x' } }), from: () => q, storage: { from: () => ({ getPublicUrl: () => ({ data: {} }) }) }, channel: () => q }; } };'''

NUBE = r'''
() => {
const hace = d => new Date(Date.now() - d * 86400000).toISOString();
window.NUBE = { red: true, llamadas: [], abierta: {}, retiros: [
  { id: 'r1', codigo: '111111111111', tipo: 'seguridad', monto: 4000, creado_en: hace(4), tienda_id: 1, caja: 'Caja 1', cajero: 'Ana', recogido_en: null, recoleccion_id: null },
  { id: 'r2', codigo: '222222222222', tipo: 'cierre', monto: 1500, creado_en: hace(1), tienda_id: 1, caja: 'Caja 1', cajero: 'Luis', recogido_en: null, recoleccion_id: null },
  { id: 'r3', codigo: '333333333333', tipo: 'voluntario', monto: 2000, creado_en: hace(0.2), tienda_id: 1, caja: 'Caja 1', cajero: 'Ana', recogido_en: null, recoleccion_id: null },
  { id: 'r4', codigo: '444444444444', tipo: 'cierre', monto: 900, creado_en: hace(0.5), tienda_id: 2, caja: 'Caja 1', cajero: 'Pedro', recogido_en: null, recoleccion_id: null } ] };
const tiendaInfo = id => { const p = NUBE.retiros.filter(r => r.tienda_id === id && !r.recogido_en), ab = NUBE.abierta[id];
  return { id, nombre: id === 1 ? 'San José' : 'Pioneros', dias_aviso: 3, sobres: p.length, total: p.reduce((s, r) => s + r.monto, 0),
           mas_viejo: p.length ? p.map(r => r.creado_en).sort()[0] : null, abierta: ab || null, ultima: null }; };
window.rpc = async (nombre, a = {}) => {
  NUBE.llamadas.push({ nombre, a });
  if (!NUBE.red) return { ok: false, motivo: 'error_red' };
  if (nombre === 'retiros_por_recoger') return { ok: true, tiendas: [tiendaInfo(1), tiendaInfo(2)],
    retiros: NUBE.retiros.filter(r => !r.recogido_en || Object.values(NUBE.abierta).some(x => x.id === r.recoleccion_id)).map(r => ({ ...r })) };
  if (nombre === 'recoger_retiro') {
    const r = NUBE.retiros.find(x => x.codigo === a.p_codigo);
    if (!r) return { ok: false, motivo: 'no_existe' };
    if (r.tienda_id !== a.p_tienda) return { ok: false, motivo: 'otra_tienda', retiro: r, tienda: 'Pioneros' };
    const ab = NUBE.abierta[a.p_tienda] = NUBE.abierta[a.p_tienda] || { id: 'rc' + a.p_tienda, sobres: 0, total: 0, iniciada_en: new Date().toISOString() };
    if (r.recogido_en) return r.recoleccion_id === ab.id ? { ok: true, repetido: true, retiro: { ...r }, recoleccion: ab } : { ok: false, motivo: 'ya_recogido', retiro: r, por: 'José Manuel' };
    r.recogido_en = a.p_cuando; r.recoleccion_id = ab.id; ab.sobres++; ab.total += r.monto;
    return { ok: true, retiro: { ...r }, recoleccion: { ...ab } };
  }
  if (nombre === 'quitar_recogido') { const r = NUBE.retiros.find(x => x.codigo === a.p_codigo); const ab = NUBE.abierta[r.tienda_id];
    r.recogido_en = null; r.recoleccion_id = null; ab.sobres--; ab.total -= r.monto; return { ok: true, recoleccion: ab }; }
  if (nombre === 'cerrar_recoleccion') { const ab = NUBE.abierta[a.p_tienda]; delete NUBE.abierta[a.p_tienda];
    const f = NUBE.retiros.filter(r => r.tienda_id === a.p_tienda && !r.recogido_en);
    NUBE.cerrada = { ...ab, nota: a.p_nota };
    return { ok: true, tienda: 'San José', sobres: ab.sobres, total: ab.total, faltaron: f.length, faltaron_monto: f.reduce((s, r) => s + r.monto, 0), faltantes: f }; }
  if (nombre === 'recolecciones_historial') return { ok: true, recolecciones: NUBE.cerrada ? [{ ...NUBE.cerrada, estado: 'cerrada', tienda: 'San José', cerrada_en: new Date().toISOString(), faltaron: 1, faltaron_monto: 4000 }] : [] };
  return { ok: true };
};
localStorage.clear();
S.yo = { nombre: 'José Manuel', rol: 'dueno' }; S.permisos = ['empresa', 'ventas', 'productos'];
$('vLogin').classList.add('oculto'); $('vApp').classList.remove('oculto');
window.confirm = () => true;
}'''

PRUEBAS = r'''
async () => {
  const res = [], ok = (nombre, c, info = '') => res.push({ nombre, ok: !!c, info: String(info) });
  const espera = ms => new Promise(r => setTimeout(r, ms));
  const texto = () => $('contenido').innerText;
  pintarMenu();
  ok('Menú del propietario trae "Recoger retiros"', $('menu').innerText.includes('Recoger retiros'));
  await ir('recoger'); await espera(50);
  ok('Se ven las dos tiendas con lo pendiente', $('rgTiendas').innerText.includes('San José') && $('rgTiendas').innerText.includes('3 sobres') && $('rgTiendas').innerText.includes('Pioneros'), $('rgTiendas').innerText);
  ok('Aviso del sobre de hace 4 días (rojo)', !!$('rgTiendas').querySelector('button.tarde'), $('rgTiendas').innerHTML.slice(0, 300));
  ok('Avance 0 de 3', texto().includes('0 de 3'), texto());
  await escanearSobre('111111111111'); await espera(20);
  ok('Escanear sobre de San José → recogido', texto().includes('1 de 3') && $('rgMsg').innerText.includes('✅') && $('rgMsg').innerText.includes('Faltan 2'), $('rgMsg').innerText);
  ok('Se guarda en la nube con la hora del teléfono', NUBE.retiros[0].recogido_en && NUBE.llamadas.some(l => l.nombre === 'recoger_retiro' && l.a.p_cuando));
  await escanearSobre('111111111111');
  ok('Mismo sobre otra vez → "ya está escaneado" (sin repetir en la nube)', $('rgMsg').innerText.includes('ya está escaneado') && NUBE.llamadas.filter(l => l.nombre === 'recoger_retiro').length === 1, $('rgMsg').innerText);
  await escanearSobre('444444444444');
  ok('Sobre de Pioneros → rechazado (otra tienda)', $('rgMsg').innerText.includes('Pioneros') && $('rgMsg').innerText.includes('No se recogió') && !NUBE.retiros[3].recogido_en, $('rgMsg').innerText);
  await escanearSobre('abc');
  ok('Código que no es de retiro → rechazado', $('rgMsg').innerText.includes('no es de un retiro'), $('rgMsg').innerText);
  await escanearSobre('999999999999');
  ok('Código que no existe → rechazado', $('rgMsg').innerText.includes('no es de ningún retiro'), $('rgMsg').innerText);
  // Sin internet
  NUBE.red = false;
  await escanearSobre('222222222222'); await espera(20);
  ok('Sin internet → se guarda en el teléfono', rgCola().length === 1 && $('rgMsg').innerText.includes('guardado en el teléfono') && texto().includes('2 de 3'), texto());
  await escanearSobre('222222222222');
  ok('Sin internet, mismo sobre → no se duplica en la cola', rgCola().length === 1);
  await escanearSobre('555555555555');
  ok('Sin internet, código desconocido → no se guarda', rgCola().length === 1 && $('rgMsg').innerText.includes('no está en la lista'), $('rgMsg').innerText);
  NUBE.red = true;
  await subirColaRecoger(); await cargarRecoger();
  ok('Regresa el internet → se sube solo', rgCola().length === 0 && NUBE.retiros[1].recogido_en && texto().includes('2 de 3'), texto());
  // Quitar
  const q = $('rgCuerpo').querySelector('[data-rgq="222222222222"]');
  ok('Hay botón Quitar en lo escaneado', !!q);
  if (q) { q.click(); await espera(60); }
  ok('Quitar → vuelve a quedar por recoger', !NUBE.retiros[1].recogido_en && texto().includes('1 de 3'), texto());
  // Escribir el código a mano (o lector USB) + Enter
  $('rgCod').value = '333333333333'; $('rgCod').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' })); await espera(60);
  ok('Código escrito + Enter → recogido', !!NUBE.retiros[2].recogido_en && texto().includes('2 de 3'), texto());
  // Terminar con un faltante
  $('rgNota').value = 'prueba'; $('rgTerminar').click(); await espera(80);
  ok('Terminar → resumen con faltante', texto().includes('recogiste 2 sobres') && texto().includes('Faltaron 1'), texto());
  ok('Historial muestra la recolección', $('rgHist').innerText.includes('San José'), $('rgHist').innerText);
  ok('La nota llega a la nube', NUBE.cerrada && NUBE.cerrada.nota === 'prueba');
  // Inicio: aviso
  NUBE.retiros[0].recogido_en = null; NUBE.retiros[0].recoleccion_id = null;   // vuelve a quedar el sobre de hace 4 días
  vistaInicio(); await espera(60);
  ok('Inicio avisa del sobre viejo', $('rgInicio') && $('rgInicio').innerText.includes('San José') && $('rgInicio').innerText.includes('4 días'), $('rgInicio') && $('rgInicio').innerText);
  // Encargado no lo ve
  S.yo = { nombre: 'Joel', rol: 'encargado' }; pintarMenu();
  ok('El encargado NO ve "Recoger retiros" aunque tenga el permiso empresa', !$('menu').innerText.includes('Recoger retiros'));
  S.yo = { nombre: 'José Manuel', rol: 'dueno' }; pintarMenu();
  return res;
}'''


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        pg = await b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        await pg.add_init_script(FALSO_SUPABASE)
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        errores = []
        pg.on('pageerror', lambda e: errores.append(str(e)))
        await pg.goto('file://' + ARCHIVO)
        await pg.wait_for_timeout(600)
        errores.clear()
        await pg.evaluate(NUBE)
        res = await pg.evaluate(PRUEBAS)
        # Foto de la pantalla a medio recoger (para revisarla)
        await pg.evaluate("async () => { NUBE.cerrada = null; NUBE.retiros.forEach(r => { r.recogido_en = null; r.recoleccion_id = null; }); NUBE.abierta = {}; localStorage.clear(); RG.ultimoMsg=''; await ir('recoger'); await escanearSobre('111111111111'); }")
        await pg.wait_for_timeout(150)
        await pg.screenshot(path='/tmp/recoger_celular.png', full_page=True)
        bien = sum(1 for r in res if r['ok'])
        for r in res:
            print(('OK   ' if r['ok'] else 'FALLA') + ' ' + r['nombre'] + ('' if r['ok'] else '  -> ' + r['info'][:300]))
        print(f'{bien}/{len(res)}')
        if errores: print('ERRORES JS:', errores[:5])
        await b.close()
asyncio.run(main())
