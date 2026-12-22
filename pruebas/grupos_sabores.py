"""Pruebas del paso 86 (grupos de sabores, versión 1.18.0): la CAJA de verdad contra las funciones de la NUBE en un Postgres local.

  1  La caja y la nube cobran lo mismo en cientos de carritos al azar (promoción de grupo, promociones normales, kits)
  2  La venta guardada en la computadora (precio_caja / mezcla_caja) queda igual en la nube
  3  Devoluciones al azar, seguidas: la caja dice lo mismo que la nube y el cliente siempre termina pagando lo que vale lo que se queda
  4  Inventario por sabor, kit con sabor a elegir, grupos, reemplazo de promociones, revisión nocturna y permisos
Necesita una base local 't' con la estructura de Supabase y el paso 86 (nunca se corre en la base real).
Uso:  python3 pruebas/grupos_sabores.py        Variables: BASE (conexión), CHROME (ejecutable)
"""
import asyncio, json, os, random, sys, uuid, datetime
import psycopg2, psycopg2.extras
AQUI = os.path.dirname(os.path.abspath(__file__))
base = open(os.path.join(AQUI, 'situaciones_dificiles.py'), encoding='utf-8').read()
FALSO = base[base.index("FALSO_SUPABASE = r'''") + 21:]; FALSO = FALSO[:FALSO.index("'''")]
CHROME = os.environ.get('CHROME', '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
if not os.path.exists(CHROME): CHROME = '/usr/bin/google-chrome'
con = psycopg2.connect(os.environ.get('BASE', 'postgresql://postgres:postgres@localhost/t')); cur = con.cursor()
mal = 0; hechas = 0
def ok(nombre, cond, info=''):
    global mal, hechas
    hechas += 1; mal += not cond
    print('✔' if cond else '✘', nombre, '' if cond else info)
def q(sql, *a):
    cur.execute(sql, a); r = cur.fetchone(); return r[0] if r else None
def filas(sql, *a):
    cur.execute(sql, a); c = [d[0] for d in cur.description]; return [dict(zip(c, r)) for r in cur.fetchall()]
J = lambda x: json.dumps(x, default=str)
f2 = lambda x: round(float(x), 2)

DUENO, CAJA = str(uuid.uuid4()), str(uuid.uuid4())
def soy(u): cur.execute("select set_config('prueba.uid', %s, false)", (u,))
def sembrar():
    # Todo pasa en una transacción que se deshace al final
    cur.execute("insert into tiendas (id, nombre, municipio) values (1, 'San José', 'Tenabo'), (2, 'Pioneros', 'Hecelchakán')")
    cur.execute("insert into configuracion (tienda_id, limite_retiro_seguridad) values (1, 90000000), (2, 90000000)")
    emp = q("insert into empleados (nombre, rol, auth_user_id, nip_hash) values ('Dueño', 'dueno', %s, extensions.crypt('1234', extensions.gen_salt('bf', 4))) returning id", DUENO)
    caj = q("insert into empleados (nombre, rol, tienda_id) values ('Cajero', 'cajero', 1) returning id")
    c = q("insert into cajas (tienda_id, nombre, numero, auth_user_id) values (1, 'Caja 1', 1, %s) returning id", CAJA)
    cur.execute("insert into clientes (nombre) values ('Público en general')")
    t = q("insert into turnos (caja_id, empleado_id, fondo_inicial) values (%s, %s, 500000) returning id", c, caj)
    P = {}
    def prod(k, nombre, precio, costo, env='Sin envase', ppc=24):
        P[k] = str(q("insert into productos (codigo_barras, nombre, costo, precio_venta, envase, piezas_por_caja) values (%s,%s,%s,%s,%s,%s) returning id", k, nombre, costo, precio, env, ppc))
    for k in ('CHAMOY', 'MANGO', 'PIÑA', 'TAJIN'): prod(k, 'VICKY ' + k, 26, 21.40)
    for k, pr in (('ROJA', 10), ('AZUL', 10), ('VERDE', 10)): prod(k, 'CUARTO ' + k, pr, 5, 'Normal', 24)
    prod('MODELO', 'MODELO ESPECIAL BOTE', 24, 19.03); prod('UVA', 'ELECTROLIT UVA', 25, 20.83); prod('COCO', 'ELECTROLIT COCO', 25, 20.83); prod('AGUA', 'AGUA', 12, 5)
    return dict(emp=str(emp), caj=str(caj), caja=c, turno=str(t), P=P)

CARGAR = r'''d => { S.estado = { tienda_id: 1, turno: { id: d.turno, empleado: 'x' }, configuracion: {} };
  d.prods.forEach(p => { if (d.kg.includes(p.id)) p.elige_sabor = true; });
  aplicarDatos([], d.prods, d.kits, [], d.promos, [{}], [{}]); S.lineas = []; }'''
async def cargar(pg, D):
    prods = filas("select id::text, codigo_barras, nombre, tipo_producto, precio_venta::float8, piezas_por_caja, envase, kit_padre::text, sabor_id::text from productos where activo")
    promos = filas("select id::text, producto_id::text, cantidad, precio::float8, inicio::text, fin::text, tienda_id, nombre, precios_tienda, promo_grupo::text from promociones where activa")
    for p in promos: p['inicio'] = p['inicio'].replace(' ', 'T'); p['fin'] = p['fin'].replace(' ', 'T'); p['inicio'] += ':00' if p['inicio'][-3] in '+-' else ''; p['fin'] += ':00' if p['fin'][-3] in '+-' else ''
    await pg.evaluate(CARGAR, dict(turno=D['turno'], prods=prods, promos=promos, kits=filas("select kit_id::text, producto_id::text, cantidad from kit_componentes"),
                                   kg=[x['kit_id'] for x in filas("select kit_id::text from kit_grupo")]))
CARRITO = r'''xs => { S.lineas = xs.map(x => { const p = S.porId.get(x.pid); return { producto_id: p.id, nombre: p.nombre, precio: Number(p.precio_venta), cantidad: x.c, sin_envase: x.s, unidad: piezasUnidad(p) }; });
  let cola = null; const e0 = encolar; const total = totalProductos();
  const rs = S.lineas.map(l => ({ producto_id: l.producto_id, cantidad: l.cantidad, sin_envase: l.sin_envase }));
  window.encolar = (t, d) => { cola = d; return true; };
  const r = cobrarSinInternet('x', { renglones: rs, total, prod: total, tarjeta: 0, recibido: 99999 });
  return Promise.resolve(r).then(() => { window.encolar = e0; return { total, rs, caja: cola && cola.renglones }; }); }'''
CUENTA = r'''({ v, lista }) => { v.renglones.forEach(r => { r.precio_unitario = Number(r.precio_unitario); });
  const m = new Map();
  for (const x of lista) { const r = v.renglones.find(y => y.id === x.id), ab = paqueteAbrible(v, r);
    if (!ab) { m.set(r.id, { r, q: x.n, quedan: 0, piezas: x.n }); continue; }
    const { q, quedan } = abrirPaquete({ piezas: x.n }, ab.ppu);
    m.set(r.id, { r, q, quedan, piezas: x.n, ...(quedan ? { pid: ab.pid, nombre: ab.nombre, precio: r2(S.porId.get(ab.pid).precio_venta) } : {}) }); }
  const sueltas = [...m.values()].some(x => x.quedan && v.renglones.some(s => s.producto_id === x.pid && s.piezas_por_unidad === 1 && !s.promocion_id
     && s.cantidad - s.cantidad_cancelada - (m.has(s.id) ? m.get(s.id).q : 0) > 0));
  return { sueltas, c: cuentaCancelacion(v, m), lista: [...m].map(([renglon_id, x]) => x.quedan ? { renglon_id, piezas: x.piezas, precio: x.precio } : { renglon_id, cantidad: x.q }) }; }'''
total_de = lambda ls: f2(sum(int(x['cantidad']) * float(x['precio']) for x in ls))
def venta_de(vid):
    v = filas("select id::text, estado, total::float8, total_productos::float8, pago_efectivo::float8, pago_tarjeta::float8, pago_premio::float8 from ventas where id = %s", vid)[0]
    v['renglones'] = filas("""select id::text, tipo, producto_id::text, descripcion, cantidad, precio_unitario::float8, importe::float8, cantidad_cancelada, piezas_sin_envase, piezas_por_unidad,
        promocion_id::text, por_cancelacion::text from venta_renglones where venta_id = %s order by id""", vid)
    v['ef_devuelto'] = float(q("select coalesce(sum(monto_efectivo),0) from cancelaciones where venta_id = %s", vid))
    d = filas("select monto::float8, estado from depositos_envase where venta_id = %s", vid); v['deposito'] = d[0] if d else None
    return v

async def main():
    random.seed(86)
    D = sembrar(); P = D['P']; soy(DUENO)
    ini, fin = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1), datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=300)
    def promo(pid, n, precio): return q("select guardar_promo(null, %s, null, %s, %s, '{}', %s, %s)", pid, n, precio, ini, fin)
    # ---- Antes de crear grupos ----
    for k in ('CHAMOY', 'MANGO', 'PIÑA', 'TAJIN'): assert promo(P[k], 2, 48)['ok']
    assert promo(P['MODELO'], 6, 125)['ok']
    r = q("select aplicar_promos(%s, 1::smallint)", J([dict(producto_id=P['MANGO'], cantidad=1), dict(producto_id=P['CHAMOY'], cantidad=1)]))
    ok('Sin grupo, dos sabores distintos se cobran como hoy ($52)', total_de(r) == 52, r)
    # ---- Grupos ----
    v4 = [P[k] for k in ('CHAMOY', 'MANGO', 'PIÑA')]
    g = q("select guardar_grupo(null, 'Vicky sabores', %s::uuid[])", v4); ok('Se crea el grupo', g['ok'], g)
    ok('Un producto no puede estar en dos grupos', q("select guardar_grupo(null, 'Otro', %s::uuid[])", [P['MANGO'], P['UVA']])['motivo'] == 'en_otro_grupo')
    ok('Un grupo lleva 2 o más', q("select guardar_grupo(null, 'Otro', %s::uuid[])", [P['UVA']])['motivo'] == 'grupo_minimo')
    pg_ = lambda rep, acepta=False, n=2, precio=48, pid=None, gid=None: q("select guardar_promo_grupo(%s, %s, '2 VICKY', %s, %s, '{\"2\": 47}', %s, %s, null, %s, %s)", pid, gid or g['id'], n, precio, ini, fin, acepta, rep)
    r = pg_(False); ok('Avisa que sustituye las promociones por sabor', r['motivo'] == 'sustituye_sueltas' and 'MANGO' in r['promos'], r)
    r = pg_(True, precio=40); ok('Avisa si queda bajo costo y NO cambia nada', r['motivo'] == 'bajo_costo' and q("select count(*) from promociones where activa and promo_grupo is null") == 5, r)
    r = pg_(True); ok('Se guarda la promoción del grupo', r['ok'] and r['sabores'] == 3, r); PGV = r['id']
    ok('Las de un solo sabor quedan desactivadas', q("select count(*) from promociones where activa and promo_grupo is null") == 2)
    ok('Ya no se encima una promoción suelta', promo(P['MANGO'], 3, 70)['motivo'] == 'se_empalma')
    r = q("select guardar_grupo(%s, 'Vicky sabores', %s::uuid[])", g['id'], v4 + [P['TAJIN']])
    ok('Un sabor nuevo entra solo a la promoción', r['ok'] and q("select count(*) from promociones where activa and promo_grupo = %s", PGV) == 4, r)
    cu = q("select guardar_grupo(null, 'Cuartos', %s::uuid[])", [P[k] for k in ('ROJA', 'AZUL', 'VERDE')])
    r = pg_(False, n=6, precio=55, gid=cu['id']); ok('Promoción con centavos disparejos (6 x $55)', r['ok'], r)
    # ---- Kit con sabor ----
    el = q("select guardar_grupo(null, 'Electrolit', %s::uuid[])", [P['UVA'], P['COCO']])
    comp = J([dict(producto_id=P['MODELO'], cantidad=12)])
    kit = lambda precio, conf=False, kid=None, activo=True: q("select guardar_kit_grupo(%s, 'PACKSUERO', '12 MODELO + SUERO', 'kit', %s, %s, %s, %s, null, %s)", kid, precio, comp, el['id'], activo, conf)
    r = kit(249); ok('El kit avisa bajo costo contando el suero ($249.19)', r['motivo'] == 'bajo_costo' and f2(r['costo']) == 249.19, r)
    r = kit(265); K = r.get('id'); ok('Se crea el kit y uno por sabor', r['ok'] and q("select count(*) from productos where kit_padre = %s and activo", K) == 2 and f2(r['costo']) == 249.19, r)
    VUVA = str(q("select id from productos where kit_padre = %s and sabor_id = %s", K, P['UVA']))
    ok('Cada sabor trae 12 Modelo + 1 suero', filas("select producto_id::text p, cantidad c from kit_componentes where kit_id = %s order by cantidad", VUVA) == [dict(p=P['UVA'], c=1), dict(p=P['MODELO'], c=12)])
    r = kit(270, kid=K); cur.execute("insert into precios_tienda (producto_id, tienda_id, precio_venta) values (%s, 2, 268)", (K,))
    ok('Cambiar el precio (y el de Pioneros) cambia los sabores', f2(q("select precio_en(%s, 1::smallint)", VUVA)) == 270 and f2(q("select precio_en(%s, 2::smallint)", VUVA)) == 268)
    cur.execute("update productos set costo = 22 where id = %s", (P['UVA'],)); cur.execute("select recalcular_costo_kits(%s)", (P['UVA'],))
    ok('Cambia el costo del suero → cambia el del kit', f2(q("select costo from productos where id = %s", K)) == 250.36 and f2(q("select costo from productos where id = %s", VUVA)) == 250.36)
    cur.execute("update productos set activo = false where id = %s", (P['COCO'],)); ok('Sabor desactivado → ese kit ya no se vende', q("select count(*) from productos where kit_padre = %s and activo", K) == 1)
    cur.execute("update productos set activo = true where id = %s", (P['COCO'],)); ok('Y regresa al activarlo', q("select count(*) from productos where kit_padre = %s and activo", K) == 2)
    for f in ('admin_promociones()', 'cat_productos()', 'web_publica()', 'grupos_panel()', "_rc_configuracion(null)", '(select count(*) from _bajo_costo(null))'):
        try: q('select ' + f); ok('Funciona ' + f, True)
        except Exception as e: ok('Funciona ' + f, False, e); raise
    w = q('select web_publica()'); ok('En la página web sale una sola vez', len([x for x in w['promos'] if x['titulo'] == '2 VICKY' and x['tienda_id'] == 1]) == (2))   # Vicky y cuartos (mismo nombre en la prueba)
    ok('Ningún aviso falso del kit en la revisión', not [x for x in q('select _rc_configuracion(null)') if 'SUERO' in (x.get('producto') or '') and x['tipo'] == 'kit_mas_caro' and x['tienda'] == 'San José'], q('select _rc_configuracion(null)'))

    async with (__import__('playwright.async_api').async_api.async_playwright()) as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox']); pg = await b.new_page(viewport=dict(width=1280, height=800)); errs = []
        await pg.add_init_script(FALSO); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        await pg.goto('file://' + os.path.join(AQUI, '..', 'caja', 'index.html')); await pg.wait_for_timeout(300)
        pg.on('pageerror', lambda e: errs.append(str(e))); await cargar(pg, D); soy(CAJA)
        todos = [P[k] for k in P] + [VUVA]
        # 1 y 2: caja = nube
        d1 = d2 = 0; info = ''
        for i in range(400):
            xs = []
            for pid in random.sample(todos, random.randint(1, 7)):
                c = random.choice((1, 1, 1, 2, 3, 5, 7, 13)); env = pid in (P['ROJA'], P['AZUL'], P['VERDE'])
                xs.append(dict(pid=pid, c=c, s=random.randint(0, c) if env else 0))
            r = await pg.evaluate(CARRITO, xs); n = q("select aplicar_promos(%s, 1::smallint)", J(r['rs']))
            if total_de(n) != f2(r['total']) or sum(x['sin_envase'] for x in n) != sum(x['s'] for x in xs): d1 += 1; info = (xs, r['total'], n)
            l = q("select lineas_caja(%s)", J(r['caja'])); orden = lambda z: sorted((x['producto_id'], x['cantidad'], x['piezas'], float(x['precio']), x['sin_envase'], x.get('promocion_id') or '') for x in z)
            if not l or orden(l) != orden(n): d2 += 1; info = (xs, l, n)
        ok('400 carritos: la caja y la nube cobran lo mismo', d1 == 0, (d1, info)); ok('400 ventas guardadas en la computadora quedan igual en la nube', d2 == 0, (d2, info))
        # 3: devoluciones
        dif = inv = ex = rec = 0; info = info2 = ''
        for i in range(250):
            xs = [dict(producto_id=pid, cantidad=random.choice((1, 1, 2, 3, 4, 7)), sin_envase=0) for pid in random.sample([P[k] for k in P if k != 'AGUA'], random.randint(1, 6))]
            for x in xs:
                if x['producto_id'] in (P['ROJA'], P['AZUL'], P['VERDE']): x['sin_envase'] = random.randint(0, x['cantidad'])
            ex0 = dict((x['p'], x['c']) for x in filas("select producto_id::text p, cantidad c from existencias where tienda_id = 1"))
            r = q("select cobrar(%s, %s, null, 0, 90000)", D['turno'], J(xs)); assert r['ok'], r
            quedan = {x['producto_id']: x['cantidad'] for x in xs}; vid = r['venta_id']
            for vuelta in range(3):
                v = venta_de(vid); vivos = [z for z in v['renglones'] if z['tipo'] == 'producto' and z['cantidad'] > z['cantidad_cancelada']]
                if not vivos or v['estado'] == 'cancelada': break
                lista = [dict(id=z['id'], n=random.randint(1, (z['cantidad'] - z['cantidad_cancelada']) * z['piezas_por_unidad'])) for z in random.sample(vivos, random.randint(1, min(2, len(vivos))))]
                k = await pg.evaluate(CUENTA, dict(v=v, lista=lista))
                n = q("select cancelar_venta(%s, %s, %s, 'prueba', null, %s, '1234')", D['turno'], vid, J(k['lista']), D['emp'])
                if k['sueltas'] or n.get('motivo') == 'sueltas_primero':
                    rec += 1
                    if not (k['sueltas'] and n.get('motivo') == 'sueltas_primero'): dif += 1; info = (lista, k, n)
                    continue
                if not n['ok'] or f2(n['devolver_efectivo']) != f2(k['c']['efectivo']) or f2(n['deposito']) != f2(k['c']['deposito']): dif += 1; info = (v, lista, k, n); break
                for x in lista: z = next(z for z in vivos if z['id'] == x['id']); quedan[z['producto_id']] -= x['n']
                v = venta_de(vid); paga = f2(sum((z['cantidad'] - z['cantidad_cancelada']) * z['precio_unitario'] for z in v['renglones'] if z['tipo'] == 'producto'))
                vale = total_de(q("select aplicar_promos(%s, 1::smallint)", J([dict(producto_id=a, cantidad=c) for a, c in quedan.items() if c > 0]))) if any(quedan.values()) else 0
                if abs(paga - vale) > 0.05: inv += 1; info2 = (xs, lista, paga, vale, v)
                neto = f2(q("select total_productos - (select coalesce(sum(monto),0) from cancelaciones where venta_id = v.id) + (select total_depositos - coalesce((select monto from depositos_envase d where d.venta_id = v.id and d.estado = 'pendiente'), 0)) from ventas v where id = %s", vid))
                if abs(neto - paga) > 0.005: inv += 1; info2 = ('dinero', neto, paga, v)
            ex1 = dict((x['p'], x['c']) for x in filas("select producto_id::text p, cantidad c from existencias where tienda_id = 1"))
            if any(ex1.get(a, 0) - ex0.get(a, 0) != -c for a, c in quedan.items()): ex += 1
        ok('250 ventas con devoluciones seguidas: la caja dice lo mismo que la nube', dif == 0, (dif, info)); ok('El cliente termina pagando lo que vale lo que se queda', inv == 0, (inv, info2))
        ok('El inventario de cada sabor cuadra', ex == 0, ex); print('   (pidió quitar primero las sueltas:', rec, 'veces)')
        # 4: kit y casos con nombre
        r = q("select cobrar(%s, %s, null, 0, 90000)", D['turno'], J([dict(producto_id=str(K), cantidad=1)])); ok('El kit sin sabor no se cobra', r.get('motivo') == 'elige_sabor', r)
        a = [q("select coalesce(sum(cantidad),0) from existencias where producto_id = %s", P[k]) for k in ('MODELO', 'UVA', 'COCO')]
        r = q("select cobrar(%s, %s, null, 0, 90000)", D['turno'], J([dict(producto_id=VUVA, cantidad=2)])); d = [q("select coalesce(sum(cantidad),0) from existencias where producto_id = %s", P[k]) for k in ('MODELO', 'UVA', 'COCO')]
        ok('2 kits de Uva: $540, descuenta 24 Modelo y 2 de Uva', f2(r['total']) == 540 and [int(y - x) for x, y in zip(a, d)] == [-24, -2, 0], (r, a, d))
        r = q("select cobrar(%s, %s, null, 0, 90000)", D['turno'], J([dict(producto_id=P['MANGO'], cantidad=1), dict(producto_id=P['CHAMOY'], cantidad=1)]))
        ok('Mango + Chamoy = $48 y el ticket lo dice', f2(r['total']) == 48 and 'sabores combinados' in r['renglones'][0]['nombre'], r)
        rc = [x for x in filas("select x from (select jsonb_array_elements(to_jsonb(z)->'p') x from (select 1) z) y")] if False else None
        cur.execute("select pg_get_function_result('_rc_calcular_base(date,smallint)'::regprocedure)")
        rv = q("select _rc_calcular_base((now() at time zone 'America/Merida')::date, 1::smallint)::jsonb"); txt = J(rv)
        malos = [x for x in (rv.get('problemas') or rv.get('hallazgos') or []) if x.get('tipo') in ('precio', 'promo_ajena', 'suma', 'renglon', 'cancelacion')] if isinstance(rv, dict) else [1]
        ok('La revisión nocturna no marca errores falsos en esas ventas', not malos and 'mal cobrados' not in txt and 'precio distinto' not in txt, (list(rv) if isinstance(rv, dict) else rv, malos[:3]))
        cur.execute("savepoint s"); vid = r['venta_id']; cur.execute("update venta_renglones set precio_unitario = 26, importe = 26, promocion_id = null where venta_id = %s", (vid,)); cur.execute("update ventas set total = 52, total_productos = 52, pago_efectivo = 52 where id = %s", (vid,))
        ok('Pero sí avisa si no se combinaron', 'mal cobrados' in J(q("select _rc_calcular_base((now() at time zone 'America/Merida')::date, 1::smallint)::jsonb"))); cur.execute("rollback to s")
        soy(DUENO)
        ok('Se desactiva y activa la promoción completa', q("select cambiar_promo_grupo(%s, null, false)", PGV)['ok'] and q("select count(*) from promociones where activa and promo_grupo = %s", PGV) == 0 and q("select cambiar_promo_grupo(%s, null, true)", PGV)['ok'] and q("select count(*) from promociones where activa and promo_grupo = %s", PGV) == 4)
        r = pg_(False, precio=49, pid=PGV); ok('Editar cambia todos los sabores', r['ok'] and q("select count(*) from promociones where precio = 49 and promo_grupo = %s", PGV) == 4, r)
        ok('No se borra un grupo en uso', q("select borrar_grupo(%s)", g['id'])['motivo'] == 'grupo_en_uso')
        soy(CAJA); ok('La caja no puede cambiar grupos', q("select guardar_grupo(null, 'X', %s::uuid[])", v4)['motivo'] == 'sin_permiso'); soy(DUENO)
        # Pantalla: elegir sabor
        await cargar(pg, D)
        await pg.evaluate("k => { document.querySelectorAll('.pantalla').forEach(x => x.classList.remove('activa')); $('pVenta').classList.add('activa'); agregar(S.porId.get(k), 2); }", str(K)); await pg.wait_for_timeout(150)
        await pg.screenshot(path='/tmp/sabor_elegir.png')
        await pg.fill('#saScan', 'AGUA'); await pg.press('#saScan', 'Enter'); ok('Un producto que no es del kit se rechaza', 'no es de los sabores' in await pg.inner_text('#saMsg'))
        await pg.fill('#saScan', 'UVA'); await pg.press('#saScan', 'Enter'); await pg.wait_for_timeout(100); t2 = await pg.inner_text('#modal')
        await pg.click('#saLista button:first-child'); await pg.wait_for_timeout(100)
        ok('Escanear Uva y tocar Coco: un kit de cada uno', 'Kit 2 de 2' in t2 and await pg.evaluate("S.lineas.map(l => l.nombre + l.cantidad).join()") == '12 MODELO + SUERO (ELECTROLIT COCO)1,12 MODELO + SUERO (ELECTROLIT UVA)1', await pg.evaluate("S.lineas.map(l => l.nombre + l.cantidad).join()"))
        ok('En el buscador sale un solo kit', await pg.evaluate("buscarEnCatalogo('suero').map(p => p.nombre).join()") == '12 MODELO + SUERO')
        await pg.evaluate("p => { S.lineas = []; p.forEach(x => agregar(S.porId.get(x))); }", [P['MANGO'], P['CHAMOY'], P['PIÑA']]); await pg.wait_for_timeout(150); await pg.screenshot(path='/tmp/sabor_carrito.png')
        ok('En pantalla: 3 sabores = $75 (2 x $49 + $26)', await pg.evaluate("totalProductos()") == 75, await pg.evaluate("totalProductos()"))
        # Ventana de devolución (con y sin internet)
        r = q("select cobrar(%s, %s, null, 0, 90000)", D['turno'], J([dict(producto_id=P['MANGO'], cantidad=1), dict(producto_id=P['CHAMOY'], cantidad=1)])) if soy(CAJA) is None else None
        v = venta_de(r['venta_id']); v['folio'] = 1
        for si in (False, True):
            await pg.evaluate("({ v, si }) => { v.renglones.forEach(r => r.precio_unitario = Number(r.precio_unitario)); S.empleados = []; window.corteXSinInternet = () => null; cancelarVenta(v, v.renglones, si); }", dict(v=v, si=si)); await pg.locator('.caq').first.fill('1'); await pg.wait_for_timeout(100)
            t = await pg.inner_text('#caCuenta')
            ok('Devolver 1 de 2 combinadas: la otra queda a $26 y se devuelven $23' + (' (sin internet)' if si else ''), 'precio individual' in t and '$26.00' in t and '$23.00' in t, t)
            if si: await pg.fill('#caCausa', 'x'); await pg.click('#caOk'); await pg.wait_for_timeout(150); ok('Sin internet pide esperar o cancelar completa', 'se necesita internet' in await pg.inner_text('#caMsg'), await pg.inner_text('#caMsg'))
            else: await pg.screenshot(path='/tmp/sabor_devolver.png')
        ok('Sin errores en la pantalla', not errs, errs); await b.close()
    con.rollback(); print(f'{hechas - mal}/{hechas}'); sys.exit(bool(mal))
asyncio.run(main())
