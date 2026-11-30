# Caja Modelorama — programa de Windows

Programa de Windows (Electron) de la caja de los Modeloramas San José (Tenabo) y Pioneros (Hecelchakán).
El dueño, José Manuel, no sabe programar: explícale todo en español sencillo y paso a paso.

## Cómo está hecho
- `caja/index.html` es **el mismo archivo** de la caja de Netlify (en el Proyecto de claude.ai está en `caja/index.html`).
  Siempre que cambie la caja en el Proyecto, se copia aquí tal cual. No se edita a mano para el programa.
- `scripts/preparar-caja.js` arma `app/caja/` (no se sube a git): pone supabase-js y la letra Inter dentro
  del programa y agrega `src/app-puente.js` (cambia `window.print()` por impresión directa).
- `src/main.js`: ventana, servidor interno `app://caja` (ahí vive el localStorage de la caja: NO cambiar
  esa dirección o se pierden la cola sin internet, las huellas de NIP y la configuración de impresión),
  impresión silenciosa, arranque automático, actualizaciones (electron-updater + GitHub Releases).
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
- Etapa 2: base local SQLite y sincronización. Etapa 3: resto de funciones sin internet con NIP local.
- Al subir ventas hechas sin internet, el servidor pone el folio (folios por sucursal, paso 47).
