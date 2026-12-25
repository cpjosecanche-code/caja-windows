"""22 dic: al volver a abrir el panel no se enseña la contraseña si la sesión sigue viva.
Usa la biblioteca real de Supabase (supabase-js) con la nube simulada: no toca la real.
Antes: npm pack @supabase/supabase-js@2 y descomprimir; SUPABASE_JS=ruta/dist/umd/supabase.js
Uso: python3 pruebas/abrir_sin_contrasena.py [ruta de panel.html]"""
import asyncio, base64, json, os, sys, time
from playwright.async_api import async_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
PANEL = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, '..', 'caja', 'panel.html')
LIB = os.environ.get('SUPABASE_JS', '/tmp/sb/package/dist/umd/supabase.js')
URL = 'https://panel.prueba/panel.html'
b64 = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
def sesion(seg):
    exp = int(time.time()) + seg
    return {'access_token': f"{b64({'alg':'HS256','typ':'JWT'})}.{b64({'sub':'u1','exp':exp,'role':'authenticated'})}.{b64({'f':1})}", 'token_type': 'bearer',
            'expires_in': seg, 'expires_at': exp, 'refresh_token': 'r1', 'user': {'id': 'u1', 'email': 'd@ejemplo.com', 'aud': 'authenticated'}}
CORS = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*'}
async def main():
    mal = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        # sesión guardada (segundos que le quedan | None), renovar, mis_permisos, biblioteca, qué se debe ver al final, ¿sigue guardada?
        casos = [
            ('Sesión viva', 3000, 'ok', 'ok', True, 'vApp', True),
            ('Sesión por renovar (más de 1 hora fuera)', -60, 'ok', 'ok', True, 'vApp', True),
            ('Internet cae al abrir', 3000, 'ok', 'red', True, 'vAbriendo', True),
            ('Sin internet y por renovar', -60, 'red', 'red', True, 'vAbriendo', True),
            ('Falla de la nube', 3000, 'ok', 'sistema', True, 'vAbriendo', True),
            ('Sesión terminada de verdad', -60, 'no', 'ok', True, 'vLogin', False),
            ('Cuenta que no es del negocio', 3000, 'ok', 'ajena', True, 'vLogin', False),
            ('Primera vez, sin sesión', None, 'ok', 'ok', True, 'vLogin', False),
            ('No cargó ni la biblioteca', 3000, 'ok', 'ok', False, 'vAbriendo', True)]
        for nom, seg, ren, per, lib, fin, guardada in casos:
            cx = await b.new_context(viewport={'width': 390, 'height': 844}); pg = await cx.new_page(); est = {'per': per, 'ren': ren}
            async def ruta(r):
                u = r.request.url
                js = lambda o, s=200: r.fulfill(status=s, headers=CORS, content_type='application/json', body=json.dumps(o))
                if u.split('#')[0].split('?')[0] == URL: return await r.fulfill(content_type='text/html', path=PANEL)
                if 'supabase-js' in u: return await (r.fulfill(content_type='text/javascript', path=LIB, headers={'Access-Control-Allow-Origin': '*'}) if lib else r.abort())
                if 'supabase.co' not in u: return await r.abort()
                if r.request.method == 'OPTIONS': return await r.fulfill(status=200, headers=CORS)
                if '/auth/v1/token' in u:
                    if 'grant_type=password' in u: return await js(sesion(3600))
                    if est['ren'] == 'red': return await r.abort()
                    if est['ren'] == 'no': return await js({'code': 'refresh_token_not_found', 'message': 'Invalid Refresh Token: Refresh Token Not Found'}, 400)
                    await asyncio.sleep(1); return await js(sesion(3600))
                if '/logout' in u: return await r.fulfill(status=204, headers=CORS)
                if u.endswith('mis_permisos'):
                    if est['per'] == 'red': return await r.abort()
                    if est['per'] == 'sistema': return await js({'code': '57014', 'message': 'canceling statement'}, 500)
                    if est['per'] == 'ajena': return await js({'ok': False, 'motivo': 'sin_acceso'})
                    await asyncio.sleep(1); return await js({'ok': True, 'nombre': 'José Manuel', 'rol': 'dueno', 'permisos': []})
                return await js({'ok': True})
            await cx.route('**/*', ruta)
            # vigila cada cuadro si llegó a verse la contraseña
            await pg.add_init_script("window.VISTO=false;(function v(){const l=document.getElementById('vLogin');if(l&&l.offsetParent)VISTO=true;requestAnimationFrame(v)})();"
                + (f"if(!sessionStorage.puesta){{sessionStorage.puesta=1;localStorage.setItem('modelorama-panel',{json.dumps(json.dumps(sesion(seg)))})}}" if seg is not None else ''))
            await pg.goto(URL)
            ver = "['vAbriendo','vLogin','vApp'].filter(i=>{const e=document.getElementById(i);return e&&e.offsetParent})"
            try: await pg.wait_for_function(f"document.getElementById('{fin}')?.offsetParent && ('{fin}'!=='vAbriendo' || {str(not lib).lower()} || document.querySelector('#vAbriendo.fallo'))", timeout=60000)
            except Exception: pass
            async def rev(t, c, i=''):
                nonlocal mal; mal += not c; print('✔' if c else '✘', nom, '|', t, '' if c else i)
            v = await pg.evaluate(ver); await rev('pantalla final ' + fin, v == [fin], v)
            await rev('la contraseña ' + ('se pide' if fin == 'vLogin' else 'nunca se vio'), await pg.evaluate('VISTO') == (fin == 'vLogin'))
            await rev('sesión ' + ('conservada' if guardada else 'sin guardar'), bool(await pg.evaluate("localStorage.getItem('modelorama-panel')")) == guardada)
            if nom == 'No cargó ni la biblioteca':
                await pg.wait_for_timeout(8500); await rev('sale Reintentar a los 8 s', await pg.is_visible('#vAbriendo button.demora'))
            elif fin == 'vAbriendo':
                await pg.screenshot(path=f'/tmp/abrir_{per}.png'); est.update(per='ok', ren='ok')
                await pg.click('#vAbriendo button.demora')
                try: await pg.wait_for_selector('#vApp', state='visible', timeout=15000)
                except Exception: pass
                await rev('Reintentar entra sin contraseña', await pg.evaluate(ver) == ['vApp'] and not await pg.evaluate('VISTO'))
            if nom == 'Sesión viva':
                await pg.reload(); await pg.wait_for_selector('#vApp', state='visible'); await rev('otra vez cerrada y abierta, entra sola', not await pg.evaluate('VISTO'))
                await pg.click('#btnSalir'); await pg.wait_for_selector('#vLogin', state='visible'); await rev('Salir sí pide contraseña', not await pg.evaluate("localStorage.getItem('modelorama-panel')"))
                await pg.fill('#lgCorreo', 'd@ejemplo.com'); await pg.fill('#lgPass', 'x'); await pg.click('#btnEntrar')
                await pg.wait_for_selector('#vApp', state='visible'); await rev('entra con contraseña', await pg.evaluate(ver) == ['vApp'])
            if nom == 'Internet cae al abrir':
                est['per'] = 'red'; await pg.reload(); await pg.wait_for_selector('#btnOtraCuenta', state='visible'); await pg.click('#btnOtraCuenta')
                await pg.wait_for_selector('#vLogin', state='visible'); await rev('Entrar con otra cuenta', not await pg.evaluate("localStorage.getItem('modelorama-panel')"))
            await cx.close()
        await b.close()
    print('FALLAS:', mal); sys.exit(bool(mal))
if __name__ == '__main__': asyncio.run(main())
