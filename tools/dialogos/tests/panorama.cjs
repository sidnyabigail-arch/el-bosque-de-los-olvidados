// node tools/dialogos/tests/panorama.cjs
// Lee el guion local como datos. No ejecuta la sala ni necesita red o credenciales.
const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const cache = path.join(require('node:os').homedir(), '.cache');
const runtime = path.join(cache, 'codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const { chromium } = require(process.env.PLAYWRIGHT_PATH || (fs.existsSync(runtime) ? runtime : 'playwright'));

function ejecutable() {
  if (process.env.CHROMIUM_PATH) return process.env.CHROMIUM_PATH;
  const dir = process.env.PLAYWRIGHT_BROWSERS_PATH || path.join(cache, 'ms-playwright');
  if (!fs.existsSync(dir)) return undefined;
  return fs.readdirSync(dir).filter(n => n.startsWith('chromium_headless_shell-'))
    .sort((a, b) => b.localeCompare(a, 'en', { numeric: true }))
    .map(n => path.join(dir, n, 'chrome-headless-shell-linux64/chrome-headless-shell'))
    .find(f => fs.existsSync(f));
}

const leer = nombre => fs.readFileSync(path.resolve(__dirname, '..', nombre), 'utf8');
const documento = leer('DIALOGOS-PARA-REVISION.html');
const [, t, d] = documento.match(/^const titles=(.+), data=(.+);$/m);
const titles = JSON.parse(t), data = JSON.parse(d), resumenes = JSON.parse(leer('resumenes.json'));
const primera = n => data.find(r => r.capitulo === n);
resumenes.capitulos.forEach((cap, n) => { primera(n).resumen = cap.resumen; });
const estilos = leer('plantilla.html').match(/<style>([\s\S]*?)<\/style>/)[1]
  .replace(/__([A-Z]+)_CSS__/g, (_, k) => ['TEMA', 'PANORAMA'].includes(k) ? leer(k.toLowerCase() + '.css') : '');
const cambio = (key, value, author = 'Ada', rev = 1) => ({
  key, value, author, rev, at: Date.UTC(2026, 11, 10, 14, 0, rev)
});

let browser;
before(async () => { browser = await chromium.launch({ headless: true, executablePath: ejecutable() }); });
after(async () => { await browser?.close(); });

async function montar(t, cambios = [], movil = false) {
  const ctx = await browser.newContext({
    offline: true, isMobile: movil, hasTouch: movil,
    viewport: movil ? { width: 375, height: 812 } : { width: 1280, height: 850 }
  });
  const errores = [];
  t.after(async () => { await ctx.close(); assert.deepEqual(errores, []); });
  const p = await ctx.newPage();
  p.setDefaultTimeout(4000);
  p.on('pageerror', e => errores.push(e.message));
  p.on('request', r => errores.push('Petición inesperada a ' + r.url()));
  await p.setContent('<!doctype html><html lang="es"><meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<style>' + estilos + '</style><section id="panorama" aria-label="Resumen y reparto"></section></html>');
  for (const js of ['revision.js', 'panorama.js']) await p.addScriptTag({ content: leer(js) });
  await p.evaluate(modelo => {
    window.llamadas = [];
    for (const nombre of ['ir', 'editar', 'filtrar', 'asignar']) {
      modelo[nombre] = (...args) => llamadas.push([nombre, ...args]);
    }
    window.actualizar = (cambios = modelo.cambios, autor = modelo.autor) => {
      modelo.cambios = cambios;
      modelo.autor = autor;
      Panorama.render(document.querySelector('#panorama'), modelo);
    };
    actualizar();
  }, { data, titles, resumenes, cambios, autor: 'Ada' });
  return { p, control: nombre => p.locator('[data-pan="' + nombre + '"]') };
}

test('dos mitades, quince sinopsis con los títulos del guion, continuidad y lectura sin anexo', async t => {
  const { p, control } = await montar(t);
  assert.equal(await p.locator('.pan-parte').count(), 2);
  assert.equal(await p.locator('.pan-capitulo').count(), 15);
  assert.equal(await p.locator('.pan-pistas[open]').count(), 0);
  assert.deepEqual(await p.locator('.pan-partes h2').allTextContents(), resumenes.partes.map(p => p.titulo));
  assert.deepEqual(await p.locator('.pan-sinopsis').allTextContents(), resumenes.capitulos.map(c => c.resumen));
  assert.deepEqual(await p.locator('.pan-titulo').allTextContents(),
    Array.from({ length: 15 }, (_, i) => titles[i].split(' · ')[1]));
  const totales = await p.locator('progress').evaluateAll(barras => barras.map(b => [b.value, b.max]));
  assert.deepEqual(totales, [[0, 188], [0, 233]]);
  for (const n of [1, 2]) {
    await control('pistas-parte' + n).click();
    assert.deepEqual(await p.locator('.pan-pistas').nth(n - 1).locator('li').allTextContents(),
      resumenes.partes[n - 1].continuidad);
    await control('leer-parte' + n).click();
  }
  await control('cap-14').click();
  await control('leer-cap-14').click();
  await control('sinopsis-14').click();
  assert.deepEqual(await p.evaluate(() => llamadas), [
    ['filtrar', 'parte1'], ['filtrar', 'parte2'], ['filtrar', '14'], ['editar', primera(14).num + '.resumen']
  ]);
});

test('reparto por capítulo y por mitad, sin apropiarse de capítulos ajenos ni contar estados como correcciones', async t => {
  const cambios = [cambio('001.reparto', 'Ada'), cambio('013.reparto', 'Bruno', 'Bruno'),
    cambio('048.reparto', ''), cambio('001.estado', 'revisada'), cambio('002.estado', ''),
    cambio('189.estado', 'revisada'), cambio('440.nota', 'Solo en el anexo')];
  const { p, control } = await montar(t, cambios);
  assert.deepEqual(await p.locator('progress').evaluateAll(bs => bs.map(b => b.value)), [1, 1]);
  assert.deepEqual(await p.locator('.pan-total-cambios').allTextContents(), ['0 correcciones', '0 correcciones']);
  assert.equal(await p.locator('.pan-recientes').count(), 0);
  assert.equal(await control('cap-1').locator('.pan-asignado').innerText(), 'Bruno');
  assert.equal(await control('soltar-cap-1').count(), 0);
  assert.equal(await control('tomar-cap-1').count(), 0);
  for (const id of ['tomar-parte1', 'soltar-parte1', 'tomar-parte2', 'soltar-cap-0', 'cap-2', 'tomar-cap-2']) {
    await control(id).click();
  }
  assert.deepEqual(await p.evaluate(() => llamadas), [
    ['asignar', [2, 3, 4], true], ['asignar', [0], false],
    ['asignar', [5, 6, 7, 8, 9, 10, 11, 12, 13, 14], true], ['asignar', [0], false], ['asignar', [2], true]
  ]);
  await p.evaluate(() => actualizar(undefined, ''));
  assert.equal(await p.locator('[data-pan^="soltar-"]').count(), 0);
});

test('últimas correcciones por mitad, autor, fecha, salto, edición y actualización con la lectura abierta', async t => {
  const cambios = [cambio('001.resumen', 'Nueva sinopsis', 'Iris', 1), cambio('001.texto.0', 'Texto corregido', 'Ada', 4),
    cambio('002.momento', 'Otro título', 'Luz', 2), cambio('003.nota', 'Una nota', 'Manuel', 3),
    cambio('189.accion', 'Acción nueva', 'Mara', 5), cambio('001.estado', 'revisada', 'Iris', 6)];
  const { p, control } = await montar(t, cambios);
  const recientes = p.locator('.pan-recientes');
  assert.deepEqual(await p.locator('.pan-total-cambios').allTextContents(), ['4 correcciones', '1 corrección']);
  assert.deepEqual(await recientes.first().locator('.pan-autor').allTextContents(), ['Prólogo · Ada', 'Prólogo · Manuel', 'Prólogo · Luz']);
  assert.deepEqual(await recientes.last().locator('.pan-autor').allTextContents(), ['Capítulo 5 · Mara']);
  assert.equal(await p.locator('.pan-sinopsis').first().innerText(), 'Nueva sinopsis');
  assert.equal(await p.locator('.pan-relato').first().innerText(), resumenes.partes[0].relato);
  assert.equal(await p.locator('.pan-cambio').count(), 4);
  assert.equal(await p.locator('.pan-cambio .pan-comparar ins').first().innerText(), 'Texto corregido');
  for (const id of ['reciente-189.accion', 'ir-003.nota', 'editar-001.texto.0', 'sinopsis-0']) await control(id).click();
  assert.deepEqual(await p.evaluate(() => llamadas), [
    ['ir', '189'], ['ir', '003'], ['editar', '001.texto.0'], ['editar', '001.resumen']
  ]);
  for (const id of ['ultimas-parte2', 'pistas-parte1', 'cap-0', 'cap-1']) await control(id).click();
  cambios.push(cambio('013.agregar', 'Una aportación reciente', 'Alicia', 8));
  await p.evaluate(lista => actualizar(lista), cambios);
  assert.equal(await p.evaluate(() => document.activeElement.dataset.pan), 'cap-1');
  assert.deepEqual(await p.locator('details[open]').evaluateAll(els => els.map(d => d.dataset.grupo)),
    ['pistas-parte1', 'ultimas-parte1', 'cap-1']);
  assert.equal(await recientes.first().locator('.pan-autor').first().innerText(), 'Capítulo 1 · Alicia');
  assert.equal(await p.locator('.pan-cambio').count(), 1);
  assert.equal(await recientes.first().locator('li').count(), 3);
  assert.equal(await recientes.first().locator('.pan-total-cambios').innerText(), '5 correcciones');
});

test('móvil táctil, temas, propuestas largas, supresión, saltos y texto sin interpretar HTML', async t => {
  const cambios = [cambio('001.nota', '<img src=x onerror=alert(1)>', '<b>Ada</b>', 4),
    cambio('003.accion', '', 'Sol', 3), cambio('001.resumen', 'X'.repeat(8000), 'Luz', 2),
    cambio('001.voz.0', 'Narradora'), cambio('001.reparto', 'N'.repeat(40))];
  const { p, control } = await montar(t, cambios, true);
  assert.equal(await p.locator('#panorama img, #panorama .pan-autor b').count(), 0);
  assert.match(await p.locator('.pan-recientes li p').first().innerText(), /<img/);
  assert.match(await p.locator('.pan-comparar .vacio').allTextContents().then(a => a.join(' ')), /Suprimir este texto/);
  assert.ok((await p.locator('.pan-recientes li p').last().innerText()).length < 115);
  await control('reciente-003.accion').tap();
  assert.deepEqual(await p.evaluate(() => llamadas), [['ir', '003']]);
  for (const tema of ['light', 'dark']) {
    await p.evaluate(valor => { document.documentElement.dataset.theme = valor; }, tema);
    for (const width of [320, 375, 620, 621, 760, 861, 1440]) {
      await p.setViewportSize({ width, height: 840 });
      const ancho = await p.evaluate(() => ({
        ancho: document.documentElement.scrollWidth,
        desbordes: [...document.querySelectorAll('#panorama *')]
          .filter(el => el.clientWidth && el.scrollWidth > el.clientWidth + 3).map(el => el.className)
      }));
      assert.deepEqual(ancho, { ancho: width, desbordes: [] }, tema + ' a ' + width + ' px');
    }
  }
});

test('la lectura revisada agrupa tres escenas recientes en orden de ficha, conserva el relato y refleja bajas', async t => {
  const base = [cambio('001.resumen', 'Sinopsis escrita a mano.', 'Autora', 30),
    cambio('002.nota', 'Nota de trabajo', 'Autora', 31), cambio('003.estado', 'revisada', 'Autora', 32)];
  const { p, control } = await montar(t, base);
  const panel = p.locator('.pan-vigente');
  assert.equal(await panel.count(), 0);
  const cambios = [
    ...base, cambio('001.momento', 'Una escena anterior', 'Autora', 1),
    cambio('005.texto.0', '', 'Autora', 3),
    cambio('002.texto.1', '¿Todavía llueve?', 'Autora', 5),
    cambio('002.voz.1', 'Alma', 'Autora', 6),
    cambio('004.momento', 'Junto a la ventana', 'Autora', 9),
    cambio('004.accion', 'Mira hacia el río.', 'Autora', 10)
  ];
  await p.evaluate(lista => actualizar(lista), cambios);
  assert.equal(await panel.locator('h4').textContent(), 'En la versión revisada');
  assert.deepEqual(await panel.locator('button').allTextContents(), ['Ficha 002', 'Ficha 004', 'Ficha 005']);
  assert.deepEqual(await panel.locator('p').allTextContents(), [
    'Alma · ¿Todavía llueve?', 'Junto a la ventana · Mira hacia el río.',
    data.find(r => r.num === '005').lineas[0][0] + ' · Intervención suprimida'
  ]);
  assert.doesNotMatch(await panel.innerText(), /Autora|Nota de trabajo|Sinopsis escrita|Una escena anterior|Junto a la campanilla/);
  assert.equal(await panel.locator('ins,del,.pan-autor').count(), 0);
  await control('vigente-004').click();
  assert.deepEqual(await p.evaluate(() => llamadas), [['ir', '004']]);
  await p.evaluate(lista => actualizar(lista), [...base, cambio('002.voz.1', 'Otra voz'),
    cambio('003.agregar', 'Pip · <b>¡Ven!</b>'), cambio('004.accion', '')]);
  assert.equal(await panel.locator('p').first().textContent(), 'Otra voz · ' + data[1].lineas[1][1]);
  assert.match(await panel.innerText(), /Diálogo añadido · Pip · <b>¡Ven!<\/b>/);
  assert.equal(await panel.locator('b').count(), 0);
  assert.match(await panel.innerText(), /Acción suprimida/);
  await p.evaluate(lista => actualizar(lista), base);
  assert.equal(await panel.count(), 0);
  assert.equal(await p.locator('.pan-sinopsis').first().textContent(), 'Sinopsis escrita a mano.');
  await p.evaluate(() => actualizar([]));
  assert.equal(await p.locator('.pan-sinopsis').first().textContent(), resumenes.capitulos[0].resumen);
});
