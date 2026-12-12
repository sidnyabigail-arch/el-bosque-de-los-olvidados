// node --test tools/dialogos/tests/local.cjs
// El perfil temporal del navegador parte vacío. Se prueba el HTML de entrega tal cual, sin servidor.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const cache = path.join(require('node:os').homedir(), '.cache');
const runtime = path.join(cache, 'codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const { chromium } = require(process.env.PLAYWRIGHT_PATH || (fs.existsSync(runtime) ? runtime : 'playwright'));
const archivo = pathToFileURL(path.resolve(__dirname, '../DIALOGOS-PARA-REVISION.html')).href;

function ejecutable() {
  if (process.env.CHROMIUM_PATH) return process.env.CHROMIUM_PATH;
  const dir = process.env.PLAYWRIGHT_BROWSERS_PATH || path.join(cache, 'ms-playwright');
  if (!fs.existsSync(dir)) return undefined;
  return fs.readdirSync(dir).filter(n => n.startsWith('chromium_headless_shell-'))
    .sort((a, b) => b.localeCompare(a, 'en', { numeric: true }))
    .map(n => path.join(dir, n, 'chrome-headless-shell-linux64/chrome-headless-shell'))
    .find(f => fs.existsSync(f));
}

test('dos pestañas locales editan, restauran y reabren el documento sin conexión', async t => {
  const browser = await chromium.launch({ executablePath: ejecutable(), headless: true });
  t.after(() => browser.close());
  const ctx = await browser.newContext({ offline: true, viewport: { width: 1366, height: 870 } });
  const errores = [];
  ctx.on('request', r => { if (/^https?:/.test(r.url())) errores.push(r.url()); });
  async function abrir(nombre) {
    const p = await ctx.newPage();
    p.setDefaultTimeout(7000);
    p.on('pageerror', e => errores.push(e.message));
    await p.goto(archivo + '#f060');
    await p.waitForSelector('#conexion[data-estado="local"]');
    assert.equal(await p.locator('#invitar').isVisible(), false);
    if (nombre) {
      await p.click('#nombre');
      await p.fill('#autor', nombre);
      await p.click('#aceptar');
      await p.waitForSelector('#perfil', { state: 'hidden' });
    }
    return p;
  }
  async function guardar(p, valor) {
    if (valor === null) await p.click('#edicion-restaurar');
    else await p.fill('#edicion-texto', valor);
    await p.click('#edicion-guardar');
    await p.waitForSelector('#edicion', { state: 'detached' });
  }
  const editar = key => '[data-editar="' + key + '"]';
  const abrirCampo = (p, key) => p.click(editar(key));
  const ficha = '#f060';
  const sinopsis = 'El gato descubre una carta y una campanilla.';
  const propuesta = '¡Quieto! El farol se balancea.';
  const nota = 'Comprobar que Pip mira al gato.';
  const dialogo = 'Pip — ¿Te ayudo?\nTú — ¡Gracias!';
  const [a, b] = await Promise.all([abrir('Inés'), abrir('Bruno')]);
  await Promise.all([a.click('#resumen'), b.click('#resumen')]);
  await a.click('[data-pan="tomar-parte1"]');
  await b.waitForFunction(() => document.querySelectorAll('.pan-asignado').length === 5);
  assert.deepEqual(await b.locator('.pan-asignado').allTextContents(), Array(5).fill('Inés'));
  await a.click('[data-pan="sinopsis-0"]');
  await guardar(a, sinopsis);
  await b.locator('.pan-sinopsis').filter({ hasText: sinopsis }).first().waitFor();
  await Promise.all([a.click('[data-pan="leer-parte1"]'), b.click('[data-pan="leer-parte1"]')]);
  assert.equal(await b.inputValue('#chapter'), 'parte1');

  await abrirCampo(a, '060.texto.0');
  await b.locator(editar('060.texto.0')).filter({ hasText: 'Inés está editando' }).waitFor();
  await guardar(a, propuesta);
  await b.locator(ficha + ' .propuesta .contenido').filter({ hasText: propuesta }).waitFor();
  await b.click('[data-estado="060"]');
  await a.waitForSelector('[data-estado="060"][aria-pressed="true"]');

  for (const [key, valor] of [['060.nota', nota], ['060.agregar', dialogo]]) {
    await abrirCampo(a, key);
    await guardar(a, valor);
    await b.locator(ficha + ' .propuesta .contenido').filter({ hasText: valor }).waitFor();
    await abrirCampo(b, key);
    assert.equal(await b.inputValue('#edicion-texto'), valor);
    await guardar(b, null);
    await a.locator(ficha + ' .extras ' + editar(key)).waitFor();
  }
  await Promise.all([a.close(), b.close()]);

  const vuelta = await abrir();
  await vuelta.locator(ficha + ' .propuesta .contenido').filter({ hasText: propuesta }).waitFor();
  assert.equal(await vuelta.locator(ficha + ' .original del').count() > 0, true);
  assert.equal(await vuelta.locator(ficha + ' .propuesta ins').count() > 0, true);
  assert.equal(await vuelta.locator('[data-estado="060"]').getAttribute('aria-pressed'), 'true');
  assert.equal(await vuelta.locator('#cantidad').textContent(), '2');
  for (const [key, valor] of [['060.nota', nota], ['060.agregar', dialogo]]) {
    await abrirCampo(vuelta, key);
    assert.equal(await vuelta.inputValue('#edicion-texto'), '');
    await vuelta.locator('.ed-historial summary').click();
    await vuelta.locator('.ed-historial li').filter({ hasText: valor }).waitFor();
    assert.deepEqual(await vuelta.locator('.ed-historial li p').allTextContents(), ['Sin texto', valor]);
    await vuelta.click('#edicion-cancelar');
    await vuelta.waitForSelector('#edicion', { state: 'detached' });
  }
  await vuelta.click('#resumen');
  await vuelta.locator('.pan-sinopsis').filter({ hasText: sinopsis }).first().waitFor();
  assert.equal(await vuelta.locator('.pan-asignado').count(), 5);

  await vuelta.click('#exportar');
  const [fichero] = await Promise.all([vuelta.waitForEvent('download'), vuelta.click('#descarga')]);
  const json = JSON.parse(fs.readFileSync(await fichero.path(), 'utf8'));
  assert.deepEqual(json.cambios.map(c => c.key).sort(), ['001.resumen', '060.texto.0']);
  assert.equal(json.cambios.find(c => c.key === '060.texto.0').value, propuesta);
  assert.equal(json.cambios.find(c => c.key === '001.resumen').value, sinopsis);
  assert.deepEqual(errores, []);
});
