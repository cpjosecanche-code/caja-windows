"""Subir PDF de BEES (paso 78). Necesita la base local 't' con los pasos 77 y 78, pdfjs-dist 4.10.38 y un PDF real:
python3 pruebas/bees.py documento.pdf carpeta/node_modules/pdfjs-dist   → fotos en /tmp/bs_*.png"""
import asyncio, sys, os, importlib.util
from playwright.async_api import async_playwright
PDF, LIB = sys.argv[1], sys.argv[2]
src = open(os.path.join(os.path.dirname(__file__), 'creditos.py'), encoding='utf-8').read().split('async def main')[0]
exec(src)
TIPOS.update({'p_creditos': 'jsonb', 'p_datos': 'jsonb', 'p_contado': 'numeric', 'p_anteriores': 'numeric', 'p_efectivo': 'numeric', 'p_transferencia': 'numeric', 'p_cubre': 'uuid[]', 'p_pagos': 'boolean'})
_rpc = rpc
def rpc(n, a): return _rpc(n, {k: (json.dumps(v, ensure_ascii=False) if TIPOS.get(k) == 'jsonb' else v) for k, v in (a or {}).items()})
MIAS += ['entregas_bees', 'guardar_entrega_bees', 'quitar_entrega_bees']
import threading, functools, http.server
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
SRV = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=os.path.dirname(ARCHIVO)))
threading.Thread(target=SRV.serve_forever, daemon=True).start(); BASE = f'http://localhost:{SRV.server_port}/'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        for nom, vp in (('celular', {'width': 390, 'height': 844}), ('pc', {'width': 1366, 'height': 900})):
            print('---', nom); sql('truncate entregas_proveedor cascade'); arrancar(); errores = []; red = {'ok': True, 'local': True, 'cdn': 0}
            pg = await b.new_page(viewport=vp, device_scale_factor=2 if nom == 'celular' else 1, service_workers='block')
            async def ruta(r):
                u = r.request.url
                if '/pdfjs/' in u and red['local'] is False: return await r.abort()
                if u.startswith((BASE, 'blob:', 'data:')): return await r.continue_()
                if 'pdfjs-dist@4.10.38' in u: red['cdn'] += 1
                if 'pdfjs-dist@4.10.38' in u and red['ok']: return await r.fulfill(path=LIB + u.split('4.10.38')[1], headers={'access-control-allow-origin': '*', 'content-type': 'text/javascript'})
                await r.abort()
            await pg.add_init_script(FALSO); await pg.route('**/*', ruta); await pg.goto(BASE + 'panel.html'); await pg.wait_for_timeout(500)
            pg.on('pageerror', lambda e: errores.append(str(e))); await pg.expose_function('baseLocal', lambda n, a: rpc(n, a)); await pg.evaluate(NUBE)
            await pg.evaluate("""mias => { const otra = window.rpc; window.confirm = () => true;
              window.rpc = async (n, a = {}) => { if (window.SINRED) return { ok: false, motivo: 'error_red' }; return mias.includes(n) ? await baseLocal(n, a) : otra(n, a); };
              window.SUBIDAS = []; sb.storage.from = c => ({ upload: async (r, bl, o) => { SUBIDAS.push([c, r, bl.size, o.contentType]); return { error: null }; }, remove: async r => { SUBIDAS.push(['borrar', r[0]]); return {}; },
                createSignedUrl: async r => ({ data: { signedUrl: 'about:blank#' + r } }) }); }""", MIAS)
            t = lambda s='#contenido': pg.inner_text(s)
            async def abrir(f=PDF):
                await pg.evaluate("ir('creditos')"); await pg.wait_for_timeout(600); await pg.click('#crNuevoP'); await pg.set_input_files('#cfPdf', f); await pg.wait_for_timeout(2500)
            # 0) sin internet para el lector, luego bien
            red['ok'] = red['local'] = False; await abrir(); ok('Sin internet: avisa que no cargó el lector', 'lector de PDF' in await t('#cfMsg'), await t('#cfMsg')); red['ok'] = True
            await abrir(); ok('Sin la copia propia usa la de respaldo', 'Leí 7' in await t('#bsCuerpo') and red['cdn'] > 1, red); red['local'] = True; red['cdn'] = 0; await pg.evaluate('pdfListo = null')
            # 1) tal como está hoy: los 4 créditos ya capturados
            await abrir(); c = await t('#bsCuerpo')
            ok('Lee 7 órdenes y 554 cajas', 'Leí 7 órdenes y 554 cajas' in c, c + await t('#cfMsg'))
            ok('Usa el lector incluido en el panel', red['cdn'] == 0, red)
            ok('Montos del documento', all(x in c for x in ('$65,985.44', '$42,168.74', '$108,154.18', '$29,000.00', '$79,154.18', '$168,329.05')), c)
            ok('Reconoce la tienda San José', await pg.evaluate("document.getElementById('bsTienda').selectedOptions[0].textContent") == 'San José')
            ok('Los 4 créditos ya estaban', c.count('Ya estaba capturado') == 4, c)
            ok('Los anteriores no estaban capturados', '$42,168.74 no estaban capturados' in c, c)
            await pg.evaluate("document.querySelector('.cr-form').scrollIntoView()"); await pg.wait_for_timeout(200); await pg.screenshot(path=f'/tmp/bs_a_{nom}.png')
            await pg.evaluate("document.getElementById('bsCred').scrollIntoView()"); await pg.wait_for_timeout(200); await pg.screenshot(path=f'/tmp/bs_b_{nom}.png')
            await pg.evaluate("{ const x = document.getElementById('cfOk'); x.click(); x.click(); }"); await pg.wait_for_timeout(1500); c = await t()
            ok('Guardada: deuda igual, pagado en historial', '$168,329.05' in c and 'Entrega del mié 16 dic guardada: 0 créditos nuevos y 4 que ya estaban' in c and sql('select sum(monto) from pagos_proveedor') == '108154.18' and sql('select count(*) from entregas_proveedor') == '1', c)
            s = await pg.evaluate('SUBIDAS'); ok('PDF guardado en el almacén privado', len(s) == 1 and s[0][0] == 'comprobantes' and s[0][3] == 'application/pdf', s)
            await pg.evaluate("[...document.querySelectorAll('h3')].find(x => x.textContent.startsWith('Entregas')).scrollIntoView()"); await pg.wait_for_timeout(200); await pg.screenshot(path=f'/tmp/bs_c_{nom}.png')
            await abrir(); ok('El mismo PDF no entra dos veces', 'ya está guardado' in await t('#cfMsg'), await t('#cfMsg'))
            await pg.evaluate("ir('creditos')"); await pg.wait_for_timeout(600); await pg.click('[data-bsq]'); await pg.wait_for_timeout(800)
            ok('Deshacer la entrega', sql('select count(*) from pagos_proveedor') == '0' and sql('select sum(falta) from _cuentas_pagar()') == '168329.05' and 'Entrega deshecha' in await t())
            # 2) desde cero, con un crédito anterior, pedido estimado y adelanto
            sql('delete from cuentas_pagar'); sql(f"select guardar_cuenta_pagar(null,1::smallint,'{M}','credito','VIEJO',29196.80,'2026-12-16')"); sql(f"select guardar_cuenta_pagar(null,1::smallint,'{M}','credito','FUTURO',999,'2027-01-05')")
            sql(f"select guardar_cuenta_pagar(null,1::smallint,'{M}','contado','EST',70000,'2026-12-16')"); sql(f"select registrar_adelanto(gen_random_uuid(),1::smallint,'{M}','deposito',29000,'2026-12-15')")
            await abrir(); c = await t('#bsCuerpo')
            ok('Adelantos coinciden y 4 nuevos', 'Tus adelantos coinciden' in c and c.count('Nuevo') == 4, c)
            ok('Propone el crédito que coincide, no el futuro', await pg.evaluate("[...document.querySelectorAll('#bsViejas input')].map(i => i.checked).join()") == 'true,false' and '$12,971.94 no estaban capturados' in c, c)
            await pg.click('#cfOk'); await pg.wait_for_timeout(1500)
            ok('Guardado: no duplica la transferencia, paga el viejo', sql('select sum(monto) from pagos_proveedor') == '108154.18' and sql("select falta from _cuentas_pagar() where referencia='VIEJO'") == '0.00' and sql('select sum(falta) from _cuentas_pagar()') == '169328.05' and sql("select count(*) from cuentas_pagar where referencia='EST'") == '0', await t())
            await pg.click('[data-bsq]'); await pg.wait_for_timeout(800); ok('Deshacer regresa el adelanto a favor', sql('select sum(saldo) from _adelantos()') == '29000.00')
            # 3) adelanto no reconocido y pago a mano
            sql(f"select registrar_adelanto(gen_random_uuid(),1::smallint,'{M}','deposito',6000,'2026-12-16')"); await abrir(); ok('Avisa que faltan $6,000 por reconocer', 'Faltan $6,000.00' in await t('#bsPagos'), await t('#bsPagos'))
            sql(f"select guardar_cuenta_pagar('00000000-0000-0000-0000-000000000003',1::smallint,'{M}','contado','MANO',500,'2026-12-16')"); sql("select pagar_cuentas('00000000-0000-0000-0000-0000000000b1','{00000000-0000-0000-0000-000000000003}',false,500,'efectivo','2026-12-16')")
            await abrir(); ok('Si ya pagó a mano, no repite pagos', 'no los repito' in await t('#bsPagos')); await pg.click('#cfOk'); await pg.wait_for_timeout(1300)
            ok('  y guarda solo los créditos', sql("select count(*) from cuentas_pagar where entrega_id is not null") == '4' and sql('select count(*) from pagos_proveedor where entrega_id is not null') == '0', await t())
            # 4) documentos alterados: ninguno pasa
            await pg.evaluate("f => {}", 0); await pg.click('#crNuevoP'); await pg.set_input_files('#cfPdf', PDF); await pg.wait_for_timeout(1500)
            r = await pg.evaluate("""async () => { const ls = await renglonesPdf(document.getElementById('cfPdf').files[0]); const prueba = f => { try { leerBees(f(ls.slice())); return 'PASÓ'; } catch (e) { return e.bees ? e.message : 'OTRO ' + e.message; } };
              const cam = (a, b) => l => { const i = l.findIndex(x => x.includes(a)); if (i < 0) throw new Error('no está ' + a); l[i] = l[i].replace(a, b); return l; };
              return { bien: prueba(l => l), caja: prueba(cam(' 147 CS', ' 146 CS')), precio: prueba(cam('$ 8,549.05', '$ 8,449.05')), factura: prueba(cam('Monto total $ 6,380.00', 'Monto total $ 6,370.00')), efectivo: prueba(cam('Efectivo ($ 79,154.18)', 'Efectivo ($ 78,154.18)')),
                renglon: prueba(cam('$ 1,405.60', '$ 1.405,60')), vence: prueba(cam('4758285713 Vencimiento 30/12/2026', '4758285713 Vencimiento 16/12/2026')), otro: prueba(() => ['Ticket', 'Sabritas']), sinpagos: prueba(l => l.filter(x => x !== 'Pagos')) }; }""")
            ok('El documento bueno pasa', r['bien'] == 'PASÓ', r); ok('Los 8 alterados se rechazan con motivo', all(v != 'PASÓ' and not v.startswith('OTRO') for k, v in r.items() if k != 'bien'), r)
            await pg.set_input_files('#cfPdf', '/mnt/user-data/uploads/72021fc2-image.jpg'); await pg.wait_for_timeout(1200); ok('Un archivo que no es PDF se rechaza', 'No pude abrir ese PDF' in await t('#cfMsg'), await t('#cfMsg'))
            ok('Nada se sale del ancho', await pg.evaluate('document.documentElement.scrollWidth <= innerWidth')); ok('Sin errores de JS', not errores, errores)
        await b.close()
    print(f'{sum(res)}/{len(res)}')
asyncio.run(main())
