"""Justificar el faltante de un corte con un pago a proveedor (paso 96). Panel en Chrome contra un Postgres LOCAL con la estructura de Supabase
(tablas y funciones reales, sin datos) y el paso 96 instalado.   BASE=t96 python3 pruebas/justificar_faltante.py   → fotos en /tmp/jf_*.png"""
import asyncio, json, os, re, subprocess, pathlib
from playwright.async_api import async_playwright
RAIZ = pathlib.Path(__file__).resolve().parent.parent; BD = os.environ.get('BASE', 't96')
src = (RAIZ / 'pruebas/paquete_a.py').read_text(encoding='utf-8')
FALSO = re.search(r"FALSO_SUPABASE = '''(.*?)'''", src, re.S).group(1); NUBE = re.search(r"NUBE = r'''(.*?)'''", src, re.S).group(1)
U = lambda n: f'00000000-0000-4000-8000-{n:012d}'
YO = {'dueno': U(1), 'enc': U(2)}; quien = 'dueno'
def sql(q):
    r = subprocess.run(['su', 'postgres', '-c', f'psql -qAt -v ON_ERROR_STOP=1 -d {BD}'], input=q, capture_output=True, text=True)
    if r.returncode: raise Exception(r.stderr)
    return r.stdout.strip()
def lit(v): return 'null' if v is None else str(v).lower() if isinstance(v, bool) else str(v) if isinstance(v, (int, float)) else "'" + str(v).replace("'", "''") + "'"
def rpc(n, a): return json.loads(sql(f"set yo.id = '{YO[quien]}'; select {n}({', '.join(f'{k} => {lit(v)}{"::smallint" if k == "p_tienda" else ""}' for k, v in a.items())})"))
DIA = '2026-12-29'; REP = {'p_desde': DIA, 'p_hasta': DIA, 'p_tienda': None}
def datos():
    sql(f"""truncate faltantes_justificados, cortes, turnos, cajas, tiendas, empleados, proveedores, compras_proveedor, bitacora, recepciones, reposiciones, permisos_puesto cascade;
      insert into tiendas (id, nombre, municipio, activa) values (1, 'San José', 'Tenabo', true), (2, 'Pioneros', 'Hecelchakán', true);
      insert into cajas (id, tienda_id, nombre, activa, numero) values (1, 1, 'Caja 1', true, 1), (3, 2, 'Caja 1', true, 1);
      insert into empleados (id, auth_user_id, nombre, rol, activo) values ('{U(1)}', '{U(1)}', 'José Manuel', 'dueno', true), ('{U(2)}', '{U(2)}', 'Encargado', 'encargado', true), ('{U(3)}', null, 'Ana', 'cajero', true);
      insert into permisos_puesto values ('encargado', 'ventas');
      insert into proveedores (id, nombre, activo, es_otro) values ('{U(10)}', 'SABRITAS', true, false), ('{U(11)}', 'BEPENSA', true, false), ('{U(12)}', 'OTRO PROVEEDOR', true, true), ('{U(13)}', 'SABRITAS 2', true, false);
      insert into turnos (id, caja_id, empleado_id, fondo_inicial, estado, abierto_en, cerrado_en) values
        ('{U(21)}', 3, '{U(3)}', 1500, 'cerrado', '{DIA} 10:00-06', '{DIA} 16:00-06'), ('{U(22)}', 1, '{U(3)}', 1500, 'cerrado', '{DIA} 10:00-06', '{DIA} 16:00-06'), ('{U(23)}', 1, '{U(3)}', 1500, 'cerrado', '{DIA} 16:05-06', '{DIA} 22:00-06');
      insert into cortes (id, turno_id, efectivo_esperado, efectivo_contado, motivo_diferencia, tarjeta_sistema, tarjeta_clip, empleado_id, creado_en) values
        ('{U(31)}', '{U(21)}', 3350, 2500, 'Se fue la luz, va el Formato 5', 0, 0, '{U(3)}', '{DIA} 16:00-06'), ('{U(32)}', '{U(22)}', 3000, 3000, null, 0, 0, '{U(3)}', '{DIA} 16:00-06'), ('{U(33)}', '{U(23)}', 3000, 3040, 'x', 0, 0, '{U(3)}', '{DIA} 22:00-06');""")
res = []
def ok(n, c, i=''): res.append(bool(c)); print(('OK    ' if c else 'FALLA ') + n + ('' if c else ' -> ' + str(i)[:600]))
def just(i, corte=31, prov=10, monto=800, ticket='A-1', motivo='sin_luz', **k): return rpc('justificar_faltante', {'p_id': U(i), 'p_corte': U(corte), 'p_proveedor': U(prov), 'p_monto': monto, 'p_ticket': ticket, 'p_motivo': motivo, **k})
corte = lambda n=21: next(c for c in rpc('rep_cortes', REP)['cortes'] if c['id'] == U(n))
def flujo(): return rpc('_re_periodo', REP)['flujo']
def compras(): return rpc('rep_estadisticas', {**REP, **({'p_agrupar': 'dia'})})['dinero']['compras_caja']
def base():
    global quien
    print('--- base'); datos(); co0 = sql('select md5(string_agg(c::text, $$|$$ order by id)) from cortes c'); f0, e0 = flujo(), compras()
    ok('Datos que faltan', [just(100, monto=0)['motivo'], just(100, motivo='')['motivo'], just(100, prov=12)['motivo'], just(100, corte=99)['motivo']] == ['monto_no_valido', 'falta_motivo', 'falta_proveedor', 'corte_no_encontrado'])
    ok('Corte sin faltante o con sobrante: no', just(100, corte=32)['motivo'] == just(100, corte=33)['motivo'] == 'sin_faltante')
    r = just(100, p_foto=f'{U(100)}/1.jpg'); ok('Justifica 800 de 850: quedan 50', r == {'ok': True, 'queda': -50}, r)
    ok('El mismo número no se repite', just(100).get('repetido') and sql('select count(*) from faltantes_justificados') == '1')
    c = corte(); ok('El corte sale igual, con su justificación', c['diferencia'] == -850 and c['justificados'][0]['monto'] == 800 and c['justificados'][0]['por'] == 'José Manuel' and c['justificados'][0]['foto'], c)
    ok('La tabla de cortes no cambió', co0 == sql('select md5(string_agg(c::text, $$|$$ order by id)) from cortes c'))
    s = rpc('rep_sobrantes_faltantes', REP); x = next(x for x in s['cortes'] if x['tienda'] == 'Pioneros'); ok('Sobrantes y faltantes cuenta solo 50', x['dif'] == -50 and x['justificado'] == 800 and s['cajeros'][0]['faltante_total'] == 50 and s['cajeros'][0]['sobrante_total'] == 40, s)
    d = rpc('rep_dinero', REP); m = [m for m in d['movimientos'] if 'sin sistema' in m['tipo']]; ok('Entradas y salidas: una vez, en Pioneros', len(m) == 1 and m[0]['de_caja'] == 800 and m[0]['tienda'] == 'Pioneros' and 'SABRITAS' in m[0]['concepto'], m)
    ok('También en los movimientos del turno', len([m for m in rpc('rep_dinero', {'p_desde': None, 'p_hasta': None, 'p_tienda': None, 'p_turno': U(21)})['movimientos'] if 'sin sistema' in m['tipo']]) == 1)
    f1 = flujo(); ok('Flujo: 800 en pagos de la caja, una vez', f1['pagos_caja'] - f0['pagos_caja'] == 800 and f1['salidas'] - f0['salidas'] == 800 and f0['neto'] - f1['neto'] == 800, (f0, f1))
    ok('Estadísticas: 800 en compras', compras() - e0 == 800); ok('Filtro de tienda', rpc('_re_periodo', {**REP, 'p_tienda': 1})['flujo']['pagos_caja'] == 0)
    ok('No toca inventario ni pagos de la caja', sql('select count(*) from existencias') == '0' and sql('select count(*) from compras_proveedor') == '0')
    ok('Mismo ticket en otro: pregunta', just(101, monto=50)['motivo'] == 'pago_repetido'); r = just(101, monto=70, ticket='B-2'); ok('Más que lo que falta: pregunta', r == {'ok': False, 'motivo': 'mas_que_faltante', 'sobra': 20}, r)
    ok('Si confirma, se guarda', just(101, monto=70, ticket='B-2', p_confirmar=True)['queda'] == 20); ok('Ya no hay faltante', just(102, ticket='C')['motivo'] == 'sin_faltante')
    ok('Quitar: vuelve el faltante y no se borra', rpc('anular_justificacion', {'p_id': U(101)})['ok'] and len(corte()['justificados']) == 1 and sql('select count(*) from faltantes_justificados') == '2'); ok('Quitar dos veces', rpc('anular_justificacion', {'p_id': U(101)})['motivo'] == 'no_encontrado')
    sql(f"insert into compras_proveedor (tienda_id, turno_id, proveedor_id, total, monto_de_caja, empleado_id) values (2, '{U(21)}', '{U(11)}', 50, 50, '{U(3)}')"); ok('Ese pago ya está en la caja: pregunta', just(103, prov=11, monto=50, ticket='D')['motivo'] == 'ya_en_caja')
    ok('Bitácora', sql("select count(*) from bitacora where modulo = 'faltantes_justificados'") == '3', sql("select count(*) from bitacora where modulo = 'faltantes_justificados'"))
    r = rpc('unir_proveedores', {'p_quitar': U(10), 'p_queda': U(13)}); ok('Unir proveedores no se traba', r['ok'] and corte()['justificados'][0]['proveedor'] == 'SABRITAS 2', r)
    quien = 'enc'; ok('El encargado no justifica, no quita y no recibe la foto', just(104, ticket='E')['motivo'] == rpc('anular_justificacion', {'p_id': U(100)})['motivo'] == 'sin_permiso' and corte()['justificados'][0]['foto'] is None); quien = 'dueno'
    ok('Permisos: sin sesión no; la tabla, nadie directo', sql("select has_function_privilege('anon', 'justificar_faltante(uuid,uuid,uuid,numeric,text,text,text,text,boolean)', 'execute') or has_table_privilege('authenticated', 'faltantes_justificados', 'select') or has_function_privilege('authenticated', '_justificado_corte(uuid)', 'execute')") == 'f')
    sql(f"delete from cortes where id = '{U(31)}'"); ok('Un reinicio (borrar cortes) no se traba', sql('select count(*) from faltantes_justificados') == '0')
async def main():
    global quien
    base()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        q = await b.new_page(viewport={'width': 1500, 'height': 2000}); await q.set_content('<h1 style="font-size:120px">Formato 5</h1>'); await q.screenshot(path='/tmp/jf_foto.jpg', type='jpeg'); await q.close()
        for nom, vp in (('celular', {'width': 390, 'height': 844}), ('pc', {'width': 1366, 'height': 900})):
            print('---', nom); datos(); errores, dialogos, est = [], [], {'red': True, 'llamadas': 0}
            pg = await b.new_page(viewport=vp, locale='es-MX', device_scale_factor=2 if nom == 'celular' else 1, has_touch=nom == 'celular', is_mobile=nom == 'celular')
            await pg.add_init_script(FALSO); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'blob:', 'data:')) else r.abort())
            pg.on('pageerror', lambda e: errores.append(str(e)))
            async def nube(n, a):
                if n == 'justificar_faltante': est['llamadas'] += 1
                if not est['red']: return {'ok': False, 'motivo': 'error_red'}
                r = rpc(n, a)
                if est.get('perder') and n == 'justificar_faltante': est['perder'] = False; return {'ok': False, 'motivo': 'error_red'}
                return r
            await pg.expose_function('nubePy', nube)
            await pg.goto((RAIZ / 'caja/panel.html').as_uri()); await pg.wait_for_timeout(500); await pg.evaluate(NUBE)
            await pg.evaluate("""([provs]) => { const o = window.rpc; window.FOTOS = []; window.QUITADAS = []; window.DLG = []; window.SI = true; window.confirm = t => { DLG.push(t); return SI; };
              window.rpc = (n, a = {}) => ['rep_cortes','rep_dinero','rep_sobrantes_faltantes','justificar_faltante','anular_justificacion'].includes(n) ? nubePy(n, a) : o(n, a);
              const f = sb.from.bind(sb); sb.from = t => t === 'proveedores' ? { select: async () => ({ data: provs, error: null }) } : f(t);
              sb.storage = { from: () => ({ upload: async (r, bl) => { if (window.FALLA) return { error: new Error('x') }; FOTOS.push([r, bl.size]); return { error: null }; }, remove: async r => { QUITADAS.push(...r); return {}; }, createSignedUrl: async r => ({ data: { signedUrl: 'data:image/png;base64,iVBORw0KGgo=' }, error: null }) }) };
              window.VISTAS = []; window.verFotoCaja = u => VISTAS.push(u); SF.tiendas = [{ id: 1, nombre: 'San José' }, { id: 2, nombre: 'Pioneros' }]; }""", [json.loads(sql('select json_agg(json_build_object($$id$$,id,$$nombre$$,nombre,$$activo$$,activo,$$es_otro$$,es_otro)) from proveedores'))])
            esp = lambda ms=500: pg.wait_for_timeout(ms); t = lambda s='#contenido': pg.inner_text(s)
            await pg.evaluate("ir('cortes')"); await esp(700); await pg.evaluate(f"F.desde = F.hasta = fDesde.value = fHasta.value = '{DIA}'; fBuscar.click()"); await esp(700)
            fila = lambda n: pg.locator('#resultado tr.clic', has_text=n)
            ok('Sin justificaciones no sale la columna nueva', 'Por aclarar' not in await t())
            await pg.evaluate("[...document.querySelectorAll('tr.clic')].find(x => x.textContent.includes('$3,000.00') && x.textContent.includes('$0.00')).click()"); await esp(); ok('Corte que cuadra: sin botón', await pg.locator('#jfNuevo').count() == 0)
            await fila('Pioneros').click(); await esp(); ok('Con faltante: sale el botón', await pg.locator('#jfNuevo').is_visible()); await pg.locator('#dcTarjeta').screenshot(path=f'/tmp/jf_1_{nom}.png')
            await pg.click('#jfNuevo'); await esp(); c = await t('#jfProv'); ok('Lista de proveedores sin "Otro"', 'SABRITAS' in c and 'OTRO' not in c, c)
            ok('Tomar foto solo en el celular', (await pg.locator('#jfTomar').count() == 1) == (nom == 'celular'))
            await pg.click('#jfOk'); ok('Pide proveedor', 'Elige el proveedor' in await t('#jfFMsg')); await pg.select_option('#jfProv', U(10)); await pg.click('#jfOk'); ok('Pide importe', await t('#jfFMsg') != '' and est['llamadas'] == 0)
            await pg.fill('#jfMonto', '900'); ok('En vivo: sobraría', 'Sobraría' in await t('#jfForm') and '$50.00' in await t('#jfQueda')); await pg.fill('#jfMonto', '800'); ok('En vivo: quedan 50', 'Queda por aclarar' in await t('#jfForm') and '$50.00' in await t('#jfQueda'))
            await pg.click('#jfOk'); ok('Pide motivo', 'motivo' in await t('#jfFMsg')); await pg.select_option('#jfMotivo', 'sin_luz'); await pg.fill('#jfTicket', 'A-1024')
            await pg.evaluate('window.SI = false'); await pg.click('#jfOk'); await esp(200); dialogos = await pg.evaluate('DLG'); ok('Sin foto pregunta; si dice no, no guarda', 'sin la foto' in dialogos[-1] and est['llamadas'] == 0); await pg.evaluate('window.SI = true')
            await pg.set_input_files('#jfArch', '/tmp/jf_foto.jpg'); await esp(200); ok('Foto lista y sin avisos viejos', 'Foto lista' in await t('#jfForm') and await t('#jfFMsg') == '', await t('#jfFMsg')); await pg.evaluate("document.getElementById('jfForm').scrollIntoView({ block: 'start' })"); await esp(300); ok('El título no queda tapado', await pg.evaluate("(() => { const h = document.querySelector('#jfForm h3').getBoundingClientRect(); return document.elementFromPoint(h.left + 5, h.top + 5) === document.querySelector('#jfForm h3'); })()")); await pg.locator('#jfForm').screenshot(path=f'/tmp/jf_2_{nom}.png')
            est['perder'] = True; await pg.click('#jfOk'); await esp(900); ok('Se pierde la respuesta: avisa y no cierra', await pg.locator('#jfOk').is_visible() and 'internet' in (await t('#jfFMsg')).lower(), await t('#jfFMsg'))
            await pg.evaluate("{ const x = document.getElementById('jfOk'); x.click(); x.click(); }"); await esp(1200)
            ok('Reintento y doble clic: una sola justificación y una sola foto', sql('select count(*) from faltantes_justificados') == '1' and await pg.evaluate('FOTOS.length') == 1 and await pg.evaluate('QUITADAS.length') == 0)
            c = await t('#dcTarjeta'); ok('El corte se abre otra vez, justificado', all(x in c for x in ('Faltante justificado', 'Pagado a SABRITAS sin sistema', '$800.00', 'Queda por aclarar', '−$50.00', '−$850.00', 'A-1024', 'Ver Formato 5', 'Pago a proveedor (sin sistema)')), c)
            await pg.locator('#dcTarjeta').screenshot(path=f'/tmp/jf_3_{nom}.png'); c = await t('#resultado'); ok('Lista: columna Por aclarar', 'Por aclarar' in c, c); await pg.screenshot(path=f'/tmp/jf_4_{nom}.png')
            x = await pg.evaluate("(() => { const t = leerTablaExcel(document.querySelector('#resultado .tarjeta table')); const f = t.filas.find(f => f.join().includes('Pioneros')); return [numeroExcel(f.at(-2)), numeroExcel(f.at(-1))]; })()"); ok('Excel: las dos cantidades salen como número', x == [-850, -50], x)
            await pg.click('[data-jfver]'); await esp(200); ok('Ver Formato 5', await pg.evaluate('VISTAS.length') == 1)
            await pg.click('#jfNuevo'); await esp(300); await pg.select_option('#jfProv', U(11)); await pg.fill('#jfMonto', '60'); await pg.select_option('#jfMotivo', 'falla_caja'); await pg.evaluate('window.FALLA = true'); await pg.set_input_files('#jfArch', '/tmp/jf_foto.jpg')
            await pg.click('#jfOk'); await esp(1000); dialogos = await pg.evaluate('DLG'); ok('Foto que no sube y pago de más: pregunta las dos cosas', 'No se pudo subir la foto' in dialogos[-2] and 'sobrarían $10.00' in dialogos[-1], dialogos[-3:]); c = await t('#dcTarjeta'); ok('Dice que sobra 10 y ya no hay botón', 'Sobra' in c and await pg.locator('#jfNuevo').count() == 0, c)
            await pg.locator('[data-jfquitar]').nth(1).click(); await esp(1000); c = await t('#dcTarjeta'); ok('Quitar regresa el faltante', 'Justificación quitada' in c and '−$50.00' in c and await pg.locator('#jfNuevo').count() == 1, c)
            await pg.evaluate(f"SF.desde = SF.hasta = '{DIA}'; ir('sobrantes')"); await esp(800); c = await t(); ok('Sobrantes y faltantes', 'Faltó $50.00' in c and 'Justificado: $800.00' in c and '850' not in c, c); await pg.screenshot(path=f'/tmp/jf_5_{nom}.png', full_page=True)
            if nom == 'pc':
                await pg.evaluate("S.yo.rol = 'encargado'; ir('cortes')"); quien = 'enc'; await esp(700); await fila('Pioneros').click(); await esp(); ok('Encargado: lo ve, sin botones', 'Justificado por' in await t('#dcTarjeta') and await pg.locator('#jfNuevo, [data-jfver], [data-jfquitar]').count() == 0); quien = 'dueno'
                await pg.evaluate("S.yo.rol = 'dueno'; { const o = window.rpc; window.rpc = async (n, a) => { const r = await o(n, a); if (n === 'rep_cortes') r.cortes.forEach(c => { delete c.corte_id; delete c.justificados; }); return r; } } ir('cortes')"); await esp(700); await fila('Pioneros').click(); await esp(); ok('Sin el paso 96 el panel sigue como antes', await pg.locator('#jfNuevo').count() == 0 and '−$850.00' in await t('#dcTarjeta'))
            ok('Sin errores de JavaScript', not errores, errores); await pg.close()
    print(f'\n{sum(res)}/{len(res)}'); raise SystemExit(0 if all(res) else 1)
asyncio.run(main())
