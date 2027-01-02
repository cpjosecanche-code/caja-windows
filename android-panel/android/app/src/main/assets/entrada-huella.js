// 2 ene 2027: entrar con huella O con contraseña, en una sola pantalla (la agrega la app; en el navegador no existe).
// La app lo mete en panel.html al terminar de cargar. La contraseña NUNCA se guarda: con "Salir" la sesión queda apartada
// en el celular (GUARDADA) y la huella la regresa. Si entran con contraseña, la apartada se cierra de verdad en la nube.
(function () {
  const $ = i => document.getElementById(i), SESION = 'modelorama-panel', GUARDADA = 'panel-apartada', SIN_AUTO = 'huella-sin-auto';
  if (window.__entradaHuella || !window.Capacitor || !$('vLogin') || !$('vApp') || !$('btnEntrar') || !$('btnSalir')) return;
  window.__entradaHuella = true;
  const P = (Capacitor.Plugins && Capacitor.Plugins.Candado) || Capacitor.registerPlugin('Candado');
  const lee = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const ver = i => !$(i).classList.contains('oculto');
  let activo = false, puede = false, ocupado = false, avisado = null;
  const recargar = () => { document.documentElement.style.visibility = 'hidden'; location.reload(); };

  // Aparta la sesión y enseña la entrada. Regresa true si ya no queda sesión a la vista.
  window.__apartarSesion = () => {
    try {
      const s = lee(SESION);
      if (s) { localStorage.setItem(GUARDADA, s); if (lee(GUARDADA) !== s) return false; }
      localStorage.removeItem(SESION);
      if (lee(SESION) !== null) return false;
      try { sessionStorage.setItem(SIN_AUTO, '1'); } catch (e) {}   // acaba de salir: no pedir la huella en ese momento
      setTimeout(recargar, 0); document.documentElement.style.visibility = 'hidden';
      return true;
    } catch (e) { return false; }
  };
  // Cierra en la nube una sesión apartada que ya no se va a usar (sin tocar la que está abierta)
  async function cerrarApartada() {
    const t = lee(GUARDADA); if (!t) return;
    localStorage.removeItem(GUARDADA);
    try {
      const s = JSON.parse(t), c = clienteTemporal();
      const r = await c.auth.setSession({ access_token: s.access_token, refresh_token: s.refresh_token });
      if (!r.error) await c.auth.signOut({ scope: 'local' });
    } catch (e) {}
  }
  const caja = document.createElement('div'); caja.id = 'huellaCaja'; caja.style.display = 'none';
  caja.innerHTML = '<button type="button" id="btnHuella" style="width:100%;margin-top:14px;min-height:54px">👆 Entrar con huella</button>'
    + '<div id="huellaMsg" class="suave" style="text-align:center;margin-top:6px"></div>'
    + '<div class="suave" style="text-align:center;margin-top:10px">o con tu contraseña</div>';
  $('vLogin').insertBefore(caja, $('vLogin').querySelector('label'));
  const quitar = document.createElement('button'); quitar.type = 'button'; quitar.id = 'btnQuitarHuella'; quitar.className = 'sec';
  quitar.style.cssText = 'width:100%;margin-top:10px;display:none'; quitar.textContent = 'Quitar la huella de este celular';
  $('vLogin').appendChild(quitar);

  async function conHuella() {
    if (ocupado || !lee(GUARDADA)) return;
    ocupado = true; $('huellaMsg').textContent = '';
    if (document.activeElement) document.activeElement.blur();
    try {
      const r = await P.huella();
      const s = lee(GUARDADA);
      if (r && r.ok && s) { localStorage.setItem(SESION, s); localStorage.removeItem(GUARDADA); recargar(); return; }
      $('huellaMsg').textContent = (r && r.mensaje) || 'No se leyó tu huella. Intenta otra vez o usa tu contraseña.';
    } catch (e) { $('huellaMsg').textContent = 'No se pudo usar la huella. Entra con tu contraseña.'; }
    ocupado = false;
  }
  $('btnHuella').onclick = conHuella;
  quitar.onclick = async () => {
    if (!confirm('¿Quitar la huella de este celular? Tendrás que entrar con tu contraseña.')) return;
    try { await P.quitar(); } catch (e) { return; }
    activo = false; await cerrarApartada(); pintar();
  };
  // "Salir" con la huella puesta: aparta la sesión en lugar de cerrarla. Sin huella, "Salir" es el de siempre.
  document.addEventListener('click', e => {
    if (!activo || !e.target.closest || !e.target.closest('#btnSalir') || !lee(SESION)) return;
    e.preventDefault(); e.stopImmediatePropagation();
    P.sesion({ hay: false }).catch(() => {}).then(() => { if (!window.__apartarSesion()) P.sesion({ hay: true }); });
  }, true);

  function pintar() {
    const hay = activo && puede && !!lee(GUARDADA);
    caja.style.display = hay ? '' : 'none'; quitar.style.display = activo ? '' : 'none';
    if (hay && !$('lgCorreo').value) { try { $('lgCorreo').value = JSON.parse(lee(GUARDADA)).user.email || ''; } catch (e) {} }
  }
  // La app necesita saber si hay alguien dentro: con sesión se tapa al volver; sin sesión se va directo a la entrada
  function revisar() {
    const dentro = ver('vApp'), fuera = ver('vLogin') && !lee(SESION), hay = dentro ? true : fuera ? false : null;
    if (hay !== null && hay !== avisado) { avisado = hay; P.sesion({ hay }).catch(() => { avisado = null; }); if (hay) cerrarApartada(); }
    pintar();
  }
  P.estado().then(e => {
    activo = !!e.activo; puede = !!e.puede; revisar();
    new MutationObserver(revisar).observe($('vApp'), { attributes: true, attributeFilter: ['class'] });
    new MutationObserver(revisar).observe($('vLogin'), { attributes: true, attributeFilter: ['class'] });
    let sin = false; try { sin = !!sessionStorage.getItem(SIN_AUTO); sessionStorage.removeItem(SIN_AUTO); } catch (x) {}
    if (!sin && activo && puede && lee(GUARDADA) && !lee(SESION)) setTimeout(() => { if (ver('vLogin')) conHuella(); }, 300);
  }).catch(() => {});
  P.addListener && P.addListener('activado', () => { activo = puede = true; pintar(); });
})();
