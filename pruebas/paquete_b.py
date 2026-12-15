"""Pruebas del Paquete B (versión 1.12.0 + paso 72 en Supabase, 15 dic 2026): cambios 18, 15, 4 y 10.

Usa la misma nube simulada de situaciones_dificiles.py. Revisa:
  18  fondo que se queda = conteo − retiro, en pantalla y en el ticket; valida que el retiro no saque más de lo contado;
      al abrir se ve lo que dejaron y se avisa si falta algún billete (con y sin internet)
  15  si al abrir SOBRA, el cajero no ve nada distinto
  10  Corte X: la Clip se compara y hay botón a "Cambiar pago"
   4  (Cambiar pago ya existía) sigue mandando bien efectivo, tarjeta y combinado
Uso:  python3 pruebas/paquete_b.py      Guarda fotos en /tmp/b_*.png
"""
import asyncio, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
base = open(os.path.join(AQUI, 'situaciones_dificiles.py'), encoding='utf-8').read()
base = base[:base.rindex('asyncio.run(main())')]
exec(compile(base, 'situaciones_dificiles.py', 'exec'))

EXTRA = r'''
window.ARGS = []; window.PAPEL = [];
window.print = () => {};
const __n = window.__nube;
window.FA = null; window.sin72 = false; window.esperado = 2500;
window.__nube = async (nombre, a) => {
  ARGS.push({ nombre, a: JSON.parse(JSON.stringify(a || {})) });
  if (NUBE.modo === 'ok') {
    if (nombre === 'estado_caja') return { data: { ok: true, caja_id: 1, caja: 'Caja 1', tienda: 'Pioneros', configuracion: S.estado.configuracion, turno: window.TURNO || null, fondo_anterior: window.TURNO ? null : FA }, error: null };
    if (nombre === 'abrir_turno') {
      if (sin72 && 'p_desglose' in a) return { data: null, error: { message: 'no existe', code: 'PGRST202' } };
      if (a.p_fondo < esperado && !a.p_motivo) return { data: { ok: false, motivo: 'fondo_menor' }, error: null };
      if (a.p_fondo < esperado && !a.p_nip_autoriza) return { data: { ok: false, motivo: 'falta_autorizacion' }, error: null };
      return { data: { ok: true, turno_id: 'tn' }, error: null };
    }
    if (nombre === 'tarjeta_mi_turno') return { data: { ok: true, tarjeta: 100, cobros: 1, devuelto: 0 }, error: null };
    if (nombre === 'hacer_corte') { const t = Object.entries(a.p_desglose).reduce((s, [d, n]) => s + d * n, 0), ret = Math.max(0, t - 2500);
      return { data: { ok: true, cajero: 'Cajero', abierto_en: new Date().toISOString(), cerrado_en: new Date().toISOString(), fondo_inicial: 2500, ventas: 3, vendido: 900,
        tarjeta_sistema: 100, tarjeta_clip: a.p_tarjeta_clip, efectivo_esperado: t, efectivo_contado: t, diferencia: 0, retiro_cierre: ret, queda_de_fondo: t - ret }, error: null }; }
    if (nombre === 'corte_x') return { data: { ok: true, cajero: 'Cajero', consulto: 'Joel', abierto_en: new Date().toISOString(), fondo_inicial: 2500, ventas: 3, vendido: 900, tarjeta: 100,
      cancelaciones: 0, cancelaciones_importe: 0, quitados: 0, quitados_importe: 0, efectivo_esperado: 3300,
      cuenta: { fondo: 2500, ventas_efectivo: 800, entradas: 0, retiros: 0, gastos: 0, proveedores: 0, depositos_devueltos: 0, envases_comprados: 0, otros: 0, debe_haber: 3300, tarjeta: 100, cobros_tarjeta: 1, cambios_pago: 0 } }, error: null };
    if (nombre === 'cambiar_forma_pago') return { data: { ok: true, folio: 5, total: 200, antes: 'a', despues: 'b', efectivo: 0, tarjeta: 0 }, error: null };
  }
  return __n(nombre, a);
};
window.__impReal = window.imprimirSalida;
true;
'''
DESPUES = r'''
window.imprimirSalida = (...x) => { __impReal(...x); PAPEL.push({ titulo: x[0], texto: $('ticket').innerText || $('ticket').textContent }); };
window.pedirNip = async () => { window.NIPS = (window.NIPS || 0) + 1; return '1234'; };
window.pantallaVenta = () => { window.ENTRO = (window.ENTRO || 0) + 1; };
window.fotoCaja = () => {};
S.estado.caja_id = 1; S.estado.caja = 'Caja 1';
window.den = (p, o) => document.querySelectorAll('.' + p + '-den').forEach(i => { i.value = o[i.dataset.den] || ''; i.dispatchEvent(new Event('input', { bubbles: true })); });
window.ultimo = n => [...ARGS].reverse().find(x => x.nombre === n);
window.visto = id => ($(id) && !$(id).closest('.oculto') ? $(id).textContent : '').replace(/\s+/g, ' ').trim();
true;
'''
CUERPO = r'''
const out = [], ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: cond ? '' : JSON.stringify(info) });
const turno = id => { window.TURNO = S.estado.turno = { id, retiro: null, empleado_id: 'e1', empleado: 'Cajero', abierto_en: new Date().toISOString() }; };
// ----- Cálculos, con cortes reales de las tiendas -----
const real = desgloseFondo({ 1: 54, 2: 23, 5: 42, 10: 11, 20: 7, 50: 18, 100: 13, 200: 3 }, { 10: 1, 50: 1, 100: 2, 200: 3 });
ok('18a corte real de San José 14 dic: el fondo suma 2500', real && sumaDen(real) === 2500 && !real['200'] && real['100'] === 11, real);
ok('18b corte real de Pioneros 14 dic (con 50¢)', sumaDen(desgloseFondo({ 1: 13, 2: 9, 5: 34, 20: 5, 50: 17, 100: 6, 200: 7, '0.5': 9 }, { 5: 1, 50: 1, 200: 3, '0.5': 1 })) === 2500);
ok('18c corte real de Pioneros 10 dic: sacó 20 monedas de $2 y contó 15 → no se calcula', desgloseFondo({ 1: 216, 2: 15, 50: 2, 100: 2, 200: 10 }, { 1: 6, 2: 20 }) === null);
ok('18d sí se podían juntar $46', sePuedeJuntar({ 1: 216, 2: 15, 50: 2, 100: 2, 200: 10 }, 46));
ok('18e corte real de Pioneros 13 dic: no se podían juntar $2761', !sePuedeJuntar({ 1: 1, 10: 1, 50: 1, 200: 1, 1000: 5 }, 2761));
const t0 = performance.now(); sePuedeJuntar({ 1: 900, 2: 300, 5: 200, 10: 99, 20: 50, 50: 80, 100: 90, 200: 70, 500: 60, 1000: 40, '0.5': 99 }, 60001.5);
ok('18f el cálculo es instantáneo', performance.now() - t0 < 300, performance.now() - t0);

// ----- Corte con retiro -----
turno('t10'); await abrirCorte();
den('co', { 100: 25, 2: 15, 1: 216, 200: 1 }); await esperar(30);   // 2946 → retiro 446
den('cr', { 200: 2, 2: 20, 1: 6 }); await esperar(30);              // 446 pero saca 2×$200 y 20×$2
ok('18g en pantalla avisa qué sobra en el retiro', /\$200: sacas 2 y contaste 1/.test(visto('coFondo')) && /\$2: sacas 20 y contaste 15/.test(visto('coFondo')), visto('coFondo'));
escribir('coClip', '100'); $('coNip').value = '1234'; const n0 = ARGS.filter(x => x.nombre === 'hacer_corte').length;
$('coOk').click(); await esperar(150); $('coOk').click(); await esperar(150);
ok('18h no deja cerrar mientras no coincida', ARGS.filter(x => x.nombre === 'hacer_corte').length === n0 && /Corrige/.test(visto('coMsg')), visto('coMsg'));
den('cr', { 200: 1, 100: 2, 2: 15, 1: 16 }); await esperar(30);
ok('18i corregido: enseña el fondo que se queda', /Se quedan de fondo \$2,500\.00: 23 × \$100 · 200 × \$1/.test(visto('coFondo')), visto('coFondo'));
window.FOTO1 = true;
$('coOk').click(); await esperar(300);
let p = PAPEL[PAPEL.length - 1] || {};
ok('18j el ticket trae contado, FONDO QUE SE QUEDA y retiro por separado', /Total contado \$2,946/.test(p.texto) && /FONDO QUE SE QUEDA \$2,500/.test(p.texto) && /23 x \$100/.test(p.texto) && /Retiro de cierre \$446/.test(p.texto), p);
ok('18k la caja lo recuerda para el siguiente turno', (leerLS('caja-fondo-dejado') || {}).total === 2500 && leerLS('caja-fondo-dejado').desglose['100'] === 23, leerLS('caja-fondo-dejado'));
await limpiar();

// Retiro imposible de juntar: avisa una vez, pero NO traba el corte
turno('t11'); await abrirCorte(); den('co', { 1000: 5, 200: 1, 50: 1, 10: 1, 1: 1 }); await esperar(30);
den('cr', { 1000: 2, 500: 1, 200: 1, 50: 1, 10: 1, 1: 1 }); escribir('coClip', '100'); $('coNip').value = '1234';
const n1 = ARGS.filter(x => x.nombre === 'hacer_corte').length;
$('coOk').click(); await esperar(150); const m1 = visto('coMsg'), k1 = ARGS.filter(x => x.nombre === 'hacer_corte').length;
$('coOk').click(); await esperar(300); p = PAPEL[PAPEL.length - 1] || {};
ok('18l retiro imposible: avisa una vez y a la segunda sí cierra', k1 === n1 && /no se pueden juntar/.test(m1) && ARGS.filter(x => x.nombre === 'hacer_corte').length === n1 + 1, { m1 });
ok('18m y el ticket no inventa el fondo', !/FONDO QUE SE QUEDA/.test(p.texto) && leerLS('caja-fondo-dejado').desglose === null, p);
await limpiar();

// Sin retiro: todo lo contado es el fondo
turno('t12'); await abrirCorte(); den('co', { 100: 23, 50: 1, 10: 1, 5: 1, 2: 1 }); escribir('coClip', '100'); $('coNip').value = '1234';
$('coOk').click(); await esperar(300); p = PAPEL[PAPEL.length - 1] || {};
ok('18n sin retiro: el fondo es todo lo contado', /FONDO QUE SE QUEDA \$2,367/.test(p.texto) && !/Retiro de cierre \$/.test(p.texto.split('FONDO QUE')[1]), p);
await limpiar();

// ----- Apertura con internet -----
localStorage.removeItem('caja-fondo-dejado'); window.TURNO = null; S.estado.turno = null;
FA = { turno_id: 'x', total: 2500, desglose: { 200: 3, 100: 15, 50: 8 }, cajero: 'Ana', cerrado_en: new Date(Date.now() - 36e5).toISOString() };
await irAlTurno();
ok('18o al abrir se ve lo que dejaron', /Ana cerró/.test(visto('aperDejado')) && /\$2,500/.test(visto('aperDejado')) && /dejaron 15/.test(visto('aperConteo')), visto('aperConteo'));
NIPS = 0; ENTRO = 0; den('ap', { 200: 3, 100: 15, 50: 8 }); $('btnAbrir').click(); await esperar(150);
ok('18p todo igual: abre a la primera y manda el desglose', ENTRO === 1 && NIPS === 1 && ultimo('abrir_turno').a.p_desglose['100'] === 15, ultimo('abrir_turno'));

await irAlTurno(); NIPS = 0; ENTRO = 0; den('ap', { 200: 2, 100: 15, 50: 8 }); $('btnAbrir').click(); await esperar(100);
ok('18q falta un $200: lo dice y pide motivo', !NIPS && /\$200: dejó 3, contaste 2 \(faltan 1\)/.test(visto('aperFalta')) && /\$200\.00/.test(visto('aperFalta')) && !$('aperExtra').classList.contains('oculto'), visto('aperFalta'));
window.CAPTURA = 1;
$('aperMotivo').value = 'faltó un billete'; $('apaNip').value = '1234'; $('btnAbrir').click(); await esperar(150);
ok('18r a la segunda abre con motivo y autorización', ENTRO === 1 && ultimo('abrir_turno').a.p_motivo === 'faltó un billete' && ultimo('abrir_turno').a.p_nip_autoriza === '1234', ultimo('abrir_turno'));

await irAlTurno(); NIPS = 0; ENTRO = 0; den('ap', { 200: 2, 100: 15, 50: 8 }); $('btnAbrir').click(); await esperar(60);
den('ap', { 200: 3, 100: 15, 50: 8 }); ok('18s si vuelve a contar y completa, se quita el aviso', !visto('aperFalta') && $('aperExtra').classList.contains('oculto'));
$('btnAbrir').click(); await esperar(120); ok('18t y abre normal, sin motivo', ENTRO === 1 && ultimo('abrir_turno').a.p_motivo === null, ultimo('abrir_turno'));

await irAlTurno(); NIPS = 0; ENTRO = 0; den('ap', { 200: 2, 100: 17, 50: 8 }); $('btnAbrir').click(); await esperar(80);
ok('18u mismo total con otros billetes: avisa pero no pide motivo', !NIPS && /El total sí es el mismo/.test(visto('aperFalta')) && $('aperExtra').classList.contains('oculto'), visto('aperFalta'));
$('btnAbrir').click(); await esperar(120); ok('18v a la segunda abre', ENTRO === 1);

await irAlTurno(); NIPS = 0; ENTRO = 0; den('ap', { 200: 2, 100: 20, 50: 8 }); $('btnAbrir').click(); await esperar(120);
ok('15a si SOBRA, el cajero no ve nada y abre a la primera', ENTRO === 1 && NIPS === 1 && !visto('aperFalta') && !visto('aperMsg') && ultimo('abrir_turno').a.p_fondo === 2800, { f: visto('aperFalta'), m: visto('aperMsg') });

sin72 = true; await irAlTurno(); ENTRO = 0; den('ap', { 200: 3, 100: 15, 50: 8 }); $('btnAbrir').click(); await esperar(150);
ok('18w con la nube sin el paso 72 también abre', ENTRO === 1 && !('p_desglose' in ultimo('abrir_turno').a)); sin72 = false;
FA = null; await irAlTurno(); ENTRO = 0; esperado = 0; den('ap', { 100: 5 }); $('btnAbrir').click(); await esperar(120);
ok('18x caja nueva, sin corte anterior: abre como siempre', ENTRO === 1 && !visto('aperDejado')); esperado = 2500;

// ----- Sin internet: corte y apertura -----
await guardarNipLocal('e1', '1234'); turno('t20'); NUBE.modo = 'caida'; RED.sin = true;
await abrirCorte(); den('co', { 500: 5, 100: 4 }); await esperar(30); den('cr', { 100: 4 }); escribir('coClip', '100'); $('coNip').value = '1234'; $('coOk').click(); await esperar(500);
p = PAPEL[PAPEL.length - 1] || {};
ok('18y corte sin internet: el ticket trae el fondo', /SIN INTERNET/.test(p.titulo) && /FONDO QUE SE QUEDA \$2,500/.test(p.texto) && /5 x \$500/.test(p.texto), p);
await limpiar(); window.TURNO = null; S.estado.fondo_anterior = { total: 999, desglose: { 1: 999 }, cerrado_en: new Date(Date.now() - 864e5).toISOString() };
await irAlTurno(); ENTRO = 0;
ok('18z abre sin internet viendo el corte MÁS RECIENTE (el de esta caja)', /\$2,500/.test(visto('aperDejado')) && /dejaron 5/.test(visto('aperConteo')), visto('aperDejado'));
den('ap', { 500: 4, 100: 4 }); $('btnAbrir').click(); await esperar(100); const av = visto('aperFalta'), ex = $('aperExtra').classList.contains('oculto');
$('btnAbrir').click(); await esperar(400); const ab = cola().find(o => o.tipo === 'abrir');
ok('18aa sin internet con faltante: avisa, deja abrir y guarda el desglose en la cola', /\$500: dejó 5, contaste 4/.test(av) && ex && ENTRO === 1 && ab && ab.datos.desglose['500'] === 4 && ab.datos.fondo === 2400, { av, ab });
NUBE.modo = 'ok'; RED.sin = false; guardarLS('caja-cola', []); await limpiar();

// ----- Corte X (10) y Cambiar pago (4) -----
turno('t30'); localStorage.removeItem('caja-cola'); abrirCorteX(); await esperar(80); $('cxQuien') && ($('cxNip').value = '1234'); $('cxOk').click(); await esperar(600);
if ($('cxClip')) { escribir('cxClip', '100'); }
ok('10a Corte X: la Clip cuadra', /cuadra/.test(visto('cxClipMsg')), textoVentana());
if ($('cxClip')) escribir('cxClip', '300');
ok('10b Corte X: dice la diferencia y trae el botón', /\$200\.00 MÁS/.test(visto('cxClipMsg')) && /Ver ventas y cambiar pago/.test(visto('cxClipMsg')), visto('cxClipMsg'));
let fueVentas = 0; const av0 = window.abrirVentas; window.abrirVentas = () => { fueVentas++; };
const bt = $('cxClipMsg') && $('cxClipMsg').querySelector('button'); if (bt) bt.click();
ok('10c el botón lleva a Ventas de este turno', fueVentas === 1); window.abrirVentas = av0; await limpiar();
for (const [f, tj] of [['tarjeta', null], ['combinado', 50], ['efectivo', null]]) {
  cambiarPago({ id: 'v1', folio: 5, total: 200, total_productos: 200, pago_efectivo: f === 'efectivo' ? 0 : 200, pago_tarjeta: f === 'efectivo' ? 200 : 0, pago_premio: 0 });
  $('modal').querySelector(`[data-f="${f}"]`).click(); if (tj) escribir('cpTj', String(tj)); $('cpaNip').value = '1234'; $('cpOk').click(); await esperar(200);
  const u = ultimo('cambiar_forma_pago');
  ok('4 Cambiar pago a ' + f, u && u.a.p_forma === f && (u.a.p_tarjeta || null) === tj && u.a.p_nip_autoriza === '1234', u); await limpiar();
}
return out;
'''

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg = await nueva_pagina(b, await b.new_context(viewport={'width': 1366, 'height': 900}))
        await pg.evaluate(EXTRA)
        await pg.evaluate(PREPARAR, True)
        await pg.evaluate(DESPUES)
        await pg.evaluate("guardarNipLocal('e2', '1234')")
        anotar(await correr(pg, CUERPO))
        # Fotos para revisar a ojo
        await pg.evaluate("""async () => { window.TURNO = null; S.estado.turno = null; localStorage.removeItem('caja-fondo-dejado');
          FA = { total: 2500, desglose: { 100: 11, 50: 17, 20: 7, 10: 10, 5: 42, 2: 23, 1: 54 }, cajero: 'Ana', cerrado_en: new Date(Date.now() - 432e5).toISOString() };
          await irAlTurno(); den('ap', { 100: 10, 50: 17, 20: 7, 10: 10, 5: 42, 2: 23, 1: 54 }); $('btnAbrir').click(); }""")
        await pg.wait_for_timeout(200); await pg.screenshot(path='/tmp/b_apertura.png', full_page=True)
        await pg.evaluate("""async () => { window.TURNO = S.estado.turno = { id: 'tf', empleado_id: 'e1', empleado: 'Cajero', abierto_en: new Date().toISOString() }; mostrar('pVenta');
          await abrirCorte(); den('co', { 1: 54, 2: 23, 5: 42, 10: 11, 20: 7, 50: 18, 100: 13, 200: 3 }); den('cr', { 10: 1, 50: 1, 100: 2, 200: 3 }); }""")
        await pg.wait_for_timeout(200); await pg.screenshot(path='/tmp/b_corte.png')
        await pg.evaluate("""async () => { escribir('coClip', '100'); $('coNip').value = '1234'; $('coOk').click(); await esperar(400); cerrarModal(); }""")
        await pg.emulate_media(media='print'); await pg.locator('#ticket').screenshot(path='/tmp/b_ticket.png')
        bien = sum(1 for r in RESULTADOS if r['ok'])
        print(f'\n{bien}/{len(RESULTADOS)} bien')
        if pg.errores: print('ERRORES JS:', pg.errores[:5])
        await b.close()
        sys.exit(0 if bien == len(RESULTADOS) and not pg.errores else 1)

asyncio.run(main())
