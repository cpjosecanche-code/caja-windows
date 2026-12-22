"""22 dic: usuarios y permisos en un solo apartado. Nube simulada (no toca la real).
Uso: python3 pruebas/usuarios_permisos.py   (fotos en /tmp/up_*.png)"""
import asyncio, os, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from panel_ordenado import FALSO, NUBE, ARCHIVO
DATOS = r'''() => { const P = [['ajustar_inventario','Cerrar conteos de inventario (ajusta las existencias)',0],['clientes','Dar de alta y editar clientes de mayoreo',1],['corte_x_linea','Ver desde el panel el Corte X en línea de las cajas abiertas',1],['empresa','Datos de la empresa, sucursales, departamentos y cajas',0],['inventarios','Ver existencias y capturar conteos de inventario',1],['productos','Dar de alta y editar productos y kits (los cambios de precio y costo esperan la aprobación del propietario)',1],['promociones','Dar de alta, cambiar la fecha de fin y desactivar promociones',1],['proveedores','Dar de alta, editar y unir proveedores; asignar los pagos de "Otro proveedor"',1],['punto_venta','Cobrar desde el panel en cualquier caja, sin NIP',0],['recepcion','Recibir mercancía de proveedores (en el panel)',1],['traspasos','Registrar traspasos de mercancía entre sucursales',1],['usuarios','Ver usuarios, permisos por puesto y la bitácora (cambiarlos: solo el propietario)',0],['ventas','Ver ventas: productos vendidos, cortes de caja, entradas y salidas de dinero y reimprimir tickets',0],['aut_cancelacion','Caja: autorizar cancelaciones de ventas con su NIP',1],['aut_corte_x','Caja: ver el Corte X con su NIP',1],['aut_entrada','Caja: autorizar entradas de efectivo con su NIP',1],['aut_fondo_menor','Caja: autorizar abrir con menos fondo del que dejó el turno anterior',1],['aut_gasto','Caja: autorizar gastos con su NIP',1],['aut_mayoreo','Caja: autorizar ventas de mayoreo con su NIP',1],['aut_pago_proveedor','Caja: autorizar pagos a proveedores con su NIP (arriba del límite, solo el propietario)',1],['aut_retiro','Caja: autorizar retiros voluntarios con su NIP',1]];
const u = (id, nombre, rol, tienda_id) => ({ id, nombre, rol, tienda_id, tienda: [null,'San José','Pioneros'][tienda_id||0], activo: true, tiene_nip: true, bloqueado: false, correo: rol === 'cajero' ? null : id + '@ejemplo.com' });
window.D = { ok: true, es_dueno: true, tiendas: [{id:1,nombre:'San José'},{id:2,nombre:'Pioneros'}], usuarios: [u('d','José Manuel','dueno'),u('j','Joel','encargado'),u('a','Alan','cajero',2),u('n','Danilo','cajero',2),u('l','Luis','cajero',1)], permisos: P.map(([clave,descripcion,e]) => ({clave,descripcion,encargado:!!e,cajero:false})) };
window.G = []; window.FALLA = null; window.CONF = []; window.SI = true; window.confirm = t => { CONF.push(t); return SI; };
const antes = rpc; rpc = async (n, a = {}) => { if (n === 'adm_usuarios') return structuredClone(D); if (!/^guardar_/.test(n)) return antes(n, a); G.push([n, a]);
  if (FALLA === n) return { ok: false, motivo: 'error_red' }; if (n === 'guardar_permiso_puesto') D.permisos.find(p => p.clave === a.p_permiso)[a.p_rol] = a.p_dar;
  if (n === 'guardar_usuario' && !a.p_id) D.usuarios.push(u('x', a.p_nombre, a.p_rol, a.p_tienda)); return { ok: true }; }; }'''
PRUEBAS = r'''async () => { const res = [], ok = (n, c, i = '') => res.push([n, !!c, String(i).slice(0, 300)]), esp = () => new Promise(r => setTimeout(r, 80)), qa = s => [...document.querySelectorAll(s)], ed = id => document.querySelector(`[data-ed="${id}"]`).click(), pm = k => document.querySelector(`#ufPerm [data-perm="${k}"]`), nper = () => G.filter(g => g[0] === 'guardar_permiso_puesto');
const it = MENU.flatMap(g => g.items); ok('Menú: un solo apartado', it.filter(i => /usuario|permiso/i.test(i.nombre)).length === 1 && !it.some(i => i.id === 'permisos'));
await ir('usuarios'); await esp(); ed('j');
ok('Encargado: marcados igual que en la nube', qa('#ufPerm [data-perm]').length === 21 && qa('#ufPerm [data-perm]').every(c => c.checked === D.permisos.find(p => p.clave === c.dataset.perm).encargado));
$('ufGuardar').click(); await esp(); ok('Guardar sin tocar permisos no los cambia ni pregunta', nper().length === 0 && CONF.length === 0 && G.length === 1);
ed('j'); pm('ventas').click(); pm('traspasos').click(); SI = false; $('ufGuardar').click(); await esp(); ok('Si dice que no, no guarda nada', G.length === 1 && CONF[0].includes('TODOS') && CONF[0].includes('Ya NO podrán: Registrar traspasos'), CONF[0]);
SI = true; $('ufGuardar').click(); await esp(); ok('Guarda solo los dos cambios', nper().length === 2 && D.permisos.find(p => p.clave === 'ventas').encargado && !D.permisos.find(p => p.clave === 'traspasos').encargado && $('usMsg').innerText.includes('Guardado'), $('usMsg').innerText);
ed('a'); ok('Cajero: nada marcado y no puede autorizar en caja', qa('#ufPerm [data-perm]').length === 13 && !qa('#ufPerm :checked').length);
$('uf_rol').value = 'encargado'; $('uf_rol').onchange(); ok('Al cambiar el puesto cambia la lista', pm('ventas').checked && qa('#ufPerm [data-perm]').length === 21);
ed('d'); ok('Propietario: siempre puede todo', !qa('#ufPerm input').length && $('ufPerm').innerText.includes('siempre'));
G.length = 0; $('usNuevo').click(); $('uf_nombre').value = 'Nuevo'; pm('clientes').click(); $('ufGuardar').click(); await esp(); ok('Nuevo usuario: crea y luego permiso', G.map(g => g[0]).join() === 'guardar_usuario,guardar_permiso_puesto' && G[1][1].p_rol === 'cajero');
FALLA = 'guardar_permiso_puesto'; ed('j'); pm('empresa').click(); $('ufGuardar').click(); await esp(); ok('Si falla un permiso lo dice', $('usMsg').innerText.includes('no cambiaron') && !D.permisos.find(p => p.clave === 'empresa').encargado, $('usMsg').innerText);
FALLA = 'guardar_usuario'; G.length = 0; ed('j'); pm('empresa').click(); $('ufGuardar').click(); await esp(); ok('Si falla el usuario no toca permisos y deja reintentar', G.length === 1 && !$('ufGuardar').disabled); FALLA = null;
D.es_dueno = false; await ir('usuarios'); await esp(); ed('j'); ok('Quien no es propietario solo ve', !$('ufGuardar') && qa('#usForm input, #usForm select').every(e => e.disabled) && !$('usNuevo')); D.es_dueno = true;
return res; }'''
async def main():
    mal = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome')
        for nom, w, h in (('pc', 1280, 900), ('cel', 390, 844)):
            pg = await b.new_page(viewport={'width': w, 'height': h}); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.add_init_script(FALSO); await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            await pg.goto('file://' + ARCHIVO); await pg.wait_for_timeout(300); errs.clear()
            await pg.evaluate(NUBE); await pg.evaluate(DATOS); await pg.evaluate("entrarAlPanel(true)"); await pg.wait_for_timeout(300); errs.clear()
            await pg.evaluate("ir('usuarios')"); await pg.wait_for_timeout(200)
            await pg.evaluate("document.querySelector('[data-ed=j]').click()"); await pg.wait_for_timeout(200)
            await pg.screenshot(path=f'/tmp/up_{nom}.png', full_page=(nom == 'pc'))
            for n, c, i in await pg.evaluate(PRUEBAS):
                mal += not c; print('✔' if c else '✘', nom, n, '' if c else i)
            mal += len(errs); print(nom, 'errores:', errs, 'se sale a lo ancho:', await pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        await b.close()
    print('FALLAS:', mal); sys.exit(bool(mal))
if __name__ == '__main__': asyncio.run(main())
