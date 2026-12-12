// node --test tools/dialogos/tests/directo.cjs
// Web Crypto real, reloj manual y transporte simulado. Sin proyecto ni llaves reales.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { randomBytes, webcrypto } = require('node:crypto');

const codigo = fs.readFileSync(path.join(__dirname, '..', 'directo.js'), 'utf8');
const hexadecimal = () => randomBytes(32).toString('hex');
const config = () => ({ url: 'https://sala-test.supabase.co', anon: 'publica-de-prueba',
  canal: hexadecimal(), llave: hexadecimal() });
const copia = x => JSON.parse(JSON.stringify(x));
const respuesta = (r, status = 200) => ({ ok: status === 200, status, json: async () => copia(r) });

function equipo(session, sala, version = 'prueba-1') {
  const mensajes = [], estados = [], solicitudes = [], sockets = [], relojes = new Map();
  let tiempo = 1700000000000, id = 0;
  class Socket {
    constructor(url) {
      this.url = new URL(url);
      this.frames = [];
      this.readyState = 0;
      sockets.push(this);
    }
    send(json) { this.frames.push(JSON.parse(json)); }
    close() { this.readyState = 3; this.onclose?.(); }
    abrir() { this.readyState = 1; this.onopen(); return this.frames[0]; }
    mensaje(objeto) { return this.onmessage?.({ data: JSON.stringify(objeto) }); }
    contestar(m, status = 'ok') {
      return this.mensaje({ topic: m.topic, ref: m.ref, event: 'phx_reply', payload: { status, response: {} } });
    }
  }
  const entorno = {
    crypto: webcrypto, WebSocket: Socket, AbortController, TextEncoder, TextDecoder, btoa, atob, URL,
    location: { protocol: 'https:' }, Date: class extends Date { static now() { return tiempo; } },
    setTimeout(fn, ms) { relojes.set(++id, { fn, ms }); return id; },
    clearTimeout(k) { relojes.delete(k); },
    fetch(url, opciones) {
      solicitudes.push({ url, ...opciones });
      return typeof sala === 'function' ? sala() : respuesta(sala);
    }
  };
  vm.runInNewContext(codigo, entorno);
  const cliente = entorno.Directo.crear({ version, session,
    estado: s => estados.push(s), recibir: m => mensajes.push(copia(m)) });
  async function conectar(renovar = false) {
    if (renovar) await cliente.renovar();
    else await cliente.iniciar();
    const ws = sockets.at(-1);
    ws.contestar(ws.abrir());
    return ws;
  }
  function siguiente() {
    assert.equal(relojes.size, 1);
    const [k, timer] = [...relojes][0];
    relojes.delete(k);
    tiempo += timer.ms;
    timer.fn();
    return timer.ms;
  }
  return { cliente, ambiente: entorno, estados, mensajes, solicitudes, sockets, relojes, conectar,
    siguiente, avanzar: ms => { tiempo += ms; } };
}

test('solicita acceso por sesión, se une por Phoenix 1.0.0 y espera la confirmación correcta', async () => {
  const sala = config(), a = equipo('uno', sala);
  assert.equal(await a.cliente.enviar({ texto: 'Antes' }), false);
  await Promise.all([a.cliente.iniciar(), a.cliente.iniciar()]);
  assert.equal(a.solicitudes.length, 1);
  const req = a.solicitudes[0];
  assert.equal(req.url, '/api/sala');
  assert.equal(req.method, 'POST');
  assert.equal(req.credentials, 'same-origin');
  assert.equal(req.headers['X-Revision'], '1');
  assert.equal(req.headers['Content-Type'], 'application/json');
  assert.deepEqual(JSON.parse(req.body), { op: 'enVivo', session: 'uno', version: 'prueba-1' });
  const ws = a.sockets[0];
  assert.equal(ws.url.origin, 'wss://sala-test.supabase.co');
  assert.equal(ws.url.pathname, '/realtime/v1/websocket');
  assert.equal(ws.url.searchParams.get('vsn'), '1.0.0');
  assert.equal(ws.url.searchParams.get('apikey'), sala.anon);
  assert.ok(!ws.url.href.includes(sala.llave));
  const join = ws.abrir();
  assert.equal(join.event, 'phx_join');
  assert.equal(join.topic, 'realtime:' + sala.canal);
  assert.equal(join.ref, join.join_ref);
  assert.deepEqual(join.payload.config.broadcast, { ack: false, self: false });
  assert.equal(join.payload.config.presence.enabled, false);
  ws.contestar({ ...join, ref: 'otra' });
  assert.equal(await a.cliente.enviar({ texto: 'Durante' }), false);
  ws.contestar(join);
  assert.deepEqual(a.estados, [true]);
  a.cliente.cerrar();
  assert.deepEqual(a.estados, [true, false]);
  assert.equal(a.relojes.size, 0);
});

test('solo el sobre viaja en claro, con IV aleatorio y emisor autenticado dentro del cifrado', async () => {
  const sala = config(), a = equipo('autor-alfa', sala), b = equipo('autor-beta', sala);
  const [origen, destino] = await Promise.all([a.conectar(), b.conectar()]);
  const evento = { session: 'fal falsa', author: 'Inés', key: '060.texto.0', cursor: [1, 7],
    value: 'Pip y Elio\n' + '🐾'.repeat(7900) };
  assert.ok(await a.cliente.enviar(evento));
  assert.ok(await a.cliente.enviar(evento));
  const [, uno, dos] = origen.frames;
  assert.equal(uno.event, 'broadcast');
  assert.equal(uno.join_ref, origen.frames[0].join_ref);
  assert.equal(uno.payload.type, 'broadcast');
  assert.equal(Buffer.from(uno.payload.payload.iv, 'base64').length, 12);
  assert.notEqual(uno.payload.payload.iv, dos.payload.payload.iv);
  for (const dato of ['autor-alfa', 'Inés', '060.texto.0', 'Pip y Elio', sala.llave])
    assert.ok(!JSON.stringify(origen.frames).includes(dato));
  await destino.mensaje(uno);
  await origen.mensaje(uno);
  assert.deepEqual(a.mensajes, []);
  assert.deepEqual(b.mensajes, [{ ...evento, session: 'autor-alfa' }]);
});

test('rechaza contenido alterado, mensajes viejos, repetidos, desordenados, ajenos e inválidos', async () => {
  const sala = config(), a = equipo('a', sala), b = equipo('b', sala);
  const [origen, destino] = await Promise.all([a.conectar(), b.conectar()]);
  for (let i = 1; i <= 3; i++) await a.cliente.enviar({ i });
  const [, uno, dos, tres] = origen.frames;
  const roto = copia(dos);
  const bytes = Buffer.from(roto.payload.payload.datos, 'base64');
  bytes[0] ^= 1;
  roto.payload.payload.datos = bytes.toString('base64');
  await destino.onmessage({ data: '{' });
  await destino.onmessage({ data: 'x'.repeat(100000) });
  for (const m of [null, [], roto, { ...dos, topic: 'realtime:otro' },
      { ...dos, payload: { ...dos.payload, payload: { iv: '!', datos: 'invalido' } } }])
    await destino.mensaje(m);
  assert.equal(b.mensajes.length, 0);
  await destino.mensaje(dos);
  await destino.mensaje(dos);
  await destino.mensaje(uno);
  b.avanzar(46000);
  await destino.mensaje(tres);
  assert.deepEqual(b.mensajes, [{ i: 2, session: 'a' }]);
  for (const c of [equipo('c', { ...sala, llave: hexadecimal() }), equipo('d', sala, 'otra-versión'),
                    equipo('e', { ...sala, canal: hexadecimal() })]) {
    const socket = await c.conectar();
    await socket.mensaje({ ...dos, topic: socket.frames[0].topic });
    assert.deepEqual(c.mensajes, []);
  }
});

test('al rotar se invalidan el socket y las operaciones de cifrado pendientes', async () => {
  const sala = config(), a = equipo('a', sala), b = equipo('b', sala);
  const [origen, destino] = await Promise.all([a.conectar(), b.conectar()]);
  await a.cliente.enviar({ x: 'inicial' });
  const procesando = destino.mensaje(origen.frames[1]);
  const anterior = destino.onmessage;
  const envio = b.cliente.enviar({ x: 'sin salida' });
  Object.assign(sala, config());
  const [origen2, destino2] = await Promise.all([a.conectar(true), b.conectar(true)]);
  await procesando;
  assert.equal(await envio, false);
  await anterior({ data: JSON.stringify(origen.frames[1]) });
  assert.equal(destino.readyState, 3);
  assert.equal(destino.frames.length, 1);
  assert.deepEqual(b.mensajes, []);
  assert.equal(b.solicitudes.length, 2);
  assert.deepEqual(b.estados, [true, false, true]);
  await a.cliente.enviar({ x: 'actual' });
  await destino2.mensaje(origen2.frames[1]);
  assert.deepEqual(b.mensajes, [{ x: 'actual', session: 'a' }]);
});

test('el latido se confirma en phoenix. Si se pierde, vuelve a pedir acceso y se puede cancelar', async () => {
  const a = equipo('a', config()), ws = await a.conectar();
  assert.ok(a.siguiente() <= 25000);
  const pulso = ws.frames.at(-1);
  assert.equal(pulso.topic, 'phoenix');
  assert.equal(pulso.event, 'heartbeat');
  assert.deepEqual(pulso.payload, {});
  assert.equal(pulso.join_ref, undefined);
  ws.contestar(pulso);
  a.siguiente();
  assert.equal(ws.frames.at(-1).event, 'heartbeat');
  a.siguiente();
  assert.equal(ws.readyState, 3);
  assert.deepEqual(a.estados, [true, false]);
  assert.ok(a.siguiente() >= 500);
  assert.equal(a.solicitudes.length, 2);
  a.cliente.cerrar();
  assert.equal(a.solicitudes[1].signal.aborted, true);
  assert.equal(a.relojes.size, 0);
});

test('un cierre invalida el acceso en curso y no reintenta tras perder el permiso', async () => {
  let responder;
  const a = equipo('a', () => new Promise(resolve => { responder = resolve; }));
  const pendiente = a.cliente.iniciar();
  a.cliente.cerrar();
  responder(respuesta(config()));
  await pendiente;
  assert.equal(a.sockets.length, 0);
  assert.equal(a.relojes.size, 0);
  const b = equipo('b', () => respuesta({}, 401));
  await b.cliente.iniciar();
  assert.deepEqual(b.estados, [false]);
  assert.equal(b.relojes.size, 0);
  assert.equal(b.sockets.length, 0);
});

test('el archivo local no pide acceso y un destino no autorizado no recibe la clave pública', async () => {
  const a = equipo('a', config());
  a.ambiente.location.protocol = 'file:';
  await a.cliente.iniciar();
  assert.equal(a.solicitudes.length, 0);
  for (const url of ['https://prueba.supabase.co.ejemplo.test', 'http://prueba.supabase.co', 'https://otro.test']) {
    const b = equipo('b', { ...config(), url });
    await b.cliente.iniciar();
    assert.equal(b.sockets.length, 0);
    assert.equal(b.relojes.size, 0);
  }
});
