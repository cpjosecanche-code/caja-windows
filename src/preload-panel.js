'use strict';
// Puente del PANEL (1.18.0): lo único que puede hacer es imprimir un ticket en la impresora de la caja, sin ventana.
const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('panelApp', {
  imprimirTicket: (html, escpos) => ipcRenderer.invoke('imprimir-panel', String(html || ''), escpos || null)
});
