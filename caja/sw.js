// Copia de la caja en la computadora, para que la página abra aunque no haya internet.
// Siempre se intenta primero internet (así los cambios llegan solos); si no hay, se usa la copia.
// Los datos (ventas, productos, etc.) NO pasan por aquí: esos los maneja la caja.
// También recibe las notificaciones del celular del dueño (paso 24).
const CACHE = 'modelorama-caja-v3';
const BASICOS = ['./', './index.html', 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0/dist/umd/supabase.js'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE)
    .then(c => Promise.all(BASICOS.map(u => c.add(new Request(u, { mode: u.startsWith('http') ? 'cors' : 'same-origin' })).catch(() => {}))))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('modelorama-caja-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.hostname.endsWith('supabase.co')) return;   // los datos van siempre directo a la nube
  e.respondWith(
    fetch(req)
      .then(res => {
        if (res && (res.ok || res.type === 'opaque')) {
          const copia = res.clone();
          caches.open(CACHE).then(c => c.put(req, copia)).catch(() => {});
        }
        return res;
      })
      .catch(() => caches.match(req, { ignoreSearch: req.mode === 'navigate' })
        .then(r => r || (req.mode === 'navigate' ? caches.match('./index.html') : undefined))
        .then(r => r || Response.error()))
  );
});

// ---------- Notificaciones al celular del dueño (paso 24) ----------
self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (x) { d = { titulo: e.data ? e.data.text() : '' }; }
  e.waitUntil(self.registration.showNotification(d.titulo || 'Modelorama', {
    body: d.cuerpo || '', tag: d.tag || undefined, renotify: true, requireInteraction: true,
    icon: 'icono-192.png', badge: 'icono-192.png', vibrate: [250, 120, 250],
    data: { url: d.url || 'panel.html#autorizaciones' }
  }));
});

self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = new URL((e.notification.data && e.notification.data.url) || 'panel.html#autorizaciones', self.registration.scope).href;
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(ventanas => {
    const w = ventanas.find(c => c.url.includes('panel.html'));
    if (w) return w.focus().then(f => (f || w).navigate ? (f || w).navigate(url) : null).catch(() => self.clients.openWindow(url));
    return self.clients.openWindow(url);
  }));
});
