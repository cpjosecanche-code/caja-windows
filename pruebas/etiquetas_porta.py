"""Etiqueta para porta precio (5.8 × 4 cm). Panel en Chrome con datos inventados. python3 pruebas/etiquetas_porta.py → /tmp/et_porta.pdf y /tmp/et_*.png"""
import asyncio, re, sys, pathlib, subprocess
from playwright.async_api import async_playwright
RAIZ = pathlib.Path(__file__).resolve().parent.parent
FALSO = re.search(r"FALSO_SUPABASE = '''(.*?)'''", (RAIZ / 'pruebas/paquete_a.py').read_text(encoding='utf-8'), re.S).group(1)
res = []
def ok(n, c, i=''): res.append(bool(c)); print(('OK    ' if c else 'FALLA ') + n + ('' if c else ' -> ' + str(i)[:400]))
NOM = ['Cerveza Modelo Especial Mega 1.2 L', 'Papas', 'Cerveza Corona Extra Familiar Retornable 940 ml con nombre muy largo para la etiqueta', 'Cartón de cerveza Victoria 24 botellas']
PRE = [45, 7.5, 1234.5, 12999.9]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        for nom, w in (('celular', 390), ('pc', 1366)):
            err = []; pg = await b.new_page(viewport={'width': w, 'height': 900}, device_scale_factor=2); await pg.add_init_script(FALSO)
            await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'data:', 'blob:')) else r.abort())
            await pg.goto((RAIZ / 'caja/panel.html').as_uri()); await pg.wait_for_timeout(500); pg.on('pageerror', lambda e: err.append(str(e)))
            await pg.evaluate("""([N, P]) => { const ps = Array.from({ length: 20 }, (_, i) => ({ id: 'p' + i, nombre: N[i % 4], codigo: i % 4 === 1 ? 'ABC-12345678' : '75010641' + (10000 + i), presentacion: 'Mega', marca: 'Modelo', precio: P[i % 4], activo: true, tipo: 'normal' }));
              C.datos = { productos: ps, departamentos: [], tiendas: [{ id: 1, nombre: 'San José' }] }; C.pt = null; C.porId = new Map(ps.map(x => [x.id, x]));
              ET.promos = ps.map(x => ({ codigo: x.codigo, estado: 'vigente', tienda_id: null, cantidad: 2, precio: 85 })); document.querySelectorAll('#vLogin,#vAbriendo').forEach(x => x.style.display = 'none');
              let e = document.getElementById('contenido'); for (let x = e; x; x = x.parentElement) { x.hidden = false; x.classList.remove('oculto'); } pintarEtiquetas(); }""", [NOM, PRE])
            print('---', nom); ops = await pg.locator('#etTam option').all_inner_texts()
            ok('Sale el tamaño y los otros siguen igual', ops == ['Chica (5 × 3 cm)', 'Porta precio (5.8 × 4 cm)', 'Mediana (6.3 × 3.8 cm)', 'Grande (9.5 × 5.5 cm)'], ops)
            await pg.evaluate("document.getElementById('etTam').value = 'porta'; document.getElementById('etTam').onchange({ target: document.getElementById('etTam') }); document.getElementById('etTodos').click()")
            q = "[...document.querySelectorAll('#etVista .et')].map(e => { const r = e.getBoundingClientRect(), u = e.lastElementChild.getBoundingClientRect(), k = 96 / 25.4; return [r.width / k, r.height / k, r.bottom - u.bottom, e.scrollHeight - e.clientHeight, e.scrollWidth - e.clientWidth]; })"
            m = await pg.evaluate(q); ok('Mide 58 × 40 mm', all(abs(x[0] - 58) < .1 and abs(x[1] - 40) < .1 for x in m), m); ok('Nada se corta (nombre largo, promoción y código)', len(m) == 8 and all(x[2] >= 0 and x[3] <= 0 and x[4] <= 0 for x in m), m)
            pr = await pg.evaluate("[...document.querySelectorAll('#etVista .et-pre')].every(e => e.scrollWidth <= e.clientWidth)"); ok('El precio cabe completo', pr)
            await pg.locator('#etVista').screenshot(path=f'/tmp/et_{nom}.png')
            if nom == 'pc':
                html = await pg.evaluate("() => new Promise(r => { imprimirEtiquetas(); const f = document.getElementById('etMarco'); f.contentWindow.print = () => {}; r(f.contentDocument.documentElement.outerHTML); })")
                h = await b.new_page(); await h.set_content(html); await h.pdf(path='/tmp/et_porta.pdf', prefer_css_page_size=True, print_background=True); await h.close()
                t = [subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), '/tmp/et_porta.pdf', '-'], capture_output=True, text=True).stdout.count('PROMO') for i in (1, 2)]; ok('18 por hoja carta', t == [18, 2], t)
            ok('Sin errores de JS', not err, err)
        await b.close()
    print(f'{sum(res)}/{len(res)}'); sys.exit(not all(res))
asyncio.run(main())
