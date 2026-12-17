"""Créditos y adelantos (paso 77). Panel en Chrome contra un Postgres LOCAL con el paso 77 de verdad (base 't' ya armada).
python3 pruebas/creditos.py   → fotos en /tmp/cr_*.png"""
import asyncio, json, subprocess, sys, importlib.util, re
from playwright.async_api import async_playwright
ARCHIVO = '/home/claude/caja-windows/caja/panel.html'
src = open('/home/claude/caja-windows/pruebas/paquete_a.py', encoding='utf-8').read()
FALSO = re.search(r"FALSO_SUPABASE = '''(.*?)'''", src, re.S).group(1)
NUBE = re.search(r"NUBE = r'''(.*?)'''", src, re.S).group(1)
TIPOS = {'p_id': 'uuid', 'p_tienda': 'smallint', 'p_proveedor': 'uuid', 'p_monto': 'numeric', 'p_vence': 'date', 'p_fecha_compra': 'date', 'p_fecha': 'date', 'p_cuentas': 'uuid[]', 'p_usar_adelantos': 'boolean', 'p_borrar': 'boolean'}
MIAS = ['creditos_panel', 'guardar_cuenta_pagar', 'borrar_cuenta_pagar', 'registrar_adelanto', 'pagar_cuentas', 'quitar_pago_proveedor']
def sql(q):
    r = subprocess.run(['su', 'postgres', '-c', 'psql -qAt -v ON_ERROR_STOP=1 -d t'], input=q, capture_output=True, text=True)
    if r.returncode: raise Exception(r.stderr)
    return r.stdout.strip()
def rpc(nombre, a):
    def v(k, x):
        if x is None: return 'null'
        if isinstance(x, list): x = '{' + ','.join(x) + '}'
        return "'" + str(x).replace("'", "''") + "'::" + TIPOS.get(k, 'text')
    return json.loads(sql(f"select {nombre}({', '.join(k + ' => ' + v(k, x) for k, x in (a or {}).items())})"))
M = '5d104796-367f-4b23-b5c8-ccaf367c50dd'
def arrancar():
    sql('truncate entregas_proveedor, cuentas_pagar, pagos_proveedor, pagos_proveedor_uso cascade')
    for ref, m, f, n in (('3532141671', 41302.41, '2026-12-23', 'Modelo Especial Mega y Montejo Mega'), ('3532070101', 65675.67, '2026-12-30', 'Modelo Especial bote 147 cajas'),
                      ('3532074217', 39459.09, '2026-12-30', 'Victoria Mega, Corona Mega y Modelo bote'), ('3532141656', 21891.88, '2026-12-30', 'Modelo Especial bote 49 cajas')):
        sql(f"select guardar_cuenta_pagar(null,1::smallint,'{M}','credito','{ref}',{m},'{f}','2026-12-16','{n}')")
res = []
def ok(n, c, i=''): res.append(bool(c)); print(('OK    ' if c else 'FALLA ') + n + ('' if c else ' -> ' + str(i)[:700]))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        for nom, vp in (('celular', {'width': 390, 'height': 844}), ('pc', {'width': 1366, 'height': 900})):
            arrancar(); errores = []
            pg = await b.new_page(viewport=vp, device_scale_factor=2 if nom == 'celular' else 1)
            await pg.add_init_script(FALSO); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            await pg.goto('file://' + ARCHIVO); await pg.wait_for_timeout(500)
            pg.on('pageerror', lambda e: errores.append(str(e)))
            await pg.expose_function('baseLocal', lambda n, a: rpc(n, a))
            await pg.evaluate(NUBE)
            await pg.evaluate("""mias => { const otra = window.rpc; window.CONFIRMA = []; window.confirm = t => { CONFIRMA.push(t); return true; };
              window.rpc = async (n, a = {}) => { if (window.SINRED) return { ok: false, motivo: 'error_red' }; return mias.includes(n) ? await baseLocal(n, a) : otra(n, a); };
              window.SUBIDAS = []; sb.storage.from = c => ({ upload: async (r, bl) => { SUBIDAS.push([c, r, bl.size]); return window.FOTOFALLA ? { error: { message: 'x' } } : { error: null }; }, remove: async r => { SUBIDAS.push(['borrar', r[0]]); return {}; },
                createSignedUrl: async r => ({ data: { signedUrl: 'data:image/gif;base64,R0lGODlhAQABAAAAACw=' } }) }); }""", MIAS)
            t = lambda s='#contenido': pg.inner_text(s)
            async def listo(): await pg.wait_for_timeout(450)
            print('---', nom)
            await pg.evaluate("ir('inicio')"); await pg.wait_for_timeout(900)
            c = await t('#tbCred'); ok('Inicio: total y próximo vencimiento', '$168,329.05' in c and '$41,302.41' in c and '23 dic' in c and 'faltan 6 días' in c, c)
            await pg.screenshot(path=f'/tmp/cr_inicio_{nom}.png')
            await pg.evaluate("document.querySelector('[data-tbt=\"2\"]').click()"); await listo()
            ok('Inicio: en Pioneros no sale (no debe nada)', await pg.query_selector('#tbCred') is None)
            await pg.evaluate("document.querySelector('[data-tbt=\"\"]').click()"); await listo()
            ok('Inicio: una sola tarjeta después de filtrar', await pg.evaluate("document.querySelectorAll('#tbCred').length") == 1)
            await pg.click('#tbCred'); await listo()
            c = await t(); ok('Créditos: lista por fecha', all(x in c for x in ('mié 23 dic', 'mié 30 dic', '$127,026.64', '3532070101', 'Pagar las 3')), c)
            await pg.screenshot(path=f'/tmp/cr_lista_{nom}.png', full_page=True)
            # pedido de contado para el 23
            await pg.click('#crNuevoC'); await pg.select_option('#cfTipo', 'contado'); await pg.fill('#cfMonto', '50,000'); await pg.click('#cfOk'); await listo()
            ok('Pide la fecha si falta', 'Elige la fecha' in await t('#cfMsg'))
            await pg.fill('#cfVence', '2026-12-23'); await pg.fill('#cfRef', 'PED23'); await pg.click('#cfOk'); await listo()
            c = await t(); ok('Entrega del 23 = 50,000 + 41,302.41', '$91,302.41' in c and 'Pedido de contado' in c, c)
            # adelanto con foto
            await pg.click('#crNuevoA'); await pg.fill('#cfMonto', '30000')
            await pg.set_input_files('#cfFoto', '/mnt/user-data/uploads/72021fc2-image.jpg'); await pg.screenshot(path=f'/tmp/cr_form_{nom}.png', full_page=True)
            await pg.evaluate("{ const x = document.getElementById('cfOk'); x.click(); x.click(); }"); await pg.wait_for_timeout(2500)
            c = await t(); ok('Adelanto baja lo que falta juntar: 61,302.41', '$61,302.41' in c and 'A favor: $30,000.00' in c, c)
            ok('Doble clic: un solo adelanto', sql('select count(*) from pagos_proveedor') == '1')
            s = await pg.evaluate('SUBIDAS'); ok('Foto subida al almacén privado y guardada', s and s[0][0] == 'comprobantes' and s[0][2] < 900000 and sql('select foto is not null from pagos_proveedor') == 't', s)
            await pg.screenshot(path=f'/tmp/cr_adelanto_{nom}.png', full_page=True)
            await pg.evaluate("document.querySelector('.cr-ven').scrollIntoView()"); await pg.wait_for_timeout(200); await pg.screenshot(path=f'/tmp/cr_abajo1_{nom}.png')
            await pg.evaluate("document.querySelector('.cr-pago').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(200); await pg.screenshot(path=f'/tmp/cr_abajo2_{nom}.png')
            await pg.click('[data-crf]'); await pg.wait_for_timeout(200); ok('Ver foto abre el comprobante', await pg.evaluate("document.body.lastElementChild.querySelector('img') !== null")); await pg.evaluate("document.body.lastElementChild.click()")
            # pagar la entrega del 23
            await pg.click('[data-crv="0"]'); await listo()
            await pg.wait_for_timeout(500); await pg.screenshot(path=f'/tmp/cr_pagar_{nom}.png')
            ok('Pagar propone el efectivo exacto', await pg.input_value('#cfMonto') == '61302.41' and 'queda pagado' in await t('#cfQueda'), await t('#cfForm') if await pg.query_selector('#cfForm') else await t('#crForm'))
            await pg.fill('#cfMonto', '70000'); ok('Avisa si es de más', 'de más' in await t('#cfQueda')); await pg.click('#cfOk'); await listo(); ok('No deja pagar de más', 'más de lo que falta' in await t('#cfMsg'))
            await pg.uncheck('#cfUsa'); ok('Sin adelantos pide todo', await pg.input_value('#cfMonto') == '91302.41'); await pg.check('#cfUsa')
            await pg.click('#cfOk'); await pg.wait_for_timeout(700)
            c = await t(); ok('Entrega pagada: queda 127,026.64', '$127,026.64' in c and 'Cuentas ya pagadas (2)' in c and 'mié 23 dic' not in c.split('Pagos y adelantos (')[0], c)
            # abono por transferencia a una cuenta
            await pg.click('[data-crp]'); await listo(); await pg.fill('#cfMonto', '5000'); await pg.select_option('#cfForma', 'transferencia'); ok('Dice que es abono', 'Es un abono' in await t('#cfQueda'))
            await pg.click('#cfOk'); await pg.wait_for_timeout(700); c = await t(); ok('Abono registrado', 'Abonado $5,000.00' in c and '$122,026.64' in c, c)
            # deshacer
            await pg.click('[data-crq]'); await pg.wait_for_timeout(700); ok('Deshacer el abono', '$127,026.64' in await t())
            await pg.evaluate("[...document.querySelectorAll('[data-crq]')].find(b => b.textContent === 'Regresar a favor').click()"); await pg.wait_for_timeout(700)
            c = await t(); ok('Regresar adelanto a favor', 'A favor: $30,000.00' in c and sql("select sum(falta) from _cuentas_pagar()") == '157026.64', c)
            # corregir y repetida
            await pg.evaluate("[...document.querySelectorAll('[data-cre]')].pop().click()"); await listo(); await pg.fill('#cfRef', '3532070101'); await pg.click('#cfOk'); await listo()
            ok('Orden repetida se rechaza', 'ya está capturado' in await t('#cfMsg'), await t('#cfMsg')); await pg.click('#cfNo')
            # foto que no sube / sin internet
            await pg.evaluate("window.FOTOFALLA = true"); await pg.click('#crNuevoA'); await pg.fill('#cfMonto', '100'); await pg.set_input_files('#cfFoto', '/mnt/user-data/uploads/72021fc2-image.jpg'); await pg.click('#cfOk'); await pg.wait_for_timeout(2500)
            ok('Si la foto falla, pregunta y guarda sin ella', 'sin la foto' in (await pg.evaluate('CONFIRMA')).pop() and sql("select foto is null from pagos_proveedor where monto=100") == 't')
            await pg.click('#crNuevoA'); await pg.fill('#cfMonto', '200'); await pg.evaluate("window.SINRED = true"); await pg.click('#cfOk'); await listo()
            ok('Sin internet avisa y conserva lo escrito', 'internet' in await t('#cfMsg') and await pg.input_value('#cfMonto') == '200' and await pg.is_enabled('#cfOk')); await pg.evaluate("window.SINRED = false")
            ok('Nada se sale del ancho', await pg.evaluate('document.documentElement.scrollWidth <= innerWidth'))
            ok('El encargado no lo ve en el menú', await pg.evaluate("(() => { S.yo.rol = 'encargado'; const v = veo(buscarItem('creditos')); S.yo.rol = 'dueno'; return !v; })()"))
            sql("update cuentas_pagar set vence = '2026-12-16' where referencia='3532141671'"); sql("update cuentas_pagar set vence='2026-12-19' where referencia='3532141656'"); sql('delete from pagos_proveedor_uso'); sql('delete from pagos_proveedor')
            await pg.evaluate("ir('creditos')"); await pg.wait_for_timeout(600); c = await t(); ok('Vencido y por vencer se marcan', 'venció ayer' in c and 'faltan 2 días' in c and await pg.evaluate("!!document.querySelector('.cr-ven.rojo') && !!document.querySelector('.cr-ven.ambar')"), c)
            await pg.evaluate("ir('inicio')"); await pg.wait_for_timeout(900); await pg.evaluate("document.getElementById('tbCred').scrollIntoView({block:'center'})"); await pg.screenshot(path=f'/tmp/cr_vencido_{nom}.png')
            ok('Sin errores de JS', not errores, errores)
        await b.close()
    print(f'{sum(res)}/{len(res)}')
asyncio.run(main())
