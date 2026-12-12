// node --test tools/dialogos/tests/sesion.cjs
// La función se importa intacta en una copia temporal. Solo se simulan su
// entorno, el reloj, el adaptador HTTP de Vercel y las consultas a PostgreSQL.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createHmac, randomBytes, randomUUID } = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const dia = 86400000;
const host = 'lector.invalid';
const version = '01ab23cd45ef6789';
const url = 'https://prueba-local.supabase.co';
const anon = 'sb_publishable_prueba_local';

// Cada SELECT devuelve una copia. Mutar la fila en el controlador no basta
// para que la rotación se conserve en la petición siguiente.
function postgresFicticio() {
  const salas = new Map();
  async function sql(partes, ...args) {
    const q = partes.join('?').replace(/\s+/g, ' ').trim();
    if (/^(select pg_advisory_xact_lock|create (schema|table|index))/.test(q)) return [];
    if (q.startsWith('insert into revision.salas ')) {
      for (const id of args) salas.set(id, { id, gen: 1, rev: 1, reservas: [], usuarios: [] });
      return [];
    }
    if (q.startsWith('select * from revision.salas where id')) {
      return [structuredClone(salas.get(args[0]))];
    }
    if (q.startsWith('update revision.salas set gen=')) {
      const [gen, id] = args;
      const fila = salas.get(id);
      Object.assign(fila, { gen, rev: fila.rev + 1, reservas: [], usuarios: [] });
      return [];
    }
    throw Error('Consulta inesperada en la prueba de acceso');
  }
  sql.begin = fn => fn(sql);
  return sql;
}

async function entorno(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'bosque-sesion-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  for (const ruta of ['api', 'privado', 'node_modules/postgres']) {
    fs.mkdirSync(path.join(dir, ruta), { recursive: true });
  }
  const api = path.join(dir, 'api/sala.mjs');
  fs.copyFileSync(path.join(__dirname, '../api/sala.mjs'), api);
  fs.writeFileSync(path.join(dir, 'privado/campos.json'), JSON.stringify({ version, campos: {} }));
  fs.writeFileSync(path.join(dir, 'privado/lectura.html'), '<h1>Lectura privada de prueba</h1>');
  fs.writeFileSync(path.join(dir, 'node_modules/postgres/index.cjs'), 'module.exports = ' + postgresFicticio);
  fs.writeFileSync(path.join(dir, 'node_modules/postgres/package.json'), '{"main":"index.cjs"}');
  const secreto = randomBytes(32).toString('hex');
  const titular = createHmac('sha256', secreto).update('pruebas-owner').digest('hex');
  t.mock.property(process, 'env', { SALA_KEY: secreto, POSTGRES_URL: 'postgres://local.invalid/prueba',
    SUPABASE_URL: url, SUPABASE_PUBLISHABLE_KEY: anon });
  t.mock.method(process, 'cwd', () => dir);
  t.mock.timers.enable({ apis: ['Date'], now: Date.UTC(2026, 0, 1) });
  const { default: sala } = await import(pathToFileURL(api).href);

  async function pedir(op, cookie, extra = {}, esperado = 200) {
    const headers = { host, cookie, 'content-type': 'application/json', 'x-revision': '1' };
    const req = op === 'GET' ? { method: 'GET', headers: { host, cookie } } :
      { method: 'POST', headers, body: { op, version, session: randomUUID(), ...extra } };
    const res = {
      codigo: 200, headers: {},
      setHeader(k, v) { this.headers[k.toLowerCase()] = v; },
      writeHead(codigo, cabeceras) {
        this.codigo = codigo;
        for (const [k, v] of Object.entries(cabeceras)) this.setHeader(k, v);
      },
      status(codigo) { this.codigo = codigo; return this; },
      json(valor) { this.end(JSON.parse(JSON.stringify(valor))); },
      end(valor) { this.datos = valor; this.writableEnded = true; }
    };
    await sala(req, res);
    assert.equal(res.codigo, esperado, op);
    assert.ok(res.writableEnded);
    assert.match(res.headers['cache-control'], /no-store/);
    assert.equal(res.headers.vary, 'Cookie');
    if (esperado !== 200) {
      assert.equal(res.headers['set-cookie'], undefined);
      if (esperado === 303) {
        assert.equal(res.headers.location, '/');
        assert.equal(res.datos, undefined);
      } else {
        assert.deepEqual(Object.keys(res.datos), ['error']);
        assert.ok(res.datos.error);
      }
    }
    return res;
  }
  async function invitar(owner, rotar = false) {
    const enlace = new URL((await pedir('invitar', owner, { rotar })).datos.url);
    assert.equal(enlace.origin + enlace.pathname + enlace.search, 'https://' + host + '/');
    const clave = new URLSearchParams(enlace.hash.slice(1)).get('clave');
    assert.match(clave, /^qa-\d+\.[a-f0-9]{64}$/);
    return clave;
  }
  const login = async clave => sesion(await pedir('login', undefined, { clave })).cookie;
  const owner = await login(titular);
  return { pedir, invitar, login, owner, enlace: await invitar(owner) };
}

function sesion(res) {
  const [cookie, ...opciones] = res.headers['set-cookie'].split(/;\s*/);
  assert.match(cookie, /^__Host-revision=qa-(?:admin|\d+)\.[a-f0-9]{64}$/);
  for (const atributo of ['Secure', 'HttpOnly', 'Path=/', 'SameSite=Lax', 'Max-Age=31536000']) {
    assert.ok(opciones.includes(atributo), atributo);
  }
  const segundos = Number(opciones.find(s => s.startsWith('Max-Age=')).slice(8));
  return { cookie, caduca: Date.now() + segundos * 1000 };
}

test('la invitación se reabre a los dos días y cada GET renueva la sesión por 365 días', async t => {
  const { pedir, enlace, login } = await entorno(t);
  await pedir('GET', undefined, {}, 303);
  const primera = sesion(await pedir('login', undefined, { clave: enlace }));
  t.mock.timers.tick(2 * dia);
  const otraPestana = await login(enlace);
  const renovada = sesion(await pedir('sesion', otraPestana));
  assert.equal(renovada.caduca, primera.caduca + 2 * dia);
  t.mock.timers.tick(362 * dia);
  const pagina = await pedir('GET', primera.cookie);
  assert.match(pagina.headers['content-type'], /^text\/html/);
  assert.equal(pagina.datos, '<h1>Lectura privada de prueba</h1>');
  const vigente = sesion(pagina);
  assert.equal(vigente.caduca, Date.now() + 365 * dia);
  t.mock.timers.tick(4 * dia);
  assert.ok(primera.caduca < Date.now() && Date.now() < vigente.caduca);
  assert.equal((await pedir('GET', vigente.cookie)).datos, pagina.datos);
});

test('enVivo exige una cookie autenticada y solo entrega el acceso público y las dos claves de sala', async t => {
  const { pedir, enlace, login, owner } = await entorno(t);
  await pedir('enVivo', undefined, {}, 401);
  await pedir('enVivo', '__Host-revision=' + enlace, {}, 401);
  const visita = await login(enlace);
  await pedir('enVivo', visita.slice(0, -1) + (visita.endsWith('0') ? '1' : '0'), {}, 401);
  await pedir('enVivo', visita, { version: 'anterior' }, 409);
  await pedir('enVivo', visita, { session: 'incorrecta' }, 400);
  const acceso = (await pedir('enVivo', visita)).datos;
  assert.deepEqual(Object.keys(acceso).sort(), ['anon', 'canal', 'llave', 'url']);
  assert.equal(acceso.url, url);
  assert.equal(acceso.anon, anon);
  assert.match(acceso.canal, /^[a-f0-9]{64}$/);
  assert.match(acceso.llave, /^[a-f0-9]{64}$/);
  assert.notEqual(acceso.canal, acceso.llave);
  assert.deepEqual((await pedir('enVivo', owner)).datos, acceso);
  process.env.SUPABASE_PUBLISHABLE_KEY = 'sb_secret_solo_prueba';
  await pedir('enVivo', visita, {}, 503);
});

test('renovar invalida la invitación, la sesión y el canal anteriores, y conserva al titular', async t => {
  const { pedir, enlace, login, owner, invitar } = await entorno(t);
  const visita = await login(enlace);
  const antes = (await pedir('enVivo', visita)).datos;
  await pedir('invitar', visita, { rotar: true }, 401);
  assert.equal(await invitar(owner), enlace);
  const nuevo = await invitar(owner, true);
  assert.notEqual(nuevo, enlace);
  await pedir('login', undefined, { clave: enlace }, 401);
  await pedir('sesion', visita, {}, 401);
  await pedir('GET', visita, {}, 303);
  await pedir('enVivo', visita, {}, 401);
  const despues = (await pedir('enVivo', owner)).datos;
  assert.notEqual(despues.canal, antes.canal);
  assert.notEqual(despues.llave, antes.llave);
  assert.deepEqual((await pedir('enVivo', await login(nuevo))).datos, despues);
});
