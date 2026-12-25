"""25 dic: recuperar la contraseña con un código al correo y cambiarla desde el panel.
Usa la biblioteca real de Supabase con la nube simulada: no toca la real ni manda correos.
Uso: SUPABASE_JS=ruta/dist/umd/supabase.js python3 pruebas/contrasena.py"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
from abrir_sin_contrasena import sesion, CORS, URL, PANEL, LIB
CHROME = '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome'
V, N = 'vieja-clave-1', 'nueva-clave-2026'
async def main():
    mal = 0
    def rev(t, c, i=''):
        nonlocal mal; mal += not c; print('✔' if c else '✘', t, '' if c else i)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        async def abrir(correo='d@ejemplo.com', ajena=False):
            e = {'clave': V, 'cod': '123456', 'usado': False, 'mandados': 0, 'salidas': [], 'red': True, 'cambios': [], 'limite': False, 'debil': False, 'errores': []}
            cx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await cx.new_page(); pg.on('pageerror', lambda x: e['errores'].append(str(x)))
            async def ruta(r):
                u, q = r.request.url, r.request
                js = lambda o, s=200: r.fulfill(status=s, headers=CORS, content_type='application/json', body=json.dumps(o))
                no = lambda c, s=400: js({'code': c, 'error_code': c, 'msg': c}, s)
                if u.split('#')[0].split('?')[0] == URL: return await r.fulfill(content_type='text/html', path=PANEL)
                if 'supabase-js' in u: return await r.fulfill(content_type='text/javascript', path=LIB, headers={'Access-Control-Allow-Origin': '*'})
                if 'supabase.co' not in u: return await r.abort()
                if q.method == 'OPTIONS': return await r.fulfill(status=200, headers=CORS)
                if not e['red']: return await r.abort()
                d = q.post_data_json if q.post_data else {}
                if '/recover' in u:
                    if e['limite']: return await no('over_email_send_rate_limit', 429)
                    e['mandados'] += 1; e['usado'] = False; return await js({})
                if '/verify' in u:
                    if d['token'] != e['cod'] or e['usado'] or d['type'] != 'recovery': return await no('otp_expired', 403)
                    e['usado'] = True; return await js(sesion(3600))
                if 'grant_type=password' in u: return await (js(sesion(3600)) if d['password'] == e['clave'] else no('invalid_credentials'))
                if '/logout' in u: e['salidas'].append(u.split('scope=')[-1]); return await r.fulfill(status=204, headers=CORS)
                if '/auth/v1/user' in u and q.method == 'PUT':
                    if e['debil']: return await no('weak_password', 422)
                    if d['password'] == e['clave']: return await no('same_password', 422)
                    e['cambios'].append(d); e['clave'] = d['password']; return await js(sesion(3600)['user'])
                if u.endswith('mis_permisos'):
                    return await js({'ok': False, 'motivo': 'sin_acceso'} if ajena else {'ok': True, 'nombre': 'Joel', 'rol': 'encargado', 'permisos': ['productos']})
                return await js({'ok': True})
            await cx.route('**/*', ruta); await pg.goto(URL); await pg.wait_for_selector('#vLogin', state='visible')
            return cx, pg, e
        async def nueva(pg, cod, a, c=None):
            await pg.fill('#rcpCodigo', cod); await pg.fill('#rcpNueva', a); await pg.fill('#rcpNueva2', a if c is None else c)
            await pg.click('#rcpOk'); await pg.wait_for_function("!document.getElementById('rcpOk').disabled")
            return await pg.inner_text('#rcpMsg')
        async def pedir(pg, correo='d@ejemplo.com'):
            await pg.click('#btnOlvide'); await pg.fill('#rcpCorreo', correo); await pg.click('#rcpOk')
        # --- recuperar ---
        cx, pg, e = await abrir()
        await pedir(pg, 'sin-arroba'); rev('correo mal escrito no manda nada', 'completo' in await pg.inner_text('#rcpMsg') and not e['mandados'])
        await pg.fill('#rcpCorreo', 'd+caja1@ejemplo.com'); await pg.click('#rcpOk'); rev('las cajas no se recuperan aquí', 'caja' in await pg.inner_text('#rcpMsg') and not e['mandados'])
        await pg.fill('#rcpCorreo', 'd@ejemplo.com'); await pg.click('#rcpOk'); await pg.wait_for_selector('#rcp2', state='visible')
        rev('manda un código', e['mandados'] == 1); rev('no dice si la cuenta existe', 'Si d@ejemplo.com tiene cuenta' in await pg.inner_text('#rcpTexto'))
        rev('otro código espera un minuto', await pg.is_disabled('#rcpOtro'))
        await pg.screenshot(path='/tmp/rcp.png')
        await pg.reload(); await pg.wait_for_selector('#rcp2', state='visible'); rev('si Android cierra la app al ir por el código, regresa al mismo paso', True)
        rev('corta', '10' in await nueva(pg, '123456', 'corta1')); rev('fácil', 'fácil' in await nueva(pg, '123456', '1111111111'))
        rev('no iguales', 'iguales' in await nueva(pg, '123456', N, N + 'x')); rev('ninguna de esas gastó el código', not e['usado'])
        rev('código equivocado', 'no es correcto' in await nueva(pg, '999999', N) and e['clave'] == V)
        rev('la misma de antes se rechaza', 'distinta' in await nueva(pg, '123456', V)); rev('sin quedar dentro', not await pg.evaluate("localStorage.getItem('modelorama-panel')"))
        e['debil'] = True; rev('filtrada se rechaza', 'fácil' in await nueva(pg, '123456', N)); e['debil'] = False
        await nueva(pg, '123456', N); await pg.wait_for_selector('#vApp', state='visible')
        rev('con el código ya usado se pudo corregir, cambió y entró', e['clave'] == N); rev('cerró todas las sesiones', 'global' in e['salidas'], e['salidas'])
        rev('no queda guardado el paso', not await pg.evaluate("localStorage.getItem('panel-recuperar')"))
        g = await pg.evaluate("JSON.stringify(localStorage)+JSON.stringify(sessionStorage)"); rev('la contraseña no se guarda en el equipo', N not in g and V not in g)
        # --- cambiar, con un encargado (sin permiso de usuarios) ---
        await pg.evaluate("ir('contrasena')"); await pg.wait_for_selector('#ccOk')
        rev('el encargado ve el apartado', await pg.evaluate("veo(buscarItem('contrasena')) && !veo(buscarItem('usuarios'))"))
        async def cambiar(a, n, c=None):
            await pg.fill('#ccActual', a); await pg.fill('#ccNueva', n); await pg.fill('#ccNueva2', n if c is None else c); await pg.click('#ccOk')
            await pg.wait_for_function("document.getElementById('ccMsg').innerText && !document.getElementById('ccOk').disabled"); return await pg.inner_text('#ccMsg')
        e['cambios'].clear(); e['salidas'].clear()
        rev('actual equivocada', 'actual no es' in await cambiar('otra-cosa-9', 'tercera-clave-7') and not e['cambios'])
        rev('igual a la actual', 'distinta' in await cambiar(N, N) and not e['cambios'])
        await pg.screenshot(path='/tmp/cc.png')
        t = await cambiar(N, 'tercera-clave-7'); rev('cambia, avisa y sigue dentro', 'Listo' in t and await pg.is_visible('#vApp') and e['clave'] == 'tercera-clave-7', t)
        rev('manda la actual y cierra las demás', e['cambios'][0].get('current_password') == N and 'global' in e['salidas'])
        e['red'] = False; t = await cambiar('tercera-clave-7', 'cuarta-clave-88'); rev('sin internet lo dice y no cambia', 'internet' in t and e['clave'] == 'tercera-clave-7', t); e['red'] = True
        rev('sin errores en la página', not e['errores'], e['errores']); await cx.close()
        # --- otros casos ---
        cx, pg, e = await abrir(ajena=True); await pedir(pg); await pg.wait_for_selector('#rcp2', state='visible')
        await pg.fill('#rcpCodigo', '123456'); await pg.fill('#rcpNueva', N); await pg.fill('#rcpNueva2', N); await pg.click('#rcpOk'); await pg.wait_for_selector('#vLogin', state='visible')
        rev('cuenta ajena o de caja: no se cambia', e['clave'] == V and 'No se cambió' in await pg.inner_text('#lgMsg')); await cx.close()
        cx, pg, e = await abrir(); e['limite'] = True; await pedir(pg); await pg.wait_for_function("document.getElementById('rcpMsg').innerText"); rev('demasiados correos', 'demasiadas' in await pg.inner_text('#rcpMsg'))
        e['red'] = False; await pg.click('#rcpVolver'); await pg.fill('#lgCorreo', 'd@ejemplo.com'); await pg.fill('#lgPass', V); await pg.click('#btnEntrar'); await pg.wait_for_function("document.getElementById('lgMsg').innerText")
        rev('entrar sin internet ya no dice "contraseña incorrecta"', 'internet' in await pg.inner_text('#lgMsg')); await cx.close()
        await b.close()
    print('FALLAS:', mal); sys.exit(bool(mal))
asyncio.run(main())
