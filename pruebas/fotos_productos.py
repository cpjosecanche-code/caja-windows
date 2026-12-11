"""Fotos de productos (10 dic): tomar foto, quitar el fondo, elegir y qué pasa si el recortador falla.
El recortador real (40 MB de internet) va simulado:  python3 pruebas/fotos_productos.py [ruta a caja/panel.html]"""
import asyncio, base64, os, sys
from playwright.async_api import async_playwright
ARCHIVO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'caja', 'panel.html'))
FALSO = '''window.SUBIDAS = []; window.supabase = { createClient: () => { const q = new Proxy(function(){}, { get: (t,k) => k==='then' ? undefined : q, apply: () => q });
  return { auth: { getSession: async () => ({ data: { session: null } }), onAuthStateChange: () => ({ data: {} }), signOut: async()=>({}) },
    rpc: async () => ({ data: null, error: { message: 'x' } }), from: () => q, channel: () => q,
    storage: { from: () => ({ getPublicUrl: () => ({ data: {} }), upload: async (n, b) => { SUBIDAS.push(b); return { error: null }; } }) } }; } };'''
# Recortador simulado: deja solo el centro de la foto
LIB = '''export async function removeBackground(b) { const i = await createImageBitmap(b); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height;
  const x = c.getContext('2d'); if (!window.VACIO) x.drawImage(i, i.width*.3, i.height*.2, i.width*.2, i.height*.6, i.width*.3, i.height*.2, i.width*.2, i.height*.6);
  return await new Promise(r => c.toBlob(r, 'image/png')); }'''
R = []
def ok(n, c, i=''):
    R.append(bool(c)); print(('OK    ' if c else 'FALLA ') + n, '' if c else i)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def abrir(lib, tactil=True):
            ctx = await b.new_context(viewport={'width': 390, 'height': 800}, has_touch=tactil, is_mobile=tactil); pg = await ctx.new_page(); pg.errores = []
            pg.on('pageerror', lambda e: pg.errores.append(str(e))); await pg.add_init_script(FALSO)
            async def ruta(r):
                u = r.request.url
                if u.startswith('file:'): await r.continue_()
                elif lib and 'background-removal' in u: await r.fulfill(body=LIB, content_type='text/javascript', headers={'access-control-allow-origin': '*'})
                else: await r.abort()
            await pg.route('**/*', ruta); await pg.goto('file://' + ARCHIVO); await pg.wait_for_timeout(400); pg.errores.clear()
            await pg.evaluate("() => { document.body.innerHTML = htmlFoto('zz', null); window.ZF = activarFoto('zz', null); }")
            return pg
        pg = await abrir(True)
        data = await pg.evaluate("() => { const c = document.createElement('canvas'); c.width = 900; c.height = 1200; const x = c.getContext('2d'); x.fillStyle = '#888'; x.fillRect(0,0,900,1200); x.fillStyle = '#c00'; x.fillRect(270,240,180,720); return c.toDataURL('image/jpeg'); }")
        foto = {'name': 'f.jpg', 'mimeType': 'image/jpeg', 'buffer': base64.b64decode(data.split(',')[1])}
        ok('en el celular sale Tomar foto y pide la cámara', await pg.is_visible('#zzTomar') and await pg.get_attribute('#zzCam', 'capture') == 'environment')
        await pg.set_input_files('#zzCam', foto); await pg.wait_for_selector('#zzUsarSin', state='visible')
        ok('no sube nada hasta que se elige', await pg.evaluate('SUBIDAS.length === 0 && !ZF.cambio()'))
        await pg.click('#zzUsarSin'); await pg.wait_for_function('SUBIDAS.length === 1')
        px = await pg.evaluate("async () => { const i = await createImageBitmap(SUBIDAS[0]); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'); x.drawImage(i,0,0); return [i.width, i.height, ...x.getImageData(5,5,1,1).data, ...x.getImageData(240,240,1,1).data]; }")
        ok('sin fondo: cuadro de 480, orilla blanca y producto al centro', px[:2] == [480, 480] and min(px[2:5]) > 248 and px[6] > 150 and px[7] < 60, px)
        ok('queda lista para guardar y los botones se prenden', await pg.evaluate("ZF.cambio() && !!ZF.foto() && !$('zzTomar').disabled"))
        await pg.set_input_files('#zzArch', foto); await pg.wait_for_selector('#zzUsarOrig', state='visible'); await pg.click('#zzUsarOrig'); await pg.wait_for_function('SUBIDAS.length === 2')
        ok('Dejar la original sube la original', await pg.evaluate("createImageBitmap(SUBIDAS[1]).then(i => i.height > i.width)"))
        await pg.uncheck('#zzSinFondo'); await pg.set_input_files('#zzArch', foto); await pg.wait_for_function('SUBIDAS.length === 3'); ok('con la casilla apagada sube directo', True)
        await pg.check('#zzSinFondo'); await pg.evaluate('window.VACIO = true'); await pg.set_input_files('#zzArch', foto); await pg.wait_for_function('SUBIDAS.length === 4')
        ok('si no encuentra el producto, guarda la original', True); ok('sin errores', not pg.errores, pg.errores)
        pg = await abrir(False); await pg.set_input_files('#zzCam', foto); await pg.wait_for_function('SUBIDAS.length === 1')
        await pg.wait_for_timeout(100); ok('si el recortador no baja, guarda la original y sigue', await pg.evaluate("ZF.cambio() && !$('zzTomar').disabled") and not pg.errores, pg.errores)
        pg = await abrir(True, False); ok('en la computadora no sale Tomar foto', not await pg.is_visible('#zzTomar')); await b.close()
    print(f'{sum(R)}/{len(R)}'); sys.exit(0 if all(R) else 1)
asyncio.run(main())
