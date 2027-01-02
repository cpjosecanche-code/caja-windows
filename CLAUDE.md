# Caja Modelorama — programa de Windows

Programa de Windows (Electron) de la caja de los Modeloramas San José (Tenabo) y Pioneros (Hecelchakán).
El dueño, José Manuel, no sabe programar: explícale todo en español sencillo y paso a paso.

## Cómo está hecho
- Desde la 1.7.0 la carpeta `caja/` ES el sitio de Netlify (caja-modelorama-sanjose): index.html, panel.html, revision.html,
  promociones.html, sw.js, manifiestos, íconos, _redirects y netlify.toml. Netlify está ligado a este repositorio
  (Base directory `caja`) y publica solo cuando cambia algo en `caja/`. Ya no se arrastran archivos a Netlify ni se usa
  Escritorio\caja como original: los cambios a la caja o al panel se hacen AQUÍ.
- `pagina-web/` (9 dic) es la página pública de las tiendas (Netlify: modelorama-jogua.netlify.app, Base directory `pagina-web`).
  Solo lee `web_publica` de Supabase. Los cambios se preparan en ramas `web-*`; el dueño abre el pull request desde
  github.com/cpjosecanche-code/caja-windows/compare/main...RAMA (desde aquí no se pueden abrir) y revisa la vista previa
  deploy-preview-N--modelorama-jogua.netlify.app; con su "publícala" se une a `main`. Branch deploys NO están prendidos.
  Cada publicación gasta créditos de Netlify (plan gratis de 1,000): juntar cambios. Tipografía en variables CSS:
  --f-texto Montserrat, --f-cifra Oswald, --f-deco Lobster (archivos propios en fuentes/, la CSP solo permite font-src 'self').
  Portada con foto de fondo img/hero-modelorama-fondo-{desktop,movil}.{webp,jpg}. Ubicaciones (UBICACION) y Facebook
  (FACEBOOK) de cada tienda están fijos en index.html; WhatsApp es un solo botón flotante (#waFlot). `promos/` tiene las 50 fotos de promociones (nombre = slug del título de la
  promoción, lista IMAGENES en index.html); si falta una, la tarjeta usa la foto del producto o la "M".
- `scripts/preparar-caja.js` arma `app/caja/` (no se sube a git): pone supabase-js y la letra Inter dentro
  del programa y agrega `src/app-puente.js` (cambia `window.print()` por impresión directa).
- `src/main.js`: ventana, servidor interno `app://caja` (ahí vive el localStorage de la caja: NO cambiar
  esa dirección o se pierden la cola sin internet, las huellas de NIP y la configuración de impresión),
  impresión silenciosa, arranque automático, actualizaciones (electron-updater + GitHub Releases).
- `src/base-local.js` (etapa 2a): base SQLite `%APPDATA%\Caja Modelorama\caja.db` (node:sqlite, el SQLite que trae
  Electron; better-sqlite3 no se pudo compilar en GitHub Actions). `app-puente.js` cambia `Storage.prototype` para que las claves `caja-*`, `espera-*` y `sb-*` de
  localStorage se guarden y lean de la base (y localStorage queda de copia; si la base falla, la caja sigue como antes).
  La primera vez pasa a la base lo que había en localStorage; si localStorage se borra, lo recupera de la base.
  Tabla `operaciones`: registro permanente de lo hecho sin internet (pendiente / subida / rechazada, folio real).
  Copia diaria en `respaldos\caja-AAAA-MM-DD.db` (14 días). Ctrl+Shift+U muestra el resumen.
  Pruebas: `node scripts/probar-base.js` (en `npm run revisar` y, en Windows, dentro de Electron antes de publicar).
- Versión 1.7.0: un solo programa con Caja y Panel. Al abrir sale `inicio.html` (src/inicio.html → app/caja) para elegir
  (teclas C / P). El panel abre en su ventana (`ventanaPanel`, sin preload, sin app-puente) en `app://caja/panel.html`;
  revision.html en la misma ventana; ventanas de imprimir del panel permitidas; "Punto de venta" del propietario
  (index.html?dueno) se abre en el navegador (Netlify), para no tener dos cajas sobre la misma base local.
  Al cerrar el panel se cierra su sesión (`modelorama-panel`) en esa computadora; al abrir el programa también se borra
  por si quedó. Sin caja abierta, al cerrar el panel regresa a la pantalla de inicio. Se instala la actualización en reposo
  si solo está la pantalla de inicio. Ramas `prueba-*`: Actions arma el .exe de prueba en Artifacts sin publicarlo.
- Versión 1.15.1: otro clic en el icono del escritorio (second-instance) siempre muestra `inicio.html`, aunque la caja o el panel
  estén abiertos (`&caja=1` / `&panel=1` en la dirección: "Ya está abierta"). Elegir lo que ya está abierto regresa a su ventana;
  Esc cierra la bienvenida. Prueba: `xvfb-run -a node pruebas/segundo_clic.js`.
- Versión 1.16.0 (21 dic, PUBLICADA el 21 dic en la noche para las dos tiendas por decisión del propietario, sin la prueba previa en su computadora; trae la 1.15.1; sin cambios en `caja/` ni en Supabase): AVISOS DE FALLAS A SENTRY
  (organización modeloramas-tenabo, proyecto caja-windows; correo al propietario si sale una falla nueva o regresa una resuelta).
  Decisiones del propietario: sin datos de clientes ni empleados, **NUNCA afecta el cobro** y dice de qué tienda viene. Por eso NO se usa el paquete
  `@sentry/electron` (junta datos solo y registra su propio protocolo, que choca con `app://caja`): `src/avisos.js` arma el aviso a mano.
  Lo único que sale es lo de `armar()`; todo texto pasa por `textoSeguro()` (lista de mensajes conocidos; lo demás "(texto omitido)"). Si se agrega
  un campo o un mensaje, agregar su trampa en `scripts/probar-avisos.js`. `falla(parte, error)` en main.js; la pantalla avisa con `cajaApp.falla`
  (ipcRenderer.send, sin esperar) desde app-puente.js (errores, promesas y `avisarErrorSistema`). Partes: pantalla, programa, cierre, base, impresion,
  actualizacion, nube. No avisa falta de internet, ni la cámara, ni errores de la pantalla del panel. Límites: misma falla 1 cada 10 min, 20 por hora;
  sin internet guarda 30 en `avisos-fallas\` por 7 días. La tienda va en la huella: la misma falla en cada tienda es un aviso aparte.
  Los renglones de la pila de index.html son los de `app/caja/index.html` (después de preparar-caja), no los de `caja/index.html`.
  Instalador de prueba: `canal: 'prueba'` (lo pone el workflow) → dice PRUEBA y Ctrl+Shift+F provoca fallas. Ctrl+Shift+U enseña el estado.
  Apagar: config.json `"avisosFallas": false`, o desactivar la llave en Sentry (todas las cajas).
  Pruebas: `scripts/probar-avisos.js` 28/28, `xvfb-run -a node pruebas/avisos_fallas.js` (48 cobros con Sentry bien, caído, mudo y sin conexión).
- Versión 1.17.0 (PUBLICADA el 22 dic 2026 en la mañana, con las cajas cerradas, por decisión del propietario; sin cambios en Supabase): IMAGEN NUEVA DE LA CAJA. Solo apariencia: una capa de estilos aparte
  `<style id="imagenNueva" media="screen">` al final del head de caja/index.html (azul marino del panel, tarjetas blancas, amarillo solo en el renglón elegido,
  verde en Cobrar). Decisión del propietario: los botones llevan BORDE fino y se iluminan al pasar el puntero (los cajeros usan ratón); mismo acomodo y mismas
  teclas. `media="screen"` = los tickets impresos no cambian (comprobado punto por punto). Iconos de línea: `<symbol id="i-…">` al inicio del body;
  en las ventanas `ponerIconos()` (dentro de `abrirModal`) cambia el dibujito inicial de títulos y botones según `ICONOS`. Modo obscuro: botón `#btnTema`,
  `html.oscuro`, localStorage `tema-caja` (por computadora). En ventanas nuevas usar variables (`--tarjeta`, `--texto`, `--suave`, `--ambar`…), nunca colores fijos.
  Corregido: el aviso rojo "Sin internet" cortaba la franja de Total y Cobrar (el body ahora reparte el alto). Al publicarla SÍ cambia `caja/` (gasta Netlify).
  Pruebas: `pruebas/imagen_nueva.py index_anterior.html` 17/17 y todas las de la caja.
- Configuración por computadora: `%APPDATA%\Caja Modelorama\config.json` (`impresora`, `urlPanel`, `arranqueAutomatico`).

## Sacar una versión nueva
1. Subir `version` en `package.json` (1.0.0 → 1.0.1).
2. Commit y push a `main` (no hace falta etiqueta: desde aquí no se pueden subir etiquetas).
3. GitHub Actions (`.github/workflows/instalador.yml`) ve que esa versión no tiene Release,
   arma el .exe y lo publica en Releases (crea la etiqueta vX.Y.Z).
   Las cajas lo descargan solas y lo instalan al cerrar el programa o cuando están 10 min sin usar
   en la pantalla "¿Quién eres?".

## Plan (claude/plan_app_windows.md en el Proyecto)
- Etapa 1 (esta): caja instalable + impresión silenciosa + arranque automático + actualizaciones.
- Etapa 2a (versión 1.1.0): base local SQLite.
- Etapa 2b (versión 1.1.1 + paso 48 en Supabase): la venta sin internet manda en cada renglón `precio_caja` y `promo_caja`
  ({id, cantidad, precio}); `cobrar()` sin internet usa `lineas_caja()` con esos precios (si faltan o vienen mal, cobra como antes).
- Etapa 3a (versión 1.2.0 + paso 49 en Supabase): sin internet también mayoreo, gastos, entradas de efectivo, saldo a proveedor
  y compra de envase. El NIP de quien autoriza se revisa con la huella local (se guarda cada vez que esa persona autoriza
  bien con internet, además de al entrar). En la cola va `autoriza` + `nip_autoriza: 'LOCAL'` (nunca el NIP); `caja_subir`
  acepta los tipos `gasto`, `entrada`, `saldo_proveedor`, `compra_envase` (solo sin internet) y respeta la revisión local
  (`caja.nip_local`), pero sigue revisando el permiso de quien autoriza, el efectivo y la caja fuerte.
- Etapa 3b (versión 1.3.0 + paso 50 en Supabase): sin internet también pago a proveedor y recibir mercancía (pedido o reposición).
  El pago lleva en la cola `renglones` (`producto_id` o, si el producto no estaba registrado, `nuevo: {codigo, nombre, sabritas}`),
  `ieps`, `monto_caja`, `monto_caja_fuerte`, `total_caja`; la caja revisa que más del límite lo autorice solo el propietario.
  `caja_subir` da de alta los `nuevo` como pendientes (o usa el producto si ya existe ese código) y, si el pago se rechaza, no deja
  esos productos. La recepción va con `tipo_recepcion`, `ticket` y `renglones` {producto_id, piezas, rotos}; recibe su folio al subir.
  La lista de proveedores se guarda en `caja-proveedores` para usarla sin internet.
- También en la 1.3.0 (30 nov): si la nube ya no reconoce la sesión de la caja (401 / 42501 / JWT), la caja trabaja como sin internet
  (`RED.sinSesion`) y el aviso rojo trae "Volver a entrar" (solo con el correo de ESA caja, guardado en `caja-correo`). Todos los
  `signOut` son `{ scope: 'local' }`: salir o cambiar de caja en una computadora ya no saca a las demás. No deja cambiar de caja con
  operaciones sin subir.
- Etapa 3c (versión 1.4.0 + paso 51 en Supabase): sin internet también cancelar/devolver productos de una venta del turno,
  devolver el depósito de envase y el Corte X. Con internet la caja guarda en `caja-si-datos` una foto del turno
  (`caja_datos_sin_internet()`: cifras del Corte X, ventas del turno con sus renglones y depósitos pendientes de la tienda), cada 3 min
  y 3 s después de cada operación que mueve el turno. Todo lo que pasa por la cola se anota en `caja-hechas` (últimas 500, con
  `subida_en`); sin internet se usa la foto + lo anotado que la foto no tiene (`hechasSinFoto`). La venta sin internet lleva además
  `deposito_caja` y `productos_caja`. Cancelación: ventas de la foto, completa o parcial por `renglon_id`; ventas hechas sin internet
  (folio SI-…), solo completa con `venta_id_local` (la nube la busca en `operaciones_caja`). La caja calcula lo que se devuelve igual que
  `cancelar_venta` (`cuentaCancelacion`) y lo manda en `devolver_efectivo`/`devolver_tarjeta`. Depósito: por folio (lista de la foto) o
  `venta_id_local`; la nube revisa el vencimiento con la hora de la caja. Corte X: se encola `corte_x` (solo registra la autorización).
  Pruebas en Chrome con la nube simulada: 31/31.
- Versión 1.4.1: Ctrl+Shift+I (herramientas de desarrollo) ya no abre directo: pide el correo y la contraseña del PROPIETARIO
  (se revisan en Supabase con `es_dueno()`, necesita internet, la sesión se cierra enseguida). Si las herramientas se abren por otro
  camino sin esa clave, se cierran solas. Es para que un cajero no vea lo que guarda la caja (p. ej. el "debe haber" de `caja-si-datos`).
- Al subir ventas hechas sin internet, el servidor pone el folio (folios por sucursal, paso 47).
- Versión 1.5.0: en el botón 🖨 Impresora de la caja (sección que agrega `app-puente.js`, sin tocar caja/index.html) se ve la lista
  de impresoras de Windows con su estado, se prueba una impresora directo (`impresora-prueba`: hoja sencilla en ventana escondida)
  y se deja predefinida (`impresora-guardar` → `config.json`). "Guardar" e "Imprimir prueba" de la caja también la guardan.
  Si la impresora guardada ya no existe (al actualizar el driver Windows la reinstala con otro nombre), imprime en la
  predeterminada de Windows y avisa. Avisa si en Windows está elegido el modo "Directo por USB".
- Versión 1.5.1: con la Xprinter XP-80 (Tenabo/Pioneros) `webContents.print` silencioso se quedaba esperando para siempre
  (Windows sí imprimía desde Configuración). Ahora: (1) la impresión con driver se corta a los 25 s para no trabar la fila;
  (2) opción "Directo a la impresora de tickets" (`config.json` → `forma: 'directo'`): `app-puente.js` manda junto con
  `window.print()` el ticket en ESC/POS (`ticketEscPos` de la caja, 48/32 columnas) y `main.js` lo pasa como RAW a la fila de
  Windows con winspool desde PowerShell (`imprimir-crudo.ps1` en %TEMP%\caja-modelorama). Corta papel y abre el cajón.
  Por omisión sigue "Con el driver de Windows".
- Versión 1.6.0 (1 dic, solo caja/index.html; la impresión NO se tocó): aviso de venta repetida (mismos productos y total
  que la venta anterior en menos de 60 s → pregunta "¿Es otra venta?"; "Es la misma" borra la de pantalla y reimprime el último
  ticket), "¿Quién eres?" con lista desplegable + NIP (sin las ligas Promociones y Administrar NIP: están en el Panel),
  renglones de promoción/kit se ven como paquetes en Ventas y al cancelar, y en el Corte X se puede escribir lo que marca la Clip
  para compararlo. En Supabase va con el paso 52 (avisos en la revisión nocturna y aviso de fondo de más).
- Versión 1.7.1 (3 dic, solo caja/index.html): arreglo del cobro doble (San José folios 826 y 827, 2 dic). Mientras la nube
  contestaba, Esc cerraba la ventana de cobro y, como Esc también cobra, se abría un cobro NUEVO con otro id. Ahora `S.cobrando`
  impide cerrar la ventana (Esc/Regresar) y abrir otro cobro mientras se cobra (botón "Cobrando… espera", seguro de 20 s), y
  `S.cobroPend` {id, firma} reutiliza el mismo id si se vuelve a cobrar la MISMA venta sin haber sabido la respuesta
  (`caja_subir` no repite un id_local). Probado en Chrome con la nube simulada: 1.7.0 = 2 ventas, 1.7.1 = 1 venta.
- Versión 1.8.0 (3 dic, caja/index.html + caja/panel.html + paso 53 en Supabase): la venta se guarda PRIMERO en la computadora
  (como Akasia) cuando la caja tiene prendido `cajas.venta_local` (interruptor por caja en Panel → Empresa → Cajas; apagado =
  como la 1.7.1). Cada caja lleva su propio folio (decisión del propietario, opción B): `cajas.numero` (1, 2… dentro de la tienda),
  `ventas.caja_num`, `contadores_folio_caja`; la caja 1 de cada tienda sigue con sus folios de siempre (número solo) y una caja 2
  se ve "2-0001" (`fmtFolio`). La caja guarda `caja-folio` {caja_id, numero, venta_local, ultimo} con `caja_folio()` (al leer el
  catálogo: al entrar, cada 3 min, Alt+S; el contador nunca baja). Venta local (no mayoreo: el mayoreo sigue revisando el NIP en la
  nube) = `cobrarSinInternet(..., local)` con folio de la caja + `folio_caja` y `modo: 'local'` en la cola, ticket al instante y
  `subirPendientes()` enseguida. La nube usa ese folio si está libre (si no, el siguiente y `folio_cambiado`; la caja lo anota en
  `caja-folios`) y no marca `sin_conexion` si sube en < 5 min. El retiro de seguridad: la nube lo contesta al subir (`r.retiro`) →
  `S.retiroLocal`; si está bloqueada, el siguiente cobro abre el retiro. El aviso amarillo no sale por ventas locales de < 1 min.
  Sin saber su número de caja (nunca tuvo internet) usa el folio provisional SI- como antes. Pruebas en Chrome con la nube
  simulada: 22/22 (+ cobro doble 1.7.1 y el interruptor del panel).
  PENDIENTE antes de usar una segunda caja física: mostrar "2-…" en las vistas que leen folios de la nube (Ventas de la caja,
  reimpresión, reportes) y buscar/devolver depósito por "2-15" (`devolver_deposito`, `caja_subir_3c`, `rep_ventas`).
- Versión 1.8.1 (3 dic, paso 54 en Supabase): Pago a proveedor, Saldo a proveedor y Recibir mercancía ELIGEN el proveedor de una lista
  (`selectorProveedor` / `proveedorElegido`); la última opción es "Otro proveedor" y se escribe el nombre. La nube (`resolver_proveedor`)
  ya no crea proveedores: nombre de la lista → ese; si no está → "OTRO PROVEEDOR" con `proveedor_escrito` y aviso en el panel para asignarlo.
  `caja-proveedores` guarda la lista sin "Otro". En el panel: Productos → Proveedores y Empresa → Máximos de efectivo.
  También en la 1.8.1 (4 dic): arreglo de la subida trabada (San José, 4 dic 19:27: 25 operaciones sin subir CON internet). La foto del turno
  (`caja_datos_sin_internet` en `refrescarDatosSI`) no tenía tiempo límite; un parpadeo del internet la dejó colgada y `subirPendientes`
  la esperaba para siempre. Ahora: la foto se corta a los 12 s (`RPC_ESPERA`), la subida la espera máximo 15 s (`esperarMax`) y si una
  subida lleva más de 45 s sin avanzar (`subiendoAvance`) se empieza otra (la nube no repite id_local). Pruebas: `pruebas/subida_trabada.py` 8/8.
- Versión 1.9.0 (5 dic, caja/index.html + panel.html + revision.html + paso 56 en Supabase): REINICIO del sistema (decisión del
  propietario: borrar todos los movimientos, conservar catálogo/precios/empleados/clientes/proveedores, existencias y caja fuerte en 0,
  respetar depósitos de envase vigentes y el fondo de cada caja). Folios de venta "C1-0001" (`fmtFolio`: C + número de caja + 4 cifras;
  caja_num 0 = venta de antes del reinicio que quedó por su depósito, se ve con su número solo). `verFolio` para mostrar lo que viene de la
  nube, `folioNum` para lo que escribe el cajero ("C1-0015", "15"…). `actualizarFolioCaja` llama `caja_folio(p_info)` con
  {version: VERSION_CAJA, pendientes, reinicio} (si la nube no tiene el paso 56, usa `caja_folio()`); si la nube trae `reinicio` mayor que el
  guardado y NO hay nada en la cola, pone el contador en el de la nube y borra caja-hechas, caja-folios y caja-si-datos. Se revisa también en
  "¿Quién eres?" cada 3 min y antes de abrir turno. La nube (asignar_folio_venta) no respeta un folio de la caja mayor que su contador + 500.
  Panel/revisión: `fFolio` / `folioDe`. Pruebas: `pruebas/reinicio.py` 19/19, `venta_local.py` 22/22, `subida_trabada.py` 8/8.
- Versión 1.9.1 (rama prueba-1.9.1, 5 dic; NO publicada todavía: va después del reinicio, con el paso 58a en Supabase):
  (1) Entrada de efectivo, gasto, saldo a proveedor y compra de envase CON internet también van por `caja_subir` con un número fijo
  por ventana (`subirConNumero`; si la nube no tiene el 58a usa la función de antes). Si la respuesta se pierde, lo que se guarda
  sin internet lleva ese MISMO número (`operacionSinInternet(..., id)`) y la nube no lo repite. Antes quedaba doble.
  (2) Retiro de seguridad: el botón se bloquea mientras guarda (doble clic imprimía 2 tickets).
  (3) Error del sistema (la nube contesta con error, no es falta de internet): motivo `error_sistema`, mensaje claro y
  `avisar_error_caja` (paso 58a: tabla `errores_caja` + aviso al celular del propietario, máx. 1 cada 10 min por operación).
  El panel también dice "Error del sistema en …" en vez de "revisa el internet".
  Pruebas: `pruebas/situaciones_dificiles.py` 54/54 (con la 1.9.0: 45/52), reinicio 19/19, venta_local 22/22, subida_trabada 8/8.
- Versión 1.9.2 (7 dic, solo caja/panel.html + pasos 62 y 63 en Supabase): Productos → "Hectolitros Grupo Modelo" (`vistaHectos`,
  `rep_hectos_modelo`): cajas y hectos de lo recibido con proveedor GRUPO MODELO, solo recepciones tipo 'compra' (piezas + rotos);
  no cuentan reposiciones, traspasos ni otros proveedores. Tablas `presentaciones_modelo` (litros por caja) y `producto_presentacion_modelo`;
  campo "Presentación Modelo" en el Catálogo y en el alta rápida de Recepción (`PM`, `guardarPresModelo` → `guardar_presentacion_modelo`).
- Versión 1.10.0 (9 dic, caja/index.html + caja/panel.html + paso 64 en Supabase): forma de pago **🎁 Premio Modelo** (tecla P) para el
  cupón QR de la dinámica de puntos de Grupo Modelo (decisiones del propietario: cupón OBLIGATORIO y que no se repita; solo productos
  con la casilla `productos.canje_modelo`; nunca mayoreo; si el cliente compra algo más va en OTRO ticket; el depósito de envase sí se
  cobra en efectivo). La caja manda `cupon_premio` (mayúsculas, sin espacios) en `caja_subir`; la nube lo pasa a `cobrar` con
  `caja.cupon_premio`: `ventas.pago_premio` = productos, `pago_efectivo` = depósito, `forma_pago` 'premio', índice único del cupón en
  ventas no canceladas. Antes de cobrar la caja revisa el cupón en lo suyo (`cuponUsadoAqui`: caja-hechas y la foto) y en la nube
  (`cupon_premio_usado`, máx. 4 s; sin internet se sigue). En el cupón las letras se escriben (no cambian la forma de pago).
  Cancelar: lo del premio no se devuelve en dinero (`cancelaciones.monto_premio`, `devolver_premio`; si se cancela completa el cupón
  queda libre). Cambiar pago también a/desde premio (`p_cupon`). Corte X y corte: los premios van aparte (`cuenta.premio`,
  `cobros_premio`, `tarjeta_mi_turno().premio/cupones`): no cuentan en el efectivo ni en la Clip. Panel: casilla "Se puede dar con
  Premio Modelo" en Catálogo y Kits (`guardar_canje_modelo`; arrancó marcada en las 70 cervezas con presentación Modelo y 8 kits),
  ticket, reportes, cortes y Corte X. Pruebas: `pruebas/premio_modelo.py` 31/31 (+ venta_local 22/22, situaciones_dificiles 54/54,
  subida_trabada 8/8, reinicio 19/19).
- Recoger retiros (10 dic, solo caja/panel.html + paso 65 en Supabase; sin versión nueva del programa: se usa en el celular, en el panel web):
  Propietario → "Recoger retiros" (`vistaRecoger`, `soloDueno` en el MENÚ: `veo(i)` = permiso + solo propietario). Escanea el código de
  12 números de cada sobre con la cámara (`abrirCamara` continuo) o escrito/lector + Enter → `recoger_retiro(codigo, tienda, cuando)`.
  Sin internet: revisa contra la lista guardada (`recoger-datos`) y guarda en `recoger-cola`; se sube sola (`subirColaRecoger`, al volver
  el internet y cada 20 s). "Quitar" (`quitar_recogido`) mientras la recolección esté abierta; "Terminar" (`cerrar_recoleccion`) dice cuántos
  sobres, cuánto y cuáles faltaron. Historial 30 días (`recolecciones_historial`). Inicio: aviso de sobres con más de `dias_aviso` (3) días.
  Nube: tabla `recolecciones`, `retiros.recogido_en/recogido_por/recoleccion_id`, salida 'recoleccion' en `caja_fuerte_movimientos`
  (saldo de caja fuerte = lo que falta por recoger); aviso al celular diario 10 am (`aviso_retiros`, pg_cron). Arranque: todo lo de
  antes del 10 dic quedó como recogido. Pruebas: `pruebas/recoger_retiros.py` 22/22.
- Versión 1.10.1 (10 dic; es la rama prueba-1.9.2 del 6 dic, que no se había publicado; va con el paso 59 en Supabase): CÓDIGO DE BARRAS en los tickets de retiro de seguridad,
  voluntario y de cierre (con y sin internet), para que el propietario los escanee con el celular al recogerlos de la caja fuerte.
  `codigoRetiro(id)`: 12 números sacados del id del retiro (el mismo al reintentar). Ticket: SVG Code 128 juego C (`svgCodigo`, barra de
  0.5 mm en 80 mm y 0.375 mm en 58 mm); ESC/POS: `bytesCodigo` (GS k 73, la impresora lo dibuja). Se manda como `codigo_retiro` en
  p_datos (caja_subir) o `p_codigo_retiro` (retiro_seguridad, retiro_voluntario, hacer_corte; `rpcConCodigo`: si la nube no tiene el
  paso 59 lo manda sin código, `RED.sin59`). Pruebas: `pruebas/codigo_retiros.py` 16/16 (incluye leer el ticket con un lector).
- Versión 1.11.0 (12 dic, rama prueba-fotos-camara; NO publicada todavía, va con el paso 67 en Supabase): FOTO DE LA CÁMARA de la caja
  (DVR Dahua DH-XVR1B08-I en las dos tiendas, cámara 1). Decisiones del propietario: foto al abrir turno, cancelar venta (completa),
  devolución de productos (cancelación parcial), Premio Modelo, retiro voluntario, retiro de seguridad, mayoreo y cerrar turno; NO al
  quitar un artículo antes de cobrar; las fotos se borran a los 10 días; **el DVR NUNCA debe afectar el cobro**.
  Caja: `fotoCaja(tipo, ref, turno)` solo hace `cajaApp.dvrFoto(meta)` (ipcRenderer.send, sin esperar; con try/catch) DESPUÉS de que
  la operación salió bien. `subirFotosCaja` (cada 45 s, una por una, solo si la cola de la caja está vacía y hay internet) sube a Storage
  `fotos-caja/{tienda}/{AAAA-MM-DD}/{nombre}.jpg`, llama `registrar_foto_caja` y borra la foto de la computadora; sin el paso 67 deja de
  intentar (`fotosSinPaso`). `limpiarFotosNube` (1 vez al día) borra de Storage las de su tienda con más de 10 días (Supabase no deja borrar
  archivos desde SQL; la regla solo le deja ver/borrar las viejas). Programa: `src/dvr.js` (`CamaraDvr`): snapshot.cgi con Digest/Basic,
  máximo 5 s, una foto a la vez (máx. 5 en fila), achicada a 960 px (nativeImage), en `%APPDATA%\Caja Modelorama\fotos-camara\`
  (.jpg + .json), borra lo de más de 10 días. Ctrl+Shift+C: IP, puerto, cámara, usuario y contraseña del DVR (cifrada con safeStorage en
  config.json → `camara`); "Probar foto" la enseña; Guardar/Quitar piden correo y contraseña del PROPIETARIO. Ctrl+Shift+U muestra el
  estado de la cámara. Panel: Propietario → "Fotos de la caja" (`vistaFotosCaja`, `fotos_caja_lista`, URLs firmadas 1 h, descargar) y
  botón "Ver cámaras en vivo (DMSS)" (intent de Android `com.mm.android.DMSS`). Pruebas: `pruebas/fotos_camara.py` 18/18,
  `scripts/probar-dvr.js` 14/14 (DVR simulado con Digest; también el que rechaza el 1er intento, como Pioneros), venta_local 22/22, premio_modelo 31/31, situaciones_dificiles 47/47 (--rapido),
  subida_trabada 8/8, reinicio 19/19, codigo_retiros 16/16, recoger_retiros 22/22.
  DVRs reales (12 dic): Pioneros = 192.168.1.207, puerto web 80 (37777 es el de DMSS), cámara de la caja = **3**; usuario `caja`
  (grupo user, En directo + Buscar solo cámara 3, Sistema solo CONTROL MANUAL). snapshot.cgi con `caja` funciona; Chrome pide la
  contraseña 2 veces (el DVR rechaza el primer intento con nonce nuevo): `tomarFoto` reintenta hasta 2 veces. San José: pendiente.
- Sobrantes y faltantes (12 dic, solo caja/panel.html + paso 68 en Supabase; sin versión nueva del programa): Propietario → "Sobrantes y
  faltantes" (`vistaSobrantes`, `rep_sobrantes_faltantes(desde, hasta, tienda)`, solo `es_dueno()`, sin los cortes del reinicio). Por cajero:
  cortes, cuadró, sobró (veces, total, mayor), faltó (veces, total); aviso si sobra en ≥ la mitad de sus cortes (y ≥ 3). Detalle de cada
  corte con diferencia de efectivo y de tarjeta y la nota. Motivo: el propietario descubrió a un cajero que cobraba sin registrar la venta.
- Paquete A (14 dic, solo caja/panel.html + pasos 69, 70 y 71 en Supabase; sin versión nueva del programa):
  (17) Recoger retiros: "🖨 Reimprimir" por sobre (por recoger, ya escaneados e historial) → `reimprimir_retiro(codigo)` (bitácora
  `retiro_reimpreso`) y ventana de 80 mm con el mismo formato que `imprimirSalida` de la caja + recuadro REIMPRESIÓN y código de barras
  (`htmlTicketRetiro`, `svgCodigoRetiro`; en la PC se elige la impresora de tickets, en el celular "Guardar como PDF"; sin internet usa lo
  guardado). "✋ Marcar recogido" sin escanear: confirma con el monto del sistema y llama `recoger_retiro(..., p_manual: true)`
  (`retiros.recogido_manual`, bitácora `retiro_marcado_a_mano`); sin internet va a `recoger-cola` con `manual: true`.
  (20) Comisión de tarjeta: tabla `comision_tarjeta` (porcentaje, mas_iva, vigente_desde; inicial 1.9% + IVA = 2.204% desde siempre),
  `tasa_comision(dia)`, `comision_config` / `guardar_comision` / `borrar_comision` (solo propietario), tarjeta en Empresa → Datos de la empresa
  (`pintarComision`). `rep_estadisticas` agrega `comision`, `utilidad_neta` (solo para el propietario; null para los demás) y
  `dinero.comision_tarjeta`; Estadísticas muestra "Utilidad (sin comisión)" y el renglón "Comisión tarjeta".
  (19) Inicio del propietario con gráficas (`cargarTablero` / `pintarTablero`, `tablero_inicio(tienda, semana, anio, top)`): tarjetas de hoy
  (comparadas con el mismo día de la semana pasada a la misma hora), por recoger, ventas por hora, semana por tienda, mes día por día, año
  mes por mes y más vendidos (mes actual / mes pasado / semanal). Ganancia = venta − costo − comisión. Filtro guardado en `tablero-filtro`.
  Falta (no entró): aplicar el estilo nuevo a todo el panel y el menú reagrupado de la maqueta. Pruebas: `pruebas/paquete_a.py` 32/32,
  `recoger_retiros.py` 22/22.
- Versión 1.12.0 (15 dic, rama prueba-1.12.0; NO publicada todavía, va con el paso 72 en Supabase y se prueba primero en Pioneros): PAQUETE B.
  (18) Fondo por denominación = conteo − retiro de cierre, CALCULADO (no se guarda ni se tocó `hacer_corte`): `desgloseFondo` en la caja,
  `_desglose_fondo` / `_fondo_dejado` en la nube; null si el retiro lleva billetes que no están en el conteo. El corte valida eso antes de
  cerrar (`sacaDeMas`); si con lo contado es imposible juntar el retiro exacto (`sePuedeJuntar`) avisa una vez y a la segunda deja cerrar
  (nunca se traba el corte). Ticket: total contado, FONDO QUE SE QUEDA y retiro (`desglosesCorte`; `imprimirSalida` acepta una lista de
  desgloses). El desglose del fondo SOLO va en el papel del corte: al abrir, el conteo es a ciegas y la caja NUNCA muestra lo que dejó el
  turno anterior (decisión del propietario, 15 dic). Cómo contó quien abre se guarda en `turnos.desglose_apertura`
  (`abrir_turno(p_desglose)` y `caja_subir` 'abrir') y lo ve el propietario en el panel.
  (15) `avisar_fondo_mayor` avisa al propietario de más Y de menos; si en total sobra, la caja no le dice nada al cajero.
  (10) Corte X: botón "Ver ventas y cambiar pago" cuando la Clip no cuadra (lo demás ya estaba desde la 1.6.0). (4) ya estaba (paso 45).
  Panel → Cortes de caja: aviso de fondo distinto, billetes que no coincidieron y fondo que se quedó. Pruebas: `pruebas/paquete_b.py` 28/28.
- Versión 1.13.0 (15 dic, rama prueba-1.13.0, sale de prueba-1.12.0 y trae TODO lo suyo; NO publicada; va con el paso 73 en Supabase): PAQUETE C.
  (5) La lista de Ventas y la ventana Cancelar dicen piezas ("6 pzas (1 paq. de 6)"); el inventario ya regresaba bien las 6 (no era error de cuentas).
  (6) Devolver PARTE de una promoción o kit: el cuadro "Quitar" es en PIEZAS (`paqueteAbrible`); se abren `ceil(piezas/ppu)` paquetes y lo que se
  queda el cliente entra como renglón nuevo a precio individual de hoy (`venta_renglones.por_cancelacion`). `ventas` no cambia;
  `cancelaciones.monto` = lo devuelto de verdad; NEGATIVO = diferencia cobrada al cliente, siempre en efectivo (suma a la caja). La caja manda
  {renglon_id, piezas, precio, nuevo_id} solo si se abre un paquete; si es completo manda `cantidad` como siempre. Antes de confirmar enseña
  "Dar cambio" / "Cobrar diferencia" (`cuentaCancelacion`, con y sin internet). Si llevó sueltas del mismo producto, primero se quitan esas
  (`sueltas_primero`). Mayoreo, kits de varios productos y Premio Modelo: solo paquetes completos. Reimprimir = solo el ticket original.
  Pruebas: `pruebas/paquete_c.py` 28/28.
- Versión 1.14.0 (15 dic, rama prueba-1.14.0, sale de prueba-1.13.0 y trae TODO lo suyo; NO publicada; va con el paso 75, ya instalado): PAQUETE D.
  (14) `caja-red-ini` / `caja-red`: de cuándo a cuándo no hubo internet (`anotarRed` en `marcarRed`, mínimo 1 min); va en `caja_folio(p_info.cortes_red)`
  y se borra solo si la nube contesta `red: true`. La señal sale cada 3 min aunque haya venta o ventana abierta (`ultimaSenal`).
  Nube: `caja_sin_red` (origen 'caja' o 'senal' = la nube dejó de saber de la caja con turno abierto), `caja_red_estado`, `vigilar_cajas()` cada 5 min
  (aviso a los `configuracion.minutos_aviso_sin_internet`, 30; una vez por corte, y otro al regresar). Panel: "Cajas sin internet" (`rep_sin_internet`).
  (12) Trigger `avisar_cancelaciones`: avisa cuando un cajero PASA de `limite_cancelaciones_dia` en el MISMO TURNO (el nombre de la columna quedó, ya es por
  turno). Panel: "Cancelaciones por cajero" (`rep_cancelaciones`, solo propietario).
  (11) `_bajo_costo()` (productos, kits y promociones con precio <= costo), `vigilar_bajo_costo()` cada 10 min avisa solo lo nuevo (`bajo_costo_visto`).
  Panel: "Precios al costo o abajo" + aviso en Inicio.
  Clip a ciegas: con `corte_a_ciegas` el total del sistema sale hasta presionar Comparar (o al primer "Hacer corte"); si luego cambia el número, lo que
  escribió primero queda en `cortes.clip_primera` (`guardar_clip_primera`) y se ve en Sobrantes y faltantes.
  Correos de las cajas: `caja-correos` {caja_id: correo} en la computadora; en una computadora nueva se escribe. El paso 76 (quitar el correo de
  `cajas_para_entrar`) se instala SOLO cuando las dos cajas tengan la 1.14.0. Pruebas: `pruebas/paquete_d.py` 30/30.
- Conteo de inventario (15 dic, solo caja/panel.html, va junto con la 1.12.0 para publicar una sola vez): "Revisar y cerrar" arriba en la captura
  (`#cpBarra`) y "Cerrar y ajustar el inventario" arriba de la tabla en la revisión; "Cancelar este conteo" se queda abajo a propósito. Revisar espera
  lo que se está guardando (`enCurso`), vuelve a leer `ver_conteo` y no pasa si una cantidad no se guardó. Pruebas: `pruebas/cerrar_conteo.py` 16/16.
- Créditos y adelantos (17 dic, solo caja/panel.html + paso 77 en Supabase, ya instalado; sin versión nueva del programa):
  Propietario → "Créditos y adelantos" (`vistaCreditos`, `creditos_panel()`, solo `es_dueno()`). `cuentas_pagar` (tipo 'credito' o 'contado' = pedido que se
  paga al llegar; `vence` = día del pago), `pagos_proveedor` (efectivo / transferencia / deposito; lo no usado es ADELANTO a favor de esa tienda con ese
  proveedor) y `pagos_proveedor_uso`. Cuenta de la entrega = lo que vence ese día − adelantos (cubren primero lo que vence antes, `_vencimientos()`).
  `pagar_cuentas` usa adelantos + lo que se paga; `p_id` lo manda el panel para que el doble clic no duplique. Fotos en el almacén privado `comprobantes`.
  Tarjeta `#tbCred` en el Inicio (`pintarCreditoInicio`). Aviso al celular 7:00 am (`avisar_creditos`, pg_cron): 3 días, 1 día, hoy y vencidos.
  No mueve caja, cortes ni inventario. Pruebas: `pruebas/creditos.py` 52/52 (usa un Postgres local 't' con el paso 77).
  PDF de BEES (paso 78, ya instalado): "📄 Subir PDF de BEES" (`formBees`, `renglonesPdf`, `leerBees`, `revisarBees`). SIN IA: reglas fijas sobre el texto del
  PDF; si las cajas, las facturas, lo pagado o efectivo + transferencia no cuadran con los totales del documento, no deja guardar. Lector pdf.js 4.10.38 en
  `caja/pdfjs/` (en el programa de Windows usa jsDelivr). `guardar_entrega_bees` guarda todo o nada: créditos nuevos (la orden que ya existe no se repite),
  contado pagado (sustituye al pedido estimado de ese día), créditos anteriores (se eligen; lo no capturado queda como ya pagado) y pagos (primero los
  adelantos, hasta lo que el documento trae por transferencia). El mismo documento no entra dos veces (`clave` = órdenes); `quitar_entrega_bees` deshace
  todo. NO mete la mercancía al inventario. Pruebas: `pruebas/bees.py documento.pdf carpeta/pdfjs-dist` 48/48 (el PDF real no se sube al repositorio).
- Fotos de productos (10 dic, solo caja/panel.html; sin versión nueva ni SQL): en el alta/edición de productos y kits (`htmlFoto`/`activarFoto`)
  hay "📷 Tomar foto" (input con `capture="environment"`, solo en pantallas táctiles: `esCelular()`) y "🖼️ De la galería". Casilla
  "Quitar el fondo" (marcada): `fotoSinFondo` usa @imgly/background-removal 1.7.0 desde jsDelivr (modelo `isnet_quint8`, en el navegador;
  la primera vez descarga ~40 MB de staticimgly.com), centra el producto en un cuadro blanco de 480 px y deja elegir "Usar sin fondo" o
  "Dejar la original". Si falla (sin internet, no encuentra el producto) sube la original. La subida de fotos en grupo no cambió.
  Licencia de la librería: AGPL-3.0 (uso interno del propietario, sin modificarla).
- Versión 1.14.1 (18 dic, solo caja/index.html): TOPE DE PAGO. San José C1-1577 (18 dic 13:25): se escaneó una lata con el cursor en "Efectivo";
  la venta local imprimió "Efectivo $7,500,810,024,560" y la nube la rechazó (`ventas.recibido` es numeric(10,2): numeric field overflow), así que
  el folio quedó sin venta (al final la venta se canceló). Ahora `cbOk` rechaza efectivo (si no es tarjeta) o tarjeta (combinado) mayor a
  `LIMITE_PAGO` (100,000) o negativo ANTES de imprimir o guardar, con aviso "¿Se escaneó un código de barras…?". Pruebas: `pruebas/efectivo_absurdo.py`
  7/7 (con la 1.14.0 falla), venta_local 22/22, premio_modelo 31/31, subida_trabada 8/8.
  OJO en Supabase (hecho por ChatGPT el 18 dic, migración `guard_cobrar_cash_amount`): la función original se RENOMBRÓ a
  `cobrar_sin_validacion_20261218` y `cobrar(...)` ahora es una envoltura que rechaza `p_recibido` fuera de 0–100,000 y llama a la original.
  Un paso futuro que parche el texto de `cobrar(uuid,jsonb,uuid,numeric,numeric,uuid,text)` (como `_p64_cambiar`) debe parchar
  `cobrar_sin_validacion_20261218` (o regresar el tope adentro de la original y borrar la envoltura).
  También (`allow_cancelled_cash_operations`): `operaciones_caja.estado` acepta 'cancelada'; la operación de la C1-1577 quedó así.
- Versión 1.15.0 (19 dic, rama prueba-1.15.0; NO publicada; sin cambios en Supabase): ETAPA 4 del plan de corrección (claude/plan_1_15_0.md).
  (1) `encolar()` regresa null si NO se pudo guardar (antes: alert y seguía): no se imprime ni se da por hecha; venta → `motivo: 'no_guardado'`
  (el carrito se queda, se regresa el folio de la caja o el SI-, y el reintento usa el MISMO id), retiro, cancelación (`idCancela`), Corte X,
  `operacionSinInternet` (gastos, entradas, pagos, recepciones, envase), abrir y corte (`S.idCorteSI`) avisan `MENSAJES.no_guardado`.
  `encolar` no repite un id que ya está en la cola. app-puente.js: si fallan la base Y localStorage, lanza el error y ya NO borra lo que tenía
  en memoria (antes leía la copia vieja de localStorage y podía perder operaciones en la siguiente escritura).
  (2) Operaciones atoradas: el paso 75 ya avisa al celular (pendientes > `minutos_aviso_sin_internet` con señal). La caja ahora pinta
  `#avisoRed.atorada` (rojo) si la más vieja de la cola lleva ≥ 30 min con internet (`masViejaMin`, `MIN_ATORADA`; se repinta cada minuto) y
  manda `mas_vieja_min` en `caja_folio(p_info)` (queda en `cajas.info_caja`).
  (3) `respaldarHoy` REHACE la copia del día cada hora (VACUUM INTO .tmp + rename) y 5 s después de `dvr-foto` con tipo 'cerrar_turno'
  (`respaldoPronto` en main.js; la caja lo manda con y sin internet). 14 copias. Ctrl+Shift+U enseña la hora de la última copia.
  (4) Ventas → "🔎 Tickets de otros días" (`abrirTicketsAnteriores`, `reimprimirTicketNube`): por día (medianoche a medianoche local) o folio,
  lee `ventas`/`venta_renglones` de la nube (RLS: solo las de ESA caja), solo con internet, no en modo propietario; el ticket sale
  *** REIMPRESIÓN ***, con el cajero que cobró y "VENTA CANCELADA" / "CON DEVOLUCIÓN" si aplica (`imprimirVenta` lee `r.estado`).
  No queda en la bitácora (`rep_ticket` pide `puede('ventas')`, que la caja no tiene).
  Pruebas: `pruebas/no_se_guardo.py` 22/22 (con la 1.14.1 falla), `operaciones_atoradas.py` 9/9, `tickets_anteriores.py` 16/16,
  `probar-base.js` 16, venta_local 22/22, premio_modelo 31/31, subida_trabada 8/8, situaciones_dificiles --rapido 47/47, efectivo_absurdo 7/7,
  paquete_b 28/28, paquete_c 28/28, paquete_d 30/30, reinicio 19/19, codigo_retiros 16/16.
- Resumen ejecutivo (19 dic, solo caja/panel.html + paso 81 en Supabase, ya instalado; se publicó junto con la 1.15.0): arriba del Inicio del
  propietario (`#reInicio`, `cargarResumen` / `pintarResumen`, filtro en `resumen-filtro`: Hoy, Esta semana, 7 días, Este mes, Mes pasado, Fechas…;
  Las dos / cada tienda). `resumen_ejecutivo(desde, hasta, tienda)` (solo `es_dueno()`, solo lectura; `_re_periodo` interna sin permiso para nadie):
  8 tarjetas con confianza REAL/ESTIMADO/INCOMPLETO (ventas, utilidad bruta con el costo guardado en cada renglón, gastos de caja + comisión,
  utilidad neta estimada, flujo de efectivo, dinero disponible hoy por partes, valor del inventario hoy, cuentas por pagar), comparación con el
  periodo anterior del mismo largo (null si no hay ventas después del reinicio), reparto por tienda y alertas de datos (negativos, sin costo,
  vencidos, sin conteo en 8 días). Ventas, costo, tickets, comisión y gastos dan IGUAL que `rep_estadisticas` (comprobado 13–19 dic).
  Origen: propuesta de ChatGPT de un "panel gerencial" de 9 secciones; lo demás (productos, inventario, caja, compras, personal, alertas) queda por etapas.
- App de Android del panel (17 dic, rama android-panel; carpeta `android-panel/`, Capacitor 9, va con el paso 79 en Supabase):
  APK `mx.modelorama.panel` que abre https://caja-modelorama-sanjose.netlify.app/panel.html (server.url; sin internet muestra
  www/sin-internet.html). Workflow `.github/workflows/panel-android.yml` (cambios en android-panel/ en main o ramas `android-*`):
  arma la APK firmada con la llave de los secretos `PANEL_KEYSTORE_B64` / `PANEL_KEYSTORE_CLAVE` (firma fija para instalar encima;
  desde el 19 dic 2026 la llave NO está en el repo: la vieja `panel.keystore` quedó pública y se retiró; huella nueva SHA-256 82:DD:A0:06…) y versionCode = número de corrida; la deja
  en la rama `panel-apk` (sin historial) → github.com/cpjosecanche-code/caja-windows/raw/panel-apk/Panel-Modelorama.apk.
  NO crea Releases (los Releases son del programa de Windows). Firebase: proyecto panel-modelorama, `android/app/google-services.json`.
  Nativo: canal "autorizaciones" (prioridad alta) e ícono `ic_stat_aviso` (MainActivity), ligas intent:// (DMSS) las abre Android,
  complemento `Descargas` (guarda Excel/fotos en Descargas y los abre). Panel: `APP`/`PUSH_APP`/`DESC_APP` (junto a `sb`),
  `pintarAvisosApp`, `renovarAvisosApp` (al entrar), clic en ligas de descarga → `guardarEnCelular`; en la app no se registra sw.js.
  Nube (paso 79): `suscripciones_push.tipo` 'web'|'fcm', endpoint 'fcm:<token>', `push_suscribir_fcm`; la función `avisos`
  manda por FCM API v1 con el secreto `FCM_CUENTA` (json de la cuenta de servicio). En la app no funcionan imprimir ni "Punto de venta".
- Tus salidas de dinero (19 dic, rama `salidas-dinero`, solo caja/panel.html + caja/netlify.toml + paso 82 en Supabase; NO publicada ni instalado el paso 82
  todavía; sin versión nueva del programa): Propietario → "Tus salidas de dinero" (`vistaSalidas`, `sdNueva`, `SD`, solo `es_dueno()`). Categorías: nómina
  (lista de empleados activos de la tienda — `salidas_datos().empleados` — con monto por persona y "Otra persona"; tienda "General" = empleados sin tienda,
  p. ej. el encargado), gasolina y transporte, servicios (chips Luz/Agua/Renta/Internet/Teléfono), otro gasto y "Para ti (personal)". "Pago a proveedor" manda
  a Créditos y adelantos (no hay dos lugares). Origen: sobres / caja / banco / tarjeta. **Origen caja = ya es un gasto del corte**: se liga al gasto
  (`p_gasto`, gastos de los últimos 10 días) y NO se resta otra vez. Personal no puede salir de la caja y no baja la utilidad (sí el flujo).
  `guardar_salida(p_id…)` no duplica (doble clic), `cancelar_salida(grupo)` marca cancelada, `salidas_lista` con totales, Excel. Foto en `comprobantes`.
  Aviso al celular viernes y domingo 8 pm si una tienda no tiene nómina (aquí o gasto "sueldos" en la caja): `aviso_nomina()`, pg_cron '0 2 * * 6,1'.
  Resumen ejecutivo: `_re_periodo` agrega `gastos_propietario`, `personal`, `salidas_categoria`, `salidas_de_caja`, `salidas_n`; `gastos` sigue siendo solo
  la caja (igual a Estadísticas); utilidad neta resta las salidas del negocio; flujo resta además lo personal; confianza de gastos ESTIMADO si hay salidas.
  Botón "＋ Salida" en el resumen. Caché: `netlify.toml` pone `Cache-Control: no-cache, no-store` a *.html y "/" (la app de Android se quedaba con el panel
  viejo) y el panel trae `<meta name="panel-version">`: si en Netlify hay otra, sale abajo "Hay una versión nueva del panel · Actualizar"
  (`revisarVersionPanel`: al abrir, al volver a la app y cada 30 min; solo en http/https). CAMBIAR `panel-version` en cada publicación del panel.
  Pruebas: paso 82 en Supabase dentro de una transacción deshecha 27/27; `pruebas/salidas.py` 56/56 (celular y PC).
- Ficha del empleado (19 dic, en la MISMA rama `salidas-dinero`, solo caja/panel.html + paso 83 en Supabase; NO publicada ni instalado el paso 83; sin versión
  nueva del programa): Asistencia y nómina → pestaña "🪪 Fichas" (`noFichas`, `formFicha`, `FI`, `rpc83`; solo `es_dueno()`). Decisión del propietario (19 dic):
  USUARIO = 10 primeras letras de la CURP en minúsculas (4 letras + AAMMDD, ej. camm830813) → `empleados.usuario` (único; si dos coinciden la segunda lleva 2);
  en tickets, retiros y cortes sale SOLO `empleados.nombre` = nombre corto (vacío = primer nombre; si ya existe, "Ana P."). La caja de hoy ya imprime
  `empleados.nombre`, así que el ticket con primer nombre funciona sin versión nueva; mostrar el usuario en "¿Quién eres?" SÍ necesita versión nueva
  (leer `usuario` en `leerCatalogo`: el paso 83 ya da `grant select (usuario)`). CURP, RFC, NSS, teléfono, nombre completo, puesto y fecha de ingreso/baja en
  `empleados_ficha` (RLS sin políticas, sin bitácora automática; la bitácora solo dice QUÉ campos cambiaron: `detalleB` modulo 'empleados_ficha').
  Pago por hora con "vigente desde" en `empleados_pago_hora` (no futuro; misma fecha = corrige; "Quitar" = `borrar_pago_hora`); `empleados.pago_hora` = el de hoy,
  así que nomina_semana (paso 39) no cambia. La pestaña "Checador y turno" (antes "Empleados") ya no deja escribir el pago: manda el de la ficha.
  Aviso en Fichas: no editar "Cajero"/"Pionero" para convertirlos en una persona (sus turnos viejos le quedarían); dar de alta a cada persona y desactivarlos después.
  CURP: formato estricto; dígito verificador y RFC ≠ CURP solo avisan. `panel-version` = 2026-12-19-ficha.
  Pruebas: paso 83 en Supabase dentro de una transacción deshecha 40/40; `pruebas/fichas.py` 54/54 (celular y PC); salidas 56/56, recoger_retiros 22/22.
- Panel ordenado (20 dic 2026, solo caja/panel.html + caja/revision.html; `panel-version` 2026-12-20-ordenado; sin SQL y sin versión nueva del programa:
  el panel que va DENTRO del programa de Windows sigue siendo el anterior hasta la próxima versión). Pedido y maqueta aprobados por el propietario:
  (1) `MENU` agrupado por tarea (Diario, Dinero, Mercancía, Catálogo, Reportes, Vigilancia, Configuración) que se abre y cierra (`MN`, localStorage
  `panel-grupos`) con buscador; se quitaron los botones de arriba y las tarjetas "Listo" del Inicio (el encargado conserva sus tarjetas).
  (2) Avisos en la campana (`AV`, `ponerAvisos(clave, lista)`, `listaAvisos`): un aviso nuevo se agrega ahí, NO en el Inicio. Siempre cuentan las dos
  tiendas. Excepción: `opsCaja` (operaciones sin internet que no se guardaron) sigue saliendo también en el Inicio.
  (3) Inicio: un solo filtro de sucursal (`TB.tienda` = `RE.tienda`), Hoy, Resumen (4 tarjetas + "Ver más datos") y UNA tarjeta de gráficas (`GR`: hora /
  semana / mes / año × ventas / ganancia / margen / tickets; datos de `tablero_inicio` y `rep_estadisticas`). La ganancia por hora solo existe para hoy.
  (4) Modo obscuro: `html.oscuro` cambia las variables CSS (localStorage `panel-tema`). En pantallas nuevas usar SIEMPRE variables (`--tarjeta`, `--texto`,
  `--suave`, `--linea`, `--ambarf/t/b`, `--rojof`, `--okf`, `--boton`), nunca #fff ni colores fijos; lo que se imprime sigue en negro sobre blanco.
  (5) Celular: barra fija abajo (`pintarBarraAbajo`). El que se desliza en el celular es el body (`arriba()`). Pruebas: `pruebas/panel_ordenado.py` 54 + 57.
- Panel y caja web en Cloudflare (22 dic 2026, rama `cloudflare-panel`; carpeta `cloudflare/`, NO toca `caja/` ni el programa ni Supabase): Worker con archivos
  `caja-modelorama` (NO Pages: Pages desvía /panel.html a /panel y eso rompe la copia sin internet de `sw.js` y los avisos). `armar.js` copia `caja/` a
  `cloudflare/sitio` (no se sube a git) sin netlify.toml ni _redirects y escribe `_headers` (misma caché que netlify.toml); `servidor.js` atiende "/" y pasa
  `/iclock/*` (checador) a Supabase. `html_handling: none` = mismas direcciones que en Netlify. En Cloudflare: Root directory `cloudflare`, Build command
  vacío, Deploy command `npx wrangler deploy`, Build watch paths `caja/*` y `cloudflare/*`. Netlify sigue prendido hasta que el propietario diga.
  Dirección: https://caja-modelorama.modeloramas-tenabo.workers.dev (publica sola desde main). `URL_PANEL` apunta ahí desde la 1.17.0;
  la app de Android también (APK versión 9). Probar local: `cd cloudflare && npx wrangler dev`.
- También en la 1.18.0 (26 dic, paso 91 en Supabase, SIN instalar; orden: 84, 85, 86, 87, 90, 91): CORTESÍAS y reporte "Premios y cortesías". Decisiones del propietario: botón discreto en Cobrar
  (abajo a la izquierda, sin tecla), la misma ventana cambia como con Premio Modelo, CONCEPTO obligatorio, la autoriza SOLO él (NIP o celular), nunca kits ni clientes de mayoreo.
  NO es una venta: tablas `cortesias`, `cortesia_renglones`, `cortesia_inventario`; folio CT-0001 por tienda; no toca `cobrar`, corte, Corte X ni efectivo. Caja: `registrarCortesia` → `caja_subir` tipo 'cortesia'
  (número propio `S.cortesiaPend`, aparte del de los cobros; sin internet va a la cola). El papel lleva `data-sincajon`: en modo directo NO abre el cajón (con el driver lo decide Windows).
  Panel → Reportes → "Premios y cortesías" (`vistaPremiosCort`, `rep_premios_cortesias`, solo `es_dueno()`; sin fechas = desde el primer premio, 11 dic 2026) y `anular_cortesia` (regresa el inventario).
  Resumen ejecutivo: `cortesias` al costo, baja la utilidad neta. Pruebas: `pruebas/cortesias.py` 50/50 y `pruebas/cortesias_base.py` 45/45 (Postgres local con pasos 84 y 91).
- También en la 1.18.0 (26 dic, solo caja/index.html): el propietario pidió quitar POR EL MOMENTO "Saldo a proveedor" de F10 Salidas (tecla 5) y el atajo Gasto (botón y F7).
  Gasto sigue en F10 → 2; Retiro voluntario conserva la tecla 6. `abrirSaldoProveedor` y lo de la nube siguen ahí: para regresarlo basta el renglón de `abrirSalidas`.
- También en la 1.18.0 (26 dic, caja y panel, sin SQL): TICKET CORTO DE VENTA, pedido por José Manuel para gastar menos papel (unos 5 cm con 1 producto y 7.5 cm con 3 y
  depósito, en 80 mm; folio grande por los depósitos de envase; con "¡Gracias por su compra!"). `htmlTicketCorto` / `cssCorto` / `dirCorta`: el bloque es IGUAL en
  index.html y panel.html. Todo va dentro de `.tkc`; en `ticketEscPos` esa clase junta los renglones (ESC 3) y pone la raya con letra B. Retiros, cortes y demás papeles
  no cambian. El avance de 4 renglones antes del corte se dejó igual (unos 17 mm): se puede quitar cuando se vea un ticket real. Prueba: `pruebas/ticket_corto.py`.
- Versión 1.18.0 (22 dic, rama prueba-1.18.0; NO publicada; va con el paso 85 en Supabase, tampoco instalado): CÁMARAS (DVR) DESDE EL PANEL.
  Configuración → "Cámaras (DVR)" (`vistaDvr`, `DV`, solo `es_dueno()`): IP, puerto, número de cámara, usuario, contraseña y prender/apagar por caja,
  con instrucciones y qué hacer según el error (`dvAyuda`). El panel NO llega al DVR (otra red): `guardar_camara_caja` sube `camaras_caja.version` y la caja
  (`sincronizarCamara`, cada minuto, 12 s máximo, solo sin cola y sin estar cobrando) llama `camara_caja_sync`, guarda con `dvrAplicar` (config.json →
  `camara` cifrada con Windows y `camaraNube` {caja_id, version, prueba, resultado}) y toma la foto de prueba (`dvrProbar`; tipo 'otro', ref 'prueba N').
  La contraseña va en Vault (no en el respaldo ni en la bitácora; el panel nunca la recibe; solo la cuenta de ESA caja). Vacía = se conserva la de la
  computadora (Pioneros). `camara.apagada` = apagada sin perder los datos. Ctrl+Shift+C sigue igual. Orden al publicar: paso 85 primero.
  Pruebas: paso 85 en Postgres local 31/31, `pruebas/camaras_dvr.py` 28/28, `pruebas/camaras_dvr_programa.js` (Electron de verdad con un DVR simulado) y las de siempre.
- También en la 1.17.0 (22 dic): (1) San José C1-2217: con Esc o F12 sin salir del cuadro de envases o de cantidad, `abrirCobro` calculaba el
  total ANTES de aplicar lo escrito (cobró $46 en vez de $58 y el ticket dio $12 de cambio). Ahora le quita el cursor al cuadro antes de calcular, y `cbOk` no cobra si
  el total ya no es el de la ventana (la abre otra vez y avisa). (2) App del celular: tocar el aviso de la revisión nocturna (`revision.html?r=N`) abre esa página.
  Pendiente: `_rc_*` en Supabase dice "el ticket y el cambio salieron con" el total de la nube; en ventas locales el ticket sale con el de la caja.
  Pruebas: `pruebas/deposito_al_cobrar.py` 24/24 (con la anterior falla).
- También en la 1.18.0 (22 dic, paso 86 en Supabase, SIN instalar; va después del 85): GRUPOS DE SABORES. `grupos_sabor` / `grupo_sabor_productos` (un producto solo en un grupo).
  Promoción de grupo = UNA fila de `promociones` por sabor con la misma `promo_grupo` (se guardan, cambian y apagan juntas: `guardar_promo_grupo`, `cambiar_promo_grupo`;
  el panel las junta en un renglón con `juntarGrupos`). Primero los paquetes del mismo sabor, como siempre; lo que sobra se combina: `mezclas()` en la caja y
  `aplicar_promos` en la nube hacen LA MISMA cuenta (piezas más caras primero, centavos repartidos): si se cambia una, cambiar la otra. Pieza combinada = renglón con
  `promocion_id` y `piezas_por_unidad` 1. La venta local manda `mezcla_caja`. Devolución: `ajusteSabores` (caja) = bloque "Paso 86" de `cancelar_venta`; sin internet,
  si rompe una promoción combinada pide esperar o cancelar completa. Kit con sabor a elegir: `kit_grupo` + un kit por sabor (`productos.kit_padre`, `sabor_id`) que crea y
  mantiene `_sincronizar_kit` (triggers `kit_sabores`); la caja pregunta con `elegirSabor` y agrega el kit de ese sabor; el panel oculta los `kit_padre`. Solo 1 pieza a elegir por kit.
  Sin grupos creados nada cambia. NO crear grupos hasta que las dos cajas tengan la 1.18.0 (una caja vieja no combina y mostraría otro total).
  Pruebas (Postgres local 't' con la estructura de Supabase y el paso 86): `pruebas/grupos_sabores.py` 48/48 (400 carritos y 250 ventas con devoluciones, caja = nube) y
  `pruebas/grupos_panel.py` 28/28.
- También en la 1.18.0 (22 dic, solo caja/panel.html, sin SQL): AL VOLVER A ABRIR EL PANEL YA NO SE ENSEÑA LA CONTRASEÑA. Antes `#vLogin` se veía mientras se
  renovaba la sesión, y una falla de internet en `mis_permisos` cerraba la sesión. Ahora arranca en `#vAbriendo` ("Abriendo…"); con error de red o de la nube
  (`mostrarReintentar`) conserva la sesión y ofrece Reintentar / Entrar con otra cuenta. `#vLogin` solo sale si no hay sesión guardada (`sesionGuardada`), con Salir
  o si la cuenta no es del negocio. Pruebas: `pruebas/abrir_sin_contrasena.py` 35/35 (supabase-js de verdad, nube simulada; con el panel anterior falla).
- También en la 1.18.0 (22 dic, paso 84 en Supabase, SIN instalar; orden al publicar: 84, 85, 86): PAGO A PROVEEDOR SOLO CON MONTO y DEJAR UN INGRESO A MEDIAS.
  Decisiones del propietario: todavía no hay celulares en las tiendas, así que la mercancía la ingresa el cajero EN LA CAJA cuando no hay gente (no en el panel);
  en la caja va número de ticket en lugar de foto. F10 → 3 (`abrirProveedor`): proveedor, monto, casilla "ya conté" y autorización → `pago_rapido` por `caja_subir`
  (número fijo; también sin internet); sale el dinero y NO entra mercancía. Alt+E (`abrirMercancia`): pagos por ingresar (`compras_por_ingresar`), lo que quedó a medias y
  "Recibir otra mercancía" (`abrirRecepcion`, pedidos de Modelo y reposiciones). `abrirIngresoPago` → `ingresar_compra` compara pagado / ticket / piezas; si no cuadra pide motivo y
  avisa al propietario; terminar necesita internet. A medias: `caja-ingresos` (se guarda en CADA cambio; F5 o Esc sale a cobrar) + copia en la nube (`ingreso_borrador`).
  Recibir mercancía con internet ahora va por `caja_subir` con número fijo: no entra dos veces si se pierde la respuesta. El corte avisa lo que falta, nunca lo impide.
  Sin el paso 84 (`P84.sin` / `caja-paso84`) se usa el pago de antes (`abrirProveedorCompleto`). El pago nuevo sale solo de la caja (no de la caja fuerte).
  Panel → Mercancía → "Pagos a proveedor por ingresar" (`vistaPagosProv`): faltantes, diferencias, corregir monto, anular (0) y resolver; avisos en la campana.
  Pruebas: `pruebas/pago_e_ingreso.py` 60/60 (Postgres local 't' con la estructura de Supabase y el paso 84).
- Pruebas finales de la 1.18.0 (23 dic, madrugada) con los pasos 84, 85 y 86 instalados juntos (dos veces) en copias locales: todas bien. `pruebas/base_igual.py` (nueva): 12 turnos con las mismas
  operaciones de una caja vieja contra la base de hoy y la nueva = 4,461 respuestas y renglones idénticos (la 1.17.0 puede seguir trabajando con la base nueva). `creditos.py` se puso al día
  (los créditos salen en la campana, ya no en el Inicio). `paquete_d.py` termina con código 1 desde antes: su nube simulada no trae `resumen_ejecutivo`; sus 30 revisiones pasan.
- También en la 1.18.0 (24 dic, paso 87 en Supabase, SIN instalar; orden: 84, 85, 86, 87): IEPS DE 8% POR PRODUCTO (idea del propietario; antes se prorrateaba entre lo de Sabritas y en
  un ticket mezclado cargaba de más: La Lupita 11 dic, 23.5%). `productos.lleva_ieps` (casilla en Catálogo y alta rápida, botones para varios a la vez; arranca marcado el departamento Sabritas
  menos Maruchan/Nissin; trigger `marcar_ieps` para lo nuevo). Costo = ticket x 1.08 solo si el ticket trae el IEPS aparte. `cuentaIeps` (caja y panel) = la cuenta de `ingresar_compra`: si se
  cambia una, cambiar las otras (y `tasa_ieps()` / `IEPS_TASA`). Hasta $1 es redondeo; más pide motivo 'ieps' (`compras_proveedor.dif_ieps`) y avisa. Si el IEPS del ticket es el 8% de TODO, todos
  lo llevan aunque falte una marca. Caja: hay que escribir el IEPS (0 = no lo trae aparte). Panel → Recepción: propone el costo del catálogo SIN el 8%, y deja marcar ahí mismo; si no cuadra pide Notas.
  Pruebas: `pruebas/ieps_producto.py` 42/42 (tickets reales; Postgres local 't' con pasos 84 y 87) y `pago_e_ingreso.py` 60/60. Hecho el 24 dic (ver abajo).
- Pruebas finales de la 1.18.0 (24 dic) con los pasos 84, 85, 86 y 87 instalados juntos (dos veces) en copias locales con las 294 funciones iguales a la real: ieps_producto 42/42, pago_e_ingreso 60/60,
  grupos_sabores 48/48, grupos_panel 28/28, camaras_dvr 28/28, creditos 48/48, base_igual 4,180 comparaciones y 0 distintas, y las de siempre. `segundo_clic.js` se atora en ese equipo también con la 1.17.0
  publicada (no es del cambio). grupos_* piden una base SIN catálogo (BASE=…/ts); creditos y camaras_dvr piden tiendas 1 y 2, cajas 1 y 3 y un dueño.
- También en la 1.18.0 (25 dic, solo caja/panel.html + paso 90 en Supabase, SIN instalar): RECUPERAR Y CAMBIAR LA CONTRASEÑA DEL PANEL. Entrada → "¿Olvidaste tu contraseña?" (`#vRecuperar`, `RCP`):
  código al correo (`resetPasswordForEmail` + `verifyOtp` tipo 'recovery'), no link, porque el link abre Chrome y no la app. El paso se guarda en `panel-recuperar` (1 h) por si Android cierra la app al ir al correo.
  Configuración → "Mi contraseña" (`vistaContrasena`, sin permiso: la ve cualquiera que entre). Las dos usan `clienteTemporal()` y `ponerContrasena()`: cierra TODAS las sesiones de la cuenta y entra con la nueva.
  Las cuentas de caja no se recuperan ahí. Paso 90: trigger `aviso_contrasena` en auth.users (bitácora + aviso al celular). REQUIERE que la plantilla "Reset password" de Supabase lleve `{{ .Token }}`.
  Pruebas: `SUPABASE_JS=… python3 pruebas/contrasena.py` 28/28.
- Paso 89 (25 dic, YA instalado en Supabase): `asignar_nip` no deja al encargado cambiar el NIP del propietario ni de otro encargado, anota todo cambio en la bitácora y avisa al
  celular si es el del propietario; trigger `autorizaciones_aviso_local` avisa de cada autorización con NIP revisado sin internet (`caja.nip_local`). No poner en pantallas pistas de contraseñas.
- También en la 1.18.0 (24 dic, sin SQL): LOS TICKETS DEL PANEL SALEN SIN ELEGIR IMPRESORA (pedido del propietario). `src/preload-panel.js` da `window.panelApp.imprimirTicket`
  a la ventana del panel; `imprimir-panel` en main.js usa la impresora y la forma (driver o directo) de la caja. Aplica a Recoger retiros → Reimprimir y a
  reimprimir una venta; reportes y etiquetas siguen preguntando. Directo: `ticketEscPos` del panel es copia del de la caja SIN abrir el cajón (si se cambia uno,
  revisar el otro). Si falla, pregunta si abre la ventana de siempre. En celular y navegador no cambia. Prueba: `xvfb-run -a node pruebas/panel_imprime.js`.
- También en la 1.18.0 (27 dic, solo caja/index.html, sin SQL): COLOR DEL PRODUCTO ELEGIDO EN EL BUSCADOR, más fuerte en claro y en obscuro (pedido del propietario con fotos de Pioneros).
  Variables `--lsel` (elegido con flechas / Enter), `--lhov` (el que señala el ratón, un tono menos) y `--lbar` (barra de la izquierda). También en el buscador de Recibir mercancía.
  El ratón NO cambia el elegido: Enter sigue agregando el de la barra (si no, el puntero quieto sobre la lista cambiaría lo que se cobra).
- Versión 1.18.1 (27 dic, rama prueba-1.18.0; NO publicada): todo lo de la 1.18.0 + menos papel en blanco ABAJO del ticket corto (`ESC d 1` en lugar de 4 antes de cortar, unos 13 mm menos; solo impresión
  directa y solo `.tkc`: retiros y cortes igual). El blanco de ARRIBA (unos 12 mm) es la distancia entre la cabeza que imprime y la navaja: no se quita desde el programa sin que la impresora sepa regresar papel.
  Pioneros tiene la 1.18.0 de PRUEBA instalada a mano el 27 dic (pasos 84, 85, 86, 87, 90 y 91 ya en Supabase); por eso el número subió: así se actualiza sola al publicar. San José sigue en 1.17.0.
  También: el ticket de la venta guardada en la computadora lleva un renglón por promoción y otro por las piezas sueltas, como la nube (`lineasTicket`; antes "8 … a $21.63", promedio), y el guion largo ya no sale "?" (CP850).
- También en la 1.18.1 (27 dic, paso 92 en Supabase, INSTALADO el 27 dic 22:35 con las cajas cerradas; lo pidió probando en Pioneros): la CORTESÍA ya NO está en la ventana Cobrar. Se cobra normal y luego Ventas → Cambiar pago → Cortesía
  (en el lugar que tenía Premio Modelo): `pasarACortesia` → `venta_a_cortesia` cancela la venta y crea la CT- en un solo paso; el inventario no se mueve otra vez, el efectivo/Clip los descuenta la cancelación
  (causa "Pasó a cortesía CT-…"; también cuenta en las cancelaciones del cajero). Solo la autoriza él (NIP o celular); pide concepto; no mayoreo ni premios; solo ventas del turno abierto y con internet.
  En Cambiar pago ya no se puede pasar A premio (cancelar y volver a cobrar); de premio a efectivo o Clip sí. `caja_subir` tipo 'cortesia' sigue en la nube por la 1.18.0 de Pioneros.
  PREMIO MODELO SE PRENDE Y APAGA en Panel → Premios y cortesías (`pintarPremioActivo` → `premio_modelo_activo`, las dos tiendas, `configuracion.premio_activo`). La caja lo lee con `estado_caja`, cada minuto y al abrir
  el cobro (`refrescarPremio`); la nube NO rechaza un premio que llegue tarde. Una caja anterior a la 1.18.1 no lo obedece.
  Pruebas: `pruebas/venta_a_cortesia_base.py` 38/38 (Postgres local) y `pruebas/cortesias.py` 58/58.
- PUBLICADA la 1.18.1 para las dos tiendas el 27 dic 2026 en la noche (cajas cerradas), por pedido de José Manuel ("Actualiza los dos sistemas"). Trae todo lo de la 1.18.0; pasos 84, 85, 86, 87, 90, 91 y 92 ya en Supabase.
- Estado de cuenta de créditos en Excel (28 dic 2026, rama `estado-cuenta`, solo caja/panel.html + paso 93 en Supabase; PUBLICADO e instalado el 29 dic 2026 con la 1.19.0; sin versión nueva del programa): Créditos y adelantos →
  "📊 Estado de cuenta (Excel)" (`formEstadoCuenta`, `libroEstadoCuenta`, `XLSX_MINI.libroFino`). `estado_cuenta_creditos(proveedor, tienda, desde, hasta)`: solo lectura, solo `es_dueno()`. Solo créditos (los pedidos de
  contado no entran al saldo); el saldo a favor va aparte. Proveedor = el primero de la lista (Grupo Modelo, el único que da crédito). 3 hojas: movimientos con saldo, cómo va cada orden, cada pago completo.
  Primero el paso 93 y luego unir a `main`. Pruebas: `pruebas/estado_cuenta.py` 34/34.
- Foto en pagos a proveedor ya registrados (28 dic 2026, misma rama `estado-cuenta`, solo caja/panel.html + paso 94 en Supabase; PUBLICADO e instalado el 29 dic 2026 con la 1.19.0): Créditos → Pagos y adelantos → "📷 Agregar foto" / "Cambiar foto"
  (`formFotoPagos`, `poner_foto_pagos`). Una foto puede quedar en VARIOS pagos: nunca borrar una foto de `comprobantes` sin que la nube diga que sobra (`sobran`, o `foto` de `quitar_pago_proveedor`). `pruebas/foto_pagos.py` 50/50.
- Etiquetas de precio: tamaño "Porta precio" 5.8 × 4 cm (28 dic 2026, misma rama, sin SQL; NO publicado) para los porta precios de plástico de 6 × 4.2 cm (`TAM_ET.porta`). 18 por hoja carta. Prueba: `pruebas/etiquetas_porta.py`.
- Ver la foto del ticket en Recepción → lista (28 dic 2026, misma rama `estado-cuenta`, solo caja/panel.html + paso 95 en Supabase; PUBLICADO e instalado el 29 dic 2026 con la 1.19.0): botón "🧾 Ver ticket" (`verTicketRecepcion`, `visorTicket`)
  cuando `recepciones.fotos` trae rutas del almacén privado `tickets-proveedor`. Solo el propietario (`lista_recepciones` manda `fotos` vacío a los demás). Las sube Claude desde el chat al capturar la mercancía. Prueba: `pruebas/ver_ticket.py`.
- Justificar el faltante de un corte con un pago a proveedor (29 dic 2026, misma rama `estado-cuenta`, solo caja/panel.html + paso 96 en Supabase; PUBLICADO e instalado el 29 dic 2026 con la 1.19.0; sin versión nueva del programa): para el Formato 5 del
  manual (se fue la luz o el sistema, se pagó en efectivo y el corte salió con faltante). Cortes de caja → detalle (`JF`, `jfHtml`, `jfAbrir`, `jfQueda`), solo el propietario. EL CORTE NO CAMBIA: la justificación va en
  `faltantes_justificados` (NO en `compras_proveedor`, para no descuadrar el turno); quitarla la deja anulada. `justificar_faltante(p_id…)` no se repite y pregunta (`p_confirmar`) si ya está en la caja, si se parece a otra o si pasa del
  faltante. Cuenta como pago a proveedor en Entradas y salidas, Estadísticas (`compras_caja`) y flujo del Resumen; en Sobrantes y faltantes cuenta lo que queda. No mueve inventario. La foto va en `comprobantes`.
  Sin el paso 96 no sale el botón. Pruebas: `pruebas/justificar_faltante.py` 75/75 (Postgres local con las tablas y funciones reales).
- Versión 1.19.0 (29 dic 2026, misma rama `estado-cuenta`, caja + panel + pasos 97 y 98 en Supabase; NO publicada ni instalada; orden: 93, 94, 95, 96, 97, 98 y luego unir a `main`):
  (1) MERMA (paso 97): caja F10 → 5 (`abrirMerma`, solo con internet; sin internet dice que use el formato en papel) y panel → Mercancía → "Merma" (`vistaMermas`, `MM`). `mermas`: un renglón por producto, folio M-n por tienda, queda
  'pendiente' y el inventario se mueve hasta que el PROPIETARIO autoriza (`resolver_mermas` → `_aplicar_merma`); la que registra él entra autorizada. `anular_merma` regresa las piezas. Si un conteo ya la había descontado no la descuenta
  otra vez (`mueve_inventario` false). Al costo en el Resumen (`_re_periodo.mermas`, baja la utilidad neta). Fotos en el almacén privado `mermas/{tienda}/`. El papel lleva `data-sincajon`. Permiso de puesto `mermas` (encargado).
  (2) ENCARGADO POR TIENDA (paso 98): `mi_limite_tienda()` (null = las dos) y `ve_tienda(tienda)`. En una función nueva del panel que use el encargado, SIEMPRE revisar `ve_tienda`. Se activa al ponerle Sucursal en Usuarios; Joel sigue con
  "Todas" hasta que Pioneros tenga encargado. Comunes a las dos: catálogo, promociones, clientes, proveedores. Los reportes de ventas/cortes (permiso `ventas`, que el encargado NO tiene) no se limitan por tienda.
  (3) NADIE AUTORIZA LO DE SU CAJA: `autorizar()` y el segundo conteo de `hacer_corte` en la nube; `esMiCaja` en la caja (lista y sin internet). El propietario sí. Lo que ya se hizo sin internet ('LOCAL') no se rechaza.
  Pruebas: `BASE=t98 python3 pruebas/mermas_encargado.py` 102/102 (Postgres local) y `base_igual.py` 4,461 iguales (la caja 1.18.1 puede seguir trabajando con la base nueva).
- PUBLICADA la 1.19.0 (29 dic 2026, 23:10): pasos 93 a 98 instalados en Supabase ese día, con las cajas cerradas. Lo que arriba diga "sin publicar" de los pasos 93 a 98 ya está publicado.
- Versión 1.20.0 (PUBLICADA el 2 ene 2027 en la mañana, con las cajas cerradas; sin SQL): EL SISTEMA SE LLAMA **Pos Mode** (decisión del propietario). Cambia en ventanas, entrada, panel, acceso directo, lista de
  programas de Windows y app de Android. NO cambia en los tickets, los reportes ni la página web: ahí sigue el nombre de la tienda ("Modelorama San José").
  **`productName` se queda "Caja Modelorama" A PROPÓSITO**: de ahí sale la carpeta `%APPDATA%\Caja Modelorama` (ventas sin subir, impresora, cámara). Tampoco cambiar appId, `name`, `modelorama-panel`, direcciones ni `respaldo_modelorama`.
  App de Android: trae el candado con huella (`Candado.java`, antes rama `android-huella`): huella, rostro o PIN del celular al abrir y tras 5 min fuera; se ofrece una vez ya dentro del panel. La APK de prueba sale de las ramas `android-*`.
- Entrar con huella O con contraseña en UNA sola pantalla (2 ene 2027, rama `android-entrada-huella`, solo la app de Android; sin cambios en `caja/`, Windows ni Supabase). Antes, con "Salir" la app pedía la huella y luego la contraseña.
  `assets/entrada-huella.js` lo mete la app en panel.html al cargar (`MainActivity.onPageFinished`; usa `#vLogin`, `#vApp`, `#btnEntrar`, `#btnSalir`, `#lgCorreo` y `clienteTemporal`: si cambian en el panel, revisar ese archivo) y habla con
  `CandadoPlugin`. La contraseña NUNCA se guarda: con la huella puesta, "Salir" aparta la sesión (`panel-apartada`) y la huella la regresa; si entran con contraseña, la apartada se cierra en la nube. `fuera` (preferencia) = nadie dentro → no se tapa.
  Pruebas: `pruebas/entrada_huella.py` 14/14 (app simulada) y `pruebas/candado_android.py` (emulador, en GitHub Actions).
