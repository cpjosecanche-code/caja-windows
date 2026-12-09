"""Pruebas del Premio Modelo (cupón de puntos de Grupo Modelo) en la caja — versión 1.10.0 + paso 64.
Corre la caja en Chrome con la nube simulada:  python3 pruebas/premio_modelo.py [ruta a caja/index.html]"""
import asyncio, sys
from playwright.async_api import async_playwright

ARCHIVO = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/caja-windows/caja/index.html'

FALSO_SUPABASE = '''window.supabase = { createClient: () => { const q = new Proxy(function(){}, { get: (t,k) => k==='then' ? undefined : q, apply: () => q });
  return { auth: { getSession: async () => ({ data: { session: null } }), onAuthStateChange: () => ({ data: {} }), signOut: async()=>({}) },
           rpc: (...a) => window.__sbrpc ? window.__sbrpc(...a) : q, from: () => q, storage: { from: () => ({ getPublicUrl: () => ({ data: {} }) }) }, channel: () => q }; } };'''

NUBE = r'''
window.NUBE = { ventas: [], ops: {}, ultimo: 100, llamadas: [], usadosNube: {} };
window.__sbrpc = async (nombre, args) => {
  if (nombre === 'caja_folio') return { data: { ok: true, caja_id: 1, numero: 1, venta_local: true, ultimo: NUBE.ultimo }, error: null };
  if (nombre === 'cupon_premio_usado') {
    const u = NUBE.usadosNube[args.p_cupon];
    return { data: u ? { ok: true, usado: true, ...u } : { ok: true, usado: false }, error: null };
  }
  if (nombre === 'caja_datos_sin_internet') return { data: null, error: { message: 'x' } };
  return { data: null, error: { message: 'no simulada ' + nombre } };
};
window.rpc = async (nombre, a = {}) => {
  NUBE.llamadas.push({ nombre, a: JSON.parse(JSON.stringify(a)) });
  if (RED.sin && nombre !== 'caja_subir' && nombre !== 'estado_caja') return { ok: false, motivo: 'error_red', red: true };
  marcarRed(true);
  if (nombre === 'estado_caja') return { ok: true, ...S.estado };
  if (nombre === 'caja_subir' && a.p_tipo === 'venta') {
    if (NUBE.ops[a.p_id_local]) return { ...NUBE.ops[a.p_id_local], repetida: true };
    const d = a.p_datos, folio = d.folio_caja || ++NUBE.ultimo;
    NUBE.ventas.push({ folio, datos: d });
    const r = { ok: true, estado: 'ok', folio, total: d.total_caja, efectivo: 0, cambio: 0, tarjeta: 0, renglones: [] };
    NUBE.ops[a.p_id_local] = r; return r;
  }
  if (nombre === 'cambiar_forma_pago') return { ok: true, folio: 5, total: 98, antes: 'efectivo', despues: 'Premio Modelo (cupón ' + a.p_cupon + ')', efectivo: 0, tarjeta: 0, premio: 98, cupon: a.p_cupon };
  return { ok: true };
};
'''

PREPARAR = r'''
() => {
  localStorage.clear();
  S.estado = { turno: { id: 't1', empleado: 'Cajero', abierto_en: new Date(Date.now() - 3600e3).toISOString(), retiro: null },
               configuracion: { dias_devolucion_envase: 3, limite_retiro_seguridad: 3000, tope_fondo: 1000 }, tienda: 'San José', caja: 'Caja 1' };
  S.yo = { id: 'e1', nombre: 'Cajero' };
  RED.sin = false; RED.sin22 = false; RED.sinSesion = false;
  window.turnoEnCola = () => false;
  window.HTMLS = [];
  window.imprimir = html => HTMLS.push(html);          // el ticket que saldría en papel
  window.TICKETS = [];
  window.imprimirVentaOriginal = imprimirVenta;
  window.imprimirVenta = (r, l, c) => { TICKETS.push(JSON.parse(JSON.stringify(r))); imprimirVentaOriginal(r, l, c); };
  window.imprimirCajon = () => {};
  window.programarDatosSI = () => {};
  S.productos = [{ id: 'p1', nombre: 'CORONA EXTRA MEDIA', precio_venta: 98, codigo_barras: '1', canje_modelo: true },
                 { id: 'p2', nombre: 'SABRITAS', precio_venta: 20, codigo_barras: '2', canje_modelo: false }];
  S.porId = new Map(S.productos.map(p => [p.id, p]));
  S.promos = []; S.kits = new Map(); S.clientes = []; S.cliente = null; S.deposito = { monto: 0, detalle: '' };
  S.ultimoCobro = null; S.cobrando = false; S.cobroPend = null; S.retiroLocal = null;
  guardarLS('caja-folio', { caja_id: 1, numero: 1, venta_local: true, ultimo: 100 });
  mostrar('pVenta');
  return true;
}
'''

PRUEBAS = r'''async () => {
  const esperar = ms => new Promise(r => setTimeout(r, ms));
  const out = []; const ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: info === undefined ? '' : JSON.stringify(info) });
  const poner = (...ids) => { S.lineas = ids.map(id => { const p = S.porId.get(id); return { producto_id: id, cantidad: 1, nombre: p.nombre, precio: p.precio_venta }; }); };
  const sel = () => ($('modal').querySelector('.formas button.sel') || {}).dataset?.f;
  const texto = id => ($(id) && $(id).innerText) || '';

  // 1) Ventana de cobro: botón Premio Modelo
  poner('p1'); abrirCobro();
  ok('1a hay botón Premio Modelo', !!$('modal').querySelector('[data-f="premio"]'));
  $('modal').querySelector('[data-f="premio"]').click();
  ok('1b al elegirlo: pide cupón, no pide efectivo', sel() === 'premio' && !$('cbPremioW').classList.contains('oculto') && $('cbEfectivoW').classList.contains('oculto'), sel());
  ok('1c dice que no se cobra', /no se cobra/.test(texto('cbCambio')), texto('cbCambio'));
  ok('1d el cursor queda en el cupón', document.activeElement && document.activeElement.id === 'cbCupon');
  cerrarModal();

  // 2) Producto que no es de Modelo: no deja
  poner('p1', 'p2'); abrirCobro();
  $('modal').querySelector('[data-f="premio"]').click();
  ok('2 con Sabritas no deja usar premio y lo dice', sel() === 'efectivo' && /SABRITAS/.test(texto('cbMsg')), { sel: sel(), msg: texto('cbMsg') });
  cerrarModal();

  // 3) Mayoreo: no deja
  poner('p1'); S.cliente = { id: 'c1', nombre: 'Cliente mayoreo' }; abrirCobro();
  $('modal').querySelector('[data-f="premio"]').click();
  ok('3 mayoreo no deja usar premio', sel() !== 'premio' && /mayoreo/i.test(texto('cbMsg')), texto('cbMsg'));
  cerrarModal(); S.cliente = null;

  // 4) Sin cupón no cobra
  poner('p1'); abrirCobro(); $('modal').querySelector('[data-f="premio"]').click();
  $('cbOk').click(); await esperar(50);
  ok('4 sin cupón no cobra', TICKETS.length === 0 && /cupón/.test(texto('cbMsg')), texto('cbMsg'));
  return out;
}'''

PRUEBAS2 = r'''async () => {
  const esperar = ms => new Promise(r => setTimeout(r, ms));
  const out = []; const ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: info === undefined ? '' : JSON.stringify(info) });
  const poner = (...ids) => { S.lineas = ids.map(id => { const p = S.porId.get(id); return { producto_id: id, cantidad: 1, nombre: p.nombre, precio: p.precio_venta }; }); };
  const texto = id => ($(id) && $(id).innerText) || '';
  const sel = () => ($('modal').querySelector('.formas button.sel') || {}).dataset?.f;

  // 5) (lo escrito con el teclado viene de Playwright) el cupón se escribió sin cambiar la forma de pago
  ok('5 escribir "tec 123" en el cupón no cambia la forma de pago', sel() === 'premio' && $('cbCupon').value === 'tec 123', { sel: sel(), v: $('cbCupon').value });

  // 6) Cobrar con premio
  $('cbOk').click(); await esperar(300);
  const t = TICKETS[TICKETS.length - 1] || {};
  ok('6a sale el ticket con premio = total y efectivo 0', TICKETS.length === 1 && Number(t.premio) === 98 && Number(t.efectivo) === 0 && t.cupon === 'TEC123', t);
  const v = NUBE.ventas[NUBE.ventas.length - 1] || {};
  ok('6b sube a la nube con cupon_premio TEC123, sin tarjeta ni recibido', v.datos && v.datos.cupon_premio === 'TEC123' && !v.datos.tarjeta && v.datos.recibido == null && v.datos.modo === 'local', v.datos);
  const h = HTMLS[HTMLS.length - 1] || '';
  ok('6c el papel dice Premio Modelo y el cupón', /Premio Modelo/.test(h) && /TEC123/.test(h));
  ok('6d al lado dice "Entrega el premio"', /Entrega el premio/.test(texto('ultimaVenta')) && /TEC123/.test(texto('ultimaVenta')), texto('ultimaVenta'));

  // 7) El mismo cupón otra vez (en esta caja): no deja
  S.ultimoCobro = null; poner('p1'); abrirCobro(); $('modal').querySelector('[data-f="premio"]').click();
  $('cbCupon').value = 'tec123'; $('cbOk').click(); await esperar(100);
  ok('7 cupón repetido en esta caja: no cobra', TICKETS.length === 1 && /YA se usó/.test(texto('cbMsg')), texto('cbMsg'));
  cerrarModal();

  // 8) Cupón ya usado en la otra tienda (la nube lo dice): no deja
  NUBE.usadosNube['XYZ999'] = { folio: 15, caja_num: 1, tienda: 'Pioneros', fecha: new Date().toISOString() };
  S.ultimoCobro = null; poner('p1'); abrirCobro(); $('modal').querySelector('[data-f="premio"]').click();
  $('cbCupon').value = 'xyz999'; $('cbOk').click(); await esperar(100);
  ok('8 cupón usado en Pioneros: no cobra y dice dónde', TICKETS.length === 1 && /Pioneros/.test(texto('cbMsg')) && /C1-0015/.test(texto('cbMsg')), texto('cbMsg'));
  cerrarModal();

  // 9) Con depósito de envase: el depósito se cobra en efectivo
  S.ultimoCobro = null; poner('p1'); S.deposito = { monto: 12, detalle: '2 botellas' }; abrirCobro(); $('modal').querySelector('[data-f="premio"]').click();
  ok('9a con depósito sí pide efectivo', !$('cbEfectivoW').classList.contains('oculto'));
  $('cbCupon').value = 'DEP001'; $('cbOk').click(); await esperar(50);
  ok('9b sin el efectivo del depósito no cobra', TICKETS.length === 1 && /depósito/.test(texto('cbMsg')), texto('cbMsg'));
  $('cbRecibido').value = '20'; $('cbOk').click(); await esperar(300);
  const t9 = TICKETS[TICKETS.length - 1] || {};
  ok('9c efectivo = depósito (12), premio = productos (98), cambio 8', TICKETS.length === 2 && Number(t9.efectivo) === 12 && Number(t9.premio) === 98 && Number(t9.cambio) === 8, t9);
  S.deposito = { monto: 0, detalle: '' };

  // 10) Venta normal sigue igual
  S.ultimoCobro = null; poner('p2'); abrirCobro(); $('cbRecibido').value = '50'; $('cbOk').click(); await esperar(300);
  const t10 = TICKETS[TICKETS.length - 1] || {};
  ok('10 venta normal en efectivo: sin premio', TICKETS.length === 3 && Number(t10.efectivo) === 20 && !(Number(t10.premio) > 0) && Number(t10.cambio) === 30, t10);

  // 11) Corte X sin internet: el premio va aparte y no suma al efectivo
  guardarLS('caja-si-datos', { ok: true, turno_id: 't1', recibido_en: Date.now() - 3600e3, ventas: [],
    corte: { ok: true, ventas: 0, vendido: 0, tarjeta: 0, depositos_cobrados: 0, cancelaciones: 0, cancelaciones_importe: 0,
      cuenta: { fondo: 500, ventas_efectivo: 0, depositos_en_ventas: 0, entradas: 0, retiros: 0, gastos: 0, proveedores: 0, depositos_devueltos: 0,
        envases_comprados: 0, otros: 0, debe_haber: 500, tarjeta: 0, cobros_tarjeta: 0, cambios_pago: 0, ventas_n: 0, ventas_total: 0,
        efectivo_productos: 0, depositos_efectivo: 0, devoluciones_clientes: 0, retiros_seguridad: 0, retiros_voluntarios: 0, retiros_otros: 0,
        premio: 0, cobros_premio: 0 } } });
  const cx = corteXSinInternet(), k = cx.r.cuenta;
  ok('11a premio 196 en 2 cupones', Number(k.premio) === 196 && Number(k.cobros_premio) === 2, { premio: k.premio, n: k.cobros_premio });
  ok('11b debe haber = 500 + 12 (depósito) + 20 (Sabritas)', Number(k.debe_haber) === 532, k.debe_haber);
  const x = cuentaCorteX(cx.r);
  ok('11c el resumen trae la línea del premio y el total la suma', x.resumen.some(([t, m]) => /Premio Modelo/.test(t) && m === dinero(196)) && x.resumen.some(([t, m]) => /^Total cobrado/.test(t) && m === dinero(196 + 12 + 20)), x.resumen);

  // 12) Ventas del turno sin internet: así se ve el pago
  const vs = ventasTurnoSI(), vp = vs.find(v => v.cupon_premio === 'TEC123');
  ok('12a la venta con premio: efectivo 0, premio 98', vp && Number(vp.pago_efectivo) === 0 && Number(vp.pago_premio) === 98, vp);
  ok('12b "Pago" dice Premio Modelo con su cupón', vp && /Premio Modelo/.test(textoPago(vp)) && /TEC123/.test(textoPago(vp)), vp && textoPago(vp));

  // 13) Cancelar sin internet una venta con premio: no sale dinero (solo el depósito)
  const vd = vs.find(v => v.cupon_premio === 'DEP001');
  const c = cuentaCancelacion(vd, null);
  ok('13a devolver: efectivo 12 (depósito), tarjeta 0, premio 98', c.efectivo === 12 && c.tarjeta === 0 && c.premio === 98, c);
  const cn = cuentaCancelacion(vs.find(v => v.cupon_premio === 'TEC123'), null);
  ok('13b sin depósito: no se devuelve dinero', cn.efectivo === 0 && cn.tarjeta === 0 && cn.premio === 98, cn);
  const cs = cuentaCancelacion(vs.find(v => !v.cupon_premio), null);
  ok('13c venta normal: igual que antes', cs.efectivo === 20 && cs.tarjeta === 0 && cs.premio === 0, cs);

  // 14) Al cancelar completa la de TEC123, el cupón queda libre en esta caja
  encolar('cancelacion', { turno_id: 't1', venta_id_local: vs.find(v => v.cupon_premio === 'TEC123').id_local, causa: 'x', completa: true, devolver_efectivo: 0, devolver_tarjeta: 0, devolver_premio: 98 });
  ok('14a cancelada completa: el cupón ya no cuenta como usado', !cuponUsadoAqui('TEC123'), cuponUsadoAqui('TEC123'));
  const cx2 = corteXSinInternet();
  ok('14b el Corte X baja el premio a 98 y 1 cupón', Number(cx2.r.cuenta.premio) === 98 && Number(cx2.r.cuenta.cobros_premio) === 1, cx2.r.cuenta);

  // 15) Cambiar pago a Premio Modelo (con internet)
  RED.sin = false;
  cambiarPago({ id: 'v9', folio: 5, total: 98, total_productos: 98, total_depositos: 0, pago_efectivo: 98, pago_tarjeta: 0, pago_premio: 0 });
  $('modal').querySelector('[data-f="premio"]').click();
  ok('15a pide el cupón y dice que el efectivo baja', !$('cpPrW').classList.contains('oculto') && /efectivo de la caja .*MENOS/.test(texto('cpEfecto')) && /Premios Modelo .*MÁS/.test(texto('cpEfecto')), texto('cpEfecto'));
  $('cpCupon').value = 'cam 777';
  if ($('cpaQuien')) $('cpaQuien').value = 'e1'; if ($('cpaNip')) $('cpaNip').value = '1234';
  $('cpOk').click(); await esperar(100);
  const ll = NUBE.llamadas.filter(l => l.nombre === 'cambiar_forma_pago').pop();
  ok('15b manda p_forma premio y p_cupon CAM777', ll && ll.a.p_forma === 'premio' && ll.a.p_cupon === 'CAM777', ll && ll.a);
  ok('15c imprime el comprobante con el premio', HTMLS.some(h => /CAMBIO DE FORMA DE PAGO/.test(h) && /CAM777/.test(h)));
  cerrarModal();
  return out;
}'''


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        pg = await b.new_page()
        await pg.add_init_script(FALSO_SUPABASE)
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        errores = []
        pg.on('pageerror', lambda e: errores.append(str(e)))
        await pg.goto('file://' + ARCHIVO)
        await pg.wait_for_timeout(600)
        errores.clear()
        await pg.evaluate(NUBE)
        await pg.evaluate(PREPARAR)
        res = await pg.evaluate(PRUEBAS)
        # 5) Escribir el cupón con el teclado de verdad (E, T, C, P son teclas de forma de pago fuera del cupón)
        await pg.focus('#cbCupon')
        await pg.keyboard.type('tec 123')
        res += await pg.evaluate(PRUEBAS2)
        bien = sum(1 for r in res if r['ok'])
        for r in res:
            print(('OK   ' if r['ok'] else 'FALLA') + ' ' + r['nombre'] + ('' if r['ok'] else '  -> ' + r['info']))
        print(f'{bien}/{len(res)}')
        if errores: print('ERRORES JS:', errores[:5])
        await b.close()
asyncio.run(main())
