'use strict';
// Puente seguro entre la página de la caja y el programa de Windows.
const { contextBridge, ipcRenderer } = require('electron');

// Base de datos local (etapa 2a). Son llamadas inmediatas (sincrónicas) para que
// la caja guarde igual que antes con localStorage: cuando regresa, ya está en el disco.
const llamar = (canal, ...a) => { try { return ipcRenderer.sendSync(canal, ...a); } catch (e) { return { ok: false, error: String(e && e.message || e) }; } };

contextBridge.exposeInMainWorld('cajaApp', {
  programa: true,
  // Imprime lo que la página deja listo para imprimir (#ticket) directo en la impresora, sin ventana.
  imprimir: escpos => ipcRenderer.invoke('imprimir', escpos || null),
  // Impresoras de Windows (versión 1.5.0): lista, predefinir y prueba directa
  impresoras: () => ipcRenderer.invoke('impresoras'),
  impresoraGuardar: (nombre, forma) => llamar('impresora-guardar', String(nombre || ''), String(forma || '')),
  impresoraPrueba: (nombre, papel, forma) => ipcRenderer.invoke('impresora-prueba', String(nombre || ''), Number(papel) || 58, String(forma || '')),
  // Cámara de la caja (versión 1.11.0). dvrFoto NO espera respuesta: nunca detiene el cobro.
  dvrFoto: meta => { try { ipcRenderer.send('dvr-foto', meta || {}); } catch (e) {} },
  dvrPendientes: () => ipcRenderer.invoke('dvr-pendientes'),
  dvrLeer: nombre => ipcRenderer.invoke('dvr-leer', String(nombre || '')),
  dvrSubida: nombre => ipcRenderer.invoke('dvr-subida', String(nombre || '')),
  // 1.18.0: datos del DVR escritos en el panel (Configuración → Cámaras). dvrEstado nunca trae la contraseña.
  dvrEstado: () => ipcRenderer.invoke('dvr-estado'),
  dvrAplicar: (datos, version, cajaId) => ipcRenderer.invoke('dvr-aplicar', datos || {}, Number(version) || 0, Number(cajaId) || 0),
  dvrProbar: numero => ipcRenderer.invoke('dvr-probar', Number(numero) || 0),
  // Avisos de fallas (versión 1.16.0). NO espera respuesta: nunca detiene el cobro.
  falla: d => {
    try {
      const o = {};
      for (const k of ['parte', 'nombre', 'texto', 'codigo', 'operacion', 'tienda', 'caja']) if (d && d[k] != null) o[k] = String(d[k]).slice(0, 600);
      if (d && d.pila) o.pila = String(d.pila).slice(0, 8000);
      ipcRenderer.send('falla', o);
    } catch (e) {}
  },
  db: {
    estado: () => llamar('db-estado'),          // { ok, motor, error }
    todo: () => llamar('db-todo'),              // { ok, datos: {clave: valor} }
    guardar: (k, v) => llamar('db-guardar', String(k), String(v)),
    borrar: k => llamar('db-borrar', String(k))
  }
});
