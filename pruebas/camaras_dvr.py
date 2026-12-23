"""Cámaras (DVR) desde el panel (paso 85 + caja 1.18.0). Panel y caja en Chrome; las funciones del paso 85 corren de verdad
en un Postgres local (base 't', puerto 5544, con el paso 85 instalado). El programa de Windows y el DVR se simulan.
python3 pruebas/camaras_dvr.py   → fotos en /tmp/dv_*.png"""
import asyncio, json, os, re, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
base = open(os.path.join(AQUI, 'situaciones_dificiles.py'), encoding='utf-8').read()
exec(compile(base[:base.rindex('asyncio.run(main())')], 'situaciones_dificiles.py', 'exec'))
src = open(os.path.join(AQUI, 'paquete_a.py'), encoding='utf-8').read()
FALSO = re.search(r"FALSO_SUPABASE = '''(.*?)'''", src, re.S).group(1)
NUBE_P = re.search(r"NUBE = r'''(.*?)'''", src, re.S).group(1)
def sql(q):
    r = subprocess.run(['psql', '-h', '/tmp', '-p', '5544', '-U', 'postgres', '-d', 't', '-At', '-v', 'ON_ERROR_STOP=1', '-c', q], capture_output=True, text=True)
    if r.returncode: raise Exception(r.stderr)
    return r.stdout.strip()
ID = {'dueno': sql("select auth_user_id from empleados where rol='dueno'"), 1: sql('select auth_user_id from cajas where id=1'), 3: sql('select auth_user_id from cajas where id=3')}
q = lambda v: "'" + str(v).replace("'", "''") + "'"
LLAM = []
def nube(quien, n, a):
    LLAM.append((quien, n, a))
    args = ', '.join(f'{k} => {q(json.dumps(v)) + "::jsonb" if isinstance(v, dict) else str(v) + "::smallint"}' for k, v in a.items())
    s = sql(f"""select set_config('request.jwt.claims', {q(json.dumps({'sub': ID[quien]}))}, false); select {n}({args});""")
    return json.loads(s.split('\n', 1)[1])
res = []
def ok(n, c, i=''): res.append(bool(c)); print(('OK    ' if c else 'FALLA ') + n + ('' if c else ' -> ' + str(i)[:700]), flush=True)

PROGRAMA = r'''(caja) => {
  folioCaja = () => ({ caja_id: caja }); S.estado.tienda_id = caja === 1 ? 1 : 2;
  const D = window.DVR = { cfg: {}, aplicadas: 0, falla: null, fotos: 0 };
  window.cajaApp = { dvrFoto() {}, dvrPendientes: async () => [], dvrLeer: async () => null, dvrSubida: async () => true,
    dvrEstado: async () => { const n = D.cfg.nube || {}, k = D.cfg.cam; return { caja_id: n.caja_id || 0, version: n.version || 0, prueba: n.prueba || 0, resultado: n.resultado || null,
      local: k ? { ip: k.ip, puerto: k.puerto, canal: k.canal, usuario: k.usuario, apagada: !!k.apagada } : null, ultima: null }; },
    dvrAplicar: async (d, v, c) => { D.aplicadas++; const a = D.cfg.cam || {}; D.cfg.cam = { ...d, clave: d.clave ?? a.clave, apagada: d.encendida === false }; const n = D.cfg.nube || {};
      D.cfg.nube = { ...(n.caja_id === c ? n : {}), caja_id: c, version: v }; return true; },
    dvrProbar: async n => { D.fotos++; const r = { prueba: n, ok: !D.falla, error: D.falla, cuando: new Date().toISOString() }; D.cfg.nube = { ...D.cfg.nube, prueba: n, resultado: r }; return r; } };
  const antes = window.__nube; window.__nube = async (n, a) => n === 'camara_caja_sync' ? (window.SIN85 ? { data: null, error: { code: 'PGRST202', message: 'x' } } : { data: await window.nubePy(caja, n, a), error: null }) : antes(n, a);
}'''
async def main():
    sql("truncate camaras_caja; delete from bitacora; delete from fotos_caja; delete from vault.secrets")
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def caja(n):
            ctx, pg = await nueva_pagina(b)
            await pg.expose_function('nubePy', lambda c, f, a: nube(c, f, a))
            await pg.evaluate(PREPARAR, True); await pg.evaluate(PROGRAMA, n); return pg
        async def panel(vp):
            pg = await b.new_page(viewport=vp); pg.errores = []; pg.on('pageerror', lambda e: pg.errores.append(str(e)))
            await pg.add_init_script(FALSO); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            await pg.expose_function('nubePy', lambda f, a: nube('dueno', f, a))
            await pg.goto('file://' + os.path.join(AQUI, '..', 'caja', 'panel.html')); await pg.wait_for_timeout(400); await pg.evaluate(NUBE_P)
            await pg.evaluate("""() => { const r0 = rpc, P = ['camaras_config','guardar_camara_caja','probar_camara_caja'];
              rpc = async (n, a = {}) => !P.includes(n) ? r0(n, a) : window.SIN85 ? { ok: false, motivo: 'error_sistema', texto: 'Error del sistema en "camaras_config": Could not find the function public.camaras_config' } : nubePy(n, a);
              sb.storage.from = () => ({ createSignedUrl: async r => ({ data: { signedUrl: 'data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%22420%22 height=%22120%22><rect width=%22420%22 height=%22120%22 fill=%22gray%22/></svg>' } }) }); }""")
            await pg.evaluate("S.vista = 'dvr'; vistaDvr()"); await pg.wait_for_timeout(500); return pg
        sj, pio = await caja(1), await caja(3)
        pc = await panel({'width': 1366, 'height': 900})
        t = lambda pg=pc: pg.inner_text('#contenido')
        card = lambda n, s: f'[data-dv="{n}"] {s}'
        async def refr(): await pc.evaluate('dvRefrescar()'); await pc.wait_for_timeout(300)
        c = await t(); ok('Panel: una tarjeta por caja activa e instrucciones', c.count('IP del DVR') >= 2 and await pc.locator('[data-dv]').count() == 2 and 'Control manual' in c.replace('\n', ' ') or 'Un usuario solo para la caja' in c, c)
        ok('Caja vieja: dice qué versión necesita', 'necesita la 1.18.0' in c, c)
        # Pioneros ya la tenía en su computadora
        await pio.evaluate("DVR.cfg.cam = { ip: '192.168.1.207', puerto: 80, canal: 3, usuario: 'caja', clave: 'suya' }"); await pio.evaluate('sincronizarCamara()')
        await sj.evaluate('sincronizarCamara()')
        await pc.evaluate('vistaDvr()'); await pc.wait_for_timeout(500)
        ok('Pioneros: reconoce y pone los datos que ya tenía', 'ya tiene su cámara' in await pc.inner_text('[data-dv="3"]') and await pc.input_value(card(3, '[data-k=ip]')) == '192.168.1.207' and await pc.input_value(card(3, '[data-k=canal]')) == '3')
        ok('San José: dice que no toma fotos', 'Sin configurar' in await pc.inner_text('[data-dv="1"]'))
        ok('Sin datos no se cambia nada en la caja', await pio.evaluate('DVR.aplicadas') == 0 and await sj.evaluate('DVR.aplicadas') == 0)
        # Errores al escribir
        async def llenar(n, **k):
            for a, v in k.items(): await (pc.select_option if a == 'encendida' else pc.fill)(card(n, f'[data-k={a}]'), v)
            await pc.click(card(n, '[data-guardar]')); await pc.wait_for_timeout(400); return await pc.inner_text(card(n, '[data-msg]'))
        m = await llenar(1, ip='192.168.1', canal='1', usuario='caja', clave='x'); ok('IP incompleta', '4 números' in m, m)
        m = await llenar(1, ip='192.168.1.50', puerto='37777'); ok('Puerto de DMSS: lo explica', 'DMSS' in m, m)
        m = await llenar(1, puerto='80', clave=''); ok('Falta la contraseña', 'contraseña' in m, m)
        ok('Nada llegó a guardarse', sql('select count(*) from camaras_caja where configurada') == '0')
        # Guardar con la clave mala, luego buena
        await sj.evaluate("DVR.falla = 'usuario o contraseña del DVR incorrectos'")
        m = await llenar(1, clave='Mala#1'); ok('Guarda', 'Guardado' in m and await pc.input_value(card(1, '[data-k=clave]')) == '', m)
        ok('Panel: esperando a la caja', 'Esperando a la caja' in await pc.inner_text('[data-dv="1"]'))
        await sj.evaluate('sincronizarCamara()')
        ok('La caja baja los datos con contraseña y prueba', await sj.evaluate("DVR.cfg.cam.clave === 'Mala#1' && DVR.cfg.cam.ip === '192.168.1.50' && DVR.fotos === 1"))
        await pc.fill(card(1, '[data-k=clave]'), 'aMedias'); await refr(); c = await pc.inner_text('[data-dv="1"]')
        ok('Panel: dice que falló y qué revisar, sin borrar lo que se escribe', 'La foto de prueba falló' in c and 'mayúsculas' in c and await pc.input_value(card(1, '[data-k=clave]')) == 'aMedias', c)
        await sj.evaluate('DVR.falla = null'); await llenar(1, clave='Buena#2'); await sj.evaluate('sincronizarCamara()')
        sql("insert into fotos_caja(caja_id,tipo,referencia,ruta,tomada_en,tienda_id) values(1,'otro','prueba 2','1/2026-12-22/1766430000000-aaaaaaaa.jpg',now(),1)"); await refr()
        ok('Panel: funciona y enseña la foto', 'Funciona' in await pc.inner_text('[data-dv="1"]') and await pc.locator('[data-dv="1"] [data-foto] img').count() == 1, await pc.inner_text('[data-dv="1"]'))
        await sj.evaluate('sincronizarCamara()'); ok('Sin cambios: ni aplica ni toma otra foto', await sj.evaluate('DVR.aplicadas') == 2 and await sj.evaluate('DVR.fotos') == 2)
        m = await llenar(3, clave=''); await pio.evaluate('sincronizarCamara()')
        ok('Pioneros sin escribir contraseña: conserva la suya', await pio.evaluate("DVR.cfg.cam.clave") == 'suya' and await pio.evaluate('DVR.fotos') == 1, m)
        await pc.click(card(3, '[data-probar]')); await pc.wait_for_timeout(300); await pio.evaluate('sincronizarCamara()'); ok('Botón "Tomar foto de prueba"', await pio.evaluate('DVR.fotos') == 2)
        await llenar(1, encendida='false'); await sj.evaluate('sincronizarCamara()'); await refr()
        ok('Apagar: la caja la apaga, sin foto de prueba', await sj.evaluate('DVR.cfg.cam.apagada && DVR.fotos === 2') and 'apagadas' in await pc.inner_text('[data-dv="1"]'))
        await llenar(1, encendida='true'); await sj.evaluate('sincronizarCamara()'); ok('Prender otra vez conserva la contraseña', await sj.evaluate("!DVR.cfg.cam.apagada && DVR.cfg.cam.clave === 'Buena#2'"))
        await sj.evaluate("DVR.cfg.cam.ip = '192.168.1.99'"); await sj.evaluate('sincronizarCamara()'); await refr(); ok('Avisa si la cambiaron en la computadora', 'Ctrl+Shift+C' in await pc.inner_text('[data-dv="1"]'))
        m = await llenar(1); await sj.evaluate('sincronizarCamara()'); ok('Guardar vuelve a poner los del panel', await sj.evaluate("DVR.cfg.cam.ip === '192.168.1.50' && DVR.cfg.cam.clave === 'Buena#2'"), m)
        ok('La contraseña no regresa al panel ni a la bitácora', not re.search(r'Buena#2|Mala#1', await pc.content() + sql('select coalesce(string_agg(detalle::text,\'\'),\'\') from bitacora')))
        # No estorba al cobro
        n = len(LLAM); await sj.evaluate("localStorage.setItem('caja-cola', JSON.stringify([{id:'x',tipo:'venta',datos:{}}]))"); await sj.evaluate('sincronizarCamara()'); await sj.evaluate("localStorage.setItem('caja-cola','[]'); S.cobrando = true"); await sj.evaluate('sincronizarCamara()')
        await sj.evaluate('S.cobrando = false; RED.sin = true'); await sj.evaluate('sincronizarCamara()'); await sj.evaluate('RED.sin = false')
        ok('Con ventas por subir, cobrando o sin internet: no pregunta', len(LLAM) == n, LLAM[n:])
        await sj.evaluate('window.SIN85 = true'); await sj.evaluate('sincronizarCamara()'); await sj.evaluate('window.SIN85 = false'); await sj.evaluate('sincronizarCamara()')
        ok('Nube sin el paso 85: deja de preguntar y sigue igual', len(LLAM) == n and await sj.evaluate('camaraSinPaso'))
        await pio.evaluate("window.cajaApp.dvrEstado = async () => { throw new Error('roto') }; 1"); await pio.evaluate('sincronizarCamara()'); ok('Programa roto: no truena', not pio.errores, pio.errores)
        await pc.evaluate('vistaDvr()'); await pc.wait_for_timeout(500); await pc.screenshot(path='/tmp/dv_pc.png', full_page=True)
        cel = await panel({'width': 390, 'height': 844}); await cel.screenshot(path='/tmp/dv_cel.png', full_page=True)
        ok('Celular: nada se sale de lado', await cel.evaluate('document.documentElement.scrollWidth <= 390 && document.body.scrollWidth <= 390'))
        await cel.evaluate("document.documentElement.classList.add('oscuro')"); await cel.screenshot(path='/tmp/dv_osc.png')
        await cel.evaluate("window.SIN85 = true; vistaDvr()"); await cel.wait_for_timeout(300); ok('Panel sin el paso 85: lo dice', 'paso 85' in await t(cel), await t(cel))
        ok('Sin errores de JavaScript', not (pc.errores + cel.errores + sj.errores + pio.errores), pc.errores + cel.errores + sj.errores + pio.errores)
        await b.close()
    print(f'\n{sum(res)}/{len(res)} bien'); sys.exit(0 if all(res) else 1)
asyncio.run(main())
