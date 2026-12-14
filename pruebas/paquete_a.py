"""Pruebas del Paquete A (14 dic): cambios 17 (reimprimir / marcar recogido), 20 (comisión de tarjeta) y 19 (Inicio con gráficas).
Corre el panel en Chrome con la nube simulada:  python3 pruebas/paquete_a.py [ruta a caja/panel.html]
Guarda fotos en /tmp/inicio_pc.png, /tmp/inicio_celular.png, /tmp/reimpresion.png"""
import asyncio, sys
from playwright.async_api import async_playwright

ARCHIVO = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/caja-windows/caja/panel.html'

FALSO_SUPABASE = '''window.supabase = { createClient: () => { const q = new Proxy(function(){}, { get: (t,k) => k==='then' ? undefined : q, apply: () => q });
  return { auth: { getSession: async () => ({ data: { session: null } }), onAuthStateChange: () => ({ data: {} }), signOut: async()=>({}) },
           rpc: async () => ({ data: null, error: { message: 'x' } }), from: () => q, storage: { from: () => ({ getPublicUrl: () => ({ data: {} }) }) }, channel: () => q }; } };'''

NUBE = r'''
() => {
const hace = d => new Date(Date.now() - d * 86400000).toISOString();
const ret = (id, codigo, tipo, monto, dias, tienda) => ({ id, codigo, tipo, monto, creado_en: hace(dias), tienda_id: tienda, tienda: tienda === 1 ? 'San José' : 'Pioneros',
  caja: 'Caja 1', cajero: 'Ana', desglose: { 500: monto / 500 }, motivo: null, concepto: null, recogido_en: null, recoleccion_id: null, recogido_manual: false });
window.NUBE = { red: true, llamadas: [], abierta: {}, tarifas: [{ id: 1, porcentaje: 1.9, mas_iva: true, iva: 16, vigente_desde: '2000-01-01', tasa: 0.02204 }],
  retiros: [ret('r1', '111111111111', 'seguridad', 3000, 2, 1), ret('r2', '222222222222', 'cierre', 1500, 1, 1), ret('r3', '333333333333', 'voluntario', 1000, 0.3, 1)] };
const tiendaInfo = id => { const p = NUBE.retiros.filter(r => r.tienda_id === id && !r.recogido_en), ab = NUBE.abierta[id];
  return { id, nombre: id === 1 ? 'San José' : 'Pioneros', dias_aviso: 3, sobres: p.length, total: p.reduce((s, r) => s + r.monto, 0),
           mas_viejo: p.length ? p.map(r => r.creado_en).sort()[0] : null, abierta: ab || null, ultima: null }; };
const hoy = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Merida' });
const dia = n => { const d = new Date(hoy + 'T12:00:00'); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); };
const lunes = (() => { const d = new Date(hoy + 'T12:00:00'); const w = (d.getDay() + 6) % 7; d.setDate(d.getDate() - w); return d.toISOString().slice(0, 10); })();
const sumar = (iso, n) => { const d = new Date(iso + 'T12:00:00'); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); };
const conf = () => ({ ok: true, tasa_hoy: NUBE.tarifas[0].tasa, tarifas: NUBE.tarifas.slice().sort((a, b) => b.vigente_desde.localeCompare(a.vigente_desde)) });
window.rpc = async (nombre, a = {}) => {
  NUBE.llamadas.push({ nombre, a });
  if (!NUBE.red) return { ok: false, motivo: 'error_red' };
  if (nombre === 'retiros_por_recoger') return { ok: true, tiendas: [tiendaInfo(1), tiendaInfo(2)],
    retiros: NUBE.retiros.filter(r => !r.recogido_en || Object.values(NUBE.abierta).some(x => x.id === r.recoleccion_id)).map(r => ({ ...r })) };
  if (nombre === 'recoger_retiro') {
    const r = NUBE.retiros.find(x => x.codigo === a.p_codigo);
    const ab = NUBE.abierta[a.p_tienda] = NUBE.abierta[a.p_tienda] || { id: 'rc' + a.p_tienda, sobres: 0, total: 0, iniciada_en: new Date().toISOString() };
    r.recogido_en = a.p_cuando; r.recoleccion_id = ab.id; r.recogido_manual = !!a.p_manual; ab.sobres++; ab.total += r.monto;
    return { ok: true, retiro: { ...r }, recoleccion: { ...ab } };
  }
  if (nombre === 'reimprimir_retiro') { const r = NUBE.retiros.find(x => x.codigo === a.p_codigo);
    return { ok: true, retiro: { ...r }, empresa: { nombre_comercial: 'Modelorama', razon_social: 'GUADALUPE DEL ROSARIO DZUL CRUZ' },
             tienda: { nombre: 'San José', direccion: 'Calle 1', municipio: 'Tenabo', telefono: '999' } }; }
  if (nombre === 'recolecciones_historial') return { ok: true, recolecciones: [{ id: 'h1', estado: 'cerrada', tienda: 'San José', cerrada_en: hace(1), sobres: 2, total: 4500,
      faltaron: 0, retiros: [{ ...ret('rh1', '777777777777', 'seguridad', 3000, 3, 1), recogido_en: hace(1), recogido_manual: true }, { ...ret('rh2', '888888888888', 'cierre', 1500, 3, 1), recogido_en: hace(1) }] }] };
  if (nombre === 'comision_config') return conf();
  if (nombre === 'guardar_comision') { const t = a.p_porcentaje / 100 * (a.p_mas_iva ? 1.16 : 1);
    NUBE.tarifas.push({ id: 2, porcentaje: a.p_porcentaje, mas_iva: a.p_mas_iva, iva: 16, vigente_desde: a.p_desde, tasa: t }); NUBE.tarifas.sort((x, y) => y.vigente_desde.localeCompare(x.vigente_desde)); return conf(); }
  if (nombre === 'borrar_comision') { NUBE.tarifas = NUBE.tarifas.filter(t => t.id !== a.p_id); return conf(); }
  if (nombre === 'tablero_inicio') {
    const top = a.p_top || 'mes';
    return { ok: true, hoy, tasa_comision: 0.02204, tiendas: [{ id: 1, nombre: 'San José' }, { id: 2, nombre: 'Pioneros' }],
      resumen: { venta: 18450, costo: 15180, piezas: 1032, tickets: 214, tarjeta: 4000, comision: 88.16, ganancia: 3181.84 },
      antes: { venta: 17370, piezas: 1054, tickets: 200, ganancia: 2900 },
      horas: [10, 11, 12, 19, 20].map((h, i) => ({ hora: h, venta: 1000 + i * 500, ganancia: 150 + i * 60, tickets: 10 + i })),
      semana: { desde: sumar(lunes, 7 * (a.p_semana || 0)), hasta: sumar(lunes, 7 * (a.p_semana || 0) + 6),
        dias: [0, 1, 2, 3, 4, 5, 6].map(i => ({ dia: sumar(lunes, 7 * (a.p_semana || 0) + i), tiendas: [{ tienda_id: 1, venta: 10000 + i * 1000 }, { tienda_id: 2, venta: 4000 + i * 500 }] })) },
      mes: { mes: hoy.slice(0, 8) + '01', dias: [{ dia: hoy.slice(0, 8) + '01', venta: 20000, ganancia: 2000, tickets: 200 }, { dia: hoy, venta: 18450, ganancia: 3181.84, tickets: 214 }] },
      anio: { anio: a.p_anio || Number(hoy.slice(0, 4)), meses: [{ mes: Number(hoy.slice(5, 7)), venta: 269389, ganancia: 28996.3, tickets: 1656 }] },
      top: { tipo: top, total: 100000, periodos: top === 'semana' ? [{ nombre: 'Esta semana' }, { nombre: 'Semana pasada' }, { nombre: 'Hace 2 semanas' }]
          : [{ nombre: 'diciembre (en curso)' }, { nombre: 'noviembre' }, { nombre: 'octubre' }],
        productos: [{ nombre: 'MODELO ESPECIAL BOTE', piezas: 6553, a: 41900, b: 50000, c: 48000, pct: 41.9 }, { nombre: 'MONTEJO MEGA', piezas: 1527, a: 16900, b: 0, c: 0, pct: 16.9 }] },
      por_recoger: { sobres: 3, total: 5500, mas_viejo: hace(2) } };
  }
  if (nombre === 'rep_estadisticas') return { ok: true, agrupar: 'dia',
    totales: { venta: 269389, costo: 239317.39, utilidad: 30071.61, piezas: 11492, tickets: 1656, comision: 1075.31, utilidad_neta: 28996.30, tasa_comision: 0.02204 },
    dinero: { retiros_seguridad: 50000, retiros_cierre: 20000, num_retiros: 30, tarjeta: 48789, premio: 0, comision_tarjeta: 1075.31, efectivo: 220000, gastos_caja: 0, gastos_fuerte: 0, compras_caja: 0, compras_fuerte: 0 },
    caja_fuerte: [], serie: [{ periodo: hoy, venta: 49066, costo: 43639.66, utilidad: 5426.34, comision: 191.22, utilidad_neta: 5235.12, tickets: 304, efectivo: 40786, tarjeta: 8676 }],
    departamentos: [{ departamento: 'Cerveza', venta: 269389, utilidad: 30071.61, piezas: 11492 }], por_hora: [], por_dia_semana: [],
    productos: [{ producto_id: 'p1', nombre: 'MODELO', departamento: 'Cerveza', piezas: 10, venta: 100, utilidad: 10 }] };
  if (nombre === 'rep_filtros') return { ok: true, tiendas: [{ id: 1, nombre: 'San José' }, { id: 2, nombre: 'Pioneros' }], cajas: [], empleados: [] };
  return { ok: true };
};
localStorage.clear();
S.yo = { nombre: 'José Manuel', rol: 'dueno' }; S.permisos = ['empresa', 'ventas', 'productos'];
S.datos = { empresa: { nombre_comercial: 'Modelorama' }, sucursales: [{ id: 1, nombre: 'San José', municipio: 'Tenabo' }] };
$('vLogin').classList.add('oculto'); $('vApp').classList.remove('oculto');
window.confirm = () => true;
window.VENTANAS = [];
window.open = () => { const d = { html: '', closed: false, document: { write: t => { d.html += t; }, open: () => { d.html = ''; }, close: () => {} }, close: () => { d.closed = true; } }; VENTANAS.push(d); return d; };
}'''

PRUEBAS = r'''
async () => {
  const res = [], ok = (nombre, c, info = '') => res.push({ nombre, ok: !!c, info: String(info) });
  const espera = ms => new Promise(r => setTimeout(r, ms));
  const texto = () => $('contenido').innerText;
  // ---------- Cambio 17 ----------
  await ir('recoger'); await espera(80);
  ok('17: cada sobre por recoger trae Reimprimir y Marcar recogido', $('rgCuerpo').querySelectorAll('[data-rgr]').length === 3 && $('rgCuerpo').querySelectorAll('[data-rgm]').length === 3, $('rgCuerpo').innerText);
  $('rgCuerpo').querySelector('[data-rgr="111111111111"]').click(); await espera(80);
  const v = VENTANAS[VENTANAS.length - 1];
  ok('17: Reimprimir abre el ticket marcado REIMPRESIÓN', v && v.html.includes('REIMPRESIÓN') && v.html.includes('RETIRO DE SEGURIDAD'), v && v.html.slice(0, 200));
  ok('17: el ticket reimpreso trae monto, desglose, cajero y firma', v.html.includes('$3,000.00') && v.html.includes('6 x $500') && v.html.includes('Ana') && v.html.includes('Firma'));
  ok('17: el ticket reimpreso trae el código de barras (SVG y números)', v.html.includes('<svg') && v.html.includes('1111 1111 1111'));
  ok('17: la reimpresión queda registrada en la nube (bitácora)', NUBE.llamadas.some(l => l.nombre === 'reimprimir_retiro' && l.a.p_codigo === '111111111111'));
  ok('17: el ticket dice la tienda y "se imprime" solo (window.print)', v.html.includes('SAN JOSÉ') && v.html.includes('window.print()'));
  let preguntas = []; window.confirm = t => { preguntas.push(t); return true; };
  $('rgCuerpo').querySelector('[data-rgm="222222222222"]').click(); await espera(80);
  ok('17: Marcar recogido muestra el monto del sistema para compararlo con la nota', preguntas[0] && preguntas[0].includes('$1,500.00') && preguntas[0].includes('nota'), preguntas[0]);
  ok('17: Marcar recogido manda p_manual a la nube', NUBE.llamadas.some(l => l.nombre === 'recoger_retiro' && l.a.p_manual === true && l.a.p_codigo === '222222222222'));
  ok('17: cuenta como recogido (1 de 3)', texto().includes('1 de 3'), texto());
  ok('17: en "Ya escaneados" se distingue "Marcado a mano"', texto().includes('Marcado a mano'), texto());
  window.confirm = () => false;
  $('rgCuerpo').querySelector('[data-rgm="333333333333"]').click(); await espera(50);
  ok('17: si dice que no coincide, no se marca', !NUBE.retiros[2].recogido_en);
  window.confirm = () => true;
  NUBE.red = false;
  $('rgCuerpo').querySelector('[data-rgm="333333333333"]').click(); await espera(50);
  ok('17: sin internet se guarda en el teléfono como "a mano"', rgCola().length === 1 && rgCola()[0].manual === true, JSON.stringify(rgCola()));
  NUBE.red = true; await subirColaRecoger();
  ok('17: al volver el internet sube como "a mano"', rgCola().length === 0 && NUBE.retiros[2].recogido_manual === true);
  ok('17: historial muestra cada sobre con Reimprimir y "escaneado / a mano"', $('rgHist').textContent.includes('Marcado a mano') && $('rgHist').textContent.includes('Escaneado') && $('rgHist').querySelectorAll('[data-rgr]').length === 2, $('rgHist').innerText);
  NUBE.red = false; const nV = VENTANAS.length;
  $('rgHist').querySelector('[data-rgr="777777777777"]').click(); await espera(50);
  ok('17: sin internet reimprime con lo guardado (historial)', VENTANAS.length === nV + 1 && VENTANAS[nV].html.includes('REIMPRESIÓN') && VENTANAS[nV].html.includes('7777 7777 7777'));
  NUBE.red = true;
  // ---------- Cambio 20 ----------
  S.vista = 'empresa'; vistaEmpresa(); await espera(60);
  ok('20: Empresa muestra la comisión 1.9% + IVA = 2.204%', $('emComision').innerText.includes('2.204%') && $('emComision').innerText.includes('más IVA'), $('emComision').innerText);
  ok('20: ejemplo $10,000 → $220.40', $('emComision').innerText.includes('$220.40'));
  $('cmPct').value = '2.5'; $('cmIva').value = '0'; $('cmDesde').value = '2027-01-01'; $('cmGuardar').click(); await espera(60);
  ok('20: guardar tarifa nueva con "vigente desde"', NUBE.llamadas.some(l => l.nombre === 'guardar_comision' && l.a.p_porcentaje === 2.5 && l.a.p_mas_iva === false && l.a.p_desde === '2027-01-01') && $('emComision').innerText.includes('01/01/2027'), $('emComision').innerText);
  S.yo.rol = 'encargado'; vistaEmpresa(); await espera(30);
  ok('20: el encargado no ve la comisión', !$('emComision'));
  S.yo.rol = 'dueno';
  ES.datos = await rpc('rep_estadisticas'); ES.anterior = null; F.desde = F.hasta = new Date().toISOString().slice(0, 10);
  $('contenido').innerHTML = '<div id="resultado"></div>'; pintarEstadisticas();
  ok('20: Estadísticas muestra la utilidad sin comisión', texto().includes('Utilidad (sin comisión)') && texto().includes('$28,996.30'), texto().slice(0, 400));
  ok('20: Estadísticas muestra el renglón "Comisión tarjeta"', texto().includes('Comisión tarjeta') && texto().includes('$1,075.31'));
  // ---------- Cambio 19 ----------
  S.vista = 'inicio'; vistaInicio(); await espera(120);
  const tb = () => $('tbInicio').innerText;
  ok('19: Inicio trae las tarjetas de hoy', tb().includes('Ventas de hoy') && tb().includes('$18,450.00') && tb().includes('Ganancia de hoy') && tb().includes('$3,181.84') && tb().includes('214') && tb().includes('1,032'), tb().slice(0, 500));
  ok('19: la ganancia dice que ya es sin comisión', tb().includes('ya sin $88.16 de comisión'));
  ok('19: compara con el mismo día de la semana pasada', tb().includes('▲ 6.2%'), tb().slice(0, 500));
  ok('19: tarjeta "Por recoger en caja fuerte"', tb().includes('Por recoger en caja fuerte') && tb().includes('$5,500.00'));
  ok('19: gráficas de hora, semana, mes y año', ['Ventas por hora', 'Semana ·', 'Ventas diarias', 'Ventas por mes'].every(t => tb().includes(t)) && $('tbInicio').querySelectorAll('svg').length >= 4);
  ok('19: más vendidos con cambio y % del total', tb().includes('MODELO ESPECIAL BOTE') && tb().includes('▼ 16.2%') && tb().includes('41.9%') && tb().includes('nuevo'), tb().slice(-700));
  document.querySelector('[data-tbt="2"]').click(); await espera(80);
  ok('19: filtro de sucursal pide solo Pioneros', NUBE.llamadas.filter(l => l.nombre === 'tablero_inicio').pop().a.p_tienda === 2 && document.querySelector('[data-tbt="2"]').classList.contains('sel'));
  $('tbSemA').click(); await espera(80);
  ok('19: flecha de semana anterior', NUBE.llamadas.filter(l => l.nombre === 'tablero_inicio').pop().a.p_semana === -1);
  document.querySelector('[data-tbp="semana"]').click(); await espera(80);
  ok('19: más vendidos "Semanal"', NUBE.llamadas.filter(l => l.nombre === 'tablero_inicio').pop().a.p_top === 'semana' && tb().includes('Esta semana'));
  document.querySelector('[data-tbt=""]').click(); await espera(80);
  S.yo.rol = 'encargado'; vistaInicio(); await espera(50);
  ok('19: el encargado NO ve el tablero de ganancias', !$('tbInicio') && !texto().includes('Ganancia de hoy'));
  S.yo.rol = 'dueno';
  NUBE.red = false; TB.datos = null; vistaInicio(); await espera(60);
  ok('19: sin internet avisa sin romper el Inicio', tb().includes('Sin internet') && texto().includes('Hola'));
  NUBE.red = true;
  return res;
}'''


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        errores = []
        res = None
        for nombre, vp in (('pc', {'width': 1366, 'height': 900}), ('celular', {'width': 390, 'height': 844})):
            pg = await b.new_page(viewport=vp, device_scale_factor=1 if nombre == 'pc' else 2)
            await pg.add_init_script(FALSO_SUPABASE)
            await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            pg.on('pageerror', lambda e: errores.append(str(e)))
            await pg.goto('file://' + ARCHIVO)
            await pg.wait_for_timeout(600)
            errores.clear()
            await pg.evaluate(NUBE)
            if res is None:
                res = await pg.evaluate(PRUEBAS)
                # foto del ticket reimpreso
                html = await pg.evaluate("VENTANAS[0].html")
                t = await b.new_page(viewport={'width': 330, 'height': 700}, device_scale_factor=2)
                await t.set_content(html.replace('window.print()', '0'))
                await t.screenshot(path='/tmp/reimpresion.png', full_page=True)
            await pg.evaluate("async () => { S.vista = 'inicio'; vistaInicio(); }")
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=f'/tmp/inicio_{nombre}.png', full_page=True)
        bien = sum(1 for r in res if r['ok'])
        for r in res:
            print(('OK   ' if r['ok'] else 'FALLA') + ' ' + r['nombre'] + ('' if r['ok'] else '  -> ' + r['info'][:400]))
        print(f'{bien}/{len(res)}')
        if errores: print('ERRORES JS:', errores[:5])
        await b.close()
asyncio.run(main())
