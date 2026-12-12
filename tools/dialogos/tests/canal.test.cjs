const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { webcrypto } = require('node:crypto');

const codigo = ['revision.js', 'canal.js'].map(n => fs.readFileSync(path.join(__dirname, '..', n), 'utf8')).join('\n');
const ficha = { num: '060', capitulo: 2, momento: 'El farol', accion: 'Habla con Pip.',
  lineas: [['Pip', '¡Ya está!'], ['Tú', 'Muchas gracias.']] };
const key = '060.texto.0', otro = '060.texto.1';
const editar = (campo, value, base = 0) => ({ key: campo, value, base });
const guardar = (...ediciones) => ({ op: 'guardar', author: 'Inés', ediciones });
const entrada = (key, value, rev) => ({ key, value, rev, author: 'Mora', at: 1700000000000 });
const json = x => JSON.parse(JSON.stringify(x));

// Una única cola para las pestañas, como el bloqueo de escritura del navegador.
function navegador() {
  const estado = { archivos: new Map(), listeners: new Set(), ahora: 1700000000000, lleno: false };
  let turno = Promise.resolve();
  estado.locks = { request: (_, f) => {
    const r = turno.then(f);
    turno = r.catch(() => {});
    return r;
  } };
  estado.storage = {
    getItem: k => estado.archivos.get(k) ?? null,
    setItem(k, v) {
      if (estado.lleno) throw Object.assign(new Error('Cuota'), { name: 'QuotaExceededError' });
      estado.archivos.set(k, v);
      queueMicrotask(() => estado.listeners.forEach(f => f({ key: k })));
    }
  };
  return estado;
}

function pestaña({ navegador: n = navegador(), red = false, protocol = 'file:', version = 'v1' } = {}) {
  const cambios = [], estados = [], solicitudes = [], tiempos = new Map();
  let id = 0;
  const w = {
    location: { protocol }, __SALA__: red, crypto: webcrypto, AbortController,
    localStorage: n.storage, navigator: { locks: n.locks },
    addEventListener: (k, f) => { if (k === 'storage') n.listeners.add(f); },
    removeEventListener: (k, f) => { if (k === 'storage') n.listeners.delete(f); },
    Date: class extends Date { static now() { return n.ahora; } },
    setTimeout(fn, ms) { tiempos.set(++id, { fn, ms }); return id; },
    clearTimeout(i) { tiempos.delete(i); },
    fetch(url, opciones) {
      return new Promise((resolve, reject) => {
        opciones.signal.addEventListener('abort', () => reject(new Error('Cancelada')));
        solicitudes.push({ url, opciones, cuerpo: JSON.parse(opciones.body), reject,
          responder: (datos, status = 200) => resolve({ ok: status === 200, status, json: async () => datos }) });
      });
    }
  };
  w.window = w;
  vm.runInNewContext(codigo, w);
  const c = w.Canal.crear({ data: [ficha], version,
    alCambiar: r => cambios.push(r), alEstado: (tipo, detalle) => estados.push([tipo, detalle]) });
  function siguiente() {
    const [k, t] = [...tiempos.entries()].sort((a, b) => a[1].ms - b[1].ms)[0];
    tiempos.delete(k);
    n.ahora += t.ms;
    return t.fn();
  }
  return { c, cambios, estados, solicitudes, siguiente, tiempos, actual: () => cambios.at(-1) };
}

test('file: nunca consulta la red y un HTTP sin sala también es local', async () => {
  for (const opts of [{ red: true }, { protocol: 'http:' }]) {
    const p = pestaña(opts);
    await p.c.iniciar();
    assert.equal(p.c.enRed, false);
    assert.equal(p.estados.at(-1)[0], 'local');
    assert.equal(p.actual().owner, true);
    assert.match(p.c.session, /^[0-9a-f-]{36}$/);
    await assert.rejects(p.c.invitar(), /sala compartida/);
    assert.equal(p.solicitudes.length, 0);
    await p.c.cerrar();
  }
});

test('las pestañas comparten los cambios sin mutar vistas previas. Restaurar conserva la revisión', async () => {
  const n = navegador();
  const a = pestaña({ navegador: n }), b = pestaña({ navegador: n });
  await Promise.all([a.c.iniciar(), b.c.iniciar()]);
  assert.notEqual(a.c.session, b.c.session);
  const [uno] = await a.c.enviar(guardar(editar(key, '¡Hecho!')));
  const previo = b.actual();
  assert.equal(previo.entradas[0].value, '¡Hecho!');
  previo.entradas[0].value = 'Copia manipulada';
  const [dos] = await b.c.enviar(guardar(editar(key, '¡Ya está!', uno.rev)));
  assert.ok(dos.rev > uno.rev);
  assert.equal(a.actual().entradas[0].value, '¡Ya está!');
  assert.equal(a.actual().entradas[0].rev, dos.rev);
  assert.equal(previo.entradas[0].rev, uno.rev);
  const c = pestaña({ navegador: n }), d = pestaña({ navegador: n, version: 'otra' });
  await Promise.all([c.c.iniciar(), d.c.iniciar()]);
  assert.deepEqual(json(await c.c.historial(key)), json([dos, uno]));
  assert.equal(d.actual().entradas.length, 0);
  await Promise.all([a.c.cerrar(), b.c.cerrar(), c.c.cerrar(), d.c.cerrar()]);
  assert.equal(n.listeners.size, 0);
});

test('dos guardados simultáneos dan un único ganador. Un campo obsoleto cancela todo el lote', async () => {
  const n = navegador();
  const [a, b] = [pestaña({ navegador: n }), pestaña({ navegador: n })];
  await Promise.all([a.c.iniciar(), b.c.iniciar()]);
  const v = await Promise.allSettled([a.c.enviar(guardar(editar(key, 'A'))), b.c.enviar(guardar(editar(key, 'B')))]);
  assert.deepEqual(v.map(x => x.status), ['fulfilled', 'rejected']);
  assert.equal(v[1].reason.status, 409);
  assert.equal(v[1].reason.actual.value, 'A');
  await assert.rejects(b.c.enviar(guardar(editar(otro, 'C'), editar(key, 'D'))), e => e.actual.value === 'A');
  assert.equal((await b.c.historial(otro)).length, 0);
  await assert.rejects(b.c.enviar(guardar(editar(otro, ''), editar(otro, 'repetido'))), /Revisa/);
  await assert.rejects(a.c.enviar(guardar(editar('060.texto.14', 'extra'))), /no existe/);
  assert.equal((await a.c.historial(key)).length, 1);
  assert.equal(a.actual().rev, 1);
});

test('reservar, renovar, soltar, caducar y guardar respetan la sesión propietaria', async () => {
  const n = navegador();
  const a = pestaña({ navegador: n }), b = pestaña({ navegador: n });
  const pedir = { op: 'reservar', key, author: 'Pip' };
  await Promise.all([a.c.iniciar(), b.c.iniciar()]);
  await a.c.enviar(pedir);
  const expiracion = b.actual().reservas[0].until;
  assert.equal(expiracion, n.ahora + 45000);
  await assert.rejects(b.c.enviar(pedir), /Pip está editando/);
  await assert.rejects(b.c.enviar(guardar(editar(key, 'No debe entrar'))), /Pip está editando/);
  await b.c.enviar({ ...pedir, op: 'soltar' });
  assert.equal(b.actual().reservas.length, 1);
  n.ahora += 10000;
  await a.c.enviar({ op: 'presencia', author: 'Pip' });
  assert.equal(b.actual().reservas[0].until, expiracion + 10000);
  await a.c.enviar({ ...pedir, op: 'soltar' });
  assert.equal(b.actual().reservas.length, 0);
  await a.c.enviar(pedir);
  n.ahora += 46000;
  await b.c.enviar(pedir);
  assert.equal(a.actual().reservas[0].session, b.c.session);
  await b.c.enviar(guardar(editar(key, '')));
  assert.equal(a.actual().reservas.length, 0);
  await b.c.enviar(pedir);
  await b.c.cerrar();
  assert.equal(a.actual().reservas.length, 0);
});

test('una cuota agotada conserva el último lote y el error permite reintentar', async () => {
  const n = navegador(), a = pestaña({ navegador: n });
  await a.c.iniciar();
  await a.c.enviar(guardar(editar(key, 'Guardado')));
  n.lleno = true;
  await assert.rejects(a.c.enviar(guardar(editar(key, 'Pendiente', 1))), /espacio/);
  assert.equal(a.estados.at(-1)[0], 'sin espacio');
  assert.equal(a.actual().entradas[0].value, 'Guardado');
  assert.equal((await a.c.historial(key)).length, 1);
  n.lleno = false;
  await a.c.enviar(guardar(editar(key, 'Pendiente', 1)));
  assert.equal(a.estados.at(-1)[0], 'local');
});

test('una parte se asigna en una revisión y solo su responsable puede liberarla', async () => {
  const n = navegador(), a = pestaña({ navegador: n }), b = pestaña({ navegador: n });
  await Promise.all([a.c.iniciar(), b.c.iniciar()]);
  const tomar = '060.reparto', marca = '060.estado';
  const lote = await a.c.enviar(guardar(editar(tomar, 'Inés'), editar(marca, 'revisada')));
  assert.equal(lote[0].rev, lote[1].rev);
  const perder = { ...guardar(editar(tomar, '', lote[0].rev)), author: 'Mora' };
  await assert.rejects(b.c.enviar(perder), err => err.status === 409 && err.message.includes('Inés'));
  await assert.rejects(b.c.enviar(guardar(editar(tomar, 'Otra persona', lote[0].rev))), /Revisa/);
  await assert.rejects(b.c.enviar(guardar(editar(marca, 'desconocido', lote[1].rev))), /Revisa/);
  await a.c.enviar(guardar(editar(tomar, '', lote[0].rev)));
  assert.equal(b.actual().entradas.find(e => e.key === tomar).value, '');
});

test('al restaurar nota y diálogo añadido queda el historial incluso después de reabrir', async () => {
  const n = navegador(), a = pestaña({ navegador: n });
  await a.c.iniciar();
  for (const campo of ['060.nota', '060.agregar']) {
    const [anterior] = await a.c.enviar(guardar(editar(campo, 'Pip\nAhí estás.')));
    await a.c.enviar(guardar(editar(campo, '', anterior.rev)));
  }
  await a.c.cerrar();
  const b = pestaña({ navegador: n });
  await b.c.iniciar();
  for (const campo of ['060.nota', '060.agregar']) {
    assert.equal(b.actual().entradas.find(e => e.key === campo).value, '');
    assert.deepEqual(json(await b.c.historial(campo)).map(e => e.value), ['', 'Pip\nAhí estás.']);
  }
});

const remoto = () => pestaña({ protocol: 'https:', red: true });
const datos = (rev, entradas = []) => ({ rev, entradas, usuarios: [], reservas: [], owner: false });

test('el cursor avanza solo al sincronizar. Un sondeo antiguo aporta otras líneas sin pisar un guardado reciente', async () => {
  const p = remoto();
  const inicio = p.c.iniciar();
  const primera = p.solicitudes[0];
  assert.equal(primera.url, '/api/sala');
  assert.equal(primera.opciones.method, 'POST');
  assert.equal(primera.opciones.credentials, 'same-origin');
  assert.equal(primera.opciones.headers['X-Revision'], '1');
  assert.deepEqual(primera.cuerpo, { op: 'sync', desde: 0, version: 'v1', session: p.c.session });
  primera.responder(datos(1, [entrada(key, 'Primero', 1)]));
  await inicio;
  const sincronizar = p.siguiente();
  const guardarEnRed = p.c.enviar(guardar(editar(key, 'Mío', 1)));
  const mio = entrada(key, 'Mío', 4);
  p.solicitudes[2].responder({ ...datos(4, [mio]), owner: true });
  assert.deepEqual(json(await guardarEnRed), [mio]);
  p.solicitudes[1].responder(datos(3, [entrada(otro, 'Otra línea', 2), entrada(key, 'Anterior', 3)]));
  await sincronizar;
  assert.equal(p.actual().owner, true);
  assert.equal(p.actual().rev, 4);
  assert.deepEqual(json(p.actual().entradas), [mio, entrada(otro, 'Otra línea', 2)]);
  const otroSondeo = p.siguiente();
  assert.equal(p.solicitudes[3].cuerpo.desde, 3);
  p.c.cerrar();
  assert.equal(p.solicitudes[3].opciones.signal.aborted, true);
  await otroSondeo;
  assert.equal(p.tiempos.size, 0);
});

test('conflicto de red, historial, invitación y pérdida de acceso', async () => {
  const p = remoto(), e = entrada(key, 'Otra propuesta', 6);
  const inicio = p.c.iniciar();
  p.solicitudes[0].responder(datos(5));
  await inicio;
  const intento = p.c.enviar(guardar(editar(key, 'Revisar')));
  p.solicitudes.at(-1).responder({ error: 'Conflicto', actual: e }, 409);
  await assert.rejects(intento, err => err.status === 409 && err.actual.value === e.value);
  const historia = p.c.historial(key);
  assert.equal(p.solicitudes.at(-1).cuerpo.op, 'historial');
  p.solicitudes.at(-1).responder({ entradas: [e] });
  assert.deepEqual(await historia, [e]);
  const url = p.c.invitar(true);
  assert.equal(p.solicitudes.at(-1).cuerpo.rotar, true);
  p.solicitudes.at(-1).responder({ url: 'https://ejemplo.test/revisar' });
  assert.equal(await url, 'https://ejemplo.test/revisar');
  const salida = p.siguiente();
  p.solicitudes.at(-1).responder({ error: 'Invitación vencida' }, 401);
  await salida;
  assert.equal(p.estados.at(-1)[0], 'sin acceso');
  assert.equal(p.tiempos.size, 0);
  await assert.rejects(p.c.invitar(), /invitación válida/);
});

test('al reconectar se conservan las entradas y se reintenta desde la misma revisión', async () => {
  const p = remoto();
  const inicio = p.c.iniciar();
  p.solicitudes[0].responder(datos(8, [entrada(key, 'Primero', 8)]));
  await inicio;
  const interrupcion = p.siguiente();
  p.solicitudes[1].reject(new Error('Sin red'));
  await interrupcion;
  assert.equal(p.estados.at(-1)[0], 'sin conexión');
  assert.equal(p.actual().entradas[0].value, 'Primero');
  const vuelta = p.siguiente();
  assert.equal(p.solicitudes[2].cuerpo.desde, 8);
  p.solicitudes[2].responder(datos(9, [entrada(otro, 'Después', 9)]));
  await vuelta;
  assert.equal(p.estados.at(-1)[0], 'conectado');
  assert.equal(p.actual().entradas.length, 2);
  p.c.cerrar();
});
