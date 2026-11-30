'use strict';
// Puente seguro entre la página de la caja y el programa de Windows.
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('cajaApp', {
  programa: true,
  // Imprime lo que la página deja listo para imprimir (#ticket) directo en la impresora, sin ventana.
  imprimir: () => ipcRenderer.invoke('imprimir')
});
