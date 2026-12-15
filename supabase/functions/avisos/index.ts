// =====================================================================
// Edge Function "avisos" — Supabase → Edge Functions → avisos (versión 3)
// Manda las notificaciones al celular del dueño:
//   · Chrome (Web Push): igual que siempre. Las llaves viven en push_config.
//   · App de Android "Panel Modelorama" (paso 73): endpoint 'fcm:<token>', por Firebase.
//     Necesita el secreto FCM_CUENTA (el JSON de la cuenta de servicio de Firebase).
// La base de datos la llama con un secreto (push_config.secreto).
// IMPORTANTE: "Verify JWT" / "Enforce JWT verification" va APAGADO.
// =====================================================================
import webpush from 'npm:web-push@3.6.7';
import { createClient } from 'npm:@supabase/supabase-js@2';

const sb = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type, x-secreto',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
};
const json = (d: unknown, status = 200) =>
  new Response(JSON.stringify(d), { status, headers: { ...CORS, 'Content-Type': 'application/json' } });

async function configuracion() {
  const { data, error } = await sb.from('push_config').select('*').eq('id', 1).single();
  if (error) throw new Error('No encuentro push_config (¿ya corriste el paso 24?): ' + error.message);
  if (data.vapid_publica && data.vapid_privada) return data;
  const k = webpush.generateVAPIDKeys();
  await sb.from('push_config').update({ vapid_publica: k.publicKey, vapid_privada: k.privateKey })
    .eq('id', 1).is('vapid_publica', null);
  const { data: d2, error: e2 } = await sb.from('push_config').select('*').eq('id', 1).single();
  if (e2) throw e2;
  return d2;
}

// ---------- Firebase (app de Android) ----------
type Aviso = { titulo?: string; cuerpo?: string; url?: string; tag?: string };
const b64url = (b: Uint8Array) => btoa(String.fromCharCode(...b)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
let acceso = { token: '', vence: 0 };
async function tokenGoogle(cuenta: { client_email: string; private_key: string }) {
  if (acceso.vence > Date.now() + 60_000) return acceso.token;
  const ahora = Math.floor(Date.now() / 1000);
  const parte = (o: unknown) => b64url(new TextEncoder().encode(JSON.stringify(o)));
  const sinFirma = parte({ alg: 'RS256', typ: 'JWT' }) + '.' + parte({
    iss: cuenta.client_email, scope: 'https://www.googleapis.com/auth/firebase.messaging',
    aud: 'https://oauth2.googleapis.com/token', iat: ahora, exp: ahora + 3600,
  });
  const der = Uint8Array.from(atob(cuenta.private_key.replace(/-----[^-]+-----/g, '').replace(/\s/g, '')), (c) => c.charCodeAt(0));
  const llave = await crypto.subtle.importKey('pkcs8', der, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['sign']);
  const firma = new Uint8Array(await crypto.subtle.sign('RSASSA-PKCS1-v1_5', llave, new TextEncoder().encode(sinFirma)));
  const r = await fetch('https://oauth2.googleapis.com/token', {
    method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, signal: AbortSignal.timeout(8000),
    body: new URLSearchParams({ grant_type: 'urn:ietf:params:oauth:grant-type:jwt-bearer', assertion: sinFirma + '.' + b64url(firma) }),
  });
  const j = await r.json();
  if (!j.access_token) throw new Error('Google no aceptó la llave de Firebase: ' + (j.error_description ?? j.error ?? r.status));
  acceso = { token: j.access_token, vence: Date.now() + (j.expires_in ?? 3600) * 1000 };
  return acceso.token;
}
async function enviarApp(token: string, a: Aviso) {
  const crudo = Deno.env.get('FCM_CUENTA');
  if (!crudo) throw new Error('Falta el secreto FCM_CUENTA en Supabase');
  const cuenta = JSON.parse(crudo);
  const r = await fetch(`https://fcm.googleapis.com/v1/projects/${cuenta.project_id}/messages:send`, {
    method: 'POST', signal: AbortSignal.timeout(8000),
    headers: { Authorization: `Bearer ${await tokenGoogle(cuenta)}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: {
      token,
      notification: { title: a.titulo || 'Modelorama', body: a.cuerpo || '' },
      data: { url: a.url || 'panel.html#autorizaciones' },
      android: { priority: 'HIGH', ttl: '900s', notification: { channel_id: 'autorizaciones', tag: a.tag || undefined,
        sound: 'default', default_vibrate_timings: true, notification_priority: 'PRIORITY_MAX' } },
    } }),
  });
  if (r.ok) return;
  const texto = await r.text();
  // Solo se borra cuando Firebase dice que esa instalación ya no existe
  throw Object.assign(new Error(`Firebase ${r.status}: ${texto.slice(0, 250)}`), { statusCode: texto.includes('UNREGISTERED') ? 410 : 0 });
}

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: CORS });
  try {
    const body = await req.json().catch(() => ({}));
    const cfg = await configuracion();

    // El panel pide la llave pública para activar las notificaciones
    if (body.accion === 'llave') return json({ ok: true, llave: cfg.vapid_publica });

    if (body.accion !== 'enviar') return json({ ok: false, motivo: 'accion_no_valida' }, 400);
    if (req.headers.get('x-secreto') !== cfg.secreto) return json({ ok: false, motivo: 'no_autorizado' }, 401);

    webpush.setVapidDetails('mailto:avisos@modelorama.mx', cfg.vapid_publica, cfg.vapid_privada);
    const { data: subs, error } = await sb.from('suscripciones_push').select('*');
    if (error) throw error;
    const mensaje = JSON.stringify({ titulo: body.titulo, cuerpo: body.cuerpo, url: body.url, tag: body.tag });
    let enviados = 0;
    // Todos a la vez: si un celular tarda o falla, no retrasa a los demás
    await Promise.all((subs ?? []).map(async (s) => {
      try {
        if (s.endpoint.startsWith('fcm:')) await enviarApp(s.endpoint.slice(4), body);
        else {
          await webpush.sendNotification({ endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } },
            mensaje, { TTL: 900, urgency: 'high' });
        }
        enviados++;
        await sb.from('suscripciones_push').update({ ultimo_envio: new Date().toISOString(), ultimo_error: null })
          .eq('endpoint', s.endpoint);
      } catch (e) {
        const codigo = (e as { statusCode?: number }).statusCode;
        if (codigo === 404 || codigo === 410) {
          await sb.from('suscripciones_push').delete().eq('endpoint', s.endpoint);   // ese celular ya no existe
        } else {
          const txt = String((e as { body?: string }).body ?? (e as Error).message ?? e).slice(0, 300);
          await sb.from('suscripciones_push').update({ ultimo_error: txt }).eq('endpoint', s.endpoint);
        }
      }
    }));
    return json({ ok: true, enviados, celulares: (subs ?? []).length });
  } catch (e) {
    return json({ ok: false, motivo: String((e as Error).message ?? e) }, 500);
  }
});
