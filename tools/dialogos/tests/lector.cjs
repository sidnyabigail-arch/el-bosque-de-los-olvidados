// node --test tools/dialogos/tests/lector.cjs
// Prueba la entrega file://, sin servidor, capturas ni perfil persistente.
const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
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

async function comprobarAncho(p, limite) {
  const { ancho, campos } = await p.evaluate(() => ({
    ancho: document.documentElement.scrollWidth,
    campos: [...document.querySelectorAll('#filters input, #filters select, #filters button')]
      .map(el => [el.id || 'limpiar', el.clientWidth])
  }));
  assert.ok(ancho <= limite, 'Desbordamiento a ' + limite + ' px, ancho real ' + ancho);
  assert.equal(campos.length, 5);
  for (const [id, w] of campos)
    assert.ok(w >= (id === 'q' ? 135 : 72), id + ' mide ' + w + ' px en una ventana de ' + limite + ' px');
}

async function comprobarGrupo(p, cantidad) {
  const fichas = await p.locator('article').evaluateAll(articulos =>
    articulos.map(a => [a.id.slice(1), a.querySelector('aside a')?.hash]));
  assert.equal(fichas.length, cantidad);
  assert.ok((await p.innerText('#count')).startsWith(cantidad + ' '));
  const ids = fichas.map(([id]) => id);
  assert.equal(new Set(ids).size, cantidad, 'Hay identificadores de ficha repetidos');
  for (const [id, ancla] of fichas) assert.equal(ancla, '#f' + id);
  return ids;
}

async function comprobarDestino(p, num) {
  await p.waitForURL(documento + '#f' + num);
  // Esperar el desplazamiento real del lector, también al cambiar solo el fragmento.
  await p.waitForFunction(id => {
    const top = document.getElementById('f' + id)?.getBoundingClientRect().top;
    const barra = Math.max(0, document.querySelector('nav').getBoundingClientRect().bottom);
    return top >= barra - 1 && top < innerHeight - 30;
  }, num);
  assert.equal(await p.inputValue('#chapter'), num === '440' ? '99' : '');
}

for (const [width, height] of [[1366, 768], [375, 812]]) {
  test('lector a ' + width + ' px · filtros, voces, campaña, anexo y enlaces directos', { timeout: 90000 }, async t => {
    const movil = width < 520;
    const ctx = await browser.newContext({ viewport: { width, height }, hasTouch: movil, isMobile: movil, offline: true });
    const p = await ctx.newPage();
    const errores = [];
    t.after(async () => { await ctx.close(); assert.deepEqual(errores, []); });
    p.setDefaultTimeout(8000);
    p.on('pageerror', e => errores.push(e.message));
    p.on('request', req => { if (!/^(file|about|data|blob):/.test(req.url())) errores.push(req.url()); });
    const ids = () => p.locator('article').evaluateAll(lista => lista.map(a => a.id.slice(1)));
    const filtrar = (campo, valor) => p.selectOption('#' + campo, valor);
    const buscar = texto => p.fill('#q', texto);
    await p.goto(documento);
    await p.waitForSelector('#conexion[data-estado="local"]');
    const campana = await comprobarGrupo(p, 421);
    const voces = await p.evaluate(() => data.filter(r => r.capitulo !== 99)
      .map(r => [r.num, r.lineas.map(([a]) => a.split(' · ')[0])]));
    await comprobarAncho(p, width);

    async function limpiar() {
      await p.click('#filters button[type=reset]');
      await p.waitForFunction(n => !location.hash && document.querySelectorAll('article').length === n, campana.length);
      assert.ok(await p.locator('#filters input, #filters select').evaluateAll(lista => lista.every(el => !el.value)));
      assert.deepEqual(await ids(), campana);
    }

    await buscar('¿Resistió lo que protegí?');
    const conTildes = await ids();
    await buscar('  ¿RESISTIO LO QUE PROTEGI?  ');
    assert.deepEqual(await ids(), conTildes);
    await filtrar('chapter', '2');
    await filtrar('actor', 'Mora');
    await filtrar('kind', 'Conversación');
    assert.deepEqual(await ids(), ['092', '093']);
    await comprobarAncho(p, width);
    await p.click('#f093 aside a');
    await p.waitForURL(documento + '#f093');
    await filtrar('kind', 'Corto');
    assert.deepEqual(await ids(), []);
    assert.ok(await p.locator('.empty').isVisible());
    await limpiar();
    for (const consulta of ['093', 'Ficha 093']) {
      await buscar(consulta);
      assert.deepEqual(await ids(), ['093']);
    }
    await buscar('');
    for (const [persona, papel] of [
      ['Elio', 'Voz de Elio'], ['Lira', 'Lira y Brumo'], ['Brumo', 'Lira y Brumo'],
      ['Maestra de las mechas', 'Maestra'], ['Mora', 'Mora en la grabación'],
      ['Brumo', 'Eco de Brumo'], ['Eira', 'Eira en la grabación']
    ]) {
      assert.ok(voces.some(([, nombres]) => nombres.includes(papel)), 'Falta el rótulo ' + papel);
      await filtrar('actor', persona);
      const visibles = new Set(await ids());
      for (const [id, nombres] of voces) {
        if (nombres.includes(papel) || nombres.includes(persona))
          assert.ok(visibles.has(id), 'Falta la ficha ' + id + ' al filtrar por ' + persona);
      }
    }

    await filtrar('actor', '');
    await filtrar('chapter', '99');
    const anexo = await comprobarGrupo(p, 19);
    assert.ok(anexo.every(id => !campana.includes(id)));
    await buscar('la rueda seca');
    assert.ok((await ids()).includes('440'));
    await p.click('#f440 aside a');
    await p.waitForURL(documento + '#f440');
    const enlaceAnexo = p.url();
    await limpiar();
    await p.reload();
    assert.deepEqual(await ids(), campana);

    for (const [id, href] of [['093', documento + '#f093'], ['440', enlaceAnexo]]) {
      await p.goto('about:blank');
      await p.goto(href);
      await comprobarDestino(p, id);
    }
    await p.goto(documento + '#f093');
    await comprobarDestino(p, '093');
    await p.goto(enlaceAnexo);
    await comprobarDestino(p, '440');
    if (movil) {
      for (const w of [320, 520, 521, 650, 815, 831]) {
        await p.setViewportSize({ width: w, height });
        await comprobarAncho(p, w);
      }
    }
  });
}
