"""Pruebas de la foto de la cámara de la caja (versión 1.11.0 + paso 67 en Supabase, 12 dic 2026).

Usa la misma nube simulada de situaciones_dificiles.py y un programa de Windows simulado (window.cajaApp). Revisa que:
  1  en cada momento elegido por el propietario la caja pide UNA foto con el tipo correcto (con y sin internet)
  2  en una venta normal NO se pide foto
  3  REGLA del propietario: si el DVR / el programa falla, el cobro y los retiros salen IGUAL (ticket y nube)
  4  las fotos suben a la nube solo cuando no hay nada de la caja por subir, y se borran de la computadora al subir
  5  sin el paso 67 en Supabase la caja sigue igual (deja de intentar subir fotos)

Uso:  python3 pruebas/fotos_camara.py [caja/index.html]
"""
import asyncio, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
base = open(os.path.join(AQUI, 'situaciones_dificiles.py'), encoding='utf-8').read()
base = base[:base.rindex('asyncio.run(main())')]
exec(compile(base, 'situaciones_dificiles.py', 'exec'))

# Programa de Windows simulado + Storage simulado + registrar_foto_caja en la nube
EXTRA = r'''
window.FOTOS = []; window.LOCALES = {}; window.SUBIDAS = []; window.REGISTROS = [];
window.CAM = { falla: false };
window.cajaApp = {
  dvrFoto: meta => { if (CAM.falla) throw new Error('DVR roto'); FOTOS.push(meta);
    const n = Date.now() + '-' + Math.random().toString(16).slice(2, 10).padEnd(8, '0'); LOCALES[n] = meta; },
  dvrPendientes: async () => Object.keys(LOCALES).sort().slice(0, 10).map(nombre => ({ nombre, meta: LOCALES[nombre] })),
  dvrLeer: async n => LOCALES[n] ? new Uint8Array([0xFF, 0xD8, 1, 2, 3]) : null,
  dvrSubida: async n => { delete LOCALES[n]; return true; }
};
window.STORAGE = { sinBucket: false, falla: false };
const __from = sb.storage.from;
sb.storage.from = b => b !== 'fotos-caja' ? __from(b) : ({
  upload: async (ruta) => STORAGE.sinBucket ? { error: { message: 'Bucket not found' } }
    : STORAGE.falla ? { error: { message: 'Failed to fetch' } } : (SUBIDAS.push(ruta), { data: { path: ruta }, error: null }),
  list: async () => ({ data: [], error: null }), remove: async () => ({ data: [], error: null })
});
const __nube0 = window.__nube;
window.__nube = async (nombre, a) => {
  if (nombre === 'registrar_foto_caja') {
    if (STORAGE.sinPaso) return { data: null, error: { message: 'Could not find the function public.registrar_foto_caja', code: 'PGRST202' } };
    REGISTROS.push(a); return { data: { ok: true }, error: null };
  }
  return __nube0(nombre, a);
};
true;
'''

CUERPO = r'''
const out = [], ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: cond ? '' : JSON.stringify(info) });
const billetes = (p, den, n) => document.querySelectorAll('.' + p + '-den').forEach(i => { i.value = i.dataset.den === den ? String(n) : ''; i.dispatchEvent(new Event('input', { bubbles: true })); });
const tipos = () => FOTOS.map(f => f.tipo);
const reset = () => { FOTOS.length = 0; };
S.estado.tienda_id = 1;

// 1. Venta normal: sin foto
reset(); S.ultimoCobro = null; poner('p1'); abrirCobro(); escribir('cbRecibido', '200'); $('cbOk').click(); await esperar(500);
ok('1 venta normal: ticket y SIN foto', TICKETS.length === 1 && FOTOS.length === 0, { TICKETS, f: tipos() });
await limpiar();

// 2. El DVR truena: la venta normal y el retiro salen igual
CAM.falla = true; TICKETS.length = 0; SALIDAS.length = 0;
S.ultimoCobro = null; poner('p1'); abrirCobro(); escribir('cbRecibido', '200'); $('cbOk').click(); await esperar(500);
ok('2a DVR roto: la venta se cobra e imprime igual', TICKETS.length === 1, TICKETS);
await limpiar();
abrirRetiro(); billetes('rs', '500', 6); $('rsOk').click(); await esperar(500);
ok('2b DVR roto: el retiro de seguridad se guarda e imprime igual', SALIDAS.includes('RETIRO DE SEGURIDAD') && /Retiro registrado/.test(textoVentana()), { SALIDAS, v: textoVentana() });
CAM.falla = false; await limpiar();

// 3. Sin programa de Windows (caja en el navegador): todo igual
const app = window.cajaApp; window.cajaApp = undefined; TICKETS.length = 0;
S.ultimoCobro = null; poner('p1'); abrirCobro(); escribir('cbRecibido', '200'); $('cbOk').click(); await esperar(500);
ok('3 sin programa de Windows: cobra igual', TICKETS.length === 1, TICKETS);
window.cajaApp = app; await limpiar();

// 4. Retiro de seguridad con internet y sin internet
reset(); abrirRetiro(); billetes('rs', '500', 6); $('rsOk').click(); await esperar(500);
ok('4a retiro de seguridad: 1 foto', tipos().join() === 'retiro_seguridad' && FOTOS[0].ref === '3000', FOTOS);
await limpiar();
reset(); NUBE.modo = 'caida'; RED.sin = true;
abrirRetiro(); billetes('rs', '500', 6); $('rsOk').click(); await esperar(500);
ok('4b retiro de seguridad sin internet: 1 foto', tipos().join() === 'retiro_seguridad', FOTOS);
NUBE.modo = 'ok'; RED.sin = false; await subirTodo(); await limpiar();

// 5. Retiro voluntario
reset(); abrirRetiroVoluntario(); billetes('rv', '500', 2); escribir('rvaNip', '1234'); $('rvOk').click(); await esperar(500);
ok('5 retiro voluntario: 1 foto', tipos().join() === 'retiro_voluntario', { f: FOTOS, v: textoVentana() });
await limpiar();

// 6. Premio Modelo
reset(); S.porId.get('p1').canje_modelo = true; TICKETS.length = 0;
S.ultimoCobro = null; poner('p1'); abrirCobro(); const bp = $('modal').querySelector('[data-f="premio"]'); if (bp) bp.click();
if ($('cbCupon')) $('cbCupon').value = 'CUP12345'; $('cbOk').click(); await esperar(800);
ok('6 premio Modelo: ticket y 1 foto', TICKETS.length === 1 && tipos().join() === 'premio', { TICKETS, f: tipos(), v: textoVentana() });
S.porId.get('p1').canje_modelo = false; await limpiar();

// 7. Abrir turno sin internet
reset(); NUBE.modo = 'caida'; RED.sin = true; await guardarNipLocal('e1', '1111');
window.pantallaVenta = async () => {};
await abrirSinInternet(1000, '1111');
ok('7 abrir turno sin internet: 1 foto con el turno nuevo', tipos().join() === 'abrir_turno' && FOTOS[0].turno_id === S.estado.turno.id, FOTOS);
NUBE.modo = 'ok'; RED.sin = false; await subirTodo(); await limpiar();

// 8. Corte (cerrar turno) con internet y sin internet
reset(); S.estado.turno = { id: 't8', retiro: null, empleado_id: 'e1', empleado: 'Cajero', abierto_en: new Date().toISOString() };
await abrirCorte(); billetes('co', '500', 2); escribir('coClip', '0'); escribir('coNip', '1111'); $('coOk').click(); await esperar(700);
ok('8a cerrar turno: 1 foto', tipos().join() === 'cerrar_turno', { f: tipos(), v: textoVentana() });
await limpiar();
reset(); S.estado.turno = { id: 't9', retiro: null, empleado_id: 'e1', empleado: 'Cajero', abierto_en: new Date().toISOString() };
NUBE.modo = 'caida'; RED.sin = true;
await abrirCorte(); billetes('co', '500', 2); escribir('coClip', '0'); escribir('coNip', '1111'); $('coOk').click(); await esperar(700);
ok('8b cerrar turno sin internet: 1 foto', tipos().join() === 'cerrar_turno', { f: tipos(), v: textoVentana() });
NUBE.modo = 'ok'; RED.sin = false; await subirTodo(); await limpiar();

// 9. Subir fotos a la nube
S.estado.turno = { id: 't1', retiro: null, empleado_id: 'e1', empleado: 'Cajero', abierto_en: new Date().toISOString() };
const antes = Object.keys(LOCALES).length;
localStorage.setItem('caja-cola', JSON.stringify([{ id: 'x', tipo: 'venta', datos: {} }]));
await subirFotosCaja();
ok('9a con ventas por subir: las fotos esperan', SUBIDAS.length === 0 && Object.keys(LOCALES).length === antes, { SUBIDAS });
localStorage.setItem('caja-cola', '[]');
RED.sin = true; await subirFotosCaja(); RED.sin = false;
ok('9b sin internet: no intenta subir', SUBIDAS.length === 0, SUBIDAS);
STORAGE.falla = true; await subirFotosCaja(); STORAGE.falla = false;
ok('9c si la subida falla, las fotos se quedan en la computadora', Object.keys(LOCALES).length === antes && REGISTROS.length === 0, { REGISTROS });
for (let i = 0; i < 4 && Object.keys(LOCALES).length; i++) await subirFotosCaja();
ok('9d sube todas, las registra y las borra de la computadora', antes > 0 && SUBIDAS.length === antes && REGISTROS.length === antes && Object.keys(LOCALES).length === 0,
   { antes, SUBIDAS, n: REGISTROS.length, quedan: Object.keys(LOCALES).length });
ok('9e ruta = tienda/día/nombre.jpg', SUBIDAS.every(r => /^1\/\d{4}-\d{2}-\d{2}\/\d{13}-[0-9a-f]{8}\.jpg$/.test(r)), SUBIDAS);
ok('9f manda tipo, referencia y hora', REGISTROS.some(r => r.p_tipo === 'retiro_seguridad' && r.p_ref === '3000' && r.p_tomada), REGISTROS);

// 10. Sin el paso 67 (carpeta o función no existen): deja de intentar y la caja sigue
STORAGE.sinBucket = true; const n0 = SUBIDAS.length;   // (la subida automática de cada 45 s también corre durante la prueba)
reset(); abrirRetiro(); billetes('rs', '500', 6); $('rsOk').click(); await esperar(500); await limpiar();
await subirFotosCaja(); await subirFotosCaja();
ok('10 sin el paso 67: deja de intentar subir, la foto se queda', fotosSinPaso === true && Object.keys(LOCALES).length === 1 && SUBIDAS.length === n0, { fotosSinPaso, locales: Object.keys(LOCALES).length });
return out;
'''

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg = await nueva_pagina(b)
        await pg.evaluate(PREPARAR, True)
        await pg.evaluate(EXTRA)
        await pg.evaluate("guardarNipLocal('e2', '1234'); guardarNipLocal('e1', '1111')")
        print('--- Fotos de la cámara de la caja', flush=True)
        anotar(await correr(pg, CUERPO))
        bien = sum(1 for r in RESULTADOS if r['ok'])
        print(f'\n{bien}/{len(RESULTADOS)} bien')
        if pg.errores: print('ERRORES JS:', pg.errores[:5])
        await b.close()
        sys.exit(0 if bien == len(RESULTADOS) and not pg.errores else 1)

asyncio.run(main())
