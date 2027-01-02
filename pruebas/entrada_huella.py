"""2 ene 2027: entrar al panel con huella o con contraseña (assets/entrada-huella.js de la app de Android).
Panel de verdad, supabase-js de verdad, nube y app simuladas. Uso: SUPABASE_JS=…/supabase.js python3 pruebas/entrada_huella.py"""
import base64, json, os, sys, time
from playwright.sync_api import sync_playwright
A = os.path.dirname(os.path.abspath(__file__)); PANEL = os.path.join(A, '..', 'caja', 'panel.html')
JS = open(os.path.join(A, '..', 'android-panel/android/app/src/main/assets/entrada-huella.js'), encoding='utf8').read()
LIB = os.environ.get('SUPABASE_JS', os.path.join(A, '..', 'node_modules/@supabase/supabase-js/dist/umd/supabase.js'))
URL = 'https://panel.prueba/panel.html'; K, G = 'modelorama-panel', 'panel-apartada'
b64 = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
def ses(r='r1'):
    e = int(time.time()) + 3000
    return {'access_token': f"{b64({'alg':'HS256','typ':'JWT'})}.{b64({'sub':'u1','exp':e,'role':'authenticated','session_id':r})}.{b64({'f':1})}", 'token_type': 'bearer', 'expires_in': 3000, 'expires_at': e,
            'refresh_token': r, 'user': {'id': 'u1', 'email': 'd@ejemplo.com', 'aud': 'authenticated'}}
CORS = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*'}
APP = '''const F = window.__F = JSON.parse(sessionStorage.F || '{"activo":true,"ok":true,"huellas":0,"hay":[]}'); const g = () => sessionStorage.F = JSON.stringify(F);
window.Capacitor = { isNativePlatform: () => true, registerPlugin: () => new Proxy({}, { get: () => async () => ({}) }), Plugins: { Candado: {
  estado: async () => ({ activo: F.activo, puede: true }), sesion: async x => { F.hay.push(x.hay); g(); }, quitar: async () => { F.activo = false; g(); },
  huella: async () => { F.huellas++; g(); return { ok: F.ok, mensaje: F.ok ? '' : 'No se usó' }; } } } };'''
n = mal = 0
def rev(t, c, x=''):
    global n, mal; n += 1; mal += not c; print('OK   ' if c else 'FALLA', t, '' if c else x)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'))
    salidas = []
    def nueva(f=None, **ls):
        cx = b.new_context(viewport={'width': 390, 'height': 844}); pg = cx.new_page(); salidas.clear()
        def ruta(r):
            u = r.request.url; js = lambda o, s=200: r.fulfill(status=s, headers=CORS, content_type='application/json', body=json.dumps(o))
            if u.split('?')[0] == URL: return r.fulfill(content_type='text/html', path=PANEL)
            if u.startswith('https://panel.prueba'): return r.fulfill(status=404, body='')
            if 'supabase-js' in u: return r.fulfill(content_type='text/javascript', path=LIB, headers=CORS)
            if 'supabase.co' not in u: return r.abort()
            if r.request.method == 'OPTIONS': return r.fulfill(status=200, headers=CORS)
            if '/logout' in u: salidas.append(r.request.headers.get('authorization', '')); return r.fulfill(status=204, headers=CORS)
            if '/token' in u: return js(ses('nueva'))
            if '/user' in u: return js(ses()['user'])
            if 'mis_permisos' in u: return js({'ok': True, 'nombre': 'D', 'rol': 'dueno', 'permisos': []})
            return js({'ok': False, 'motivo': 'x'})
        cx.route('**/*', ruta); pg.on('dialog', lambda d: d.accept())
        cx.add_init_script(APP)
        cx.add_init_script("if (!sessionStorage.ini) { sessionStorage.ini = 1; const f = %s; if (f) { Object.assign(window.__F, f); sessionStorage.F = JSON.stringify(window.__F); } const l = %s; for (const k in l) localStorage.setItem(k, l[k]); }" % (json.dumps(f), json.dumps(ls)))
        pg.on('load', lambda _: pg.evaluate(JS) if 0 else None)
        cx.add_init_script("addEventListener('load', () => setTimeout(() => { (0, eval)(%s); }, 50));" % json.dumps(JS))
        pg.goto(URL); pg.wait_for_timeout(1500); return pg
    vis = lambda pg, i: pg.evaluate("i => { const e = document.getElementById(i); return !!e && e.offsetParent !== null; }", i)
    lee = lambda pg, k: pg.evaluate("k => localStorage.getItem(k)", k)
    F = lambda pg: pg.evaluate("window.__F")
    S = json.dumps(ses())
    pg = nueva(**{K: S}); rev('con sesión abre el panel y avisa que hay alguien', vis(pg, 'vApp') and F(pg)['hay'] == [True], F(pg)); rev('no pide otra huella', F(pg)['huellas'] == 0)
    pg.click('#btnSalir'); pg.wait_for_timeout(1800)
    rev('Salir: sale la entrada con los dos caminos', vis(pg, 'btnHuella') and vis(pg, 'lgPass') and not vis(pg, 'vApp'))
    rev('Salir: la sesión queda apartada y no se cierra', lee(pg, K) is None and lee(pg, G) == S and not salidas)
    rev('Salir: avisa que no hay nadie y no pide la huella sola', F(pg)['hay'][-1] is False and F(pg)['huellas'] == 0, F(pg))
    rev('el correo ya sale escrito', pg.input_value('#lgCorreo') == 'd@ejemplo.com'); pg.screenshot(path='/tmp/entrada.png')
    pg.click('#btnHuella'); pg.wait_for_timeout(1800)
    rev('con huella entra al panel, sin contraseña', vis(pg, 'vApp') and lee(pg, G) is None and bool(lee(pg, K)) and not salidas)
    pg = nueva(**{G: S}); rev('abrir la app sin sesión: la huella sale sola y entra, una sola vez', vis(pg, 'vApp') and F(pg)['huellas'] == 1, F(pg))
    pg = nueva({'ok': False}, **{G: S}); rev('huella que falla: se queda en la entrada', vis(pg, 'vLogin') and not vis(pg, 'vApp') and lee(pg, K) is None and lee(pg, G) == S)
    pg.fill('#lgPass', 'x'); pg.click('#btnEntrar'); pg.wait_for_timeout(1800)
    rev('y con contraseña entra', vis(pg, 'vApp') and '"nueva"' in (lee(pg, K) or '')); rev('la sesión apartada se cierra en la nube', lee(pg, G) is None and len(salidas) == 1 and '"nueva"' in lee(pg, K), salidas)
    pg = nueva({'ok': False}, **{G: S}); pg.click('#btnQuitarHuella'); pg.wait_for_timeout(900)
    rev('quitar la huella: solo queda la contraseña', not vis(pg, 'btnHuella') and not vis(pg, 'btnQuitarHuella') and vis(pg, 'lgPass') and lee(pg, G) is None and len(salidas) == 1)
    pg = nueva({'activo': False}, **{K: S}); pg.click('#btnSalir'); pg.wait_for_timeout(1200)
    rev('sin huella puesta, Salir cierra como siempre', vis(pg, 'vLogin') and not vis(pg, 'btnHuella') and lee(pg, G) is None and lee(pg, K) is None and len(salidas) == 1)
    pg = nueva(); rev('huella puesta pero sin sesión apartada: solo contraseña', vis(pg, 'lgPass') and not vis(pg, 'btnHuella') and F(pg)['huellas'] == 0)
    b.close()
print(f'{n - mal}/{n}'); sys.exit(bool(mal))
