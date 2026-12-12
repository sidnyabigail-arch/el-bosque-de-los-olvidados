// node --test tools/dialogos/tests/acceso.cjs
// Portada real y sala simulada en Chromium offline. Se interceptan todas las peticiones.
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

const origen = 'https://lector.invalid/';
const destino = origen + 'api/sala';
const claveFicticia = 'ejemplo-local+1';
const portada = fs.readFileSync(path.join(__dirname, '../public/index.html'), 'utf8');
let browser;
before(async () => { browser = await chromium.launch({ headless: true, executablePath: ejecutable() }); });
after(async () => { await browser?.close(); });

async function abrir(t, conSesion = false) {
  const ctx = await browser.newContext({ offline: true, serviceWorkers: 'block' });
  const peticiones = [], errores = [];
  t.after(async () => { await ctx.close(); assert.deepEqual(errores, []); });
  const p = await ctx.newPage();
  p.setDefaultTimeout(4000);
  p.on('pageerror', e => errores.push(e.message));
  p.on('console', m => { if (m.text().includes('ejemplo-local')) errores.push('Clave impresa en consola'); });
  await p.addInitScript(() => {
    const enviar = window.fetch.bind(window);
    window.fetch = (...args) => {
      if (location.hash) throw Error('La clave sigue en la URL al iniciar la petición');
      return enviar(...args);
    };
  });
  if (conSesion) await ctx.addCookies([{ url: origen, name: 'sesion_ejemplo', value: 'prueba', httpOnly: true, secure: true }]);
  await ctx.route('**/*', async ruta => {
    const r = ruta.request();
    const cabeceras = await r.allHeaders();
    if (cabeceras.referer || r.url().includes('ejemplo-local')) errores.push('Fuga por URL o Referer');
    if (r.url() === origen && r.method() === 'GET') {
      return ruta.fulfill({ contentType: 'text/html; charset=utf-8', body: portada });
    }
    if (r.url() === destino && r.method() === 'GET') {
      peticiones.push('lectura');
      return ruta.fulfill({ contentType: 'text/html', body: '<h1>Sala de prueba</h1>' });
    }
    if (r.url() !== destino || r.method() !== 'POST') {
      errores.push('Destino o método inesperado');
      return ruta.abort();
    }
    if (cabeceras['x-revision'] !== '1' || cabeceras['content-type'] !== 'application/json')
      errores.push('Cabeceras incorrectas en la portada');
    const dato = r.postDataJSON();
    peticiones.push(dato);
    if (dato.op === 'sesion' && cabeceras.cookie === 'sesion_ejemplo=prueba' ||
        dato.op === 'login' && dato.clave === claveFicticia) {
      return ruta.fulfill({ json: { ok: true } });
    }
    if (dato.clave === 'sin-red') return ruta.abort();
    if (dato.clave === 'esperar') return ruta.fulfill({ status: 429, json: { error: 'Límite' } });
    return ruta.fulfill({ status: 401, json: { error: 'No mostrar el valor reflejado ejemplo-local' } });
  });
  return { p, peticiones };
}

test('invitación en fragmento, solicitud sin URL sensible y entrada directa en la sala', async t => {
  const { p, peticiones } = await abrir(t);
  await p.goto(origen + '#clave=' + encodeURIComponent(claveFicticia));
  await p.waitForURL(destino);
  assert.deepEqual(peticiones, [{ op: 'login', clave: claveFicticia }, 'lectura']);
  assert.equal(await p.evaluate(() => localStorage.length + sessionStorage.length), 0);
});

test('sesión vigente por cookie HttpOnly sin necesidad de volver a pegar la clave', async t => {
  const { p, peticiones } = await abrir(t, true);
  await p.goto(origen);
  await p.waitForURL(destino);
  assert.deepEqual(peticiones, [{ op: 'sesion' }, 'lectura']);
});

test('sin invitación no se solicita el guion, el rechazo retira la clave y los errores permiten reintentar', async t => {
  const { p, peticiones } = await abrir(t);
  await Promise.all([p.waitForResponse(destino), p.goto(origen)]);
  assert.equal(await p.innerText('#aviso'), '');
  assert.deepEqual(peticiones, [{ op: 'sesion' }]);
  await p.goto(origen + '#clave=ejemplo-local-invalida');
  await p.waitForSelector('#aviso.error');
  assert.equal(p.url(), origen);
  assert.equal(await p.inputValue('#clave'), '');
  assert.ok(!await p.evaluate(() => document.body.innerHTML.includes('ejemplo-local') ||
    localStorage.length || sessionStorage.length));
  assert.equal(await p.locator('article,#panorama,#main').count(), 0);
  await p.fill('#clave', 'https://otra.invalid/sin-clave');
  await p.click('#entrar');
  assert.equal(peticiones.length, 2);
  for (const [valor, texto] of [['esperar', 'intentos'], ['sin-red', 'conectar']]) {
    await p.fill('#clave', valor);
    await p.press('#clave', 'Enter');
    await p.waitForFunction(s => document.querySelector('#aviso').textContent.includes(s), texto);
    assert.ok(await p.isEnabled('#entrar'));
  }
  assert.ok(!peticiones.includes('lectura'));
  await p.fill('#clave', claveFicticia);
  await p.press('#clave', 'Enter');
  await p.waitForURL(destino);
  assert.deepEqual(peticiones.slice(-2), [{ op: 'login', clave: claveFicticia }, 'lectura']);
});

test('portapapeles opcional, enlace pegado y acceso manual en ambos temas y en pantallas estrechas', async t => {
  const { p, peticiones } = await abrir(t);
  await Promise.all([p.waitForResponse(destino), p.goto(origen)]);
  for (const colorScheme of ['light', 'dark']) {
    await p.emulateMedia({ colorScheme });
    for (const width of [320, 390, 1160]) {
      await p.setViewportSize({ width, height: 795 });
      assert.equal(await p.evaluate(() => document.body.scrollWidth), width);
      assert.equal(await p.evaluate(() => getComputedStyle(document.documentElement).colorScheme), colorScheme);
    }
  }
  await p.evaluate(() => Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
    readText: async () => { throw Error('Denegado'); }
  } }));
  await p.click('#pegar');
  assert.match(await p.innerText('#aviso'), /dispositivo/);
  assert.equal(await p.evaluate(() => document.activeElement.id), 'clave');
  await p.evaluate(texto => Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
    readText: async () => texto
  } }), origen + '#clave=' + encodeURIComponent(claveFicticia));
  await p.click('#pegar');
  assert.equal(await p.inputValue('#clave'), claveFicticia);
  assert.equal(await p.getAttribute('#clave', 'type'), 'password');
  assert.deepEqual(peticiones, [{ op: 'sesion' }]);
  await p.click('#entrar');
  await p.waitForURL(destino);
  assert.deepEqual(peticiones.slice(1), [{ op: 'login', clave: claveFicticia }, 'lectura']);
});
