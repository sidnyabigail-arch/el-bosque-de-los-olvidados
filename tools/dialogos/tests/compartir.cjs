// node tools/dialogos/tests/compartir.cjs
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
const pagina = `<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<script>${leer('tema.js')}</script>
<style>*{box-sizing:border-box}body{font:16px/1.55 system-ui}button{border:0}
${leer('tema.css')} ${leer('compartir.css')}</style>
<button id="abrir">Compartir</button><script>${leer('compartir.js')}</script></html>`;
const previo = 'https://lector.test/#clave=INVITACION-DE-PRUEBA';
const nuevo = 'https://lector.test/#clave=RENOVADA-DE-PRUEBA';

function simular() {
  const prueba = window.prueba = { llamadas: [], copias: [] };
  const invitar = rotar => new Promise((resolve, reject) => {
    prueba.llamadas.push(rotar);
    prueba.resolver = resolve;
    prueba.fallar = texto => reject(new Error(texto));
  });
  prueba.abrir = () => Compartir.abrir({ invitar });
  document.getElementById('abrir').onclick = prueba.abrir;
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
    writeText: texto => new Promise((resolve, reject) => {
      prueba.copias.push(texto);
      prueba.copiado = resolve;
      prueba.sinPermiso = () => reject(new Error('Permiso denegado'));
    })
  } });
}

let navegador;
before(async () => { navegador = await chromium.launch({ executablePath: ejecutable(), headless: true }); });
after(async () => { await navegador?.close(); });

async function montar(t, movil = false) {
  const p = await navegador.newPage({
    offline: true, colorScheme: movil ? 'dark' : 'light', hasTouch: movil, isMobile: movil,
    viewport: movil ? { width: 375, height: 812 } : { width: 1240, height: 900 }
  });
  const errores = [];
  p.on('pageerror', e => errores.push(e.message));
  p.on('request', req => errores.push('Petición inesperada a ' + req.url()));
  t.after(async () => { await p.close(); assert.deepEqual(errores, []); });
  await p.setContent(pagina);
  await p.evaluate(simular);
  await p.click('#abrir');
  const campo = nombre => p.locator('#invitacion-' + nombre);
  const responder = url => p.evaluate(valor => prueba.resolver(valor), url);
  const llamadas = () => p.evaluate(() => prueba.llamadas);
  return { p, campo, enlace: campo('enlace'), responder, llamadas };
}

test('apertura única, enlace de solo lectura, error literal y respuesta inválida', async t => {
  const { p, campo, enlace, responder, llamadas } = await montar(t);
  assert.equal(await p.evaluate(() => prueba.abrir()), false);
  assert.equal(await p.getByRole('dialog', { name: 'Invitar a la revisión' }).count(), 1);
  assert.deepEqual(await llamadas(), [false]);
  await p.evaluate(() => prueba.fallar('Sin conexión <img src=error>'));
  assert.equal(await campo('error').textContent(), 'Sin conexión <img src=error>');
  assert.equal(await p.locator('#invitacion img').count(), 0);
  for (const invalida of ['javascript:alert(1)', 'https://usuario@lector.test/', '']) {
    await campo('reintentar').click();
    await responder(invalida);
    assert(await campo('reintentar').isVisible());
    assert(await enlace.isHidden());
    assert.equal(await enlace.inputValue(), '');
  }
  await campo('reintentar').click();
  await responder(previo);
  assert(await enlace.evaluate(n => n.readOnly));
  assert.equal(await enlace.inputValue(), previo);
  assert(!(await llamadas()).includes(true));
});

test('copia única y alternativa manual con permiso denegado o sin portapapeles', async t => {
  const { p, campo, enlace, responder } = await montar(t);
  await responder(previo);
  const copiar = campo('copiar');
  await copiar.evaluate(b => { b.click(); b.click(); });
  assert.deepEqual(await p.evaluate(() => prueba.copias), [previo]);
  assert(await campo('renovar').isDisabled());
  await p.evaluate(() => prueba.copiado());
  assert.equal(await campo('estado').textContent(), 'Enlace copiado.');
  for (const disponible of [true, false]) {
    if (!disponible) await p.evaluate(() => Object.defineProperty(navigator, 'clipboard', { value: undefined }));
    await copiar.click();
    if (disponible) await p.evaluate(() => prueba.sinPermiso());
    assert.match(await campo('estado').textContent(), /seleccionado.*Copiar/);
    assert.equal(await enlace.evaluate(n => n === document.activeElement && n.value.slice(n.selectionStart, n.selectionEnd)), previo);
    assert(await copiar.isEnabled());
  }
});

test('tras una renovación incierta el reintento solo consulta, sin volver a rotar', async t => {
  const { p, campo, enlace, responder, llamadas } = await montar(t);
  await responder(previo);
  await campo('renovar').click();
  assert.match(await campo('consecuencia').textContent(), /Todas las invitaciones anteriores/);
  assert(await campo('atras').evaluate(b => b === document.activeElement));
  await p.keyboard.press('Escape');
  assert(await campo('pregunta').isHidden());
  await campo('renovar').click();
  await campo('atras').click();
  assert.deepEqual(await llamadas(), [false]);
  await campo('renovar').click();
  await campo('confirmar').evaluate(b => { b.click(); b.click(); });
  assert.deepEqual(await llamadas(), [false, true]);
  assert.equal(await enlace.inputValue(), '');
  await p.evaluate(() => prueba.fallar('Se perdió la respuesta del servidor.'));
  assert.match(await campo('error').textContent(), /confirmar la renovación/);
  assert(await campo('copiar').isHidden());
  assert(await enlace.isHidden());
  await campo('reintentar').evaluate(b => { b.click(); b.click(); });
  assert.deepEqual(await llamadas(), [false, true, false]);
  await responder(nuevo);
  assert.equal(await enlace.inputValue(), nuevo);
  assert.deepEqual(await llamadas(), [false, true, false]);
});

test('confirmación y cierre en móvil, impresión privada y respuesta tardía', async t => {
  const { p, campo, enlace, responder, llamadas } = await montar(t, true);
  await responder(previo);
  await campo('renovar').tap();
  for (const [width, height] of [[320, 620], [375, 812], [640, 320], [1024, 768]]) {
    await p.setViewportSize({ width, height });
    assert(await p.evaluate(() => Array.from(document.querySelectorAll('#invitacion,.inv-fila,.inv-contenido'))
      .every(n => n.scrollWidth <= n.clientWidth + 1)), 'Desbordamiento a ' + width + ' px');
  }
  await campo('confirmar').tap();
  await responder(nuevo);
  assert.deepEqual(await llamadas(), [false, true]);
  assert.equal(await enlace.inputValue(), nuevo);
  assert.match(await campo('estado').textContent(), /Enlace renovado/);
  await p.emulateMedia({ media: 'print' });
  assert(await p.locator('#invitacion').isHidden());
  await p.emulateMedia({ media: 'screen' });
  await campo('cerrar').tap();
  await p.waitForSelector('#invitacion', { state: 'detached' });
  await p.tap('#abrir');
  await p.keyboard.press('Escape');
  await p.waitForSelector('#invitacion', { state: 'detached' });
  await responder(previo);
  assert.equal(await p.locator('#invitacion').count(), 0);
});
