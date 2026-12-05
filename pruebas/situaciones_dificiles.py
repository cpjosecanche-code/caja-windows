"""Pruebas de situaciones difíciles de la caja (5 dic 2026).

Corren la caja (caja/index.html) en un navegador de prueba con una NUBE SIMULADA que se pone en lugar de Supabase.
A diferencia de venta_local.py, aquí NO se reemplaza la función rpc() de la caja: se usa la de verdad (con su
tiempo límite de 12 s), y lo que se simula es lo que contesta Supabase. Así se prueba lo mismo que pasa en la tienda.

La nube simulada tiene 5 modos:
  ok        contesta normal (con `demora` ms)
  caida     no hay internet: no llega nada a la nube
  perdida   la nube SÍ guarda, pero la respuesta no regresa (el internet se fue a medio camino)
  lenta     la nube tarda `demora` ms (p. ej. 30 s); la caja se cansa a los 12 s, pero la nube igual guarda
  error500  error del sistema (una función de Supabase falla): no es falta de internet

Situaciones:
  A  internet que se va a medio cobro / a medio guardar
  B  nube que tarda 30 segundos
  C  Enter / clic / Esc dos veces en cada ventana que guarda
  D  computadora que se apaga con ventas sin subir (y a media subida)
  E  error del sistema (500)

Uso:  python3 pruebas/situaciones_dificiles.py [caja/index.html] [--rapido]
      --rapido se salta las pruebas de 30 s.
Se corren antes de publicar cada versión nueva de la caja.
"""
import asyncio, json, sys, os
from playwright.async_api import async_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
ARCHIVO = args[0] if args else os.path.join(AQUI, '..', 'caja', 'index.html')
ARCHIVO = os.path.abspath(ARCHIVO)
RAPIDO = '--rapido' in sys.argv

# Supabase de mentira: sb.rpc() pasa a la nube simulada (y respeta el tiempo límite de la caja)
FALSO_SUPABASE = r'''window.supabase = { createClient: () => { const q = new Proxy(function(){}, { get: (t,k) => k==='then' ? undefined : q, apply: () => q });
  const rpc = (nombre, args) => {
    const p = window.__nube ? window.__nube(nombre, args) : Promise.resolve({ data: null, error: { message: 'sin nube', code: 'PGRST202' } });
    p.abortSignal = sig => new Promise(res => {
      sig.addEventListener('abort', () => res({ data: null, error: { message: 'AbortError: signal is aborted without reason', code: '20' } }));
      p.then(res);
    });
    return p;
  };
  return { auth: { getSession: async () => ({ data: { session: null } }), onAuthStateChange: () => ({ data: {} }), signOut: async()=>({}) },
           rpc, from: () => q, storage: { from: () => ({ getPublicUrl: () => ({ data: {} }) }) }, channel: () => q }; } };'''

NUBE = r'''
window.NUBE = null;
window.nubeNueva = () => { window.NUBE = { modo: 'ok', demora: 0, registros: [], ops: {}, ultimo: 0, venta_local: true, numero: 1, caja_id: 1, llamadas: [], cortados: {} }; };
nubeNueva();
const dormir = ms => new Promise(r => setTimeout(r, ms));
const ERR_RED = { data: null, error: { message: 'TypeError: Failed to fetch', code: '' } };
// Lo que GUARDA algo en la nube. Lo demás (consultas) no cuenta.
const ESCRIBEN = new Set(['caja_subir', 'cobrar', 'retiro_seguridad', 'retiro_voluntario', 'registrar_gasto', 'registrar_entrada_efectivo',
  'pago_proveedor', 'saldo_proveedor', 'cancelar_venta', 'cambiar_forma_pago', 'hacer_corte', 'registrar_recepcion', 'devolver_deposito',
  'comprar_envase', 'producto_provisional', 'precio_provisional', 'producto_pendiente_compra', 'corte_x']);
const sinP = a => Object.fromEntries(Object.entries(a || {}).map(([k, v]) => [k.replace(/^p_/, ''), v]));
function aplicar(nombre, a) {
  const N = NUBE;
  if (nombre === 'caja_folio') return { ok: true, caja_id: N.caja_id, numero: N.numero, venta_local: N.venta_local, ultimo: N.ultimo };
  if (nombre === 'estado_caja') return { ok: true, ...JSON.parse(JSON.stringify(S.estado || {})) };
  if (nombre === 'caja_subir') {
    // Con internet la nube real acepta solo estos tipos (paso 58a; antes del 58a solo venta y retiro)
    const conInternet = N.sin58a ? ['venta', 'retiro'] : ['venta', 'retiro', 'gasto', 'entrada', 'saldo_proveedor', 'compra_envase'];
    if (!a.p_hecha_en && !conInternet.includes(a.p_tipo)) return { ok: false, motivo: 'operacion_no_valida' };
    if (N.ops[a.p_id_local]) return { ...N.ops[a.p_id_local], repetida: true };   // la nube nunca repite un id_local
    const d = a.p_datos || {};
    let r;
    if (a.p_tipo === 'venta') {
      const folio = d.folio_caja && !N.registros.some(x => x.folio === d.folio_caja) ? d.folio_caja : Math.max(N.ultimo, ...N.registros.map(x => x.folio || 0)) + 1;
      N.ultimo = Math.max(N.ultimo, folio);
      r = { ok: true, estado: 'ok', folio, total: d.total_caja, efectivo: d.total_caja - (d.tarjeta || 0), cambio: (d.recibido || 0) - d.total_caja,
            tarjeta: d.tarjeta || 0, renglones: [], retiro: null, folio_cambiado: !!d.folio_caja && d.folio_caja !== folio };
      N.registros.push({ tipo: 'venta', folio, total: d.total_caja, id_local: a.p_id_local });
    } else if (a.p_tipo === 'corte' && N.cortados[d.turno_id]) {
      r = { ok: true, estado: 'rechazada', motivo_rechazo: 'turno_no_abierto' };
    } else {
      if (a.p_tipo === 'corte') N.cortados[d.turno_id] = true;
      r = { ok: true, estado: 'ok', ...d, monto: d.monto || (d.monto_caja || 0) + (d.monto_caja_fuerte || 0) };
      N.registros.push({ tipo: a.p_tipo, id_local: a.p_id_local, monto: r.monto });
    }
    N.ops[a.p_id_local] = r;
    return r;
  }
  if (nombre === 'hacer_corte') {
    if (N.cortados[a.p_turno]) return { ok: false, motivo: 'turno_no_abierto' };
    N.cortados[a.p_turno] = true;
  }
  if (ESCRIBEN.has(nombre)) {
    const d = sinP(a);
    const r = { ok: true, ...d, monto: d.monto || (d.monto_caja || 0) + (d.monto_caja_fuerte || 0), cajero: 'Cajero', tipo: d.tipo || nombre, folio: 9000 + N.registros.length };
    N.registros.push({ tipo: nombre, monto: r.monto, directo: true });
    return r;
  }
  if (nombre === 'caja_datos_sin_internet') return null;
  return { ok: true };
}
window.__nube = async (nombre, a) => {
  const N = NUBE, modo = N.modo;
  N.llamadas.push({ nombre, t: Date.now(), modo });
  if (modo === 'caida') { await dormir(30); return ERR_RED; }
  if (modo === 'error500') { await dormir(30); return { data: null, error: { message: 'column "r" does not exist', code: '42703' } }; }
  await dormir(N.demora);
  const data = aplicar(nombre, a);
  if (modo === 'perdida' && ESCRIBEN.has(nombre)) return ERR_RED;   // sí se guardó, pero la respuesta se perdió
  return { data, error: null };
};
// Cuántas cosas de cada tipo quedaron guardadas en la nube (gasto directo y gasto por la cola cuentan igual)
const MISMO = { registrar_gasto: 'gasto', registrar_entrada_efectivo: 'entrada', retiro_seguridad: 'retiro', comprar_envase: 'compra_envase',
  devolver_deposito: 'devolucion_envase', hacer_corte: 'corte', registrar_recepcion: 'recepcion', cancelar_venta: 'cancelacion', cobrar: 'venta' };
window.contar = tipo => NUBE.registros.filter(x => (MISMO[x.tipo] || x.tipo) === tipo).length;
true;
'''

PREPARAR = r'''
(borrar) => {
  if (borrar) localStorage.clear();
  nubeNueva();
  S.estado = { ok: true, turno: { id: 't1', retiro: null, empleado_id: 'e1', empleado: 'Cajero', abierto_en: new Date().toISOString() }, configuracion: { dias_devolucion_envase: 3, limite_retiro_seguridad: 3000, gasto_insumos_sin_autorizacion: 300, tope_fondo: 2500 }, tienda: 'San José' };
  guardarLS('caja-proveedores', ['CERVECERIA MODELO', 'SABRITAS']);
  window.salirAEmpleados = () => {};
  S.yo = { id: 'e1', nombre: 'Cajero', rol: 'cajero' };
  S.empleados = [{ id: 'e1', nombre: 'Cajero', rol: 'cajero' }, { id: 'e2', nombre: 'Joel', rol: 'encargado' }];
  RED.sin = false; RED.sin22 = false; RED.sinSesion = false;
  window.turnoEnCola = () => false;
  window.TICKETS = []; window.SALIDAS = [];
  window.imprimirVenta = (r) => TICKETS.push({ folio: r.folio, sin_internet: !!r.sin_internet, t: Date.now() });
  window.imprimirSalida = (titulo) => SALIDAS.push(titulo);
  window.imprimirCajon = () => {};
  window.programarDatosSI = () => {};
  S.productos = [{ id: 'p1', nombre: 'CORONA LIGHT 6', precio_venta: 98, codigo_barras: '1' }, { id: 'p2', nombre: 'SABRITAS', precio_venta: 20, codigo_barras: '2' }];
  S.porId = new Map(S.productos.map(p => [p.id, p]));
  S.promos = []; S.kits = []; S.clientes = []; S.cliente = null; S.deposito = { monto: 0, detalle: '' };
  S.ultimoCobro = null; S.cobrando = false; S.cobroPend = null; S.retiroLocal = null; S.lineas = [];
  if ($('fondoModal').classList.contains('activo')) cerrarModal();
  mostrar('pVenta');
  return true;
}
'''

# Funciones de ayuda dentro de la página
AYUDA = r'''
window.esperar = ms => new Promise(r => setTimeout(r, ms));
window.poner = (id, cant = 1) => { const p = S.porId.get(id); S.lineas = [{ producto_id: id, cantidad: cant, nombre: p.nombre, precio: p.precio_venta }]; if (window.pintarLineas) pintarLineas(); };
window.tecla = (key, el) => (el || document.activeElement || document).dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
window.cola = () => leerCola();
window.ventanaAbierta = () => $('fondoModal').classList.contains('activo');
window.textoVentana = () => ($('modal').innerText || '').replace(/\s+/g, ' ').slice(0, 160);
// Escribe en un cuadro como lo haría el cajero (dispara input)
window.escribir = (id, v) => { const i = $(id); i.value = v; i.dispatchEvent(new Event('input', { bubbles: true })); i.dispatchEvent(new Event('change', { bubbles: true })); };
// Doble golpe: dos clics al botón seguidos + Enter dos veces (lo que hace un cajero con prisa)
// Cierra todo lo que haya quedado abierto (también ventanas que se abren tarde) antes del siguiente caso
// Sube la cola de verdad (si la subida automática de cada 20 s estaba a medias con la nube caída, se espera y se vuelve a intentar)
window.subirTodo = async () => { for (let i = 0; i < 4 && (i === 0 || cola().length); i++) { if (i) await esperar(300); await subirPendientes(); } };
window.limpiar = async () => { for (let i = 0; i < 8; i++) { await esperar(400); S.cobrando = false; if (ventanaAbierta()) cerrarModal(); } };
window.dobleGolpe = async id => { const b = $(id); b.click(); b.click(); await esperar(5); if ($(id)) { tecla('Enter', $(id)); tecla('Enter', $(id)); } };
true;
'''

async def nueva_pagina(b, ctx=None):
    ctx = ctx or await b.new_context()
    pg = await ctx.new_page()
    await pg.add_init_script(FALSO_SUPABASE)
    await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
    pg.errores = []
    pg.on('pageerror', lambda e: pg.errores.append(str(e)))
    await pg.goto('file://' + ARCHIVO)
    await pg.wait_for_timeout(600)
    pg.errores.clear()
    await pg.evaluate(NUBE)
    await pg.evaluate(AYUDA)
    return ctx, pg

RESULTADOS = []
def anotar(lista):
    for r in lista:
        RESULTADOS.append(r)
        marca = 'OK   ' if r['ok'] else ('AVISO' if r.get('esperada') else 'FALLA')
        print(marca + ' ' + r['nombre'] + ('' if r['ok'] else '  -> ' + r.get('info', '')), flush=True)

# Cada bloque es una función JS que regresa [{nombre, ok, info, esperada}]
# `esperada`: falla conocida que se arregla en la versión indicada (no detiene la publicación de ESTA versión).
COMUN = r'''
const ESPERADAS = window.ESPERADAS || {};
const out = []; const ok = (nombre, cond, info, esperada) => out.push({ nombre, ok: !!cond, info: info === undefined ? '' : JSON.stringify(info), esperada: esperada || null });
const cobrar = async (rec = '200') => { abrirCobro(); if (!$('cbOk')) return false; $('cbRecibido').value = rec; $('cbOk').click(); return true; };
'''

A_MEDIO_COBRO = COMUN + r'''
// A1. Venta guardada primero en la computadora: el internet se va justo cuando sube (la nube sí la guardó)
await actualizarFolioCaja();
NUBE.modo = 'perdida';
poner('p1'); await cobrar(); await esperar(400);
ok('A1a ticket impreso una vez', TICKETS.length === 1, TICKETS);
ok('A1b se queda en la cola (no supo la respuesta)', cola().length === 1, cola().length);
NUBE.modo = 'ok'; await subirTodo();
ok('A1c al regresar: UNA venta en la nube, cola vacía', contar('venta') === 1 && cola().length === 0, NUBE.registros);

// A2. Interruptor apagado (espera a la nube): la respuesta se pierde, la caja cobra "sin internet" con el MISMO id
NUBE.venta_local = false; await actualizarFolioCaja(); RED.sin = false; S.ultimoCobro = null;
NUBE.modo = 'perdida'; poner('p2'); await cobrar('20'); await esperar(400);
ok('A2a ticket sin internet impreso una vez', TICKETS.length === 2 && TICKETS[1].sin_internet, TICKETS);
NUBE.modo = 'ok'; RED.sin = false; await subirTodo();
ok('A2b al subir no se duplica (2 ventas en total)', contar('venta') === 2 && cola().length === 0, NUBE.registros);
NUBE.venta_local = true; await actualizarFolioCaja();

// A3. Se va el internet a medio cobro y el cajero, desesperado, aprieta Esc y vuelve a cobrar
NUBE.venta_local = false; await actualizarFolioCaja(); RED.sin = false; S.ultimoCobro = null;
NUBE.modo = 'perdida'; NUBE.demora = 1500; poner('p1', 2); abrirCobro(); $('cbRecibido').value = '200'; $('cbOk').click();
await esperar(200); tecla('Escape'); tecla('Escape'); abrirCobro(); if ($('cbOk')) $('cbOk').click();
await esperar(2500); NUBE.modo = 'ok'; NUBE.demora = 0; RED.sin = false; await subirTodo(); await esperar(100);
ok('A3 Esc + volver a cobrar a medio cobro: 3 ventas en total (no 4)', contar('venta') === 3, NUBE.registros.map(x => x.tipo + ':' + x.total));
ok('A3b un solo ticket por esa venta', TICKETS.length === 3, TICKETS.length);
NUBE.venta_local = true; await actualizarFolioCaja();

// A6. Retiro de seguridad con respuesta perdida (usa la cola con id fijo)
NUBE.modo = 'perdida'; RED.sin = false;
abrirRetiro(); document.querySelectorAll('.rs-den').forEach(i => { i.value = i.dataset.den === '500' ? '6' : ''; i.dispatchEvent(new Event('input', { bubbles: true })); });
$('rsOk').click(); await esperar(600);
NUBE.modo = 'ok'; RED.sin = false; await subirTodo(); await esperar(100);
ok('A6 retiro con respuesta perdida: UN retiro en la nube', contar('retiro') === 1, NUBE.registros.filter(x => /retiro/.test(x.tipo)));
if (ventanaAbierta()) cerrarModal();
return out;
'''

B_NUBE_LENTA = COMUN + r'''
// B1. La nube tarda 30 s en una venta (interruptor apagado). La caja no debe quedarse trabada más de ~15 s,
//     y cuando la nube por fin la guarda, al subir de nuevo no se duplica.
NUBE.venta_local = false; await actualizarFolioCaja(); RED.sin = false;
NUBE.modo = 'lenta'; NUBE.demora = 30000;
poner('p1'); const t0 = Date.now(); await cobrar();
while (!TICKETS.length && Date.now() - t0 < 25000) await esperar(200);
const dt = Date.now() - t0;
ok('B1a la caja imprime (sin internet) antes de 15 s', TICKETS.length === 1 && dt < 15000, { dt, TICKETS });
ok('B1b la ventana de cobro ya no está abierta', !ventanaAbierta(), textoVentana());
await esperar(Math.max(0, 31000 - dt));                 // la nube termina de guardar la primera
NUBE.modo = 'ok'; NUBE.demora = 0; RED.sin = false; await subirTodo();
ok('B1c UNA venta en la nube', contar('venta') === 1 && cola().length === 0, NUBE.registros);
NUBE.venta_local = true; await actualizarFolioCaja();

// B2. Gasto con la nube tardando 30 s
NUBE.modo = 'lenta'; NUBE.demora = 30000; RED.sin = false;
abrirGasto(); escribir('gaConcepto', 'bolsas'); escribir('gaCaja', '40');
const t1 = Date.now(); $('gaOk').click();
while (ventanaAbierta() && Date.now() - t1 < 25000) await esperar(200);
ok('B2a el gasto no deja la caja trabada más de 15 s', Date.now() - t1 < 15000, Date.now() - t1);
await esperar(Math.max(0, 31000 - (Date.now() - t1)));
NUBE.modo = 'ok'; NUBE.demora = 0; RED.sin = false; await subirTodo();
ok('B2b UN gasto en la nube', contar('gasto') === 1, NUBE.registros.filter(x => /gasto/.test(x.tipo)));
if (ventanaAbierta()) cerrarModal();

// B3. Subida de la cola con la nube tardando 30 s: la caja sigue cobrando mientras tanto
NUBE.modo = 'caida'; RED.sin = false; poner('p2'); S.ultimoCobro = null; await cobrar('20'); await esperar(200);
NUBE.modo = 'lenta'; NUBE.demora = 30000; RED.sin = false; subirPendientes();
await esperar(300); S.ultimoCobro = null; poner('p1'); const t2 = Date.now(); await cobrar();
ok('B3 con la subida lenta la siguiente venta sale al instante', TICKETS.length === 3 && Date.now() - t2 < 1000, { n: TICKETS.length, dt: Date.now() - t2 });
await esperar(31000); NUBE.modo = 'ok'; NUBE.demora = 0; RED.sin = false; await subirTodo();
ok('B3b todo subió sin duplicar (3 ventas)', contar('venta') === 3 && cola().length === 0, { n: contar('venta'), cola: cola().length });
return out;
'''

# Ventanas que guardan algo. `soloInternet`: la caja no deja hacerlo sin internet. `ventanaSigue`: la ventana se queda abierta al terminar.
CASOS = r"""
const conteo = (pre, den, n) => document.querySelectorAll('.' + pre + '-den').forEach(i => { i.value = i.dataset.den === den ? String(n) : ''; i.dispatchEvent(new Event('input', { bubbles: true })); });
const elegirProv = id => { $(id).value = 'SABRITAS'; $(id).dispatchEvent(new Event('change', { bubbles: true })); };
window.CASOS = [
  { n: 'cobro', tipo: 'venta', abrir: async () => { poner('p1'); S.ultimoCobro = null; abrirCobro(); escribir('cbRecibido', '200'); }, boton: 'cbOk', tickets: true },
  { n: 'entrada de efectivo', tipo: 'entrada', abrir: async () => { abrirEntrada(); escribir('enMonto', '300'); escribir('enDesc', 'cambio'); if ($('enaNip')) escribir('enaNip', '1234'); }, boton: 'enOk' },
  { n: 'gasto', tipo: 'gasto', abrir: async () => { abrirGasto(); escribir('gaConcepto', 'hielo'); escribir('gaCaja', '60'); }, boton: 'gaOk' },
  { n: 'retiro de seguridad', tipo: 'retiro', abrir: async () => { abrirRetiro(); conteo('rs', '500', 6); }, boton: 'rsOk' },
  { n: 'retiro voluntario', tipo: 'retiro_voluntario', soloInternet: true, abrir: async () => { abrirRetiroVoluntario(); conteo('rv', '500', 2); escribir('rvaNip', '1234'); }, boton: 'rvOk' },
  { n: 'saldo a proveedor', tipo: 'saldo_proveedor', abrir: async () => { await abrirSaldoProveedor(); elegirProv('spProv'); escribir('spTotal', '350'); escribir('spaNip', '1234'); }, boton: 'spOk' },
  { n: 'comprar envase', tipo: 'compra_envase', ventanaSigue: true, abrir: async () => { abrirEnvases(); escribir('enSueltos', '4'); }, boton: 'enComprar' },
  { n: 'devolver depósito', tipo: 'devolucion_envase', soloInternet: true, ventanaSigue: true, abrir: async () => { abrirEnvases(); escribir('enFolio', 'C1-0005'); }, boton: 'enDev' },
  { n: 'corte de caja', tipo: 'corte', abrir: async () => { await abrirCorte(); conteo('co', '500', 2); escribir('coClip', '0'); escribir('coNip', '1111'); }, boton: 'coOk' },
];
true;
"""

# C: doble golpe en cada ventana. Se prueba con la nube lenta (1.5 s) y sin internet.
C_DOBLE = COMUN + r"""
for (const sinInternet of [false, true]) {
  for (const c of CASOS) {
    if (sinInternet && c.soloInternet) continue;
    PREPARAR_JS(true); await actualizarFolioCaja();
    await guardarNipLocal('e2', '1234'); await guardarNipLocal('e1', '1111');
    if (sinInternet) { NUBE.modo = 'caida'; RED.sin = true; } else { NUBE.modo = 'ok'; NUBE.demora = 1500; }
    await c.abrir();
    await dobleGolpe(c.boton);
    await esperar(2500);
    const impresos = (c.tickets ? TICKETS.length : SALIDAS.length);
    NUBE.modo = 'ok'; NUBE.demora = 0; RED.sin = false; await subirTodo(); await esperar(50);
    const guardadas = contar(c.tipo);
    ok(`C ${sinInternet ? 'sin internet' : 'nube lenta'} · ${c.n}: doble Enter/clic guarda 1 y la imprime 1 vez`, guardadas === 1 && impresos === 1,
       { guardadas, impresos, problemas: leerLS('caja-problemas', []).length, ventana: ventanaAbierta() ? textoVentana() : '' }, ESPERADAS['C' + (sinInternet ? 's' : 'l') + ':' + c.n]);
    await limpiar();
  }
}
// Esc dos veces: con la venta en pantalla, Esc abre el cobro y el segundo Esc lo cierra (no cobra nada)
PREPARAR_JS(true); await actualizarFolioCaja();
poner('p1'); tecla('Escape', document); tecla('Escape', document); await esperar(300);
ok('C Esc Esc con venta en pantalla: no cobra', contar('venta') === 0 && TICKETS.length === 0 && S.lineas.length === 1, { n: contar('venta'), lineas: S.lineas.length });
// Esc mientras se cobra con nube lenta: la ventana no se cierra
NUBE.venta_local = false; await actualizarFolioCaja(); NUBE.demora = 1500;
poner('p1'); abrirCobro(); escribir('cbRecibido', '200'); $('cbOk').click(); await esperar(100); tecla('Escape'); tecla('Escape');
ok('C Esc mientras cobra: la ventana sigue abierta', ventanaAbierta() || TICKETS.length === 1, textoVentana());
await esperar(1800);
ok('C Esc mientras cobra: 1 venta y 1 ticket', contar('venta') === 1 && TICKETS.length === 1, { n: contar('venta'), t: TICKETS.length });
return out;
"""

# A2: en CADA ventana, con internet, la nube guarda pero la respuesta se pierde. Después se reintenta / sube la cola.
A_TODAS = COMUN + r"""
for (const c of CASOS) {
  PREPARAR_JS(true); await actualizarFolioCaja();
  await guardarNipLocal('e2', '1234'); await guardarNipLocal('e1', '1111');
  NUBE.modo = 'perdida';
  await c.abrir(); $(c.boton).click(); await esperar(800);
  // si la caja pide "presiona otra vez" (corte) el cajero lo hace
  if (ventanaAbierta() && $(c.boton) && !c.ventanaSigue) { $(c.boton).click(); await esperar(800); }
  NUBE.modo = 'ok'; RED.sin = false; await subirTodo(); await esperar(50);
  const guardadas = contar(c.tipo), impresos = c.tickets ? TICKETS.length : SALIDAS.length;
  ok(`A respuesta perdida · ${c.n}: queda 1 en la nube`, guardadas === 1,
     { guardadas, impresos, problemas: leerLS('caja-problemas', []).map(x => x.tipo + ':' + x.motivo), ventana: ventanaAbierta() ? textoVentana() : '' }, ESPERADAS['A:' + c.n]);
  await limpiar();
}
return out;
"""

D_APAGADA = COMUN + r'''
// D1. Sin internet: 3 ventas + 1 gasto en la cola, y se apaga la computadora
NUBE.modo = 'caida'; RED.sin = true;
for (const p of ['p1', 'p2', 'p1']) { S.ultimoCobro = null; poner(p); await cobrar('200'); await esperar(100); }
abrirGasto(); escribir('gaConcepto', 'hielo'); escribir('gaCaja', '30'); $('gaOk').click(); await esperar(300);
return { cola: cola().length, tickets: TICKETS.map(t => t.folio) };
'''
D_DESPUES = COMUN + r'''
const quedaron = cola().length;
ok('D1a al prender: las 4 operaciones siguen en la cola', quedaron === 4, quedaron);
NUBE.modo = 'perdida';   // D2: empieza a subir pero el internet se va a media subida (la nube recibe y no contesta)
await subirTodo(); await esperar(100);
ok('D2a a media subida se quedan en la cola (no supo las respuestas)', cola().length > 0, cola().length);
return out;
'''
D_FINAL = COMUN + r'''
ok('D2b después de apagar otra vez: siguen en la cola', cola().length === 4, cola().length);
NUBE.modo = 'ok'; RED.sin = false; await subirTodo();
ok('D2c al regresar el internet: 3 ventas y 1 gasto en la nube, sin duplicar', contar('venta') === 3 && contar('gasto') === 1 && cola().length === 0,
   NUBE.registros.map(x => x.tipo));
return out;
'''

E_ERROR = COMUN + r'''
// E1. Error del sistema al cobrar con el interruptor apagado
NUBE.venta_local = false; await actualizarFolioCaja(); RED.sin = false;
NUBE.modo = 'error500'; poner('p1'); abrirCobro(); escribir('cbRecibido', '200'); $('cbOk').click(); await esperar(400);
const t = ($('cbMsg') && $('cbMsg').innerText) || '';
ok('E1a error del sistema: no se cobra dos veces ni se pierde', TICKETS.length <= 1 && cola().length <= 1, { tickets: TICKETS.length, cola: cola().length });
ok('E1b el mensaje dice que es error del sistema (no "revisa el internet")', !/internet/i.test(t) && /sistema|propietario/i.test(t), t);
ok('E1c no marca "sin internet" por un error del sistema', !RED.sin, RED.sin);
ok('E1d le avisa al propietario (avisar_error_caja)', NUBE.llamadas.some(x => x.nombre === 'avisar_error_caja'), NUBE.llamadas.map(x => x.nombre));
if (ventanaAbierta()) cerrarModal();
// E2. Error del sistema al subir la cola: la operación no se pierde y se reintenta
NUBE.venta_local = true; guardarLS('caja-folio', { ...folioCaja(), venta_local: true }); RED.sin = false; NUBE.modo = 'error500';
S.ultimoCobro = null; poner('p2'); await cobrar('20'); await esperar(400);
ok('E2a con error del sistema la venta local se queda guardada en la cola', cola().length >= 1, { cola: cola().length, t: TICKETS, v: ventanaAbierta() && textoVentana(), fc: folioCaja(), lineas: S.lineas.length, ll: NUBE.llamadas.slice(-6).map(x=>x.nombre+':'+x.modo) });
NUBE.modo = 'ok'; RED.sin = false; await subirTodo();
ok('E2b cuando se arregla, sube una sola vez', contar('venta') === 1 && cola().length === 0, NUBE.registros);
if (ventanaAbierta()) cerrarModal();
// F. Nube SIN el paso 58a (caja nueva con nube vieja): el gasto con internet se guarda con la función de antes
NUBE.sin58a = true; NUBE.modo = 'ok'; RED.sin = false;
abrirGasto(); escribir('gaConcepto', 'hielo'); escribir('gaCaja', '20'); $('gaOk').click(); await esperar(400);
ok('F nube sin paso 58a: el gasto se guarda igual (1)', contar('gasto') === 1 && !ventanaAbierta(), { reg: NUBE.registros.map(x => x.tipo), v: textoVentana() });
NUBE.sin58a = false;
return out;
'''

async def correr(pg, cuerpo):
    return await pg.evaluate('async () => {\n' + cuerpo + '\n}')

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg = await nueva_pagina(b)
        preparar = lambda borrar=True: pg.evaluate(PREPARAR, borrar)
        await pg.evaluate('window.PREPARAR_JS = ' + PREPARAR.strip())

        print('--- A. Internet que se va a medio cobro / a medio guardar', flush=True)
        await preparar(); await pg.evaluate("guardarNipLocal('e2', '1234')")
        anotar(await correr(pg, A_MEDIO_COBRO))
        await pg.evaluate(CASOS)
        anotar(await correr(pg, A_TODAS))

        print('--- C. Enter / clic / Esc dos veces', flush=True)
        await preparar()
        anotar(await correr(pg, C_DOBLE))

        print('--- D. Computadora apagada con ventas sin subir', flush=True)
        await preparar(); await pg.evaluate('actualizarFolioCaja()')
        info = await correr(pg, D_APAGADA)
        await pg.close()                                       # se "apaga"
        pg = await ctx.new_page(); await pg.add_init_script(FALSO_SUPABASE)
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        await pg.goto('file://' + ARCHIVO); await pg.wait_for_timeout(600)
        await pg.evaluate(NUBE); await pg.evaluate(AYUDA); await pg.evaluate(PREPARAR, False)
        await pg.evaluate('window.PREPARAR_JS = ' + PREPARAR.strip())
        anotar(await correr(pg, D_DESPUES))
        # se guarda lo que la nube ya recibió, se "apaga" otra vez y se prende
        nube = await pg.evaluate('JSON.stringify({ registros: NUBE.registros, ops: NUBE.ops, ultimo: NUBE.ultimo })')
        await pg.close()
        pg = await ctx.new_page(); await pg.add_init_script(FALSO_SUPABASE)
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        await pg.goto('file://' + ARCHIVO); await pg.wait_for_timeout(600)
        await pg.evaluate(NUBE); await pg.evaluate(AYUDA); await pg.evaluate(PREPARAR, False)
        await pg.evaluate('n => Object.assign(NUBE, JSON.parse(n))', nube)
        anotar(await correr(pg, D_FINAL))

        print('--- E. Error del sistema (500)', flush=True)
        await pg.evaluate('window.PREPARAR_JS = ' + PREPARAR.strip())
        await pg.evaluate(PREPARAR, True)
        anotar(await correr(pg, E_ERROR))

        if not RAPIDO:
            print('--- B. Nube que tarda 30 segundos (tarda ~2 min)', flush=True)
            await pg.evaluate(PREPARAR, True)
            anotar(await correr(pg, B_NUBE_LENTA))

        bien = sum(1 for r in RESULTADOS if r['ok'])
        conocidas = [r for r in RESULTADOS if not r['ok'] and r.get('esperada')]
        nuevas = [r for r in RESULTADOS if not r['ok'] and not r.get('esperada')]
        print(f'\n{bien}/{len(RESULTADOS)} bien · {len(conocidas)} fallas conocidas (se arreglan en la versión indicada) · {len(nuevas)} fallas nuevas')
        if getattr(pg, 'errores', None): print('ERRORES JS:', pg.errores[:5])
        await b.close()
        sys.exit(1 if nuevas else 0)

asyncio.run(main())
