"""Ver la foto del ticket en Recepción (paso 95). Panel en Chrome contra un Postgres LOCAL chico (base 'vertk', se arma sola).
python3 pruebas/ver_ticket.py RUTA/95_ver_ticket_recepcion.sql   → fotos en /tmp/vt_*.png"""
import asyncio, base64, json, subprocess, sys, re, pathlib
from playwright.async_api import async_playwright
RAIZ = pathlib.Path(__file__).resolve().parent.parent
src = (RAIZ / 'pruebas/paquete_a.py').read_text(encoding='utf-8')
FALSO = re.search(r"FALSO_SUPABASE = '''(.*?)'''", src, re.S).group(1); NUBE = re.search(r"NUBE = r'''(.*?)'''", src, re.S).group(1)
def sql(q, bd='vertk'):
    r = subprocess.run(['su', 'postgres', '-c', f'psql -qAt -v ON_ERROR_STOP=1 -d {bd}'], input=q, capture_output=True, text=True)
    if r.returncode: raise Exception(r.stderr)
    return r.stdout.strip()
U = lambda n: f'00000000-0000-4000-8000-{n:012d}'
res = []
def ok(n, v, d=''): res.append(bool(v)); print('✔' if v else '✘', n, '' if v else d)
A, B, C = f'1/{U(1)}/1766900000001.jpg', f'1/{U(1)}/1766900000002.jpg', f'1/{U(2)}/1766900000003.jpg'
def base():
    sql('drop database if exists vertk', 'postgres'); sql('create database vertk', 'postgres')
    sql(f"""do $$ begin create role anon; exception when duplicate_object then null; end $$; do $$ begin create role authenticated; exception when duplicate_object then null; end $$;
      create schema storage; create table storage.objects (bucket_id text, name text); alter table storage.objects enable row level security;
      create table yo (dueno boolean, permiso boolean); insert into yo values (true, true);
      create table empleados (id uuid, nombre text); insert into empleados values ('{U(90)}', 'JOSE MANUEL');
      create function es_dueno() returns boolean language sql stable security definer as 'select dueno from public.yo';
      create function mi_empleado() returns empleados language sql stable as 'select * from empleados limit 1';
      create function puede(t text) returns boolean language sql stable as 'select permiso from yo';
      create function dia_campeche(t timestamptz) returns date language sql immutable as $$ select (t at time zone 'America/Merida')::date $$;
      create table tiendas (id smallint, nombre text); insert into tiendas values (1, 'SAN JOSE'), (2, 'PIONEROS');
      create table cajas (id smallint, nombre text); create table proveedores (id uuid, nombre text); insert into proveedores values ('{U(80)}', 'SABRITAS');
      create table productos (id uuid, nombre text, codigo_barras text, piezas_por_caja int); insert into productos values ('{U(70)}', 'PAPAS', '750', 10);
      create table recepciones (id uuid primary key, folio bigint, tienda_id smallint, proveedor_id uuid, ticket text, tipo text, empleado_id uuid, caja_id smallint, notas text, creado_en timestamptz default now(), fotos text[] not null default '{{}}');
      create table recepcion_renglones (recepcion_id uuid, producto_id uuid, piezas int, rotos int, costo_unitario numeric);
      insert into recepciones (id, folio, tienda_id, proveedor_id, ticket, tipo, empleado_id, fotos) values
        ('{U(1)}', 21, 1, '{U(80)}', 'T-1', 'compra', '{U(90)}', array['{A}','{B}']), ('{U(2)}', 22, 1, '{U(80)}', 'T-2', 'compra', '{U(90)}', array['{C}']), ('{U(3)}', 23, 1, '{U(80)}', 'T-3', 'compra', '{U(90)}', '{{}}');
      insert into recepcion_renglones select id, '{U(70)}', 10, 0, 12.5 from recepciones;
      insert into storage.objects values ('tickets-proveedor', '{A}'), ('tickets-proveedor', '{C}'), ('otro', 'x.jpg');
      grant usage on schema storage to authenticated, anon; grant select, insert, delete, update on storage.objects to authenticated, anon;""")
    paso = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'); sql(paso); sql(paso)
def lista(): return json.loads(sql("select lista_recepciones(current_date - 2, current_date + 2, null)"))
def prueba_base():
    base(); f = {x['folio']: x['fotos'] for x in lista()['recepciones']}
    ok('El paso corre dos veces y trae las fotos', f == {21: [A, B], 22: [C], 23: []}, f)
    ve = lambda rol='authenticated': sql(f"set role {rol}; select count(*) from storage.objects")
    ok('El propietario ve las fotos de tickets y nada de otros almacenes', ve() == '2', ve()); ok('Sin sesión no se ve nada', ve('anon') == '0')
    try: sql(f"set role authenticated; insert into storage.objects values ('tickets-proveedor', 'z')"); ok('No abre permiso de subir', False)
    except Exception as e: ok('No abre permiso de subir', 'row-level security' in str(e), e)
    sql("set role authenticated; delete from storage.objects"); ok('No abre permiso de borrar', sql('select count(*) from storage.objects') == '3')
    sql('update yo set dueno = false'); r = lista(); ok('El encargado ve la lista igual, sin fotos', len(r['recepciones']) == 3 and all(x['fotos'] == [] for x in r['recepciones']) and r['recepciones'][0]['renglones'][0]['piezas'] == 10)
    ok('Y no puede abrir la foto', ve() == '0'); sql('update yo set permiso = false'); ok('Sin permiso, nada', lista() == {'ok': False, 'motivo': 'sin_permiso'}); sql('update yo set dueno = true, permiso = true')
    ok('Permisos de la función', sql("select has_function_privilege('anon','lista_recepciones(date,date,smallint)','execute'), has_function_privilege('authenticated','lista_recepciones(date,date,smallint)','execute')") == 'f|t')
async def main():
    prueba_base()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        q = await b.new_page(viewport={'width': 700, 'height': 3500}); await q.set_content('<body style="background:#fff;font:26px monospace">' + ''.join(f'<p>RENGLON {i} ....... $12.50</p>' for i in range(55)))
        foto = 'data:image/jpeg;base64,' + base64.b64encode(await q.screenshot(type='jpeg')).decode(); await q.close()
        async def rpc(n, a): return lista()
        for nom, vp in (('celular', {'width': 390, 'height': 844}), ('pc', {'width': 1366, 'height': 900})):
            print('---', nom); errores = []; pg = await b.new_page(viewport=vp)
            await pg.add_init_script(FALSO); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'blob:', 'data:')) else r.abort())
            await pg.goto((RAIZ / 'caja/panel.html').as_uri()); await pg.wait_for_timeout(500); pg.on('pageerror', lambda e: errores.append(str(e)))
            await pg.expose_function('baseLocal', rpc); await pg.evaluate(NUBE)
            await pg.evaluate("""foto => { const otra = window.rpc; window.PEDIDAS = [];
              window.rpc = async (n, a = {}) => n === 'lista_recepciones' ? await baseLocal(n, a) : n === 'inv_existencias' ? { ok: true, es_dueno: true, tiendas: [{ id: 1, nombre: 'SAN JOSE' }], productos: [], existencias: [] }
                : n === 'rep_filtros' ? { ok: true, sucursales: [{ id: 1, nombre: 'SAN JOSE' }], cajas: [], cajeros: [], departamentos: [] } : otra(n, a);
              sb.storage.from = c => ({ createSignedUrls: async r => { PEDIDAS.push([c, r]); if (window.SINRED) throw new Error('red'); if (window.NOHAY) return { data: r.map(() => ({ error: 'x', signedUrl: null })) };
                return { data: r.map((_, i) => window.FALTA && i ? { error: 'x', signedUrl: null } : { signedUrl: foto }) }; } }); }""", foto)
            t = lambda s='#contenido': pg.inner_text(s)
            async def listo(n=500): await pg.wait_for_timeout(n)
            await pg.evaluate("I.tienda = 1; R.pestana = 'lista'; F.sucursales = null; $('contenido').innerHTML = '<div id=rcCuerpo></div>'; listaRecepciones()"); await listo(900)
            bs = pg.locator('[data-vtk]'); ok('Botón solo en las que tienen foto', await bs.count() == 2 and await pg.locator('[data-imp]').count() == 3, await t())
            n2 = [i for i in range(2) if '(2)' in await bs.nth(i).inner_text()]; ok('Dice cuántas fotos', len(n2) == 1); dos, una = bs.nth(n2[0]), bs.nth(1 - n2[0]); await pg.screenshot(path=f'/tmp/vt_lista_{nom}.png')
            c = await dos.bounding_box(); ok('El botón se ve sin deslizar', c['x'] >= 0 and c['x'] + c['width'] <= vp['width'], c); await dos.click(); await listo(); v = '#visorTicket'; ok('Abre las del almacén de tickets', await pg.evaluate('PEDIDAS[0]') == ['tickets-proveedor', [A, B]] and '1 de 2' in await t(v)); await pg.screenshot(path=f'/tmp/vt_visor_{nom}.png')
            ok('Ticket largo: llena el ancho y se desliza', await pg.evaluate("(() => { const m = document.querySelector('#visorTicket [data-m]'), i = m.querySelector('img'); return m.scrollHeight > m.clientHeight * 1.5 && i.clientWidth >= Math.min(900, m.clientWidth) - 20 && m.scrollWidth <= m.clientWidth + 1; })()"))
            await pg.click(v + ' [data-v="1"]'); ok('Siguiente', '2 de 2' in await t(v)); a1 = await pg.evaluate("document.querySelector('#visorTicket img').clientWidth"); await pg.click(v + ' img', position={'x': 60, 'y': 200}); ok('Al tocarla se agranda', await pg.evaluate("document.querySelector('#visorTicket img').clientWidth") > a1 * 1.3)
            await pg.click(v + ' [data-x]'); ok('Cerrar', await pg.locator(v).count() == 0)
            await una.click(); await listo(); ok('Una foto: sin flechas', await pg.locator(v + ' [data-v]').count() == 0); await pg.keyboard.press('Escape'); ok('Esc cierra', await pg.locator(v).count() == 0)
            await pg.evaluate('window.SINRED = true'); await una.click(); await listo(); ok('Sin internet avisa', 'Revisa el internet' in await t('#rlMsg') and await una.is_enabled() and await pg.locator(v).count() == 0)
            await pg.evaluate('window.SINRED = false; window.NOHAY = true'); await una.click(); await listo(); ok('Foto que ya no está', 'No se encontró' in await t('#rlMsg'))
            await pg.evaluate('window.NOHAY = false; window.FALTA = true'); await dos.click(); await listo(); ok('Si falta una, abre la otra y avisa', 'Faltan 1 de las 2' in await t('#rlMsg') and await pg.locator(v).count() == 1); await pg.keyboard.press('Escape')
            ok('Sin errores de JS', not errores, errores)
        await b.close()
    print(f'{sum(res)}/{len(res)}'); sys.exit(not all(res))
asyncio.run(main())
