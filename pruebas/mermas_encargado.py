"""Merma (paso 97), encargado limitado a su tienda y nadie autoriza lo de su caja (paso 98). Postgres LOCAL con la estructura y funciones reales y los
pasos 94 a 98 instalados; panel y caja en Chrome.   BASE=t98 python3 pruebas/mermas_encargado.py   → fotos en /tmp/mm_*.png"""
import asyncio, json, os, re, subprocess, pathlib
from playwright.async_api import async_playwright
RAIZ = pathlib.Path(__file__).resolve().parent.parent; BD = os.environ.get('BASE', 't98')
src = (RAIZ / 'pruebas/paquete_a.py').read_text(encoding='utf-8')
FALSO = re.search(r"FALSO_SUPABASE = '''(.*?)'''", src, re.S).group(1); NUBE = re.search(r"NUBE = r'''(.*?)'''", src, re.S).group(1)
FALSOC = (RAIZ / 'pruebas/ticket_corto.py').read_text(encoding='utf-8').split("FALSO = '''")[1].split("'''")[0]
U = lambda n: f'00000000-0000-4000-8000-{n:012d}'
YO = {'dueno': U(1), 'joel': U(2), 'enc1': U(3), 'enc2': U(4), 'caja1': U(91), 'caja2': U(92)}; quien = 'dueno'
def sql(q, uno=False):
    r = subprocess.run(['su', 'postgres', '-c', f'psql -qAt -v ON_ERROR_STOP=1 -d {BD}'], input=q, capture_output=True, text=True)
    if r.returncode: raise Exception(r.stderr)
    return r.stdout.strip()
def lit(k, v):
    if v is None: return 'null'
    if isinstance(v, bool): return str(v).lower()
    if isinstance(v, (int, float)): return str(v) + ('::smallint' if k in ('p_tienda', 'p_origen', 'p_destino', 'p_caja', 'p_colchon') else '')
    if isinstance(v, list) and v and isinstance(v[0], str) or isinstance(v, list) and k == 'p_ids': return "array[" + ','.join(f"'{x}'" for x in v) + "]::uuid[]"
    if isinstance(v, (list, dict)): return "'" + json.dumps(v).replace("'", "''") + "'::jsonb"
    return "'" + str(v).replace("'", "''") + "'"
def rpc(n, a=None, como=None): return json.loads(sql(f"set yo.id = '{YO[como or quien]}'; select {n}({', '.join(f'{k} => {lit(k, v)}' for k, v in (a or {}).items())})"))
def tabla(como, q): return sql(f"set yo.id = '{YO[como]}'; set role authenticated; {q}")
HOY = sql('select hoy_campeche()'); REP = {'p_desde': HOY, 'p_hasta': HOY, 'p_tienda': None}
def datos():
    ts = 'mermas, cortes, turnos, cajas, tiendas, empleados, proveedores, compras_proveedor, bitacora, recepciones, recepcion_renglones, reposiciones, permisos_puesto, productos, existencias, conteos, conteo_renglones, ajustes_inventario, traspasos, traspaso_renglones, ventas, venta_renglones, autorizaciones, configuracion, operaciones_caja, gastos, contadores_folio'
    sql(f"""truncate {ts} cascade;
      insert into tiendas (id, nombre, municipio, activa) values (1, 'San José', 'Tenabo', true), (2, 'Pioneros', 'Hecelchakán', true);
      insert into cajas (id, tienda_id, nombre, activa, numero, auth_user_id) values (1, 1, 'Caja 1', true, 1, '{U(91)}'), (3, 2, 'Caja 1', true, 1, '{U(92)}');
      insert into configuracion (tienda_id) values (1), (2);
      insert into empleados (id, auth_user_id, nombre, rol, activo, tienda_id, nip_hash) select i::uuid, a::uuid, n, r, true, t, extensions.crypt('1234', extensions.gen_salt('bf', 4)) from (values ('{U(1)}', '{U(1)}', 'José Manuel', 'dueno', null::smallint), ('{U(2)}', '{U(2)}', 'Joel', 'encargado', null),
        ('{U(3)}', '{U(3)}', 'Enc San José', 'encargado', 1), ('{U(4)}', '{U(4)}', 'Enc Pioneros', 'encargado', 2), ('{U(5)}', null, 'Luis', 'cajero', 1), ('{U(6)}', null, 'Danilo', 'cajero', 2)) v(i, a, n, r, t);
      insert into permisos_puesto select 'encargado', unnest(array['mermas','inventarios','recepcion','traspasos','corte_x_linea','ingresar_compra','aut_gasto','aut_corte_x','aut_mayoreo','aut_cancelacion','aut_entrada']);
      insert into proveedores (id, nombre, activo, es_otro) values ('{U(10)}', 'GRUPO MODELO', true, false);
      insert into productos (id, codigo_barras, nombre, precio_venta, costo, activo, tipo_producto, piezas_por_caja) values ('{U(11)}', '750', 'CORONA MEGA', 50, 30, true, 'normal', 12), ('{U(12)}', '751', 'SABRITAS SAL', 20, 12.5, true, 'normal', null), ('{U(13)}', '752', 'KIT', 90, 60, true, 'kit', null);
      insert into existencias (tienda_id, producto_id, cantidad) values (1, '{U(11)}', 100), (2, '{U(11)}', 40), (1, '{U(12)}', 10), (2, '{U(12)}', -3);
      insert into turnos (id, caja_id, empleado_id, fondo_inicial, estado) values ('{U(21)}', 1, '{U(5)}', 1500, 'abierto'), ('{U(22)}', 3, '{U(6)}', 1500, 'abierto');""")
res = []
def ok(n, c, i=''): res.append(bool(c)); print(('OK    ' if c else 'FALLA ') + n + ('' if c else ' -> ' + str(i)[:700]))
hay = lambda t=1, p=11: int(sql(f"select cantidad from existencias where tienda_id = {t} and producto_id = '{U(p)}'"))
L = lambda i, p=11, n=5, m='roto': {'id': U(i), 'producto_id': U(p), 'piezas': n, 'motivo': m, 'nota': 'se cayó'}
reg = lambda ls, como='caja1', **k: rpc('registrar_mermas', {'p_lista': ls, **k}, como)
mer = lambda i: json.loads(sql(f"select row_to_json(m) from mermas m where id = '{U(i)}'"))
def base():
    print('--- merma'); datos(); T1 = {'p_turno': U(21)}
    ok('Datos malos', [reg([], **T1)['motivo'], reg([L(100, n=0)], **T1)['motivo'], reg([L(100, m='')], **T1)['motivo'], reg([L(100, p=13)], **T1)['motivo'], reg([L(100, p=99)], **T1)['motivo'], reg([{**L(100), 'piezas': 'x'}], **T1)['motivo']] == ['sin_productos', 'cantidad_no_valida', 'falta_motivo_merma', 'producto_no_encontrado', 'producto_no_encontrado', 'cantidad_no_valida'])
    ok('Si un renglón está mal no se guarda ninguno', reg([L(100), L(101, n=0)], **T1)['ok'] is False and sql('select count(*) from mermas') == '0')
    r = reg([L(100), L(101, 12, 2, 'caducado')], **T1); m = mer(100); ok('La caja registra dos: quedan pendientes, con cajero, tienda y costo', r['ok'] and r['nuevas'] == 2 and not r['autorizada'] and [x['folio'] for x in r['mermas']] == [1, 2] and m['estado'] == 'pendiente' and m['tienda_id'] == 1 and m['empleado_id'] == U(5) and m['caja_id'] == 1 and m['costo_unitario'] == 30, (r, m))
    ok('Pendiente no mueve inventario', hay() == 100 and hay(1, 12) == 10); ok('Reintento no repite', reg([L(100), L(101, 12, 2, 'caducado')], **T1)['nuevas'] == 0 and sql('select count(*) from mermas') == '2')
    ok('Turno de otra caja no', reg([L(102)], 'caja2', **T1)['ok'] is False)
    ok('Campana del propietario; al encargado no', rpc('pendientes_panel')['mermas'] == 2 and rpc('pendientes_panel', como='joel')['mermas'] == 0)
    ok('Solo el propietario resuelve y anula', rpc('resolver_mermas', {'p_ids': [U(100)], 'p_autorizar': True}, 'joel')['motivo'] == rpc('anular_merma', {'p_id': U(100), 'p_motivo': 'x'}, 'enc1')['motivo'] == rpc('resolver_mermas', {'p_ids': [U(100)], 'p_autorizar': True}, 'caja1')['motivo'] == 'sin_permiso' and hay() == 100)
    u0 = rpc('_re_periodo', REP); ok('Autoriza: sale del inventario', rpc('resolver_mermas', {'p_ids': [U(100)], 'p_autorizar': True})['ok'] and hay() == 95 and mer(100)['mueve_inventario']); ok('Dos veces no descuenta doble', rpc('resolver_mermas', {'p_ids': [U(100)], 'p_autorizar': True})['motivo'] == 'merma_ya_resuelta' and hay() == 95)
    u1 = rpc('_re_periodo', REP); ok('Resumen: baja 150 la utilidad neta y no toca la bruta ni el efectivo', u1['mermas'] == 150 and round(u0['utilidad_neta'] - u1['utilidad_neta'], 2) == 150 and round(u1['gastos_total'] - u0['gastos_total'], 2) == 150 and u0['utilidad_bruta'] == u1['utilidad_bruta'] and u0['flujo'] == u1['flujo'] and rpc('_re_periodo', {**REP, 'p_tienda': 2})['mermas'] == 0, u1)
    ok('Rechazar pide motivo y no mueve', rpc('resolver_mermas', {'p_ids': [U(101)], 'p_autorizar': False, 'p_nota': ' '})['motivo'] == 'falta_nota_merma' and rpc('resolver_mermas', {'p_ids': [U(101)], 'p_autorizar': False, 'p_nota': 'no se ve'})['ok'] and hay(1, 12) == 10 and mer(101)['estado'] == 'rechazada')
    v = rpc('inv_movimientos', {'p_producto': U(11), 'p_tienda': 1, 'p_desde': HOY, 'p_hasta': HOY}); ok('Sale en los movimientos', any('Merma' in json.dumps(x) and -5 in x.values() for x in v['movimientos']), v)
    ok('Anular la regresa', rpc('anular_merma', {'p_id': U(100), 'p_motivo': 'error'})['regreso'] and hay() == 100 and rpc('_re_periodo', REP)['mermas'] == 0 and rpc('anular_merma', {'p_id': U(100), 'p_motivo': 'error'})['motivo'] == 'merma_ya_resuelta')
    v = rpc('inv_movimientos', {'p_producto': U(11), 'p_tienda': 1, 'p_desde': HOY, 'p_hasta': HOY}); s = json.dumps(v, ensure_ascii=False); ok('Movimientos: merma y merma anulada', 'Merma anulada' in s and s.count('"Merma"') == 1, s)
    r = reg([L(110)], 'dueno', p_tienda=2); ok('El propietario registra: sale de una vez', r['autorizada'] and hay(2) == 35 and mer(110)['estado'] == 'autorizada'); reg([L(110)], 'dueno', p_tienda=2); ok('Y repetir no descuenta otra vez', hay(2) == 35)
    # con conteos
    cont = lambda cid, est, c, s: sql(f"insert into conteos (id, folio, tienda_id, nombre, estado, creado_por) values ('{U(cid)}', {cid}, 1, 'c', '{est}', '{U(1)}'); insert into conteo_renglones (conteo_id, producto_id, contado, sistema, costo_unitario, capturado_en) values ('{U(cid)}', '{U(11)}', {c}, {s}, 30, now())")
    reg([L(120)], **T1); sql(f"update mermas set creado_en = now() - interval '1 hour' where id = '{U(120)}'"); cont(201, 'abierto', 95, 100)
    rpc('resolver_mermas', {'p_ids': [U(120)], 'p_autorizar': True}); a = hay(); rpc('cerrar_conteo', {'p_conteo': U(201), 'p_nota': ''}); ok('Conteo abierto contado sin el roto: no se descuenta dos veces', a == 95 and hay() == 95, (a, hay()))
    reg([L(121)], **T1); sql(f"update mermas set creado_en = now() - interval '1 hour' where id = '{U(121)}'"); cont(202, 'abierto', 90, 95); rpc('cerrar_conteo', {'p_conteo': U(202), 'p_nota': ''}); a = hay()
    rpc('resolver_mermas', {'p_ids': [U(121)], 'p_autorizar': True}); ok('Conteo ya cerrado que lo descontó: autorizar no baja otra vez', a == 90 and hay() == 90 and not mer(121)['mueve_inventario']); ok('Y anularla no inventa piezas', rpc('anular_merma', {'p_id': U(121), 'p_motivo': 'x'})['regreso'] is False and hay() == 90)
    print('--- encargado por tienda'); datos()
    F = lambda como, n, a=None: rpc(n, a, como)
    ok('Merma: el encargado registra en su tienda, no en la otra; Joel (sin tienda) en las dos', reg([L(130)], 'enc2', p_tienda=2)['ok'] and reg([L(131)], 'enc2', p_tienda=1)['motivo'] == 'sin_permiso' and reg([L(132)], 'joel', p_tienda=1)['ok'])
    tm = lambda c: {x['tienda_id'] for x in F(c, 'rep_mermas', REP)['mermas']}; ok('Merma: cada quien ve la suya', tm('enc2') == {2} and tm('enc1') == {1} and tm('joel') == tm('dueno') == {1, 2})
    f = lambda i, t=2: f'{t}/{U(i)}-1767000000000.jpg'
    ok('Foto: ruta correcta, su tienda y solo pendiente', F('enc2', 'poner_foto_merma', {'p_id': U(130), 'p_foto': f(130)})['ok'] and F('enc2', 'poner_foto_merma', {'p_id': U(130), 'p_foto': f(131)})['motivo'] == 'foto_no_guardada' and F('enc1', 'poner_foto_merma', {'p_id': U(130), 'p_foto': f(130)})['motivo'] == 'sin_permiso')
    x = F('enc2', 'inv_existencias'); t = json.dumps(x['productos']); ok('Inventarios: solo su tienda y su existencia', [y['id'] for y in x['tiendas']] == [2] and len(x['tiendas_todas']) == 2 and '"1":' not in t and '"2":' in t and all(r['tienda'] == 'Pioneros' for r in x['recordatorio']), t[:400])
    x = F('joel', 'inv_existencias'); ok('Joel sin tienda: igual que hoy', len(x['tiendas']) == 2 and '"1":' in json.dumps(x['productos']))
    c = {'p_tienda': 1, 'p_nombre': 'c', 'p_alcance': {}}
    ok('Conteo: no crea en la otra tienda', F('enc2', 'crear_conteo', c)['ok'] is False and F('enc1', 'crear_conteo', c)['ok'])
    cid = sql('select id from conteos'); ok('Conteo ajeno: no lo ve, no captura, no cancela', F('enc2', 'ver_conteo', {'p_conteo': cid})['ok'] is False and F('enc2', 'cancelar_conteo', {'p_conteo': cid})['ok'] is False and F('enc2', 'capturar_conteo', {'p_conteo': cid, 'p_renglones': [{'producto_id': U(11), 'contado': 1}]})['ok'] is False and F('enc1', 'ver_conteo', {'p_conteo': cid})['ok'])
    ok('Movimientos y pedido de la otra tienda: no', F('enc2', 'inv_movimientos', {'p_producto': U(11), 'p_tienda': 1, 'p_desde': HOY, 'p_hasta': HOY})['ok'] is False and F('enc2', 'pedido_sugerido', {'p_tienda': 1})['motivo'] == 'sin_permiso')
    ok('Filtros y cajas', len(F('enc2', 'rep_filtros')['sucursales']) == 1 and len(F('joel', 'rep_filtros')['sucursales']) == 2 and 'San José' not in json.dumps(F('enc2', 'cajas_abiertas'), ensure_ascii=False))
    ok('Corte X en línea de la otra tienda: no', F('enc2', 'corte_x_panel', {'p_caja': 1})['ok'] is False and F('enc2', 'corte_x_panel', {'p_caja': 3})['ok'])
    ren = [{'producto_id': U(11), 'piezas': 3}]; tr = lambda c, o, d: F(c, 'registrar_traspaso', {'p_origen': o, 'p_destino': d, 'p_renglones': ren, 'p_notas': ''}); ok('Traspaso: manda desde la suya, no saca de la otra', tr('enc2', 2, 1)['ok'] and tr('enc2', 1, 2)['ok'] is False and hay() == 103 and hay(2) == 37)
    sql(f"insert into compras_proveedor (tienda_id, proveedor_id, total, monto_de_caja, empleado_id, estado_ingreso, turno_id) values (1, '{U(10)}', 50, 50, '{U(5)}', 'pendiente', '{U(21)}'), (2, '{U(10)}', 60, 60, '{U(6)}', 'pendiente', '{U(22)}')")
    pg = lambda c, **k: [x['tienda_id'] for x in F(c, 'compras_por_ingresar', k)['pagos']]; ok('Pagos por ingresar', pg('enc2') == [2] and pg('enc1') == [1] and len(pg('joel')) == 2 and F('enc2', 'compras_por_ingresar', {'p_tienda': 1})['ok'] is False); ok('La caja sigue viendo los suyos', pg('caja1', p_turno=U(21)) == [1])
    ok('Avisos del panel solo de su tienda', F('enc2', 'pendientes_panel')['compras_sin_ingresar'] == 1 and F('dueno', 'pendientes_panel')['compras_sin_ingresar'] == 2 and F('enc1', 'pendientes_panel')['negativos'] == [] and len(F('enc2', 'pendientes_panel')['negativos']) == 1)
    nip = lambda c, e: F(c, 'asignar_nip', {'p_empleado': U(e), 'p_nip_nuevo': '5678'})['ok']; ok('NIP: el de sus cajeros sí, el de la otra tienda no', nip('enc2', 6) and not nip('enc2', 5) and not nip('enc2', 3) and nip('joel', 5)); sql("update empleados set nip_hash = extensions.crypt('1234', extensions.gen_salt('bf', 4))")
    sql(f"insert into ventas (id, folio, tienda_id, caja_id, turno_id, empleado_id, total_productos, pago_efectivo, forma_pago) values ('{U(301)}', 1, 1, 1, '{U(21)}', '{U(5)}', 10, 10, 'efectivo'), ('{U(302)}', 1, 2, 3, '{U(22)}', '{U(6)}', 10, 10, 'efectivo')")
    n = lambda c, t: tabla(c, f'select count(*) from {t}'); ok('Lectura directa: ventas, existencias y turnos', [n('enc2', 'ventas'), n('enc2', 'existencias'), n('enc2', 'turnos')] == ['1', '2', '1'] and [n('joel', 'ventas'), n('dueno', 'existencias'), n('dueno', 'turnos')] == ['2', '4', '2'] and n('caja1', 'ventas') == '1')
    print('--- nadie autoriza lo de su caja')
    A = lambda sol, aut, nip="'1234'", t=1, tipo='gasto': sql(f"select autorizar({t}::smallint, '{tipo}', '{U(sol)}', '{U(aut)}', {nip}, 10, 'x') is not null") == 't'
    ok('Encargado autoriza al cajero de su tienda', A(5, 3)); ok('Encargado no se autoriza solo', not A(3, 3)); ok('Encargado de otra tienda no', not A(5, 4)); ok('Joel (sin tienda) en las dos, pero no a sí mismo', A(5, 2) and A(6, 2, t=2) and not A(2, 2)); ok('El propietario sí puede', A(1, 1) and A(5, 1)); ok('NIP malo no', not A(5, 3, "'0000'"))
    r = sql(f"begin; select set_config('caja.nip_local', '1', true); select autorizar(1::smallint, 'gasto', '{U(3)}', '{U(3)}', 'LOCAL', 10, 'x') is not null; rollback").splitlines()[-1]; ok('Lo hecho sin internet no se pierde', r == 't', r)
    sql(f"update turnos set empleado_id = '{U(3)}' where id = '{U(21)}'"); g = lambda aut, i: rpc('corte_x', {'p_autoriza': U(aut), 'p_nip_autoriza': '1234'}, 'caja1')
    ok('Corte X de verdad: él mismo no, Joel sí', g(3, 1)['ok'] is False and g(2, 2)['ok'], (g(3, 1)))
    k = lambda por: rpc('hacer_corte', {'p_turno': U(21), 'p_nip': '1234', 'p_desglose': {'500': 3}, 'p_segundo_conteo': 1500, 'p_segundo_por': U(por), 'p_nip_segundo': '1234', 'p_tarjeta_clip': 0, 'p_motivo_diferencia': 'x'}, 'caja1'); a = k(3); ok('Segundo conteo: no lo firma quien cierra', a.get('motivo') == 'segundo_conteo_sin_autorizacion', a); a = k(2); ok('Joel sí lo firma', a.get('motivo') != 'segundo_conteo_sin_autorizacion', a)
    ok('Permisos: sin sesión nada; la tabla nadie directo', sql("select has_function_privilege('anon', 'registrar_mermas(jsonb,smallint,uuid)', 'execute') or has_table_privilege('authenticated', 'mermas', 'select') or has_function_privilege('authenticated', '_aplicar_merma(uuid,uuid,text)', 'execute')") == 'f')
async def panel(b):
    global quien
    for nom, vp in (('celular', {'width': 390, 'height': 844}), ('pc', {'width': 1366, 'height': 900})):
        print('--- panel', nom); datos(); quien = 'dueno'; errores, est = [], {'perder': False, 'n': 0}
        pg = await b.new_page(viewport=vp, locale='es-MX', device_scale_factor=2 if nom == 'celular' else 1, has_touch=nom == 'celular', is_mobile=nom == 'celular')
        await pg.add_init_script(FALSO); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'blob:', 'data:')) else r.abort()); pg.on('pageerror', lambda e: errores.append(str(e)))
        async def nube(n, a):
            r = rpc(n, a)
            if n == 'registrar_mermas':
                est['n'] += 1
                if est['perder']: est['perder'] = False; return {'ok': False, 'motivo': 'error_red'}
            return r
        await pg.expose_function('nubePy', nube); await pg.goto((RAIZ / 'caja/panel.html').as_uri()); await pg.wait_for_timeout(500); await pg.evaluate(NUBE)
        await pg.evaluate("""() => { const o = window.rpc; window.FOTOS = []; window.confirm = () => true; window.prompt = () => 'no se ve el daño';
          window.rpc = (n, a = {}) => ['rep_mermas','registrar_mermas','resolver_mermas','anular_merma','poner_foto_merma','inv_existencias','rep_filtros','pendientes_panel','lista_traspasos','registrar_traspaso'].includes(n) ? nubePy(n, a) : o(n, a); F.sucursales = null;
          sb.storage = { from: () => ({ upload: async r => { if (window.FALLA) return { error: new Error('x') }; FOTOS.push(r); return { error: null }; }, remove: async () => ({}), createSignedUrl: async r => ({ data: { signedUrl: 'data:image/png;base64,iVBORw0KGgo=' }, error: null }) }) }; }""")
        esp = lambda ms=600: pg.wait_for_timeout(ms); t = lambda s='#contenido': pg.inner_text(s)
        reg([L(140), L(141, 12, 2, 'caducado')], p_turno=U(21)); reg([L(142, n=3, m='danado')], 'caja2', p_turno=U(22))
        await pg.evaluate("ir('mermas')"); await esp(900); c = await t(); ok('Lista con las 3 pendientes', c.count('POR AUTORIZAR') == 3 and await pg.locator('#mmPend [data-si]').count() == 3 and 'M-1' in c and 'SABRITAS SAL' in c, c); ok('La campana las cuenta', await pg.evaluate("listaAvisos().some(a => a.t.includes('3 mermas'))"))
        await pg.screenshot(path=f'/tmp/mm_1_{nom}.png', full_page=nom == 'pc')
        await pg.click(f'[data-si="{U(140)}"]'); await esp(900); ok('Autorizar: baja el inventario y avisa', hay() == 95 and 'autorizada' in await t('#mmRes'), await t('#mmRes')); await pg.click(f'[data-no="{U(141)}"]'); await esp(900); ok('Rechazar con motivo', 'no se ve el daño' in await t('#resultado') and hay(1, 12) == 10)
        await pg.click('#mmNueva'); await esp(700); await pg.click('#mmOk'); ok('Pide motivo', 'motivo' in await t('#mmMsg')); await pg.select_option('#mmTienda', '2'); await pg.select_option('#mmMotivo', 'roto'); await pg.click('#mmOk'); ok('Pide producto', 'producto' in await t('#mmMsg'))
        await pg.fill('#mmCap [data-scan]', '750'); await pg.press('#mmCap [data-scan]', 'Enter'); await esp(300); await pg.fill('#mmCap [data-k="cajas"]', '1'); await pg.fill('#mmCap [data-k="piezas"]', '2'); await pg.click('#mmOk'); ok('Pide qué pasó', 'qué pasó' in await t('#mmMsg')); await pg.fill('#mmNota', 'llegó golpeada')
        q = await b.new_page(viewport={'width': 600, 'height': 400}); await q.set_content('<h1>roto</h1>'); await q.screenshot(path='/tmp/mm_foto.jpg', type='jpeg'); await q.close(); await pg.set_input_files('#mmFoto', '/tmp/mm_foto.jpg'); await pg.locator('#mmForm').screenshot(path=f'/tmp/mm_2_{nom}.png')
        est['perder'] = True; h = hay(2); await pg.click('#mmOk'); await esp(800); ok('Respuesta perdida: no cierra', await pg.locator('#mmOk').is_visible() and await t('#mmMsg') != ''); await pg.evaluate("{ const x = document.getElementById('mmOk'); x.click(); x.click(); }"); await esp(1600)
        ok('Reintento y doble clic: una sola (14 piezas)', hay(2) == h - 14 and sql("select count(*) from mermas where piezas = 14") == '1' and len(await pg.evaluate('FOTOS')) == 1 and sql("select foto is not null from mermas where piezas = 14") == 't', (h, hay(2))); ok('Avisa que ya salió', 'ya salió' in await t('#mmAviso'))
        await pg.locator('[data-ver]').first.click(); await esp(300); ok('Ver foto', await pg.locator('#visorTicket').count() == 1); await pg.click('#visorTicket [data-x]')
        a = pg.locator('[data-anular]').first; await a.click(); await esp(900); ok('Anular regresa las piezas', hay(2) == h, hay(2))
        ok('Excel: piezas y costo salen como número', await pg.evaluate("(() => { const f = leerTablaExcel(document.getElementById('mmTabla')).filas; const x = f.find(f => f.join().includes('SABRITAS')); return [numeroExcel(x[4]), numeroExcel(x[7])]; })()") == [2, 25])
        ok('El celular no se desborda', await pg.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), await pg.evaluate("[innerWidth, document.documentElement.scrollWidth, ...[...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).slice(0, 6).map(e => e.tagName + '.' + e.className + '#' + e.id + ' ' + e.getBoundingClientRect().right)]"))
        quien = 'enc2'; await pg.evaluate("S.yo.rol = 'encargado'; F.sucursales = null; F.tienda = ''; I.tienda = null; I.trOrigen = I.trDestino = null; window.FALLA = true; ir('mermas')"); await esp(900); c = await t(); ok('Encargado de Pioneros: solo lo suyo y sin autorizar', 'San José' not in c and await pg.locator('[data-si],[data-anular],#mmTodas').count() == 0 and 'Todas' not in await t('#fTienda'), c)
        await pg.click('#mmNueva'); await esp(700); ok('Solo su sucursal para registrar', await pg.locator('#mmTienda option').count() == 1); await pg.select_option('#mmMotivo', 'caducado'); await pg.fill('#mmCap [data-scan]', '751'); await pg.press('#mmCap [data-scan]', 'Enter'); await esp(300); await pg.fill('#mmCap [data-k="piezas"]', '1'); await pg.fill('#mmNota', 'venció'); await pg.set_input_files('#mmFoto', '/tmp/mm_foto.jpg'); await pg.click('#mmOk'); await esp(1400)
        c = await t('#mmAviso'); ok('Queda pendiente; si la foto falla lo dice y la merma no se pierde', 'autorice' in c and 'foto no se subió' in c and sql("select estado from mermas where nota = 'venció'") == 'pendiente', c); await pg.screenshot(path=f'/tmp/mm_3_{nom}.png')
        await pg.evaluate("ir('traspasos')"); await esp(1000); ok('Traspasos: sale de la suya, llega a la otra', await pg.locator('#trOrigen option').count() == 1 and 'San José' in await t('#trDestino') and await pg.input_value('#trDestino') == '1', await t()); quien = 'dueno'
        ok('Sin errores de JavaScript', not errores, errores); await pg.close()
async def caja(b):
    print('--- caja'); datos(); errores = []; est = {'perder': False}
    g = await b.new_page(viewport={'width': 1366, 'height': 768}); await g.add_init_script(FALSOC); g.on('pageerror', lambda e: errores.append(str(e)))
    await g.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
    async def nube(n, a):
        r = rpc(n, a, 'caja1')
        if est['perder']: est['perder'] = False; return {'ok': False, 'motivo': 'error_red', 'red': True}
        return r
    await g.expose_function('nubePy', nube); await g.goto((RAIZ / 'caja/index.html').as_uri()); await g.wait_for_timeout(600); errores.clear(); ev = g.evaluate
    await ev("""([t, d, e, e2, c, p, q]) => { S.estado = { turno: { id: t }, configuracion: { limite_retiro_seguridad: 3000, segundo_conteo_en_corte: true }, tienda: 'San José', caja: 'Caja 1', tienda_id: 1 }; S.yo = { id: c, nombre: 'Luis', rol: 'cajero' }; S.empresa = {}; S.tienda = {};
      S.empleados = [{ id: d, nombre: 'José Manuel', rol: 'dueno' }, { id: e, nombre: 'Enc San José', rol: 'encargado' }, { id: e2, nombre: 'Joel', rol: 'encargado' }, { id: c, nombre: 'Luis', rol: 'cajero' }]; S.productos = [{ id: p, nombre: 'CORONA MEGA', precio_venta: 50, codigo_barras: '750', tipo_producto: 'normal' }, { id: q, nombre: 'SABRITAS SAL', precio_venta: 20, codigo_barras: '751', tipo_producto: 'normal' }];
      S.porId = new Map(S.productos.map(p => [p.id, p])); S.lineas = []; S.promos = []; S.kits = new Map(); S.clientes = []; window.PAPEL = 0; window.print = () => PAPEL++; RED.sin = false; RED.sinSesion = false; window.OTRAS = []; window.rpc = async (n, a) => n === 'registrar_mermas' ? nubePy(n, a) : (OTRAS.push([n, a]), { ok: false, motivo: 'x' }); mostrar('pVenta'); }""", [U(21), U(1), U(3), U(2), U(5), U(11), U(12)])
    t = lambda s='#modal': g.inner_text(s); esp = lambda ms=300: g.wait_for_timeout(ms)
    await ev('abrirSalidas()'); await esp(); c = await t(); ok('F10: Merma con la tecla 5; Retiro voluntario sigue en la 6', 'Merma' in c and 'Retiro voluntario' in c and await g.locator('[data-sal="6"]').count() == 1); await g.locator('#modal').screenshot(path='/tmp/mm_caja_0.png'); await g.keyboard.press('5'); await esp(); ok('Abre la merma', await g.locator('#mmScan').is_visible())
    await g.click('#mmOk'); ok('Vacía no', 'Escanea' in await t('#mmMsg')); await g.fill('#mmScan', '750'); await g.press('#mmScan', 'Enter'); await esp(); await g.keyboard.type('4'); await g.fill('#mmScan', 'sabritas'); await g.press('#mmScan', 'Enter'); await esp(); ok('Dos renglones y conserva lo escrito', await g.locator('#mmFilas tr').count() == 2 and '4' in await ev("[...document.querySelectorAll('#mmFilas input')].map(x => x.value)"), await t())
    await g.click('#mmOk'); ok('Pide piezas', 'SABRITAS' in await t('#mmMsg')); await g.locator('#mmFilas tr').nth(0).locator('input').fill('1'); await g.click('#mmOk'); ok('Pide motivo', 'motivo' in await t('#mmMsg'))
    for i, m in ((0, 'caducado'), (1, 'roto')): await g.locator('#mmFilas tr').nth(i).locator('select').select_option(m)
    await g.click('#mmOk'); ok('Pide qué pasó', 'qué pasó' in await t('#mmMsg')); await g.fill('#mmNota', 'se cayó del refri'); await g.locator('#modal').screenshot(path='/tmp/mm_caja_1.png')
    est['perder'] = True; await g.click('#mmOk'); await esp(700); ok('Se pierde la respuesta: no cierra ni imprime', 'no se repite' in await t('#mmMsg') and await ev('PAPEL') == 0, await t('#mmMsg')); await ev("$('mmOk').click(); $('mmOk').click()"); await esp(1000)
    ok('Reintento y doble clic: quedan 2, pendientes, a nombre de Luis', sql(f"select count(*), bool_and(estado = 'pendiente' and empleado_id = '{U(5)}') from mermas") == '2|t' and hay() == 100, sql('select * from mermas')); c = await ev("$('ticket').innerText || $('ticket').textContent"); ok('Imprime el papel y no abre el cajón', await ev('PAPEL') == 1 and 'NO TIRAR' in c and '4 × CORONA MEGA' in c and await ev("!!$('ticket').querySelector('[data-sincajon]')"), c)
    await ev("$('ticket').style.cssText = 'display:block!important'"); await ev('RED.sin = true; abrirMerma()'); await esp(); ok('Sin internet: dice que use el formato', 'formato' in await t() and await g.locator('#mmOk').count() == 0); await ev('cerrarModal(); RED.sin = false')
    lista = lambda: ev("(() => { const d = document.createElement('div'); d.innerHTML = htmlAutorizacion('x', '', true); return [...d.querySelectorAll('option')].map(o => o.textContent).join('|') + d.textContent.includes('otra persona'); })()")
    c = await lista(); ok('Cajero: lo autorizan los encargados o el propietario', 'Enc San José' in c and 'Joel' in c and c.endswith('false'), c)
    await ev(f"S.yo = {{ id: '{U(3)}', nombre: 'Enc San José', rol: 'encargado' }}"); c = await lista(); ok('Encargado en la caja: no sale él', 'Enc San José' not in c and 'Joel' in c and 'José Manuel' in c and c.endswith('true'), c)
    c = await ev(f"(async () => {{ document.body.insertAdjacentHTML('beforeend', '<input id=zzQuien value={U(3)}><input id=zzNip value=1234><div id=zzMsg></div>'); return [await autorizarSinInternet('zz', 'zzMsg'), $('zzMsg').textContent]; }})()"); ok('Sin internet tampoco', c[0] is None and 'tu propia caja' in c[1], c)
    await ev('abrirGasto()'); await esp(); await g.locator('#modal').screenshot(path='/tmp/mm_caja_2.png'); ok('Gasto: no se puede elegir a sí mismo', 'Enc San José' not in await t('#gaaQuien')); await ev('cerrarModal()')
    await ev(f"S.yo = {{ id: '{U(1)}', nombre: 'José Manuel', rol: 'dueno' }}"); ok('El propietario en la caja sí puede', 'José Manuel' in await lista()); ok('Sin errores', not errores, errores); await g.close()
async def main():
    base()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome'); await panel(b); await caja(b)
    print(f'\n{sum(res)}/{len(res)}'); raise SystemExit(0 if all(res) else 1)
if __name__ == '__main__': asyncio.run(main())
