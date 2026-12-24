"""1.18.0 (paso 87): IEPS de 8% por producto, comparado con el del ticket. Tickets reales de Sabritas (San José 23 dic), Barcel (23 dic) y La Lupita (11 dic).
La CAJA y el PANEL de verdad contra las funciones de la nube en un Postgres local 't' (estructura de Supabase + pasos 84 y 87, con el catálogo real). Nunca en la base real.
Todo pasa en una transacción que se deshace.  Uso: python3 pruebas/ieps_producto.py    Variables: BASE, CHROME"""
import os, random
AQUI = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(AQUI, 'pago_e_ingreso.py'), encoding='utf-8').read().split('async def main():')[0].split('"""', 2)[2])
SAB = [('7500478038664',4,17.44),('7500478043927',4,17.44),('7500478043941',3,17.44),('7500478044368',3,17.44),('7500478044221',5,17.44),('7501011123588',14,17.44),('7500478026036',3,17.44),
  ('7501011127012',4,17.44),('7501011111028',4,15.85),('7501011110335',4,15.85),('7501011112254',10,15.85),('7501011142299',3,15.85),('7501011143586',5,14.27),('7500478044115',3,14.27),
  ('7500478046034',3,14.27),('7500478046676',10,14.27),('7500478044146',2,19.82),('7500478045945',3,22.14),('7500478044320',5,22.14),('7500478044269',5,22.14),('7500478044474',5,22.14),
  ('7500478044290',4,22.14),('7500478044283',5,22.14),('7500478026555',3,15.85),('7500478028672',5,15.85),('7500478012756',2,15.85),('7500478037483',4,15.85),('7500478022168',4,15.85)]
BAR = [('CHIPS SAL 52 GR',8,17.11),('CHIPS FUEGO 52 GR',5,17.11),('CHIPOTLES QUESO 65 GR',2,14),('PAPAS TOREADAS HABANERO 45GR',2,14),('HOT NUTS FUEGO 115 GR',5,19.44),('KIYAKIS CLASICO 120G',6,15.56),
  ('GOLDEN NUTS ENCHILADOS 110 GR',7,19.44),('GOLDEN NUTS SALADOS LIMON DORADO LENTO',4,19.44),('KIYAKIS CLASICO 60 GR',7,11.67),('HOT NUTS ORIGINAL',5,19.44),('RUNNERS CHILE LIMON 72 GR',2,14),
  ('RUNNERS FUEGO 72 GR',5,14),('TOSTACHOS SABOR JALAPEÑO 75 GR',2,14),('GOLDEN NUTS ENCHILADO 78 GR',3,15.56),('GOLDEN SALADOS NUTS 100 GR',4,15.56),('HOT NUTS ORIGINAL 82GR 8874',4,15.56)]
LUP = [('VUALA CHOCHOLATE',24,17.13),('CHICHARRON PETUÑA 120G CON CHILE',1,46.30),('CHARRITOS 120GR C CHILE',2,25.93),('CHARRITOS 300G C/LATA',2,48.70),('CHICHARRON PETUÑA',3,28.70)]
r2 = lambda n: float(f'{n + 1e-9:.2f}')
async def main():
    D = sembrar(); soy(CAJA); cur.execute('update turnos set fondo_inicial = 90000')
    cur.execute("select id::text, codigo_barras, nombre, tipo_producto, precio_venta::float8, piezas_por_caja, envase, categoria, lleva_ieps from productos where activo"); cs = [c[0] for c in cur.description]; prods = [dict(zip(cs, r)) for r in cur.fetchall()]
    D['prods'] = prods; cur.execute("select nombre from proveedores where activo and not coalesce(es_otro, false) order by 1"); D['provs'] = [r[0] for r in cur.fetchall()]
    porN = {p['nombre']: p for p in prods}; porC = {p['codigo_barras']: p for p in prods}; T = D['turno']
    ok('Arranque: botanas marcadas; sopas, dulces, cerveza y refresco no', porN['TAKIS FUEGO 70 GR']['lleva_ieps'] and not porN['MARUCHAN CAMARON 64 G']['lleva_ieps'] and not porN['VUALA CHOCHOLATE']['lleva_ieps']
       and q("select count(*) from productos where lleva_ieps and categoria is not null and upper(categoria) <> 'SABRITAS'") == 0)
    n = [0]
    def pagar(prov, monto):
        n[0] += 1
        return q("insert into compras_proveedor (tienda_id, turno_id, proveedor_id, total, monto_de_caja, monto_de_caja_fuerte, empleado_id, tipo, folio_pago, ticket, estado_ingreso) values (1, %s, (select id from proveedores where nombre = %s), %s, %s, 0, %s, 'compra', %s, %s, 'pendiente') returning id::text", T, prov, monto, monto, D['caj'], 1000 + n[0], f'T{n[0]}')
    def ingresar(c, ren, total, ieps, **k): return llamar('ingresar_compra', dict(p_compra=c, p_turno=T, p_total_ticket=total, p_ieps=ieps, p_renglones=ren, **k))['data']
    R = lambda p, z, c: dict(producto_id=p['id'], piezas_ticket=z, piezas=z, costo=c)
    def costos(c): cur.execute("select p.nombre, rr.costo_unitario::float8 from recepcion_renglones rr join recepciones r on r.id = rr.recepcion_id join productos p on p.id = rr.producto_id where r.compra_id = %s", (c,)); return dict(cur.fetchall())
    # ---- Nube: tickets reales
    c = pagar('SABRITAS', 2433.07); r = ingresar(c, [R(porC[a], z, k) for a, z, k in SAB], 2433.07, 180.23); v = costos(c)
    ok('Sabritas 23 dic (28 productos, 129 piezas): cuadra', r['estado'] == 'conciliado', r); ok('  costos $18.84, $17.12, $15.41, $21.41 y $23.91', set(v.values()) == {18.84, 17.12, 15.41, 21.41, 23.91}, v)
    c = pagar('BARCEL', 1251.60); r = ingresar(c, [R(porN[a], z, k) for a, z, k in BAR], 1251.60, 92.72); v = costos(c); ok('Barcel 23 dic (71 piezas): cuadra', r['estado'] == 'conciliado' and v['CHIPS SAL 52 GR'] == 18.48, (r, v))
    esp = {a: r2(k * 1.08) for a, z, k in LUP}
    c = pagar('LA LUPITA', 748.20); r = ingresar(c, [R(porN[a], z, k) for a, z, k in LUP], 748.20, 55.42); ok('La Lupita 11 dic: 8% parejo aunque el chocolate no esté marcado', r['estado'] == 'conciliado' and costos(c) == esp, (r, costos(c)))
    # ---- Mezclado de verdad: algo que no lleva IEPS
    A, X = porN['TAKIS FUEGO 70 GR'], porN['MARUCHAN CAMARON 64 G']
    c = pagar('BARCEL', 1080 + 500); r = ingresar(c, [R(A, 50, 20), R(X, 50, 10)], 1580, 80); ok('Mezclado: solo lo marcado lleva IEPS', r['estado'] == 'conciliado' and costos(c) == {A['nombre']: 21.6, X['nombre']: 10}, (r, costos(c)))
    c = pagar('BARCEL', 500); r = ingresar(c, [R(A, 25, 20)], 500, 0); ok('Ticket sin IEPS aparte: el costo queda como viene', r['estado'] == 'conciliado' and costos(c) == {A['nombre']: 20}, (r, costos(c)))
    # ---- No cuadra el IEPS
    c = pagar('BARCEL', 520); r = ingresar(c, [R(A, 25, 20)], 520, 20); ok('IEPS distinto: pide explicación y no guarda', r.get('motivo') == 'hay_diferencia' and r['dif_ieps'] == -20 and r['ieps_calculado'] == 40 and not costos(c), r)
    r = ingresar(c, [R(A, 25, 20)], 520, 20, p_motivo='ieps'); ok('Con el motivo sí guarda y queda con diferencia', r['estado'] == 'con_diferencia' and float(q('select dif_ieps from compras_proveedor where id = %s', c)) == -20, r); cdif = c
    c = pagar('BARCEL', 540.99); r = ingresar(c, [R(A, 25, 20)], 540.99, 40.99); ok('99 centavos es redondeo', r['estado'] == 'conciliado', r)
    c = pagar('BARCEL', 541.01); r = ingresar(c, [R(A, 25, 20)], 541.01, 41.01); ok('$1.01 ya no', r.get('motivo') == 'hay_diferencia', r)
    # ---- Pago con productos (cajas 1.17.0)
    r = llamar('pago_proveedor', dict(p_turno=T, p_proveedor='LA LUPITA', p_renglones=[dict(producto_id=porN[a]['id'], cantidad=z, costo_unitario=k) for a, z, k in LUP], p_monto_caja=748.20, p_autoriza=D['due'], p_nip_autoriza='1234', p_ieps=55.42))['data']
    cur.execute("select p.nombre, (r.costo_unitario + r.ieps_unitario)::float8 from compra_renglones r join productos p on p.id = r.producto_id where compra_id = %s", (r.get('compra_id'),)); v = {a: r2(b) for a, b in cur.fetchall()}
    ok('Caja 1.17.0 con la base nueva: La Lupita paga lo mismo y ya sale 8%', r['ok'] and r['total'] == 748.2 and v == esp, (r, v))
    # ---- La marca
    soy(DUENO); i = porN['VUALA CHOCHOLATE']['id']; r = llamar('guardar_lleva_ieps', dict(p_productos=[i], p_valor=True)); ok('El propietario marca un producto', r['data'] == dict(ok=True, cambiados=1) and q('select lleva_ieps from productos where id = %s', i), r); llamar('guardar_lleva_ieps', dict(p_productos=[i], p_valor=False))
    soy(CAJA); ok('La caja no puede marcar', llamar('guardar_lleva_ieps', dict(p_productos=[i], p_valor=True))['data']['motivo'] == 'sin_permiso')
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME); pg = await b.new_page(viewport=dict(width=1280, height=800)); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); await pg.expose_function('pyNube', nube); await pg.add_init_script(FALSO + ";window.__nube = (n, a) => pyNube(n, JSON.parse(JSON.stringify(a || {})));")
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        await pg.goto('file://' + os.path.join(AQUI, '..', 'caja', 'index.html')); await pg.wait_for_timeout(300); errs.clear(); await pg.evaluate(PREP, D); await pg.wait_for_timeout(300)
        esp_ = lambda ms=300: pg.wait_for_timeout(ms); txt = lambda s='#modal': pg.inner_text(s)
        async def abrir_pago(c): await pg.evaluate("actualizarPorIngresar()"); await esp_(150); await pg.evaluate("id => abrirIngresoPago(P84.pagos.find(p => p.id === id))", c); await esp_()
        async def capturar(ren):
            for prod, z, k in ren:
                await pg.fill('#ipScan', prod['codigo_barras']); await pg.press('#ipScan', 'Enter'); await esp_(40)
                await pg.fill('#ipFilas tr[data-i="0"] [data-k="tk"]', str(z)); await pg.fill('#ipFilas tr[data-i="0"] [data-k="costo"]', str(k))
        # ---- CAJA
        c = pagar('SABRITAS', 2433.07); await abrir_pago(c); await capturar([(porC[a], z, k) for a, z, k in SAB]); await pg.fill('#ipTotal', '2433.07'); await esp_(80)
        t = await txt(); ok('Caja: enseña el costo con IEPS y dice cuánto debe ser', 'con IEPS 8%: $18.84' in t and 'debe ser como $180.23' in t, t[-600:])
        await pg.click('#ipOk'); await esp_(); ok('Caja: sin escribir el IEPS no deja terminar', 'Escribe el IEPS' in await txt('#ipMsg') and not costos(c), await txt('#ipMsg'))
        await pg.fill('#ipIeps', '165'); await esp_(80); ok('Caja: IEPS mal escrito, avisa al momento', 'El ticket dice $165.00 de IEPS y calculo $180.23' in await txt('#ipCuadra'), await txt('#ipCuadra')); await pg.screenshot(path='/tmp/ieps_1_mal.png')
        await pg.fill('#ipIeps', '180.23'); await esp_(80); t = await txt('#ipCuadra'); ok('Caja: IEPS bien, cuadra', 'es el 8%' in t and 'Cuadra con lo que se pagó' in t, t); await pg.screenshot(path='/tmp/ieps_2_bien.png')
        await pg.click('#ipOk'); await esp_(500); ok('Caja: guarda el ticket completo', 'Entraron 129 piezas' in await txt() and set(costos(c).values()) == {18.84, 17.12, 15.41, 21.41, 23.91}, await txt()); await pg.click('#modal button'); await esp_()
        c = pagar('LA LUPITA', 748.20); await abrir_pago(c); await capturar([(porN[a], z, k) for a, z, k in LUP]); await pg.fill('#ipIeps', '55.42'); await pg.fill('#ipTotal', '748.20'); await esp_(80); t = await txt()
        ok('Caja: La Lupita, el chocolate también con IEPS', 'con IEPS 8%: $18.50' in t and 'es el 8%' in t, t[-500:]); await pg.click('#ipOk'); await esp_(500); ok('Caja: La Lupita guardada con 8% parejo', costos(c) == esp, costos(c)); await pg.click('#modal button'); await esp_()
        # producto sin registrar que es dulce
        c = pagar('LA LUPITA', 108); await abrir_pago(c); await pg.fill('#ipScan', '7599999999001'); await pg.press('#ipScan', 'Enter'); await esp_(100); await pg.fill('#ipnNombre', 'chocolate nuevo'); await pg.select_option('#ipnDep', '2'); await pg.click('#ipnSi')
        await pg.fill('#ipFilas [data-k="tk"]', '10'); await pg.fill('#ipFilas [data-k="costo"]', '10'); await pg.fill('#ipIeps', '8'); await pg.fill('#ipTotal', '108'); await pg.click('#ipOk'); await esp_(500)
        cur.execute("select lleva_ieps, costo::float8, departamento_id from productos where codigo_barras = '7599999999001'"); v = cur.fetchone(); ok('Caja: dulce sin registrar queda marcado con IEPS y costo $10.80', v == (True, 10.8, None), v); await pg.click('#modal button'); await esp_()
        # ticket sin IEPS aparte: 0
        c = pagar('BARCEL', 200); await abrir_pago(c); await capturar([(A, 10, 20)]); await pg.fill('#ipIeps', '0'); await pg.fill('#ipTotal', '200'); await pg.click('#ipOk'); await esp_(500); ok('Caja: con 0 el costo queda como en el ticket', costos(c) == {A['nombre']: 20}, (costos(c), await txt())); await pg.click('#modal button'); await esp_()
        # de verdad cobró otro IEPS
        c = pagar('BARCEL', 210); await abrir_pago(c); await capturar([(A, 10, 20)]); await pg.fill('#ipIeps', '10'); await pg.fill('#ipTotal', '210'); await pg.click('#ipOk'); await esp_(500); ok('Caja: si no cuadra pregunta qué pasó', 'el 8% da $16.00' in await txt('#ipDif'), await txt('#ipDif'))
        await pg.select_option('#ipMotivo', 'ieps'); await pg.click('#ipOk'); await esp_(500); ok('Caja: con el motivo guarda y avisa', 'con diferencia' in await txt(), await txt()); await pg.click('#modal button'); await esp_()
        # ---- Pantalla = nube en 300 tickets al azar
        random.seed(8); norm = [x for x in prods if x['tipo_producto'] == 'normal']; malos = []
        for _ in range(300):
            ls = [(x, random.randint(1, 30), round(random.uniform(1, 60), 2)) for x in random.sample(norm, random.randint(1, 12))]; m = sum(z * k for x, z, k in ls if x['lleva_ieps']) * .08; to = sum(z * k for x, z, k in ls) * .08
            ie = r2(max(0, random.choice([m, to, m + random.uniform(-2, 2), to + random.uniform(-2, 2), 0]))); tot = r2(sum(z * k for x, z, k in ls) + ie)
            j = await pg.evaluate("([l, t]) => cuentaIeps(l, t)", [[dict(importe=z * k, lleva=x['lleva_ieps']) for x, z, k in ls], ie]); cur.execute('savepoint z'); c = pagar('BARCEL', tot); r = ingresar(c, [R(x, z, k) for x, z, k in ls], tot, ie); v = costos(c); cur.execute('rollback to savepoint z')
            if ie == 0: bien = r.get('estado') == 'conciliado' and all(abs(v[x['nombre']] - k) < .001 for x, z, k in ls)
            elif j['bien']: bien = r.get('estado') == 'conciliado' and all(abs(v[x['nombre']] - k * (1.08 if x['lleva_ieps'] or j['todos'] else 1)) < .0051 for x, z, k in ls)
            else: bien = r.get('motivo') == 'hay_diferencia' and abs(r['dif_ieps'] - j['dif']) < .011
            if not bien: malos.append((ie, m, to, j, r))
        ok('La pantalla y la nube hacen la misma cuenta (300 tickets al azar)', not malos, (len(malos), malos[:1])); ok('Caja sin errores de pantalla', not errs, errs)
        # ==== PANEL ====
        soy(DUENO); errs.clear(); cur.execute('savepoint panel'); base = open(os.path.join(AQUI, 'panel_ordenado.py'), encoding='utf-8').read(); FP = base.split("FALSO = '''")[1].split("'''")[0]; NP = base.split("NUBE = r'''")[1].split("'''")[0]
        def marcados(): cur.execute("select id::text from productos where lleva_ieps"); return [x[0] for x in cur.fetchall()]
        for nom, w in (('pc', 1280), ('cel', 390)):
            pp = await b.new_page(viewport=dict(width=w, height=900)); pp.on('pageerror', lambda e: errs.append(str(e))); await pp.expose_function('pyNube', nube); await pp.expose_function('pyMarcados', marcados); await pp.add_init_script(FP); await pp.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            await pp.goto('file://' + os.path.join(AQUI, '..', 'caja', 'panel.html')); await pp.wait_for_timeout(300); await pp.evaluate(NP)
            await pp.evaluate("""() => { const o = rpc, m = ['inv_existencias', 'registrar_recepcion', 'guardar_lleva_ieps', 'cat_productos', 'guardar_producto', 'pagos_con_diferencia', 'compras_por_ingresar', 'grupos_panel', 'productos_por_alta', 'precios_por_tienda', 'admin_promociones']; window.confirm = () => true;
              const f0 = sb.from ? sb.from.bind(sb) : null;
              sb.from = t => { let ie = false; const x = { select: () => x, order: () => x, eq: (c) => { if (c === 'lleva_ieps') ie = true; return x; }, not: () => x, limit: () => x, maybeSingle: () => x, range: () => x,
                then: (a, b) => (ie ? pyMarcados().then(l => ({ data: l.map(id => ({ id })), error: null })) : Promise.resolve({ data: [], error: null })).then(a, b) }; return x; };
              listaProveedores = async () => ['SABRITAS', 'LA LUPITA'];
              rpc = async (n, a = {}) => m.includes(n) ? (await pyNube(n, a)).data : o(n, a); }""")
            await pp.evaluate("entrarAlPanel(true)"); await pp.wait_for_timeout(300); await pp.evaluate("ir('recepcion')"); await pp.wait_for_timeout(700)
            async def add(cod, z, k=None):
                await pp.fill('[data-scan]', cod); await pp.press('[data-scan]', 'Enter'); await pp.wait_for_timeout(60); v = await pp.input_value('#rcCaptura tr[data-i="0"] [data-k="costo"]'); await pp.fill('#rcCaptura tr[data-i="0"] [data-k="piezas"]', str(z))
                if k is not None: await pp.fill('#rcCaptura tr[data-i="0"] [data-k="costo"]', str(k))
                return v
            if nom == 'pc':
                await pp.select_option('#rcProv', 'SABRITAS'); v = {k: await add(a, z) for a, z, k in SAB}; ok('Panel: propone el costo del ticket ya sin el IEPS', all(float(x) == k for k, x in v.items()), v)
                await pp.click('#rcGuardar'); await pp.wait_for_timeout(200); ok('Panel: pide el IEPS del ticket', 'debe ser como $180.23' in await pp.inner_text('#rcMsg'), await pp.inner_text('#rcMsg'))
                await pp.fill('#rcIeps', '180.23'); t = await pp.inner_text('#rcResumen'); ok('Panel: cuadra', 'El IEPS cuadra' in t and '$2,433.07' in t, t); await pp.screenshot(path='/tmp/ieps_3_panel.png', full_page=True)
                await pp.click('#rcIncl'); await pp.wait_for_timeout(80); ok('Panel: "ya viene en el precio" regresa el costo del catálogo', await pp.input_value('#rcCaptura tr[data-i="0"] [data-k="costo"]') == '17.12' and 'IEPS' not in await pp.inner_text('#rcResumen'), await pp.inner_text('#rcResumen')); await pp.click('#rcIncl'); await pp.fill('#rcIeps', '180.23')
                await pp.click('#rcGuardar'); await pp.wait_for_timeout(700); cur.execute("select rr.costo_unitario::float8, r.notas from recepciones r join recepcion_renglones rr on rr.recepcion_id = r.id where r.id = (select id from recepciones where compra_id is null order by folio desc limit 1)"); f = cur.fetchall()
                ok('Panel: guarda los 28 con su IEPS y no mueve el catálogo que ya estaba bien', len(f) == 28 and {x[0] for x in f} == {18.84, 17.12, 15.41, 21.41, 23.91} and 'IEPS del ticket $180.23' in f[0][1] and 'Costos:' not in await pp.inner_text('#rcCuerpo'), (f[:2], (await pp.inner_text('#rcCuerpo'))[:300]))
                # La Lupita: no cuadra → se marca ahí mismo
                await pp.select_option('#rcProv', 'LA LUPITA')
                await add(A['codigo_barras'], 50, 20); await add(X['codigo_barras'], 50, 10); await add(porN['VUALA CHOCHOLATE']['codigo_barras'], 50, 10); await pp.fill('#rcIeps', '120'); t = await pp.inner_text('#rcResumen'); ok('Panel: falta una marca, avisa y la ofrece', 'calculo $80.00' in t and 'VUALA' in t, t); await pp.screenshot(path='/tmp/ieps_4_marcar.png', full_page=True)
                await pp.click('#rcGuardar'); await pp.wait_for_timeout(150); ok('Panel: sin explicación no guarda', 'explica por qué en Notas' in await pp.inner_text('#rcMsg'))
                await pp.click(f"[data-ie=\"{porN['VUALA CHOCHOLATE']['id']}\"]"); await pp.wait_for_timeout(300); ok('Panel: al marcarlo cuadra y queda en el catálogo', 'El IEPS cuadra' in await pp.inner_text('#rcResumen') and q("select lleva_ieps from productos where nombre = 'VUALA CHOCHOLATE'"), await pp.inner_text('#rcResumen'))
                # Reposición: sin IEPS
                await pp.select_option('#rcTipo', 'reposicion'); await pp.wait_for_timeout(150); ok('Panel: en reposición no sale el IEPS', not await pp.is_visible('#rcIeps'))
                # Catálogo
                await pp.evaluate("ir('catalogo'); vistaCatalogo()"); await pp.wait_for_timeout(700)
                if not await pp.query_selector('#ctFilas'): print('   (vista)', (await pp.inner_text('#contenido'))[:200])
                await pp.evaluate("formProducto(C.datos.productos.find(p => p.nombre === 'TAKIS FUEGO 70 GR'))"); await pp.wait_for_timeout(200); ok('Panel: la ficha trae la casilla marcada', await pp.is_checked('#pf_ieps')); await pp.screenshot(path='/tmp/ieps_5_ficha.png')
                await pp.uncheck('#pf_ieps'); await pp.click('#pfGuardar'); await pp.wait_for_timeout(700); ok('Panel: se puede quitar', not q("select lleva_ieps from productos where nombre = 'TAKIS FUEGO 70 GR'"))
                ids = [porN['SKITTLES']['id'], porN['TAKIS FUEGO 70 GR']['id']]; await pp.evaluate("ids => { ids.forEach(i => C.sel.add(i)); pintarCatalogo(); }", ids); await pp.wait_for_timeout(200); await pp.click('#ctSelIeps'); await pp.wait_for_timeout(400); ok('Panel: marcar varios a la vez', q("select count(*) from productos where id = any(%s::uuid[]) and lleva_ieps", ids) == 2)
                await pp.evaluate("ir('pagosprov')"); await pp.wait_for_timeout(500); t = await pp.inner_text('#contenido'); ok('Panel: la diferencia de IEPS se explica en pagos por ingresar', 'El ticket dice $20.00 de IEPS y el 8% da $40.00' in t and 'El ticket cobra otro IEPS' in t, t[:900])
            else:
                await add(A['codigo_barras'], 5, 20); await pp.fill('#rcIeps', '8'); ok('Panel en celular no se sale de ancho', not await pp.evaluate("document.documentElement.scrollWidth > innerWidth")); await pp.screenshot(path='/tmp/ieps_6_cel.png', full_page=True)
        ok('Panel sin errores', not errs, errs); await b.close()
    con.rollback(); print(f'{hechas - mal}/{hechas}'); sys.exit(bool(mal))
asyncio.run(main())
