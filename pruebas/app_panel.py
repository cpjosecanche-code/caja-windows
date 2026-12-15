"""Pruebas de la app de Android "Panel Modelorama" (paso 73): el panel dentro de la app, con Capacitor y la nube simulados,
y el mismo panel en el navegador (no debe cambiar nada).   python3 pruebas/app_panel.py [ruta a caja/panel.html]"""
import asyncio, sys, pathlib
from playwright.async_api import async_playwright
ARCHIVO = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).resolve().parent.parent / 'caja/panel.html')

NUBE = r'''
window.LL = []; window.PEND = [{ id: 's1', tipo: 'mayoreo', monto: 2450, descripcion: '10 cajas Victoria', detalle: {}, creada_en: new Date().toISOString(), tienda: 'San José', caja: 'Caja 1', cajero: 'Ana' }];
window.REG_OK = true;
window.supabase = { createClient: () => { const q = new Proxy(function(){}, { get: (t,k) => k==='then' ? undefined : q, apply: () => q });
  return { auth: { getSession: async () => ({ data: { session: { user: { id: 'u' } } } }), onAuthStateChange: () => ({ data: {} }), signOut: async () => { LL.push({ n: 'signOut' }); return {}; } },
    functions: { invoke: async () => ({ data: { llave: 'x' } }) }, from: () => q, storage: { from: () => q }, channel: () => q,
    rpc: async (n, a) => { LL.push({ n, a });
      if (n === 'mis_permisos') return { data: { ok: true, rol: window.ROL || 'dueno', nombre: 'José Manuel', permisos: ['empresa', 'ventas', 'productos'] } };
      if (n === 'solicitudes_pendientes') return { data: { ok: true, pendientes: PEND, recientes: [], celulares: 2, llaves_listas: true } };
      if (n === 'responder_solicitud') { PEND = []; return { data: { ok: true } }; }
      if (n === 'push_registrar_app') return { data: REG_OK ? { ok: true } : { ok: false, motivo: 'suscripcion_no_valida' } };
      if (n === 'tablero_inicio' || n === 'retiros_por_recoger') return { data: { ok: false, motivo: 'x' } };
      return { data: { ok: true } }; } }; } };'''
APP = r'''
window.ESC = {}; window.P = []; window.PERMISO = window.PERMISO || 'prompt';
window.Capacitor = { isNativePlatform: () => true, Plugins: { PushNotifications: {
  createChannel: async c => { P.push('canal:' + c.id + ':' + c.importance); }, addListener: async (e, f) => { ESC[e] = f; },
  checkPermissions: async () => ({ receive: PERMISO }), requestPermissions: async () => { P.push('pide'); if (PERMISO === 'prompt') PERMISO = 'granted'; return { receive: PERMISO }; },
  register: async () => { P.push('registra'); setTimeout(() => ESC.registration({ value: 'TOKEN123' }), 20); } } } };'''
res = []
def ok(n, c, i=''): res.append(bool(c)); print('✅' if c else '❌', n, '' if c else '→ ' + str(i)[:400])

async def abrir(b, antes, hash=''):
    pag = await (await b.new_context(viewport={'width': 390, 'height': 800})).new_page()
    pag.errores = []; pag.avisos = []
    pag.on('pageerror', lambda e: pag.errores.append(str(e)))
    async def dlg(d): pag.avisos.append(d.message); await d.accept()
    pag.on('dialog', dlg)
    await pag.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
    await pag.add_init_script(NUBE + antes)
    await pag.goto('file://' + ARCHIVO + hash); await pag.wait_for_timeout(700)
    return pag

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        p = await abrir(b, APP)
        ok('entra con su sesión guardada', await p.evaluate("S.yo && S.yo.rol") == 'dueno')
        ok('crea el canal con importancia máxima, pide permiso y se registra', await p.evaluate('P') == ['canal:autorizaciones:5', 'pide', 'registra'], await p.evaluate('P'))
        ok('guarda el celular en la nube', await p.evaluate("LL.some(l => l.n === 'push_registrar_app' && l.a.p_token === 'TOKEN123')"))
        await p.evaluate("ir('inicio'); ESC.pushNotificationActionPerformed({ notification: { data: { url: 'panel.html#autorizaciones' } } })"); await p.wait_for_timeout(300)
        t = await p.inner_text('#contenido')
        ok('tocar el aviso abre Autorizaciones con la solicitud', 'Venta de mayoreo' in t and '2,450' in t, t)
        ok('dice que los avisos están activados en la app', 'Avisos en esta app' in t and 'Activados' in t, t)
        await p.screenshot(path='/tmp/app_panel.png', full_page=True)
        await p.click('#auProbar'); await p.wait_for_timeout(100)
        ok('"Mandar una prueba" la manda', await p.evaluate("LL.some(l => l.n === 'push_probar')"))
        await p.evaluate("PEND.push({ ...PEND[0], id: 's2', tipo: 'gasto' }); ESC.pushNotificationReceived({})"); await p.wait_for_timeout(100)
        ok('si llega otra con la app abierta, aparece al momento', await p.locator('[data-si]').count() == 2)
        await p.click('[data-si="s1"]'); await p.wait_for_timeout(200)
        ok('Autorizar responde a la caja', await p.evaluate("LL.some(l => l.n === 'responder_solicitud' && l.a.p_id === 's1' && l.a.p_autorizar === true)"))
        await p.evaluate("imprimirFormato({ titulo: 'x', columnas: [], filas: [] })"); await p.wait_for_timeout(50)
        ok('imprimir avisa y no borra la pantalla', any('imprimir' in a for a in p.avisos) and await p.locator('#contenido').count() == 1, p.avisos)
        await p.evaluate("descargarArchivo(new Blob(['a']), 'a.xlsx')"); await p.wait_for_timeout(50)
        ok('descargar avisa', any('descargar' in a for a in p.avisos), p.avisos)
        await p.evaluate("entrarAlPanel()"); await p.wait_for_timeout(200)
        ok('entrar otra vez no duplica el canal', (await p.evaluate('P')).count('canal:autorizaciones:5') == 1)
        await p.evaluate("$('btnSalir').click()"); await p.wait_for_timeout(200)
        ll = await p.evaluate("LL.map(l => l.n + (l.a && l.a.p_endpoint || ''))")
        ok('al salir quita el celular ANTES de cerrar la sesión', 'push_quitarfcm:TOKEN123' in ll and ll.index('push_quitarfcm:TOKEN123') < ll.index('signOut'), ll)
        ok('sin errores', not p.errores, p.errores)

        p = await abrir(b, APP, '#autorizaciones')
        ok('con la app cerrada, el aviso abre directo Autorizaciones', 'Venta de mayoreo' in await p.inner_text('#contenido'))
        p = await abrir(b, "window.PERMISO = 'denied';" + APP, '#autorizaciones')
        t = await p.inner_text('#contenido'); ok('sin permiso lo explica y ofrece Activar', 'apagadas' in t and 'registra' not in await p.evaluate('P'), t)
        p = await abrir(b, 'window.REG_OK = false;' + APP, '#autorizaciones')
        await p.evaluate("REG_OK = false; avisosApp()"); await p.wait_for_timeout(300)
        t = await p.inner_text('#contenido'); ok('si la nube no lo guarda, no dice "Activados"', 'No se pudieron activar' in t, t)
        p = await abrir(b, "window.ROL = 'encargado';" + APP)
        ok('el encargado no se registra (solo el propietario autoriza)', await p.evaluate('P') == [])

        p = await abrir(b, '', '#autorizaciones')
        t = await p.inner_text('#contenido')
        ok('en el navegador todo sigue igual', 'Notificaciones en este celular' in t and not await p.evaluate("APP.si || LL.some(l => l.n === 'push_registrar_app')"), t)
        await p.evaluate("$('btnSalir').click()"); await p.wait_for_timeout(100)
        ok('en el navegador, salir no quita avisos y sin errores', not await p.evaluate("LL.some(l => l.n === 'push_quitar')") and not p.errores, p.errores)
        await b.close()
    print(f'\n{sum(res)}/{len(res)}'); sys.exit(0 if all(res) else 1)
asyncio.run(main())
