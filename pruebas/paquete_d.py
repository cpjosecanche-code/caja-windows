"""Pruebas del Paquete D (versión 1.14.0 + paso 75 en Supabase, 15 dic 2026).
  M3  corte de la Clip a ciegas · 14  de cuándo a cuándo no hubo internet · A1  entrar sin correos públicos
  Panel: cancelaciones por cajero (12), precios al costo (11) y cajas sin internet (14)
Uso:  python3 pruebas/paquete_d.py      Guarda fotos en /tmp/d_*.png
"""
import asyncio, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
def leer(n): return open(os.path.join(AQUI, n), encoding='utf-8').read()
b_ = leer('paquete_b.py'); b_ = b_[b_.index("EXTRA = r'''"):b_.index("CUERPO = r'''")]
base = leer('situaciones_dificiles.py'); base = base[:base.rindex('asyncio.run(main())')]
exec(compile(base, 'situaciones_dificiles.py', 'exec'))
exec(compile(b_, 'paquete_b.py', 'exec'))
a_ = {}; t = leer('paquete_a.py'); t = t[t.index("FALSO_SUPABASE ="):t.index("\nasync def")]
exec(compile(t, 'paquete_a.py', 'exec'), a_)

CAJA = r'''
const out = []; const ok = (n, c, d) => out.push({ nombre: n, ok: !!c, info: c ? '' : JSON.stringify(d === undefined ? '' : d).slice(0, 400) });
const esperar = ms => new Promise(r => setTimeout(r, ms));
const esc2 = (id, v) => { $(id).value = v; $(id).dispatchEvent(new Event('input', { bubbles: true })); };
const limpiar = async () => { cerrarModal(); await esperar(30); };
const cortes = () => ARGS.filter(x => x.nombre === 'hacer_corte').length;
const poner = id => { window.TURNO = S.estado.turno = { id, empleado_id: 'e1', empleado: 'Cajero', abierto_en: new Date().toISOString() }; mostrar('pVenta'); };
const vent = () => $('modal').innerText;
// ----- Clip a ciegas -----
S.estado.configuracion.corte_a_ciegas = true; poner('d1'); await abrirCorte();
ok('M3a al abrir el corte NO se ve lo del sistema', !/\$100\.00/.test(vent()) && !/1 cobro/.test(vent()) && $('coClip').value === '', vent());
esc2('coClip', '90');
ok('M3b mientras escribe tampoco', !/MENOS|cuadra|\$100\.00/.test(vent()), vent());
esc2('coClip', ''); $('coComparar').click();
ok('M3c Comparar sin escribir no enseña nada', !/\$100\.00/.test(vent()) && $('coMsg').textContent, vent());
esc2('coClip', '90'); $('coComparar').click();
ok('M3d Comparar enseña lo del sistema y la diferencia', /\$100\.00/.test(vent()) && /MENOS/.test(vent()), vent());
den('co', { 500: 5 }); esc2('coClip', '100'); $('coNip').value = '1234'; $('coOk').click(); await esperar(300);
ok('M3e cambió el número: se cierra y queda lo que escribió primero', cortes() === 1 && (ultimo('guardar_clip_primera') || { a: {} }).a.p_primera === 90, ultimo('guardar_clip_primera'));
await limpiar(); ARGS.length = 0;
poner('d2'); await abrirCorte(); den('co', { 500: 5 }); esc2('coClip', '100'); $('coNip').value = '1234'; $('coOk').click(); await esperar(300);
ok('M3f si cuadra a la primera, un solo clic y sin nota', cortes() === 1 && !ultimo('guardar_clip_primera'));
await limpiar(); ARGS.length = 0;
poner('d3'); await abrirCorte(); den('co', { 500: 5 }); esc2('coClip', '80'); $('coNip').value = '1234'; $('coOk').click(); await esperar(200);
const c1 = cortes(), m1 = $('coMsg').textContent; $('coOk').click(); await esperar(300);
ok('M3g sin Comparar y no cuadra: avisa una vez y a la segunda sigue', c1 === 0 && /no cuadra/.test(m1) && cortes() === 1 && !ultimo('guardar_clip_primera'), { c1, m1 });
await limpiar();
S.estado.configuracion.corte_a_ciegas = false; poner('d4'); await abrirCorte();
ok('M3h con "a ciegas" apagado queda como antes', /\$100\.00/.test(vent()) && !$('coComparar'), vent()); await limpiar();
// ----- Internet -----
['caja-red', 'caja-red-ini', 'caja-cola'].forEach(k => localStorage.removeItem(k)); RED.sin = false; ARGS.length = 0;
marcarRed(false); ok('14a al irse el internet se anota la hora', !!leerLS('caja-red-ini', null));
const hace = m => new Date(Date.now() - m * 60000).toISOString();
guardarLS('caja-red-ini', { d: hace(40), s: false }); marcarRed(true);
ok('14b al regresar queda de cuándo a cuándo', leerLS('caja-red', []).length === 1 && !leerLS('caja-red-ini', null), leerLS('caja-red', []));
await actualizarFolioCaja(); let inf = ultimo('caja_folio').a.p_info;
ok('14c se manda a la nube', inf.cortes_red && inf.cortes_red.length === 1 && inf.version === VERSION_CAJA, inf);
ok('14d si la nube no lo confirma, no se borra', leerLS('caja-red', []).length === 1);
window.CONRED = true; await actualizarFolioCaja(); ok('14e confirmado: se borra de aquí', leerLS('caja-red', []).length === 0, leerLS('caja-red', []));
marcarRed(false); guardarLS('caja-red-ini', { d: hace(0.3), s: false }); marcarRed(true);
ok('14f un parpadeo de menos de 1 minuto no se anota', leerLS('caja-red', []).length === 0);
guardarLS('caja-red-ini', { d: hace(90), s: false }); RED.sin = false; await actualizarFolioCaja();
ok('14g si el programa se cerró sin internet, se manda al volver', ultimo('caja_folio').a.p_info.cortes_red.length === 1 && !leerLS('caja-red-ini', null));
// ----- Entrar -----
localStorage.removeItem('caja-correos'); LG.tiendas = [{ tienda_id: 2, tienda: 'Pioneros', cajas: [{ id: 1, nombre: 'Caja 1' }] }];
LG.tienda = LG.tiendas[0]; LG.caja = LG.tienda.cajas[0]; mostrar('pLogin'); pasoClave();
ok('A1a computadora nueva: pide el correo y la contraseña', !$('lgCorreoCaja').classList.contains('oculto') && !$('btnLogin').classList.contains('oculto') && !$('loginPass').classList.contains('oculto'));
recordarCorreoCaja('Caja1@X.com', 1); pasoClave();
ok('A1b ya guardado: solo la contraseña', $('lgCorreoCaja').classList.contains('oculto') && $('loginCorreo').value === 'caja1@x.com' && leerLS('caja-correo', '') === 'caja1@x.com');
localStorage.removeItem('caja-correos'); LG.caja.correo = 'vieja@x.com'; pasoClave();
ok('A1c con la nube de hoy (todavía manda el correo) sigue igual', $('lgCorreoCaja').classList.contains('oculto') && $('loginCorreo').value === 'vieja@x.com');
return out;
'''
MAS = r'''() => { const antes = window.__nube; window.__nube = async (n, a) => {
  if (n === 'caja_folio' && NUBE.modo === 'ok') { ARGS.push({ nombre: n, a: JSON.parse(JSON.stringify(a || {})) });
    return { data: { ok: true, caja_id: 1, numero: 1, venta_local: true, ultimo: 5, reinicio: 0, ...(window.CONRED ? { red: true } : {}) }, error: null }; }
  if (n === 'guardar_clip_primera') { ARGS.push({ nombre: n, a }); return { data: { ok: true }, error: null }; }
  const r = await antes(n, a); if (n === 'hacer_corte' && r.data && r.data.ok) r.data.corte_id = 'c1'; return r; }; }'''

PANEL = r'''async () => {
const out = []; const ok = (n, c, d) => out.push({ nombre: n, ok: !!c, info: c ? '' : JSON.stringify(d === undefined ? '' : d).slice(0, 400) });
const esperar = ms => new Promise(r => setTimeout(r, ms)), t = () => $('contenido').innerText, ahora = Date.now(), iso = m => new Date(ahora - m * 60000).toISOString();
const antes = window.rpc; window.ENV = [];
PQD.tiendas = [{ id: 1, nombre: 'San José' }, { id: 2, nombre: 'Pioneros' }];
window.rpc = async (n, a = {}) => { ENV.push({ n, a });
  if (n === 'rep_cancelaciones') return { ok: true, cajeros: [{ cajero: 'Pionero', tiendas: 'Pioneros', veces: 6, completas: 5, parciales: 1, monto: 932, max_turno: 4, turnos_pasados: 1, ventas: 349 }, { cajero: 'Ana', tiendas: 'San José', veces: 1, completas: 1, parciales: 0, monto: 74, max_turno: 1, turnos_pasados: 0, ventas: 118 }],
    detalle: [{ creado_en: iso(60), cajero: 'Pionero', tienda: 'Pioneros', folio: 12, caja_num: 1, tipo: 'completa', monto: 108, motivo_rapido: 'Error', causa: 'Se equivocó <b>x</b>', autorizo: 'Joel Antonio' }] };
  if (n === 'rep_sin_internet') return { ok: true, cajas: [{ tienda_id: 1, tienda: 'San José', caja: 'Caja 1', senal: iso(2), version: '1.14.0', pendientes: 0, minutos: 30, abierta: true, atoradas: 0 }, { tienda_id: 2, tienda: 'Pioneros', caja: 'Caja 1', senal: iso(75), version: '1.14.0', pendientes: 3, minutos: 30, abierta: true, atoradas: 1 }],
    cortes: [{ tienda: 'San José', caja: 'Caja 1', desde: iso(300), hasta: iso(172), minutos: 128, origen: 'caja', sesion: false, ventas: 14, otras: 2, importe: 2310, rechazadas: 0 }, { tienda: 'Pioneros', caja: 'Caja 1', desde: iso(500), hasta: iso(450), minutos: 50, origen: 'senal', sesion: false, ventas: 0, otras: 0, importe: 0, rechazadas: 1 }] };
  if (n === 'guardar_aviso_sin_internet') return a.p_minutos >= 10 ? { ok: true } : { ok: false, motivo: 'minutos_aviso_no_validos' };
  if (n === 'rep_bajo_costo') return { ok: true, sin_costo: 105, lista: window.VACIO ? [] : [{ tienda_id: 1, tienda: 'San José', tipo: 'promocion', ref: 'r1', nombre: '6 CORONA BOTE', costo: 110, precio: 108 }, { tienda_id: 2, tienda: 'Pioneros', tipo: 'producto', ref: 'r2', nombre: 'TAKIS', costo: 18, precio: 18 }] };
  return antes(n, a); };
pintarMenu();
ok('menú: las tres pantallas', ['cancelaciones', 'sininternet', 'bajocosto'].every(v => $('menu').querySelector(`[data-v="${v}"]`)));
await ir('cancelaciones'); await esperar(150);
ok('12a por cajero y cada una', /Pionero/.test(t()) && /\$932\.00/.test(t()) && /C1-0012/.test(t()) && /Joel Antonio/.test(t()), t());
ok('12b lo escrito por el cajero no se ejecuta como página', /<b>x<\/b>/.test(t()));
ok('12c marca al que pasó el límite y trae Exportar', $('contenido').querySelector('tr[style*="FDECEA"]') && $('contenido').querySelector('[data-excel]'));
$('fTienda').value = '2'; $('fTienda').onchange(); await esperar(80);
ok('12d filtra por sucursal', ENV.filter(x => x.n === 'rep_cancelaciones').pop().a.p_tienda === 2); $('fTienda').value = ''; $('fTienda').onchange(); await esperar(80);
await ir('sininternet'); await esperar(150);
ok('14h estado de cada caja', /Con internet/.test(t()) && /Sin comunicación desde hace 1 h 15 min/.test(t()) && /1 no se pudieron guardar/.test(t()), t());
ok('14i cada corte con lo vendido', /2 h 8 min/.test(t()) && /\$2,310\.00/.test(t()) && /computadora apagada/.test(t()), t());
$('contenido').querySelector('[data-mred="1"]').value = '5'; $('contenido').querySelector('[data-gred="1"]').click(); await esperar(60); const m1 = $('pdMsg').innerText;
$('contenido').querySelector('[data-mred="1"]').value = '20'; $('contenido').querySelector('[data-gred="1"]').click(); await esperar(60);
ok('14j cambiar los minutos', /10 a 720/.test(m1) && /Guardado/.test($('pdMsg').innerText), m1);
await ir('bajocosto'); await esperar(120);
ok('11a lista con lo que pierde', /6 CORONA BOTE/.test(t()) && /\$2\.00/.test(t()) && /105 productos sin costo/.test(t()), t());
VACIO = true; await ir('bajocosto'); await esperar(80); ok('11b si no hay ninguno lo dice', /Ninguno/.test(t())); VACIO = false;
await ir('inicio'); await esperar(400); ok('11c aviso en Inicio', /2 productos o promociones se venden/.test($('bcInicio').innerText.replace(/\s+/g, ' ')), $('bcInicio').innerText);
S.yo.rol = 'encargado'; pintarMenu();
ok('solo el propietario ve cancelaciones y cajas sin internet', !$('menu').querySelector('[data-v="cancelaciones"]') && !$('menu').querySelector('[data-v="sininternet"]') && $('menu').querySelector('[data-v="bajocosto"]')); S.yo.rol = 'dueno';
return out; }'''

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg = await nueva_pagina(b, await b.new_context(viewport={'width': 1366, 'height': 900}))
        await pg.evaluate(EXTRA); await pg.evaluate(PREPARAR, True); await pg.evaluate(DESPUES); await pg.evaluate(MAS)
        anotar(await correr(pg, CAJA))
        await pg.evaluate("""async () => { S.estado.configuracion.corte_a_ciegas = true; window.TURNO = S.estado.turno = { id: 'f', empleado_id: 'e1', empleado: 'Cajero', abierto_en: new Date().toISOString() }; mostrar('pVenta'); await abrirCorte(); $('coClip').scrollIntoView(); }""")
        await pg.wait_for_timeout(200); await pg.screenshot(path='/tmp/d_corte.png')
        errores = list(pg.errores)
        q = await b.new_page(viewport={'width': 1366, 'height': 900}); q.on('pageerror', lambda e: errores.append('panel: ' + str(e)))
        await q.add_init_script(a_['FALSO_SUPABASE'])
        await q.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort()); await q.goto('file://' + os.path.join(AQUI, '..', 'caja', 'panel.html')); await q.wait_for_timeout(500)
        await q.evaluate(a_['NUBE']); anotar(await q.evaluate(PANEL))
        for v in ('cancelaciones', 'sininternet', 'bajocosto'):
            await q.evaluate("v => ir(v)", v); await q.wait_for_timeout(200); await q.screenshot(path=f'/tmp/d_{v}.png', full_page=True)
        await q.set_viewport_size({'width': 390, 'height': 800}); await q.evaluate("ir('sininternet')"); await q.wait_for_timeout(200); await q.screenshot(path='/tmp/d_celular.png', full_page=True)
        bien = sum(1 for r in RESULTADOS if r['ok']); print(f'\n{bien}/{len(RESULTADOS)} bien')
        if errores: print('ERRORES JS:', errores[:5])
        await b.close(); sys.exit(0 if bien == len(RESULTADOS) and not errores else 1)

asyncio.run(main())
