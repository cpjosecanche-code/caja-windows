# San José C1-2217 (21 dic): envases (o cantidad) escritos y Esc / F12 sin salir del cuadro → el cobro abría con el total viejo.
# También: tocar el aviso de la revisión nocturna en la app del celular abre revision.html.
# Uso: python3 pruebas/deposito_al_cobrar.py [carpeta caja]
import asyncio, os, sys
from playwright.async_api import async_playwright
sys.argv, carpeta = sys.argv[:1], os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'caja'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
fuente = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'venta_local.py'), encoding='utf8').read()
V = {}; exec(fuente[:fuente.index('async def main')], V)
res = []
def ok(n, c, info=''): res.append(bool(c)); print('✔' if c else '✖', n, '' if c else info)

VENTA = """() => {
  localStorage.setItem('caja-folio', JSON.stringify({ caja_id: 1, numero: 1, venta_local: true, ultimo: 2216 }));
  window.T = null; window.imprimirVenta = r => { window.T = r; }; window.calcularDeposito = n => ({ monto: 12 * n, detalle: n + ' × botella' });
  const p = { id: 'p9', nombre: 'VICTORIA MEGA', precio_venta: 46, envase: 'Retornable', tipo_producto: 'normal', piezas_por_caja: 12, codigo_barras: '9' };
  S.porId.set('p9', p); S.lineas = [{ producto_id: 'p9', nombre: p.nombre, cantidad: 1, precio: 46, envase: 'Retornable', unidad: 1, sin_envase: 0 }];
  S.sel = S.lineas[0]; pintarLineas(); }"""
DATOS = "NUBE.llamadas.filter(x => x.nombre === 'caja_subir').map(x => x.a.p_datos)"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        async def nueva():
            g = await b.new_page(viewport={'width': 1366, 'height': 768})
            await g.add_init_script(V['FALSO_SUPABASE'])
            await g.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            await g.goto('file://' + carpeta + '/index.html'); await g.wait_for_timeout(500)
            await g.evaluate(V['NUBE']); await g.evaluate(V['PREPARAR']); await g.evaluate(VENTA)
            return g
        for tecla in ['Escape', 'F12', 'clic']:
            for campo, valor, total in [('env', '1', 58), ('cant', '3', 138)]:
                g = await nueva(); i = g.locator(f'input[data-a={campo}]').first
                await i.click(); await i.fill(''); await g.keyboard.type(valor)
                if tecla == 'clic': await g.click('#btnCobrar')
                else: await g.keyboard.press(tecla)
                await g.wait_for_timeout(250)
                txt = await g.inner_text('#modal'); ok(f'{tecla}/{campo}: la ventana de cobro dice ${total}', f'${total}.00' in txt, txt[:150])
                await g.fill('#cbRecibido', str(total)); await g.click('#cbOk'); await g.wait_for_timeout(500)
                t = await g.evaluate('T && [T.total, T.cambio]'); ok(f'{tecla}/{campo}: ticket ${total} y cambio $0', t == [total, 0], t)
                d = await g.evaluate(DATOS); ok(f'{tecla}/{campo}: sube una venta de ${total}', len(d) == 1 and d[0]['total_caja'] == total, d)
                await g.close()
        # Seguro: la venta cambia con la ventana ya abierta
        g = await nueva(); await g.evaluate('abrirCobro()'); await g.wait_for_timeout(100)
        await g.evaluate('() => { S.lineas[0].sin_envase = 1; pintarLineas(); }')
        await g.fill('#cbRecibido', '58'); await g.click('#cbOk'); await g.wait_for_timeout(400)
        ok('seguro: no cobró con el total viejo', await g.evaluate('T') is None and await g.evaluate(DATOS) == [])
        txt = await g.inner_text('#modal'); ok('seguro: enseña $58 y avisa', '$58.00' in txt and 'cambió' in txt, txt[:200])
        await g.fill('#cbRecibido', '58'); await g.click('#cbOk'); await g.wait_for_timeout(400)
        ok('seguro: al confirmar cobra $58 una sola vez', await g.evaluate('T && [T.total, T.cambio]') == [58, 0] and len(await g.evaluate(DATOS)) == 1)
        # Aviso del celular
        for url, fin in [('revision.html?r=25', '/revision.html?r=25'), ('panel.html#creditos', '#creditos'), ('https://malo.example/revision.html', '/panel.html')]:
            g = await b.new_page(); await g.add_init_script(V['FALSO_SUPABASE'] + """
              window.Capacitor = { isNativePlatform: () => true, getPlatform: () => 'android', Plugins: { PushNotifications: { addListener: (n, f) => { (window.OY = window.OY || {})[n] = f; } } } };""")
            await g.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            await g.goto('file://' + carpeta + '/panel.html'); await g.wait_for_timeout(500)
            hay = await g.evaluate("!!(window.OY && OY.pushNotificationActionPerformed)")
            if hay:
                await g.evaluate("u => { setTimeout(() => OY.pushNotificationActionPerformed({ notification: { data: { url: u } } }), 0); }", url)
                await g.wait_for_timeout(700)
            ok(f'aviso {url}', hay and g.url.endswith(fin), [hay, g.url]); await g.close()
        await b.close()
    print(f'{sum(res)}/{len(res)}'); sys.exit(0 if all(res) else 1)
asyncio.run(main())
