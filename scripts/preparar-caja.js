// Arma app/caja a partir de caja/index.html, caja/panel.html y caja/revision.html (los mismos archivos de Netlify, sin cambios):
//  · supabase-js y la letra Inter se guardan dentro del programa (abre sin internet)
//  · agrega app-puente.js (impresión directa)
// Si algo no está como se espera, el armado se detiene con un mensaje claro.
'use strict';
const fs = require('fs');
const path = require('path');

const raiz = path.join(__dirname, '..');
const origen = path.join(raiz, 'caja', 'index.html');
const destino = path.join(raiz, 'app', 'caja');
const nm = (...p) => path.join(raiz, 'node_modules', ...p);
const falla = m => { console.error('\n✖ preparar-caja: ' + m + '\n'); process.exit(1); };

if (!fs.existsSync(origen)) falla('falta caja/index.html');
fs.rmSync(destino, { recursive: true, force: true });
fs.mkdirSync(path.join(destino, 'vendor'), { recursive: true });

let html = fs.readFileSync(origen, 'utf8');
if (!html.includes('iniciar();')) falla('caja/index.html no parece la caja (no tiene iniciar();)');

// 1. supabase-js dentro del programa
const CDN = /<script src="https:\/\/cdn\.jsdelivr\.net\/npm\/@supabase\/supabase-js@2(?:[^"]*)"[^>]*><\/script>/;
if (!CDN.test(html)) falla('no encontré el <script> de supabase-js (cdn.jsdelivr.net) en caja/index.html');
const umd = nm('@supabase', 'supabase-js', 'dist', 'umd', 'supabase.js');
if (!fs.existsSync(umd)) falla('no encontré ' + umd + ' (¿se corrió npm install?)');
fs.copyFileSync(umd, path.join(destino, 'vendor', 'supabase.js'));
html = html.replace(CDN, '<script src="vendor/supabase.js"></script>\n<script src="app-puente.js"></script>');

// 2. Letra Inter dentro del programa (si no está, se queda la de Google y sin internet usa la de Windows)
const inter = nm('@fontsource', 'inter');
const GOOGLE = /<link rel="stylesheet" href="https:\/\/fonts\.googleapis\.com\/css2\?family=Inter[^"]*">/;
if (fs.existsSync(path.join(inter, '400.css')) && GOOGLE.test(html)) {
  const pesos = ['400', '500', '600', '700', '800'].filter(p => fs.existsSync(path.join(inter, p + '.css')));
  fs.mkdirSync(path.join(destino, 'vendor', 'inter'), { recursive: true });
  pesos.forEach(p => fs.copyFileSync(path.join(inter, p + '.css'), path.join(destino, 'vendor', 'inter', p + '.css')));
  fs.cpSync(path.join(inter, 'files'), path.join(destino, 'vendor', 'inter', 'files'), { recursive: true });
  html = html.replace(GOOGLE, pesos.map(p => `<link rel="stylesheet" href="vendor/inter/${p}.css">`).join(''));
  html = html.replace(/<link rel="preconnect" href="https:\/\/fonts\.(googleapis|gstatic)\.com"[^>]*>/g, '');
} else {
  console.warn('⚠ preparar-caja: sin @fontsource/inter; se queda la letra de Google');
}

// 3. Puente con el programa e ícono
fs.copyFileSync(path.join(raiz, 'src', 'app-puente.js'), path.join(destino, 'app-puente.js'));
fs.copyFileSync(path.join(raiz, 'build', 'icon-256.png'), path.join(destino, 'icono-192.png'));

fs.writeFileSync(path.join(destino, 'index.html'), html);
console.log('✔ app/caja listo (' + Math.round(html.length / 1024) + ' KB)');

// 4. Panel y Revisión de cobros (versión 1.7.0): los mismos archivos de Netlify, con supabase-js y la letra
//    dentro del programa. NO llevan app-puente.js (el panel no usa la base local ni la impresión de tickets).
for (const nombre of ['panel.html', 'revision.html']) {
  const o = path.join(raiz, 'caja', nombre);
  if (!fs.existsSync(o)) falla('falta caja/' + nombre);
  let h = fs.readFileSync(o, 'utf8');
  if (!CDN.test(h)) falla('no encontré el <script> de supabase-js en caja/' + nombre);
  h = h.replace(CDN, '<script src="vendor/supabase.js"></script>');
  if (fs.existsSync(path.join(destino, 'vendor', 'inter')) && GOOGLE.test(h)) {
    const pesos = fs.readdirSync(path.join(destino, 'vendor', 'inter')).filter(f => f.endsWith('.css')).sort();
    h = h.replace(GOOGLE, pesos.map(f => `<link rel="stylesheet" href="vendor/inter/${f}">`).join(''));
    h = h.replace(/<link rel="preconnect" href="https:\/\/fonts\.(googleapis|gstatic)\.com"[^>]*>/g, '');
  }
  fs.writeFileSync(path.join(destino, nombre), h);
  console.log('✔ ' + nombre + ' listo (' + Math.round(h.length / 1024) + ' KB)');
}

// 5. Pantalla de inicio (elegir Caja o Panel)
fs.copyFileSync(path.join(raiz, 'src', 'inicio.html'), path.join(destino, 'inicio.html'));
