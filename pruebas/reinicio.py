# Pruebas de la caja 1.9.0 (paso 56): folios "C1-0001" y reinicio del contador cuando la nube se reinicia.
# Usa la misma nube simulada que pruebas/venta_local.py.  Correr: python3 pruebas/reinicio.py
import asyncio, os, sys
from playwright.async_api import async_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
ARCHIVO = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, '..', 'caja', 'index.html')
_base = open(os.path.join(AQUI, 'venta_local.py'), encoding='utf-8').read().split('async def main')[0]
_g = {}
exec(_base.replace("ARCHIVO = sys.argv[1]", "_X = sys.argv"), _g)
FALSO_SUPABASE, NUBE, PREPARAR = _g['FALSO_SUPABASE'], _g['NUBE'], _g['PREPARAR']

# caja_folio con el paso 56: recibe p_info y contesta "reinicio"
NUBE56 = r'''
() => {
  NUBE.reinicio = 0; NUBE.infos = [];
  const viejo = window.__sbrpc;
  window.__sbrpc = async (nombre, args) => {
    if (nombre === 'caja_folio') {
      if (args && args.p_info) NUBE.infos.push(args.p_info);
      return { data: { ok: true, caja_id: NUBE.caja_id, numero: NUBE.numero, venta_local: NUBE.venta_local, ultimo: NUBE.ultimo, reinicio: NUBE.reinicio }, error: null };
    }
    return viejo(nombre, args);
  };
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
        await pg.goto('file://' + os.path.abspath(ARCHIVO))
        await pg.wait_for_timeout(600)
        errores.clear()
        await pg.evaluate(NUBE)
        await pg.evaluate(PREPARAR)
        await pg.evaluate(NUBE56)
        res = await pg.evaluate(r'''async () => {
          const esperar = ms => new Promise(r => setTimeout(r, ms));
          const out = []; const ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: info === undefined ? '' : JSON.stringify(info) });
          const poner = (id, cant = 1) => { const p = S.porId.get(id); S.lineas = [{ producto_id: id, cantidad: cant, nombre: p.nombre, precio: p.precio_venta }]; pintarLineas && pintarLineas(); };
          const cobrar = async (rec = '200') => { abrirCobro(); if (!$('cbOk')) return 'sin_ventana'; $('cbRecibido').value = rec; $('cbOk').click(); };

          // 1) Formatos
          ok('1a verFolio(5) = C1-0005', verFolio(5) === 'C1-0005', verFolio(5));
          ok('1b SI- y C1- se quedan igual', verFolio('SI-3') === 'SI-3' && verFolio('C1-0005') === 'C1-0005');
          ok('1c caja_num 0 (antes del reinicio) = número solo', verFolio(825, 0) === '825');
          ok('1d folioNum entiende C1-0015, c1-15, 0015 y 15', [ 'C1-0015', 'c1-15', '0015', '15', ' 15 ' ].every(t => folioNum(t) === 15) && folioNum('SI-2') === null && folioNum('') === null);

          // 2) La caja avisa versión y pendientes
          await actualizarFolioCaja();
          const inf = NUBE.infos[NUBE.infos.length - 1] || {};
          ok('2a manda su versión y pendientes 0', inf.version === VERSION_CAJA && inf.pendientes === 0, inf);
          ok('2b guarda reinicio 0 y último 862', folioCaja().reinicio === 0 && folioCaja().ultimo === 862, folioCaja());

          // 3) Venta normal antes del reinicio
          poner('p1'); await cobrar(); await esperar(400);
          ok('3 ticket C1-0863', TICKETS[0] && TICKETS[0].folio === 'C1-0863', TICKETS[0]);

          // 4) La nube se reinicia, pero aquí queda algo sin subir: NO se reinicia todavía
          NUBE.reinicio = 1; NUBE.ultimo = 0; NUBE.ventas = []; NUBE.ops = {};
          guardarLS('caja-cola', [{ id: 'x1', tipo: 'gasto', datos: {}, hecha_en: new Date().toISOString() }]);
          await actualizarFolioCaja();
          ok('4 con pendientes no se reinicia (sigue 863)', folioCaja().ultimo === 863 && folioCaja().reinicio === 0, folioCaja());
          ok('4b avisa pendientes 1', (NUBE.infos[NUBE.infos.length - 1] || {}).pendientes === 1, NUBE.infos[NUBE.infos.length - 1]);
          guardarLS('caja-cola', []);

          // 5) Ya sin pendientes: el contador vuelve a 0 y se limpia lo de antes
          ok('5a antes había ventas anotadas en caja-hechas', leerLS('caja-hechas', []).length > 0, leerLS('caja-hechas', []).length);
          await actualizarFolioCaja();
          ok('5b reinicio 1 y último 0', folioCaja().reinicio === 1 && folioCaja().ultimo === 0, folioCaja());
          ok('5c caja-hechas, caja-folios y foto borradas', leerLS('caja-hechas', []).length === 0 && Object.keys(leerLS('caja-folios', {})).length === 0 && leerLS('caja-si-datos', null) === null);

          // 6) Primera venta después del reinicio: C1-0001, y en la nube folio 1
          S.ultimoCobro = null; poner('p2'); await cobrar('20'); await esperar(400);
          const t = TICKETS[TICKETS.length - 1];
          ok('6a ticket C1-0001', t && t.folio === 'C1-0001', t);
          ok('6b la nube la guardó con folio 1', NUBE.ventas.length === 1 && NUBE.ventas[0].folio === 1 && NUBE.ventas[0].folio_caja === 1, NUBE.ventas);

          // 7) Otra lectura con el mismo reinicio no vuelve a reiniciar
          await actualizarFolioCaja();
          ok('7 no se reinicia dos veces (sigue en 1)', folioCaja().ultimo === 1 && folioCaja().reinicio === 1, folioCaja());
          S.ultimoCobro = null; poner('p1'); await cobrar(); await esperar(400);
          ok('7b siguiente ticket C1-0002', TICKETS[TICKETS.length - 1].folio === 'C1-0002', TICKETS[TICKETS.length - 1]);

          // 8) Depósito de un ticket de antes del reinicio (folio 825) y uno nuevo, escritos de varias formas
          const fut = new Date(Date.now() + 864e5).toISOString();
          guardarLS('caja-si-datos', { recibido_en: Date.now(), depositos: [{ folio: 825, monto: 24, vence_en: fut }, { folio: 3, monto: 12, vence_en: fut }], ventas: [] });
          const a = buscarDepositoSI('825'), c = buscarDepositoSI('C1-0003'), d = buscarDepositoSI('3'), e = buscarDepositoSI('C1-0099');
          ok('8a ticket viejo 825', a.ok && a.monto === 24, a);
          ok('8b C1-0003 y 3 encuentran el mismo', c.ok && d.ok && c.monto === 12 && d.monto === 12, { c, d });
          ok('8c folio que no existe no se encuentra', !e.ok, e);
          return out;
        }''')
        bien = sum(1 for r in res if r['ok'])
        for r in res:
            print(('OK   ' if r['ok'] else 'FALLA') + ' ' + r['nombre'] + ('' if r['ok'] else '  -> ' + r['info']))
        print(f'{bien}/{len(res)}')
        if errores: print('ERRORES JS:', errores[:5])
        await b.close()
asyncio.run(main())
