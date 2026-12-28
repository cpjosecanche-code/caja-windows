"""Estado de cuenta de créditos en Excel (paso 93). Panel en Chrome con la nube simulada (datos inventados).
python3 pruebas/estado_cuenta.py [datos.json salida.xlsx]   → con datos de verdad solo arma el Excel; no imprime cifras."""
import asyncio, json, sys, re, pathlib, tempfile
from playwright.async_api import async_playwright
import openpyxl
RAIZ = pathlib.Path(__file__).resolve().parent.parent
src = (RAIZ / 'pruebas/paquete_a.py').read_text(encoding='utf-8')
FALSO = re.search(r"FALSO_SUPABASE = '''(.*?)'''", src, re.S).group(1)
NUBE = re.search(r"NUBE = r'''(.*?)'''", src, re.S).group(1)
mov = lambda f, o, v, c=0, a=0, forma=None, folio=None, nota=None, t='San José': dict(fecha=f, tienda=t, orden=o, vence=v, forma=forma, folio=folio, adelanto=False, cargo=c, abono=a, nota=nota)
INV = {'ok': True, 'desde': None, 'hasta': '2026-12-28', 'primero': '2026-12-01', 'proveedor': 'GRUPO MODELO', 'saldo_inicial': 0, 'a_favor': 12.5,
  'movimientos': [mov('2026-12-01', '100', '2026-12-08', c=1000.10, nota='A & B <mega>'), mov('2026-12-02', '200', '2026-12-31', c=500.25), mov('2026-12-03', '100', '2026-12-08', a=1000.10, forma='deposito', folio='BBVA folio 0012'), mov('2026-12-04', '200', '2026-12-31', a=200.05, forma='transferencia')],
  'creditos': [dict(tienda='San José', orden='100', fecha='2026-12-01', vence='2026-12-08', monto=1000.10, abonado=1000.10, falta=0, nota=None), dict(tienda='San José', orden='200', fecha='2026-12-02', vence='2026-12-31', monto=500.25, abonado=200.05, falta=300.20, nota=None)],
  'pagos': [dict(fecha='2026-12-03', tienda='San José', forma='deposito', folio='BBVA folio 0012', monto=1000.10, a_creditos=1000.10, a_contado=0, a_favor=0), dict(fecha='2026-12-04', tienda='San José', forma='transferencia', folio=None, monto=212.55, a_creditos=200.05, a_contado=0, a_favor=12.5)]}
PANEL = {'ok': True, 'hoy': '2026-12-28', 'tiendas': [{'id': 1, 'nombre': 'San José'}, {'id': 2, 'nombre': 'Pioneros'}], 'proveedores': [{'id': 'm', 'nombre': 'GRUPO MODELO'}, {'id': 'x', 'nombre': 'OTRO'}], 'vencimientos': [], 'cuentas': [], 'pagos': []}
res = []
def ok(n, c, i=''): res.append(bool(c)); print(('OK    ' if c else 'FALLA ') + n + ('' if c else ' -> ' + str(i)[:500]))
async def main():
    real = json.load(open(sys.argv[1])) if len(sys.argv) > 2 else None
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        for nom, vp in (('celular', {'width': 390, 'height': 844}), ('pc', {'width': 1366, 'height': 900})):
            errores = []; pg = await b.new_page(viewport=vp)
            await pg.add_init_script(FALSO); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'blob:')) else r.abort())
            await pg.goto((RAIZ / 'caja/panel.html').as_uri()); await pg.wait_for_timeout(500)
            pg.on('pageerror', lambda e: errores.append(str(e))); await pg.evaluate(NUBE)
            await pg.evaluate("""([panel, dato]) => { const otra = window.rpc; window.PEDIDO = []; window.DATO = dato;
              window.rpc = async (n, a = {}) => { if (n === 'creditos_panel') return panel; if (n === 'entregas_bees') return { ok: true, entregas: [] };
                if (n === 'estado_cuenta_creditos') { PEDIDO.push(a); return DATO; } return otra(n, a); }; }""", [PANEL, real or INV])
            await pg.evaluate("ir('creditos')"); await pg.wait_for_timeout(600)
            await pg.click('#crEstado'); await pg.wait_for_timeout(500)
            if real: await pg.select_option('#cfTienda', '1')
            async with pg.expect_download() as d: await pg.click('#cfOk')
            d = await d.value; ruta = sys.argv[2] if real else f'{tempfile.gettempdir()}/ec_{nom}.xlsx'; await d.save_as(ruta)
            if real: print('Excel armado:', d.suggested_filename); break
            print('---', nom); await pg.wait_for_timeout(200)
            ok('Nombre del archivo', d.suggested_filename == 'Estado_de_cuenta_Grupo_Modelo_Las_dos_tiendas_2026-12-01_a_2026-12-28.xlsx', d.suggested_filename)
            ok('Pide todo, las dos tiendas, Grupo Modelo', await pg.evaluate("PEDIDO[0].p_proveedor === 'm' && PEDIDO[0].p_tienda === null && PEDIDO[0].p_desde === null"))
            ok('El panel dice el saldo', '$300.20' in await pg.inner_text('#cfMsg'), await pg.inner_text('#cfMsg'))
            await pg.screenshot(path=f'{tempfile.gettempdir()}/ec_{nom}.png')
            v, f = openpyxl.load_workbook(ruta, data_only=True), openpyxl.load_workbook(ruta); h, g = v.worksheets[0], f.worksheets[0]
            ok('Tres hojas', v.sheetnames == ['Estado de cuenta', 'Créditos', 'Pagos'], v.sheetnames)
            ok('Saldo renglón por renglón', [h[f'I{r}'].value for r in range(12, 18)] == [0, 1000.1, 1500.35, 500.25, 300.2, 300.2], [h[f'I{r}'].value for r in range(12, 18)])
            ok('Saldo con fórmula, fecha de verdad y texto con & y <', g['I14'].value == '=I13+G14-H14' and str(h['A13'].value)[:10] == '2026-12-01' and h['J13'].value == 'A & B <mega>', (g['I14'].value, h['A13'].value))
            ok('Folio con ceros se conserva', h['F15'].value == 'BBVA folio 0012'); ok('A favor va aparte', h['B8'].value == 300.2 and h['B9'].value == 12.5)
            ok('Total de créditos = saldo', v.worksheets[1]['G8'].value == 300.2); ok('Total de pagos', v.worksheets[2]['E8'].value == 1212.65, v.worksheets[2]['E8'].value)
            await pg.select_option('#cfPer', 'fechas'); ok('Muestra las fechas', await pg.is_visible('#cfDesde')); await pg.fill('#cfDesde', ''); await pg.click('#cfOk'); ok('Pide la fecha', 'Elige la fecha' in await pg.inner_text('#cfMsg'))
            await pg.evaluate("DATO = { ok: false, motivo: 'fechas_al_reves' }"); await pg.select_option('#cfPer', 'pasado'); await pg.click('#cfOk'); await pg.wait_for_timeout(100)
            ok('Error de la nube se explica', 'Desde' in await pg.inner_text('#cfMsg')); q = await pg.evaluate("[PEDIDO.at(-1).p_desde, PEDIDO.at(-1).p_hasta, crMes(-1)]"); ok('Mes pasado completo', q[:2] == q[2] and q[0].endswith('-01'), q)
            await pg.evaluate("DATO = { ok: true, movimientos: [], creditos: [], pagos: [], saldo_inicial: 0 }"); await pg.click('#cfOk'); await pg.wait_for_timeout(100); ok('Sin movimientos avisa', 'No hay' in await pg.inner_text('#cfMsg'))
            ok('Nada se sale del ancho', await pg.evaluate('document.documentElement.scrollWidth <= innerWidth')); ok('Sin errores de JS', not errores, errores)
        await b.close()
    if res: print(f'{sum(res)}/{len(res)}'); sys.exit(not all(res))
asyncio.run(main())
