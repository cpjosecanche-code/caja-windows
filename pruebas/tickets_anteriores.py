# 1.15.0 (cambio 4): buscar y reimprimir tickets de días anteriores (desde la nube, solo con internet, marcados REIMPRESIÓN).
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
          S.empleados = [{ id: 'e1', nombre: 'Cajero' }, { id: 'e2', nombre: 'MARIA' }];
          S.estado.caja = 'Caja 1'; S.estado.configuracion.dias_devolucion_envase = 3;
          const ayer = new Date(Date.now() - 864e5); ayer.setHours(18, 30, 0, 0);
          const VENTAS = [
            { id: 'v1', folio: 815, caja_num: 1, creado_en: ayer.toISOString(), cliente_id: null, empleado_id: 'e2', total: 118, total_productos: 98, total_depositos: 20,
              pago_efectivo: 118, pago_tarjeta: 0, pago_premio: 0, cupon_premio: null, recibido: 200, cambio: 82, estado: 'pagada', forma_pago: 'efectivo' },
            { id: 'v2', folio: 816, caja_num: 1, creado_en: new Date(ayer.getTime() + 600000).toISOString(), cliente_id: null, empleado_id: 'e2', total: 20, total_productos: 20, total_depositos: 0,
              pago_efectivo: 0, pago_tarjeta: 20, pago_premio: 0, cupon_premio: null, recibido: null, cambio: 0, estado: 'cancelada', forma_pago: 'tarjeta' }];
          const RENG = [{ id: 'r1', venta_id: 'v1', tipo: 'producto', descripcion: 'CORONA LIGHT 6', cantidad: 1, precio_unitario: 98, importe: 98, por_cancelacion: null },
                        { id: 'r2', venta_id: 'v1', tipo: 'deposito_envase', descripcion: 'Depósito de envase: 1 caja', cantidad: 1, precio_unitario: 20, importe: 20, por_cancelacion: null },
                        { id: 'r3', venta_id: 'v1', tipo: 'producto', descripcion: 'NUEVO POR CANCELACION', cantidad: 1, precio_unitario: 1, importe: 1, por_cancelacion: 'x' }];
          const CONSULTAS = [];
          // Cadena falsa de supabase: registra los filtros y regresa lo que corresponde
          window.leer = async (tabla, cols, f = q => q) => {
            const filtros = []; const q = new Proxy({}, { get: (t, k) => (...a) => { filtros.push([k, ...a]); return q; } });
            f(q); CONSULTAS.push({ tabla, filtros });
            if (tabla === 'ventas') {
              const eq = filtros.find(x => x[0] === 'eq' && x[1] === 'folio'), gte = filtros.find(x => x[0] === 'gte'), lt = filtros.find(x => x[0] === 'lt');
              if (filtros.some(x => x[0] === 'eq' && x[1] === 'turno_id')) return [];
              return VENTAS.filter(v => eq ? v.folio === eq[2] : v.creado_en >= gte[2] && v.creado_en < lt[2]);
            }
            if (tabla === 'venta_renglones') { const eq = filtros.find(x => x[0] === 'eq'); return RENG.filter(r => r.venta_id === eq[2]); }
            return [];
          };
          const IMP = []; window.__impOrig = imprimirVenta; window.imprimirVenta = (r, l, c, re) => IMP.push({ r, l, re });
          // 1) En Ventas del turno (con internet) aparece el botón
          await abrirVentas(); await esperar(100);
          ok('1 Ventas tiene "Tickets de otros días"', !!$('vtOtros'), $('modal').innerHTML.slice(0, 200));
          $('vtOtros').click(); await esperar(50);
          ok('1b abre la búsqueda con el día de ayer', !!$('taDia') && $('taDia').value === diaTexto(new Date(Date.now() - 864e5)), $('taDia') && $('taDia').value);
          // 2) Buscar por día
          $('taBuscar').click(); await esperar(150);
          const filas = $('taLista').querySelectorAll('[data-ta]');
          ok('2a encuentra los 2 tickets de ayer', filas.length === 2, $('taLista').textContent);
          ok('2b se ven folio, cajero y la cancelada', /C1-0815/.test($('taLista').textContent) && /MARIA/.test($('taLista').textContent) && /CANCELADA/.test($('taLista').textContent), $('taLista').textContent);
          const cv = CONSULTAS.filter(c => c.tabla === 'ventas').at(-1);
          const g = cv.filtros.find(x => x[0] === 'gte'), l = cv.filtros.find(x => x[0] === 'lt');
          ok('2c busca de medianoche a medianoche (hora local)', g && l && new Date(l[2]) - new Date(g[2]) === 864e5 && new Date(g[2]).getHours() === 0, [g, l]);
          // 3) Reimprimir el de 815 (el más viejo va abajo)
          const b815 = [...filas].find(b => /0815/.test(b.closest('tr').textContent));
          b815.click(); await esperar(150);
          ok('3a imprime una vez', IMP.length === 1, IMP.length);
          ok('3b marcado como REIMPRESIÓN', IMP[0] && IMP[0].re === true, IMP[0]);
          ok('3c con el cajero que cobró y el folio de su caja', IMP[0] && IMP[0].r.cajero === 'MARIA' && IMP[0].r.folio === 'C1-0815', IMP[0] && IMP[0].r);
          ok('3d con sus productos (sin los renglones de devolución) y el depósito', IMP[0] && IMP[0].l.length === 1 && IMP[0].l[0].nombre === 'CORONA LIGHT 6'
            && IMP[0].r.deposito === 20 && IMP[0].r.deposito_detalle === '1 caja', IMP[0]);
          ok('3e mismo dinero que la venta', IMP[0] && IMP[0].r.total === 118 && IMP[0].r.recibido === 200 && IMP[0].r.cambio === 82, IMP[0] && IMP[0].r);
          // 4) Buscar por folio
          $('taFolio').value = 'c1-816'; $('taBuscar').click(); await esperar(150);
          ok('4a por folio encuentra solo ese', $('taLista').querySelectorAll('[data-ta]').length === 1 && /0816/.test($('taLista').textContent), $('taLista').textContent);
          $('taLista').querySelector('[data-ta]').click(); await esperar(150);
          ok('4b la cancelada sale como cancelada', IMP[1] && IMP[1].r.estado === 'cancelada', IMP[1] && IMP[1].r);
          $('taFolio').value = 'abc'; $('taBuscar').click(); await esperar(50);
          ok('4c folio inválido avisa', /no es válido/.test($('taMsg').textContent), $('taMsg').textContent);
          // 6) Sin internet no busca
          RED.sin = true; abrirTicketsAnteriores();
          ok('6 sin internet: avisa que necesita internet', /necesita internet/.test($('modal').textContent) && !$('taBuscar'), $('modal').textContent.slice(0, 120));
          RED.sin = false;
          // 7) Si la nube falla, avisa y no imprime
          const n0 = IMP.length;
          window.leer = async () => { throw new Error('red'); };
          abrirTicketsAnteriores(); $('taBuscar').click(); await esperar(100);
          ok('7 nube falla: aviso, sin imprimir', /No se pudo leer/.test($('taMsg').textContent) && IMP.length === n0, $('taMsg').textContent);
          return out;
        }""")
        # 8) El ticket real lleva REIMPRESIÓN y VENTA CANCELADA
        pg2 = await b.new_page()
        await pg2.add_init_script(FALSO_SUPABASE)
        await pg2.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        await pg2.goto('file://' + ARCHIVO)
        await pg2.wait_for_timeout(600)
        html = await pg2.evaluate(r"""() => { let h = ''; window.imprimir = x => { h = x; };
            S.estado = { caja: 'Caja 1', tienda: 'San José', turno: { id: 't1' }, configuracion: { dias_devolucion_envase: 3 } }; S.yo = { id: 'e1', nombre: 'OTRO' };
            imprimirVenta({ folio: 'C1-0816', fecha: new Date().toISOString(), total_productos: 20, deposito: 0, total: 20, tarjeta: 20, efectivo: 0, cajero: 'MARIA', estado: 'cancelada' }, [], null, true);
            return h; }""")
        res.append({'nombre': '8 el ticket dice REIMPRESIÓN, VENTA CANCELADA y el cajero', 'ok': 'REIMPRESIÓN' in html and 'VENTA CANCELADA' in html and 'MARIA' in html, 'info': html[:300]})
        bien = sum(1 for r in res if r['ok'])
        for r in res: print(('OK ' if r['ok'] else 'FALLA ') + r['nombre'], '' if r['ok'] else r['info'])
        print('errores de página:', errores)
        if errores: bien -= 1
        print(f'{bien}/{len(res)}')
        await b.close()

asyncio.run(main())
