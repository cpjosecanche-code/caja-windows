# 1.18.0: ticket corto de venta (unos 5 cm con 1 producto y 7.5 con 3 y depósito; folio grande). Caja y panel, driver y ESC/POS.
#   python3 pruebas/ticket_corto.py [carpeta para guardar las muestras]
import asyncio, os, re, sys
from playwright.async_api import async_playwright
RAIZ = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'caja')
SALIDA = sys.argv[1] if len(sys.argv) > 1 else None
CHROME = '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome'
FALSO = '''window.supabase = { createClient: () => { const q = new Proxy(function(){}, { get: (t,k) => k==='then' ? undefined : q, apply: () => q });
  return { auth: { getSession: async () => ({ data: { session: null } }), onAuthStateChange: () => ({ data: {} }), signOut: async()=>({}) }, rpc: () => q, from: () => q, storage: { from: () => q }, channel: () => q }; } };'''
mal = 0
def ok(n, c, i=''):
    global mal
    if not c: mal += 1
    print(('✔ ' if c else '✖ ') + n + ('' if c else f' -> {i}'))

EMP = "{ nombre_comercial: 'Modelorama', razon_social: 'NOMBRE DE PRUEBA DEL ROSARIO XX' }"
TI = {'San José': "{ nombre: 'San José', direccion: 'Calle 10 Numero 43 Colonia Centro entre 13 y 15', municipio: 'Tenabo', telefono: '0000000000' }",
      'Pioneros': "{ nombre: 'Pioneros', direccion: 'Calle 20 Sin Numero Colonia Centro entre 21 y 23', municipio: 'Hecelchakán', telefono: '0000000000' }"}
F = "'2026-12-26T17:41:00Z'"; V = "'2026-12-29T17:41:00Z'"
BASE = f"caja_num: 1, fecha: {F}, deposito_vence: {V}, deposito_estado: 'pendiente', cajero: 'Luis', cliente: 'Público en general'"
CASOS = {
 'uno': f"{{ {BASE}, folio: 4521, total: 125, total_productos: 125, efectivo: 125, recibido: 200, cambio: 75, renglones: [{{ nombre: 'MODELO ESPECIAL BOTE (promo 6 x $125.00)', cantidad: 1, precio: 125, importe: 125 }}] }}",
 'tres': f"{{ {BASE}, folio: 4522, total: 239, total_productos: 215, deposito: 24, deposito_detalle: '2 × botella', efectivo: 239, recibido: 300, cambio: 61, renglones: [{{ nombre: 'MODELO ESPECIAL MEGA (promo 2 x $85.00)', cantidad: 1, precio: 85, importe: 85 }}, {{ nombre: 'MODELO ESPECIAL BOTE', cantidad: 3, precio: 24, importe: 72 }}, {{ nombre: 'MODELO ESPECIAL 473 LATON', cantidad: 2, precio: 29, importe: 58 }}] }}",
 'combinado': f"{{ {BASE}, folio: 4523, total: 12500, total_productos: 12500, tarjeta: 10000, efectivo: 2500, recibido: 3000, cambio: 500, renglones: [{{ nombre: 'SABRITAS RECETA CRUJIENTE MAS JALAPEÑO 101993 & <b>', cantidad: 25, precio: 500, importe: 12500 }}] }}",
 'premio': f"{{ {BASE}, folio: 4524, total: 45, total_productos: 45, premio: 45, cupon: 'ABC123XYZ', renglones: [{{ nombre: 'CORONA EXTRA MEGA', cantidad: 1, precio: 45, importe: 45 }}] }}",
 'tarjeta': f"{{ {BASE}, folio: 4525, total: 45, total_productos: 45, tarjeta: 45, renglones: [{{ nombre: 'CORONA EXTRA MEGA', cantidad: 1, precio: 45, importe: 45 }}] }}",
}
def leer(bs, cols):   # simula la impresora: regresa renglones [(texto, ancho en puntos)], y el largo en mm
    REV = {0xA0:'á',0x82:'é',0xA1:'í',0xA2:'ó',0xA3:'ú',0xB5:'Á',0x90:'É',0xD6:'Í',0xE0:'Ó',0xE9:'Ú',0xA4:'ñ',0xA5:'Ñ',0xAD:'¡',0xFA:'·',0x9E:'×'}
    i, esp, may, fb, t, an, al, out, mm, corte, cajon = 0, 34, 0, 0, '', 0, 0, [], 0.0, False, False
    while i < len(bs):
        c = bs[i]
        if c == 0x1B:
            k = bs[i+1]
            if k == 0x40: i += 2; continue
            if k == 0x32: esp = 34; i += 2; continue
            if k == 0x33: esp = bs[i+2]; i += 3; continue
            if k == 0x4D: fb = bs[i+2]; i += 3; continue
            if k == 0x64: mm += bs[i+2]*esp/8; i += 3; continue
            if k == 0x70: cajon = True; i += 5; continue
            assert k in (0x74, 0x61, 0x45), hex(k); i += 3; continue
        if c == 0x1D:
            k = bs[i+1]
            if k == 0x21: may = bs[i+2]; i += 3; continue
            if k == 0x56: corte = True; i += 4; continue
            raise Exception('GS ' + hex(k))
        if c == 0x0A: mm += max(esp, al)/8; out.append((t, an)); t, an, al = '', 0, 0; i += 1; continue
        t += chr(c) if c < 127 else REV.get(c, '?!'); an += (9 if fb else 12)*(2 if may & 0x10 else 1); al = max(al, (17 if fb else 24)*(2 if may & 1 else 1)); i += 1
    return out, mm, corte, cajon

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        pgs = {}
        for a in ('index', 'panel'):
            pg = await b.new_page(); await pg.add_init_script(FALSO)
            await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            await pg.goto(f'file://{RAIZ}/{a}.html'); await pg.wait_for_timeout(600)
            await pg.evaluate("window.print = () => { window.IMPRESO = (window.IMPRESO || 0) + 1; }"); pgs[a] = pg
        c, pn = pgs['index'], pgs['panel']
        src = [open(f'{RAIZ}/{x}.html', encoding='utf8').read() for x in ('index', 'panel')]
        bl = [re.search(r'// -+ Ticket corto de venta.*?// -+ fin del ticket corto', s, re.S).group(0).replace("timeZone: 'America/Merida', ", '') for s in src]
        ok('el bloque del ticket es igual en la caja y el panel', bl[0] == bl[1])
        dirs = await c.evaluate("['Calle 10 Numero 43 Colonia Centro entre 13 y 15','Calle 20 Sin Numero Colonia Centro entre 21 y 23','Calle 5, Col. Centro','Av. Colonial 8','',null].map(dirCorta)")
        ok('direcciones cortas', dirs == ['Calle 10 No. 43', 'Calle 20 S/N', 'Calle 5', 'Av. Colonial 8', '', ''], dirs)
        for tienda, tj in TI.items():
            for papel in (80, 58):
                for nombre, caso in CASOS.items():
                    et = f'{tienda} {papel} mm {nombre}'
                    await c.evaluate(f"""() => {{ localStorage.setItem('caja-impresion', JSON.stringify({{ papel: {papel}, margen: 4 }})); S.empresa = {EMP}; S.tienda = {tj};
                      S.estado = {{ tienda: '{tienda}', caja: 'Caja 1', configuracion: {{}} }}; S.yo = {{ nombre: 'Luis' }}; const r = {caso}; imprimirVenta(r, r.renglones, null, false); }}""")
                    # letra de prueba con el mismo ancho que Consolas
                    await c.evaluate("""async () => { if (window.LF) return; window.LF = 1; const e = document.createElement('style'); e.textContent = "@font-face { font-family: Consolas; src: local('DejaVu Sans Mono Bold'), local('DejaVuSansMono-Bold'); size-adjust: 91.3%; font-weight: 100 900; }"; document.head.appendChild(e); await document.fonts.load('700 13px Consolas'); }""")
                    await c.emulate_media(media='print'); await c.evaluate('document.fonts.ready')
                    m = await c.evaluate("""() => { const t = document.getElementById('ticket'), k = t.querySelector('.tkc'), W = t.getBoundingClientRect().right;
                      return { mm: t.offsetHeight * 25.4 / 96, fuera: [...t.querySelectorAll('*')].filter(x => x.getBoundingClientRect().right > W + 1).length, texto: t.innerText, f: parseFloat(getComputedStyle(k.querySelector('.fo')).fontSize), n: parseFloat(getComputedStyle(k.querySelector('.q')).fontSize) }; }""")
                    if SALIDA: await c.locator('#ticket').screenshot(path=f'{SALIDA}/{papel}-{nombre}-{tienda[:3]}.png')
                    await c.emulate_media(media='screen')
                    ok(f'{et}: nada se sale de la orilla', m['fuera'] == 0, m)
                    ok(f'{et}: folio más grande que los productos', m['f'] > m['n'] * 1.35, m)
                    cols = 48 if papel == 80 else 32
                    bs = await c.evaluate(f"[...ticketEscPos(document.getElementById('ticket'), {cols})]")
                    ls, mm, corte, cajon = leer(bs, cols); tx = '\n'.join(l for l, _ in ls); un = re.sub(r'\s+', ' ', tx)
                    ok(f'{et}: directo, ningún renglón más ancho que el papel; corta y abre el cajón', all(w <= cols*12 for _, w in ls) and corte and cajon and '?' not in tx, ls)
                    for q in [f"FOLIO C1-{4521 + list(CASOS).index(nombre)}", 'Luis', '26/12/2026', 'TOTAL', '¡Gracias por su compra!', 'menores de edad']:
                        if q not in un or q not in re.sub(r'\s+', ' ', m['texto']): ok(f'{et}: falta {q}', False, tx)
                    if nombre == 'tres': ok(f'{et}: depósito con monto, folio y fecha límite', 'ENVASE $24.00' in un and '29/12/2026' in un and un.count('C1-4522') == 2 and re.search(r'2 × (\$24.00 )?botella', un), un)
                    if nombre == 'combinado': ok(f'{et}: tarjeta, efectivo y cambio', all(x in un for x in ('$10,000.00', '$3,000.00', '$500.00', '$12,500.00')), un)
                    if nombre == 'premio': ok(f'{et}: cupón', 'Cupón: ABC123XYZ' in un and 'Efectivo' not in un, un)
                    if nombre == 'tarjeta': ok(f'{et}: solo tarjeta', 'Tarjeta' in un and 'Cambio' not in un, un)
                    if papel == 80 and nombre in ('uno', 'tres'):
                        print(f'    largo con driver {m["mm"]:.1f} mm · directo {mm - 4.25:.1f} mm (sin el renglón en blanco antes del corte)')
                        top = {'uno': 53, 'tres': 79}[nombre]
                        ok(f'{et}: largo', m['mm'] <= top and mm - 4.25 <= top, (m['mm'], mm))
                        if tienda == 'San José': print('\n'.join('      |' + l for l, _ in ls))
                    # el mismo ticket reimpreso desde el panel
                    ph = await pn.evaluate(f"(() => {{ const r = {{ ...{caso}, empresa: {EMP}, tienda: {tj} }}; const d = new DOMParser().parseFromString('<body>' + htmlTicket(r) + '</body>', 'text/html'); return [...ticketEscPos(d.body, {cols})]; }})()")
                    pl, _, pc, pcaj = leer(ph, cols)
                    ok(f'{et}: el panel imprime lo mismo + REIMPRESIÓN, sin abrir el cajón', [l for l, _ in pl if 'REIMPRESIÓN' not in l] == [l for l, _ in ls] and any('REIMPRESIÓN' in l for l, _ in pl) and pc and not pcaj, (pl, ls))
        # avisos y mayoreo
        await c.evaluate(f"(() => {{ localStorage.setItem('caja-impresion', JSON.stringify({{ papel: 80, letra: 'grande' }})); const r = {{ ...{CASOS['uno']}, estado: 'cancelada', sin_internet: true, folio: 'SI-7' }}; imprimirVenta(r, r.renglones, {{ nombre: 'DOÑA MARI' }}, true); }})()")
        t = await c.evaluate("document.getElementById('ticket').textContent")
        ok('reimpresión, cancelada, sin internet, folio provisional y cliente de mayoreo', all(x in t for x in ('REIMPRESIÓN', 'VENTA CANCELADA', 'VENTA SIN INTERNET', 'Folio provisional', 'FOLIO SI-7', 'Cliente: DOÑA MARI')), t)
        for est, dice in (('devuelto', 'YA DEVUELTO'), ('cancelado', 'depósito cancelado'), ('vencido', 'depósito vencido el 29/12/2026')):
            t = await pn.evaluate(f"htmlTicket({{ ...{CASOS['tres']}, deposito_estado: '{est}', empresa: {EMP}, tienda: {TI['San José']}, cancelaciones: [{{ tipo: 'parcial', monto: 24, fecha: {F}, causa: 'no quiso' }}] }})")
            ok(f'panel: depósito {est} y cancelación parcial', dice in t and 'CANCELACIÓN PARCIAL: $24.00' in t and 'no quiso' in t, t)
        av = await c.evaluate("(() => { const f = h => { const d = document.createElement('div'); d.innerHTML = h; const b = [...ticketEscPos(d, 48)], i = b.lastIndexOf(0x56) - 1; return b.slice(i - 3, i + 4); }; return [f('<div class=\"tkc\"><div>x</div></div>'), f('<div>x</div>')]; })()")
        ok('antes del corte: 1 renglón en el ticket corto y 4 en los demás papeles', av == [[27, 100, 1, 29, 86, 66, 0], [27, 100, 4, 29, 86, 66, 0]], av)
        # C1-1152 de Pioneros (27 dic): promoción + sueltas salía junto, con "a $21.63" y un "?" en lugar del guion
        v = await c.evaluate("""() => { const P = [{ id: 'a', nombre: 'MODELO ESPECIAL BOTE', precio_venta: 24, tipo_producto: 'normal' }, { id: 'b', nombre: 'VICKY TAJIN', precio_venta: 26, tipo_producto: 'normal' }, { id: 'c', nombre: 'VICKY CHAMOY', precio_venta: 26, tipo_producto: 'normal' }];
          const de = new Date(Date.now() - 9e6), al = new Date(Date.now() + 9e6), pr = (id, pid, n, precio, g) => ({ id, producto_id: pid, cantidad: n, precio, nombre: 'SIX — X', inicio: de, fin: al, promo_grupo: g });
          S.porId = new Map(P.map(p => [p.id, p])); S.promos = [pr('p1', 'a', 6, 125), pr('p2', 'b', 2, 48.01, 'g'), pr('p3', 'c', 2, 48.01, 'g')]; S.estado = { tienda: 'X', tienda_id: 2, turno: { id: 't' }, configuracion: {} };
          S.deposito = { monto: 0 }; S.lineas = [['a', 14], ['b', 3], ['c', 2]].map(([id, q]) => ({ producto_id: id, nombre: S.porId.get(id).nombre, cantidad: q, precio: S.porId.get(id).precio_venta }));
          S.lineas.push(...[]); const tot = totalProductos(); window.encolar = () => true;
          const r = cobrarSinInternet('x', { total: tot, prod: tot, recibido: 1000, renglones: [] }); return { tot, r: r.renglones, guion: bytesTexto('a — b') }; }""")
        ok('promoción y sueltas en renglones aparte, y suman lo cobrado', [(x['nombre'], x['cantidad'], x['precio']) for x in v['r'][:2]] == [('MODELO ESPECIAL BOTE (promo 6 x $125.00)', 2, 125), ('MODELO ESPECIAL BOTE', 2, 24)]
           and abs(sum(x['importe'] for x in v['r']) - v['tot']) < .001 and all(abs(x['importe'] - x['cantidad'] * x['precio']) < .001 for x in v['r']), v)
        ok('el guion largo no sale como "?"', v['guion'] == [97, 32, 45, 32, 98], v['guion'])
        # los demás papeles no cambian
        await c.evaluate("imprimirSalida('RETIRO', [['Monto', '$3,000.00']], null)")
        ret = await c.evaluate("[document.getElementById('ticket').innerHTML.includes('tkc'), [...ticketEscPos(document.getElementById('ticket'), 48)].join(',').includes('27,51,')]")
        ok('el retiro conserva su formato', ret == [False, False], ret)
        await b.close()
    print('TODO BIEN' if not mal else f'{mal} MAL'); sys.exit(1 if mal else 0)
asyncio.run(main())
