"""Tus salidas de dinero (paso 82). Panel en Chrome con la nube simulada (las funciones del paso 82 se imitan en JS;
la lógica real del paso 82 se probó en Supabase dentro de una transacción que se deshizo: 27/27).
python3 pruebas/salidas.py   → fotos en /tmp/sd_*.png"""
import asyncio, re
from playwright.async_api import async_playwright
ARCHIVO = '/home/claude/caja-windows/caja/panel.html'
src = open('/home/claude/caja-windows/pruebas/paquete_a.py', encoding='utf-8').read()
FALSO = re.search(r"FALSO_SUPABASE = '''(.*?)'''", src, re.S).group(1)
NUBE = re.search(r"NUBE = r'''(.*?)'''", src, re.S).group(1)
SIM = r"""() => {
  const otra = window.rpc, hoy = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Merida' });
  window.CONFIRMA = []; window.confirm = t => { CONFIRMA.push(t); return true; };
  const SDB = window.SDB = { filas: [], llamadas: [] };
  const emp = [{ id: 'e1', nombre: 'camm830813', rol: 'cajero', tienda_id: 1, ultimo: null }, { id: 'e2', nombre: 'Cajero2', rol: 'cajero', tienda_id: 1, ultimo: { fecha: hoy, monto: 900 } },
               { id: 'e3', nombre: 'Pionero', rol: 'cajero', tienda_id: 2, ultimo: null }, { id: 'e4', nombre: 'Joel Antonio', rol: 'encargado', tienda_id: null, ultimo: null }];
  const gastos = [{ id: 'g1', tienda_id: 1, categoria: 'sueldos', concepto: 'Nómina Ana', monto: 800, dia: hoy, ligado: false },
                  { id: 'g2', tienda_id: 1, categoria: 'insumos', concepto: 'Bolsas', monto: 120, dia: hoy, ligado: false },
                  { id: 'g3', tienda_id: 2, categoria: 'sueldos', concepto: '', monto: 700, dia: hoy, ligado: false }];
  const T = { 1: 'San José', 2: 'Pioneros' };
  window.rpc = async (n, a = {}) => {
    if (window.SINRED) return { ok: false, motivo: 'error_red' };
    if (n === 'salidas_datos') return { ok: true, hoy, dia_semana: 6, tiendas: [{ id: 1, nombre: 'San José' }, { id: 2, nombre: 'Pioneros' }], empleados: emp, gastos_caja: gastos.map(g => ({ ...g, ligado: SDB.filas.some(f => f.gasto_id === g.id && !f.cancelada) })) };
    if (n === 'guardar_salida') { SDB.llamadas.push(a);
      if (SDB.filas.some(f => f.grupo_id === a.p_id)) return { ok: true, ya_estaba: true, total: 0 };
      if (a.p_origen === 'caja' && a.p_tienda == null) return { ok: false, motivo: 'caja_sin_tienda' };
      const rs = a.p_categoria === 'nomina' ? a.p_renglones : [{ monto: a.p_monto }];
      rs.forEach(r => SDB.filas.push({ grupo_id: a.p_id, fecha: a.p_fecha, tienda_id: a.p_tienda, tienda: T[a.p_tienda] || null, categoria: a.p_categoria, origen: a.p_origen,
        concepto: a.p_concepto || null, monto: r.monto, quien: r.persona || (emp.find(e => e.id === r.empleado_id) || {}).nombre || null, gasto_id: a.p_gasto, foto: a.p_foto, referencia: a.p_referencia || null, nota: a.p_nota || null }));
      return { ok: true, total: rs.reduce((s, r) => s + r.monto, 0), renglones: rs.length, cuenta: a.p_origen !== 'caja' }; }
    if (n === 'salidas_lista') {
      const s = SDB.filas.filter(f => !f.cancelada && f.fecha >= a.p_desde && f.fecha <= a.p_hasta && (a.p_tienda == null || f.tienda_id === a.p_tienda));
      const g = {}; s.forEach(f => { const x = g[f.grupo_id] = g[f.grupo_id] || { ...f, monto: 0, renglones: [], ligado: !!f.gasto_id }; x.monto += f.monto; x.renglones.push({ quien: f.quien, monto: f.monto }); });
      const sum = fn => s.filter(fn).reduce((t, f) => t + f.monto, 0), cats = {}; s.forEach(f => { const c = cats[f.categoria] = cats[f.categoria] || { categoria: f.categoria, monto: 0, de_caja: 0 }; c.monto += f.monto; if (f.origen === 'caja') c.de_caja += f.monto; });
      return { ok: true, desde: a.p_desde, hasta: a.p_hasta, tienda: a.p_tienda, grupos: Object.values(g).reverse(), por_categoria: Object.values(cats), por_origen: [],
        negocio: sum(f => f.categoria !== 'personal' && f.origen !== 'caja'), personal: sum(f => f.categoria === 'personal'), desde_caja: sum(f => f.origen === 'caja'), total: sum(() => true), pagos_proveedor: 5000, gastos_caja: 920 }; }
    if (n === 'resumen_ejecutivo') { const f = { cobrado_efectivo: 20000, cobrado_tarjeta: 5000, comision: 110.2, otros_ingresos: 0, gastos: 920, pagos_caja: 300, pagos_propietario: 5000, depositos_devueltos: 0, envase_comprado: 0,
        salidas_propietario: 3300.5, retiros_personales: 1000, entradas: 24889.8, salidas: 10520.5, neto: 14369.3 };
      return { ok: true, hoy, desde: a.p_desde, hasta: a.p_hasta, dias: 1, tienda: a.p_tienda, anterior: { desde: hoy, hasta: hoy }, previo: null,
        actual: { venta: 25000, costo: 21000, utilidad_bruta: 4000, margen_bruto: 16, venta_sin_costo: 0, renglones_sin_costo: 0, tickets: 100, ticket_promedio: 250, depositos: 0, premio: 0,
          gastos: 920, comision: 110.2, gastos_propietario: 3300.5, gastos_total: 4330.7, gastos_categoria: [{ categoria: 'sueldos', monto: 800 }, { categoria: 'insumos', monto: 120 }],
          salidas_categoria: [{ categoria: 'nomina', monto: 2650 }, { categoria: 'servicios', monto: 650.5 }], personal: 1000, salidas_de_caja: 700, salidas_n: 5,
          utilidad_neta: -330.7, margen_neto: -1.3, flujo: f },
        tiendas: [{ tienda_id: 1, tienda: 'San José', venta: 25000, utilidad_bruta: 4000, tickets: 100, utilidad_neta: -330.7 }],
        inventario: { valor: 1, productos: 1, sin_costo: 0, negativos: 0, negativos_piezas: 0, negativos_valor: 0, ultimo_conteo: null },
        dinero: { en_cajas: 0, fondo_cajas: 0, cajas_abiertas: 0, por_recoger: 0, adelantos: 0, por_pagar_7: 0, disponible: 0 },
        cuentas_pagar: { total: 0, vencido: 0, hoy: 0, semana: 0, despues: 0, cuentas: 0, proveedores: [] }, alertas: [],
        confianza: { ventas: 'REAL', utilidad_bruta: 'REAL', gastos: 'ESTIMADO', utilidad_neta: 'ESTIMADO', flujo: 'ESTIMADO', dinero: 'INCOMPLETO', inventario: 'ESTIMADO', cuentas_pagar: 'REAL' } }; }
    if (n === 'creditos_panel') return { ok: true, tiendas: [{ id: 1, nombre: 'San José' }, { id: 2, nombre: 'Pioneros' }], proveedores: [], cuentas: [], pagos: [], vencimientos: [] };
    if (n === 'entregas_bees') return { ok: true, entregas: [] };
    if (n === 'cancelar_salida') { let k = 0; SDB.filas.forEach(f => { if (f.grupo_id === a.p_grupo && !f.cancelada) { f.cancelada = true; k++; } }); return k ? { ok: true, renglones: k, foto: null } : { ok: false, motivo: 'no_encontrada' }; }
    return otra(n, a);
  };
  window.SUBIDAS = []; sb.storage.from = c => ({ upload: async (r, bl) => { SUBIDAS.push([c, r, bl.size]); return { error: null }; }, remove: async r => ({}),
    createSignedUrl: async r => ({ data: { signedUrl: 'data:image/gif;base64,R0lGODlhAQABAAAAACw=' } }) });
}"""
res = []
def ok(n, c, i=''): res.append(bool(c)); print(('OK    ' if c else 'FALLA ') + n + ('' if c else ' -> ' + str(i)[:600]))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        for nom, vp in (('celular', {'width': 390, 'height': 844}), ('pc', {'width': 1366, 'height': 900})):
            errores = []
            pg = await b.new_page(viewport=vp, device_scale_factor=2 if nom == 'celular' else 1)
            await pg.add_init_script(FALSO); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            pg.on('pageerror', lambda e: errores.append(str(e) + ' ' + str(e.stack)[:400]))
            await pg.goto('file://' + ARCHIVO); await pg.wait_for_timeout(500)
            await pg.evaluate(NUBE); await pg.evaluate(SIM)
            await pg.evaluate("localStorage.removeItem('salidas-filtro'); SD.periodo='semana'; SD.tienda=null; SD.datos=null")
            t = lambda s='#contenido': pg.inner_text(s)
            async def listo(ms=500): await pg.wait_for_timeout(ms)
            print('---', nom)
            await pg.evaluate("ir('inicio')"); await listo(900)
            menu = await pg.inner_text('#menu'); ok('Menú: "Tus salidas de dinero" en Dinero', 'Tus salidas de dinero' in menu, menu)
            await pg.evaluate("ir('salidas')"); await listo()
            c = await t(); ok('Pantalla vacía con botones', all(x in c for x in ('Nómina', 'Gasolina y transporte', 'Servicios', 'Para ti (personal)', 'Pago a proveedor', 'No hay salidas registradas', '$5,000.00')), c)
            await pg.screenshot(path=f'/tmp/sd_vacio_{nom}.png', full_page=True)
            # Nómina San José con sobres
            await pg.click('[data-sdn="nomina"]'); await listo(300)
            c = await t('#sdLista'); ok('Nómina: lista de San José con último pago', 'camm830813' in c and 'Cajero2' in c and 'Último pago: $900.00' in c and 'Pionero' not in c, c)
            await pg.fill('[data-sde="e1"]', '1,250'); await pg.fill('[data-sde="e2"]', '1100')
            await pg.click('#sdOtra'); await pg.fill('[data-sdpn="0"]', 'Ayudante sábado'); await pg.fill('[data-sdpm="0"]', '300')
            ok('Total en vivo', 'Total: $2,650.00 · 3 personas' in await t('#sdTotal'), await t('#sdTotal'))
            await pg.screenshot(path=f'/tmp/sd_nomina_{nom}.png', full_page=True)
            await pg.evaluate("{ const x = document.getElementById('cfOk'); x.click(); x.click(); }"); await listo(800)
            ok('Doble clic: una sola nómina', await pg.evaluate("new Set(SDB.llamadas.map(x=>x.p_id)).size") == 1 and await pg.evaluate("SDB.filas.length") == 3)
            a = await pg.evaluate("SDB.llamadas[0]")
            ok('Manda renglones por persona', a['p_categoria'] == 'nomina' and a['p_tienda'] == 1 and a['p_origen'] == 'sobres' and len(a['p_renglones']) == 3 and a['p_renglones'][2] == {'persona': 'Ayudante sábado', 'monto': 300}, a)
            c = await t(); ok('Lista con la nómina y el total', 'Nómina: $2,650.00 guardado' in c and 'Ayudante sábado: $300.00' in c and '3 personas' in c, c)
            # Nómina de Pioneros desde la caja, ligada al gasto de sueldos
            await pg.click('[data-sdn="nomina"]'); await pg.select_option('#sdTienda', '2'); await listo(200)
            ok('Cambia la lista a Pioneros', 'Pionero' in await t('#sdLista') and 'camm830813' not in await t('#sdLista'))
            await pg.select_option('#sdOrigen', 'caja'); await listo(200)
            c = await t('#sdCajaInfo'); ok('Desde caja: avisa que no se vuelve a restar y ofrece el gasto de sueldos', 'no se vuelve a restar' in c and await pg.evaluate("[...document.querySelectorAll('#sdGasto option')].map(o=>o.value).join()") == ',g3', c)
            await pg.select_option('#sdGasto', 'g3'); await pg.fill('[data-sde="e3"]', '700'); await pg.click('#cfOk'); await listo(800)
            c = await t(); ok('Guardada como ya en el corte', 'ya estaba en el corte' in c and 'ya está en el corte' in c and 'Pagado desde la caja' in c, c)
            ok('Se ligó al gasto g3', await pg.evaluate("SDB.llamadas.at(-1).p_gasto") == 'g3')
            # Servicios con chip, General, banco
            await pg.click('[data-sdn="servicios"]'); await pg.fill('#sdMonto', '650.50'); await pg.click('#cfOk'); await listo(300)
            ok('Servicios pide concepto', 'Escribe qué se pagó' in await t('#cfMsg'))
            await pg.click('[data-sdc="Luz"]'); await pg.select_option('#sdOrigen', 'banco'); await pg.select_option('#sdTienda', '1')
            await pg.set_input_files('#cfFoto', '/home/claude/caja-windows/build/icon.png') if await pg.evaluate("!!document.getElementById('cfFoto')") else None
            await pg.click('#cfOk'); await pg.wait_for_timeout(1500)
            s = await pg.evaluate('SUBIDAS'); ok('Foto al almacén privado', s and s[0][0] == 'comprobantes', s)
            c = await t(); ok('Luz guardada', 'Servicios · Luz' in c and '$650.50' in c and 'Ver foto' in c, c)
            # Personal: no deja "De la caja"
            await pg.click('[data-sdn="personal"]'); await listo(200)
            ops = await pg.evaluate("[...document.querySelectorAll('#sdOrigen option')].map(o=>o.value)")
            ok('Personal no ofrece "De la caja"', 'caja' not in ops and 'sobres' in ops, ops)
            await pg.fill('#sdMonto', '1000'); await pg.click('#cfOk'); await listo(800)
            c = await t(); ok('Tarjetas: negocio 3,300.50, personal 1,000, caja 700', '$3,300.50' in c and 'Lo que tomaste para ti\n$1,000.00' in c and 'Pagado desde la caja\n$700.00' in c, c)
            await pg.screenshot(path=f'/tmp/sd_lista_{nom}.png', full_page=True)
            # Gasolina sin cantidad
            await pg.click('[data-sdn="gasolina"]'); await pg.click('#cfOk'); await listo(200); ok('Pide cantidad', 'mayor a cero' in await t('#cfMsg'))
            await pg.click('#cfNo')
            # Filtro por tienda
            await pg.click('[data-sdt="2"]'); await listo()
            c = await t(); ok('Filtro Pioneros: solo su nómina', 'Pionero: $700.00' in c and 'Luz' not in c and 'solo esta tienda' in c, c)
            await pg.click('[data-sdt=""]'); await listo()
            # Excel
            async with pg.expect_download() as d: await pg.click('#sdExcel')
            dl = await d.value; ok('Excel se descarga', dl.suggested_filename.startswith('salidas_Todo_') and dl.suggested_filename.endswith('.xlsx'), dl.suggested_filename)
            # Deshacer
            await pg.click('[data-sdq]'); await listo(700)
            c = await t(); ok('Deshacer pide confirmar y quita', 'Salida deshecha' in c and len(await pg.evaluate('CONFIRMA')) >= 1, c)
            # Proveedor → Créditos
            await pg.click('#sdProv'); await listo(600); ok('Pago a proveedor lleva a Créditos', await pg.evaluate('S.vista') == 'creditos')
            # Sin internet
            await pg.evaluate("SD.datos=null; window.SINRED=true"); await pg.evaluate("ir('salidas')"); await listo()
            ok('Sin internet: mensaje claro', 'internet' in await t('#sdCuerpo'), await t('#sdCuerpo'))
            await pg.evaluate("window.SINRED=false")
            # Falta el paso 82
            await pg.evaluate("""{ const o = window.rpc; window.rpc = async (n, a) => n === 'salidas_datos' ? { ok: false, motivo: 'error_sistema', texto: 'Could not find the function salidas_datos' } : o(n, a); SD.datos = null; }""")
            await pg.evaluate("ir('salidas')"); await listo(); ok('Sin el paso 82: lo dice', 'paso 82' in await t('#sdCuerpo'), await t('#sdCuerpo'))
            # Resumen ejecutivo del Inicio con las salidas
            await pg.evaluate("RE.datos=null; ir('inicio')"); await pg.wait_for_timeout(1200)
            await pg.click('#reMas')
            await pg.evaluate("document.querySelectorAll('#reInicio details').forEach(d => d.open = true)"); await listo(200)
            c = await t('#reInicio'); ok('Resumen: gastos con tus salidas', 'Tus salidas: Nómina' in c and 'Tus salidas: Servicios' in c and 'sin $700.00 que salieron de la caja' in c, c)
            ok('Resumen: flujo con salidas y lo que tomaste', 'Tus salidas (nómina, gasolina, servicios…)' in c and 'Lo que tomaste para ti' in c and 'Lo que tomaste: $1,000.00' in c, c)
            ok('Resumen: utilidad neta no resta lo personal', 'no se resta: no es gasto del negocio' in c, c)
            await pg.screenshot(path=f'/tmp/sd_resumen_{nom}.png', full_page=True)
            await pg.click('#reSalida'); await listo(); ok('Botón ＋ Salida abre Tus salidas', await pg.evaluate('S.vista') == 'salidas')
            ok('Sin errores de JavaScript', not errores, errores)
            await pg.close()
        print(f'\n{sum(res)}/{len(res)}')
asyncio.run(main())
