"""Cortesías en la caja y reporte Premios y cortesías en el panel (1.18.0, paso 91). Nube simulada.   python3 pruebas/cortesias.py [carpeta de muestras]"""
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
    if (nombre === 'caja_subir') { await new Promise(r => setTimeout(r, 60)); return typeof RESP === 'function' ? RESP(a) : { ...RESP }; } return { ok: true }; };
  window.PAPEL = 0; window.print = () => PAPEL++; RED.sin = false; RED.sin22 = false; RED.sinSesion = false; mostrar('pVenta'); }"""
CARR = "() => { cerrarModal(); LL.length = 0; S.cobrando = false; S.cliente = null; S.lineas = [{ producto_id: 'p1', nombre: 'BOLSA TERMICA', cantidad: 2, precio: 50, sin_envase: 0 }]; S.ultimoCobro = null; abrirCobro(true); }"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        async def nueva(h, w=1366, alto=768):
            g = await b.new_page(viewport={'width': w, 'height': alto}); await g.add_init_script(FALSO); g.err = []; g.on('pageerror', lambda e: g.err.append(str(e)))
            await g.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort()); await g.goto(f'file://{R}/caja/{h}'); await g.wait_for_timeout(600); g.err.clear(); return g
        g = await nueva('index.html'); ev = g.evaluate; await ev(PREP); await ev(CARR); vis = lambda s: g.locator(s).is_visible()
        sub = lambda: ev("LL.filter(x => x.nombre === 'caja_subir')")
        ok('el botón está y no estorba: a la izquierda de Regresar, más chico que Cobrar', await ev("(() => { const a = $('cbCortesia').getBoundingClientRect(), c = $('cbOk').getBoundingClientRect(); return a.right < c.left && a.height < c.height && a.width * a.height < c.width * c.height / 2 })()"))
        ok('al abrir sigue en Efectivo', await vis('#cbEfectivoW') and not await vis('#cbCortesiaW'))
        for t in 'xkocsa': await g.keyboard.press(t)
        ok('ninguna tecla abre cortesía', not await vis('#cbCortesiaW'))
        await g.click('#cbCortesia'); ok('pide concepto y NIP; no pide efectivo', await vis('#cbConcepto') and await vis('#cbkNip') and not await vis('#cbEfectivoW'))
        ok('solo se puede elegir al propietario', await ev("[...$('cbkQuien').options].map(o => o.text)") == ['José Manuel (propietario)'])
        if SAL: await g.locator('#modal').screenshot(path=SAL + '/cortesia-caja.png')
        await g.click('#cbOk'); ok('sin concepto no deja', 'concepto' in await g.inner_text('#cbMsg') and not await sub())
        await g.focus('#cbConcepto'); await g.keyboard.type('Té para proveedor'); ok('en el concepto las letras se escriben', await g.input_value('#cbConcepto') == 'Té para proveedor' and await vis('#cbCortesiaW'))
        await g.click('#cbOk'); ok('sin NIP no deja', 'autorización' in await g.inner_text('#cbMsg') and not await sub())
        await g.fill('#cbkNip', '1234'); await ev("$('cbImprimir').checked = true"); await ev("$('cbOk').click(); $('cbOk').click(); cerrarModal()"); await g.wait_for_timeout(300)
        s = await sub(); ok('doble clic: una sola, con concepto, productos y sin dinero', len(s) == 1 and s[0]['a']['p_tipo'] == 'cortesia' and s[0]['a']['p_datos'] == {'turno_id': 't1', 'renglones': [{'producto_id': 'p1', 'cantidad': 2}], 'concepto': 'Té para proveedor', 'autoriza': 'd', 'nip_autoriza': '1234'}, s)
        ok('limpia la venta y avisa', await ev('S.lineas.length') == 0 and 'CT-0007' in await g.inner_text('#ultimaVenta') and 'no se cobra' in await g.inner_text('#ultimaVenta'))
        ls, mm, corte, cajon = leer(await ev("[...ticketEscPos($('ticket'), 48)]"), 48); t = '\n'.join(x for x, _ in ls)
        ok('papel: folio, concepto y autorizó; corta y NO abre el cajón', await ev('PAPEL') == 1 and all(x in t for x in ('CT-0007', 'NO SE COBRÓ', '2 × BOLSA TERMICA', 'Concepto: ', 'Autorizó: José Manuel')) and corte and not cajon and '$' not in t and all(w <= 576 for _, w in ls), t)
        await ev("imprimirVenta({ folio: 1, total: 5, efectivo: 5, recibido: 5, cambio: 0 }, [{ nombre: 'X', cantidad: 1, precio: 5 }], null, false)"); ok('una venta sí abre el cajón', leer(await ev("[...ticketEscPos($('ticket'), 48)]"), 48)[3]); await g.wait_for_timeout(120)
        await ev(CARR); await ev("$('cbImprimir').checked = false; PAPEL = 0"); await g.click('#cbCortesia'); await g.fill('#cbConcepto', 'cliente'); await g.keyboard.press('Enter'); await g.keyboard.type('1234'); await g.keyboard.press('Enter'); await g.wait_for_timeout(300)
        ok('con Enter; sin ticket no sale ningún papel', len(await sub()) == 1 and await ev('PAPEL') == 0)
        # rechazo, reintento y mezcla con un cobro
        await ev(CARR); await ev("RESP = { ok: false, motivo: 'operacion_no_valida' }"); await g.click('#cbCortesia'); await g.fill('#cbConcepto', 'cliente'); await g.fill('#cbkNip', '1234'); await g.click('#cbOk'); await g.wait_for_timeout(200)
        ok('sin el paso 91 avisa y conserva la venta', 'instaladas' in await g.inner_text('#cbMsg') and await ev('S.lineas.length') == 1)
        await ev("void (RESP = a => (window.IDS = [...(window.IDS || []), a.p_id_local], { ok: false, motivo: 'error_red' }))"); await g.click('#cbOk'); await g.wait_for_timeout(200); await g.click('#cbOk'); await g.wait_for_timeout(200)
        ids = await ev('IDS'); ok('si se pierde la respuesta reintenta con el mismo número', len(ids) == 2 and ids[0] == ids[1], ids)
        await ev("void (RESP = a => (IDS.push(a.p_id_local), { ok: true, folio: 9, total: 100, efectivo: 100, recibido: 100, cambio: 0 }))"); await g.click('[data-f="efectivo"]'); await g.fill('#cbRecibido', '100'); await g.click('#cbOk'); await g.wait_for_timeout(300)
        ids = await ev('IDS'); ok('si después se cobra, el cobro lleva OTRO número', len(ids) == 3 and ids[2] != ids[0] and (await sub())[-1]['a']['p_tipo'] == 'venta', ids)
        # celular
        await ev(CARR); await ev("RESP = { ok: true, folio: 10 }"); await g.click('#cbCortesia'); await g.click('#cbkCel'); ok('por celular también pide el concepto', 'concepto' in await g.inner_text('#cbMsg') and not await ev("LL.some(x => x.nombre === 'pedir_autorizacion')"))
        await g.fill('#cbConcepto', 'cliente frecuente'); await g.click('#cbkCel'); await g.wait_for_timeout(3600); s = await sub(); pa = await ev("LL.find(x => x.nombre === 'pedir_autorizacion').a")
        ok('se pide al celular con el concepto y se registra sola al autorizar', pa['p_tipo'] == 'cortesia' and 'cliente frecuente' in pa['p_descripcion'] and len(s) == 1 and s[0]['a']['p_datos']['nip_autoriza'] == 'SOL:sol1', (pa, s))
        # sin internet
        await ev(CARR); await ev("RED.sin = true; window.revisarNipLocal = async (q, n) => n === '1234'"); await g.click('#cbCortesia'); await g.fill('#cbConcepto', 'proveedor'); await g.fill('#cbkNip', '9999'); await g.click('#cbOk'); await g.wait_for_timeout(150)
        ok('sin internet: NIP malo no pasa', 'incorrecto' in await g.inner_text('#cbMsg') and not await ev('leerCola().length')); await g.fill('#cbkNip', '1234'); await ev("$('cbImprimir').checked = true"); await g.click('#cbOk'); await g.wait_for_timeout(200)
        c = await ev('leerCola()'); ok('sin internet: queda guardada para subir, sin el NIP', len(c) == 1 and c[0]['tipo'] == 'cortesia' and c[0]['datos']['nip_autoriza'] == 'LOCAL' and c[0]['datos']['concepto'] == 'proveedor' and '1234' not in str(c) and 'SIN INTERNET' in await ev("$('ticket').textContent"), c)
        ok('no aparece como venta del turno', await ev('ventasTurnoSI().length') == 0)
        # mayoreo
        await ev("() => { cerrarModal(); RED.sin = false; S.lineas = [{ producto_id: 'm1', nombre: 'CAJA MAYOREO', cantidad: 1, precio: 500, mayoreo: true, sin_envase: 0 }]; abrirCobro(true); }"); ok('con kit de mayoreo no sale el botón', await g.locator('#cbCortesia').count() == 0)
        await ev("() => { cerrarModal(); S.cliente = { id: 'c', nombre: 'DOÑA MARI' }; S.lineas = [{ producto_id: 'p1', nombre: 'B', cantidad: 1, precio: 5, sin_envase: 0 }]; abrirCobro(true); }"); ok('con cliente de mayoreo tampoco', await g.locator('#cbCortesia').count() == 0)
        ok('la caja sin errores', not g.err, g.err)
        # Panel
        DATOS = """{ ok: true, inicio: '2026-12-11', desde: d.p_desde || '2026-12-11', hasta: d.p_hasta || '2026-12-26', premios: [{ id: 'v1', folio: 88, caja_num: 1, fecha: '2026-12-12T03:14:00Z', tienda: 'Pioneros', cajero: 'Danilo', cupon: 'ABC123', valor: 47, estado: 'pagada', productos: [{ nombre: 'CORONA EXTRA MEGA', cantidad: 1, cancelada: 0 }] },
           { id: 'v2', folio: 90, caja_num: 1, fecha: '2026-12-20T20:00:00Z', tienda: 'San José', cajero: 'Luis', cupon: 'ZZZ999', valor: 24, estado: 'cancelada', productos: [{ nombre: 'VICTORIA BOTE', cantidad: 1, cancelada: 1 }] }],
          cortesias: [{ id: 'k1', folio: 7, fecha: '2026-12-26T23:00:00Z', tienda: 'Pioneros', cajero: 'Danilo', concepto: 'Té <b>proveedor', valor: 100, costo: 40, estado: 'entregada', medio: 'celular', autorizo: 'José Manuel', sucursal: { nombre: 'Pioneros' }, productos: [{ nombre: 'BOLSA TERMICA', cantidad: 2 }] },
           { id: 'k2', folio: 6, fecha: '2026-12-25T23:00:00Z', tienda: 'San José', cajero: 'Luis', concepto: 'cliente', valor: 50, costo: 20, estado: 'anulada', anulada_en: '2026-12-26T01:00:00Z', anulada_motivo: 'error', autorizo: 'José Manuel', sucursal: { nombre: 'San José' }, productos: [{ nombre: 'HIELO', cantidad: 1 }] }] }"""
        for w, alto in ((1280, 800), (390, 800)):
            g = await nueva('panel.html', w, alto); ev = g.evaluate
            await ev("""() => { document.querySelectorAll('body > div').forEach(d => d.style.display = 'none'); document.body.insertAdjacentHTML('beforeend', '<div id="zz" style="padding:12px"></div>'); $('zz').append($('contenido')); S.yo = { id: 'd', nombre: 'José Manuel', rol: 'dueno' }; window.PED = [];
              window.rpc = async (n, d) => { PED.push([n, d]); return n === 'rep_filtros' ? { ok: true, hoy: '2026-12-26', sucursales: [{ id: 1, nombre: 'San José' }, { id: 2, nombre: 'Pioneros' }] } : n === 'rep_premios_cortesias' ? """ + DATOS + """ : n === 'rep_ticket' ? { ok: true, folio: 88, caja_num: 1, total: 47, premio: 47, cupon: 'ABC123', cajero: 'Danilo', fecha: '2026-12-12T03:14:00Z', renglones: [] } : { ok: true }; }; }""")
            await ev('vistaPremiosCort()'); await g.wait_for_timeout(200); t = await g.inner_text('#contenido'); e = f'panel {w}: '
            ok(e + 'premio con código, fecha, hora, producto, cajero y sucursal', all(x in t for x in ('ABC123', '11/12/2026', '09:14', 'CORONA EXTRA MEGA', 'Danilo', 'Pioneros', 'C1-0088')), t)
            ok(e + 'cortesía con concepto y costo; la anulada y el cancelado no suman', all(x in t for x in ('CT-0007', 'Té <b>proveedor', 'ANULADA', 'CANCELADO')) and re.search(r'te costaron\s*\$40\.00', t, re.I) and re.search(r'valor de los premios\s*\$47\.00', t, re.I), t)
            if SAL: await g.screenshot(path=f'{SAL}/reporte-{w}.png', full_page=True)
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
