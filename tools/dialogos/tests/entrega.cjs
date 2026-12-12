// node --test tools/dialogos/tests/entrega.cjs
// Se trabaja con el lector file:// y contextos efímeros, sin abrir perfiles ni servicios externos.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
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

async function autor(p, nombre) {
  await p.click('#nombre');
  await p.fill('#autor', nombre);
  await p.click('#aceptar');
  await p.locator('#perfil').waitFor({ state: 'hidden' });
  assert.equal(await p.innerText('#nombre'), nombre);
}

async function abrir(browser, nombre) {
  const ctx = await browser.newContext({ offline: true, acceptDownloads: true, viewport: { width: 1280, height: 860 } });
  const p = await ctx.newPage();
  p.setDefaultTimeout(7000);
  p.on('pageerror', e => errores.push(e.message));
  p.on('request', r => {
    if (!/^(file|blob|data):/.test(r.url())) errores.push('Conexión externa inesperada');
  });
  await p.goto(documento);
  await p.waitForSelector('#conexion[data-estado="local"]');
  assert.equal(await p.innerText('#cantidad'), '0', 'Cada copia arranca con almacenamiento vacío');
  await autor(p, nombre);
  return p;
}

async function editar(p, key, valor) {
  const accion = key.endsWith('.resumen') ? '[data-pan="sinopsis-0"]' : '[data-editar="' + key + '"]';
  await p.click(accion);
  const campo = p.locator('#edicion-texto');
  const original = await campo.inputValue();
  await campo.fill(valor);
  await p.click('#edicion-guardar');
  await p.locator('#edicion').waitFor({ state: 'detached' });
  return original;
}

async function descargar(p, tipo) {
  const [archivo] = await Promise.all([
    p.waitForEvent('download'), p.click(tipo === 'json' ? '#descarga' : '#legible')
  ]);
  assert.equal(path.extname(archivo.suggestedFilename()), '.' + tipo);
  assert.equal(await archivo.failure(), null);
  // El contexto de origen sigue abierto hasta terminar las importaciones.
  const ruta = await archivo.path();
  return { ruta, texto: await fs.promises.readFile(ruta, 'utf8'), nombre: archivo.suggestedFilename() };
}

async function importar(p, archivo, tipo = 'confirm', aceptar = true) {
  await p.click('#exportar');
  const [selector] = await Promise.all([p.waitForEvent('filechooser'), p.click('#importar')]);
  const respuesta = p.waitForEvent('dialog');
  const carga = selector.setFiles(archivo);
  const d = await respuesta;
  const mensaje = d.message();
  if (aceptar) await d.accept();
  else await d.dismiss();
  await carga;
  assert.equal(d.type(), tipo);
  return mensaje;
}

const errores = [];
const propuestas = [
  ['001.texto.0', 'Una noche, bajo la lluvia, se apagó el cielo.', 'Amalia'],
  ['001.nota', 'Revisar el ritmo.\nConservar el nombre de Alma.', 'Amalia'],
  ['001.resumen', 'La primera carta llega a casa.', 'Amalia'],
  ['189.accion', 'Seguir las gotas hasta el invernadero.', 'Ángel'],
  ['419.texto.0', 'Alma, por fin estás aquí.', 'Ángel'],
  ['440.agregar', 'Voz lejana «He vuelto al molino».', 'Ángel']
];

test('entrega local con filtros, dos autores, reimportación y conflictos', { timeout: 90000 }, async t => {
  const browser = await chromium.launch({ headless: true, executablePath: ejecutable() });
  t.after(async () => { await browser.close(); assert.deepEqual(errores, []); });
  const p = await abrir(browser, 'Amalia');
  const previos = new Map();
  let archivo, paquete, md;
  const total = propuestas.length;

  await t.test('editar desde el lector y descargar ambos formatos con los tres filtros y la búsqueda activos', async () => {
    await p.click('#exportar');
    assert.ok(await p.isDisabled('#descarga') && await p.isDisabled('#legible'));
    await p.click('#cerrar');
    for (const [key, value, nombre] of propuestas) {
      if (nombre !== await p.innerText('#nombre')) await autor(p, nombre);
      if (key === '001.resumen') {
        await p.click('[data-estado="001"]');
        await p.waitForSelector('[data-estado="001"][aria-pressed="true"]');
        await p.click('#resumen');
        await p.click('[data-pan="tomar-cap-0"]');
        await p.waitForSelector('[data-pan="soltar-cap-0"]');
      } else {
        if (await p.isVisible('#panorama')) await p.click('#lectura');
        await p.selectOption('#chapter', key.startsWith('440.') ? '99' : key.startsWith('419.') ? '14' :
          key.startsWith('189.') ? '5' : '0');
      }
      previos.set(key, await editar(p, key, value));
    }
    await p.selectOption('#chapter', '2');
    await p.selectOption('#actor', 'Mora');
    await p.selectOption('#kind', 'Conversación');
    await p.fill('#q', 'Ficha 093');
    assert.deepEqual(await p.locator('article').evaluateAll(els => els.map(e => e.id)), ['f093']);
    assert.equal(await p.innerText('#cantidad'), String(total));
    await p.click('#exportar');
    assert.match(await p.innerText('#total'), /6 correcciones de todos los capítulos/);
    archivo = await descargar(p, 'json');
    md = (await descargar(p, 'md')).texto;
    paquete = JSON.parse(archivo.texto);
    await p.click('#cerrar');
  });
  if (!paquete) return;

  await t.test('ficheros reales completos, con autores, originales, notas y anexo, sin reparto ni marcas de revisión', () => {
    assert.equal(paquete.formato, 'el-bosque/revision-dialogos/1');
    assert.ok(paquete.version);
    assert.equal(paquete.cambios.length, total);
    assert.ok(md.includes('Versión ' + paquete.version + ' · ' + total + ' propuestas'));
    for (const [key, valor, nombre] of propuestas) {
      const c = paquete.cambios.find(c => c.key === key);
      assert.ok(c, key);
      assert.equal(c.value, valor);
      assert.equal(c.author, nombre);
      assert.equal(c.original, previos.get(key));
      assert.ok(c.id && c.orden && c.momento && c.rev > 0);
      assert.equal(c.fecha, new Date(c.at).toISOString());
      assert.ok(md.includes('## Ficha ' + c.num + ' · '));
      assert.ok(md.includes(nombre + ' · '));
      for (const linea of valor.split('\n')) assert.ok(md.includes('> ' + linea), key);
    }
    assert.ok(md.includes('> ' + previos.get('001.texto.0')));
    assert.ok(md.includes('### Sinopsis del capítulo') && md.includes('### Diálogos nuevos'));
    assert.doesNotMatch(md, /Marcar revisada|Asignarme este capítulo/);
    assert.deepEqual([...md.matchAll(/^## Ficha (\d{3})/gm)].map(m => m[1]), ['001', '189', '419', '440']);
  });

  // Chromium asigna a la ruta temporal un UUID sin extensión. El selector recibe los bytes
  // que descargó el lector, con el nombre real que habría visto la persona.
  const json = { name: archivo.nombre, mimeType: 'application/json', buffer: await fs.promises.readFile(archivo.ruta) };
  await t.test('importar en una copia vacía, cancelar, aceptar, recargar y volver a exportar sin duplicar', async () => {
    const q = await abrir(browser, 'Lucía');
    const cancelar = await importar(q, json, 'confirm', false);
    assert.match(cancelar, /6 cambios con tu nombre, Lucía/);
    assert.equal(await q.innerText('#cantidad'), '0');
    assert.equal(await importar(q, json), cancelar);
    await q.waitForFunction(n => document.querySelector('#cantidad').textContent === String(n), total);
    await q.reload();
    await q.waitForSelector('#conexion[data-estado="local"]');
    assert.equal(await q.innerText('#cantidad'), String(total));
    assert.equal(await q.getAttribute('[data-estado="001"]', 'aria-pressed'), 'false');
    assert.match(await importar(q, json, 'alert'), /No se encontraron cambios nuevos/);
    await q.click('#exportar');
    const copia = JSON.parse((await descargar(q, 'json')).texto);
    assert.equal(copia.cambios.length, total);
    for (const [key, valor] of propuestas) {
      const c = copia.cambios.find(c => c.key === key);
      assert.equal(c.value, valor);
      assert.equal(c.author, 'Lucía', 'La confirmación explica que el cambio se firma al importar');
      assert.equal(c.original, previos.get(key));
    }
    await q.context().close();
  });

  await t.test('conservar la propuesta previa y recibir solo los otros cinco campos', async () => {
    const q = await abrir(browser, 'Inés');
    const local = 'Otra propuesta, escrita en esta copia.';
    await editar(q, '001.texto.0', local);
    await autor(q, 'Juan');
    const aviso = await importar(q, json);
    assert.match(aviso, /5 cambios con tu nombre, Juan/);
    assert.match(aviso, /Se omiten? (?:1|un) campos? con otra propuesta[\s\S]*001\.texto\.0/);
    await q.waitForFunction(n => document.querySelector('#cantidad').textContent === String(n), total);
    await q.click('#exportar');
    const lista = JSON.parse((await descargar(q, 'json')).texto).cambios;
    assert.equal(lista.length, total);
    for (const [key, valor] of propuestas) {
      const c = lista.find(c => c.key === key), propio = key === '001.texto.0';
      assert.equal(c.value, propio ? local : valor);
      assert.equal(c.author, propio ? 'Inés' : 'Juan');
    }
    await q.context().close();
  });
});
