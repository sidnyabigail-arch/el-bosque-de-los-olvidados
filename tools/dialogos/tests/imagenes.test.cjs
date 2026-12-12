// node --test tools/dialogos/tests/imagenes.test.cjs
// El controlador se copia sin modificar, con PostgreSQL en memoria y claves de vida corta.
// Las peticiones no abren sockets. El generador solo escribe en el directorio temporal.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createHmac, randomBytes, randomUUID } = require('node:crypto');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const herramientas = path.resolve(__dirname, '..');
const imagen = 'mora-con-nombres';
const version = 'ba98fedc01234567';
const muestra = Buffer.from('UklGRiIAAABXRUJQVlA4IBYAAAAwAQCdASoBAAEADsD+JaQAA3AAAAAA', 'base64');
const reservado = 'este texto privado nunca figura en la respuesta de error';

function temporal(t) {
  const dir = fs.mkdtempSync('/tmp/bosque-imagenes-');
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
}

function postgresDePrueba() {
  const salas = new Map();
  async function sql(partes, ...valores) {
    const q = partes.join('?').replace(/\s+/g, ' ').trim();
    if (/^(select pg_advisory_xact_lock|create (schema|table|index))/.test(q)) return [];
    if (q.startsWith('insert into revision.salas ')) {
      for (const id of valores) salas.set(id, { gen: 1, rev: 1 });
      return [];
    }
    if (q.startsWith('select * from revision.salas where id')) return [{ ...salas.get(valores[0]) }];
    if (q.startsWith('update revision.salas set gen=')) {
      const [gen, id] = valores;
      salas.get(id).gen = gen;
      return [];
    }
    throw Error('Consulta inesperada durante el acceso a las imágenes.');
  }
  sql.begin = fn => fn(sql);
  return sql;
}

async function salaAislada(t) {
  const dir = temporal(t);
  for (const carpeta of ['api', 'privado/imagenes', 'node_modules/postgres']) {
    fs.mkdirSync(path.join(dir, carpeta), { recursive: true });
  }
  const escribe = (ruta, valor) => fs.writeFileSync(path.join(dir, ruta), valor);
  const api = path.join(dir, 'api/sala.mjs');
  fs.copyFileSync(path.join(herramientas, 'api/sala.mjs'), api);
  escribe('node_modules/postgres/package.json', '{"main":"index.cjs"}');
  escribe('node_modules/postgres/index.cjs', 'module.exports = ' + postgresDePrueba);
  // Una entrada mal formada en el catálogo tampoco debe permitir salir de la carpeta.
  escribe('privado/campos.json', JSON.stringify({ version, campos: {}, imagenes: [imagen, '../reservado'] }));
  escribe('privado/lectura.html', '<main>' + reservado + '</main>');
  escribe('privado/imagenes/' + imagen + '.webp', muestra);
  escribe('privado/imagenes/fuera-del-catalogo.webp', reservado);
  escribe('privado/reservado.webp', reservado);
  const secreto = randomBytes(32).toString('hex');
  t.mock.property(process, 'env', { SALA_KEY: secreto, POSTGRES_URL: 'postgres://prueba.invalid/imagenes' });
  t.mock.method(process, 'cwd', () => dir);
  t.mock.method(globalThis, 'fetch', () => assert.fail('La prueba debe funcionar sin red.'));
  const { default: sala } = await import(pathToFileURL(api).href);

  async function pedir(url, cookie, body) {
    const headers = { host: 'lector.invalid', cookie };
    if (body) Object.assign(headers, { 'content-type': 'application/json', 'x-revision': '1' });
    const query = Object.fromEntries(new URL(url, 'https://lector.invalid').searchParams);
    const req = { method: body ? 'POST' : 'GET', headers, url, query, body };
    const res = {
      codigo: 200, headers: {},
      setHeader(k, v) { this.headers[k.toLowerCase()] = v; },
      writeHead(n, h = {}) { this.codigo = n; for (const [k, v] of Object.entries(h)) this.setHeader(k, v); },
      status(n) { this.codigo = n; return this; },
      json(datos) { this.end(JSON.parse(JSON.stringify(datos))); },
      send(datos) { this.end(datos); },
      end(datos) { this.datos = datos; this.writableEnded = true; }
    };
    await sala(req, res);
    assert.ok(res.writableEnded);
    assert.match(res.headers['cache-control'], /\bprivate\b/i);
    assert.match(res.headers['cache-control'], /\bno-store\b/i);
    assert.match(res.headers.vary, /\bCookie\b/i);
    return res;
  }
  const get = (cookie, id = imagen) => pedir('/api/sala?imagen=' + encodeURIComponent(id), cookie);
  const post = (op, cookie, datos) => pedir('/api/sala', cookie, { op, session: randomUUID(), version, ...datos });
  async function login(clave) {
    const res = await post('login', undefined, { clave });
    assert.equal(res.codigo, 200);
    return res.headers['set-cookie'].split(';')[0];
  }
  const titular = await login(createHmac('sha256', secreto).update('pruebas-owner').digest('hex'));
  async function invitar(rotar = false) {
    const res = await post('invitar', titular, { rotar });
    assert.equal(res.codigo, 200);
    return new URLSearchParams(new URL(res.datos.url).hash.slice(1)).get('clave');
  }
  return { pedir, get, titular, login, invitar };
}

function entrega(res) {
  assert.equal(res.codigo, 200);
  assert.match(res.headers['content-type'], /^image\/webp(?:;|$)/i);
  assert.deepEqual(res.datos, muestra, 'La respuesta debe conservar todos los bytes del WebP.');
}

function rechaza(res, codigo) {
  assert.equal(res.codigo, codigo);
  assert.equal(res.headers.location, undefined);
  assert.doesNotMatch(res.headers['content-type'] || '', /image\/|text\/html/i);
  assert.ok(!Buffer.isBuffer(res.datos));
  assert.ok(!JSON.stringify(res.datos ?? '').includes(reservado));
  if (codigo === 401) assert.equal(res.headers['set-cookie'], undefined);
}

test('la misma sesión abre el lector y su WebP, pero la invitación sola o una firma alterada no', async t => {
  const { pedir, get, titular, invitar, login } = await salaAislada(t);
  const clave = await invitar();
  const visita = await login(clave);
  rechaza(await get(), 401);
  rechaza(await get('__Host-revision=' + clave), 401);
  rechaza(await pedir('/api/sala?imagen=' + imagen + '&clave=' + encodeURIComponent(clave)), 401);
  rechaza(await get(visita.slice(0, -1) + (visita.endsWith('0') ? '1' : '0')), 401);
  entrega(await get(titular));
  entrega(await get(visita));
  const lector = await pedir('/api/sala', visita);
  assert.match(lector.headers['content-type'], /^text\/html/);
  assert.equal(lector.datos, '<main>' + reservado + '</main>');
  assert.equal((await pedir('/api/sala')).codigo, 303);
});

test('rotar la invitación revoca la imagen incluso tras verla, y conserva titular e invitación nueva', async t => {
  const { get, titular, invitar, login } = await salaAislada(t);
  const anterior = await login(await invitar());
  entrega(await get(anterior));
  const nueva = await invitar(true);
  rechaza(await get(anterior), 401);
  entrega(await get(titular));
  entrega(await get(await login(nueva)));
});

test('un archivo en disco no basta, y ni el catálogo admite extensiones o rutas', async t => {
  const { get, titular } = await salaAislada(t);
  for (const id of ['fuera-del-catalogo', 'desconocida', '../reservado', '..%2Freservado', '..\\reservado',
    'mora-con-nombres.webp', 'sub/../' + imagen, 'campos.json', '__proto__', 'constructor', 'con espacio', '']) {
    rechaza(await get(titular, id), 404);
  }
  rechaza(await get(undefined, 'fuera-del-catalogo'), 401);
});

function genera(t) {
  const dir = temporal(t);
  const web = path.join(dir, 'web');
  execFileSync('python3', ['-I', '-B', path.join(herramientas, 'generar.py'),
    '--destino', path.join(dir, 'lector.html'), '--web', web], { cwd: dir, env: { PATH: process.env.PATH } });
  return { dir, web, lee: ruta => fs.readFileSync(path.join(web, ruta), 'utf8') };
}

test('el generador publica solo la portada y empaqueta los WebP permitidos en privado', t => {
  const { dir, web, lee } = genera(t);
  const { imagenes } = JSON.parse(lee('privado/campos.json'));
  assert.ok(Array.isArray(imagenes) && imagenes.includes(imagen), 'Falta el mapa de Mora en la lista privada.');
  assert.equal(new Set(imagenes).size, imagenes.length);
  for (const id of imagenes) assert.match(id, /^[A-Za-z0-9-]+$/);
  const carpeta = path.join(web, 'privado/imagenes');
  assert.deepEqual(fs.readdirSync(carpeta).sort(), imagenes.map(id => id + '.webp').sort());
  const bytes = fs.readFileSync(path.join(carpeta, imagen + '.webp'));
  assert.equal(bytes.toString('ascii', 0, 4), 'RIFF');
  assert.equal(bytes.toString('ascii', 8, 12), 'WEBP');
  const completa = Buffer.from(bytes.toString('base64'));
  assert.ok(fs.readFileSync(path.join(dir, 'lector.html')).includes(completa), 'El HTML portátil debe funcionar sin sesión.');
  assert.ok(!fs.readFileSync(path.join(web, 'privado/lectura.html')).includes(completa),
    'La lectura web solo incrusta miniaturas. El original se pide con la sesión vigente.');
  const config = JSON.parse(lee('vercel.json'));
  assert.equal(config.outputDirectory, 'public');
  assert.equal(config.functions['api/sala.mjs'].includeFiles, 'privado/**');
  const csp = config.headers.flatMap(x => x.headers).find(h => h.key === 'Content-Security-Policy');
  assert.match(csp.value, /img-src\s+[^;]*'self'/, 'La política del navegador debe admitir imágenes de la propia sala.');
  assert.deepEqual(fs.readdirSync(path.join(web, 'public')), ['index.html']);
  assert.doesNotMatch(lee('public/index.html'), /mora-con-nombres|data:image\/webp|privado\/imagenes/i);
});

function verificaIndice(datos, { fichas, fuentes }) {
  const campana = datos.filter(r => !r.id.startsWith('timo.maquina'));
  assert.equal(campana.length, 440);
  assert.equal(datos.length - campana.length, 31);
  assert.equal(new Set(datos.map(r => r.id)).size, datos.length, 'Hay identificadores de escena duplicados.');
  assert.equal(new Set(datos.map(r => r.num)).size, datos.length);
  campana.forEach((r, i) => {
    assert.equal(r.num, String(i + 1).padStart(3, '0'), 'Numeración rota en la posición ' + (i + 1));
    assert.ok(typeof r.id === 'string' && r.id.trim(), 'Falta el identificador de ' + r.num);
  });
  const usadas = new Set(), portadas = new Set();
  function referencia(clave, num) {
    assert.match(clave, /^[A-Za-z0-9-]+$/, 'Clave incorrecta en ' + num);
    assert.ok(Object.hasOwn(fuentes, clave) && typeof fuentes[clave] === 'string' && fuentes[clave].trim(),
      'Falta la fuente de ' + clave + ' en ' + num);
    usadas.add(clave);
  }
  for (const [num, ayuda] of Object.entries(fichas)) {
    const r = datos.find(ficha => ficha.num === num);
    assert.ok(r && r.num === num, 'Número de ficha inexistente o mal formado ' + num);
    assert.ok(Number.isInteger(r.capitulo) && r.capitulo >= 0 && r.capitulo <= 14, 'Ayuda en el anexo ' + num);
    assert.equal(ayuda.id, r.id, 'La ayuda se refiere a otra ficha en ' + num);
    assert.ok(Array.isArray(ayuda.vistas) && ayuda.vistas.length, 'Sin vistas en ' + num);
    if (ayuda.persona !== undefined) referencia(ayuda.persona, num);
    for (const [i, vista] of ayuda.vistas.entries()) {
      const claves = vista.imagenes;
      assert.ok(Array.isArray(claves) && claves.length, 'Vista vacía en ' + num);
      for (const clave of claves) {
        referencia(clave, num);
        if (i === 0) portadas.add(clave);
      }
      // Los volúmenes se numeran 01a/01b. La anotación personal y las firmas tienen nombres propios.
      const par = claves.map(k => k.match(/^(.+\d\d)[ab]$/)).find(Boolean);
      if (par) assert.deepEqual(claves, [par[1] + 'a', par[1] + 'b'], 'Doble página incompleta o invertida en ' + num);
      if (claves.some(k => /^Memoria(Casa|Cinta|Testigos)$/.test(k))) {
        assert.deepEqual(claves, [num === '178' ? 'MemoriaCasa' : 'MemoriaCinta', 'MemoriaTestigos'],
          'Anotación sin su hoja de testigos en ' + num);
      }
      if (vista.lineas !== undefined) {
        const indices = vista.lineas;
        assert.ok(Array.isArray(indices) && indices.length && indices.every((n, j) =>
          Number.isInteger(n) && n >= 0 && n < r.lineas.length && (!j || n > indices[j - 1])),
          'Índice de línea incorrecto en ' + num);
        if (claves.length === 2) assert.equal(indices.length, 2, 'Falta el texto de una de las dos páginas en ' + num);
      }
    }
  }
  assert.deepEqual(usadas, new Set(Object.keys(fuentes)), 'Fuentes sin imagen o imágenes sin asignar.');
  return { usadas, portadas };
}

function webp(archivo) {
  const b = fs.readFileSync(archivo);
  assert.ok(b.length >= 30 && b.toString('ascii', 0, 4) === 'RIFF' && b.readUInt32LE(4) + 8 === b.length &&
    /^WEBPVP8[ XL]$/.test(b.toString('ascii', 8, 16)), 'WebP incorrecto o truncado en ' + archivo);
  return b;
}

test('el índice coincide con las fichas de campaña y de Timo, las dobles páginas, sus fuentes y las miniaturas generadas', t => {
  const { web, lee } = genera(t);
  const carpeta = path.join(herramientas, 'visuales');
  const indice = JSON.parse(fs.readFileSync(path.join(carpeta, 'indice.json'), 'utf8'));
  const lector = lee('privado/lectura.html');
  const datos = JSON.parse(lector.match(/^const titles=.+, data=(.+);$/m)[1]);
  const publicado = JSON.parse(lector.match(/const \{fichas: indice, mini\} = (.+);$/m)[1]);
  const { usadas, portadas } = verificaIndice(datos, indice);
  assert.deepEqual(publicado.fichas, indice.fichas, 'El generador omitió o cambió una ayuda.');
  assert.deepEqual(new Set(JSON.parse(lee('privado/campos.json')).imagenes), usadas);
  assert.deepEqual(new Set(Object.keys(publicado.mini)), portadas);
  function comparaCarpeta(dir, ids) {
    assert.deepEqual(fs.readdirSync(dir).filter(n => n.endsWith('.webp')).sort(),
      [...ids].map(id => id + '.webp').sort(), dir);
  }
  comparaCarpeta(carpeta, usadas);
  comparaCarpeta(path.join(carpeta, 'mini'), portadas);
  for (const id of usadas) {
    const nombre = id + '.webp';
    const original = webp(path.join(carpeta, nombre));
    assert.ok(original.equals(webp(path.join(web, 'privado/imagenes', nombre))), 'Copia distinta de ' + id);
    if (!portadas.has(id)) continue;
    const mini = webp(path.join(carpeta, 'mini', nombre));
    assert.ok(publicado.mini[id] === 'data:image/webp;base64,' + mini.toString('base64'), 'Miniatura equivocada de ' + id);
  }

  // Controles negativos locales. Ninguna alteración se escribe en el catálogo.
  const rechazar = (cambia, error) => {
    const copia = structuredClone(indice);
    cambia(copia);
    assert.throws(() => verificaIndice(datos, copia), error);
  };
  rechazar(c => { delete c.fuentes[imagen]; }, /Falta la fuente/);
  rechazar(c => c.fichas['109'].vistas[0].imagenes.shift(), /Doble página/);
  rechazar(c => c.fichas['178'].vistas[0].imagenes.pop(), /hoja de testigos/);
  rechazar(c => { c.fichas['440'] = { ...c.fichas['039'], id: datos[439].id }; }, /anexo/);
  rechazar(c => { c.fichas['39'] = c.fichas['039']; }, /Número de ficha/);
  rechazar(c => { c.fichas['039'].id = datos[0].id; }, /otra ficha/);
  rechazar(c => { c.fichas['109'].vistas[0].lineas[1] = 99; }, /Índice de línea/);
});
