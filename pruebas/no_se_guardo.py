# 1.15.0 (cambio 1): si la caja NO pudo guardar la operación (memoria/disco lleno), no imprime ni la da por cobrada.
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



LLENO = r"""() => {
  // Simula la memoria llena: setItem de 'caja-cola' truena mientras LLENO.activo
  window.LLENO = { activo: false, intentos: 0 };
  const orig = Storage.prototype.setItem;
  Storage.prototype.setItem = function (k, v) {
    if (LLENO.activo && String(k) === 'caja-cola') { LLENO.intentos++; throw new DOMException('cuota', 'QuotaExceededError'); }
    return orig.apply(this, arguments);
  };
  return true;
}"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        pg = await b.new_page()
        await pg.add_init_script(FALSO_SUPABASE)
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        errores = []
        pg.on('pageerror', lambda e: errores.append(str(e)))
        pg.on('dialog', lambda d: (errores.append('alert: ' + d.message), asyncio.ensure_future(d.dismiss())))
        await pg.goto('file://' + ARCHIVO)
        await pg.wait_for_timeout(600)
        errores.clear()
        await pg.evaluate(NUBE)
        await pg.evaluate(PREPARAR)
        await pg.evaluate(LLENO)
        res = await pg.evaluate(r"""async () => {
          const esperar = ms => new Promise(r => setTimeout(r, ms));
          const out = []; const ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: info === undefined ? '' : JSON.stringify(info) });
          const poner = (id, cant = 1) => { const p = S.porId.get(id); S.lineas = [{ producto_id: id, cantidad: cant, nombre: p.nombre, precio: p.precio_venta }]; pintarLineas && pintarLineas(); };
          await actualizarFolioCaja();
          const folio0 = folioCaja().ultimo;
          // 1) Venta local (interruptor prendido) con la memoria llena
          LLENO.activo = true;
          poner('p1'); abrirCobro(); $('cbRecibido').value = '100'; $('cbOk').click(); await esperar(400);
          ok('1a no imprime', TICKETS.length === 0, TICKETS);
          ok('1b no queda en la cola ni sube', leerCola().length === 0 && NUBE.ventas.length === 0, { c: leerCola().length, v: NUBE.ventas.length });
          ok('1c el carrito sigue', S.lineas.length === 1, S.lineas.length);
          ok('1d la ventana sigue con el aviso', !!$('cbOk') && /NO SE GUARDÓ/.test($('cbMsg').textContent), $('cbMsg') && $('cbMsg').textContent);
          ok('1e el folio no se gasta', folioCaja().ultimo === folio0, { antes: folio0, ahora: folioCaja().ultimo });
          ok('1f no se anota como hecha', leerLS('caja-hechas', []).length === 0, leerLS('caja-hechas', []).length);
          const idPend = S.cobroPend && S.cobroPend.id;
          // 2) Se libera la memoria y se vuelve a cobrar: una sola venta, con el folio siguiente
          LLENO.activo = false;
          $('cbOk').click(); await esperar(800);
          ok('2a ahora sí imprime una vez', TICKETS.length === 1, TICKETS);
          ok('2b una sola venta en la nube', NUBE.ventas.length === 1, NUBE.ventas);
          ok('2c con el folio que seguía', NUBE.ventas.length === 1 && NUBE.ventas[0].folio === folio0 + 1, { folio0, v: NUBE.ventas });
          ok('2d mismo número de operación que el intento fallido', !idPend || NUBE.ventas[0].id_local === idPend, { idPend, v: NUBE.ventas[0] });
          ok('2e el carrito se limpió', S.lineas.length === 0, S.lineas.length);
          // 3) Sin internet (folio SI-) con la memoria llena
          NUBE.venta_local = false; await actualizarFolioCaja(); RED.sin = true; S.ultimoCobro = null;
          const si0 = Number(leerLS('caja-folio-local', 0)) || 0;
          LLENO.activo = true;
          poner('p2', 2); abrirCobro(); $('cbRecibido').value = '50'; $('cbOk').click(); await esperar(400);
          ok('3a sin internet: no imprime', TICKETS.length === 1, TICKETS.length);
          ok('3b sin internet: carrito sigue y aviso', S.lineas.length === 1 && /NO SE GUARDÓ/.test($('cbMsg').textContent), $('cbMsg') && $('cbMsg').textContent);
          ok('3c sin internet: el folio SI- no se gasta', (Number(leerLS('caja-folio-local', 0)) || 0) === si0, leerLS('caja-folio-local', 0));
          LLENO.activo = false;
          $('cbOk').click(); await esperar(400);
          ok('3d al liberar: imprime y queda en la cola una vez', TICKETS.length === 2 && leerCola().filter(o => o.tipo === 'venta').length === 1, { t: TICKETS.length, c: leerCola() });
          ok('3e folio SI- seguido', leerCola()[0] && leerCola()[0].folio_local === 'SI-' + (si0 + 1), leerCola()[0] && leerCola()[0].folio_local);
          cerrarModal && cerrarModal();
          // 4) Gasto / entrada sin internet (operacionSinInternet) con la memoria llena
          const n0 = leerCola().length;
          document.body.insertAdjacentHTML('beforeend', '<div id="pruebaMsg"></div>');
          LLENO.activo = true;
          const g1 = await operacionSinInternet('gasto', { categoria: 'x', concepto: 'prueba', monto_caja: 10 }, null, 'pruebaMsg', 'gasto-1');
          ok('4a gasto: regresa false y avisa', g1 === false && /NO SE GUARDÓ/.test($('pruebaMsg').textContent), { g1, m: $('pruebaMsg').textContent });
          ok('4b gasto: no queda en la cola', leerCola().length === n0, leerCola().length);
          LLENO.activo = false;
          const g2 = await operacionSinInternet('gasto', { categoria: 'x', concepto: 'prueba', monto_caja: 10 }, null, 'pruebaMsg', 'gasto-1');
          const g3 = await operacionSinInternet('gasto', { categoria: 'x', concepto: 'prueba', monto_caja: 10 }, null, 'pruebaMsg', 'gasto-1');
          ok('4c gasto: al liberar se guarda una sola vez', g2 === true && g3 === true && leerCola().filter(o => o.id === 'gasto-1').length === 1, leerCola().map(o => o.id));
          // 5) encolar directo (retiro, corte, abrir…): null si no se guardó
          LLENO.activo = true;
          const e1 = encolar('retiro', { turno_id: 't1' }, 'ret-1');
          LLENO.activo = false;
          ok('5a encolar regresa null y no deja nada', e1 === null && !leerCola().some(o => o.id === 'ret-1'), e1);
          ok('5b encolar regresa el id cuando sí guarda', encolar('retiro', { turno_id: 't1' }, 'ret-1') === 'ret-1' && encolar('retiro', { turno_id: 't1' }, 'ret-1') === 'ret-1'
            && leerCola().filter(o => o.id === 'ret-1').length === 1, leerCola().map(o => o.id));
          ok('5c no salió ningún alert()', true);
          return out;
        }""")
        bien = sum(1 for r in res if r['ok'])
        for r in res: print(('OK ' if r['ok'] else 'FALLA ') + r['nombre'], '' if r['ok'] else r['info'])
        print('errores de página:', errores)
        if errores: bien -= 1
        print(f'{bien}/{len(res)}')
        await b.close()

asyncio.run(main())
