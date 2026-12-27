"""Cortesías en Ventas → Cambiar pago, Premio Modelo prendido/apagado y reporte Premios y cortesías en el panel (1.18.1, pasos 91 y 92). Nube simulada.   python3 pruebas/cortesias.py [carpeta de muestras]"""
import asyncio, os, re, sys
from playwright.async_api import async_playwright
R = os.path.dirname(os.path.dirname(os.path.realpath(__file__))); SAL = sys.argv[1] if len(sys.argv) > 1 else None
src = open(R + '/pruebas/ticket_corto.py', encoding='utf8').read(); FALSO = src.split("FALSO = '''")[1].split("'''")[0]
exec(src[src.index('def leer(bs'):src.index('async def main')])
mal = n = 0
def ok(t, c, i=''):
    global mal, n; n += 1; mal += not c; print(('✔ ' if c else '✖ ') + t + ('' if c else f' -> {i}'))
PREP = """() => { localStorage.clear(); S.estado = { turno: { id: 't1' }, configuracion: { limite_retiro_seguridad: 3000, dias_devolucion_envase: 3 }, tienda: 'Pioneros', caja: 'Caja 1' }; S.yo = { id: 'e1', nombre: 'Danilo' };
  S.empresa = { nombre_comercial: 'Modelorama' }; S.tienda = {}; S.empleados = [{ id: 'd', nombre: 'José Manuel', rol: 'dueno' }, { id: 'j', nombre: 'Joel', rol: 'encargado' }, { id: 'e1', nombre: 'Danilo', rol: 'cajero' }];
  S.productos = [{ id: 'p1', nombre: 'BOLSA TERMICA', precio_venta: 50, codigo_barras: '1', tipo_producto: 'normal' }, { id: 'm1', nombre: 'CAJA MAYOREO', precio_venta: 500, codigo_barras: '2', tipo_producto: 'mayoreo' }];
  S.porId = new Map(S.productos.map(p => [p.id, p])); S.promos = []; S.kits = new Map(); S.clientes = []; S.cliente = null; S.deposito = { monto: 0, detalle: '' };
  window.LL = []; window.RESP = { ok: true, folio: 7, concepto: 'x', cajero: 'Danilo', autorizo: 'José Manuel' }; window.turnoEnCola = () => false; window.programarDatosSI = () => {}; window.SUBIR = window.subirPendientes; window.subirPendientes = () => {};
  window.rpc = async (nombre, a) => { LL.push({ nombre, a }); if (nombre === 'pedir_autorizacion') return { ok: true, id: 'sol1' }; if (nombre === 'estado_solicitud') return { ok: true, estado: 'autorizada', autorizado_por: 'd', quien: 'José Manuel' };
    if (nombre === 'venta_a_cortesia') { await new Promise(r => setTimeout(r, 60)); return typeof RESP === 'function' ? RESP(a) : { ...RESP }; } if (nombre === 'caja_subir') { await new Promise(r => setTimeout(r, 60)); return typeof RESP === 'function' ? RESP(a) : { ...RESP }; } return { ok: true }; };
  window.PAPEL = 0; window.print = () => PAPEL++; RED.sin = false; RED.sin22 = false; RED.sinSesion = false; mostrar('pVenta'); }"""
CARR = "() => { cerrarModal(); LL.length = 0; S.cobrando = false; S.cliente = null; S.lineas = [{ producto_id: 'p1', nombre: 'BOLSA TERMICA', cantidad: 2, precio: 50, sin_envase: 0 }]; S.ultimoCobro = null; abrirCobro(true); }"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        async def nueva(h, w=1366, alto=768):
            g = await b.new_page(viewport={'width': w, 'height': alto}); await g.add_init_script(FALSO); g.err = []; g.on('pageerror', lambda e: g.err.append(str(e)))
            await g.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort()); await g.goto(f'file://{R}/caja/{h}'); await g.wait_for_timeout(600); g.err.clear(); return g
        g = await nueva('index.html'); ev = g.evaluate; await ev(PREP); await ev(CARR); vis = lambda s: g.locator(s).is_visible()
        ok('al cobrar ya no sale cortesía', await g.locator('#cbCortesia, #cbConcepto').count() == 0 and 'ortes' not in await g.inner_text('#modal'))
        ok('el cobro sigue igual: efectivo elegido y Premio disponible', await vis('#cbEfectivoW') and await g.locator('.formas button').count() == 4)
        V = "{ id: 'v1', folio: 1156, caja_num: 1, total: %s, total_productos: 100, total_depositos: %s, pago_efectivo: %s, pago_tarjeta: %s, pago_premio: %s, cupon_premio: null, estado: 'pagada' }"
        REN = "[{ tipo: 'producto', descripcion: 'BOLSA TERMICA', cantidad: 2, piezas_por_unidad: 1, importe: 100 }]"
        abre = lambda tot=100, dep=0, ef=100, tj=0, pr=0: ev("() => { cerrarModal(); LL.length = 0; cambiarPago(" + V % (tot, dep, ef, tj, pr) + ", " + REN + "); }")
        sub = lambda: ev("LL.filter(x => x.nombre === 'venta_a_cortesia')")
        await ev("void (RESP = { ok: true, folio: 7, concepto: 'Té para proveedor', cajero: 'Danilo', autorizo: 'José Manuel', efectivo: 100, tarjeta: 0, productos: [{ cantidad: 2, nombre: 'BOLSA TERMICA' }] })")
        await abre(); t = await g.inner_text('.formas'); ok('Cambiar pago: Cortesía en lugar de Premio', 'Cortesía' in t and 'Premio' not in t, t)
        await g.keyboard.press('p'); ok('la tecla P ya no hace nada ahí', not await vis('#cpCoW'))
        await g.click('[data-f="cortesia"]'); t = await g.inner_text('#modal')
        ok('pide concepto y NIP solo del propietario; dice cuánto efectivo menos', await vis('#cpConcepto') and await vis('#cpkNip') and not await vis('#cpaNip') and not await vis('#cpMotivo') and '$100.00 MENOS' in t and await ev("[...$('cpkQuien').options].map(o => o.text)") == ['José Manuel (propietario)'], t)
        if SAL: await g.locator('#modal').screenshot(path=SAL + '/cortesia-caja.png')
        await g.click('#cpOk'); ok('sin concepto no deja', 'concepto' in await g.inner_text('#cpMsg') and not await sub())
        await g.fill('#cpConcepto', ''); await g.focus('#cpConcepto'); await g.keyboard.type('Té para proveedor'); ok('en el concepto las letras se escriben', await g.input_value('#cpConcepto') == 'Té para proveedor' and await vis('#cpCoW'))
        await g.click('#cpOk'); ok('sin NIP no deja', 'autorización' in await g.inner_text('#cpMsg') and not await sub())
        await g.fill('#cpkNip', '1234'); await ev('PAPEL = 0'); await ev("$('cpOk').click(); $('cpOk').click()"); await g.wait_for_timeout(300)
        s = await sub(); a = s[0]['a'] if s else {}; ok('doble clic: una sola, con la venta, el concepto y el NIP', len(s) == 1 and a['p_venta'] == 'v1' and a['p_turno'] == 't1' and a['p_concepto'] == 'Té para proveedor' and a['p_autoriza'] == 'd' and a['p_nip_autoriza'] == '1234' and a['p_id'], s)
        ok('avisa', 'CT-0007' in await g.inner_text('#modal') and not await ev("LL.some(x => x.nombre === 'cambiar_forma_pago')"))
        ls, mm, corte, cajon = leer(await ev("[...ticketEscPos($('ticket'), 48)]"), 48); t = '\n'.join(x for x, _ in ls)
        ok('papel: folio, ticket anterior, concepto y autorizó; corta y NO abre el cajón', await ev('PAPEL') == 1 and all(x in t for x in ('CT-0007', 'NO SE COBRÓ', 'Antes: ticket C1-1156', '2 × BOLSA TERMICA', 'Concepto: ', 'Autorizó: José Manuel')) and corte and not cajon and '$' not in t and all(w <= 576 for _, w in ls), t)
        await ev("imprimirVenta({ folio: 1, total: 5, efectivo: 5, recibido: 5, cambio: 0 }, [{ nombre: 'X', cantidad: 1, precio: 5 }], null, false)"); ok('una venta sí abre el cajón', leer(await ev("[...ticketEscPos($('ticket'), 48)]"), 48)[3]); await g.wait_for_timeout(120)
        # rechazo y reintento
        await abre(); await g.click('[data-f="cortesia"]'); await g.fill('#cpConcepto', 'cliente'); await g.fill('#cpkNip', '1234'); await ev("void (RESP = a => (window.IDS = [...(window.IDS || []), a.p_id], { ok: false, motivo: 'error_red' }))"); await g.click('#cpOk'); await g.wait_for_timeout(200); await g.click('#cpOk'); await g.wait_for_timeout(200)
        ids = await ev('IDS'); ok('si se pierde la respuesta reintenta con el mismo número', len(ids) == 2 and ids[0] == ids[1], ids)
        await ev("void (RESP = { ok: false, motivo: 'sin_funcion' })"); await g.click('#cpOk'); await g.wait_for_timeout(150); ok('sin el paso 92 avisa', 'paso 92' in await g.inner_text('#cpMsg'))
        await ev("void (RESP = { ok: false, motivo: 'cortesia_mayoreo' })"); await g.click('#cpOk'); await g.wait_for_timeout(150); ok('mayoreo: mensaje claro', 'mayoreo' in await g.inner_text('#cpMsg'))
        await ev("void (RESP = { ok: false, motivo: 'falta_autorizacion', solo_dueno: true })"); await g.click('#cpOk'); await g.wait_for_timeout(150); ok('NIP malo: avisa y lo borra', await g.inner_text('#cpMsg') != '' and await g.input_value('#cpkNip') == '')
        await g.click('[data-f="tarjeta"]'); ok('al regresar a otra forma vuelve lo de siempre', await vis('#cpaNip') and not await vis('#cpkNip') and 'Cambiar pago' in await g.inner_text('#cpOk'))
        # Clip y depósito
        await abre(112, 12, 0, 112); await g.click('[data-f="cortesia"]'); t = await g.inner_text('#cpEfecto'); ok('pagada con Clip y con depósito: lo dice', '$112.00 en la Clip' in t and 'depósito' in t and 'MENOS' not in t, t)
        await abre(100, 0, 0, 0, 100); ok('una venta de premio no se puede pasar a cortesía, sí a efectivo', await g.locator('[data-f="cortesia"]').count() == 0 and await g.locator('.formas button').count() == 3)
        # celular
        await ev("void (RESP = { ok: true, folio: 10, concepto: 'cliente frecuente', productos: [] })"); await abre(); await g.click('[data-f="cortesia"]'); await g.click('#cpkCel'); ok('por celular también pide el concepto', 'concepto' in await g.inner_text('#cpMsg') and not await ev("LL.some(x => x.nombre === 'pedir_autorizacion')"))
        await g.fill('#cpConcepto', 'cliente frecuente'); await g.click('#cpkCel'); await g.wait_for_timeout(3600); s = await sub(); pa = await ev("LL.find(x => x.nombre === 'pedir_autorizacion').a")
        ok('se pide al celular con el concepto y el folio, y se registra sola al autorizar', pa['p_tipo'] == 'cortesia' and pa['p_monto'] == 100 and 'cliente frecuente' in pa['p_descripcion'] and 'C1-1156' in pa['p_descripcion'] and len(s) == 1 and s[0]['a']['p_nip_autoriza'] == 'SOL:sol1', (pa, s))
        # Premio Modelo apagado
        await ev("S.estado.configuracion.premio_activo = false"); await ev(CARR); ok('premio apagado: no sale al cobrar', await g.locator('[data-f="premio"]').count() == 0 and await g.locator('.formas button').count() == 3)
        await g.keyboard.press('p'); ok('ni con la tecla P', not await vis('#cbPremioW') and await vis('#cbEfectivoW')); ok('y si algo lo intentara, no pasa', 'apagado' in (await ev('problemaPremio(false)') or ''))
        await ev("() => { S.estado.configuracion.premio_activo = true; S.estado.tienda_id = 2; window.PA = false; const o = sb.from; window.sbo = o; sb.from = t => t === 'configuracion' ? { select: () => ({ eq: () => ({ maybeSingle: async () => ({ data: { premio_activo: PA } }) }) }) } : o(t); }")
        await ev(CARR); await g.wait_for_timeout(150); ok('si lo acaban de apagar, el botón se quita solo al abrir el cobro', await g.locator('[data-f="premio"]').count() == 0 and await ev('S.estado.configuracion.premio_activo') is False)
        await ev('void (PA = true)'); await ev('refrescarPremio()'); await ev(CARR); ok('al prenderlo regresa', await g.locator('[data-f="premio"]').count() == 1)
        await ev("() => { delete S.estado.configuracion.premio_activo; sb.from = sbo; }"); await ev(CARR); ok('sin el paso 92 sigue prendido', await g.locator('[data-f="premio"]').count() == 1)
        ok('la caja sin errores', not g.err, g.err)
        # Panel
        DATOS = """{ ok: true, inicio: '2026-12-11', desde: d.p_desde || '2026-12-11', hasta: d.p_hasta || '2026-12-26', premios: [{ id: 'v1', folio: 88, caja_num: 1, fecha: '2026-12-12T03:14:00Z', tienda: 'Pioneros', cajero: 'Danilo', cupon: 'ABC123', valor: 47, estado: 'pagada', productos: [{ nombre: 'CORONA EXTRA MEGA', cantidad: 1, cancelada: 0 }] },
           { id: 'v2', folio: 90, caja_num: 1, fecha: '2026-12-20T20:00:00Z', tienda: 'San José', cajero: 'Luis', cupon: 'ZZZ999', valor: 24, estado: 'cancelada', productos: [{ nombre: 'VICTORIA BOTE', cantidad: 1, cancelada: 1 }] }],
          cortesias: [{ id: 'k1', folio: 7, fecha: '2026-12-26T23:00:00Z', tienda: 'Pioneros', cajero: 'Danilo', concepto: 'Té <b>proveedor', valor: 100, costo: 40, estado: 'entregada', medio: 'celular', autorizo: 'José Manuel', sucursal: { nombre: 'Pioneros' }, productos: [{ nombre: 'BOLSA TERMICA', cantidad: 2 }] },
           { id: 'k2', folio: 6, fecha: '2026-12-25T23:00:00Z', tienda: 'San José', cajero: 'Luis', concepto: 'cliente', valor: 50, costo: 20, estado: 'anulada', anulada_en: '2026-12-26T01:00:00Z', anulada_motivo: 'error', autorizo: 'José Manuel', sucursal: { nombre: 'San José' }, productos: [{ nombre: 'HIELO', cantidad: 1 }] }] }"""
        for w, alto in ((1280, 800), (390, 800)):
            g = await nueva('panel.html', w, alto); ev = g.evaluate
            await ev("""() => { document.querySelectorAll('body > div').forEach(d => d.style.display = 'none'); document.body.insertAdjacentHTML('beforeend', '<div id="zz" style="padding:12px"></div>'); $('zz').append($('contenido')); S.yo = { id: 'd', nombre: 'José Manuel', rol: 'dueno' }; window.PED = [];
              window.rpc = async (n, d) => { PED.push([n, d]); return n === 'rep_filtros' ? { ok: true, hoy: '2026-12-26', sucursales: [{ id: 1, nombre: 'San José' }, { id: 2, nombre: 'Pioneros' }] } : n === 'premio_modelo_activo' ? { ok: true, activo: window.ACT = d.p_activo === undefined ? window.ACT !== false : d.p_activo } : n === 'rep_premios_cortesias' ? """ + DATOS + """ : n === 'rep_ticket' ? { ok: true, folio: 88, caja_num: 1, total: 47, premio: 47, cupon: 'ABC123', cajero: 'Danilo', fecha: '2026-12-12T03:14:00Z', renglones: [] } : { ok: true }; }; }""")
            await ev('vistaPremiosCort()'); await g.wait_for_timeout(200); t = await g.inner_text('#contenido'); e = f'panel {w}: '
            ok(e + 'premio con código, fecha, hora, producto, cajero y sucursal', all(x in t for x in ('ABC123', '11/12/2026', '09:14', 'CORONA EXTRA MEGA', 'Danilo', 'Pioneros', 'C1-0088')), t)
            ok(e + 'cortesía con concepto y costo; la anulada y el cancelado no suman', all(x in t for x in ('CT-0007', 'Té <b>proveedor', 'ANULADA', 'CANCELADO')) and re.search(r'te costaron\s*\$40\.00', t, re.I) and re.search(r'valor de los premios\s*\$47\.00', t, re.I), t)
            if SAL: await g.screenshot(path=f'{SAL}/reporte-{w}.png', full_page=True)
            ok(e + 'botón del premio: prendido → Apagar', 'PRENDIDO' in await g.inner_text('#pcPremio') and await g.inner_text('#pcPremioBtn') == 'Apagar'); await g.click('#pcPremioBtn'); await g.wait_for_timeout(80)
            ok(e + 'se apaga y se puede prender', ['premio_modelo_activo', {'p_activo': False}] in await ev('PED') and 'APAGADO' in await g.inner_text('#pcPremio') and await g.inner_text('#pcPremioBtn') == 'Prender', await g.inner_text('#pcPremio'))
            await g.click('[data-r="semana"]'); await g.wait_for_timeout(80); await g.select_option('#fTienda', '2'); await g.wait_for_timeout(80); u = (await ev('PED.at(-1)'))[1]; ok(e + 'por semana y sucursal', u == {'p_desde': '2026-12-20', 'p_hasta': '2026-12-26', 'p_tienda': 2}, u)
            await g.fill('#fDesde', '2026-12-15'); await g.wait_for_timeout(80); u = (await ev('PED.at(-1)'))[1]; ok(e + 'por fecha', u['p_desde'] == '2026-12-15', u)
            await g.click('#pcInicio'); await g.wait_for_timeout(100); u = (await ev('PED.at(-1)'))[1]; ok(e + 'desde que se habilitó', u == {'p_desde': None, 'p_hasta': None, 'p_tienda': 2} and await g.input_value('#fDesde') == '2026-12-11', u)
            await g.fill('#pcQ', 'te <b>prov'); ok(e + 'buscar (sin acentos)', await g.locator('#pcCortesias tbody tr').count() == 1 and await g.locator('#pcPremios').count() == 0); await g.fill('#pcQ', '')
            await g.select_option('#pcVer', 'premios'); ok(e + 'solo premios', await g.locator('#pcCortesias').count() == 0 and await g.locator('#pcPremios tbody tr').count() == 2); await g.select_option('#pcVer', 'todo')
            await g.click('[data-p="v1"]'); await g.wait_for_timeout(100); ok(e + 'abre el ticket del premio', 'ABC123' in await g.inner_text('#tkPapel'))
            await g.click('[data-c="k1"]'); t = await g.inner_text('#tkVista'); ok(e + 'abre el ticket de la cortesía', 'NO SE COBRÓ' in t and 'Autorizó: José Manuel' in t and 'desde tu celular' in t, t)
            if SAL: await g.locator('#tkVista').screenshot(path=f'{SAL}/ticket-cortesia-{w}.png')
            g.once('dialog', lambda d: asyncio.ensure_future(d.accept('me equivoqué'))); await g.click('#pcAnular'); await g.wait_for_timeout(150); ok(e + 'anular con motivo', ['anular_cortesia', {'p_id': 'k1', 'p_motivo': 'me equivoqué'}] in await ev('PED'))
            await g.click('[data-c="k2"]'); ok(e + 'la anulada no se anula otra vez', await g.locator('#pcAnular').count() == 0)
            ok(e + 'la página no se sale de lado', await ev('$("zz").scrollWidth <= innerWidth + 1'), await ev('$("zz").scrollWidth')); ok(e + 'sin errores', not g.err, g.err)
        await b.close()
    print(f'{n - mal}/{n}'); sys.exit(bool(mal))
asyncio.run(main())
