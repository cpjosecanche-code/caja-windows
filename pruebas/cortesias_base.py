"""Paso 91 (cortesías y rep_premios_cortesias) en una base local vacía con la estructura de Supabase y los pasos 84 y 91. Se deshace al final.
Uso: python3 pruebas/cortesias_base.py    Variable: BASE"""
import json, os, sys, uuid
import psycopg2
con = psycopg2.connect(os.environ.get('BASE', 'postgresql://postgres:x@127.0.0.1/ts')); cur = con.cursor(); u = lambda: str(uuid.uuid4()); mal = n = 0
def q(s, *a):
    cur.execute(s, a); r = cur.fetchone() if cur.description else None; return r[0] if r else None
def ok(t, c, i=''):
    global mal, n; n += 1; mal += not c; print(('✔ ' if c else '✖ ') + t + ('' if c else f' -> {i}'))
cur.execute("insert into tiendas (id, nombre, municipio) values (1, 'San José', 'Tenabo'), (2, 'Pioneros', 'Hecelchakán'); insert into configuracion (tienda_id, limite_retiro_seguridad) values (1, 3000), (2, 3000)")
emp = lambda nom, rol, t, a=None: q("insert into empleados (nombre, rol, tienda_id, auth_user_id, nip_hash, aviso_camaras_aceptado_en) values (%s, %s, %s, %s, extensions.crypt('1234', extensions.gen_salt('bf', 4)), now()) returning id::text", nom, rol, t, a)
UD, UE, UC, UC2 = u(), u(), u(), u(); DU, EN, CJ = emp('José Manuel', 'dueno', None, UD), emp('Joel', 'encargado', None, UE), emp('Luis', 'cajero', 1)
soy = lambda x: cur.execute("select set_config('prueba.uid', %s, false)", (x,))
for t, x in ((1, UC), (2, UC2)): q("insert into cajas (tienda_id, nombre, numero, auth_user_id, venta_local) values (%s, 'Caja 1', 1, %s, true)", t, x)
q("insert into clientes (nombre) values ('Público en general')")
pr = lambda c, nom, costo, precio, tipo='normal': q("insert into productos (codigo_barras, nombre, costo, precio_venta, envase, piezas_por_caja, tipo_producto, canje_modelo) values (%s, %s, %s, %s, 'Sin envase', 24, %s, true) returning id::text", c, nom, costo, precio, tipo)
A, B = pr('1', 'CORONA MEGA', 35, 47), pr('2', 'BOLSA', 20, 50); K = pr('3', '3 CORONA', 105, 125, 'kit'); M = pr('4', 'CAJA MAYOREO', 400, 500, 'mayoreo')
for k, c in ((K, 3), (M, 12)): q('insert into kit_componentes (kit_id, producto_id, cantidad) values (%s, %s, %s)', k, A, c)
q("insert into promociones (producto_id, nombre, cantidad, precio, inicio, fin) values (%s, 'P', 2, 85, now() - interval '1 day', now() + interval '9 days')", A)
q("insert into push_config (id, vapid_publica) values (1, 'x') on conflict do nothing") if q("select count(*) from information_schema.columns where table_name = 'push_config' and column_name = 'id'") else q("insert into push_config (vapid_publica) values ('x')")
cols = [c for c in ('endpoint', 'p256dh', 'auth') if q("select count(*) from information_schema.columns where table_name = 'suscripciones_push' and column_name = %s", c)]
q(f"insert into suscripciones_push (empleado_id, {', '.join(cols)}) values (%s, {', '.join(['%s'] * len(cols))})", DU, *['x'] * len(cols))
soy(UC); T = q("insert into turnos (caja_id, empleado_id, fondo_inicial) select id, %s, 500 from cajas where tienda_id = 1 returning id::text", CJ)
ex = lambda p, t=1: q('select coalesce((select cantidad from existencias where tienda_id = %s and producto_id = %s), 0)', t, p)
def sube(ren, concepto='Consumo del propietario', aut=DU, nip='1234', hecha=None, i=None, turno=None):
    return q('select caja_subir(%s, %s, %s, %s)', i or u(), 'cortesia', json.dumps({'turno_id': turno or T, 'renglones': [{'producto_id': p, 'cantidad': c} for p, c in ren], 'concepto': concepto, 'autoriza': aut, 'nip_autoriza': nip}), hecha)
ef0, v0 = q('select efectivo_turno(%s)', T), q('select count(*) from ventas')
i1 = u(); r = sube([(A, 3), (B, 1)], '  Consumo   del propietario ', i=i1)
ok('se registra con folio 1, concepto limpio, cajero y quién autorizó', r['ok'] and r['folio'] == 1 and r['concepto'] == 'Consumo del propietario' and r['cajero'] == 'Luis' and r['autorizo'] == 'José Manuel', r)
ok('valor con promoción: 85 + 47 + 50 = 182; costo 125', float(r['valor']) == 182 and float(q('select costo from cortesias where id = %s', i1)) == 125, r)
ok('baja el inventario', (ex(A), ex(B)) == (-3, -1), (ex(A), ex(B)))
ok('no es venta ni mueve el efectivo', q('select efectivo_turno(%s)', T) == ef0 and q('select count(*) from ventas') == v0)
r = sube([(A, 3), (B, 1)], i=i1); ok('la misma no se repite', r['ok'] and r.get('repetida') and q('select count(*) from cortesias') == 1 and ex(A) == -3, r)
r = sube([(K, 2)], 'cliente frecuente'); ok('un kit descuenta sus piezas', r['ok'] and ex(A) == -9 and ex(K) == 0, (r, ex(A)))
for t, f, m in (('sin concepto', lambda: sube([(B, 1)], '   '), 'falta_concepto'), ('concepto de 2 letras', lambda: sube([(B, 1)], 'ab'), 'falta_concepto'), ('kit de mayoreo', lambda: sube([(M, 1)]), 'cortesia_mayoreo'),
    ('mayoreo mezclado', lambda: sube([(B, 1), (M, 1)]), 'cortesia_mayoreo'), ('la autoriza Joel', lambda: sube([(B, 1)], aut=EN), 'falta_autorizacion'), ('el cajero', lambda: sube([(B, 1)], aut=CJ), 'falta_autorizacion'),
    ('NIP malo', lambda: sube([(B, 1)], nip='9999'), 'falta_autorizacion'), ('sin NIP', lambda: sube([(B, 1)], aut=None, nip=None), 'falta_autorizacion'), ('NIP "LOCAL" con internet', lambda: sube([(B, 1)], nip='LOCAL'), 'falta_autorizacion'),
    ('sin productos', lambda: sube([]), 'sin_productos'), ('cantidad cero', lambda: sube([(B, 0)]), 'cantidad_no_valida'), ('turno ajeno', lambda: sube([(B, 1)], turno=u()), 'turno_no_abierto')):
    r = f(); ok(f'no deja: {t}', not r['ok'] and r['motivo'] == m and ex(B) == -1, r)
r = q('select pedir_autorizacion(%s, 50, %s, null, %s)', 'cortesia', 'Cortesía: proveedor', CJ); ok('se puede pedir por celular', r['ok'], r); sol = r['id']
soy(UE); r = q('select responder_solicitud(%s, true)', sol); ok('Joel no la puede contestar', not r['ok'], r)
soy(UD); r = q('select responder_solicitud(%s, true)', sol); ok('el propietario sí', r['ok'], r)
soy(UC); r = sube([(B, 1)], 'proveedor', nip='SOL:' + sol); ok('entra con la autorización del celular', r['ok'] and ex(B) == -2, r)
r = sube([(B, 1)], 'proveedor', nip='SOL:' + sol); ok('esa autorización no se usa dos veces', not r['ok'], r)
h = q("select now() - interval '20 minutes'"); q("update turnos set abierto_en = now() - interval '2 hours' where id = %s", T)
i2 = u(); r = sube([(B, 2)], 'cliente', nip='LOCAL', hecha=h, i=i2); ok('sin internet: sube con su hora y marcada', r['ok'] and q('select sin_conexion and creado_en = %s from cortesias where id = %s', h, i2), r)
r = sube([(B, 1)], 'cliente', aut=EN, nip='LOCAL', hecha=h); ok('sin internet tampoco la autoriza Joel', not r['ok'] and r['motivo_rechazo'] == 'falta_autorizacion' and ex(B) == -4, r)
soy(UC2); r = sube([(B, 1)]); ok('otra caja no usa ese turno', r['motivo'] == 'turno_no_abierto', r)
# Premios
soy(UC); r = q('select caja_subir(%s, %s, %s, null)', u(), 'venta', json.dumps({'turno_id': T, 'renglones': [{'producto_id': A, 'cantidad': 1}], 'tarjeta': 0, 'recibido': None, 'cupon_premio': 'ABC123'})); ok('premio de prueba', r['ok'], r)
q("update ventas set creado_en = '2026-12-12 03:14:00+00' where cupon_premio = 'ABC123'")
rep = lambda *a: q('select rep_premios_cortesias(%s, %s, %s::smallint)', *a)
soy(UE); ok('el reporte es solo del propietario', not rep(None, None, None)['ok']); ok('Joel no anula', not q("select anular_cortesia(%s, 'error')", i1)['ok']); soy(UC); ok('ni la caja', not rep(None, None, None)['ok'])
soy(UD); r = rep(None, None, None)
ok('sin fechas: desde el primer premio (11 dic en Campeche)', r['desde'] == r['inicio'] == '2026-12-11' and len(r['premios']) == 1 and len(r['cortesias']) == 4, r)
p = r['premios'][0]; ok('premio: código, fecha, producto y cajero', p['cupon'] == 'ABC123' and p['cajero'] == 'Luis' and p['productos'][0]['nombre'] == 'CORONA MEGA' and p['tienda'] == 'San José', p)
ok('por día', len(rep('2026-12-11', '2026-12-11', None)['premios']) == 1 and not rep('2026-12-12', '2026-12-12', None)['premios'])
ok('por sucursal', not rep(None, None, 2)['cortesias'] and len(rep(None, None, 1)['cortesias']) == 4); ok('fechas al revés', not rep('2026-12-20', '2026-12-01', None)['ok'])
hoy = q('select dia_campeche(now())::text'); re = lambda: q('select _re_periodo(%s, %s, null)', hoy, hoy)
c = [x for x in rep(None, None, None)['cortesias'] if x['id'] == i1][0]; ok('cortesía: concepto, productos, valor y costo', c['concepto'].startswith('Consumo') and len(c['productos']) == 2 and float(c['costo']) == 125 and c['autorizo'] == 'José Manuel', c)
x = re(); tot = 125 + 210 + 20 + 40
ok('el resumen resta las cortesías al costo', float(x['cortesias']) == tot and abs(float(x['utilidad_neta']) - (float(x['venta']) - float(x['costo']) - tot)) < .01 and float(x['flujo']['salidas']) == 0, x)
ok('anular pide motivo', not q("select anular_cortesia(%s, ' ')", i1)['ok']); a0, b0 = ex(A), ex(B)
ok('anular regresa el inventario', q("select anular_cortesia(%s, 'me equivoqué')", i1)['ok'] and (ex(A), ex(B)) == (a0 + 3, b0 + 1)); ok('no se anula dos veces', q("select anular_cortesia(%s, 'otra')", i1)['motivo'] == 'ya_anulada' and ex(A) == a0 + 3)
ok('la anulada ya no cuesta', float(re()['cortesias']) == tot - 125)
m = q('select inv_movimientos(%s, 1::smallint, %s, %s)', A, hoy, hoy)['movimientos']; ok('se ve en los movimientos del producto y cuadra', {'Cortesía', 'Cortesía anulada'} <= {x['tipo'] for x in m} and sum(x['piezas'] for x in m) - 1 == ex(A), m)
q('update turnos set estado = %s where id = %s', 'cerrado', T); q('delete from venta_renglones'); q('delete from ventas'); q('delete from turnos where id = %s', T); ok('borrar turnos (reinicio) no borra cortesías', q('select count(*) from cortesias') == 4)
for f in ('registrar_cortesia(uuid,uuid,jsonb,text,uuid,text)',): ok('nadie la llama directo', not q("select has_function_privilege('authenticated', %s, 'execute') or has_function_privilege('anon', %s, 'execute')", f, f))
ok('las tablas no se leen directo', not q("select has_table_privilege('authenticated', 'cortesias', 'select') or has_table_privilege('anon', 'cortesias', 'select')"))
con.rollback(); print(f'{n - mal}/{n}'); sys.exit(bool(mal))
