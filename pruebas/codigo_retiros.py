"""Pruebas del código de barras en los tickets de retiro (versión 1.9.2 + paso 59 en Supabase, 6 dic 2026).

Usa la misma nube simulada de situaciones_dificiles.py. Revisa que:
  1  el retiro de seguridad, el voluntario y el de cierre salen con un código de 12 números
  2  la nube recibe EXACTAMENTE el mismo código que se imprimió (con internet, sin internet y con la respuesta perdida)
  3  con una nube SIN el paso 59 la caja sigue funcionando (manda el retiro sin código)
  4  el ticket impreso (driver de Windows) trae un código de barras que un lector SÍ lee, en papel de 80 y de 58 mm
  5  el ticket para la impresora de tickets (ESC/POS) trae el comando de código de barras con esos números

Uso:  python3 pruebas/codigo_retiros.py [caja/index.html]
"""
import asyncio, io, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
base = open(os.path.join(AQUI, 'situaciones_dificiles.py'), encoding='utf-8').read()
base = base[:base.rindex('asyncio.run(main())')]
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:]]
exec(compile(base, 'situaciones_dificiles.py', 'exec'))

# La nube recuerda el código que le llegó en cada retiro; "sin59" = nube vieja (no conoce p_codigo_retiro)
EXTRA_NUBE = r'''
window.CODIGOS = [];
const __nubeOriginal = window.__nube;
window.__nube = async (nombre, a) => {
  if (NUBE.sin59 && a && 'p_codigo_retiro' in a) { NUBE.llamadas.push({ nombre, rechazada: true });
    return { data: null, error: { message: 'Could not find the function public.' + nombre, code: 'PGRST202' } }; }
  const r = await __nubeOriginal(nombre, a);
  if (r && r.data && r.data.ok !== false && !r.data.repetida) {
    if (nombre === 'caja_subir' && (a.p_tipo === 'retiro' || a.p_tipo === 'corte')) CODIGOS.push({ tipo: a.p_tipo, codigo: (a.p_datos || {}).codigo_retiro || null });
    if (['retiro_seguridad', 'retiro_voluntario', 'hacer_corte'].includes(nombre)) CODIGOS.push({ tipo: nombre, codigo: a.p_codigo_retiro || null });
  }
  return r;
};
true;
'''
# imprimirSalida de prueba que guarda el código impreso
CAPTURA = r'''window.imprimirSalida = (titulo, datos, desglose, codigo) => SALIDAS.push({ titulo, codigo: codigo || null }); true;'''

CUERPO = r'''
const out = [], ok = (nombre, cond, info) => out.push({ nombre, ok: !!cond, info: cond ? '' : JSON.stringify(info) });
const doce = c => /^\d{12}$/.test(c || '');
const billetes = (p, den, n) => document.querySelectorAll('.' + p + '-den').forEach(i => { i.value = i.dataset.den === den ? String(n) : ''; i.dispatchEvent(new Event('input', { bubbles: true })); });
const ultima = () => SALIDAS[SALIDAS.length - 1] || {};

// 1. Retiro de seguridad con internet (va por caja_subir)
abrirRetiro(); billetes('rs', '500', 6); $('rsOk').click(); await esperar(500);
let s = ultima();
ok('1a seguridad: el ticket trae código de 12 números', doce(s.codigo), s);
ok('1b seguridad: la nube recibió el mismo código', CODIGOS.length === 1 && CODIGOS[0].codigo === s.codigo, { CODIGOS, s });
await limpiar();

// 2. Respuesta perdida: el mismo código en el ticket y en lo que sube después (un solo retiro)
CODIGOS.length = 0; NUBE.modo = 'perdida';
abrirRetiro(); billetes('rs', '500', 6); $('rsOk').click(); await esperar(600);
s = ultima(); NUBE.modo = 'ok'; RED.sin = false; await subirTodo(); await esperar(100);
ok('2 respuesta perdida: un retiro y con el código impreso', contar('retiro') === 2 && doce(s.codigo)
   && NUBE.registros.filter(x => x.tipo === 'retiro').length === 2 && Object.values(NUBE.ops).filter(o => o.codigo_retiro === s.codigo).length === 1, { s, ops: NUBE.ops });
await limpiar();

// 3. Sin internet: el código va en la cola y llega igual al subir
CODIGOS.length = 0; NUBE.modo = 'caida'; RED.sin = true;
abrirRetiro(); billetes('rs', '500', 6); $('rsOk').click(); await esperar(400);
s = ultima();
ok('3a sin internet: ticket con código', doce(s.codigo) && /SIN INTERNET/.test(s.titulo), s);
ok('3b sin internet: la cola guarda el mismo código', cola().some(o => o.datos && o.datos.codigo_retiro === s.codigo), cola());
NUBE.modo = 'ok'; RED.sin = false; await subirTodo(); await esperar(100);
ok('3c al regresar el internet la nube recibe ese código', CODIGOS.some(c => c.codigo === s.codigo), CODIGOS);
await limpiar();

// 4. Dos retiros seguidos tienen códigos distintos
const antes = SALIDAS.filter(x => x.codigo).map(x => x.codigo);
ok('4 cada retiro tiene su propio código', new Set(antes).size === antes.length, antes);

// 5. Retiro voluntario (con internet, autorizado con NIP)
CODIGOS.length = 0;
abrirRetiroVoluntario(); billetes('rv', '500', 2); escribir('rvaNip', '1234'); $('rvOk').click(); await esperar(500);
s = ultima();
ok('5a voluntario: ticket con código', doce(s.codigo) && s.titulo === 'RETIRO VOLUNTARIO', s);
ok('5b voluntario: la nube recibió el mismo código', CODIGOS.some(c => c.tipo === 'retiro_voluntario' && c.codigo === s.codigo), CODIGOS);
await limpiar();

// 6. Nube vieja (sin paso 59): el voluntario se guarda igual (sin código) y no truena
CODIGOS.length = 0; NUBE.sin59 = true; RED.sin59 = false;
abrirRetiroVoluntario(); billetes('rv', '500', 2); escribir('rvaNip', '1234'); $('rvOk').click(); await esperar(500);
ok('6 nube sin paso 59: el voluntario se guarda igual', CODIGOS.length === 1 && CODIGOS[0].codigo === null && RED.sin59 && !$('rvMsg'), { CODIGOS, v: textoVentana() });
NUBE.sin59 = false; RED.sin59 = false;
await limpiar();

// 7. Corte con retiro de cierre (con internet)
CODIGOS.length = 0; S.estado.turno = { id: 't7', retiro: null, empleado_id: 'e1', empleado: 'Cajero', abierto_en: new Date().toISOString() };
await abrirCorte(); billetes('co', '500', 6); await esperar(50); billetes('cr', '500', 1); escribir('coClip', '0'); $('coNip').value = '1234';
$('coOk').click(); await esperar(600);
const codCorte = (CODIGOS.find(c => c.tipo === 'hacer_corte') || {}).codigo;
if ($('coRet')) $('coRet').click();
s = ultima();
ok('7 corte: el retiro de cierre se imprime con el código que recibió la nube', doce(codCorte) && s.titulo === 'RETIRO DE CIERRE' && s.codigo === codCorte, { CODIGOS, s, v: textoVentana() });
await limpiar();

// 8. Corte sin internet: el código va en la cola
CODIGOS.length = 0; S.estado.turno = { id: 't8', retiro: null, empleado_id: 'e1', empleado: 'Cajero', abierto_en: new Date().toISOString() };
NUBE.modo = 'caida'; RED.sin = true; await guardarNipLocal('e1', '1234');
await abrirCorte(); billetes('co', '500', 6); await esperar(50); billetes('cr', '500', 1); escribir('coClip', '0'); $('coNip').value = '1234';
$('coOk').click(); await esperar(600);
if ($('coRet')) $('coRet').click();
s = ultima();
const enCola = cola().find(o => o.tipo === 'corte');
ok('8 corte sin internet: ticket y cola con el mismo código', doce(s.codigo) && /SIN INTERNET/.test(s.titulo) && enCola && enCola.datos.codigo_retiro === s.codigo, { s, enCola, v: textoVentana() });
NUBE.modo = 'ok'; RED.sin = false;
await limpiar();
return out;
'''

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx, pg = await nueva_pagina(b)
        await pg.evaluate(PREPARAR, True)
        await pg.evaluate(EXTRA_NUBE)
        await pg.evaluate(CAPTURA)
        await pg.evaluate("guardarNipLocal('e2', '1234')")
        print('--- Código en los tickets y en la nube', flush=True)
        anotar(await correr(pg, CUERPO))

        # Ticket de verdad (sin la función de prueba): se ve y se lee con un lector de códigos de barras
        print('--- Ticket impreso: ¿lo lee un lector?', flush=True)
        import zxingcpp
        from PIL import Image
        ctx2, pg2 = await nueva_pagina(b, await b.new_context(device_scale_factor=203 / 96))   # como la impresora: 203 puntos por pulgada
        await pg2.evaluate("window.print = () => {}; S.empresa = { nombre_comercial: 'Modelorama' }; S.tienda = {};"
                           "S.estado = { caja: 'Caja 1', tienda: 'San José' }; S.yo = { nombre: 'Cajero' };")
        await pg2.emulate_media(media='print')
        for papel in (80, 58):
            await pg2.evaluate(f"localStorage.setItem('caja-impresion', JSON.stringify({{ papel: {papel} }}))")
            cod = await pg2.evaluate("() => { const c = codigoRetiro(nuevoId()); imprimirSalida('RETIRO DE SEGURIDAD', [['Cantidad', dinero(3000)]], { '500': 6 }, c); return c; }")
            await pg2.wait_for_timeout(200)
            png = await pg2.locator('#ticket').screenshot()
            img = Image.open(io.BytesIO(png)).convert('L')
            leidos = [r.text for r in zxingcpp.read_barcodes(img)]
            img.save(f'/tmp/ticket_retiro_{papel}mm.png')
            anotar([{ 'nombre': f'T{papel} ticket de {papel} mm: el lector lee {cod}', 'ok': leidos == [cod], 'info': str(leidos) }])
            esc = await pg2.evaluate(f"() => Array.from(ticketEscPos($('ticket'), {48 if papel == 80 else 32}))")
            i = next((k for k in range(len(esc) - 3) if esc[k:k + 3] == [0x1D, 0x6B, 73]), -1)
            pares = esc[i + 6:i + 4 + esc[i + 3]] if i >= 0 else []
            anotar([{ 'nombre': f'E{papel} ESC/POS trae el código de barras {cod}', 'ok': i >= 0 and esc[i + 4:i + 6] == [0x7B, 0x43] and ''.join(f'{x:02d}' for x in pares) == cod,
                      'info': str(esc[i:i + 16] if i >= 0 else 'sin GS k') }])

        bien = sum(1 for r in RESULTADOS if r['ok'])
        print(f'\n{bien}/{len(RESULTADOS)} bien')
        errores = (pg.errores or []) + (pg2.errores or [])
        if errores: print('ERRORES JS:', errores[:5])
        await b.close()
        sys.exit(0 if bien == len(RESULTADOS) and not errores else 1)

asyncio.run(main())
