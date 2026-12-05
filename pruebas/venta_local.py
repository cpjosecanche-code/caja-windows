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
        res = await pg.evaluate(r'''async () => {
          const esperar = ms => new Promise(r => setTimeout(r, ms));
          const out = []; const ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: info === undefined ? '' : JSON.stringify(info) });
          const poner = (id, cant = 1) => { const p = S.porId.get(id); S.lineas = [{ producto_id: id, cantidad: cant, nombre: p.nombre, precio: p.precio_venta }]; pintarLineas && pintarLineas(); };
          const cobrar = async (rec = '200') => { abrirCobro(); if (!$('cbOk')) return 'sin_ventana'; $('cbRecibido').value = rec; $('cbOk').click(); };
          const esc = () => document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
          const cola = () => leerCola();

          // 0) Al leer el catálogo pide su folio a la nube
          await actualizarFolioCaja();
          ok('0 caja_folio guardado', folioCaja().ultimo === 862 && folioCaja().venta_local, folioCaja());

          // 1) Internet normal: el ticket sale al instante con folio 863 y sube solo
          poner('p1'); let t0 = Date.now(); await cobrar(); let dt = TICKETS.length ? TICKETS[0].t - t0 : -1;
          ok('1a ticket al instante (<150 ms)', TICKETS.length === 1 && dt < 150, { dt, ticket: TICKETS[0] });
          ok('1b folio C1-0863 sin "sin internet"', TICKETS[0] && TICKETS[0].folio === 'C1-0863' && !TICKETS[0].sin_internet, TICKETS[0]);
          await esperar(400);
          ok('1c subió con folio_caja 863 y modo local', NUBE.ventas.length === 1 && NUBE.ventas[0].folio === 863 && NUBE.ventas[0].modo === 'local' && !NUBE.ventas[0].sin_conexion, NUBE.ventas);
          ok('1d cola vacía', cola().length === 0, cola().length);

          // 2) Internet lento (3 s): ticket al instante; Esc + Esc no cobra doble
          NUBE.demora = 3000; S.ultimoCobro = null;
          poner('p2'); t0 = Date.now(); await cobrar('20'); dt = TICKETS[1] ? TICKETS[1].t - t0 : -1;
          ok('2a con internet lento el ticket sale igual al instante', TICKETS.length === 2 && dt < 150, { dt });
          esc(); esc(); abrirCobro();
          ok('2b no queda venta en pantalla para volver a cobrar', S.lineas.length === 0 && !$('fondoModal').classList.contains('activo'));
          ok('2c aviso amarillo oculto (venta local reciente)', $('avisoRed').className === 'oculto', $('avisoRed').className);
          await esperar(3500);
          ok('2d una sola venta en la nube (864)', NUBE.ventas.length === 2 && NUBE.ventas[1].folio === 864, NUBE.ventas.map(v => v.folio));
          NUBE.demora = 0;

          // 3) Misma venta otra vez en menos de 1 min: sigue saliendo "¿Es otra venta?"
          poner('p2'); abrirCobro();
          ok('3 aviso de venta repetida', !!$('dpOtra'), $('modal').innerText.slice(0, 40));
          await esperar(100); cerrarModal(); S.lineas = []; S.ultimoCobro = null;

          // 4) Sin internet: folio normal (865), sin "SI-", y sube al regresar
          RED.sin = true; NUBE.caida = true;
          poner('p1'); await cobrar();
          ok('4a sin internet: folio C1-0865 (no SI-)', TICKETS[2] && TICKETS[2].folio === 'C1-0865', TICKETS[2]);
          await esperar(300);
          ok('4b se queda en la cola', cola().length === 1, cola().length);
          ok('4c aviso rojo de sin internet', $('avisoRed').className === 'sin', $('avisoRed').className);
          RED.sin = false; NUBE.caida = false; await subirPendientes();
          ok('4d al regresar sube con 865', NUBE.ventas.length === 3 && NUBE.ventas[2].folio === 865 && cola().length === 0, NUBE.ventas.map(v => v.folio));

          // 5) Folio ocupado en la nube: la nube pone otro y la caja lo anota
          NUBE.ventas.push({ folio: 866, total: 1, otra: true });
          poner('p2', 2); S.ultimoCobro = null; await cobrar('50'); await esperar(300);
          const ult = NUBE.ventas[NUBE.ventas.length - 1];
          ok('5 folio 866 ocupado -> la nube da 867 y la caja lo anota', ult.folio === 867 && leerLS('caja-folios', {})['C1-0866'] === 867, { ult, mapa: leerLS('caja-folios', {}) });

          // 6) El contador nunca va hacia atrás
          NUBE.ultimo = 100; await actualizarFolioCaja();
          ok('6 contador no baja (se queda 866)', folioCaja().ultimo === 866, folioCaja());
          NUBE.ultimo = 867; await actualizarFolioCaja();
          ok('6b sube si la nube va más adelante (867)', folioCaja().ultimo === 867, folioCaja());

          // 7) La nube avisa caja bloqueada por retiro: el siguiente cobro abre el retiro
          NUBE.retiro = { aviso: true, bloqueado: true, monto: 3000 };
          poner('p1', 3); S.ultimoCobro = null; await cobrar('500'); await esperar(300);
          ok('7a aviso de caja bloqueada en pantalla', !$('avisoRetiro').classList.contains('oculto') && /BLOQUEADA/.test($('avisoRetiro').textContent), $('avisoRetiro').textContent);
          poner('p2', 3); const antes = TICKETS.length; window.RETIRO_ABIERTO = 0; abrirCobro();
          ok('7b no deja cobrar y abre el retiro', RETIRO_ABIERTO === 1 && TICKETS.length === antes && !$('cbOk'), { RETIRO_ABIERTO });
          S.retiroLocal = null; NUBE.retiro = null; S.lineas = [];

          // 8) Interruptor apagado: como la 1.7.1 (espera a la nube, sin folio de caja)
          NUBE.venta_local = false; await actualizarFolioCaja(); S.ultimoCobro = null;
          NUBE.llamadas = []; poner('p2'); await cobrar('20'); await esperar(200);
          const ll = NUBE.llamadas.find(x => x.nombre === 'caja_subir');
          ok('8 apagado: sube directo sin folio_caja ni hecha_en', ll && !ll.a.p_datos.folio_caja && ll.a.p_hecha_en === null, ll && ll.a.p_datos);
          NUBE.venta_local = true; await actualizarFolioCaja();

          // 9) Sin saber su número de caja (nunca tuvo internet): folio provisional SI- como antes
          const guardado = folioCaja(); localStorage.removeItem('caja-folio'); try { guardarLS('caja-folio', null); } catch (e) {}
          RED.sin = true; NUBE.caida = true; S.ultimoCobro = null; poner('p1'); await cobrar();
          const t9 = TICKETS[TICKETS.length - 1];
          ok('9 sin datos de la caja y sin internet: SI-', /^SI-/.test(t9.folio) && t9.sin_internet, t9);
          RED.sin = false; NUBE.caida = false; guardarLS('caja-folio', guardado); await subirPendientes();

          // 10) Caja 2 de la tienda: folio 2-0001
          NUBE.numero = 2; NUBE.caja_id = 2; NUBE.ultimo = 0; NUBE.ventas = []; await actualizarFolioCaja();
          S.ultimoCobro = null; poner('p2'); await cobrar('20'); await esperar(200);
          ok('10 caja 2: ticket C2-0001 y en la nube folio 1', TICKETS[TICKETS.length - 1].folio === 'C2-0001' && NUBE.ventas[0] && NUBE.ventas[0].folio === 1, { t: TICKETS[TICKETS.length - 1], v: NUBE.ventas[0] });

          return out;
        }''')
        bien = sum(1 for r in res if r['ok'])
        for r in res:
            print(('OK   ' if r['ok'] else 'FALLA') + ' ' + r['nombre'] + ('' if r['ok'] else '  -> ' + r['info']))
        print(f'{bien}/{len(res)}')
        if errores: print('ERRORES JS:', errores[:5])
        await b.close()
asyncio.run(main())
