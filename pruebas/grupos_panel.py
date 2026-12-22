"""Pruebas del PANEL con grupos de sabores (paso 86, 1.18.0): el panel de verdad contra las funciones de la nube en el Postgres local 't'.
Uso: python3 pruebas/grupos_panel.py    (misma base que grupos_sabores.py; todo se deshace al final)"""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
t = open(os.path.join(AQUI, 'grupos_sabores.py'), encoding='utf-8').read(); exec(compile(t[:t.index('async def main')], 'grupos_sabores.py', 'exec'))
SB = r'''window.supabase = { createClient: () => {
  const quiz = async (k, a) => JSON.parse(await window.py(k, JSON.stringify(a || {})));
  const tabla = n => { const f = { eq: [] }; const o = { select: c => { f.c = c; return o; }, eq: (c, v) => { f.eq.push([c, v]); return o; }, order: () => o, then: (a, b) => quiz('tabla', { n, ...f }).then(a, b) };
    return new Proxy(o, { get: (x, k) => k in x ? x[k] : () => x }); };
  const canal = new Proxy(function(){}, { get: (t, k) => k === 'then' ? undefined : canal, apply: () => canal });
  return { auth: { getSession: async () => ({ data: { session: null } }), onAuthStateChange: () => ({ data: {} }), signOut: async () => ({}) }, rpc: (n, a) => quiz('rpc', { n, a }), from: tabla,
    storage: { from: () => ({ getPublicUrl: () => ({ data: {} }) }) }, channel: () => canal }; } };'''
async def py(k, a):
    a = json.loads(a); cur.execute('savepoint x')
    try:
        if k == 'tabla':
            cond = ' and '.join([f"{c} = {'true' if v is True else repr(v)}" for c, v in a['eq']]) or 'true'
            return json.dumps(dict(data=filas(f"select {a.get('c') or '*'} from {a['n']} where {cond}"), error=None), default=lambda o: float(o) if hasattr(o, 'as_tuple') else str(o))
        args = {n: ('{' + ','.join(v) + '}' if isinstance(v, list) and all(isinstance(i, str) for i in v) else json.dumps(v) if isinstance(v, (list, dict)) else v) for n, v in (a.get('a') or {}).items()}
        cur.execute(f"select {a['n']}(" + ', '.join(f'{n} => %s' for n in args) + ')', list(args.values()))
        r = cur.fetchone()[0]; cur.execute('release savepoint x'); LL.append(a['n']); return json.dumps(dict(data=r, error=None), default=str)
    except Exception as e:
        cur.execute('rollback to x'); FA.append((a.get('n'), str(e)[:200])); return json.dumps(dict(data=None, error=dict(message=str(e), code='X')))
LL, FA = [], []
async def main():
    D = sembrar(); P = D['P']; soy(DUENO)
    for k in ('CHAMOY', 'MANGO', 'PIÑA'): q("select guardar_promo(null, %s, null, 2, 48, '{}', now() - interval '3 days', now() + interval '90 days')", P[k])
    async with (__import__('playwright.async_api').async_api.async_playwright()) as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        for nom, w, h in (('pc', 1280, 900), ('cel', 390, 844)):
            cur.execute('savepoint vuelta'); FA.clear()
            pg = await b.new_page(viewport=dict(width=w, height=h)); errs = []; dlg = []
            async def dialogo(d): dlg.append(d.message); await d.accept()
            pg.on('dialog', dialogo)
            await pg.expose_function('py', py); await pg.add_init_script(SB); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            await pg.goto('file://' + os.path.join(AQUI, '..', 'caja', 'panel.html')); await pg.wait_for_timeout(300); pg.on('pageerror', lambda e: errs.append(str(e)))
            esp = lambda ms=350: pg.wait_for_timeout(ms)
            await pg.evaluate("document.querySelectorAll('.pantalla,#pLogin,#login').forEach(x => x.classList.add('oculto')); const c = $('contenido'); for (let e = c; e && e !== document.body; e = e.parentElement) { e.classList.remove('oculto'); if (e.classList.contains('pantalla')) e.classList.add('activa'); if (getComputedStyle(e).display === 'none') e.style.display = 'block'; } vistaPromociones()")
            await esp(700)
            # Crear grupo
            await pg.click('#gsNuevo'); await pg.fill('#gsNombre', 'vicky sabores'); await pg.fill('#gsBuscar', 'vicky'); await esp(100)
            ok(nom + ' ofrece agregar todos los que salen', 'Agregar los 4' in await pg.inner_text('#gsTodos')); await pg.click('#gsTodos'); await pg.screenshot(path=f'/tmp/gp_{nom}_grupo.png')
            await pg.click('#gsGuardar'); await esp(); ok(nom + ' grupo guardado', 'VICKY SABORES guardado' in await pg.inner_text('#gsMsg'), await pg.inner_text('#gsCaja'))
            # Promoción del grupo
            await pg.fill('#prBuscar', 'grupo vicky'); await esp(100); await pg.press('#prBuscar', 'Enter'); await pg.fill('#prCantidad', '2'); await pg.fill('#prPrecio', '48'); await pg.fill('#prNombre', '2 VICKY')
            await pg.fill('#prFin', '2027-12-31T23:59'); await esp(100); r = await pg.inner_text('#prResumen'); ok(nom + ' resumen con el costo del sabor más caro', '42.80' in r and '5.20' in r, r)
            await pg.screenshot(path=f'/tmp/gp_{nom}_promo.png'); await pg.click('#prGuardar'); await esp(500)
            ok(nom + ' pregunta antes de sustituir las de cada sabor', dlg and 'VICKY MANGO (2 por $48.00)' in dlg[0], dlg)
            li = await pg.inner_text('#prLista'); ok(nom + ' en la lista sale UNA promoción', await pg.locator('#prLista tr:not(.oculto)').count() == 1 and '4 sabores' in li, li)
            ok(nom + ' en la nube quedó en los 4 sabores', q("select count(*) from promociones where activa and promo_grupo is not null") == 4)
            await pg.screenshot(path=f'/tmp/gp_{nom}_lista.png', full_page=True)
            await pg.click('#prLista [data-edit]'); await esp(100); await pg.fill('#prPrecio', '49'); await pg.click('#prGuardar'); await esp(500)
            ok(nom + ' editar cambia todos', q("select count(*) from promociones where activa and precio = 49") == 4, await pg.inner_text('#prMsg'))
            await pg.click('#prLista [data-off]'); await esp(500); ok(nom + ' desactivar apaga todos', q("select count(*) from promociones where activa") == 0)
            await pg.click('#prFiltros [data-f=todas]'); await pg.locator('#prLista tr', has_text='GRUPO').locator('[data-on]').click(); await esp(500); ok(nom + ' activar prende todos', q("select count(*) from promociones where activa") == 4, await pg.inner_text('#prLsMsg'))
            # Kit
            await pg.click('#gsNuevo'); await pg.fill('#gsNombre', 'electrolit'); await pg.fill('#gsBuscar', 'electrolit'); await esp(100); await pg.click('#gsTodos'); await pg.click('#gsGuardar'); await esp()
            await pg.evaluate('vistaKits()'); await esp(600); await pg.click('#kiNuevo'); await pg.fill('#kf_codigo', 'PACKSUERO'); await pg.fill('#kf_nombre', '12 modelo + suero')
            await pg.fill('#kfBuscar', 'MODELO ESPECIAL BOTE'); await pg.click('#kfAgregar'); await pg.fill('#kfComps input', '12'); await pg.fill('#kf_precio', '265'); await pg.select_option('#kf_grupo', index=1); await esp(100)
            r = await pg.inner_text('#kfGanancia'); ok(nom + ' ganancia del kit $15.81', '15.81' in r and '249.19' in r, r); await pg.screenshot(path=f'/tmp/gp_{nom}_kit.png')
            await pg.click('#kfGuardar'); await esp(800); c = await pg.inner_text('#contenido')
            ok(nom + ' se ve un solo kit y dice el sabor a elegir', '1 a elegir: ELECTROLIT' in c and c.count('12 MODELO + SUERO') <= 2 and '(ELECTROLIT' not in c and 'costo guardado distinto' not in c, c[:900])
            ok(nom + ' en la nube hay uno por sabor', q("select count(*) from productos where kit_padre is not null and activo") == 2)
            await pg.locator('#contenido tr[data-id]', has_text='12 MODELO').click(); await pg.fill('#kf_precio', '270'); await pg.click('#kfGuardar'); await esp(800)
            ok(nom + ' cambiar el precio cambia cada sabor', q("select count(*) from productos where kit_padre is not null and precio_venta = 270") == 2)
            ok(nom + ' sin errores ni se sale a lo ancho', not errs and not [x for x in FA if 'grupo' in str(x[0]) or 'promo' in str(x[0])] and not await pg.evaluate("document.documentElement.scrollWidth > innerWidth"), (errs, FA)); await pg.close(); cur.execute('rollback to vuelta')
        await b.close()
    con.rollback(); print(f'{hechas - mal}/{hechas}'); sys.exit(bool(mal))
asyncio.run(main())
