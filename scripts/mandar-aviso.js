// Manda UN aviso de prueba al Sentry de verdad, con el Electron de verdad (solo en GitHub Actions, ramas prueba-*).
// Lleva a propósito datos inventados en el texto y en la pila: en Sentry no deben verse.
'use strict';
const { app, net } = require('electron');
const { Avisos } = require('../src/avisos');
app.whenReady().then(async () => {
  const a = new Avisos({ carpeta: require('fs').mkdtempSync(require('path').join(require('os').tmpdir(), 'avisos-')), version: require('../package.json').version, canal: 'prueba',
    enviar: (u, o) => net.fetch(u, o), sistema: require('os').release(), origen: () => ({ tienda: 'Armado del instalador', caja: 'GitHub' }) });
  const e = new Error('El cliente JUAN INVENTADO tel 9810000000');
  a.capturar({ parte: 'prueba', nombre: e.name, texto: e.message, pila: e.stack, codigo: 'ARMADO' });
  const t = Date.now();
  while (!a.enviados && Date.now() - t < 20000) await new Promise(r => setTimeout(r, 200));
  console.log(a.resumen());
  app.exit(a.enviados ? 0 : 1);
});
