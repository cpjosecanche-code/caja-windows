"""Foto en pagos a proveedor ya registrados (paso 94). Panel en Chrome contra un Postgres LOCAL chico (base 'fotopagos', se arma sola).
python3 pruebas/foto_pagos.py RUTA/94_foto_pagos_registrados.sql   → fotos en /tmp/fp_*.png"""
import asyncio, json, subprocess, sys, re, pathlib
from playwright.async_api import async_playwright
RAIZ = pathlib.Path(__file__).resolve().parent.parent
src = (RAIZ / 'pruebas/paquete_a.py').read_text(encoding='utf-8')
FALSO = re.search(r"FALSO_SUPABASE = '''(.*?)'''", src, re.S).group(1); NUBE = re.search(r"NUBE = r'''(.*?)'''", src, re.S).group(1)
def sql(q, bd='fotopagos'):
    r = subprocess.run(['su', 'postgres', '-c', f'psql -qAt -v ON_ERROR_STOP=1 -d {bd}'], input=q, capture_output=True, text=True)
    if r.returncode: raise Exception(r.stderr)
    return r.stdout.strip()
U = lambda n: f'00000000-0000-4000-8000-{n:012d}'
def base():
    sql('drop database if exists fotopagos', 'postgres'); sql('create database fotopagos', 'postgres')
    sql("""do $$ begin create role anon; exception when duplicate_object then null; end $$; do $$ begin create role authenticated; exception when duplicate_object then null; end $$;
      create schema storage; create table storage.objects (bucket_id text, name text);
      create table yo (dueno boolean); insert into yo values (true);
      create function es_dueno() returns boolean language sql stable as 'select dueno from yo';
      create table bit (a text); create function registrar_bitacora(a text, b text, c text, d jsonb) returns void language sql as 'insert into bit values (a)';
      create table pagos_proveedor (id uuid primary key, tienda_id smallint, proveedor_id uuid, fecha date, forma text, monto numeric(12,2), adelanto boolean default false, referencia text, foto text, nota text);
      create table pagos_proveedor_uso (pago_id uuid references pagos_proveedor(id) on delete cascade, cuenta_id uuid, monto numeric);""")
    paso = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'); sql(paso); return sql(paso)
def datos():
    sql('truncate pagos_proveedor cascade; truncate storage.objects; update yo set dueno = true')
    for n, t, m, f, ref in ((1, 1, 10000, '2026-12-28', 'BBVA folio 7796 aut 575764'), (2, 1, 9500, '2026-12-28', 'BBVA folio 7798 aut 647583'), (3, 1, 5000, '2026-12-26', 'BBVA folio 6965'), (4, 2, 6799.17, '2026-12-26', '3532944124'), (5, 1, 32040, '2026-12-28', 'Santander folio 7136478')):
        sql(f"insert into pagos_proveedor values ('{U(n)}', {t}, '{U(99)}', '{f}', 'deposito', {m}, false, '{ref}', null, null)")
def rpc(n, a):
    if n == 'creditos_panel':
        return {'ok': True, 'hoy': '2026-12-28', 'tiendas': [{'id': 1, 'nombre': 'San José'}, {'id': 2, 'nombre': 'Pioneros'}], 'proveedores': [{'id': U(99), 'nombre': 'GRUPO MODELO'}], 'vencimientos': [], 'cuentas': [],
          'pagos': json.loads(sql("select coalesce(json_agg(json_build_object('id',id,'tienda_id',tienda_id,'tienda',case tienda_id when 1 then 'San José' else 'Pioneros' end,'proveedor_id',proveedor_id,'proveedor','GRUPO MODELO','fecha',fecha,'forma',forma,'monto',monto,'adelanto',adelanto,'saldo',0,'referencia',referencia,'foto',foto,'nota',nota,'usos',null) order by fecha desc, id),'[]') from pagos_proveedor"))}
    if n == 'poner_foto_pagos': return poner(a['p_pagos'], a['p_foto'])
    if n == 'quitar_pago_proveedor': return json.loads(sql(f"select quitar_pago_proveedor('{a['p_id']}', {str(a['p_borrar']).lower()})"))
def poner(ids, f): return json.loads(sql(f"select poner_foto_pagos('{{{','.join(ids)}}}', {'null' if f is None else chr(39) + f + chr(39)})"))
def subir(f): sql(f"insert into storage.objects values ('comprobantes', '{f}')")
fotos = lambda: json.loads(sql("select json_agg(foto order by id) from pagos_proveedor"))
res = []
def ok(n, c, i=''): res.append(bool(c)); print(('OK    ' if c else 'FALLA ') + n + ('' if c else ' -> ' + str(i)[:500]))
def prueba_base():
    print('--- base'); r = base(); ok('Se instala dos veces y la revisión sale bien', r == '1|t', r); datos()
    A, B = f'{U(50)}/1766900000000.jpg', f'{U(51)}/1766900000001.jpg'; subir(A); subir(B)
    antes = sql('select md5(string_agg(id::text||monto||fecha||tienda_id,$$,$$ order by id)) from pagos_proveedor')
    ok('Una foto en varios pagos', poner([U(1), U(2), U(1)], A)['pagos'] == 2 and fotos() == [A, A, None, None, None], fotos())
    ok('Repetir no daña', poner([U(1), U(2)], A) == {'ok': True, 'pagos': 2, 'sobran': []})
    ok('Cambiar en uno conserva la compartida', poner([U(1)], B)['sobran'] == [] and fotos()[:2] == [B, A]); ok('Al dejar de usarse, sobra', poner([U(2)], B)['sobran'] == [A])
    r = json.loads(sql(f"select quitar_pago_proveedor('{U(1)}')")); ok('Deshacer un pago no borra la foto del otro', r == {'ok': True, 'foto': None}, r)
    r = json.loads(sql(f"select quitar_pago_proveedor('{U(2)}')")); ok('Deshacer el último sí la regresa', r['foto'] == B, r)
    ok('Foto que no se subió', poner([U(3)], f'{U(52)}/1766900000002.jpg')['motivo'] == 'foto_no_guardada'); ok('Sin foto o ruta rara', poner([U(3)], None)['motivo'] == poner([U(3)], '../x.jpg')['motivo'] == 'foto_no_guardada')
    ok('Pago que no existe: no cambia ninguno', poner([U(3), U(77)], B)['motivo'] == 'pagos_cambiaron' and fotos()[0] is None); ok('Sin pagos', poner([], B)['motivo'] == 'sin_pagos')
    sql('update yo set dueno = false'); ok('Solo el propietario', poner([U(3)], B)['motivo'] == 'sin_permiso' and fotos()[0] is None)
    ok('Permisos: anon no, con sesión sí', sql("select has_function_privilege('anon','poner_foto_pagos(uuid[],text)','execute'), has_function_privilege('authenticated','poner_foto_pagos(uuid[],text)','execute')") == 'f|t')
    datos(); subir(A); poner([U(1), U(2), U(3), U(4), U(5)], A); ok('Montos, fechas y tiendas intactos', antes == sql('select md5(string_agg(id::text||monto||fecha||tienda_id,$$,$$ order by id)) from pagos_proveedor'))
async def main():
    prueba_base()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        q = await b.new_page(viewport={'width': 3000, 'height': 4000}); await q.set_content('<h1 style="font-size:200px">Tickets de prueba</h1>'); await q.screenshot(path='/tmp/fp_foto.jpg', type='jpeg'); await q.close()
        open('/tmp/fp_malo.jpg', 'w').write('no es foto')
        for nom, vp in (('celular', {'width': 390, 'height': 844}), ('pc', {'width': 1366, 'height': 900})):
            print('---', nom); datos(); errores = []; pg = await b.new_page(viewport=vp)
            await pg.add_init_script(FALSO); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'blob:', 'data:')) else r.abort())
            await pg.goto((RAIZ / 'caja/panel.html').as_uri()); await pg.wait_for_timeout(500); pg.on('pageerror', lambda e: errores.append(str(e)))
            await pg.expose_function('baseLocal', rpc); await pg.expose_function('subirLocal', subir); await pg.evaluate(NUBE)
            await pg.evaluate("""() => { const otra = window.rpc; window.SUBIDAS = []; window.BORRADAS = []; window.confirm = () => true;
              window.rpc = async (n, a = {}) => { if (n === 'poner_foto_pagos' && window.SINPASO) return { ok: false, motivo: 'error_sistema', texto: 'Could not find the function' };
                if (n === 'poner_foto_pagos' && window.SINRED) return { ok: false, motivo: 'error_red' };
                return ['creditos_panel', 'poner_foto_pagos', 'quitar_pago_proveedor'].includes(n) ? await baseLocal(n, a) : n === 'entregas_bees' ? { ok: true, entregas: [] } : otra(n, a); };
              sb.storage.from = c => ({ upload: async (r, bl) => { if (window.FOTOFALLA) return { error: { message: 'x' } }; const i = await createImageBitmap(bl); SUBIDAS.push([c, r, bl.size, i.width, i.height]); await subirLocal(r); return { error: null }; },
                remove: async r => { BORRADAS.push(...r); return {}; }, createSignedUrl: async r => ({ data: { signedUrl: 'data:image/gif;base64,R0lGODlhAQABAAAAACw=' } }) }); }""")
            t = lambda s='#contenido': pg.inner_text(s)
            async def listo(n=500): await pg.wait_for_timeout(n)
            await pg.evaluate("ir('creditos')"); await listo()
            ok('Los 5 pagos traen Agregar foto', await pg.locator('[data-crfa]').count() == 5 and await pg.locator('[data-crf]').count() == 0)
            await pg.click(f'[data-crfa="{U(1)}"]'); await listo()
            ok('Solo salen los de esa tienda, con el elegido marcado', await pg.locator('#cfPagos input').count() == 4 and await pg.locator('#cfPagos input:checked').count() == 1 and '6,799' not in await t('#cfPagos'))
            await pg.click('#cfOk'); ok('Pide la foto', 'Elige la foto' in await t('#cfMsg')); await pg.set_input_files('#cfFoto', '/tmp/fp_malo.jpg'); await pg.click('#cfOk'); await listo(); ok('Archivo que no es foto', 'sea una foto' in await t('#cfMsg') and await pg.is_enabled('#cfOk'))
            await pg.set_input_files('#cfFoto', '/tmp/fp_foto.jpg'); await pg.uncheck(f'#cfPagos input[value="{U(1)}"]'); await pg.click('#cfOk'); ok('Pide marcar un pago', 'al menos un pago' in await t('#cfMsg'))
            await pg.check(f'#cfPagos input[value="{U(1)}"]'); await pg.check(f'#cfPagos input[value="{U(2)}"]'); ok('Suma lo marcado', '2 pagos · $19,500.00' in await t('#cfQueda'), await t('#cfQueda')); await pg.screenshot(path=f'/tmp/fp_form_{nom}.png')
            await pg.evaluate("window.FOTOFALLA = true"); await pg.click('#cfOk'); await listo(900); ok('Si no sube, avisa y no guarda', 'No se pudo subir' in await t('#cfMsg') and fotos() == [None] * 5); await pg.evaluate("window.FOTOFALLA = false; window.SINPASO = true")
            await pg.click('#cfOk'); await listo(900); ok('Sin el paso 94 lo dice', 'paso 94' in await t('#cfMsg')); await pg.evaluate("window.SINPASO = false; window.SINRED = true"); await pg.click('#cfOk'); await listo(); ok('Sin internet conserva lo marcado', await pg.locator('#cfPagos input:checked').count() == 2 and await pg.is_enabled('#cfOk'))
            await pg.evaluate("window.SINRED = false"); await pg.click('#cfOk'); await listo(900); s = await pg.evaluate('SUBIDAS')
            ok('Se guarda en los dos y se subió una sola vez', 'Foto guardada en 2 pagos' in await t() and len(s) == 1 and fotos()[:2] == [s[0][1]] * 2, (s, fotos())); ok('Tamaño legible y menor a 5 MB', s[0][0] == 'comprobantes' and s[0][3:] == [1800, 2400] and s[0][2] < 5e6, s)
            ok('Dos con Ver foto', await pg.locator('[data-crf]').count() == 2); await pg.click(f'[data-crf="{U(2)}"]'); await listo(200); ok('Ver foto la abre', await pg.evaluate("document.body.lastElementChild.querySelector('img') !== null")); await pg.evaluate("document.body.lastElementChild.click()")
            await pg.evaluate("document.querySelector('.cr-pago').scrollIntoView()"); await pg.screenshot(path=f'/tmp/fp_lista_{nom}.png')
            await pg.click(f'[data-crq="{U(1)}"]'); await listo(700); ok('Deshacer uno no borra la foto compartida', await pg.evaluate('BORRADAS') == [] and fotos()[0] == s[0][1])
            await pg.click(f'[data-crfa="{U(2)}"]'); await listo(); ok('Cambiar foto', 'Cambiar foto' in await t('#crForm')); await pg.set_input_files('#cfFoto', '/tmp/fp_foto.jpg'); await pg.click('#cfOk'); await listo(900); ok('Al cambiarla se borra la anterior', await pg.evaluate('BORRADAS') == [s[0][1]] and fotos()[0] != s[0][1])
            ok('Nada se sale del ancho', await pg.evaluate('document.documentElement.scrollWidth <= innerWidth')); ok('Sin errores de JS', not errores, errores)
        await b.close()
    print(f'{sum(res)}/{len(res)}'); sys.exit(not all(res))
asyncio.run(main())
