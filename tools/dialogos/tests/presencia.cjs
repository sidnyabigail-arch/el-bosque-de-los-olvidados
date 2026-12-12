// node --test tools/dialogos/tests/presencia.cjs
// Editor, barra, cursores y presencia reales. Chromium sin red, API y directo simulados.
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

// Doble del transporte inmediatamente antes del cifrado. Conservamos el receptor
// tras cerrar para poder reproducir la llegada tardía de un mensaje.
function transporte() {
  window.Directo = { crear({ session, recibir, estado }) {
    const qa = window.qa = { session, recibir, conectado: false, envios: [], ediciones: [], renovaciones: 0 };
    function iniciar() {
      if (!qa.conectado) { qa.conectado = true; estado(true); }
    }
    function cerrar() {
      if (qa.conectado) { qa.conectado = false; estado(false); }
    }
    return { iniciar, cerrar, renovar() { qa.renovaciones++; cerrar(); iniciar(); },
      async enviar(dato) { qa.envios.push(structuredClone(dato)); return qa.conectado; } };
  } };
}

function registrarEdicion() {
  const real = window.Presencia;
  window.Presencia = { crear(opciones) {
    const vivo = real.crear(opciones);
    return { ...vivo, edicion(...args) { window.qa.ediciones.push(args); return vivo.edicion(...args); } };
  } };
}

const origen = 'https://lector.invalid/';
const key = '060.texto.0';
const lapiz = '[data-editar="' + key + '"]';
const frase = '#f060 .frase > .valor';
const leer = nombre => fs.readFileSync(path.join(__dirname, '..', nombre), 'utf8');
const ficha = { num: '060', id: 'prueba', capitulo: 2, tipo: 'Diálogo', escena: 'Plaza',
  orden: '02.01.01', momento: 'La plaza', accion: 'Habla con Pip.', despues: '',
  lineas: [['Pip', '¿Ves aquella casa?']] };
const html = leer('plantilla.html').replace('window.__SALA__=false;', 'window.__SALA__=true;')
  .replace('__VERSION__', 'prueba').replace('__TITLES__', '{"2":"Valdara"}')
  .replace('__DATA__', JSON.stringify([ficha]))
  .replace('__RESUMENES__', '{"capitulos":{"2":{"resumen":"La plaza"}},"partes":[]}')
  .replace(/__([A-Z]+)_(JS|CSS)__/g, (_, nombre, ext) => {
    if (nombre === 'DIRECTO') return '(' + transporte + ')();';
    const codigo = leer(nombre.toLowerCase() + '.' + ext.toLowerCase());
    return nombre === 'PRESENCIA' ? codigo + '\n;(' + registrarEdicion + ')();' : codigo;
  })
  .replace('__INDICE_VISUAL__', '{"fichas":{},"mini":{}}')
  .replace('__IMAGENES_LOCALES__', '{}');

let browser;
before(async () => { browser = await chromium.launch({ executablePath: ejecutable(), headless: true }); });
after(async () => { await browser?.close(); });

async function abrir(t, owner = false) {
  const ctx = await browser.newContext({ offline: true, serviceWorkers: 'block' });
  const p = await ctx.newPage();
  const errores = [];
  p.setDefaultTimeout(5000);
  p.on('pageerror', e => errores.push(e.message));
  const sala = { generacion: 1, acceso: true, peticiones: [] };
  const usuarios = [{ author: 'Inés', session: 'otra', until: Date.now() + 60000 }];
  t.after(async () => {
    await ctx.close();
    assert.deepEqual(errores, []);
    // Ni el ritmo del cursor ni la escritura provisional son columnas de la sala.
    for (const b of sala.peticiones) {
      const campos = { sync: ['desde'], presencia: ['author'], historial: ['key'],
        reservar: ['author', 'key'], soltar: ['author', 'key'], salir: [] };
      assert.ok(Object.hasOwn(campos, b.op), 'Operación de BD inesperada: ' + b.op);
      assert.deepEqual(Object.keys(b).sort(), ['op', 'version', 'session', ...campos[b.op]].sort());
    }
  });
  await ctx.route('**/*', async ruta => {
    const r = ruta.request();
    if (r.url() === origen && r.method() === 'GET') {
      return ruta.fulfill({ contentType: 'text/html; charset=utf-8', body: html });
    }
    if (r.url() !== origen + 'api/sala' || r.method() !== 'POST') {
      errores.push('Petición imprevista');
      return ruta.abort();
    }
    const b = r.postDataJSON();
    sala.peticiones.push(b);
    if (b.op === 'sync' && b.desde) await new Promise(resolve => setTimeout(resolve, 75));
    if (!sala.acceso) return ruta.fulfill({ status: 401, json: { error: 'Acceso retirado' } });
    return ruta.fulfill({ json: { owner, rev: sala.generacion, generacion: sala.generacion,
      entradas: [], usuarios, reservas: [] } });
  });
  await p.goto(origen + '#f060');
  await p.waitForSelector('#compania[data-conectado="true"]');
  return { p, sala };
}

async function cursorAnonimo(p) {
  await p.waitForSelector('#compania[data-conectado="true"]');
  assert.equal(await p.locator('#perfil[open], .co-compartir, .co-aviso, #compania [role="switch"]').count(), 0);
  assert.equal(await p.getByRole('button', { name: /(?:compartir|desactivar|activar|ocultar).*(?:cursor|borrador|directo)/i }).count(), 0);
  assert.equal(await p.evaluate(() => Object.keys(localStorage).some(k =>
    k.startsWith('elbosque.directo.') || k === 'elbosque.dialogos.nombre')), false);
  await p.locator(frase).hover();
  await p.waitForFunction(k => qa.envios.some(m => m.pos?.puntero && m.pos.key === k), key);
  assert.equal(await p.locator('dialog[open]').count(), 0);
  return p.evaluate(() => qa.session);
}

test('sin nombre ni preferencias comparte el cursor al entrar y tras recargar, sin interruptores', async t => {
  const { p, sala } = await abrir(t);
  const primera = await cursorAnonimo(p);
  await p.reload();
  const segunda = await cursorAnonimo(p);
  assert.notEqual(primera, segunda);
  for (const session of [primera, segunda]) {
    assert.ok(sala.peticiones.some(b => b.op === 'presencia' && b.session === session && b.author));
  }
});

test('el editor publica el borrador en directo y lo retira al cancelar sin enviarlo a la BD', async t => {
  const { p, sala } = await abrir(t);
  await p.click(lapiz);
  await p.fill('#autor', 'Nora');
  await p.click('#aceptar');
  const valor = 'Borrador provisional 7315.\n¿Me acompañas?';
  await p.fill('#edicion-texto', valor);
  await p.waitForFunction(([k, v]) => qa.envios.some(m =>
    m.editando === k && m.pos?.key === k && m.borrador === v), [key, valor]);
  assert.deepEqual(await p.evaluate(() => qa.ediciones.at(-1)), [key, valor]);
  await p.click('#edicion-cancelar');
  await p.waitForFunction(() => qa.ediciones.at(-1)?.[0] === null &&
    qa.envios.at(-1)?.editando === null && qa.envios.at(-1)?.borrador === null);
  assert.deepEqual(await p.evaluate(() => qa.ediciones.at(-1)), [null]);
  assert.ok(sala.peticiones.some(b => b.op === 'soltar' && b.key === key));
  assert.ok(!JSON.stringify(sala.peticiones).includes('Borrador provisional 7315'));
  assert.equal(await p.textContent('#cantidad'), '0');
});

test('al rotar se retira el texto anterior y al perder acceso se ignoran incluso mensajes tardíos', async t => {
  const { p, sala } = await abrir(t, true);
  const remoto = { session: 'otra', editando: key, borrador: 'Solo en directo',
    pos: { vista: 'lectura', num: '060', key, cap: 2, x: .5, y: .5, puntero: true } };
  const recibir = m => p.evaluate(dato => qa.recibir(dato), m);
  await recibir({ ...remoto, session: 'desconocida' });
  assert.ok(!await p.isVisible('.co-borrador'));
  async function ver() {
    await recibir(remoto);
    await p.waitForSelector('.cursor-remoto');
    await p.click('.co-borrador');
    assert.equal(await p.innerText('.co-detalle[open] .co-texto'), remoto.borrador);
  }
  async function retirado() {
    assert.equal(await p.locator('.cursor-remoto, .co-detalle[open]').count(), 0);
    assert.ok(!await p.isVisible('.co-borrador'));
    assert.equal(await p.textContent('.co-texto'), '');
  }
  await ver();
  sala.generacion++;
  await p.waitForFunction(() => qa.renovaciones === 1 && qa.conectado);
  await retirado();
  await ver();
  sala.acceso = false;
  await p.waitForSelector('#conexion[data-estado="sin acceso"]');
  assert.equal(await p.evaluate(() => qa.conectado), false);
  const antes = await p.evaluate(() => qa.envios.length);
  await recibir(remoto);
  await retirado();
  await p.locator(frase).hover();
  await p.waitForTimeout(300); // Más de un intervalo de envío de puntero.
  assert.equal(await p.evaluate(() => qa.envios.length), antes);
  assert.ok(!JSON.stringify(sala.peticiones).includes(remoto.borrador));
});
