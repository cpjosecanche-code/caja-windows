// Los archivos los entrega Cloudflare directo. Aquí solo llega lo que no es un archivo: "/" y el checador.
const CHECADOR = 'https://jzcmrayjrasehkqjuqbw.supabase.co/functions/v1/checador';

export default {
  async fetch(peticion, env) {
    const url = new URL(peticion.url);

    // Checadores ZKTeco (ADMS) → función "checador" de Supabase (en Netlify era caja/_redirects)
    if (url.pathname.startsWith('/iclock/')) {
      return fetch(new Request(CHECADOR + url.pathname + url.search, peticion));
    }

    // La dirección sola abre la caja, como en Netlify
    if (url.pathname === '/') {
      return env.ASSETS.fetch(new Request(new URL('/index.html' + url.search, url), peticion));
    }
    return new Response('No encontrado', { status: 404, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
  }
};
