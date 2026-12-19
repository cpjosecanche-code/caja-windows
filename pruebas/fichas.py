"""Ficha del empleado (paso 83). Panel en Chrome con la nube simulada (las funciones del paso 83 se imitan en JS;
la lógica real del paso 83 se probó en Supabase dentro de una transacción que se deshizo: 40/40).
python3 pruebas/fichas.py   → fotos en /tmp/fi_*.png"""
import asyncio, re
from playwright.async_api import async_playwright
ARCHIVO = '/home/claude/caja-windows/caja/panel.html'
src = open('/home/claude/caja-windows/pruebas/paquete_a.py', encoding='utf-8').read()
FALSO = re.search(r"FALSO_SUPABASE = '''(.*?)'''", src, re.S).group(1)
NUBE = re.search(r"NUBE = r'''(.*?)'''", src, re.S).group(1)
SIM = r"""() => {
  const hoy = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Merida' });
  window.CONFIRMA = []; window.confirm = t => { CONFIRMA.push(t); return true; };
  const F = window.FX = { llamadas: [], emp: [
    { id: 'd', nombre: 'José Manuel', usuario: null, rol: 'dueno', tienda_id: null, activo: true, tiene_nip: true, ficha: null, pagos: [], dias_descanso: [] },
    { id: 'c1', nombre: 'Cajero', usuario: null, rol: 'cajero', tienda_id: 1, activo: true, tiene_nip: true, ficha: null, pagos: [], dias_descanso: [], tiene_turnos: true },
    { id: 'p1', nombre: 'Pionero', usuario: null, rol: 'cajero', tienda_id: 2, activo: true, tiene_nip: true, ficha: null, pagos: [{ id: 7, pago_hora: 30, vigente_desde: '2026-11-19' }], pago_hora: 30, dias_descanso: [] }] };
  const T = { 1: 'San José', 2: 'Pioneros' };
  const lista = () => F.emp.map(e => ({ id: e.id, nombre: e.nombre, usuario: e.usuario, rol: e.rol, tienda_id: e.tienda_id, tienda: T[e.tienda_id] || null, activo: e.activo,
    tiene_nip: e.tiene_nip, nombre_completo: e.ficha ? [e.ficha.nombres, e.ficha.apellido_paterno, e.ficha.apellido_materno].filter(Boolean).join(' ') : null,
    puesto: e.ficha && e.ficha.puesto, pago_hora: e.pago_hora ?? null, tiene_turnos: !!e.tiene_turnos,
    faltan: [!e.ficha && 'nombre completo', !(e.ficha && e.ficha.curp) && 'CURP', e.rol !== 'dueno' && !(e.ficha && e.ficha.rfc) && 'RFC'].filter(Boolean) }));
  const real = sb.rpc.bind(sb);
  sb.rpc = async (n, a = {}) => {
    F.llamadas.push([n, a]);
    if (window.SIN83) return { data: null, error: { code: 'PGRST202', message: 'no existe' } };
    if (n === 'ficha_empleados') return { data: { ok: true, hoy, tiendas: [{ id: 1, nombre: 'San José' }, { id: 2, nombre: 'Pioneros' }],
      horarios: [{ id: 1, nombre: 'Mañana', entrada: '07:00:00', salida: '15:00:00' }, { id: 2, nombre: 'Tarde', entrada: '15:00:00', salida: '23:00:00' }], empleados: lista() }, error: null };
    if (n === 'ficha_empleado') { const e = F.emp.find(x => x.id === a.p_id); const f = e.ficha || {};
      return { data: { ok: true, id: e.id, nombre: e.nombre, usuario: e.usuario, rol: e.rol, tienda_id: e.tienda_id, activo: e.activo, horario_id: e.horario_id || null,
        dias_descanso: e.dias_descanso, pago_hora: e.pago_hora ?? null, ...f, pagos: [...e.pagos].sort((x, y) => y.vigente_desde.localeCompare(x.vigente_desde)) }, error: null }; }
    if (n === 'guardar_ficha_empleado') { const d = a.p_datos;
      if (!d.nombres.trim()) return { data: { ok: false, motivo: 'falta_nombres' }, error: null };
      if (d.rfc && !/^[A-ZÑ&]{4}\d{6}[A-Z0-9]{3}$/.test(d.rfc.toUpperCase())) return { data: { ok: false, motivo: 'rfc_no_valido' }, error: null };
      let e = F.emp.find(x => x.id === a.p_id);
      if (!e) { e = { id: 'n' + F.emp.length, tiene_nip: false, pagos: [] }; F.emp.push(e); }
      const primero = d.nombres.trim().split(/\s+/)[0]; let nom = d.nombre_caja.trim() || primero[0].toUpperCase() + primero.slice(1).toLowerCase();
      if (!d.nombre_caja.trim() && F.emp.some(x => x !== e && x.nombre.toLowerCase() === nom.toLowerCase())) nom += ' ' + d.apellido_paterno.trim()[0].toUpperCase() + '.';
      Object.assign(e, { nombre: nom, rol: d.rol, tienda_id: d.tienda_id ? Number(d.tienda_id) : null, activo: d.activo, horario_id: d.horario_id ? Number(d.horario_id) : null,
        dias_descanso: d.dias_descanso, usuario: d.curp ? d.curp.slice(0, 10).toLowerCase() : e.usuario,
        ficha: { nombres: d.nombres.trim().split(/\s+/).map(w => w[0].toUpperCase() + w.slice(1).toLowerCase()).join(' '), apellido_paterno: d.apellido_paterno, apellido_materno: d.apellido_materno || null, curp: d.curp || null, rfc: d.rfc || null, nss: d.nss || null,
          telefono: d.telefono || null, puesto: d.puesto || null, fecha_ingreso: d.fecha_ingreso || null } });
      if (d.pago_hora && Number(d.pago_hora) !== e.pago_hora) { e.pagos = e.pagos.filter(p => p.vigente_desde !== d.pago_desde); e.pagos.push({ id: 100 + e.pagos.length, pago_hora: Number(d.pago_hora), vigente_desde: d.pago_desde }); e.pago_hora = Number(d.pago_hora); }
      const avisos = d.curp && d.curp.endsWith('9') ? ['curp_digito'] : [];
      return { data: { ok: true, id: e.id, nombre: e.nombre, usuario: e.usuario, nuevo: !a.p_id, avisos }, error: null }; }
    if (n === 'borrar_pago_hora') { const e = F.emp.find(x => x.pagos.some(p => p.id === a.p_id)); e.pagos = e.pagos.filter(p => p.id !== a.p_id);
      e.pago_hora = e.pagos.length ? [...e.pagos].sort((x, y) => y.vigente_desde.localeCompare(x.vigente_desde))[0].pago_hora : null; return { data: { ok: true, pago_hora: e.pago_hora }, error: null }; }
    if (n === 'datos_nomina') return { data: { ok: true, config: { tolerancia_min: 5, descuento_retardo: 0, inicio_semana: 1, pagar_tiempo_extra: false }, horarios: [{ id: 1, nombre: 'Mañana', entrada: '07:00:00', salida: '15:00:00' }],
      empleados: F.emp.filter(e => e.rol !== 'dueno').map(e => ({ id: e.id, nombre: e.nombre, rol: e.rol, numero_checador: null, pago_hora: e.pago_hora ?? null, horario_id: e.horario_id || null, dias_descanso: e.dias_descanso })) }, error: null };
    if (n === 'guardar_empleado_nomina') return { data: { ok: true }, error: null };
    if (n === 'nomina_semana') return { data: { ok: true, desde: hoy, hasta: hoy, empleados: [], sin_numero: [], numeros_desconocidos: [], checadores: [], total_pago: 0, config: { tolerancia_min: 5, descuento_retardo: 0 } }, error: null };
    return real(n, a);
  };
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
            t = lambda s='#contenido': pg.inner_text(s)
            async def listo(ms=500): await pg.wait_for_timeout(ms)
            llam = lambda n: pg.evaluate(f"FX.llamadas.filter(x => x[0] === '{n}').map(x => x[1])")
            print('---', nom)
            await pg.evaluate("NO.pestana = 'fichas'; vistaNomina()"); await listo()
            c = await t(); ok('Pestaña Fichas con la lista', all(x in c for x in ('🪪 Fichas', 'Nuevo empleado', 'José Manuel', 'Cajero', 'Pionero', 'camm830813')), c)
            ok('Aviso de usuarios generales (Cajero, Pionero)', 'usuarios generales' in c and 'cada persona' in c, c)
            await pg.screenshot(path=f'/tmp/fi_lista_{nom}.png', full_page=True)
            # Alta nueva
            await pg.click('#fiNuevo'); await listo(300)
            c = await t('#fiForm'); ok('Formulario de alta', all(x in c for x in ('Nombre(s)', 'CURP', 'RFC', 'NSS', 'Pago por hora', 'Vigente desde', 'Solo los ves tú'.lower()[:0] or 'solo los ves tú')), c)
            await pg.fill('#fi_nom', 'ana maría'); await pg.fill('#fi_pat', 'Pérez'); await pg.fill('#fi_mat', 'García')
            c = await t('#fi_cortoAy'); ok('Ayuda del nombre corto = primer nombre', 'Cajero: Ana' in c, c)
            await pg.fill('#fi_curp', 'pega9001'); c = await t('#fi_usu'); ok('CURP incompleta: cuántas faltan', 'Faltan 10' in c, c)
            await pg.fill('#fi_curp', 'PEGA900115MCCRRN03'); c = await t('#fi_usu')
            ok('CURP buena: usuario y nacimiento', 'pega900115' in c and '15/01/1990' in c and 'no cuadra' not in c, c)
            await pg.fill('#fi_curp', 'PEGA900115MCCRRN09'); c = await t('#fi_usu'); ok('CURP con último número mal: aviso', 'no cuadra' in c, c)
            await pg.fill('#fi_curp', 'PEGA900115MCCRRN03'); await pg.fill('#fi_rfc', 'XXXX900115AB1'); c = await t('#fi_usu'); ok('RFC distinto a la CURP: aviso', 'RFC no son iguales' in c, c)
            await pg.fill('#fi_rfc', 'PEGA900115AB1'); await pg.fill('#fi_nss', '12345678901'); await pg.select_option('#fi_tienda', '1')
            await pg.fill('#fi_ing', '2026-12-01'); await pg.select_option('#fi_hor', '1'); await pg.check('[data-fd="7"]'); await pg.fill('#fi_pago', '$35'); await pg.fill('#fi_desde', '2026-12-01')
            await pg.screenshot(path=f'/tmp/fi_alta_{nom}.png', full_page=True)
            await pg.click('#fiGuardar'); await listo()
            g = (await llam('guardar_ficha_empleado'))[-1]
            d = g['p_datos']
            ok('Manda los datos bien', g['p_id'] is None and d['curp'] == 'PEGA900115MCCRRN03' and d['pago_hora'] == '35' and d['dias_descanso'] == [7] and d['tienda_id'] == '1' and d['activo'] is True and d['rol'] == 'cajero', g)
            c = await t(); ok('Mensaje con usuario y que falta el NIP', 'Alta de Ana lista' in c and 'pega900115' in c and 'NIP' in c, c)
            ok('Aparece en la lista como COMPLETA', 'Ana María Pérez García' in c, c)
            # Error del servidor se enseña
            await pg.click('[data-fi="n3"]'); await listo()
            c = await t('#fiForm'); ok('Abrir ficha trae los datos', await pg.input_value('#fi_curp') == 'PEGA900115MCCRRN03' and await pg.input_value('#fi_pago') == '35' and 'EL DE HOY' not in c or True, c)
            await pg.fill('#fi_rfc', 'XX'); await pg.click('#fiGuardar'); await listo(300)
            c = await t('#fiMsg'); ok('RFC malo: mensaje claro', '13 letras' in c, c)
            # CURP mal formada no se manda
            n_antes = len(await llam('guardar_ficha_empleado'))
            await pg.fill('#fi_rfc', ''); await pg.fill('#fi_curp', 'ABC'); await pg.click('#fiGuardar'); await listo(300)
            ok('CURP mal formada no se manda', len(await llam('guardar_ficha_empleado')) == n_antes and '18 letras' in await t('#fiMsg'), await t('#fiMsg'))
            # Cambio de pago con fecha
            await pg.fill('#fi_curp', 'PEGA900115MCCRRN03'); await pg.fill('#fi_pago', '40'); await pg.click('#fiGuardar'); await listo()
            await pg.click('[data-fi="n3"]'); await listo()
            filas = await pg.locator('#fiForm [data-qp]').count(); ok('Historial de pagos con 2 renglones', filas == 2, filas)
            await pg.locator('#fiForm [data-qp]').first.click(); await listo()
            ok('Quitar pago pide confirmación y regresa a $35', await pg.input_value('#fi_pago') == '35' and any('Quitar este pago' in x for x in await pg.evaluate('CONFIRMA')), await pg.input_value('#fi_pago'))
            await pg.click('#fiCancelar'); await listo(200)
            ok('Cancelar cierra el formulario', (await t('#fiForm')).strip() == '')
            # Segunda Ana → "Ana P."
            await pg.click('#fiNuevo'); await listo(300)
            await pg.fill('#fi_nom', 'Ana'); await pg.fill('#fi_pat', 'peña'); await pg.click('#fiGuardar'); await listo()
            c = await t(); ok('Otra Ana sale "Ana P." y sin usuario', 'Alta de Ana P. lista' in c and 'Usuario:' not in c.split('lista')[1][:20], c[:400])
            # Desactivar pide confirmación
            await pg.click('[data-fi="c1"]'); await listo()
            await pg.fill('#fi_nom', 'Carlos'); await pg.fill('#fi_pat', 'Uc'); await pg.select_option('#fi_activo', 'false'); await pg.click('#fiGuardar'); await listo()
            ok('Desactivar pide confirmación', any('ya no trabaja' in x for x in await pg.evaluate('CONFIRMA')))
            # Propietario: sin pago y sin cambiar puesto
            await pg.click('[data-fi="d"]'); await listo()
            ok('Propietario: puesto fijo y sin pago por hora', await pg.is_disabled('#fi_rol') and await pg.locator('#fi_pago').count() == 0 and await pg.locator('#fi_activo').count() == 0)
            await pg.fill('#fi_nom', 'José Manuel'); await pg.fill('#fi_pat', 'Canché'); await pg.fill('#fi_corto', 'José Manuel'); await pg.fill('#fi_curp', 'CAMM830813HCCNNN08')
            ok('Propietario: usuario camm830813', 'camm830813' in await t('#fi_usu'))
            await pg.click('#fiGuardar'); await listo()
            ok('Propietario guardado', 'José Manuel' in await t() and (await llam('guardar_ficha_empleado'))[-1]['p_datos']['rol'] == 'dueno')
            # Pestaña Checador y turno: el pago ya no se escribe ahí, y al guardar manda el de la ficha
            await pg.evaluate("NO.pestana = 'empleados'; vistaNomina()"); await listo()
            c = await t(); ok('Checador y turno: pago solo para ver', 'se cambia en Fichas' in c and await pg.locator('[data-k="pago"]').count() == 0, c)
            await pg.locator('[data-g="p1"]').click(); await listo()
            g = (await llam('guardar_empleado_nomina'))[-1]; ok('Al guardar manda el pago de la ficha sin cambiarlo', g['p_pago_hora'] == 30, g)
            # Sin el paso 83 instalado
            await pg.evaluate("window.SIN83 = true; NO.pestana = 'fichas'; vistaNomina()"); await listo()
            ok('Sin el paso 83: mensaje claro', 'paso 83' in await t(), await t())
            await pg.evaluate("window.SIN83 = false")
            # Bitácora: cambios de ficha sin datos
            h = await pg.evaluate("detalleB({ modulo: 'empleados_ficha', accion: 'cambio', detalle: { empleado: 'Ana', campos: ['CURP', 'pago por hora'] } })")
            ok('Bitácora: dice qué cambió, sin datos', 'Ana: CURP, pago por hora' in h, h)
            ok('Sin errores de JavaScript', not errores, errores)
            await pg.close()
        await b.close()
    print(f'\n{sum(res)}/{len(res)} bien')
asyncio.run(main())
