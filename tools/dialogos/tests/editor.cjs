// node tools/dialogos/tests/editor.cjs
// No usa el HTML generado, una sala, partidas ni credenciales.
const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const home = require('node:os').homedir();
const cache = path.join(home, '.cache');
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
const pagina = `<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>${leer('tema.js')}</script>
<script>window.temaInicial=document.documentElement.dataset.theme</script>
<style>
*{box-sizing:border-box}body{background:var(--paper);color:var(--ink);font:16px/1.55 system-ui}
button{border:0;border-radius:6px}form{display:grid;grid-template-columns:repeat(5,1fr)}
${leer('tema.css')}
${leer('editar.css')}
</style></head><body>
<header><div class="top-actions"><button id="tema" hidden></button></div></header>
<button id="abrir">Editar</button>
<script>${leer('revision.js')}</script><script>${leer('editar.js')}</script>
</body></html>`;

// Estas funciones se instalan en el documento aislado de cada prueba.
function simular() {
  const key = '001.texto.0';
  const entrada = (rev, value, campo = key) => ({ key: campo, value, rev,
    author: 'Nara <img src=error>', at: Date.UTC(2026, 11, 10, 12) });
  const prueba = window.prueba = { entrada, envios: [], borradores: [], cancelaciones: 0, modo: 'normal' };
  const ctx = {
    key, num: '001', titulo: 'La carta que encontró el camino', etiqueta: 'Texto de Pip',
    original: 'La luz del farol sigue encendida.', actual: entrada(3, 'El farol sigue encendido.'),
    autor: 'equipo', maximo: 140,
    guardar: async (value, rev) => {
      prueba.envios.push({ value, rev });
      if (prueba.modo === 'sin red') throw new Error('Sin conexión');
      if (prueba.modo === 'conflicto') throw Object.assign(new Error('Versión nueva'),
        { actual: entrada(7, 'El porche ya está iluminado.') });
      if (prueba.modo === 'espera') return new Promise(resolve => { prueba.responder = resolve; });
      return entrada(rev + 1, value);
    },
    cancelar: () => { prueba.cancelaciones++; },
    borrador: v => prueba.borradores.push(v),
    historial: async () => [ctx.actual, entrada(1, '<img src=error onerror="alert()">')]
  };
  prueba.abrir = opciones => Edicion.abrir({ ...ctx, ...opciones });
  document.getElementById('abrir').onclick = () => prueba.abrir();
}

let navegador;
before(async () => { navegador = await chromium.launch({ executablePath: ejecutable(), headless: true }); });
after(async () => { await navegador?.close(); });

async function montar(t, movil = false) {
  const contexto = await navegador.newContext({
    colorScheme: movil ? 'dark' : 'light', offline: true, hasTouch: movil, isMobile: movil,
    viewport: movil ? { width: 375, height: 812 } : { width: 1240, height: 900 }
  });
  const errores = [];
  t.after(async () => { await contexto.close(); assert.deepEqual(errores, []); });
  const p = await contexto.newPage();
  p.setDefaultTimeout(4000);
  p.on('pageerror', e => errores.push(e.message));
  // Un origen sintético permite probar localStorage y la recarga sin levantar un servidor.
  await p.route('https://lector.test/', r => r.fulfill({ contentType: 'text/html; charset=utf-8', body: pagina }));
  await p.goto('https://lector.test/');
  await p.evaluate(simular);
  await p.click('#abrir');
  return { p, texto: p.locator('#edicion-texto'), guardar: p.locator('#edicion-guardar'),
    cancelar: p.locator('#edicion-cancelar') };
}

test('edición, comparación segura, historial, restauración y foco de vuelta al lector', async t => {
  const { p, texto, guardar } = await montar(t);
  assert.equal(await p.evaluate(() => Edicion.activa), '001.texto.0');
  assert.equal(await p.evaluate(() => prueba.abrir()), false);
  assert.equal(await p.evaluate(() => document.activeElement.id), 'edicion-texto');
  assert.equal(await texto.inputValue(), 'El farol sigue encendido.');
  assert(await guardar.isDisabled());
  const propuesta = 'El farol de Pip ilumina el camino.\n<img src=x onerror=alert()>';
  await texto.fill(propuesta);
  assert.equal(await p.evaluate(() => prueba.borradores.at(-1)), propuesta);
  assert.equal(await p.locator('#edicion .propuesta .contenido').textContent(), propuesta);
  assert(await p.locator('#edicion ins').count());
  assert(await p.locator('#edicion del').count());
  await p.locator('#edicion summary').click();
  assert.equal(await p.locator('#edicion ol li').count(), 2);
  assert.match(await p.locator('#edicion ol li').first().textContent(), /Revisión 3/);
  assert.equal(await p.locator('#edicion img').count(), 0);
  await p.click('#edicion-restaurar');
  assert.equal(await texto.inputValue(), 'La luz del farol sigue encendida.');
  assert.equal(await p.evaluate(() => prueba.envios.length), 0);
  await p.click('#edicion-recuperar');
  assert.equal(await texto.inputValue(), propuesta);
  await guardar.click();
  assert.deepEqual(await p.evaluate(() => prueba.envios), [{ value: propuesta, rev: 3 }]);
  assert.equal(await p.evaluate(() => Edicion.activa), null);
  assert.equal(await p.evaluate(() => prueba.cancelaciones), 0);
  assert.equal(await p.evaluate(() => document.activeElement.id), 'abrir');
});

test('ignora otros campos y revisiones antiguas, conserva dos borradores y permite reintentar', async t => {
  const { p, texto, guardar } = await montar(t);
  await texto.fill('Mi borrador');
  await p.evaluate(() => {
    Edicion.actualizar(prueba.entrada(8, 'Otra ficha', '002.nota'));
    Edicion.actualizar(prueba.entrada(2, 'Pasada'));
  });
  assert(await guardar.isEnabled());
  for (const rev of [4, 5]) {
    await p.evaluate(n => Edicion.actualizar(prueba.entrada(n, 'Texto remoto ' + n)), rev);
    assert(await guardar.isDisabled());
    await p.click('#edicion-usar');
    assert.equal(await texto.inputValue(), 'Texto remoto ' + rev);
    assert(await guardar.isDisabled());
    if (rev === 4) await texto.fill('Segunda idea');
  }
  await p.click('#edicion-recuperar');
  assert.equal(await texto.inputValue(), 'Segunda idea');
  await p.click('#edicion-recuperar');
  assert.equal(await texto.inputValue(), 'Mi borrador');
  await p.evaluate(() => { prueba.modo = 'sin red'; });
  await guardar.click();
  assert.equal(await p.locator('.ed-error').textContent(), 'Sin conexión');
  assert.equal(await p.evaluate(() => prueba.envios.at(-1).rev), 5);
  await p.evaluate(() => { prueba.modo = 'conflicto'; });
  await guardar.click();
  assert(await guardar.isDisabled());
  assert.equal(await texto.inputValue(), 'Mi borrador');
  assert.equal(await p.locator('.ed-remoto').textContent(), 'El porche ya está iluminado.');
  await p.click('#edicion-conservar');
  await p.evaluate(() => { prueba.modo = 'normal'; });
  await guardar.click();
  assert.deepEqual(await p.evaluate(() => prueba.envios.at(-1)), { value: 'Mi borrador', rev: 7 });
  assert.equal(await p.evaluate(() => Edicion.activa), null);
});

test('una respuesta tardía no descarta una revisión posterior ni permite doble envío', async t => {
  const { p, texto, guardar, cancelar } = await montar(t);
  await texto.fill('Mi versión');
  await p.evaluate(() => { prueba.modo = 'espera'; });
  await guardar.click();
  assert(await cancelar.isDisabled());
  assert(await guardar.isDisabled());
  await p.keyboard.press('Escape');
  assert.equal(await p.evaluate(() => Edicion.activa), '001.texto.0');
  await p.evaluate(() => {
    Edicion.actualizar(prueba.entrada(5, 'Más reciente'));
    prueba.responder(prueba.entrada(4, 'Mi versión'));
  });
  assert(await guardar.isDisabled());
  assert.equal(await texto.inputValue(), 'Mi versión');
  await p.click('#edicion-conservar');
  await p.evaluate(() => { prueba.modo = 'normal'; });
  await guardar.click();
  assert.deepEqual(await p.evaluate(() => prueba.envios.map(e => e.rev)), [3, 5]);
});

test('cancelar, Escape, borrador vacío, supresión, notas y límites Unicode', async t => {
  const { p, texto, guardar, cancelar } = await montar(t);
  await cancelar.click();
  await p.evaluate(() => prueba.abrir({ inicial: '', actual: null }));
  assert.equal(await texto.inputValue(), '');
  assert(await guardar.isEnabled());
  await guardar.click();
  assert.deepEqual(await p.evaluate(() => prueba.envios), [{ value: '', rev: 0 }]);
  await p.evaluate(() => prueba.abrir({ original: '', actual: null, maximo: 2, key: '001.nota' }));
  assert(await guardar.isDisabled());
  await texto.fill('🌻🍄');
  assert(await guardar.isEnabled());
  await texto.fill('🌻🍄🍂');
  assert(await guardar.isDisabled());
  await texto.fill('  ');
  assert(await guardar.isDisabled());
  await p.keyboard.press('Escape');
  assert.equal(await p.evaluate(() => Edicion.activa), null);
  for (const campo of ['001.nota', '001.agregar']) {
    await p.evaluate(key => prueba.abrir({ original: '', actual: prueba.entrada(4, 'Texto añadido', key), key }), campo);
    assert(await guardar.isDisabled());
    await p.click('#edicion-restaurar');
    assert.equal(await texto.inputValue(), '');
    assert(await guardar.isEnabled());
    await guardar.click();
    assert.deepEqual(await p.evaluate(() => prueba.envios.at(-1)), { value: '', rev: 4 });
  }
  await p.evaluate(() => prueba.abrir());
  await p.evaluate(() => Edicion.cerrar());
  assert.equal(await p.evaluate(() => prueba.cancelaciones), 3);
});

test('el tema respeta el sistema, la elección, la impresión y el almacenamiento bloqueado', async t => {
  const { p, cancelar } = await montar(t);
  await cancelar.click();
  assert.equal(await p.evaluate(() => window.temaInicial), 'light');
  await p.emulateMedia({ colorScheme: 'dark' });
  await p.waitForFunction(() => document.documentElement.dataset.theme === 'dark');
  await p.getByRole('button', { name: 'Cambiar a modo claro' }).focus();
  await p.keyboard.press('Enter');
  await p.reload();
  assert.equal(await p.evaluate(() => window.temaInicial), 'light');
  await p.click('#tema');
  await p.emulateMedia({ media: 'print' });
  assert(await p.locator('#tema').isHidden());
  assert.equal(await p.evaluate(() => getComputedStyle(document.documentElement).colorScheme), 'light');
  assert.equal(await p.evaluate(() => getComputedStyle(document.body).backgroundColor), 'rgb(255, 255, 255)');
  await p.emulateMedia({ media: 'screen' });
  await p.addInitScript(() => Object.defineProperty(window, 'localStorage', {
    get() { throw new Error('Almacenamiento bloqueado'); }
  }));
  await p.reload();
  assert.equal(await p.evaluate(() => window.temaInicial), 'dark');
  await p.click('#tema');
  assert.equal(await p.evaluate(() => document.documentElement.dataset.theme), 'light');
});

test('el editor móvil mantiene accesibles el texto, el conflicto y las acciones', async t => {
  const { p, texto, cancelar } = await montar(t, true);
  await cancelar.tap();
  await p.evaluate(() => prueba.abrir({
    titulo: 'Una ficha con un título realmente largo. '.repeat(12), etiqueta: 'Un nombre de campo extenso '.repeat(4),
    autor: 'Nombre de revisora con dos apellidos'
  }));
  await texto.fill('Texto de prueba');
  await p.evaluate(() => Edicion.actualizar(prueba.entrada(4, 'Texto de otra persona. '.repeat(30))));
  for (const [width, height] of [[320, 700], [375, 812], [640, 320], [768, 1024]]) {
    await p.setViewportSize({ width, height });
    const cabe = await p.evaluate(() => {
      const dialogo = document.querySelector('#edicion').getBoundingClientRect();
      const cajas = document.querySelectorAll('#edicion,#edicion form,.ed-cuerpo,.ed-acciones');
      return dialogo.top >= 0 && dialogo.bottom <= innerHeight + 1 && dialogo.left >= 0 && dialogo.right <= innerWidth + 1
        && Array.from(cajas).every(n => n.scrollWidth <= n.clientWidth + 1);
    });
    assert(cabe, 'Desbordamiento a ' + width + ' × ' + height);
  }
  await p.locator('#edicion-conservar').tap();
  assert.equal(await texto.inputValue(), 'Texto de prueba');
  await cancelar.tap();
  assert.equal(await p.evaluate(() => Edicion.activa), null);
});
