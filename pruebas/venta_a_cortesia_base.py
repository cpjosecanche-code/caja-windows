"""Paso 92: venta → cortesía y prender/apagar el Premio Modelo. Base local vacía con la estructura de Supabase y los pasos 91 y 92. Se deshace al final.
Uso: BASE=postgresql://... python3 pruebas/venta_a_cortesia_base.py"""
import json, os, sys, uuid
S = open(os.path.join(os.path.dirname(os.path.realpath(__file__)), 'cortesias_base.py'), encoding='utf8').read()
exec(S[:S.index('ef0, v0 = ')])
def venta(ren, tarjeta=0, recibido=1000, cupon=None, **k):
    d = {'turno_id': T, 'renglones': [{'producto_id': p, 'cantidad': c} for p, c in ren], 'tarjeta': tarjeta, 'recibido': recibido, **k}
    if cupon: d['cupon_premio'] = cupon
    r = q('select caja_subir(%s, %s, %s, null)', u(), 'venta', json.dumps(d)); assert r['ok'], r
    return q('select id::text from ventas where turno_id = %s order by folio desc limit 1', T)
ct = lambda v, con='consumo del propietario', aut=DU, nip='1234', i=None, t=None: q('select venta_a_cortesia(%s, %s, %s, %s, %s, %s)', i or u(), t or T, v, con, aut, nip)
ef = lambda: float(q('select efectivo_turno(%s)', T)); ef0 = ef(); n0 = lambda: q('select count(*) from cortesias'); inv = lambda: (ex(A), ex(B))
v = venta([(A, 3), (B, 1), (K, 1)]); a0 = inv(); ok('la venta sí entró a la caja', ef() == ef0 + 85 + 47 + 50 + 125, ef())
for t, f, m in (('sin concepto', lambda: ct(v, ' a '), 'falta_concepto'), ('Joel', lambda: ct(v, aut=EN), 'falta_autorizacion'), ('el cajero', lambda: ct(v, aut=CJ), 'falta_autorizacion'), ('NIP malo', lambda: ct(v, nip='9999'), 'falta_autorizacion'),
    ('sin NIP', lambda: ct(v, aut=None, nip=None), 'falta_autorizacion'), ('turno ajeno', lambda: ct(v, t=u()), 'turno_no_abierto'), ('venta que no existe', lambda: ct(u()), 'venta_no_es_de_este_turno')):
    r = f(); ok('no deja: ' + t, not r['ok'] and r['motivo'] == m and n0() == 0 and ef() == ef0 + 307, r)
i1 = u(); r = ct(v, '  consumo   del propietario ', i=i1)
ok('queda la cortesía CT 1 con concepto y quién autorizó', r['ok'] and r['folio'] == 1 and r['concepto'] == 'consumo del propietario' and r['autorizo'] == 'José Manuel' and r['cajero'] == 'Luis', r)
ok('el efectivo esperado regresa a como estaba', ef() == ef0 and float(r['efectivo']) == 307 and float(r['tarjeta']) == 0, (ef(), r)); ok('el inventario no se mueve otra vez', inv() == a0, inv())
ok('la venta queda cancelada, con la causa', q('select estado from ventas where id = %s', v) == 'cancelada' and 'CT-0001' in q('select causa from cancelaciones where venta_id = %s', v))
ok('productos en piezas y kit como kit', {(x['nombre'], x['cantidad']) for x in r['productos']} == {('CORONA MEGA', 3), ('BOLSA', 1), ('3 CORONA', 1)}, r)
ok('valor 307 y costo 105 + 20 + 105', q('select valor::text || %s || costo::text from cortesias', '/') == '307.00/230.00', q('select valor::text || %s || costo::text from cortesias', '/'))
r2 = ct(v, i=i1); ok('mismo número: no se repite y contesta lo mismo', r2['ok'] and r2['folio'] == 1 and float(r2['efectivo']) == 307 and n0() == 1 and ef() == ef0, r2)
ok('otro número: ya no se puede', ct(v)['motivo'] == 'tiene_cancelacion'); r = q('select cambiar_forma_pago(%s, %s, %s)', T, v, 'tarjeta'); ok('ni cambiarle el pago', r['motivo'] == 'tiene_cancelacion', r)
v = venta([(B, 2)], 100, None); r = ct(v); ok('pagada con Clip: dice cuánto regresar en la Clip', r['ok'] and float(r['tarjeta']) == 100 and float(r['efectivo']) == 0 and ef() == ef0, r)
v = venta([(B, 2)], 60, 40); r = ct(v); ok('combinada', r['ok'] and (float(r['efectivo']), float(r['tarjeta'])) == (40, 60) and ef() == ef0, r)
E1 = q("insert into productos (codigo_barras, nombre, costo, precio_venta, envase, piezas_por_caja, tipo_producto, canje_modelo) values ('9', 'MEGA RET', 35, 47, 'Normal', 12, 'normal', true) returning id::text")
r = q('select caja_subir(%s, %s, %s, null)', u(), 'venta', json.dumps({'turno_id': T, 'renglones': [{'producto_id': E1, 'cantidad': 2, 'sin_envase': 2}], 'tarjeta': 0, 'recibido': 500})); v = q('select id::text from ventas order by folio desc limit 1'); dep = float(q('select total_depositos from ventas where id = %s', v) or 0)
r = ct(v); ok(f'con depósito de envase (${dep:.0f}): se regresa y ya no queda pendiente', dep > 0 and r['ok'] and float(r['efectivo']) == 94 + dep and ef() == ef0 and q("select count(*) from depositos_envase where estado = 'pendiente'") == 0, r)
v = venta([(A, 1)], 0, None, 'ABC123'); ok('un premio no pasa a cortesía', ct(v)['motivo'] == 'cortesia_premio')
cl = q("insert into clientes (nombre) values ('DOÑA MARI') returning id::text"); v = venta([(B, 1)]); q('update ventas set cliente_id = %s where id = %s', cl, v); ok('mayoreo tampoco', ct(v)['motivo'] == 'cortesia_mayoreo')
v = venta([(B, 1)]); sol = q('select pedir_autorizacion(%s, 50, %s, null, %s)', 'cortesia', 'Cortesía: proveedor', CJ)['id']; soy(UD); q('select responder_solicitud(%s, true)', sol); soy(UC)
r = ct(v, 'proveedor', nip='SOL:' + sol); ok('con autorización del celular', r['ok'], r); x = venta([(B, 1)]); ok('que no sirve dos veces', ct(x, nip='SOL:' + sol)['motivo'] == 'falta_autorizacion')
soy(UC2); ok('otra caja no puede', ct(x)['motivo'] == 'turno_no_abierto'); soy(UC)
soy(UD); hoy = q('select dia_campeche(now())::text'); b0 = ex(B); m = q('select inv_movimientos(%s, 1::smallint, %s, %s)', B, hoy, hoy)['movimientos']; ok('los movimientos del producto cuadran con la existencia', sum(z['piezas'] for z in m) == b0, (b0, m))
soy(UD); r = q('select _re_periodo(%s, %s, null)', hoy, hoy); ok('resumen: la venta no cuenta y la cortesía sale al costo', abs(float(r['utilidad_neta']) - (float(r['venta']) - float(r['costo']) - float(r['comision']) - float(r['cortesias']))) < .01 and float(r['cortesias']) == float(q("select sum(costo) from cortesias where estado = 'entregada'")), r)
r = q("select anular_cortesia(%s, 'regresó')", i1); ok('anular regresa el producto al inventario', r['ok'] and ex(B) == b0 + 1, r)
ok('sale en el reporte', len(q('select rep_premios_cortesias(null, null, null)')['cortesias']) == n0())
# Premio Modelo prendido / apagado
p = lambda *a: q('select premio_modelo_activo(%s)', *(a or (None,)))
ok('arranca prendido', p() == {'ok': True, 'activo': True}); ok('se apaga en las dos tiendas', p(False)['activo'] is False and q('select count(*) from configuracion where not premio_activo') == 2)
soy(UC); ok('la caja se entera con estado_caja', q('select estado_caja()')['configuracion']['premio_activo'] is False); ok('la caja no lo puede cambiar', p(True)['motivo'] == 'solo_dueno'); soy(UE); ok('Joel tampoco', p(True)['motivo'] == 'solo_dueno')
soy(UC); v = venta([(A, 1)], 0, None, 'TARDE1'); ok('un premio que llega tarde (ya se entregó) no se rechaza', bool(v)); soy(UD); ok('se prende', p(True)['activo'] is True)
for f in ('venta_a_cortesia(uuid,uuid,uuid,text,uuid,text)', 'premio_modelo_activo(boolean)'): ok('sin sesión no se puede llamar ' + f[:20], not q("select has_function_privilege('anon', %s, 'execute')", f))
con.rollback(); print(f'{n - mal}/{n}'); sys.exit(bool(mal))
