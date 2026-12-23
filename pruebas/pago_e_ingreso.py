"""1.18.0 (paso 84): pago a proveedor solo con monto, mercancía por ingresar y dejar un ingreso a medias para cobrar.
La CAJA y el PANEL de verdad contra las funciones de la nube en un Postgres local 't' (estructura de Supabase + paso 84). Nunca en la base real.
Todo pasa en una transacción que se deshace.  Uso: python3 pruebas/pago_e_ingreso.py    Variables: BASE, CHROME"""
import asyncio, json, os, sys, uuid
import psycopg2
from playwright.async_api import async_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
FALSO = open(os.path.join(AQUI, 'situaciones_dificiles.py'), encoding='utf-8').read().split("FALSO_SUPABASE = r'''")[1].split("'''")[0]
CHROME = os.environ.get('CHROME', '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
con = psycopg2.connect(os.environ.get('BASE', 'postgresql://postgres:x@127.0.0.1/t')); cur = con.cursor()
mal = hechas = 0
def ok(n, c, i=''):
    global mal, hechas
    hechas += 1; mal += not c; print('✔' if c else '✘', n, '' if c else str(i)[:500])
def q(s, *a): cur.execute(s, a); r = cur.fetchone(); return r[0] if r else None
def soy(u): cur.execute("select set_config('prueba.uid', %s, false)", (u,))
DUENO, CAJA, CAJA2, ENC = (str(uuid.uuid4()) for _ in range(4))
RED = {'modo': 'ok', 'ultimo': []}
TIPOS = {}
def llamar(n, a):
    if n not in TIPOS:
        cur.execute("select proargnames, array(select format_type(t, null) from unnest(proargtypes) t) from pg_proc where proname = %s and pronamespace = 'public'::regnamespace order by pronargs desc limit 1", (n,)); r = cur.fetchone()
        TIPOS[n] = r and dict(zip(r[0] or [], r[1]))
    if TIPOS[n] is None: return {'data': None, 'error': {'code': 'PGRST202', 'message': 'no existe'}}
    ks = list(a or {}); t = TIPOS[n]
    if any(k not in t for k in ks): return {'data': None, 'error': {'code': 'PGRST202', 'message': f'args {ks}'}}
    v = [json.dumps(a[k]) if t[k] in ('json', 'jsonb') and a[k] is not None else a[k] for k in ks]
    cur.execute('savepoint r')
    try:
        cur.execute(f"select to_jsonb({n}({', '.join(f'{k} => %s::{t[k]}' for k in ks)}))", v); d = cur.fetchone()[0]; cur.execute('release savepoint r')
        return {'data': json.loads(json.dumps(d, default=str)), 'error': None}
    except psycopg2.Error as e:
        cur.execute('rollback to savepoint r'); print('   !! ', n, str(e).split('\n')[0]); return {'data': None, 'error': {'code': e.pgcode or 'x', 'message': str(e)}}
ESCRIBEN = {'caja_subir', 'ingresar_compra', 'registrar_recepcion', 'pago_proveedor_rapido'}
def nube(n, a):
    RED['ultimo'].append(n)
    if RED['modo'] == 'caida': return {'data': None, 'error': {'code': '', 'message': 'TypeError: Failed to fetch'}}
    if RED['modo'] == 'sin84' and (n in ('compras_por_ingresar', 'pago_proveedor_rapido', 'ingresar_compra')): return {'data': None, 'error': {'code': 'PGRST202', 'message': 'no existe'}}
    try: r = llamar(n, a)
    except Exception as e: print('   !! python', n, repr(e)[:300]); raise
    return {'data': None, 'error': {'code': '', 'message': 'TypeError: Failed to fetch'}} if RED['modo'] == 'perdida' and n in ESCRIBEN else r
def sembrar():
    cur.execute('alter table empleados drop constraint if exists empleados_auth_user_id_fkey; alter table cajas drop constraint if exists cajas_auth_user_id_fkey')   # solo aquí, y se deshace
    cur.execute("insert into tiendas (id, nombre, municipio) values (1, 'San José', 'Tenabo'), (2, 'Pioneros', 'Hecelchakán'); insert into configuracion (tienda_id, limite_retiro_seguridad) values (1, 90000000), (2, 90000000)")
    nip = "extensions.crypt('1234', extensions.gen_salt('bf', 4))"
    e = {k: str(q(f"insert into empleados (nombre, rol, auth_user_id, tienda_id, nip_hash) values (%s, %s, %s, %s, {nip}) returning id", n, r, u, t)) for k, n, r, u, t in
         (('due', 'José Manuel', 'dueno', DUENO, None), ('enc', 'Joel', 'encargado', ENC, None), ('caj', 'Luis', 'cajero', None, 1))}
    c1 = q("insert into cajas (tienda_id, nombre, numero, auth_user_id) values (1, 'Caja 1', 1, %s) returning id", CAJA)
    c2 = q("insert into cajas (tienda_id, nombre, numero, auth_user_id) values (2, 'Caja 1', 1, %s) returning id", CAJA2)
    e['turno'] = str(q("insert into turnos (caja_id, empleado_id, fondo_inicial) values (%s, %s, 5000) returning id", c1, e['caj'])); e['turno2'] = str(q("insert into turnos (caja_id, empleado_id, fondo_inicial) values (%s, %s, 5000) returning id", c2, e['caj']))
    cur.execute("insert into clientes (nombre) values ('Público en general')")
    cur.execute("insert into existencias (tienda_id, producto_id, cantidad) select t, id, 0 from productos, (values (1), (2)) x(t) on conflict do nothing")
    return e
ex = lambda p, t=1: q("select cantidad from existencias where tienda_id = %s and producto_id = %s", t, p)
PREP = r'''async (d) => { window.salirAEmpleados = () => {}; window.confirm = t => { (window.PREG = window.PREG || []).push(t); return window.SI !== false; }; window.alert = () => {};
  window.SALIDAS = window.SALIDAS || []; window.imprimirSalida = (t, x) => SALIDAS.push([t, JSON.stringify(x)]); window.imprimirVenta = () => {}; window.imprimirCajon = () => {}; window.turnoEnCola = () => false;
  sb.from = () => { const r = { data: d.provs.map(n => ({ nombre: n, activo: true })), error: null }; const o = { select: () => o, eq: () => o, order: () => o, then: (f, g) => Promise.resolve(r).then(f, g) }; return o; };
  RED.sin = RED.sin22 = RED.sinSesion = false; S.estado = (await sb.rpc('estado_caja')).data; S.yo = { id: d.caj, nombre: 'Luis', rol: 'cajero' };
  S.empleados = [{ id: d.enc, nombre: 'Joel', rol: 'encargado' }, { id: d.due, nombre: 'José Manuel', rol: 'dueno' }, S.yo];
  aplicarDatos(S.empleados, d.prods, [], [], [], [{}], [{}]); S.cliente = null; mostrar('pVenta'); limpiarVenta(); await pantallaVenta(); return true; }'''
async def main():
    D = sembrar(); soy(CAJA)
    cur.execute("select id::text, codigo_barras, nombre, tipo_producto, precio_venta::float8, piezas_por_caja, envase, categoria from productos where activo"); cs = [c[0] for c in cur.description]; prods = [dict(zip(cs, r)) for r in cur.fetchall()]
    D['prods'] = prods; cur.execute("select nombre from proveedores where activo and not coalesce(es_otro, false) order by 1"); D['provs'] = [r[0] for r in cur.fetchall()]
    norm = [p for p in prods if p['tipo_producto'] == 'normal' and (p['categoria'] or '').upper() != 'SABRITAS' and p['codigo_barras'].isdigit()]; A, B, C3 = norm[0], norm[5], norm[9]
    sab = [p for p in prods if p['tipo_producto'] == 'normal' and (p['categoria'] or '').upper() == 'SABRITAS' and p['codigo_barras'].isdigit()][:2]
    prov = next(p for p in D['provs'] if 'SABRI' not in p and 'MODELO' not in p); psab = next(p for p in D['provs'] if 'SABRI' in p)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME); pg = await b.new_page(viewport=dict(width=1280, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        if os.environ.get('VER'): pg.on('console', lambda m: print('   js:', m.text[:300]))
        await pg.expose_function('pyNube', nube); await pg.add_init_script(FALSO + ";window.__nube = (n, a) => pyNube(n, JSON.parse(JSON.stringify(a || {})));")
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        async def abrir(): await pg.goto('file://' + os.path.join(AQUI, '..', 'caja', 'index.html')); await pg.wait_for_timeout(300); errs.clear(); await pg.evaluate(PREP, D); await pg.wait_for_timeout(300)
        esp = lambda ms=350: pg.wait_for_timeout(ms)
        vis = lambda s: pg.is_visible(s); txt = lambda s='#modal': pg.inner_text(s)
        async def pagar(pr, monto, ticket='', quien='enc', conto=True, aut=True):
            await pg.keyboard.press('F10'); await esp(80); await pg.keyboard.press('3'); await esp(250)
            await pg.select_option('#prProv', pr); await pg.fill('#prMonto', str(monto)); await pg.fill('#prTicket', ticket)
            if conto: await pg.check('#prConto')
            if aut: await pg.select_option('#praQuien', D[quien]); await pg.fill('#praNip', '1234')
            await pg.click('#prOk'); await esp()
        async def escanear(caja, cod): await pg.fill(caja, cod); await pg.press(caja, 'Enter'); await esp(60)
        async def ren(i, **k):
            for c, v in k.items(): await pg.fill(f'#ipFilas tr[data-i="{i}"] [data-k="{c}"]', str(v))
        async def vender(prod):
            await pg.evaluate("$('scan').focus()"); await pg.keyboard.type(prod['codigo_barras']); await pg.keyboard.press('Enter'); await esp(80)
            n = await pg.evaluate("S.lineas.length"); await pg.evaluate("S.lineas = []; limpiarVenta()"); return n == 1
        n_nube = lambda: q("select count(*) from compras_proveedor")
        await abrir()
        # ---- Alt+E sin nada pendiente = como siempre
        await pg.keyboard.press('Alt+e'); await esp(); ok('Sin nada pendiente, Alt+E abre Recibir mercancía como siempre', 'Recibir mercancía' in await txt() and await vis('#rmScan')); await pg.keyboard.press('Escape'); await esp(80)
        # ---- Pago
        ef0 = q("select efectivo_turno(%s)", D['turno'])
        await pagar(prov, 300, 'A1', conto=False); ok('No paga si no marcó que ya contó', 'Primero cuenta' in await txt('#prMsg') and n_nube() == 0, await txt())
        await pg.screenshot(path='/tmp/ing_1_pago.png')
        await pg.check('#prConto'); await pg.fill('#praNip', '9999'); await pg.click('#prOk'); await esp(); ok('NIP equivocado no pasa', n_nube() == 0, await txt('#prMsg'))
        await pg.fill('#praNip', '1234'); await pg.click('#prOk'); await esp(); ok('Paga solo con el monto', 'Pago registrado' in await txt() and n_nube() == 1, await txt())
        s = (await pg.evaluate('SALIDAS'))[-1]; ok('El comprobante dice que la mercancía está pendiente', 'PENDIENTE DE INGRESAR' in s[1] and '"Pago número","1"' in s[1], s)
        ok('Baja el efectivo y no toca el inventario', q("select efectivo_turno(%s)", D['turno']) == ef0 - 300 and q("select count(*) from recepciones") == 0)
        await pg.keyboard.press('Enter'); await esp(); ok('Numerito en el botón', await txt('#nIngreso') == '1' and not await vis('#fondoModal'))
        await pagar(prov, 300, 'A2'); ok('Avisa si parece pago repetido', 'Parece que ya se pagó' in await txt('#prMsg') and n_nube() == 1, await txt('#prMsg'))
        await pg.click('#prOk'); await esp(); ok('Si es otro, a la segunda sí paga', n_nube() == 2, await txt()); await pg.click('#prListo')
        await pagar(prov, 2500, 'A3'); ok('Más del límite: solo el propietario', 'solo el propietario' in await txt('#prMsg') and n_nube() == 2, await txt('#prMsg')); await pg.keyboard.press('Escape')
        await pagar(prov, 7501058611111, 'A4'); ok('Un código de barras en el monto no pasa', 'no es posible' in await txt('#prMsg') and n_nube() == 2); await pg.keyboard.press('Escape'); await esp(80)
        # ---- Ingresar y dejar a medias
        await pg.keyboard.press('Alt+e'); await esp(); t = await txt(); ok('Alt+E enseña los pagos por ingresar', 'por ingresar' in t and t.count('$300.00') == 2 and 'ticket A1' in t, t); await pg.screenshot(path='/tmp/ing_2_lista.png')
        await pg.click('[data-pago] >> nth=0'); await esp(); await escanear('#ipScan', A['codigo_barras']); await ren(0, tk=10, costo=20); await pg.press('#ipFilas tr[data-i="0"] [data-k="costo"]', 'Enter')
        await escanear('#ipScan', B['codigo_barras']); await ren(0, tk=10, costo=10); await pg.fill('#ipTotal', '300'); ok('Dice que cuadra', 'Cuadra' in await txt('#ipCuadra'), await txt('#ipCuadra')); await pg.fill('#ipFilas tr[data-i="0"] [data-k="tk"]', '4')
        ok('Dice cuánto falta capturar', 'Faltan $60.00' in await txt('#ipCuadra'), await txt('#ipCuadra')); await pg.screenshot(path='/tmp/ing_3_medias.png')
        await pg.keyboard.press('F5'); await esp(); ok('F5 deja a medias y regresa a la venta', not await vis('#fondoModal') and 'quedó a medias' in await txt('#ultimaVenta') and await pg.evaluate("document.activeElement.id") == 'scan', (await txt('#ultimaVenta'), await vis('#fondoModal'), await pg.evaluate("document.activeElement.outerHTML.slice(0,200)")))
        ok('Puede cobrar al cliente', await vender(C3)); ok('Nada entró al inventario todavía', ex(A['id']) == 0)
        ok('Queda copia en la nube', q("select datos->'lineas'->0->>'tk' from ingresos_borrador") == '4')
        await abrir(); await pg.keyboard.press('Alt+e'); await esp(); ok('Se apaga la computadora y al abrir sigue ahí', 'A medias: 2 productos' in await txt(), await txt())
        await pg.click('[data-pago] >> nth=0'); await esp(); ok('Regresa con todo lo capturado', await pg.input_value('#ipFilas tr[data-i="0"] [data-k="tk"]') == '4' and await pg.input_value('#ipFilas tr[data-i="1"] [data-k="costo"]') == '20' and await pg.input_value('#ipTotal') == '300' and await pg.input_value('#ipTicket') == 'A1')
        await escanear('#ipScan', B['codigo_barras']); ok('Escanear otra vez suma 1', await pg.input_value('#ipFilas tr[data-i="0"] [data-k="tk"]') == '5'); await ren(0, tk=10)
        await pg.click('#ipOk'); await esp(); ok('Cuadra: entra al inventario', 'Recepción' in await txt() and ex(A['id']) == 10 and ex(B['id']) == 10 and q("select count(*) from compras_proveedor where estado_ingreso='conciliado'") == 1, await txt())
        ok('Costo del ticket distinto queda por aprobar, no cambia solo', q("select count(*) from solicitudes_precio where estado = 'pendiente'") == 2 and float(q("select costo from productos where id = %s", A['id'])) != 20)
        await pg.click('#modal button'); await esp(); ok('Ya nomás queda uno y no queda borrador', await txt('#nIngreso') == '1' and q("select count(*) from ingresos_borrador") == 0 and not await pg.evaluate("leerIngresos().length"))
        # ---- Se va el internet al guardar (la nube sí guardó)
        await pg.keyboard.press('Alt+e'); await esp(); await pg.click('[data-pago] >> nth=0'); await esp(); await escanear('#ipScan', A['codigo_barras']); await ren(0, tk=15, costo=20); await pg.fill('#ipTotal', '300')
        RED['modo'] = 'perdida'; await pg.click('#ipOk'); await esp(); ok('Si se corta al guardar, avisa y no se pierde', 'Sin internet' in await txt('#ipMsg') and await pg.evaluate("leerIngresos().length") == 1, await txt('#ipMsg'))
        RED['modo'] = 'ok'; await pg.evaluate("rpc('estado_caja')"); await esp(); await pg.click('#ipOk'); await esp(); ok('Al reintentar no entra dos veces', 'ya estaba ingresado' in await txt() and ex(A['id']) == 25, (await txt(), ex(A['id']))); await pg.click('#modal button'); await esp()
        # ---- Faltante, rotas y producto sin registrar
        await pagar(prov, 100, 'B1'); await pg.click('#prAhora'); await esp(); await escanear('#ipScan', A['codigo_barras']); await ren(0, tk=5, ok=3, costo=20); await pg.fill('#ipTotal', '100'); e0 = ex(A['id'])
        await pg.click('#ipOk'); await esp(); ok('Si faltaron piezas pregunta qué pasó y no guarda', '2 piezas no coinciden' in await txt('#ipDif') and ex(A['id']) == e0, await txt('#ipDif')); await pg.screenshot(path='/tmp/ing_4_dif.png')
        await pg.select_option('#ipMotivo', 'falto_producto'); await pg.click('#ipOk'); await esp(); ok('Con el motivo guarda y entra solo lo que llegó', ex(A['id']) == e0 + 3 and 'con diferencia' in await txt(), await txt()); await pg.click('#modal button'); await esp()
        await pagar(prov, 60, 'B2'); await pg.click('#prAhora'); await esp(); await escanear('#ipScan', '7599999999991'); ok('Código sin registrar: pide el nombre', await vis('#ipnNombre')); await pg.fill('#ipnNombre', 'galleta nueva'); await pg.click('#ipnSi'); await ren(0, tk=6, ro=1, costo=10); await pg.fill('#ipTotal', '60'); await pg.click('#ipOk'); await esp()
        ok('Entra como pendiente de alta y la rota queda por reponer', q("select provisional from productos where codigo_barras = '7599999999991'") and q("select e.cantidad from existencias e join productos p on p.id = e.producto_id where p.codigo_barras = '7599999999991' and tienda_id = 1") == 5 and q("select count(*) from reposiciones") == 1, await txt()); await pg.click('#modal button'); await esp()
        # ---- Sabritas con IEPS
        await pagar(psab, 108, 'S1'); await pg.click('#prAhora'); await esp()
        for s_, c_ in zip(sab, (10, 10)): await escanear('#ipScan', s_['codigo_barras']); await ren(0, tk=5, costo=c_)
        await pg.fill('#ipIeps', '8'); await pg.fill('#ipTotal', '108'); await pg.click('#ipOk'); await esp(); cur.execute("select rr.costo_unitario::float8 from recepcion_renglones rr join recepciones r on r.id = rr.recepcion_id where r.ticket = 'S1'"); v = [r[0] for r in cur.fetchall()]
        ok('IEPS de Sabritas repartido en el costo', v == [10.8, 10.8], (v, await txt())); await pg.click('#modal button'); await esp()
        # ---- Sin internet
        RED['modo'] = 'caida'; n0 = n_nube(); await pg.evaluate("rpc('estado_caja')"); await esp(); await pagar(prov, 77, 'C1'); ok('Sin internet también paga (con NIP revisado aquí)', 'Cuando regrese el internet' in await txt() and n_nube() == n0, await txt()); await pg.click('#prListo'); await esp()
        cx = await pg.evaluate("(() => { S.estado.turno.abierto_en = S.estado.turno.abierto_en; const g = window.datosSI; guardarLS('caja-si-datos', { turno_id: S.estado.turno.id, recibido_en: new Date(Date.now() - 1000).toISOString(), corte: { ok: true, cuenta: { debe_haber: 1000, proveedores: 0 } } }); const r = corteXSinInternet(); return r && r.r.cuenta; })()")
        ok('El Corte X sin internet resta ese pago', cx and cx['proveedores'] == 77 and cx['debe_haber'] == 923, cx)
        RED['modo'] = 'ok'; await pg.evaluate("rpc('estado_caja')"); await esp(200); await pg.evaluate("subirPendientes()"); await esp(500); await pg.evaluate("actualizarPorIngresar()"); await esp()
        ok('Al regresar sube con su folio y aparece por ingresar', n_nube() == n0 + 1 and await txt('#nIngreso') == '1' and q("select folio_pago from compras_proveedor where ticket = 'C1'") > 0)
        RED['modo'] = 'perdida'; n0 = n_nube(); await pagar(prov, 81, 'C2'); RED['modo'] = 'ok'; await pg.evaluate("rpc('estado_caja')"); await esp(200); await pg.evaluate("subirPendientes()"); await esp(500)
        ok('Pago con la respuesta perdida: queda UNO', n_nube() == n0 + 1 and not await pg.evaluate("leerCola().length"), n_nube() - n0); await pg.evaluate("cerrarModal()"); await esp()
        # ---- Recibir pedido (sin pago): a medias
        await pg.evaluate("actualizarPorIngresar()"); await pg.keyboard.press('Alt+e'); await esp(); await pg.click('#miOtra'); await esp(); mod = next(x for x in D['provs'] if 'MODELO' in x); await pg.select_option('#rmProv', mod); await pg.fill('#rmTicket', 'TIRA9')
        con_caja = next(x for x in norm if (x['piezas_por_caja'] or 0) > 1); e0 = ex(con_caja['id'])
        await escanear('#rmScan', con_caja['codigo_barras']); await pg.fill('#rmFilas [data-k="cajas"]', '3'); await pg.fill('#rmFilas [data-k="rotos"]', '2'); await pg.keyboard.press('Escape'); await esp(); ok('Pedido: Esc no pierde lo capturado', 'quedó a medias' in await txt('#ultimaVenta')); ok('Y puede cobrar', await vender(C3))
        await abrir(); await pg.keyboard.press('Alt+e'); await esp(); ok('El pedido sale en la lista', 'Pedido recibido · ' + mod in await txt(), await txt()); await pg.click('[data-rec]'); await esp()
        ok('Regresa igual', await pg.input_value('#rmProv') == mod and await pg.input_value('#rmTicket') == 'TIRA9' and await pg.input_value('#rmFilas [data-k="cajas"]') == '3' and await pg.input_value('#rmFilas [data-k="rotos"]') == '2'); await pg.screenshot(path='/tmp/ing_5_pedido.png')
        nr = q("select count(*) from recepciones"); RED['modo'] = 'perdida'; await pg.click('#rmOk'); await esp(); RED['modo'] = 'ok'; await pg.evaluate("rpc('estado_caja')"); await esp(200); await pg.evaluate("subirPendientes()"); await esp(500)
        ok('Pedido con la respuesta perdida: entra UNA vez', q("select count(*) from recepciones") == nr + 1 and ex(con_caja['id']) == e0 + 3 * con_caja['piezas_por_caja'], (q("select count(*) from recepciones") - nr, ex(con_caja['id']) - e0)); ok('Ya no queda a medias', not await pg.evaluate("leerIngresos().length")); await pg.evaluate("cerrarModal()")
        await pg.evaluate("abrirRecepcion()"); await esp(); await pg.select_option('#rmProv', mod); await escanear('#rmScan', A['codigo_barras']); await pg.fill('#rmFilas [data-k="piezas"]', '4'); await pg.click('#rmOk'); await esp(); ok('Recepción normal con internet, sin la nota de "sin internet"', 'guardada' in await txt() and 'sin internet' not in (q("select coalesce(notas,'') from recepciones order by folio desc limit 1")), await txt()); await pg.click('#modal button'); await esp()
        # ---- Corte: avisa y no traba
        await pg.evaluate("window.PREG = []; window.SI = false; abrirCorte()"); await esp(); pr = await pg.evaluate("PREG"); ok('El corte avisa lo que falta ingresar', len(pr) == 1 and '2 pagos a proveedor' in pr[0] and not await vis('#fondoModal'), pr)
        await pg.evaluate("window.SI = true; abrirCorte()"); await esp(500); ok('Y deja hacerlo', 'Corte de caja' in await txt()); await pg.keyboard.press('Escape'); await esp()
        # ---- Otra tienda no ve ni ingresa
        pid = q("select id::text from compras_proveedor where ticket = 'C1'"); soy(CAJA2)
        ok('La otra tienda no lo ve ni lo puede ingresar', llamar('compras_por_ingresar', dict(p_turno=D['turno2']))['data']['pagos'] == [] and llamar('ingresar_compra', dict(p_compra=pid, p_turno=D['turno2'], p_total_ticket=77, p_ticket='x', p_renglones=[dict(producto_id=A['id'], piezas=1, costo=77)]))['data']['motivo'] == 'sin_permiso'); soy(CAJA)
        ok('Sin número de ticket no se puede', llamar('ingresar_compra', dict(p_compra=q("insert into compras_proveedor (tienda_id, turno_id, total, monto_de_caja, monto_de_caja_fuerte, empleado_id, tipo, folio_pago, estado_ingreso) values (1, %s, 5, 5, 0, %s, 'compra', 999, 'pendiente') returning id::text", D['turno'], D['caj']), p_turno=D['turno'], p_total_ticket=5, p_renglones=[dict(producto_id=A['id'], piezas=1, costo=5)]))['data']['motivo'] == 'falta_ticket'); cur.execute("delete from compras_proveedor where folio_pago = 999")
        # ---- Nube sin el paso 84: como antes
        RED['modo'] = 'sin84'; await pg.evaluate("localStorage.removeItem('caja-paso84')"); await abrir(); await pg.evaluate("abrirProveedor()"); await esp(); ok('Sin el paso 84 usa el pago de antes', await vis('#pvScan')); await pg.keyboard.press('Escape'); RED['modo'] = 'ok'
        ok('Caja sin errores de pantalla', not errs, errs)
        # ==== PANEL ====
        soy(DUENO); errs.clear(); base = open(os.path.join(AQUI, 'panel_ordenado.py'), encoding='utf-8').read(); FP = base.split("FALSO = '''")[1].split("'''")[0]; NP = base.split("NUBE = r'''")[1].split("'''")[0]
        for nom, w in (('pc', 1280), ('cel', 390)):
            pp = await b.new_page(viewport=dict(width=w, height=844)); pp.on('pageerror', lambda e: errs.append(str(e))); await pp.expose_function('pyNube', nube); await pp.add_init_script(FP); await pp.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            await pp.goto('file://' + os.path.join(AQUI, '..', 'caja', 'panel.html')); await pp.wait_for_timeout(300); await pp.evaluate(NP)
            await pp.evaluate("""() => { const o = rpc, m = ['compras_por_ingresar','pagos_con_diferencia','corregir_pago_proveedor','resolver_diferencia_pago']; window.confirm = () => true;
              rpc = async (n, a = {}) => { if (n === 'pendientes_panel') { const r = await pyNube(n, {}); return r.data; } return m.includes(n) ? (await pyNube(n, a)).data : o(n, a); }; }""")
            await pp.evaluate("entrarAlPanel(true)"); await pp.wait_for_timeout(400); await pp.evaluate("ir('pagosprov')"); await pp.wait_for_timeout(500); t = await pp.inner_text('#contenido')
            if nom == 'pc':
                ok('Panel: lo que falta ingresar y lo que no cuadró', 'Falta ingresar (2)' in t and 'No cuadraron (2)' in t and 'faltaron 2' in t.lower() and 'Faltó producto' in t, t)
                ok('Panel: avisos en la campana', await pp.evaluate("listaAvisos().filter(a => /proveedor con diferencia|sin ingresar/.test(a.t)).length") == 2)
                ef = q("select efectivo_turno(%s)", D['turno']); await pp.click('[data-cor] >> nth=0'); await pp.fill('#pgMonto', '70'); await pp.click('#pgSi'); await pp.wait_for_timeout(200); ok('Panel: corregir pide motivo', 'motivo' in (await pp.inner_text('#pgMsg')).lower())
                await pp.fill('#pgMotivo', 'escribió mal'); await pp.click('#pgSi'); await pp.wait_for_timeout(500); ok('Panel: corrige y ajusta el efectivo del turno abierto', 'de $77.00 a $70.00' in await pp.inner_text('#contenido') and q("select efectivo_turno(%s)", D['turno']) == ef + 7, await pp.inner_text('#contenido'))
                await pp.click('[data-res] >> nth=0'); await pp.fill('#pgNota', 'repuso 1'); await pp.click('#pgSi'); await pp.wait_for_timeout(500); ok('Panel: marcar resuelto', 'No cuadraron (1)' in await pp.inner_text('#contenido'))
                await pp.click('[data-cor] >> nth=1'); await pp.fill('#pgMonto', '0'); await pp.fill('#pgMotivo', 'nunca se hizo'); await pp.click('#pgSi'); await pp.wait_for_timeout(500); ok('Panel: anular un pago que no se hizo', 'Falta ingresar (1)' in await pp.inner_text('#contenido'))
                await pp.click('#pgTodas'); await pp.wait_for_timeout(400); ok('Panel: ver todos', 'ANULADO' in await pp.inner_text('#contenido') and 'CUADRÓ' in await pp.inner_text('#contenido'))
            else: ok('Panel en celular no se sale de ancho', not await pp.evaluate("document.documentElement.scrollWidth > innerWidth"))
            await pp.screenshot(path=f'/tmp/ing_panel_{nom}.png', full_page=True)
        ok('Panel sin errores', not errs, errs)
        soy(ENC); ok('Un cajero sin cuenta no entra y el encargado sí ve', llamar('pagos_con_diferencia', {})['data']['ok']); soy(str(uuid.uuid4())); ok('Un desconocido no ve nada', llamar('compras_por_ingresar', {})['data']['motivo'] == 'sin_permiso')
        ok('Aviso de las 9 am', q("select avisar_pagos_sin_ingresar()") == 0)
        await b.close()
    con.rollback(); print(f'{hechas - mal}/{hechas}'); sys.exit(bool(mal))
asyncio.run(main())
