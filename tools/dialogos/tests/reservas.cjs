// node --test tools/dialogos/tests/reservas.cjs
// Cada prueba usa un perfil temporal sin conexión. La sala se simula en memoria.
const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const cache = path.join(require('node:os').homedir(), '.cache');
const runtime = path.join(cache, 'codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const { chromium } = require(process.env.PLAYWRIGHT_PATH || (fs.existsSync(runtime) ? runtime : 'playwright'));
const documento = path.resolve(__dirname, '../DIALOGOS-PARA-REVISION.html');
const editar = key => '[data-editar="' + key + '"]';
const primera = '060.texto.0', segunda = '060.texto.1';
const cuerpo = '#edicion-texto';
const boton = '#edicion-guardar';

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

async function contexto(t) {
  const ctx = await browser.newContext({ offline: true, serviceWorkers: 'block' });
  const errores = [];
  ctx.setDefaultTimeout(10000);
  ctx.on('page', p => p.on('pageerror', e => errores.push(e.message)));
  t.after(async () => { await ctx.close(); assert.deepEqual(errores, []); });
  return { ctx, errores };
}

async function autor(p, nombre) {
  await p.click('#nombre');
  await p.fill('#autor', nombre);
  await p.click('#aceptar');
  await p.locator('#perfil').waitFor({ state: 'hidden' });
}

async function guardar(p) {
  await p.click(boton);
  await p.locator('#edicion').waitFor({ state: 'detached' });
}

test('file: dos autores editan líneas distintas de la misma ficha a la vez', async t => {
  const { ctx, errores } = await contexto(t);
  ctx.on('request', r => { if (/^https?:/.test(r.url())) errores.push(r.url()); });
  const a = await ctx.newPage(), b = await ctx.newPage();
  const url = pathToFileURL(documento).href + '#f060';
  await Promise.all([a.goto(url), b.goto(url)]);
  await autor(a, 'Inés');
  await autor(b, 'Bruno');
  const uno = '¡Sujeta el farol, que se mueve!';
  const dos = 'Esta cinta la corté de mi carrete.';
  await Promise.all([a.click(editar(primera)), b.click(editar(segunda))]);
  await Promise.all([a.fill(cuerpo, uno), b.fill(cuerpo, dos)]);
  await Promise.all([
    a.locator(editar(segunda)).filter({ hasText: 'Bruno está editando' }).waitFor({ state: 'attached' }),
    b.locator(editar(primera)).filter({ hasText: 'Inés está editando' }).waitFor({ state: 'attached' })
  ]);
  assert.equal(await a.inputValue(cuerpo), uno);
  assert.equal(await b.inputValue(cuerpo), dos);
  await Promise.all([guardar(a), guardar(b)]);
  for (const p of [a, b]) {
    await p.waitForFunction(() => document.querySelector('#cantidad').textContent === '2');
    for (const [key, texto, nombre] of [[primera, uno, 'Inés'], [segunda, dos, 'Bruno']]) {
      const campo = p.locator('#f060 .campo').filter({ has: p.locator(editar(key)) });
      assert.equal(await campo.locator('.propuesta .contenido').textContent(), texto);
      assert.ok((await campo.locator('.firma').textContent()).includes(nombre));
      assert.equal(await campo.locator('button small').count(), 0);
    }
  }
});

// Solo se cambia la marca de sala que activa el generador de la versión compartida.
// Las llamadas son las de la aplicación publicada, interceptadas antes de salir de Chromium.
async function salaSimulada(ctx, errores) {
  const inicio = 'https://sala.test/';
  const html = fs.readFileSync(documento, 'utf8').replace('window.__SALA__=false;', 'window.__SALA__=true;');
  assert.ok(html.includes('window.__SALA__=true;'));
  const sala = {
    inicio, caida: false, intentosFallidos: 0, escrituras: [], rev: 1, reserva: null,
    historia: [{ key: primera, value: 'Una propuesta anterior.', rev: 1, author: 'Ada', at: Date.now() }]
  };
  await ctx.route('**/*', async ruta => {
    const req = ruta.request();
    if (req.url() === inicio && req.method() === 'GET')
      return ruta.fulfill({ contentType: 'text/html; charset=utf-8', body: html });
    if (req.url() !== inicio + 'api/sala' || req.method() !== 'POST' ||
        req.headers()['x-revision'] !== '1' || req.headers().cookie || req.headers().authorization) {
      errores.push('Petición imprevista al abrir la sala de prueba.');
      return ruta.abort();
    }
    const b = req.postDataJSON();
    if (sala.caida) {
      if (b.op === 'guardar') sala.intentosFallidos++;
      return ruta.abort('internetdisconnected');
    }
    const responder = (json, status = 200) => ruta.fulfill({ status, json });
    const anterior = sala.historia[0];
    const salida = entradas => responder({ rev: sala.rev, entradas, owner: false,
      reservas: sala.reserva ? [sala.reserva] : [], usuarios: [] });
    switch (b.op) {
      case 'sync':
        if (sala.rev === b.desde) await new Promise(listo => setTimeout(listo, 100));
        if (sala.caida) return ruta.abort('internetdisconnected');
        return salida(sala.historia[0].rev > b.desde ? [sala.historia[0]] : []);
      case 'historial': return responder({ entradas: sala.historia });
      case 'presencia': return salida([]);
      case 'reservar':
        if (sala.reserva && sala.reserva.session !== b.session)
          return responder({ error: 'La reserva anterior sigue vigente.' }, 409);
        sala.reserva = { session: b.session, key: b.key, author: b.author, until: Date.now() + 45000 };
        sala.rev++;
        return salida([]);
      case 'guardar': {
        const [e] = b.ediciones;
        if (e.base !== anterior.rev) return responder({ error: 'El texto cambió.', actual: anterior }, 409);
        sala.escrituras.push(e);
        sala.reserva = null;
        const nueva = { key: e.key, value: e.value, rev: ++sala.rev, author: b.author, at: Date.now() };
        sala.historia.unshift(nueva);
        return salida([nueva]);
      }
      default:
        errores.push('Operación inesperada en la sala simulada.');
        return ruta.abort();
    }
  });
  return sala;
}

async function borrador(p) {
  return p.evaluate(key => {
    const item = Object.keys(localStorage).find(k => k.startsWith('elbosque.borrador.') && k.endsWith('.' + key));
    return item ? JSON.parse(localStorage.getItem(item)) : null;
  }, primera);
}

for (const conflicto of [false, true]) {
  test('caída con el editor abierto y recarga ' + (conflicto ? 'con revisión ajena' : 'sin cambios ajenos'), async t => {
    const { ctx, errores } = await contexto(t);
    const sala = await salaSimulada(ctx, errores);
    const p = await ctx.newPage();
    await p.goto(sala.inicio + '#f060');
    await p.waitForSelector('#conexion[data-estado="conectado"]');
    await autor(p, 'Inés');
    await p.click(editar(primera));
    assert.equal(await p.inputValue(cuerpo), 'Una propuesta anterior.');
    sala.caida = true;
    const propuesta = 'Sujeta bien el farol.\n¿Me ayudas, por favor?';
    await p.fill(cuerpo, propuesta);
    await p.click(boton);
    await p.waitForSelector('#conexion[data-estado="sin conexión"]');
    await p.waitForSelector('#edicion .ed-error:not(:empty)');
    assert.equal(await p.inputValue(cuerpo), propuesta);
    assert.equal(await p.isEnabled(boton), true);
    assert.equal(sala.intentosFallidos, 1);
    assert.equal(sala.escrituras.length, 0);
    const local = await borrador(p);
    assert.equal(local.value, propuesta);
    assert.equal(local.base.rev, 1);

    // Volvemos a servir el documento aunque la API siga caída. La reserva de la
    // pestaña anterior caduca sin esperar sus 45 segundos en tiempo real.
    await p.reload();
    await p.waitForSelector('#conexion[data-estado="sin conexión"]');
    assert.deepEqual(await borrador(p), local);
    sala.reserva = null;
    if (conflicto) sala.historia.unshift({ key: primera, rev: ++sala.rev, value: 'Revisión de otra persona.',
      author: 'Mora', at: Date.now() });
    const baseVigente = sala.historia[0].rev;
    sala.caida = false;
    await p.waitForSelector('#conexion[data-estado="conectado"]');
    await p.click(editar(primera));
    assert.equal(await p.inputValue(cuerpo), propuesta);
    assert.equal(await p.innerText('#edicion-nota'), 'Borrador recuperado de este dispositivo.');
    if (conflicto) {
      assert.equal(await p.isEnabled(boton), false);
      assert.equal(await p.innerText('.ed-remoto'), 'Revisión de otra persona.');
      await p.click('#edicion-conservar');
      assert.equal(await p.inputValue(cuerpo), propuesta);
    }
    assert.equal(sala.escrituras.length, 0);
    await guardar(p);
    assert.deepEqual(sala.escrituras, [{ key: primera, value: propuesta, base: baseVigente }]);
    assert.equal(await borrador(p), null);
    assert.equal(await p.locator('#f060 .propuesta .contenido').textContent(), propuesta);
  });
}
