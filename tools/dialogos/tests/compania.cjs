// node --test tools/dialogos/tests/compania.cjs
// Navegador sin red, datos simulados y ninguna sala real.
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
const leer = n => fs.readFileSync(path.resolve(__dirname, '..', n), 'utf8');
const base = leer('plantilla.html').match(/<style>([\s\S]*?)<\/style>/)[1]
  .replace(/__([A-Z]+)_CSS__/g, (_, n) => ['APP', 'TEMA'].includes(n) ? leer(n.toLowerCase() + '.css') : '');
const html = '<!doctype html><html lang="es"><meta name="viewport" content="width=device-width,initial-scale=1">' +
  '<style>' + base + leer('compania.css') + '</style>' +
  '<nav><div><div class="vistas"><button>Guion</button><button>Resumen y reparto</button><button>Cambios</button><button id="exportar">Exportar</button></div>' +
  '<div id="compania" hidden></div><form id="filters"><input id="q"><select id="chapter"><option>Toda la campaña</option></select>' +
  '<select id="actor"><option>Personajes</option></select><select id="kind"><option>Todos los tipos</option></select><button>Limpiar</button></form>' +
  '<div class="bottom">421 fichas</div></div></nav><main id="main"><div style="height:1050px"></div>' +
  '<article id="f001">Ficha 001</article><div style="height:3600px"></div></main><dialog id="editor">Edición</dialog></html>';
const pos = (num = '001', cap = 0) => ({ vista: 'lectura', num, cap, x: .12, y: .30, key: null, puntero: true });
const ana = { author: 'Ana Sol', session: 'a', pos: pos(), editando: null, borrador: null };
const luis = { author: 'Luis', session: 'b', pos: pos('113', 3), editando: '113.texto.0', borrador: 'Texto provisional' };
const enviar = (p, lista, conectado = true) =>
  p.evaluate(args => barra.actualizar(...args), [lista, conectado]);
const saltos = p => p.evaluate(() => visitas.map(p => p.num || p.vista));

async function comprobarEstado(p, conectado = true) {
  const estado = p.locator('#compania .co-estado[role="status"]');
  assert.ok(await estado.isVisible());
  assert.equal(await estado.innerText(), conectado ? 'Cursor y borrador en directo' : 'Sin conexión en directo');
  assert.ok(await estado.evaluate(el => {
    const r = el.getBoundingClientRect();
    return r.left >= 0 && r.right <= innerWidth + 1 && r.top >= 0 && r.bottom <= innerHeight &&
      el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1 &&
      el.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
  }), 'El estado debe verse completo en ' + p.viewportSize().width + ' px');
  const barra = p.locator('#compania');
  assert.equal(await barra.locator('dialog:not(.co-detalle), .co-compartir, .co-aviso, input, [role=switch], [aria-pressed]:not(.co-seguir)').count(), 0);
  assert.equal(await barra.getByRole('button', { name: /activar|ocultar|compartir|desactivar/i, includeHidden: true }).count(), 0);
}

let browser;
before(async () => { browser = await chromium.launch({ headless: true, executablePath: ejecutable() }); });
after(async () => { await browser?.close(); });

async function montar(t, movil = false) {
  const ctx = await browser.newContext({ offline: true, isMobile: movil, hasTouch: movil,
    viewport: movil ? { width: 375, height: 812 } : { width: 1366, height: 830 } });
  const errores = [];
  t.after(async () => { await ctx.close(); assert.deepEqual(errores, []); });
  const p = await ctx.newPage();
  p.on('pageerror', e => errores.push(e.message));
  p.on('request', () => errores.push('Petición de red inesperada'));
  p.setDefaultTimeout(3200);
  await p.setContent(html);
  await p.addScriptTag({ content: leer('compania.js') });
  await p.evaluate(() => {
    window.visitas = [];
    window.barra = Compania.crear({
      ir(pos) {
        visitas.push(pos);
        if (pos.num === '001') document.getElementById('f001').scrollIntoView();
        else window.scrollTo(0, 500 + Number(pos.num || 1));
      }
    });
  });
  return p;
}

test('el estado en directo aparece sin activar controles ni abrir un diálogo, incluso a solas', async t => {
  const p = await montar(t);
  await enviar(p, []);
  await comprobarEstado(p);
  assert.match(await p.innerText('#compania'), /Nadie más/);
  assert.ok(!await p.isVisible('.co-ir'));
  assert.equal(await p.locator('#compania button:visible, #compania dialog[open]').count(), 0);
  await enviar(p, [ana]);
  await comprobarEstado(p);
  await enviar(p, [ana], false);
  await comprobarEstado(p, false);
  assert.doesNotMatch(await p.innerText('#compania'), /Ana Sol|Nadie más/);
  await enviar(p, []);
  await comprobarEstado(p);
});

test('ir y seguir usan la ficha, el capítulo y la vista, sin saltos por puntero ni durante un modal', async t => {
  const p = await montar(t);
  await enviar(p, [ana]);
  assert.match(await p.innerText('.co-ubicacion'), /Prólogo · Ficha 001/);
  await p.click('.co-ir');
  assert.deepEqual(await saltos(p), ['001']);
  assert.ok(await p.evaluate(() => document.querySelector('article').getBoundingClientRect().top >=
    document.querySelector('nav').getBoundingClientRect().bottom));
  await p.click('.co-seguir');
  await p.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  for (const x of [.22, .50, .80]) await enviar(p, [{ ...ana, pos: { ...pos(), x, y: x, key: '001.texto.0' } }]);
  assert.deepEqual(await saltos(p), ['001', '001']);
  await enviar(p, [{ ...ana, pos: pos('013', 1) }]);
  await p.evaluate(() => document.querySelector('#editor').showModal());
  await enviar(p, [{ ...ana, pos: pos('048', 2) }]);
  await enviar(p, [{ ...ana, pos: pos('051', 2) }]);
  assert.deepEqual(await saltos(p), ['001', '001', '013']);
  await p.evaluate(() => document.querySelector('#editor').close());
  await p.waitForFunction(() => visitas.length === 4);
  await enviar(p, [{ ...ana, pos: { ...pos(null, 2), vista: 'resumen' } }]);
  assert.deepEqual(await saltos(p), ['001', '001', '013', '051', 'resumen']);
  await p.keyboard.press('Escape');
  assert.equal(await p.getAttribute('.co-seguir', 'aria-pressed'), 'false');
  await enviar(p, [ana]);
  assert.equal((await saltos(p)).length, 5);
  await p.click('.co-seguir');
  await p.mouse.wheel(0, 85);
  await p.waitForFunction(() => document.querySelector('.co-seguir').getAttribute('aria-pressed') === 'false');
  await enviar(p, [{ ...ana, pos: pos('409', 13) }]);
  assert.equal((await saltos(p)).length, 6);
});

test('selección por sesión, aviso de borrador, actualización segura y retirada al guardar o desconectar', async t => {
  const p = await montar(t);
  await enviar(p, [ana, luis]);
  assert.equal(await p.locator('.co-lista option').count(), 2);
  await p.selectOption('.co-lista', 'b');
  await p.click('.co-ir');
  assert.deepEqual(await saltos(p), ['113']);
  await p.click('.co-borrador');
  assert.match(await p.innerText('.co-firma'), /Luis · Cap. 3 · Ficha 113 · Diálogo 1/);
  assert.match(await p.innerText('.co-nota'), /provisional.*Sin guardar.*Solo lectura/);
  assert.equal(await p.locator('.co-detalle input,.co-detalle textarea,.co-detalle [contenteditable]').count(), 0);
  const mod = { ...luis, author: '<b>Luis</b>', borrador: '¿Dónde?\n<img src=x onerror=alert(1)>' };
  await enviar(p, [mod, ana]);
  assert.equal(await p.inputValue('.co-lista'), 'b');
  assert.equal(await p.textContent('.co-texto'), mod.borrador);
  assert.equal(await p.locator('#compania img,#compania b').count(), 0);
  await enviar(p, [{ ...luis, borrador: '' }]);
  assert.match(await p.innerText('.co-texto'), /vacío/);
  await enviar(p, [{ ...luis, borrador: null, editando: null }]);
  assert.ok(!await p.isVisible('.co-detalle'));
  assert.ok(!await p.isVisible('.co-borrador'));
  assert.equal(await p.textContent('.co-texto'), '');
  await enviar(p, [luis]);
  await p.click('.co-borrador');
  await enviar(p, [luis], false);
  assert.ok(!await p.isVisible('.co-detalle'));
  assert.equal(await p.textContent('.co-texto'), '');
  await comprobarEstado(p, false);
  assert.equal(await p.locator('#compania button:visible').count(), 0);
  await enviar(p, [{ ...ana, pos: null }]);
  assert.ok(!await p.isVisible('.co-seguir'));
  await p.evaluate(() => { barra.cerrar(); barra.cerrar(); });
  await enviar(p, [ana]);
  assert.ok(!await p.isVisible('#compania'));
  assert.equal(await p.innerHTML('#compania'), '');
});

test('dos temas, nombres largos, barra estrecha y borrador móvil con los filtros disponibles', async t => {
  const p = await montar(t, true);
  const remoto = { ...luis, author: 'M'.repeat(40), borrador: 'Z'.repeat(8000) };
  await enviar(p, [remoto, ana]);
  await p.tap('.co-seguir');
  for (const tema of ['dark', 'light']) {
    await p.evaluate(tema => { document.documentElement.dataset.theme = tema; }, tema);
    for (const width of [320, 375, 411, 580, 661, 830, 831, 1080, 1081, 1400]) {
      await p.setViewportSize({ width, height: 812 });
      const info = await p.evaluate(() => {
        const b = document.querySelector('#compania'), f = document.querySelector('#filters');
        return { ancho: document.body.scrollWidth, alto: b.offsetHeight, posicion: getComputedStyle(document.querySelector('nav')).position,
          exceso: Math.max(...[b, b.querySelector('.co-barra')].map(n => n.scrollWidth - n.clientWidth)),
          solapa: b.getBoundingClientRect().bottom > f.getBoundingClientRect().top + 1 };
      });
      assert.equal(info.ancho, width, 'Desborde a ' + width);
      assert.ok(info.exceso <= 1, 'Desborde de la barra en ' + width + ' px');
      assert.ok(!info.solapa, 'Filtros cubiertos a ' + width);
      if (width <= 600) assert.equal(info.posicion, 'static');
      if (width >= 1081) assert.ok(info.alto < 52, 'Altura en escritorio ' + info.alto);
    }
  }
  await p.setViewportSize({ width: 320, height: 600 });
  await p.tap('.co-borrador');
  assert.ok(await p.evaluate(() => {
    const b = document.querySelector('.co-texto');
    return b.scrollHeight > b.clientHeight && b.scrollWidth <= b.clientWidth;
  }));
  await p.tap('.co-cerrar');
  await p.evaluate(() => window.dispatchEvent(new Event('touchmove')));
  assert.equal(await p.getAttribute('.co-seguir', 'aria-pressed'), 'false');
});

test('el aviso se lee en móvil al entrar, al llegar un borrador y tras volver a conectar', async t => {
  const p = await montar(t, true);
  for (const width of [320, 375, 580, 830]) {
    await p.setViewportSize({ width, height: 650 });
    await enviar(p, []);
    await comprobarEstado(p);
    await enviar(p, [luis, ana]);
    await comprobarEstado(p);
    assert.ok(await p.isVisible('.co-borrador'));
    assert.equal(await p.locator('#compania dialog[open]').count(), 0);
    await enviar(p, [], false);
    await comprobarEstado(p, false);
    await enviar(p, [luis]);
    await comprobarEstado(p);
  }
});

test('los paquetes de posición y borrador no reemplazan el selector ni interrumpen el diálogo', async t => {
  const p = await montar(t);
  await enviar(p, [ana, luis]);
  await p.selectOption('.co-lista', 'b');
  await p.click('.co-lista');
  assert.ok(await p.locator('.co-lista').evaluate(s => s.matches(':open')));
  await p.evaluate(([a, b]) => {
    window.selector = document.querySelector('.co-lista');
    window.opciones = [...selector.options];
    for (let i = 0; i < 100; i++) {
      b.pos.x = i / 100;
      barra.actualizar(i % 2 ? [a, b] : [b, a], true);
    }
  }, [ana, luis]);
  assert.ok(await p.locator('.co-lista').evaluate(s => s.matches(':open')));
  await p.keyboard.press('Escape');
  assert.ok(await p.evaluate(() => document.activeElement === selector && selector.value === 'b' &&
    opciones.every((opcion, i) => selector.options[i] === opcion)));
  await p.click('.co-borrador');
  await p.focus('.co-texto');
  await p.evaluate(([a, b]) => {
    window.contenido = document.querySelector('.co-texto');
    for (let i = 0; i < 100; i++) {
      b.borrador = 'Versión ' + i;
      barra.actualizar(i % 2 ? [a, b] : [b, a], true);
    }
  }, [ana, luis]);
  assert.ok(await p.isVisible('.co-detalle'));
  assert.ok(await p.evaluate(() => document.activeElement === contenido && contenido.textContent === 'Versión 99'));
  await enviar(p, [ana, { ...luis, editando: null, borrador: null }]);
  assert.ok(!await p.isVisible('.co-detalle'));
  assert.equal(await p.textContent('.co-texto'), '');
});
