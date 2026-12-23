"""Antes de publicar pasos de Supabase: las MISMAS operaciones de una caja vieja contra la base de hoy ('tb') y contra la base con los pasos nuevos ('ts').
Todo lo que contesta la nube y lo que queda guardado (ventas, renglones, existencias, dinero, corte) debe ser idéntico.
Uso: python3 pruebas/base_igual.py    (dos bases locales vacías con la estructura de Supabase; se deshace al final)"""
import json, random, re, sys, uuid
import psycopg2
HORA = '2026-12-22 18:00:00-06'
def correr(base, semilla):
    con = psycopg2.connect(f'postgresql://postgres:x@127.0.0.1/{base}'); cur = con.cursor(); az = random.Random(semilla); u = lambda: str(uuid.UUID(int=az.getrandbits(128), version=4))
    def q(s, *a): cur.execute(s, a); r = cur.fetchone(); return r[0] if r else None
    out = []; nom = {}
    def limpio(x):      # ids, folios de código y horas al azar no cuentan
        def norma(y):      # promocion_id en la foto del turno es un dato nuevo a propósito (paso 86); las listas de la revisión no traen orden fijo
            if isinstance(y, dict): return {k: norma(v) for k, v in y.items() if k not in ('promocion_id', 'caja_id', 'hora')}
            if isinstance(y, list): return sorted((norma(v) for v in y), key=lambda v: re.sub(r'[0-9a-f]{8}-[0-9a-f-]{27}', '', json.dumps(v, sort_keys=True, default=str)))
            return y
        t = json.dumps(norma(x), sort_keys=True, default=str)
        t = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', lambda m: nom.setdefault(m[0], f'#{len(nom)}'), t)
        return re.sub(r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d[^"]*', 'HORA', t)
    dueno, caja = u(), u(); cur.execute("insert into tiendas (id, nombre, municipio) values (1, 'San José', 'Tenabo'), (2, 'Pioneros', 'Hecelchakán'); insert into configuracion (tienda_id, limite_retiro_seguridad) values (1, 90000000), (2, 90000000)")
    e = [q("insert into empleados (id, nombre, rol, auth_user_id, tienda_id, nip_hash, aviso_camaras_aceptado_en) values (%s, %s, %s, %s, %s, extensions.crypt('1234', extensions.gen_salt('bf', 4)), now()) returning id::text", u(), *x) for x in (('José Manuel', 'dueno', dueno, None), ('Joel', 'encargado', None, None), ('Luis', 'cajero', None, 1))]
    q("insert into cajas (tienda_id, nombre, numero, auth_user_id, venta_local) values (1, 'Caja 1', 1, %s, true) returning id", caja); cur.execute("insert into clientes (id, nombre) values (%s, 'Público en general'), (%s, 'MAYORISTA')", (u(), u())); cur.execute("insert into proveedores (id, nombre) values (%s, 'BARCEL')", (u(),))
    P = [q("insert into productos (id, codigo_barras, nombre, costo, precio_venta, envase, piezas_por_caja) values (%s, %s, %s, %s, %s, %s, 24) returning id::text", u(), str(7500000000000 + i), f'PRODUCTO {i}', 10 + i, 15 + 2 * i, 'Normal' if i % 3 == 0 else 'Sin envase') for i in range(8)]
    cur.execute("select set_config('prueba.uid', %s, false)", (dueno,))
    for i in (0, 1, 2): out.append(limpio(q("select guardar_promo(null, %s, 'PROMO', %s, %s, '{}', now() - interval '3 days', now() + interval '90 days')", P[i], 2 + i, (2 + i) * (13 + 2 * i))))
    K = q("select guardar_kit(null, 'KIT1', 'KIT 1', 'kit', 60, %s, true, null, true)", json.dumps([{'producto_id': P[3], 'cantidad': 2}, {'producto_id': P[4], 'cantidad': 1}])); out.append(limpio(K)); M = q("select guardar_kit(null, 'MAY1', 'CAJA MAYOREO', 'mayoreo', 400, %s, true, null, true)", json.dumps([{'producto_id': P[5], 'cantidad': 24}]))
    vend = P + [K['id']]; precio = dict(zip(P, [15 + 2 * i for i in range(8)])); precio[K['id']] = 60
    cur.execute("select set_config('prueba.uid', %s, false)", (caja,))
    def paso(nombre, s, *a):
        cur.execute('savepoint s')
        try: r = q(s, *a); cur.execute('release savepoint s')
        except psycopg2.Error as x: cur.execute('rollback to s'); r = {'ERROR': str(x).split('\n')[0]}
        out.append(nombre + ' ' + limpio(r)); return r or {}
    t = paso('abrir', "select abrir_turno(%s, '1234', 0)", e[2]); T = t.get('turno_id') or q("insert into turnos (id, caja_id, empleado_id, fondo_inicial) select %s, id, %s, 5000 from cajas returning id::text", u(), e[2])
    cur.execute('update turnos set fondo_inicial = 5000 where id = %s', (T,))
    sube = lambda tipo, d, si=False: paso(tipo + (' SI' if si else ''), 'select caja_subir(%s, %s, %s, %s)', u(), tipo, json.dumps({'turno_id': T, **d}), q("select now() - interval '2 minutes'") if si else None)
    aut = lambda si: {'autoriza': e[1], 'nip_autoriza': 'LOCAL' if si else '1234'}
    ventas = []
    for n in range(60):
        xs = {}
        for _ in range(az.randint(1, 4)): xs[az.choice(vend)] = az.randint(1, 7)
        r = [{'producto_id': k, 'cantidad': c, 'sin_envase': az.randint(0, c) if k in (P[0], P[3], P[6]) else 0} for k, c in xs.items()]; si = n % 3 == 0; tar = az.random() < .2
        if si: [x.update(precio_caja=precio[x['producto_id']]) for x in r]
        v = sube('venta', {'cliente': None, 'renglones': r, 'tarjeta': 0, 'recibido': 5000, **({'folio_caja': 1000 + n, 'modo': 'local'} if si else {})}, si)
        if v.get('ok'): ventas.append(v['venta_id'])
        if n % 6 == 5 and ventas:
            vid = az.choice(ventas); cur.execute("select id::text, cantidad - cantidad_cancelada, piezas_por_unidad from venta_renglones where venta_id = %s and tipo = 'producto' order by cantidad, importe, producto_id", (vid,)); rs = [x for x in cur.fetchall() if x[1] > 0]
            if rs: x = az.choice(rs); paso('cancelar', "select cancelar_venta(%s, %s, %s, 'prueba', 'efectivo', %s, '1234')", T, vid, json.dumps([{'renglon_id': x[0], 'cantidad': az.randint(1, x[1])}]), e[1])
        if n % 10 == 9 and ventas: paso('cancelar todo', "select cancelar_venta(%s, %s, null, 'prueba', 'efectivo', %s, '1234')", T, az.choice(ventas), e[1])
    paso('mayoreo', "select cobrar(%s, %s, (select id from clientes where nombre = 'MAYORISTA'), 0, 5000, %s, '1234')", T, json.dumps([{'producto_id': M['id'], 'cantidad': 2}]), e[1])
    for si in (False, True):
        sube('gasto', {'concepto': 'hielo', 'monto_caja': 50, 'categoria': 'insumos', **aut(si)}, si); sube('entrada', {'descripcion': 'cambio', 'monto': 200, 'tipo_entrada': 'cambio', **aut(si)}, si); sube('saldo_proveedor', {'proveedor': 'BARCEL', 'monto_caja': 30, **aut(si)}, si); sube('compra_envase', {'envases': 2, 'cajas': 0, **aut(si)}, si)
        rp = [{'producto_id': P[6], 'cantidad': 5, 'costo_unitario': 16}, {'producto_id': P[7], 'cantidad': 2, 'costo_unitario': 10}]
        if si: sube('pago_proveedor', {'proveedor': 'BARCEL', 'renglones': rp, 'ieps': 0, 'monto_caja': 100, 'monto_caja_fuerte': 0, 'total_caja': 100, **aut(si)}, si); sube('recepcion', {'proveedor': 'BARCEL', 'ticket': 'T1', 'tipo_recepcion': 'compra', 'renglones': [{'producto_id': P[1], 'piezas': 48, 'rotos': 1}]}, si)
        else: paso('pago', "select pago_proveedor(%s, 'BARCEL', %s, 100, 0, %s, '1234')", T, json.dumps(rp), e[1]); paso('recepcion', "select registrar_recepcion(null, 'BARCEL', 'T2', 'compra', %s, null, %s)", json.dumps([{'producto_id': P[2], 'piezas': 24}]), T)
    for f in ('corte_x_datos', 'caja_datos_sin_internet', 'tarjeta_mi_turno', 'estado_caja'):
        a = q("select pronargs from pg_proc where proname = %s order by pronargs limit 1", f); paso(f, f"select to_jsonb({f}({'%s' if a else ''}))", *([T] if a else []))
    ef = q('select efectivo_turno(%s)', T); out.append(f'efectivo {ef}'); paso('corte', "select hacer_corte(%s, '1234', %s, 'prueba', 0)", T, json.dumps({'1': int(ef), '0.5': int(round((ef % 1) * 2))}))
    cur.execute("select set_config('prueba.uid', %s, false)", (dueno,)); hoy = q("select (now() at time zone 'America/Merida')::date::text")
    paso('estadisticas', "select to_jsonb(rep_estadisticas(%s::date, %s::date, null))", hoy, hoy); paso('revision nocturna', "select to_jsonb(_rc_calcular_base(%s::date, 1::smallint))", hoy); paso('web', 'select to_jsonb(web_publica())')
    for tabla, c in (('ventas', 'folio, estado, total, total_productos, pago_efectivo, pago_tarjeta, cambio'), ('venta_renglones', 'descripcion, cantidad, cantidad_cancelada, precio_unitario, costo_unitario, importe, piezas_sin_envase, piezas_por_unidad'), ('existencias', 'tienda_id, cantidad'), ('cancelaciones', 'monto'), ('compras_proveedor', 'total, monto_de_caja, ieps'),
                     ('recepcion_renglones', 'piezas, rotos, costo_unitario'), ('gastos', 'categoria, concepto, monto_de_caja'), ('entradas_efectivo', 'monto'), ('compras_envase', 'count(*)'), ('cortes', 'efectivo_esperado, efectivo_contado, diferencia'), ('depositos_envase', '*')):
        if c == '*': c = 'count(*)'
        cur.execute(f"select {c} from {tabla}"); out += sorted(f'{tabla} {r}' for r in cur.fetchall())
    con.rollback(); return out
mal = 0; hechas = 0; errores = set()
for s in range(12):
    a, b = correr('tb', s), correr('ts', s); hechas += len(a); d = [(x, y) for x, y in zip(a, b) if x != y]; mal += len(d) + abs(len(a) - len(b)); errores |= {x[:170] for x in b if 'ERROR' in x or '"ok": false' in x[:400]}
    for x, y in d[:3]:
        i = next((i for i, (p, r) in enumerate(zip(x, y)) if p != r), 0); print('✘ semilla', s, '| hoy:', x[max(0, i - 90):i + 90], '| nueva:', y[max(0, i - 90):i + 90])
print('respuestas rechazadas o con error (iguales en las dos):'); [print('  ', x) for x in sorted(errores)[:25]]
print(f'{hechas} comparaciones, {mal} distintas'); sys.exit(bool(mal))
