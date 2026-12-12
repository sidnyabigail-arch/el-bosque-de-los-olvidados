// node tools/dialogos/tests/cursores.cjs
// Abre el documento local en un perfil efímero sin conexión.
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
const lector = require('node:url').pathToFileURL(path.resolve(__dirname, '../DIALOGOS-PARA-REVISION.html')).href;
const frase = '#f001 .frase .valor';
let navegador;
before(async () => { navegador = await chromium.launch({ executablePath: ejecutable(), headless: true }); });
after(async () => { await navegador?.close(); });

async function abrir(t, movil = false) {
  const p = await navegador.newPage({ offline: true, isMobile: movil, hasTouch: movil,
    colorScheme: movil ? 'dark' : 'light', viewport: movil ? { width: 375, height: 812 } : { width: 1200, height: 860 } });
  const errores = [];
  p.on('pageerror', e => errores.push(e.message));
  p.on('request', r => { if (!r.url().startsWith('file:')) errores.push('Petición inesperada'); });
  t.after(async () => { await p.close(); assert.deepEqual(errores, []); });
  await p.goto(lector);
  await p.waitForSelector(frase);
  await p.addStyleTag({ content: leer('cursores.css') });
  await p.addScriptTag({ content: leer('cursores.js') });
  await p.evaluate(() => {
    window.registro = [];
    window.prueba = Cursores.crear({ mover: pos => registro.push(pos) });
    const capa = Array.from(document.querySelectorAll('.cursores-remotos')).at(-1);
    capa.id = 'cursores-prueba';
  });
  return p;
}

const marca = '#cursores-prueba .cursor-remoto';
const esperar = p => p.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r()))));
async function centrar(p, selector) {
  const nodo = p.locator(selector).first();
  await nodo.evaluate(e => e.scrollIntoView({ block: 'center' }));
  await esperar(p);
  const r = await nodo.boundingBox();
  return { x: Math.round(r.x + r.width * .4), y: Math.round(r.y + r.height * .5) };
}
async function apuntar(p, selector) {
  const { x, y } = await centrar(p, selector);
  await p.mouse.move(x, y);
  await esperar(p);
  return p.evaluate(() => prueba.medir());
}

test('envía solo la referencia al texto, también si el ratón no se mueve al desplazar la página', async t => {
  const p = await abrir(t);
  const pos = await apuntar(p, frase);
  assert.deepEqual(Object.keys(pos).sort(), ['cap', 'key', 'num', 'puntero', 'vista', 'x', 'y']);
  assert.equal(pos.vista, 'lectura');
  assert.equal(pos.num, '001');
  assert.equal(pos.cap, 0);
  assert.equal(pos.key, '001.texto.0');
  assert(pos.puntero && Math.abs(pos.x - .4) < .01 && Math.abs(pos.y - .5) < .03);
  assert.deepEqual(await p.evaluate(() => registro.at(-1)), pos);
  await centrar(p, '#f002 .frase .valor');
  assert.equal(await p.evaluate(() => registro.at(-1).num), '002');
  await p.selectOption('#chapter', '99');
  const anexo = await apuntar(p, '#main article .campo .valor');
  assert.equal(anexo.cap, 99);
  assert.equal(anexo.puntero, true);
});

test('interpola sobre el mismo campo, recalcula al cambiar de ancho y se oculta fuera de vista', async t => {
  const p = await abrir(t);
  const pos = await apuntar(p, frase);
  await p.evaluate(x => prueba.dibujar('sesion-A', 'Ana <img src=x>', x), pos);
  const cursor = p.locator(marca);
  assert(await cursor.isVisible());
  assert.equal(await cursor.locator('span').textContent(), 'Ana <img src=x>');
  assert.equal(await cursor.locator('img').count(), 0);
  assert.equal(await cursor.evaluate(n => getComputedStyle(n).pointerEvents), 'none');
  await p.evaluate(x => prueba.dibujar('sesion-A', 'Ana', { ...x, x: .67 }), pos);
  assert.notEqual(await cursor.evaluate(n => getComputedStyle(n).transitionDuration), '0s');
  await p.emulateMedia({ reducedMotion: 'reduce', colorScheme: 'dark' });
  assert.equal(await cursor.evaluate(n => getComputedStyle(n).transitionDuration), '0s');
  await p.setViewportSize({ width: 375, height: 812 });
  await centrar(p, frase);
  const r = await p.locator(frase).first().boundingBox();
  const rect = await cursor.boundingBox();
  assert(rect && Math.abs(rect.x - (r.x + r.width * .67)) < 1 && Math.abs(rect.y - (r.y + r.height * pos.y)) < 1);
  await centrar(p, '#f203');
  assert(await cursor.isHidden());
  await centrar(p, frase);
  assert(await cursor.isVisible());
  await p.fill('#q', 'frase-imposible-42');
  await esperar(p);
  assert(await cursor.isHidden());
  await p.fill('#q', '');
  await centrar(p, frase);
  assert(await cursor.isVisible());
  const antes = await cursor.boundingBox();
  await p.evaluate(() => {
    // Al recibir un cambio, la aplicación sustituye la ficha completa.
    document.documentElement.style.overflowAnchor = 'none';
    const fila = document.getElementById('f001');
    const copia = fila.cloneNode(true);
    const bloque = document.createElement('div');
    bloque.style.height = '43px';
    copia.querySelector('.frase').before(bloque);
    fila.replaceWith(copia);
  });
  await esperar(p);
  const texto = await p.locator(frase).first().boundingBox();
  const despues = await cursor.boundingBox();
  assert(Math.abs(despues.y - antes.y) > 30);
  assert(Math.abs(despues.y - (texto.y + texto.height * pos.y)) < 1);
  await p.evaluate(() => prueba.ocultar('sesion-A'));
  assert.equal(await cursor.count(), 0);
});

test('el movimiento entre dos puntos de una misma ficha se interpola también al recibirlo en móvil', async t => {
  const emisor = await abrir(t);
  const receptor = await abrir(t, true);
  await centrar(emisor, frase);
  await centrar(receptor, frase);
  const ancho = await emisor.locator(frase).first().boundingBox();
  const estrecho = await receptor.locator(frase).first().boundingBox();
  assert(ancho.width > estrecho.width * 2);
  const posiciones = [];
  for (const x of [.18, .75]) {
    await emisor.mouse.move(ancho.x + ancho.width * x, ancho.y + ancho.height * .5);
    await esperar(emisor);
    const posicion = await emisor.evaluate(() => registro.at(-1));
    assert.equal(posicion.key, '001.texto.0');
    posiciones.push(posicion);
  }
  const recorrido = await receptor.evaluate(async ([a, b, selector]) => {
    prueba.dibujar('A', 'Ana', a);
    const cursor = document.querySelector(selector);
    const leerX = () => cursor.getBoundingClientRect().x;
    const inicio = leerX();
    prueba.dibujar('A', 'Ana', b);
    const animacion = cursor.getAnimations().find(a => a.transitionProperty === 'transform');
    if (!animacion) throw new Error('Se omitió la transición del puntero');
    // Pausar en la mitad para comprobar el movimiento sin depender de la velocidad de la máquina.
    animacion.pause();
    animacion.currentTime = animacion.effect.getTiming().duration / 2;
    document.getElementById('gente').textContent = 'Ana está en la sala';
    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const mitad = leerX();
    animacion.finish();
    return { inicio, mitad, fin: leerX() };
  }, [...posiciones, marca]);
  const { inicio, mitad, fin } = recorrido;
  assert(Math.abs(inicio - (estrecho.x + estrecho.width * posiciones[0].x)) < 1);
  assert(Math.abs(fin - (estrecho.x + estrecho.width * posiciones[1].x)) < 1);
  assert(Math.abs(mitad - (inicio + fin) / 2) < 1, JSON.stringify(recorrido));
});

test('la barra activa deja visible el ancla y comparte nombre y color con el cursor', async t => {
  const p = await abrir(t);
  await p.addStyleTag({ content: leer('compania.css') });
  await p.addScriptTag({ content: leer('compania.js') });
  await p.evaluate(() => {
    if (!document.getElementById('compania')) {
      const barra = document.createElement('div');
      barra.id = 'compania';
      document.getElementById('filters').before(barra);
    }
    const panel = Compania.crear({ ir() {} });
    window.recibir = author => {
      const session = 'sesion-A';
      const pos = { vista: 'lectura', num: '203', cap: 7, key: null, x: .5, y: .01, puntero: true };
      panel.actualizar([{ session, author, pos }], true);
      prueba.dibujar(session, author, pos);
    };
  });
  for (const [width, nombre] of [[1280, 'Ana Sol'], [1081, 'Luz de la Peña'], [900, 'Luz']]) {
    await p.setViewportSize({ width, height: 850 });
    await p.evaluate(nombre => {
      recibir(nombre);
      document.getElementById('f203').scrollIntoView();
    }, nombre);
    await esperar(p);
    const barra = p.locator('#compania .co-nombre');
    assert(await barra.isVisible());
    assert(await p.locator('#compania .co-estado').isVisible());
    assert.equal(await p.locator('#compania .co-estado').innerText(), 'Cursor y borrador en directo');
    assert(await p.locator('#compania').evaluate(n => n.scrollWidth <= n.clientWidth + 1));
    const nav = await p.locator('nav').boundingBox();
    const fila = await p.locator('#f203').boundingBox();
    assert(fila.y >= nav.y + nav.height - 1, JSON.stringify({ width, nav, fila }));
    assert(await p.locator(marca).isVisible());
    assert.equal(await barra.textContent(), nombre);
    assert.equal(await p.locator(marca + ' span').textContent(), nombre);
    const fondo = n => getComputedStyle(n).backgroundColor;
    assert.equal(await p.locator(marca + ' span').evaluate(fondo), await p.locator('.co-avatar').evaluate(fondo));
  }
});

test('controles, superposiciones y diálogos quedan fuera del puntero compartido', async t => {
  const p = await abrir(t);
  const pos = await apuntar(p, frase);
  await p.evaluate(x => {
    prueba.dibujar('sesion-B', 'Mora', x);
    const overlay = document.createElement('div');
    overlay.id = 'privado';
    overlay.style.cssText = 'position:fixed;inset:0;background:white;z-index:30';
    document.body.append(overlay);
  }, pos);
  await esperar(p);
  assert.equal(await p.evaluate(() => prueba.medir().puntero), false);
  assert(await p.locator(marca).isHidden());
  await p.evaluate(() => document.getElementById('privado').remove());
  await p.hover('#q');
  assert.equal(await p.evaluate(() => prueba.medir().puntero), false);
  await p.evaluate(() => document.getElementById('perfil').showModal());
  await p.fill('#autor', 'Una identidad privada');
  await p.hover('#autor');
  await esperar(p);
  assert.deepEqual(await p.evaluate(() => prueba.medir()), {
    vista: 'lectura', num: null, cap: null, key: null, x: .5, y: .5, puntero: false
  });
  assert(await p.locator(marca).isHidden());
  assert(!JSON.stringify(await p.evaluate(() => registro)).includes('privada'));
  await p.keyboard.press('Escape');
  await esperar(p);
  assert(await p.locator(marca).isVisible());
  const cantidad = await p.evaluate(() => { prueba.cerrar(); return registro.length; });
  await centrar(p, '#f203');
  assert.equal(await p.locator('#cursores-prueba').count(), 0);
  assert.equal(await p.evaluate(() => registro.length), cantidad);
});

test('el móvil comparte la ficha central y distingue capítulos de las vistas de lectura', async t => {
  const p = await abrir(t, true);
  const centro = await centrar(p, frase);
  await p.touchscreen.tap(centro.x, centro.y);
  await esperar(p);
  const lectura = await p.evaluate(() => prueba.medir());
  assert.equal(lectura.puntero, false);
  assert.equal(lectura.num, '001');
  assert.equal(lectura.key, null);
  await p.tap('#resumen');
  const resumen = await apuntar(p, '#panorama [data-grupo="cap-0"] .pan-sinopsis');
  assert.equal(resumen.vista, 'resumen');
  assert.equal(resumen.cap, 0);
  assert.equal(resumen.num, null);
  assert(resumen.puntero);
  await p.evaluate(([a, b]) => { prueba.dibujar('A', 'Lira', a); prueba.dibujar('B', 'Mora', b); }, [lectura, resumen]);
  assert.equal(await p.locator(marca + ':visible').count(), 1);
  assert.equal(await p.locator(marca + ':visible span').textContent(), 'Mora');
  await p.tap('#cambios');
  await esperar(p);
  assert.equal(await p.evaluate(() => prueba.medir().vista), 'cambios');
  assert.equal(await p.locator(marca + ':visible').count(), 0);
  await p.tap('#lectura');
  await centrar(p, frase);
  assert.equal(await p.locator(marca + ':visible span').textContent(), 'Lira');
});
