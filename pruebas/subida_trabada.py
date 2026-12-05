# 1.8.1 (4 dic): la foto del turno (caja_datos_sin_internet) se queda colgada y la subida de la cola NO debe trabarse.
import asyncio, json, sys, importlib.util
spec = importlib.util.spec_from_file_location('vl', __file__.replace('subida_trabada.py', 'venta_local.py'))
vl = importlib.util.module_from_spec(spec); spec.loader.exec_module(vl)
from playwright.async_api import async_playwright
ARCHIVO = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/caja-windows/caja/index.html'

PRUEBA = r'''async () => {
  const esperar = ms => new Promise(r => setTimeout(r, ms));
  const out = []; const ok = (n, c, i) => out.push({ nombre: n, ok: !!c, info: i === undefined ? '' : JSON.stringify(i) });
  const subidas = () => NUBE.llamadas.filter(l => l.nombre === 'caja_subir').length;
  const venta = id => ({ id, tipo: 'venta', datos: { turno_id: 't1', total_caja: 98, modo: 'local', renglones: [] }, hecha_en: new Date().toISOString() });

  // A) foto colgada para siempre (como San José): la subida espera máximo 15 s y sube
  refrescandoSI = new Promise(() => {});
  guardarLS('caja-cola', [venta('a1'), venta('a2')]);
  const t0 = Date.now(); subirPendientes();
  await esperar(3000); ok('A1 mientras espera la foto todavía no sube (máx 15 s)', subidas() === 0);
  for (let i = 0; i < 30 && leerCola().length; i++) await esperar(1000);
  ok('A2 la cola se subió aunque la foto siguió colgada', leerCola().length === 0 && subidas() === 2, { seg: Math.round((Date.now() - t0) / 1000) });
  refrescandoSI = null;

  // B) refrescarDatosSI con petición que nunca contesta: se corta a los 12 s (abortSignal)
  window.__sbrpc = (nombre) => {
    if (nombre !== 'caja_datos_sin_internet') return Promise.resolve({ data: null, error: { message: 'x' } });
    let sig = null; const p = new Promise((res) => { const t = setInterval(() => { if (sig && sig.aborted) { clearInterval(t); res({ data: null, error: { message: 'AbortError: timeout' } }); } }, 200); });
    p.abortSignal = s => { sig = s; return p; };
    return p;
  };
  const t1 = Date.now(); const pr = refrescarDatosSI();
  ok('B1 empezó la foto', !!refrescandoSI);
  await pr; ok('B2 la foto colgada se soltó sola en ~12 s', refrescandoSI === null && Date.now() - t1 < 14000, { seg: Math.round((Date.now() - t1) / 1000) });

  // C) subiendo trabado (promesa que nunca termina, sin avance > 45 s): el siguiente intento empieza otra subida
  subiendo = new Promise(() => {}); subiendoAvance = Date.now() - 60000;
  guardarLS('caja-cola', [venta('c1')]);
  await subirPendientes();
  ok('C1 con la subida vieja trabada, la nueva sí sube', leerCola().length === 0 && NUBE.ops['c1'], { cola: leerCola().length });
  ok('C2 al terminar queda libre para la siguiente', subiendo === null);

  // D) subida normal reciente (< 45 s) NO se duplica
  NUBE.demora = 1500; guardarLS('caja-cola', [venta('d1'), venta('d2')]);
  const n0 = subidas(); const p1 = subirPendientes(), p2 = subirPendientes();
  ok('D1 dos llamadas seguidas usan la misma subida', p1 === p2);
  await p1; ok('D2 cada operación se mandó una sola vez', subidas() - n0 === 2, { llamadas: subidas() - n0 });
  NUBE.demora = 0;
  return out;
}'''

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        pg = await b.new_page()
        await pg.add_init_script(vl.FALSO_SUPABASE)
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
        errores = []; pg.on('pageerror', lambda e: errores.append(str(e)))
        await pg.goto('file://' + ARCHIVO); await pg.wait_for_timeout(600); errores.clear()
        await pg.evaluate(vl.NUBE); await pg.evaluate(vl.PREPARAR)
        res = await pg.evaluate(PRUEBA)
        for r in res: print(('OK   ' if r['ok'] else 'FALLA'), r['nombre'], r['info'])
        if errores: print('ERRORES JS:', errores)
        print(f"{sum(r['ok'] for r in res)}/{len(res)}")
        await b.close()
asyncio.run(main())
