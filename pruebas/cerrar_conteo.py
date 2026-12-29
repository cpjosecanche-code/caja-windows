"""Conteo de inventario (15 dic): botones de revisar y cerrar arriba; Revisar espera a que se guarde la última cantidad.
Corre el panel en Chrome con la nube simulada:  python3 pruebas/cerrar_conteo.py [ruta a caja/panel.html]"""
import asyncio, os, sys
from playwright.async_api import async_playwright
ARCHIVO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'caja', 'panel.html'))
sys.argv = sys.argv[:1]
FALSO = '''window.supabase = { createClient: () => { const q = new Proxy(function(){}, { get: (t,k) => k==='then' ? undefined : q, apply: () => q });
  return { auth: { getSession: async () => ({ data: { session: null } }), onAuthStateChange: () => ({ data: {} }), signOut: async()=>({}) },
           rpc: async () => ({ data: null, error: { message: 'x' } }), from: () => q, storage: { from: () => ({ getPublicUrl: () => ({ data: {} }) }) }, channel: () => q }; } };'''
NUBE = r'''(puede) => {
window.N = { falla: false, llamadas: [], estado: 'abierto', rs: Array.from({ length: 103 }, (_, i) => ({ producto_id: 'p' + i, codigo: '75000' + i, nombre: 'PRODUCTO ' + i, piezas_por_caja: 24,
  foto: null, sistema: -i, contado: i < 60 && i !== 3 ? 10 : null, costo: 10, capturado_por: 'Joel' })) };
window.rpc = async (n, a) => { N.llamadas.push({ n, a });
  if (n === 'capturar_conteo') { await new Promise(r => setTimeout(r, 500)); if (N.falla) return { ok: false, motivo: 'error_red' };
    a.p_renglones.forEach(f => N.rs.find(x => x.producto_id === f.producto_id).contado = f.contado); return { ok: true, guardados: 1, no_guardados: [] }; }
  if (n === 'cerrar_conteo') { N.estado = 'cerrado'; return { ok: true }; }
  if (n === 'ver_conteo') return { ok: true, puede_cerrar: puede, conteo: { id: 'c', folio: 1, nombre: 'Inventario inicial', tienda: 'Pioneros', estado: N.estado, creado_en: new Date().toISOString(), creado_por: 'José' }, renglones: N.rs.map(x => ({ ...x })) };
  return { ok: true }; };
window.confirm = () => true;
document.body.querySelectorAll('.oculto').forEach(e => { if (e.contains(document.getElementById('contenido'))) e.classList.remove('oculto'); });
[...document.querySelectorAll('input[type=password]')].forEach(e => { let x = e; while (x.parentElement && !x.parentElement.contains(document.getElementById('contenido'))) x = x.parentElement; x.remove(); });
}'''
R = []
def ok(n, c, i=''):
    R.append(bool(c)); print(('OK    ' if c else 'FALLA ') + n, '' if c else i)
VISIBLE = "id => { const r = document.getElementById(id).getBoundingClientRect(); const e = document.elementFromPoint(r.x + r.width / 2, r.top + 3); return r.top >= 0 && r.bottom <= innerHeight && !!e && !!e.closest('#' + id); }"
async def abrir(b, w, h, puede=True):
    pg = await b.new_page(viewport={'width': w, 'height': h}); pg.errores = []
    pg.on('pageerror', lambda e: pg.errores.append(str(e)))
    await pg.add_init_script(FALSO)
    await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
    await pg.goto('file://' + ARCHIVO); await pg.wait_for_timeout(500); pg.errores.clear()
    await pg.evaluate(NUBE, puede); await pg.evaluate("CP.lista = 'todos'; abrirConteo('c')"); await pg.wait_for_timeout(200)
    return pg
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for nom, w, h in (('pc', 1280, 800), ('celular', 390, 800)):
            pg = await abrir(b, w, h)
            ok(f'{nom}: Revisar se ve sin bajar', await pg.evaluate(VISIBLE, 'cpRevisar'))
            await pg.screenshot(path=f'/tmp/conteo_{nom}.png')
            await pg.locator('tr[data-p=p70]').scroll_into_view_if_needed(); await pg.wait_for_timeout(100)
            vis = await pg.evaluate(VISIBLE, 'cpRevisar'); (nom == 'pc') and ok('pc: a media lista Revisar sigue a la vista', vis); await pg.screenshot(path=f'/tmp/media_{nom}.png'); print('  alto de la barra:', await pg.evaluate("$('cpRevisar').closest('.tarjeta').offsetHeight"))
            await pg.evaluate("scrollTo(0,0)")
            await pg.fill('tr[data-p=p3] [data-k=piezas]', '7'); await pg.click('#cpRevisar')
            await pg.wait_for_selector('#reCerrar')
            ok(f'{nom}: la última cantidad sí entra en la revisión', await pg.evaluate("[...document.querySelectorAll('#contenido tbody tr')].some(t => t.innerText.includes('PRODUCTO 3\\n') && /\\+10/.test(t.innerText))"))
            ok(f'{nom}: Cerrar se ve sin bajar', await pg.evaluate(VISIBLE, 'reCerrar'))
            await pg.screenshot(path=f'/tmp/revisar_{nom}.png')
            await pg.fill('#reNota', 'nota'); await pg.click('#reCerrar'); await pg.wait_for_timeout(300)
            ok(f'{nom}: cierra una vez con su nota', await pg.evaluate("N.llamadas.filter(x => x.n === 'cerrar_conteo').length === 1 && N.llamadas.find(x => x.n === 'cerrar_conteo').a.p_nota === 'nota'"))
            ok(f'{nom}: aviso de cerrado visible y sin botón Cerrar', await pg.evaluate("$('reMsg').innerText.includes('Conteo cerrado') && !$('reCerrar')") and await pg.evaluate(VISIBLE, 'reMsg'))
            ok(f'{nom}: sin errores', not pg.errores, pg.errores); await pg.close()
        pg = await abrir(b, 1280, 800); await pg.evaluate("N.falla = true")
        await pg.fill('tr[data-p=p3] [data-k=piezas]', '7'); await pg.click('#cpRevisar'); await pg.wait_for_timeout(900)
        ok('si no se guardó una cantidad, no pasa a cerrar y avisa', await pg.evaluate("!!$('cpRevisar') && !$('cpRevisar').disabled && $('cpMsg').innerText.includes('no se guardó')")); await pg.close()
        pg = await abrir(b, 1280, 800, False); await pg.click('#cpRevisar'); await pg.wait_for_selector('#reVolver')
        ok('el encargado no ve Cerrar', await pg.evaluate("!$('reCerrar')"))
        await pg.click('#reVolver'); ok('Seguir contando regresa', await pg.evaluate("!!$('cpRevisar')")); await b.close()
    print(f'{sum(R)}/{len(R)}'); sys.exit(0 if all(R) else 1)
asyncio.run(main())
