"""20 dic: panel ordenado. Menú por tarea con buscador, avisos en la campana, modo obscuro, un solo filtro de sucursal
y una tarjeta de gráficas (hoy/semana/mes/año × ventas/ganancia/margen/tickets). Nube simulada con datos que cuadran.
Uso: python3 pruebas/panel_ordenado.py   (deja fotos en /tmp/po_*.png)"""
import asyncio, os, sys
from playwright.async_api import async_playwright
ARCHIVO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'caja', 'panel.html')
FALSO = '''window.supabase = { createClient: () => { const q = new Proxy(function(){}, { get: (t,k) => k==='then' ? undefined : q, apply: () => q });
  return { auth: { getSession: async () => ({ data: {} }), signOut: async () => ({}), onAuthStateChange: () => ({}) }, rpc: async () => ({ data: { ok: true } }), from: () => q, storage: { from: () => q } }; } };'''
NUBE = r'''() => {
window.N = { ll: [], red: true, espera: 0, rol: 'dueno', permisos: [...new Set(MENU.flatMap(g => g.items.map(i => i.permiso)))], sol: 1, ops: 0 };
const hoy = hoyMerida(), T = [{ id: 1, nombre: 'San José' }, { id: 2, nombre: 'Pioneros' }], pz = { 1: 2, 2: 1 };
// venta de un día en una tienda: número fijo según la fecha (San José = el doble de Pioneros). Nada antes de 2026-11-28 ni después de hoy.
const vDia = (d, t) => d > hoy || d < '2026-11-28' ? 0 : pz[t] * (3000 + (fDia(d).d * 137) % 1500 + ([5, 6].includes(fDia(d).dw) ? 3000 : 0));
const dias = (a, b) => { const l = []; for (let d = a; d <= b; d = sumarDias(d, 1)) l.push(d); return l; };
const fila = (ds, t) => { const v = ds.reduce((s, d) => s + (t ? vDia(d, t) : vDia(d, 1) + vDia(d, 2)), 0); return { venta: v, costo: v * .87, utilidad: v * .13, utilidad_neta: v * .12, comision: v * .01, tickets: Math.round(v / 90), piezas: 1, efectivo: v, tarjeta: 0 }; };
N.fila = fila; N.dias = dias; N.vDia = vDia;
rpc = async (n, a = {}) => {
  N.ll.push({ n, a }); if (N.espera) await new Promise(r => setTimeout(r, N.espera)); if (!N.red) return { ok: false, motivo: 'error_red' };
  if (n === 'mis_permisos') return { nombre: 'José Manuel', rol: N.rol, permisos: N.permisos };
  if (n === 'pendientes_panel') return { precios: 2, inventario: [{ tienda: 'Pioneros', tienda_id: 2, toca: true, dias: 9, ultimo: hoy }], conteos_por_cerrar: 0, por_alta: 3, negativos: [{ tienda: 'San José', tienda_id: 1, productos: 12 }], rotos: 0, proveedores_por_asignar: 0 };
  if (n === 'solicitudes_pendientes') return { ok: true, celulares: 1, pendientes: N.sol ? [{ id: 1, tipo: 'proveedor', monto: 1240, descripcion: 'Pago a <b>Sabritas</b>', tienda: 'Pioneros', cajero: 'Alan' }] : [], recientes: [] };
  if (n === 'retiros_por_recoger') return { ok: true, tiendas: [{ id: 1, nombre: 'San José', sobres: 2, total: 3500, mas_viejo: new Date().toISOString(), dias_aviso: 3, retiros: [], recogidos: [] }, { id: 2, nombre: 'Pioneros', sobres: 1, total: 2000, mas_viejo: new Date(Date.now() - 5 * 864e5).toISOString(), dias_aviso: 3, retiros: [], recogidos: [] }] };
  if (n === 'creditos_panel') return { ok: true, tiendas: T, proveedores: [], cuentas: [], pagos: [], vencimientos: [{ vence: sumarDias(hoy, 3), dias: 3, tienda_id: 1, total: 12400, adelanto: 0, por_juntar: 12400 }, { vence: sumarDias(hoy, 20), dias: 20, tienda_id: 1, total: 999, adelanto: 0, por_juntar: 999 }] };
  if (n === 'rep_bajo_costo') return { ok: true, lista: [{ tipo: 'p', ref: 1 }] };
  if (n === 'tamano_base') return { ok: true, bytes: 90e6, limite_mb: 8192, ventas: 9000, tablas: [] };
  if (n === 'ops_caja_problemas') return { ok: true, problemas: N.ops ? [{ id: 'x', tipo: 'venta', total: 85, tienda: 'San José', caja: 'Caja 1', hecha_en: new Date().toISOString(), motivo: 'error' }] : [] };
  if (n === 'tablero_inicio') { const f = fila([hoy], a.p_tienda), hs = [10, 13, 19, 20];
    return { ok: true, hoy, tasa_comision: .02204, tiendas: T, resumen: { venta: f.venta, costo: f.costo, piezas: 300, tickets: f.tickets, tarjeta: 0, comision: 10, ganancia: f.utilidad_neta }, antes: { venta: f.venta * .9, piezas: 280, tickets: 9, ganancia: 9 },
      horas: hs.map((h, i) => ({ hora: h, venta: f.venta * [.1, .2, .3, .4][i], ganancia: f.utilidad_neta * [.1, .2, .3, .4][i], tickets: 10 })), semana: { dias: [] }, mes: { dias: [] }, anio: { meses: [] },
      top: { total: 1, periodos: [{ nombre: 'diciembre (en curso)' }, { nombre: 'noviembre' }, { nombre: 'octubre' }], productos: [{ nombre: 'MODELO ESPECIAL BOTE', piezas: 6553, a: 41900, b: 50000, c: 48000, pct: 41.9 }] }, por_recoger: { sobres: 3, total: 5500, mas_viejo: hoy } }; }
  if (n === 'rep_estadisticas') { const ds = dias(a.p_desde, a.p_hasta).filter(d => vDia(d, 1)), g = new Map();
    ds.forEach(d => { const k = a.p_agrupar === 'mes' ? d.slice(0, 8) + '01' : d; g.set(k, [...(g.get(k) || []), d]); }); const f = fila(ds, a.p_tienda);
    return { ok: true, totales: f, serie: [...g].map(([periodo, l]) => ({ periodo, ...fila(l, a.p_tienda) })), por_hora: ds.length ? [{ hora: 11, venta: f.venta * .25, tickets: 5 }, { hora: 20, venta: f.venta * .75, tickets: 9 }] : [], departamentos: [], por_dia_semana: [], productos: [] }; }
  if (n === 'resumen_ejecutivo') { const f = fila(dias(a.p_desde, a.p_hasta), a.p_tienda);
    return { ok: true, hoy, desde: a.p_desde, hasta: a.p_hasta, dias: 7, tienda: a.p_tienda, anterior: { desde: a.p_desde, hasta: a.p_hasta }, previo: { venta: f.venta * .9, utilidad_bruta: 1, gastos_total: 1, utilidad_neta: 1, flujo: { neto: 1 } },
      actual: { venta: f.venta, costo: f.costo, utilidad_bruta: f.utilidad, margen_bruto: 13, venta_sin_costo: 0, renglones_sin_costo: 0, tickets: f.tickets, ticket_promedio: 90, depositos: 0, premio: 0, gastos: 920, comision: 110.2, gastos_propietario: 0, gastos_total: 4330.7,
        gastos_categoria: [{ categoria: 'sueldos', monto: 800 }], salidas_categoria: [], personal: 0, salidas_de_caja: 0, salidas_n: 0, utilidad_neta: f.utilidad - 4330.7, margen_neto: 8,
        flujo: { cobrado_efectivo: 1, cobrado_tarjeta: 1, comision: 1, otros_ingresos: 0, gastos: 1, pagos_caja: 1, pagos_propietario: 1, depositos_devueltos: 0, envase_comprado: 0, salidas_propietario: 0, retiros_personales: 0, entradas: 20000, salidas: 9000, neto: 11000 } },
      tiendas: T.map(t => ({ tienda_id: t.id, tienda: t.nombre, venta: 1, utilidad_bruta: 1, tickets: 1, utilidad_neta: 1 })), inventario: { valor: 189000, productos: 320, sin_costo: 2, negativos: 12, negativos_piezas: 40, negativos_valor: 900, ultimo_conteo: null },
      dinero: { en_cajas: 5000, fondo_cajas: 2000, cajas_abiertas: 2, por_recoger: 5500, adelantos: 0, por_pagar_7: 12400, disponible: -3900 }, cuentas_pagar: { total: 49200, vencido: 0, hoy: 0, semana: 12400, despues: 36800, cuentas: 2, proveedores: [] },
      alertas: [{ tipo: 'x', nivel: 'aviso', texto: 'Aviso de prueba' }, { tipo: 'cxp_vencidas', nivel: 'urgente', texto: 'Tienes $500 vencidos' }],
      confianza: { ventas: 'REAL', utilidad_bruta: 'REAL', gastos: 'INCOMPLETO', utilidad_neta: 'ESTIMADO', flujo: 'ESTIMADO', dinero: 'INCOMPLETO', inventario: 'ESTIMADO', cuentas_pagar: 'REAL' } }; }
  return { ok: true };
};
sb.auth.signOut = async () => ({});
// esas pantallas tienen sus propias pruebas; aquí solo importa que se llegue a ellas
['catalogo', 'recoger'].forEach(v => VISTAS_VENTAS[v] = () => { $('contenido').innerHTML = '<h2>' + v + '</h2>'; });
}'''
PRUEBAS = r'''async (cel) => {
const res = [], ok = (n, c, i = '') => res.push([n, !!c, String(i).slice(0, 500)]), esp = (ms = 60) => new Promise(r => setTimeout(r, ms)), q = s => document.querySelector(s), qa = s => [...document.querySelectorAll(s)];
await entrarAlPanel(true); await esp(150);
const hoy = hoyMerida();
// Menú
ok('Menú: 7 grupos y 42 apartados, sin repetir', qa('#menuLista [data-grupo]').length === 7 && new Set(qa('#menuLista .lista a').map(a => a.dataset.v)).size === 42 && qa('#menuLista .lista a').length === 42, qa('#menuLista .lista a').length);
ok('Menú: ya no están los botones de arriba ni las tarjetas "Listo"', !$('accesos') && !$('contenido').innerText.includes('Listo') && !q('.modulo'));
const mer = () => q('[data-grupo="Mercancía"]'); ok('Menú: grupo cerrado enseña cuántos avisos tiene', mer().getAttribute('aria-expanded') === 'false' && mer().textContent.includes('1'), mer().textContent);
mer().click(); ok('Menú: se abre y se recuerda', mer().getAttribute('aria-expanded') === 'true' && JSON.parse(localStorage.getItem('panel-grupos'))['Mercancía'] === true); mer().click();
$('menuBusca').value = 'recepcion'; $('menuBusca').oninput({ target: $('menuBusca') });
ok('Buscador: encuentra sin acentos', qa('#menuLista a').length === 1 && q('#menuLista a').dataset.v === 'recepcion', $('menuLista').textContent);
$('menuBusca').value = 'zzz'; $('menuBusca').oninput({ target: $('menuBusca') }); ok('Buscador: dice si no hay', $('menuLista').textContent.includes('No hay un apartado'));
$('menuBusca').value = ''; $('menuBusca').oninput({ target: $('menuBusca') });
const vistas = MENU.flatMap(g => g.items).filter(i => !i.liga).map(i => i.id); ok('Cada apartado tiene su pantalla', vistas.every(v => VISTAS_VENTAS[v] || ['empresa', 'sucursales', 'departamentos', 'cajas'].includes(v)), vistas.filter(v => !VISTAS_VENTAS[v]));
// Avisos
ok('Campana: cuenta los avisos', $('btnAvisos').textContent.includes(String(listaAvisos().length)) && listaAvisos().length >= 9, listaAvisos().length + $('btnAvisos').textContent);
ok('Los avisos ya no ocupan el Inicio', !$('contenido').innerText.includes('sin registrar') && !q('#contenido > .msg'));
$('btnAvisos').click(); const p = $('avisosPanel').innerText;
ok('Avisos agrupados', ['Por autorizar (2)', 'Dinero (4)', 'Mercancía (4)', 'Sistema (1)'].every(x => p.includes(x)), p);
ok('Avisos con su dato', ['$1,240.00', '3 cambios'.replace('3', '2'), '$2,000.00', '$12,400.00', '12 productos en negativo', 'Pagos vencidos', '3 productos sin registrar'].every(x => p.includes(x)) && !p.includes('$999'), p);
ok('Lo que escribe la caja no se mete como código', !q('#avisosPanel b b') && p.includes('<b>Sabritas</b>'));
ok('Sobre atrasado va primero y en rojo', q('.av-fila.urge') && p.includes('hace 5 días'));
[...qa('#avisosPanel button')].find(b => b.textContent === 'Revisar').click(); await esp(); ok('El botón del aviso lleva a su apartado y cierra la lista', S.vista === 'catalogo' && $('avisosPanel').classList.contains('oculto'), S.vista);
ok('Al entrar a un apartado se abre su grupo en el menú', q('[data-grupo="Catálogo"]').getAttribute('aria-expanded') === 'true' && q('#menuLista a.sel').dataset.v === 'catalogo');
N.sol = 0; N.ops = 1; await ir('inicio'); await esp(150);
ok('Al resolverse la autorización se quita el aviso', !listaAvisos().some(a => a.t.startsWith('Autorización')) && AV.solicitudes === 0);
ok('Operación que no se guardó: sigue en el Inicio y en la campana', $('opsCaja').innerText.includes('no se pudo guardar') && listaAvisos().some(a => a.t.includes('no se guardó'))); N.ops = 0; await avisoOpsCaja(); ok('…y se quita al revisarla', !$('opsCaja').innerText && !listaAvisos().some(a => a.t.includes('no se guardó')));
// Resumen
const re = () => $('reInicio').innerText; ok('Resumen: 4 tarjetas', qa('.re-t').length === 4 && ['Ventas', 'Utilidad neta', 'Flujo', 'Cuentas por pagar'].every(x => re().includes(x)), re());
$('reMas').click(); ok('Resumen: "Ver más datos" trae las otras 4, las tiendas y los avisos del periodo', qa('.re-t').length === 8 && re().includes('Valor del inventario') && re().includes('Aviso de prueba') && re().includes('Pioneros')); $('reMas').click();
ok('Resumen: siguen todos los periodos y + Salida', qa('[data-rep]').length === 6 && $('reSalida'));
q('.re-t summary').click(); await esp(); ok('Resumen: al tocar sale el dato exacto', q('.re-t[open] .re-det').innerText.includes('Dato REAL'));
// Gráficas: el total y cada barra contra la nube
const num = t => Number(t.replace(/[^0-9.\-−]/g, '').replace('−', '-')), total = () => num(q('.gr-cifras b').textContent);
const lunes = grRango('semana', 0), clic = async s => { q(s).click(); await esp(); };
for (const [g, r] of [['semana', lunes], ['mes', grRango('mes', 0)], ['anio', grRango('anio', 0)]]) {
  await clic(`[data-grg="${g}"]`); const f = N.fila(N.dias(r.desde, r.hasta), null);
  for (const [i, v] of [['ventas', f.venta], ['ganancia', f.utilidad_neta], ['margen', 12], ['tickets', null]]) { await clic(`[data-gri="${i}"]`);
    ok(`Gráfica ${g} · ${i}: el total cuadra`, v == null ? total() > 0 : Math.abs(total() - v) < .02, total() + ' vs ' + v); }
  await clic('[data-gri="ventas"]'); let s = 0; const nb = qa('[data-grp]').length; for (let x = 0; x < nb; x++) { q(`[data-grp="${x}"]`).click(); s += num(qa('.gr-cifras b')[1].textContent); }
  ok(`Gráfica ${g}: la suma de las barras es el total`, Math.abs(s - total()) < .5, s + ' vs ' + total());
  ok(`Gráfica ${g}: ninguna barra se sale`, qa('.gr-barras i, .gr-barras em').every(b => parseFloat(b.style.height || b.style.bottom) <= 100.01));
}
await clic('[data-grg="hora"]'); ok('Gráfica de hoy por hora cuadra', Math.abs(total() - N.fila([hoy], null).venta) < .02 && $('grInicio').innerText.includes('8 pm a 9 pm'), $('grInicio').innerText);
await clic('#grAtras'); ok('Flecha: ayer', $('grInicio').innerText.includes(String(fDia(sumarDias(hoy, -1)).d) + ' de') && Math.abs(total() - N.fila([sumarDias(hoy, -1)], null).venta) < .02);
await clic('[data-gri="ganancia"]'); ok('Ganancia por hora de ayer: avisa y da el total del día', $('grInicio').innerText.includes('solo se pueden ver del día de hoy') && Math.abs(total() - N.fila([sumarDias(hoy, -1)], null).utilidad_neta) < .02, $('grInicio').innerText);
await clic('#grSig'); ok('Flecha: regresa a hoy y ya no avanza', $('grSig').disabled && $('grInicio').innerText.includes('Hoy,'));
await clic('[data-gri="ventas"]'); await clic('[data-grg="semana"]'); await clic('#grSep');
ok('Comparar tiendas: dos barras por día y leyenda', qa('.gr-barras.dos button').length === 7 && qa('.gr-barras.dos i').length === 14 && q('.gr-pie').innerText.includes('San José') && Math.abs(total() - N.fila(N.dias(lunes.desde, lunes.hasta), null).venta) < .02);
await clic('[data-tbt="2"]'); await esp();
ok('Un solo filtro: hoy, resumen y gráfica piden Pioneros', ['tablero_inicio', 'resumen_ejecutivo', 'rep_estadisticas'].every(n => N.ll.filter(l => l.n === n).pop().a.p_tienda === 2) && qa('[data-tbt]').length === 3 && Math.abs(total() - N.fila(N.dias(lunes.desde, lunes.hasta), 2).venta) < .02 && !$('grSep'), total());
ok('Con una tienda la campana sigue avisando de las dos', listaAvisos().some(a => a.s.includes('San José')) && listaAvisos().some(a => a.s.includes('Pioneros')));
// Cambios rápidos: gana el último
N.espera = 80; GR.cache.clear(); q('[data-grg="anio"]').click(); await esp(10); N.espera = 5; q('[data-grg="mes"]').click(); await esp(250); N.espera = 0; ok('Cambiar rápido de gráfica deja la última', q('[data-grg="mes"]').classList.contains('sel') && $('grInicio').innerText.includes('va en curso') && qa('[data-grp]').length === fDia(hoy).d);
await clic('[data-tbt=""]'); await clic('[data-grg="semana"]'); if (GR.sep) await clic('#grSep');
for (let x = 0; x < 6; x++) await clic('#grAtras'); ok('Periodo sin ventas: lo dice', $('grInicio').innerText.includes('Sin ventas en este periodo') && !/NaN|undefined|Infinity/.test($('contenido').innerText)); GR.off = 0; await cargarGrafica();
// Modo obscuro
$('btnTema').click(); ok('Modo obscuro: cambia y se recuerda', document.documentElement.classList.contains('oscuro') && localStorage.getItem('panel-tema') === 'oscuro' && $('btnTema').textContent.includes('Modo claro'));
// Celular
if (cel) { ok('Celular: barra de abajo con 5 botones', getComputedStyle($('barraAbajo')).display === 'grid' && qa('#barraAbajo button').length === 5); q('[data-ba="_menu"]').click(); ok('Celular: Menú abre encima', getComputedStyle($('menu')).position === 'fixed');
  q('[data-ba="_dinero"]').click(); ok('Celular: Dinero abre el menú en Dinero', q('[data-grupo="Dinero"]').getAttribute('aria-expanded') === 'true' && $('menu').classList.contains('abierto')); q('[data-ba="recoger"]').click(); await esp(); ok('Celular: Recoger entra directo y cierra el menú', S.vista === 'recoger' && !$('menu').classList.contains('abierto')); }
else ok('PC: sin barra de abajo', getComputedStyle($('barraAbajo')).display === 'none');
// Encargado
N.rol = 'encargado'; N.permisos = ['productos', 'inventarios', 'recepcion', 'ventas', 'empresa']; AV.extra = {}; AV.solicitudes = AV.sobres = 0; await entrarAlPanel(false); await esp(150); await ir('inicio'); await esp(100);
ok('Encargado: no ve ganancias, sobres ni salidas', !$('tbInicio') && !$('grInicio') && !q('[data-v="recoger"]') && !q('[data-v="salidas"]') && !q('[data-ba="recoger"]') && !/Ganancia|Utilidad/.test($('contenido').innerText) && !listaAvisos().some(a => a.g === 'Dinero'), JSON.stringify(listaAvisos()));
ok('Encargado: sigue viendo sus apartados y avisos', qa('.modulo').length > 5 && listaAvisos().length > 0);
mostrarLogin(); ok('Al salir se quitan campana y barra', $('btnAvisos').classList.contains('oculto') && getComputedStyle($('barraAbajo')).display === 'none');
return res; }'''


async def main():
    mal = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        for nom, vp in (('pc', {'width': 1366, 'height': 900}), ('celular', {'width': 390, 'height': 844})):
            async def nueva():
                c = await b.new_context(viewport=vp, device_scale_factor=1); pg = await c.new_page(); err = []
                pg.on('pageerror', lambda e: err.append(str(e) + str(e.stack)[:300])); await pg.add_init_script(FALSO)
                await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
                await pg.goto('file://' + ARCHIVO); await pg.wait_for_timeout(300); err.clear(); await pg.evaluate(NUBE); return pg, err
            pg, err = await nueva()
            res = await pg.evaluate(PRUEBAS, nom == 'celular')
            for n, c, i in res:
                if not c: print('FALLA', n, '->', i)
            mal += sum(1 for r in res if not r[1]) + len(err); print(f'{nom}: {sum(1 for r in res if r[1])}/{len(res)}', ('ERRORES JS ' + str(err[:3])) if err else '')
            pg, err = await nueva()
            await pg.evaluate("entrarAlPanel(true)"); await pg.wait_for_timeout(500)
            for tema in ('claro', 'oscuro'):
                if tema == 'oscuro': await pg.click('#btnTema')
                an = await pg.evaluate("document.documentElement.scrollWidth - innerWidth"); print(nom, tema, 'se sale de ancho:', an); mal += an > 0
                await pg.screenshot(path=f'/tmp/po_{nom}_{tema}.png', full_page=True)
                await pg.click('#btnAvisos'); await pg.screenshot(path=f'/tmp/po_{nom}_{tema}_avisos.png'); await pg.keyboard.press('Escape')
            if nom == 'celular': await pg.click('[data-ba="_menu"]'); await pg.screenshot(path='/tmp/po_celular_menu.png')
        await b.close()
    print('TODO BIEN' if not mal else f'{mal} FALLAS'); sys.exit(1 if mal else 0)
if __name__ == '__main__': asyncio.run(main())
