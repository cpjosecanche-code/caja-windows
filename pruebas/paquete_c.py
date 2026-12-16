"""Pruebas del Paquete C (versión 1.13.0 + paso 73 en Supabase, 15 dic 2026): cambios 5 y 6.

  5  Ventas y cancelar dicen PIEZAS en promociones y kits (no "1")
  6  Devolver parte de una promoción o kit: lo que se queda va a precio individual; Dar cambio / Cobrar diferencia;
     con internet, sin internet (dos devoluciones seguidas de la misma venta) y Corte X sin internet
Las cuentas esperadas son las mismas que dio la base real (paso 73 probado en transacción deshecha).
Uso:  python3 pruebas/paquete_c.py      Guarda fotos en /tmp/c_*.png
"""
import asyncio, os
AQUI = os.path.dirname(os.path.abspath(__file__))
base = open(os.path.join(AQUI, 'situaciones_dificiles.py'), encoding='utf-8').read()
base = base[:base.rindex('asyncio.run(main())')]
exec(compile(base, 'situaciones_dificiles.py', 'exec'))

INICIO = r'''
window.__imp = window.__imp || window.imprimirSalida; window.PAPEL = []; window.print = () => {};
window.imprimirSalida = (t, f) => PAPEL.push({ t, f: JSON.parse(JSON.stringify(f)) });
window.fotoCaja = () => {}; window.MANDADO = []; window.RESP = null;
const n0 = window.__nube;
window.__nube = async (nombre, a) => { if (nombre === 'cancelar_venta' && NUBE.modo === 'ok') { MANDADO.push(JSON.parse(JSON.stringify(a))); return { data: RESP, error: null }; } return n0(nombre, a); };
const P = (id, nombre, precio, mas = {}) => ({ id, nombre, precio_venta: precio, tipo_producto: 'normal', codigo_barras: id, envase: 'Sin envase', piezas_por_caja: 24, ...mas });
S.productos = [P('bote', 'MODELO ESPECIAL BOTE', 24), P('lat', 'MODELO ESPECIAL 473 LATON', 29), P('mega', 'MODELO ESPECIAL MEGA', 46, { envase: 'Normal', piezas_por_caja: 12 }),
  P('kit', '3 MODELO ESPECIAL MEGA', 125, { tipo_producto: 'kit' }), P('may', 'MAYOREO MODELO 24 BOTE', 465, { tipo_producto: 'mayoreo' })];
S.porId = new Map(S.productos.map(p => [p.id, p]));
S.kits = new Map([['kit', [{ kit_id: 'kit', producto_id: 'mega', cantidad: 3 }]], ['may', [{ kit_id: 'may', producto_id: 'bote', cantidad: 24 }]]]);
const R = (venta_id, id, producto_id, descripcion, cantidad, ppu, precio, sin = 0) => ({ id, venta_id, tipo: 'producto', producto_id, descripcion, cantidad, piezas_por_unidad: ppu,
  precio_unitario: precio, importe: cantidad * precio, cantidad_cancelada: 0, piezas_sin_envase: sin, por_cancelacion: null });
const V = (n, rs, pago = {}, dep = 0) => { const tp = rs.reduce((s, r) => s + r.importe, 0), t = tp + dep;
  return { id: 'v' + n, folio: n, creado_en: new Date().toISOString(), total: t, total_productos: tp, total_depositos: dep, pago_efectivo: pago.tj ? 0 : pago.pr ? dep : t, pago_tarjeta: pago.tj ? t : 0,
    pago_premio: pago.pr ? tp : 0, estado: 'pagada', forma_pago: 'efectivo', ef_devuelto: 0, deposito: dep ? { monto: dep, estado: 'pendiente' } : null, renglones: rs }; };
window.VS = [
  V(1, [R('v1', 'r1', 'bote', 'MODELO ESPECIAL BOTE (promo 6 x $126.00)', 1, 6, 126)]),
  V(2, [R('v2', 'r2', 'lat', 'MODELO ESPECIAL 473 LATON (promo 6 x $140.00)', 1, 6, 140)], { tj: 1 }),
  V(3, [R('v3', 'r3', 'mega', 'MODELO ESPECIAL MEGA (promo 2 x $85.00)', 1, 2, 85, 2)], {}, 24),
  V(4, [R('v4', 'r4', 'kit', '3 MODELO ESPECIAL MEGA', 2, 3, 125, 6)], {}, 65),
  V(5, [R('v5', 'r5', 'bote', 'MODELO ESPECIAL BOTE (promo 6 x $126.00)', 1, 6, 126), R('v5', 'r5b', 'bote', 'MODELO ESPECIAL BOTE', 2, 1, 24)]),
  V(6, [R('v6', 'r6', 'may', 'MAYOREO MODELO 24 BOTE', 2, 24, 465)]),
  V(7, [R('v7', 'r7', 'bote', 'MODELO ESPECIAL BOTE (promo 6 x $126.00)', 1, 6, 126)], { pr: 1 }),
  V(8, [R('v8', 'r8', 'bote', 'MODELO ESPECIAL BOTE (promo 6 x $126.00)', 2, 6, 126)], { tj: 1 })];
window.leer = async (t) => t === 'ventas' ? VS.map(({ renglones, deposito, ef_devuelto, ...v }) => ({ ...v })) : t === 'venta_renglones' ? JSON.parse(JSON.stringify(VS.flatMap(v => v.renglones))) : [];
window.cuentaTxt = () => $('caCuenta').textContent.replace(/\s+/g, ' ').trim();
window.abrir = async n => { await abrirVentas(); const b = [...$('modal').querySelectorAll('[data-ca]')].find(b => b.closest('tr').querySelector('b').textContent === verFolio(n)); b.click(); await esperar(60); };
window.quita = o => document.querySelectorAll('.caq').forEach(i => { i.value = o[i.dataset.id] || ''; i.dispatchEvent(new Event('input', { bubbles: true })); });
true;
'''
CON = r'''
const out = [], ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: cond ? '' : JSON.stringify(info) });
await abrirVentas(); let t = $('modal').innerText.replace(/\s+/g, ' ');
ok('5a la lista dice 6 pzas, no 1', /6 pzas \(1 paq\. de 6\) · MODELO ESPECIAL BOTE/.test(t), t.slice(0, 400));
await abrir(1); t = $('modal').innerText.replace(/\s+/g, ' ');
ok('5b cancelar dice 6 piezas', /6 piezas/.test(t) && document.querySelector('.caq').dataset.max === '6', t);
quita({ r1: 2 }); ok('6a six, devuelve 2: dar cambio $30', /Se queda con 4 a precio individual \(\$24\.00 c\/u\)/.test(cuentaTxt()) && /Dar cambio: \$30\.00/.test(cuentaTxt()), cuentaTxt());
RESP = { ok: true, folio: 1, tipo: 'parcial', productos: 30, deposito: 0, devolver_efectivo: 30, devolver_tarjeta: 0, devolver_premio: 0 };
$('caCausa').value = 'x'; $('caaNip').value = '1234'; $('caOk').click(); await esperar(150);
let m = MANDADO.at(-1);
ok('6b manda piezas, precio individual y sin "cantidad"', m && m.p_renglones.length === 1 && m.p_renglones[0].piezas === 2 && m.p_renglones[0].precio === 24 && m.p_renglones[0].nuevo_id && !('cantidad' in m.p_renglones[0]), m);
ok('6c resultado y papel', /Dar cambio \$30\.00/.test($('modal').textContent) && /4 MODELO ESPECIAL BOTE a \$24\.00/.test(JSON.stringify(PAPEL.at(-1))), PAPEL.at(-1));
await abrir(1); quita({ r1: 6 }); ok('6d las 6: es la promoción completa, $126', /Dar cambio: \$126\.00/.test(cuentaTxt()) && !/individual/.test(cuentaTxt()), cuentaTxt());
$('caCausa').value = 'x'; $('caaNip').value = '1234'; $('caOk').click(); await esperar(120); m = MANDADO.at(-1);
ok('6e completa se manda como siempre (cantidad 1)', JSON.stringify(m.p_renglones) === JSON.stringify([{ renglon_id: 'r1', cantidad: 1 }]), m);
await abrir(2); quita({ r2: 1 }); ok('6f latón con tarjeta, devuelve 1: cobrar $5', /Cobrar diferencia al cliente: \$5\.00 en efectivo/.test(cuentaTxt()), cuentaTxt());
RESP = { ok: true, folio: 2, tipo: 'parcial', productos: -5, deposito: 0, devolver_efectivo: -5, devolver_tarjeta: 0, devolver_premio: 0, cobrar_cliente: 5 };
$('caCausa').value = 'x'; $('caaNip').value = '1234'; $('caOk').click(); await esperar(120);
ok('6g pantalla y papel: cobrar al cliente', /Cobra al cliente \$5\.00/.test($('modal').textContent) && /COBRAR al cliente/.test(JSON.stringify(PAPEL.at(-1))) && !/Devolver en efectivo/.test(JSON.stringify(PAPEL.at(-1))), PAPEL.at(-1));
await abrir(3); quita({ r3: 1 }); ok('6h mega con depósito: $39 + $12 = $51', /Dar cambio: \$51\.00/.test(cuentaTxt()) && /depósito \$12\.00/.test(cuentaTxt()), cuentaTxt());
await abrir(4); quita({ r4: 4 }); ok('6i dos kits de 3, devuelve 4: $158 + $41 = $199', /Dar cambio: \$199\.00/.test(cuentaTxt()), cuentaTxt());
await abrir(5); quita({ r5: 2 }); ok('6j con sueltas: pide quitar primero las sueltas', /quita primero las sueltas/.test(cuentaTxt()), cuentaTxt());
const k = MANDADO.length; $('caCausa').value = 'x'; $('caOk').click(); await esperar(80); ok('6k y no deja seguir', MANDADO.length === k && /sueltas/.test($('caMsg').textContent), $('caMsg').textContent);
quita({ r5: 1, r5b: 2 }); ok('6l 2 sueltas + 1 de la promo: $54', /Dar cambio: \$54\.00/.test(cuentaTxt()), cuentaTxt());
await abrir(6); ok('6m mayoreo: solo paquetes', document.querySelector('.caq').dataset.max === '2' && /paquetes/.test(document.querySelector('.caq').parentNode.textContent));
await abrir(7); ok('6n Premio Modelo: solo completo', document.querySelector('.caq').dataset.max === '1');
await abrir(8); quita({ r8: 7 }); ok('6o tarjeta, 12 botes devuelve 7: $132 a la Clip', /Devolver a la tarjeta \(Clip\) \$132\.00/.test(cuentaTxt()) && !/Dar cambio/.test(cuentaTxt()), cuentaTxt());
await abrir(1); quita({ r1: 2 }); RESP = { ok: false, motivo: 'precio_individual_cambio', producto_id: 'bote', producto: 'X', precio: 25 };
$('caCausa').value = 'x'; $('caaNip').value = '1234'; $('caOk').click(); await esperar(120);
ok('6p si el precio cambió en el panel: recalcula y pide confirmar otra vez', /Dar cambio: \$26\.00/.test(cuentaTxt()) && /vuelve a confirmar/.test($('caMsg').textContent), [cuentaTxt(), $('caMsg').textContent]);
S.porId.get('bote').precio_venta = 24; quita({ r1: 2 });
return out;
'''
SIN = r'''
const out = [], ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: cond ? '' : JSON.stringify(info) });
await limpiar(); await guardarNipLocal('e2', '1234'); window.autorizarSinInternet = async () => ({ autoriza: 'e2', nip_autoriza: 'LOCAL' });
guardarLS('caja-hechas', []); guardarLS('caja-cola', []);
const cta = { fondo: 2500, ventas_efectivo: 1000, debe_haber: 3500, tarjeta: 392, devoluciones_clientes: 0 };
guardarLS('caja-si-datos', { ok: true, turno_id: 't1', recibido_en: Date.now() - 1000, ventas: VS, depositos: [], corte: { ok: true, ventas: 8, vendido: 2000, tarjeta: 392, cancelaciones: 0, cancelaciones_importe: 0, cuenta: cta } });
NUBE.modo = 'caida'; RED.sin = true;
await abrir(1); quita({ r1: 2 }); ok('7a sin internet: misma cuenta, $30', /Dar cambio: \$30\.00/.test(cuentaTxt()), cuentaTxt());
$('caCausa').value = 'x'; $('caOk').click(); await esperar(200);
let o = cola().find(x => x.tipo === 'cancelacion');
ok('7b en la cola: piezas, precio e id del renglón nuevo', o && o.datos.renglones[0].piezas === 2 && o.datos.renglones[0].nuevo_id && o.datos.devolver_efectivo === 30 && o.datos.completa === false, o);
let v = ventasTurnoSI().find(x => x.id === 'v1');
ok('7c la venta queda con 4 sueltas a $24', v.estado === 'cancelada_parcial' && v.renglones.length === 2 && v.renglones[0].cantidad_cancelada === 1 && v.renglones[1].cantidad === 4 && v.renglones[1].id === o.datos.renglones[0].nuevo_id, v);
await abrir(1); ok('7d al volver a cancelar solo salen las 4 sueltas', document.querySelectorAll('.caq').length === 1 && document.querySelector('.caq').dataset.max === '4');
$('caTodo').click(); ok('7e el resto: $96 (en total $126)', /Dar cambio: \$96\.00/.test(cuentaTxt()), cuentaTxt());
$('caCausa').value = 'x'; $('caOk').click(); await esperar(200);
ok('7f ya queda cancelada completa', ventasTurnoSI().find(x => x.id === 'v1').estado === 'cancelada');
await abrir(2); quita({ r2: 1 }); $('caCausa').value = 'x'; $('caOk').click(); await esperar(200);
ok('7g sin internet también cobra los $5', /Cobra al cliente \$5\.00/.test($('modal').textContent), $('modal').textContent);
const cx = corteXSinInternet().r;
ok('7h Corte X: 3500 − 126 + 5 = 3379 y vendido 2000 − 126 + 5 = 1879', cx.cuenta.debe_haber === 3379 && cx.vendido === 1879 && cx.cancelaciones === 3, cx);
await abrir(3); quita({ r3: 1 }); $('caCausa').value = 'x'; $('caOk').click(); await esperar(200); v = ventasTurnoSI().find(x => x.id === 'v3');
ok('7i mega: queda 1 con su depósito de $12', v.deposito.monto === 12 && v.renglones[1].piezas_sin_envase === 1, v);
await abrir(3); $('caTodo').click(); ok('7j el resto: $46 + $12 = $58', /Dar cambio: \$58\.00/.test(cuentaTxt()), cuentaTxt());
return out;
'''

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx, pg = await nueva_pagina(b)
        await pg.set_viewport_size({'width': 1366, 'height': 800})
        await pg.evaluate(PREPARAR, True)
        await pg.evaluate(INICIO)
        anotar(await pg.evaluate('async () => {' + CON + '}'))
        await pg.screenshot(path='/tmp/c_cambio.png')
        await pg.evaluate('async () => { await abrir(2); quita({ r2: 1 }); }')
        await pg.screenshot(path='/tmp/c_cobrar.png')
        anotar(await pg.evaluate('async () => {' + SIN + '}'))
        ok = sum(r['ok'] for r in RESULTADOS)
        print(f'{ok}/{len(RESULTADOS)}', 'errores de página:', pg.errores)
        await b.close()
        raise SystemExit(0 if ok == len(RESULTADOS) and not pg.errores else 1)

asyncio.run(main())
