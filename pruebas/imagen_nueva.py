# Imagen nueva (1.17.0): que se vea completa y que NO cambie lo impreso ni las teclas.
# Uso: python3 pruebas/imagen_nueva.py [index_anterior.html]  (con el archivo anterior compara el ticket impreso punto por punto)
import asyncio, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(AQUI, 'venta_local.py'), encoding='utf8').read().split('async def main')[0].replace("sys.argv[1] if len(sys.argv) > 1 else ", ''))
NUEVA = os.path.join(AQUI, '..', 'caja', 'index.html'); VIEJA = sys.argv[1] if len(sys.argv) > 1 else None
TICKET = '''()=>{ $('ticket').innerHTML='<div class="c b gr">MODELORAMA SAN JOSÉ</div><hr><table><tr><td>2 CORONA MEGA</td><td class="r">$85.00</td></tr></table><hr><div class="r gr">TOTAL $85.00</div><div class="codbar"><svg viewBox="0 0 50 10"><rect width="20" height="10"/></svg></div>'; }'''
bien = mal = 0
def ok(n, c, i=''):
    global bien, mal
    bien += bool(c); mal += not c; print('✔' if c else '✖', n, '' if c else i)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        async def abrir(archivo, w=1366, h=768):
            pg = await b.new_page(viewport={'width': w, 'height': h})
            await pg.add_init_script(FALSO_SUPABASE)
            await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            await pg.goto('file://' + os.path.abspath(archivo)); await pg.wait_for_timeout(500)
            await pg.evaluate(NUBE); await pg.evaluate(PREPARAR)
            return pg
        pg = await abrir(NUEVA)
        for w, h in ((1366, 768), (1024, 768), (1280, 720), (1920, 1080)):
            await pg.set_viewport_size({'width': w, 'height': h})
            for aviso in (False, True):
                await pg.evaluate("a=>{RED.sin=a;$('avisoRed').className=a?'sin':'oculto';$('avisoRed').textContent='Sin internet'}", aviso)
                r = await pg.evaluate("()=>{const c=$('btnCobrar').getBoundingClientRect(),t=$('tTotal').getBoundingClientRect();return {b:c.bottom<=innerHeight&&t.bottom<=innerHeight&&c.right<=innerWidth, s:document.documentElement.scrollWidth<=innerWidth&&document.querySelector('.ak-tools').scrollWidth<=innerWidth, l:document.querySelector('.ak-tabla').clientHeight}}")
                ok(f'{w}x{h} aviso={aviso}: Total y Cobrar completos', r['b'] and r['s'] and r['l'] > 100, r)
        await pg.evaluate("()=>{RED.sin=false;$('avisoRed').className='oculto';S.kits=new Map();S.productos.forEach(p=>{p.tipo_producto='normal';p.envase='Sin envase'});S.lineas=[];agregar(S.productos[0],1)}")
        for tecla, q in (('F3', "!!$('cnN')"), ('F10', "!!document.querySelector('[data-sal]')"), ('F1', "$('modal').innerText.includes('Artículo genérico')"), ('F12', "!!$('cbOk')")):
            await pg.keyboard.press(tecla); await pg.wait_for_timeout(120)
            ok('Tecla ' + tecla, await pg.evaluate(q)); await pg.evaluate('cerrarModal()')
        await pg.evaluate('abrirSalidas()')
        ok('Iconos de línea en Salidas y sin dibujitos', await pg.evaluate("document.querySelectorAll('#modal button .ic').length===6 && !/\\p{Extended_Pictographic}/u.test($('modal').innerText)"))
        await pg.evaluate('cerrarModal()')
        ok('Todos los iconos existen', await pg.evaluate("[...document.querySelectorAll('svg use')].every(u=>document.querySelector(u.getAttribute('href'))) && Object.values(ICONOS).every(k=>$('i-'+k))"))
        await pg.evaluate("()=>{S.lineas=[];$('scan').value='';}")
        await pg.click('#btnTema')
        ok('Modo obscuro: se prende, se guarda y regresa el cursor al código', await pg.evaluate("document.documentElement.classList.contains('oscuro')&&localStorage.getItem('tema-caja')==='oscuro'&&document.activeElement===$('scan')"))
        async def papel(q):
            await q.evaluate(TICKET); await q.emulate_media(media='print'); f = await q.screenshot(full_page=False); await q.emulate_media(media='screen'); return f
        if VIEJA:
            await pg.set_viewport_size({'width': 1366, 'height': 768}); v = await abrir(VIEJA); a = await papel(v)
            ok('Ticket impreso idéntico (con modo obscuro)', a == await papel(pg))
            await pg.evaluate('cambiarTema()'); ok('Ticket impreso idéntico (claro)', a == await papel(pg))
        await b.close()
    print(f'\nImagen nueva: {bien}/{bien + mal}'); sys.exit(mal > 0)
asyncio.run(main())
