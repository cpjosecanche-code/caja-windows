# Conteo: la lista enseña lo ya contado, lo último arriba (29 dic). Nube simulada.
import os, re
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cerrar_conteo.py')).read().split('async def main')[0]
exec(src)
IDS = "[...document.querySelectorAll('#cpFilas tr[data-p]')].map(t => t.dataset.p)"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for nom, w, h in (('celular', 412, 800), ('pc', 1280, 800)):
            pg = await abrir(b, w, h)
            await pg.evaluate("""() => { N.rs.forEach(x => { x.contado = null; x.capturado_en = null; x.piezas_por_caja = 12; });
              const t = (i, m, c) => { N.rs[i].contado = c; N.rs[i].capturado_en = '2026-12-28T22:' + m + ':00.123456-06:00'; };
              t(5, '32', 51); t(2, '40', 24); t(9, '35', 7); CP.lista = 'contados'; }""")
            await pg.evaluate("abrirConteo('c')"); await pg.wait_for_timeout(300)
            pid = await pg.evaluate("N.rs.map(x => x.producto_id)"); cod = await pg.evaluate("N.rs.map(x => x.codigo)")
            ok(f'{nom}: abre solo con lo contado, lo último arriba', await pg.evaluate(IDS) == [pid[2], pid[9], pid[5]], await pg.evaluate(IDS))
            async def contar(i, cajas, sumar=True):
                await pg.fill('#cpScan', cod[i]); await pg.keyboard.press('Enter'); await pg.wait_for_selector('#ccCajas')
                if not sumar: await pg.uncheck('#ccSumar')
                await pg.fill('#ccCajas', str(cajas)); await pg.click('#ccOk'); await pg.wait_for_timeout(900)
            await contar(12, 2)
            ok(f'{nom}: el nuevo sale hasta arriba', (await pg.evaluate(IDS))[0] == pid[12])
            await contar(5, 1)
            ok(f'{nom}: sumar a uno contado (51 + 12) y sube', (await pg.evaluate(IDS))[0] == pid[5] and await pg.evaluate("N.rs[5].contado") == 63)
            await contar(5, 4, False)
            ok(f'{nom}: sin la palomita reemplaza', await pg.evaluate("N.rs[5].contado") == 48)
            ok(f'{nom}: no se repite ninguno', len(await pg.evaluate(IDS)) == 4)
            await pg.screenshot(path=f'/tmp/lista_{nom}.png')
            await pg.fill(f'tr[data-p={pid[9]}] [data-k=piezas]', '9'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(800)
            ok(f'{nom}: corregir en el renglón', await pg.evaluate("N.rs[9].contado") == 9)
            await pg.click(f'tr[data-p={pid[9]}] [data-borrar]'); await pg.wait_for_timeout(800)
            ok(f'{nom}: la X lo quita de la lista', pid[9] not in await pg.evaluate(IDS) and await pg.evaluate("N.rs[9].contado") is None)
            await pg.click('[data-lista=faltan]'); f = await pg.evaluate(IDS)
            ok(f'{nom}: Faltan', len(f) == len(pid) - 3 and pid[5] not in f)
            await contar(20, 1); f = await pg.evaluate(IDS)
            ok(f'{nom}: en Faltan, lo contado desaparece', pid[20] not in f)
            await pg.click('[data-lista=todos]'); ok(f'{nom}: Todos', len(await pg.evaluate(IDS)) == len(pid))
            await pg.click('[data-lista=contados]'); await pg.click('[data-modo=pieza]')
            for _ in range(2):
                await pg.fill('#cpScan', cod[2]); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(800)
            ok(f'{nom}: pieza por pieza suma y sube', await pg.evaluate("N.rs[2].contado") == 26 and (await pg.evaluate(IDS))[0] == pid[2])
            await pg.click('#cpRevisar'); await pg.wait_for_selector('#reVolver'); await pg.click('#reVolver'); await pg.wait_for_timeout(200)
            ok(f'{nom}: Seguir contando conserva el orden', (await pg.evaluate(IDS))[0] == pid[2] and len(await pg.evaluate(IDS)) == 4, await pg.evaluate(IDS))
            await pg.evaluate("() => { N.rs.forEach(x => x.contado = null); CP.modo = 'cantidad'; }"); await pg.evaluate("abrirConteo('c')"); await pg.wait_for_timeout(200)
            ok(f'{nom}: conteo vacío explica qué hacer', 'Todavía no has contado nada' in await pg.inner_text('#cpFilas'))
            ok(f'{nom}: sin errores', not pg.errores, pg.errores); await pg.close()
        await b.close()
    print(f'{sum(R)}/{len(R)}'); sys.exit(0 if all(R) else 1)
asyncio.run(main())
