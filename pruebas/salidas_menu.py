# 1.18.0 (26 dic): F10 Salidas sin "Saldo a proveedor" y sin el atajo Gasto (F7); desde la 1.19.0 la 5 es Merma. Lo demás igual, con ratón y con teclas.
import asyncio, os, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
RAIZ = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FALSO = open(RAIZ + '/pruebas/ticket_corto.py', encoding='utf8').read().split("FALSO = '''")[1].split("'''")[0]
mal = 0
def ok(n, c, i=''):
    global mal; mal += not c; print(('✔ ' if c else '✖ ') + n + ('' if c else f' -> {i}'))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        pg = await b.new_page(viewport={'width': 1366, 'height': 768}); await pg.add_init_script(FALSO)
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        await pg.goto(f'file://{RAIZ}/caja/index.html'); await pg.wait_for_timeout(600)
        await pg.evaluate("""() => { S.estado = { turno: { id: 't' }, configuracion: { limite_retiro_seguridad: 3000 }, tienda: 'San José', caja: 'Caja 1' }; S.yo = { id: 'e', nombre: 'Luis' }; mostrar('pVenta'); }""")
        lado = await pg.inner_text('.ak-lado')
        ok('al lado ya no está Gasto y sigue Salidas', 'Gasto' not in lado and 'Salidas' in lado and 'Entradas' in lado, lado)
        if len(sys.argv) > 1: await pg.screenshot(path=sys.argv[1] + '/lado.png')
        await pg.keyboard.press('F7'); await pg.wait_for_timeout(150)
        ok('F7 no abre nada', not await pg.locator('#modal h2').is_visible())
        await pg.keyboard.press('F10'); await pg.wait_for_timeout(150)
        ts = await pg.evaluate("[...document.querySelectorAll('[data-sal]')].map(x => x.dataset.sal)")
        t = await pg.inner_text('#modal')
        ok('Salidas: 1 a 6, la 5 es Merma, sin Saldo a proveedor', ts == ['1', '2', '3', '4', '5', '6'] and 'Merma' in t and 'Saldo' not in t, ts)
        if len(sys.argv) > 1: await pg.screenshot(path=sys.argv[1] + '/salidas.png')
        await pg.keyboard.press('5'); await pg.wait_for_timeout(100)
        ok('la tecla 5 abre Merma', 'Merma' in await pg.inner_text('#modal h2')); await pg.evaluate('cerrarModal()')
        for k, titulo in (('2', 'asto'), ('4', 'nvase'), ('6', 'Retiro voluntario')):
            await pg.evaluate('abrirSalidas()'); await pg.wait_for_timeout(80); await pg.keyboard.press(k); await pg.wait_for_timeout(200)
            h = await pg.inner_text('#modal h2'); ok(f'tecla {k} abre {h}', titulo in h, h); await pg.evaluate('cerrarModal()')
        await pg.evaluate("abrirSalidas(); document.querySelector('[data-sal=\"2\"]').click()"); await pg.wait_for_timeout(150)
        ok('Gasto con el ratón', 'asto' in await pg.inner_text('#modal h2'))
        await pg.keyboard.press('Escape'); await pg.keyboard.press('F1'); await pg.wait_for_timeout(150)
        ok('la ayuda de teclas ya no dice F7', 'F7' not in await pg.inner_text('#modal'))
        await b.close()
    print('TODO BIEN' if not mal else f'{mal} MAL'); sys.exit(bool(mal))
asyncio.run(main())
