// Copia caja/ a cloudflare/sitio (no se sube a git), sin los archivos que son solo de Netlify, y pone las reglas de caché.
'use strict';
const fs = require('fs');
const path = require('path');
const origen = path.join(__dirname, '..', 'caja');
const sitio = path.join(__dirname, 'sitio');
const SOLO_NETLIFY = ['netlify.toml', '_redirects', '_headers'];

for (const f of ['index.html', 'panel.html', 'revision.html', 'sw.js']) {
  if (!fs.existsSync(path.join(origen, f))) { console.error('Falta caja/' + f); process.exit(1); }
}
fs.rmSync(sitio, { recursive: true, force: true });
fs.cpSync(origen, sitio, { recursive: true, filter: f => !SOLO_NETLIFY.includes(path.relative(origen, f)) });
// Lo mismo que caja/netlify.toml: pedir SIEMPRE la página nueva
fs.writeFileSync(path.join(sitio, '_headers'),
  "/*\n  X-Frame-Options: SAMEORIGIN\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  Strict-Transport-Security: max-age=31536000\n  Permissions-Policy: camera=(self), microphone=(), geolocation=(), payment=()\n  Content-Security-Policy: frame-ancestors 'self'; object-src 'none'; base-uri 'self'; form-action 'self'\n" +
  '/*.html\n  ! Cache-Control\n  Cache-Control: no-cache, no-store, must-revalidate\n/sw.js\n  ! Cache-Control\n  Cache-Control: no-cache\n');
console.log('Sitio armado: ' + fs.readdirSync(sitio).join(', '));
