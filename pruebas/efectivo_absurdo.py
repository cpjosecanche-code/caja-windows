import asyncio, json, sys
from playwright.async_api import async_playwright

ARCHIVO = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/caja-windows/caja/index.html'

FALSO_SUPABASE = '''window.supabase = { createClient: () => { const q = new Proxy(function(){}, { get: (t,k) => k==='then' ? undefined : q, apply: () => q });
  return { auth: { getSession: async () => ({ data: { session: null } }), onAuthStateChange: () => ({ data: {} }), signOut: async()=>({}) },
           rpc: (...a) => window.__sbrpc ? window.__sbrpc(...a) : q, from: () => q, storage: { from: () => ({ getPublicUrl: () => ({ data: {} }) }) }, channel: () => q }; } };'''

# Nube simulada: guarda ventas, respeta id_local (no repite), folio por caja, retiro, demora configurable
NUBE = r'''
window.NUBE = { demora: 0, ventas: [], ops: {}, ultimo: 862, venta_local: true, numero: 1, caja_id: 1, llamadas: [], retiro: null, caida: false };
const esperar = ms => new Promise(r => setTimeout(r, ms));
window.__sbrpc = async (nombre, args) => {
  if (nombre === 'caja_folio') return { data: { ok: true, caja_id: NUBE.caja_id, numero: NUBE.numero, venta_local: NUBE.venta_local, ultimo: NUBE.ultimo }, error: null };
  if (nombre === 'caja_datos_sin_internet') return { data: null, error: { message: 'x' } };
  return { data: null, error: { message: 'no simulada ' + nombre } };
};
window.rpc = async (nombre, a = {}) => {
  NUBE.llamadas.push({ nombre, a: JSON.parse(JSON.stringify(a)), t: Date.now() });
  if (RED.sin && nombre !== 'caja_subir' && nombre !== 'estado_caja') return { ok: false, motivo: 'error_red', red: true };
  if (NUBE.caida) { await esperar(50); marcarRed(false); return { ok: false, motivo: 'error_red', red: true }; }
  await esperar(NUBE.demora);
  marcarRed(true);
  if (nombre === 'estado_caja') return { ok: true, ...S.estado };
  if (nombre === 'caja_subir' && a.p_tipo === 'venta') {
    if (NUBE.ops[a.p_id_local]) return { ...NUBE.ops[a.p_id_local], repetida: true };
    const d = a.p_datos;
    let folio = d.folio_caja && !NUBE.ventas.some(v => v.folio === d.folio_caja) ? d.folio_caja : Math.max(NUBE.ultimo, ...NUBE.ventas.map(v => v.folio)) + 1;
    NUBE.ultimo = Math.max(NUBE.ultimo, folio);
    const tarde = a.p_hecha_en && (Date.now() - new Date(a.p_hecha_en)) > 5 * 60000;
    const v = { folio, total: d.total_caja, modo: d.modo || null, sin_conexion: !!a.p_hecha_en && !(d.modo === 'local' && !tarde), id_local: a.p_id_local, folio_caja: d.folio_caja || null };
    NUBE.ventas.push(v);
    const r = { ok: true, estado: 'ok', folio, total: d.total_caja, efectivo: d.total_caja - (d.tarjeta || 0), cambio: (d.recibido || 0) - d.total_caja, tarjeta: d.tarjeta || 0,
                renglones: [], retiro: NUBE.retiro, folio_cambiado: !!d.folio_caja && d.folio_caja !== folio };
    NUBE.ops[a.p_id_local] = r;
    return r;
  }
  if (nombre === 'cobrar') return { ok: false, motivo: 'no_simulada' };
  return { ok: true };
};
'''

PREPARAR = r'''
() => {
  localStorage.clear();
  S.estado = { turno: { id: 't1', retiro: null }, configuracion: { dias_devolucion_envase: 3, limite_retiro_seguridad: 3000 }, tienda: 'San José' };
  S.yo = { id: 'e1', nombre: 'Cajero' };
  RED.sin = false; RED.sin22 = false; RED.sinSesion = false;
  window.turnoEnCola = () => false;
  window.TICKETS = [];
  window.imprimirVenta = (r) => TICKETS.push({ folio: r.folio, sin_internet: !!r.sin_internet, t: Date.now() });
  window.imprimirCajon = () => {};
  window.programarDatosSI = () => {};
  window.abrirRetiro = () => { window.RETIRO_ABIERTO = (window.RETIRO_ABIERTO || 0) + 1; };
  S.productos = [{ id: 'p1', nombre: 'CORONA LIGHT 6', precio_venta: 98, codigo_barras: '1' }, { id: 'p2', nombre: 'SABRITAS', precio_venta: 20, codigo_barras: '2' }];
  S.porId = new Map(S.productos.map(p => [p.id, p]));
  S.promos = []; S.kits = []; S.clientes = []; S.cliente = null; S.deposito = { monto: 0, detalle: '' };
  S.ultimoCobro = null; S.cobrando = false; S.cobroPend = null; S.retiroLocal = null;
  mostrar('pVenta');
  return true;
}
'''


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
        res = await pg.evaluate(r"""async () => {
          const esperar = ms => new Promise(r => setTimeout(r, ms));
          const out = []; const ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: info === undefined ? '' : JSON.stringify(info) });
          const poner = (id, cant = 1) => { const p = S.porId.get(id); S.lineas = [{ producto_id: id, cantidad: cant, nombre: p.nombre, precio: p.precio_venta }]; pintarLineas && pintarLineas(); };
          await actualizarFolioCaja();
          // 1) Código de barras en Efectivo: no imprime, no guarda, la ventana sigue abierta con aviso
          poner('p1'); abrirCobro(); $('cbRecibido').value = '7500810024560'; $('cbOk').click(); await esperar(400);
          ok('1a no imprime ticket', TICKETS.length === 0, TICKETS.length);
          ok('1b no sube ni guarda nada', NUBE.ventas.length === 0 && leerCola().length === 0, { v: NUBE.ventas.length, c: leerCola().length });
          ok('1c sigue la ventana con aviso', !!$('cbOk') && /no es válida/.test($('cbMsg').textContent), $('cbMsg') && $('cbMsg').textContent);
          // 2) Lo corrige y cobra normal
          $('cbRecibido').value = '200'; $('cbOk').click(); await esperar(500);
          ok('2a ahora sí imprime', TICKETS.length === 1, TICKETS);
          ok('2b subió una venta', NUBE.ventas.length === 1, NUBE.ventas);
          // 3) Tarjeta: un número raro en Efectivo (escondido) no estorba
          S.ultimoCobro = null; poner('p1', 2); abrirCobro(); $('cbRecibido').value = '7500810024560';
          $('modal').querySelector('.formas button[data-f="tarjeta"]').click(); $('cbOk').click(); await esperar(500);
          ok('3 con tarjeta cobra aunque Efectivo tenga basura', TICKETS.length === 2, TICKETS.length);
          // 4) $100,000 justos sí pasa
          S.ultimoCobro = null; poner('p1', 3); abrirCobro(); $('cbRecibido').value = '100000'; $('cbOk').click(); await esperar(500);
          ok('4 $100,000 sí cobra', TICKETS.length === 3, TICKETS.length);
          return out;
        }""")
        bien = sum(1 for r in res if r['ok'])
        for r in res: print(('OK ' if r['ok'] else 'FALLA ') + r['nombre'], '' if r['ok'] else r['info'])
        print('errores de página:', errores)
        print(f'{bien}/{len(res)}')
        await b.close()

asyncio.run(main())

