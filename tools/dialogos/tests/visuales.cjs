// node --test tools/dialogos/tests/visuales.cjs
// Comprueba la copia portátil y los WebP del proyecto sin servidor ni perfil persistente.
const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const cache = path.join(require('node:os').homedir(), '.cache');
const runtime = path.join(cache, 'codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const { chromium } = require(process.env.PLAYWRIGHT_PATH || (fs.existsSync(runtime) ? runtime : 'playwright'));
const documento = pathToFileURL(path.resolve(__dirname, '../DIALOGOS-PARA-REVISION.html')).href;

function ejecutable() {
  if (process.env.CHROMIUM_PATH) return process.env.CHROMIUM_PATH;
  const dir = process.env.PLAYWRIGHT_BROWSERS_PATH || path.join(cache, 'ms-playwright');
  if (!fs.existsSync(dir)) return undefined;
  return fs.readdirSync(dir).filter(n => n.startsWith('chromium_headless_shell-'))
    .sort((a, b) => b.localeCompare(a, 'en', { numeric: true }))
    .map(n => path.join(dir, n, 'chrome-headless-shell-linux64/chrome-headless-shell'))
    .find(f => fs.existsSync(f));
}

let browser;
before(async () => { browser = await chromium.launch({ executablePath: ejecutable(), headless: true }); });
after(async () => { await browser?.close(); });

const huella = datos => createHash('sha256').update(datos).digest('hex');
const original = id => huella(fs.readFileSync(path.join(__dirname, '../visuales', id + '.webp')));
const indice = require('../visuales/indice.json').fichas;

async function comprobarFiltro(p) {
  const ids = () => p.locator('article').evaluateAll(lista => lista.map(f => f.id.slice(1)));
  const campana = await ids();
  const ayudas = campana.filter(num => Object.hasOwn(indice, num));
  const capitulo = await p.evaluate(() => data.filter(f => f.capitulo === 4).map(f => f.num));
  assert.equal(await p.locator('#kind option[value="visual"]').innerText(), 'Con ayuda visual');
  await p.selectOption('#kind', 'visual');
  assert.deepEqual(await ids(), ayudas);
  await p.selectOption('#chapter', '4');
  assert.deepEqual(await ids(), ayudas.filter(num => capitulo.includes(num)));
  await p.fill('#q', 'Ficha 127');
  assert.deepEqual(await ids(), ['127']);
  await p.selectOption('#chapter', '2');
  assert.deepEqual(await ids(), []);
  await p.fill('#q', 'Ficha 093');
  assert.deepEqual(await ids(), [], 'La ficha 093 no tiene referencia visual');
  await p.fill('#q', 'Ficha 095');
  assert.deepEqual(await ids(), ['095']);
  await p.click('#filters button[type="reset"]');
  await p.waitForFunction(n => document.querySelectorAll('article').length === n, campana.length);
  assert.deepEqual(await ids(), campana);
  for (const campo of ['#kind', '#chapter', '#q']) assert.equal(await p.inputValue(campo), '');
}

async function comprobarVista(visor, ...ids) {
  await visor.waitFor();
  const fotos = visor.locator('.vv-hoja img:visible');
  await fotos.first().waitFor();
  const archivos = await fotos.evaluateAll(lista => Promise.all(lista.map(async img => {
    await img.decode();
    const caja = img.getBoundingClientRect();
    return { alt: img.alt.trim(), src: img.currentSrc, ancho: caja.width, alto: caja.height,
      visible: img.checkVisibility({ opacityProperty: true, visibilityProperty: true }) };
  })));
  assert.equal(archivos.length, ids.length, 'Vistas de ' + ids.join(' y '));
  for (const [i, foto] of archivos.entries()) {
    assert(foto.visible && foto.ancho > 0 && foto.alto > 0, ids[i] + ' está oculta');
    assert(foto.alt && !/\.webp$/i.test(foto.alt), 'Falta una descripción de ' + ids[i]);
    assert(foto.src.startsWith('data:image/webp;base64,'), ids[i] + ' no está en el HTML portátil');
    assert.equal(huella(Buffer.from(foto.src.split(',')[1], 'base64')), original(ids[i]), 'Imagen de ' + ids[i]);
  }
  const desborde = await visor.evaluate(d => {
    const caja = d.getBoundingClientRect();
    if (caja.left < -1 || caja.right > innerWidth + 1 || caja.top < -1 || caja.bottom > innerHeight + 1)
      return 'El visor sale de la ventana';
    for (const el of [document.documentElement, d, ...d.querySelectorAll('.vv-hoja, button')])
      if (el.scrollWidth > el.clientWidth + 1) return el.outerHTML.slice(0, 75);
    return '';
  });
  assert.equal(desborde, '', 'Desbordamiento en ' + ids.join(' y ') + ' · ' + desborde);
}

for (const [width, height, colorScheme] of [[1366, 768, 'light'], [320, 700, 'dark']]) {
  test('visor local a ' + width + ' px · filtros, mapas, pliegos y edición en ' + colorScheme, { timeout: 90000 }, async t => {
    const movil = width < 520;
    const ctx = await browser.newContext({ viewport: { width, height }, colorScheme,
      hasTouch: movil, isMobile: movil, offline: true });
    const errores = [];
    t.after(async () => { await ctx.close(); assert.deepEqual(errores, []); });
    const p = await ctx.newPage();
    p.setDefaultTimeout(7000);
    p.on('pageerror', e => errores.push(e.message));
    p.on('request', r => { if (!/^(file|about|data|blob):/.test(r.url())) errores.push(r.url()); });
    const pulsar = el => movil ? el.tap() : el.click();
    const visor = p.locator('dialog#visor-visual[open]');
    const boton = num => p.locator('#f' + num + ' button[data-visual="' + num + '"]');
    const elegir = texto => pulsar(visor.locator('button').filter({ hasText: texto }));
    async function cerrar(escape = false) {
      if (escape) await p.keyboard.press('Escape');
      else await pulsar(visor.getByRole('button', { name: /cerrar/i }));
      await visor.waitFor({ state: 'hidden' });
    }

    await p.goto(documento);
    await p.waitForSelector('#conexion[data-estado="local"]');
    assert.equal(await p.locator('html').getAttribute('data-theme'), colorScheme);
    await p.locator('#f001').waitFor();
    assert.equal(await p.locator('#f001 [data-visual]').count(), 0);
    await comprobarFiltro(p);
    await pulsar(boton('235'));
    await comprobarVista(visor, 'ficha-guardia-eira');
    await cerrar();
    await pulsar(boton('039'));
    await comprobarVista(visor, 'mora-con-nombres');
    await cerrar();
    await pulsar(boton('095'));
    await comprobarVista(visor, 'mora-sin-nombres');
    await elegir(/antes|anterior/i);
    await comprobarVista(visor, 'mora-con-nombres');
    await cerrar(true);

    await pulsar(boton('127'));
    for (const [i, nombre] of ['Habitantes', 'Rutas', 'Campanas'].entries()) {
      await elegir(nombre);
      await comprobarVista(visor, 'Registro0' + (i + 1) + 'a', 'Registro0' + (i + 1) + 'b');
    }
    await elegir(/captura|en el juego/i);
    await comprobarVista(visor, '127-habitantes');
    await cerrar();

    await pulsar(p.locator('#nombre'));
    await p.fill('#autor', 'Inés');
    await pulsar(p.locator('#aceptar'));
    await p.locator('#perfil').waitFor({ state: 'hidden' });
    const key = '095.texto.1';
    await pulsar(p.locator('#f095 [data-editar="' + key + '"]'));
    const texto = p.locator('#edicion-texto');
    const propuesta = '¿Pip y Elio?\n¡Déjame mirar en el plano!';
    await texto.fill(propuesta);
    const leerBorrador = () => p.evaluate(k => Object.entries(localStorage)
      .find(([id]) => id.startsWith('elbosque.borrador.') && id.endsWith('.' + k))?.[1], key);
    const guardado = await leerBorrador();
    assert.equal(JSON.parse(guardado).value, propuesta);
    for (const escape of [true, false]) {
      await pulsar(p.locator('#edicion button[data-visual="095"]'));
      await comprobarVista(visor, 'mora-sin-nombres');
      await elegir(/antes|anterior/i);
      await comprobarVista(visor, 'mora-con-nombres');
      await cerrar(escape);
      assert(await p.locator('dialog#edicion[open]').isVisible());
      assert.equal(await p.evaluate(() => Edicion.activa), key);
      assert.equal(await texto.inputValue(), propuesta);
      assert.equal(await leerBorrador(), guardado);
      assert(await p.locator('#edicion-guardar').isEnabled());
    }
    await pulsar(p.locator('#edicion-cancelar'));
    await p.locator('#edicion').waitFor({ state: 'hidden' });
    assert.equal(await leerBorrador(), undefined);

    await pulsar(p.locator('#f127 [data-editar="127.texto.3"]'));
    await pulsar(p.locator('#edicion button[data-visual="127"]'));
    await comprobarVista(visor, 'Registro02a', 'Registro02b');
    assert.equal(await visor.locator('.vv-opciones button[aria-pressed="true"]').innerText(), 'Rutas');
    await cerrar();
    assert.equal(await p.evaluate(() => Edicion.activa), '127.texto.3');
    await pulsar(p.locator('#edicion-cancelar'));
    await p.locator('#edicion').waitFor({ state: 'hidden' });
  });
}
