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
  db: {
    estado: () => llamar('db-estado'),          // { ok, motor, error }
    todo: () => llamar('db-todo'),              // { ok, datos: {clave: valor} }
    guardar: (k, v) => llamar('db-guardar', String(k), String(v)),
    borrar: k => llamar('db-borrar', String(k))
  }
});
