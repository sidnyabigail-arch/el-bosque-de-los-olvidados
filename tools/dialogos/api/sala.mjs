// Solo esta función puede leer el guion. Los enlaces de invitación rotan junto
// con las sesiones de invitados. El secreto de administración no viaja en cookies.
import { createHmac, timingSafeEqual } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import postgres from 'postgres';

const ruta = nombre => readFileSync(join(process.cwd(), 'privado', nombre), 'utf8');
const { version, campos, imagenes = [] } = JSON.parse(ruta('campos.json'));
const catalogo = new Set(imagenes);
const imagenSolicitada = req => new URL(req.url || '/', 'https://sala.local').searchParams.get('imagen');
const secreto = process.env.SALA_KEY?.trim();
const firma = mensaje => createHmac('sha256', secreto).update(mensaje).digest('hex');
const igual = (a,b) => typeof a === 'string' && /^[a-f0-9]{64}$/.test(a) && timingSafeEqual(Buffer.from(a), Buffer.from(b));
// Una invitación retirada tampoco debe revivir al cambiar la edición del guion.
const sello = (uso, rol) => firma(uso + ':' + rol + (rol.endsWith('admin') ? '' : ':' + version));
const firmar = (uso, rol) => rol + '.' + sello(uso, rol);
const fallo = (status, message, actual) => { throw Object.assign(new Error(message), {status, actual}); };
const denegar = () => fallo(401, 'Necesitas un enlace de acceso vigente.');
const validar = (ok, msg = 'Solicitud incorrecta.') => { if (!ok) fallo(400, msg); };
const cookie = '__Host-revision';
let conexion, inicio, lectura;
async function conectar() {
  if (!conexion) {
    const url = new URL(process.env.POSTGRES_URL);
    url.search = '';
    conexion = postgres(url.toString(), { ssl: 'require', prepare: false, max: 3, idle_timeout: 10,
      connect_timeout: 8, onnotice: () => {} });
  }
  const db = conexion;
  inicio ??= db.begin(async tx => {
    await tx`select pg_advisory_xact_lock(29487351)`;
    await tx`create schema if not exists revision`;
    await tx`create table if not exists revision.salas (
        id text primary key, rev integer not null default 1, gen integer not null default 1,
        reservas jsonb not null default '[]', usuarios jsonb not null default '[]')`;
    await tx`create table if not exists revision.cambios (
        sala text references revision.salas(id), key text, rev integer, value text not null,
        author text not null, at_ms bigint not null, primary key(sala,key,rev))`;
    await tx`create index if not exists cambios_rev on revision.cambios(sala,rev)`;
    await tx`insert into revision.salas (id) values (${version}), (${version+'-qa'}) on conflict do nothing`;
  }).catch(error => { inicio = undefined; throw error; });
  await inicio;
  return db;
}
function autenticar(token, login) {
  if (login && igual(token, secreto)) return 'admin';
  if (login && igual(token, firma('pruebas-owner'))) return 'qa-admin';
  const [rol, mac, extra] = String(token || '').split('.');
  if (extra !== undefined || !/^(qa-)?(admin|[1-9][0-9]{0,9})$/.test(rol) ||
      (login && rol.endsWith('admin')) || !igual(mac, sello(login ? 'enlace' : 'sesion', rol))) denegar();
  return rol;
}
const entrada = ({key, rev, value, author, at_ms}) => ({key, rev, value, author, at: Number(at_ms)});
function campo(key) {
  validar(typeof key === 'string' && Object.hasOwn(campos, key), 'Ese campo no existe en esta edición.');
}
function autorValido(s) {
  validar(typeof s === 'string' && s.trim() && [...s].length <= 40 && !/\p{Cc}/u.test(s), 'Escribe un nombre de hasta 40 caracteres.');
  return s.trim();
}
async function operar(req, res) {
  if (!secreto || !/^[a-f0-9]{64}$/.test(secreto)) fallo(503, 'Sala pendiente de configuración.');
  const lecturaWeb = req.method === 'GET';
  if (!lecturaWeb) validar(req.method === 'POST' && req.headers['x-revision'] === '1' &&
    req.headers['content-type']?.split(';')[0] === 'application/json');
  const b = lecturaWeb ? {} : req.body;
  validar(b && typeof b === 'object');
  const {op, session, key} = b;
  const login = op === 'login';
  const token = login ? b.clave : req.headers.cookie?.split(/;\s*/).find(c => c.startsWith(cookie+'='))?.slice(cookie.length+1);
  const rol = autenticar(token, login);
  const qa = rol.startsWith('qa-'), owner = rol.endsWith('admin');
  const id = version + (qa ? '-qa' : '');
  const acceso = s => { if (!owner && String(s.gen) !== rol.replace(/^qa-/,'')) denegar(); };
  const db = await conectar();
  const leer = async () => {
    const [s] = await db`select * from revision.salas where id = ${id}`;
    acceso(s);
    return s;
  };
  if (login || lecturaWeb || op === 'sesion') {
    await leer();
    const imagen = lecturaWeb ? imagenSolicitada(req) : null;
    if (imagen !== null) {
      if (!/^[a-zA-Z0-9-]+$/.test(imagen) || !catalogo.has(imagen)) fallo(404, 'Imagen no disponible.');
      const archivo = readFileSync(join(process.cwd(), 'privado', 'imagenes', imagen + '.webp'));
      res.setHeader('Content-Type', 'image/webp');
      res.end(archivo);
      return;
    }
    // La invitación sigue vigente al volver otro día. Solo se extiende una
    // sesión después de verificar la generación actual del enlace en la sala.
    res.setHeader('Set-Cookie', cookie+'='+firmar('sesion', rol)+'; HttpOnly; Secure; Path=/; SameSite=Lax; Max-Age=31536000');
    if (!lecturaWeb) return {ok:true};
    lectura ??= ruta('lectura.html');
    res.setHeader('Content-Type', 'text/html; charset=utf-8');
    res.end(lectura);
    return;
  }
  if (b.version !== version) fallo(409, 'Hay una edición nueva del guion. Recarga la página.');
  validar(typeof session === 'string' && /^[0-9a-f-]{36}$/.test(session));
  const vivos = lista => lista.filter(x => x.until > Date.now());
  if (op === 'enVivo') {
    const s = await leer();
    // Solo se usa la clave pública del proyecto. El canal y el material de
    // cifrado son diferentes para cada sala y se renuevan con la invitación.
    const url = process.env.SUPABASE_URL || process.env.NEXT_PUBLIC_SUPABASE_URL;
    const anon = process.env.SUPABASE_PUBLISHABLE_KEY || process.env.SUPABASE_ANON_KEY;
    if (!url || !anon || anon.startsWith('sb_secret_') || !/^https:\/\/[a-z0-9-]+\.supabase\.co\/?$/.test(url))
      fallo(503, 'La vista en directo no está disponible.');
    const alcance = id+':'+s.gen;
    return {url,anon,canal:firma('presencia:'+alcance),llave:firma('cifrado:'+alcance)};
  }
  const respuesta = (s, entradas) => ({rev:s.rev, entradas, owner, generacion:s.gen, reservas:vivos(s.reservas), usuarios:vivos(s.usuarios)});
  if (op === 'sync') {
    const {desde} = b;
    validar(Number.isSafeInteger(desde) && desde >= 0);
    const fin = Date.now()+12000;
    let s = await leer();
    while (s.rev === desde && Date.now() < fin && !res.destroyed) {
      await new Promise(ok => setTimeout(ok, 750));
      s = await leer();
    }
    const filas = s.rev === desde ? [] : await db`select distinct on (key) key, rev, value, author, at_ms
        from revision.cambios where sala=${id} and rev > ${desde} and rev <= ${s.rev} order by key, rev desc`;
    return respuesta(s, filas.map(entrada));
  }
  if (op === 'historial') {
    campo(key);
    await leer();
    const filas = await db`select * from revision.cambios where sala=${id} and key=${key} order by rev desc`;
    return {entradas:filas.map(entrada)};
  }
  if (op === 'invitar' && !owner) denegar();
  validar(['invitar','guardar','presencia','reservar','soltar','salir'].includes(op));
  return db.begin(async tx => {
    const [s] = await tx`select * from revision.salas where id=${id} for update`;
    acceso(s);
    if (op === 'invitar') {
      if (b.rotar === true) {
        s.gen++;
        await tx`update revision.salas set gen=${s.gen}, rev=rev+1, reservas='[]', usuarios='[]' where id=${id}`;
      }
      const invitacion = firmar('enlace', (qa ? 'qa-' : '')+s.gen);
      return {url:'https://'+req.headers.host+'/#clave='+invitacion};
    }
    if (op === 'salir') {
      s.usuarios = vivos(s.usuarios).filter(x => x.session !== session);
      s.reservas = vivos(s.reservas).filter(x => x.session !== session);
      await tx`update revision.salas set rev=rev+1, usuarios=${tx.json(s.usuarios)}, reservas=${tx.json(s.reservas)} where id=${id}`;
      return {ok:true};
    }
    const author = autorValido(b.author);
    const at = Date.now(), until = at + 45000;
    const usuario = {session, author, until};
    const anteriores = vivos(s.usuarios);
    s.usuarios = [...anteriores.filter(x => x.session !== session), usuario];
    s.reservas = vivos(s.reservas);
    function comprobar(k) {
      campo(k);
      const otra = s.reservas.find(x => x.key === k && x.session !== session);
      if (otra) fallo(409, otra.author + ' está editando este campo.');
    }
    const entradas = [];
    let publicar = true;
    if (op === 'presencia') {
      publicar = !anteriores.some(x => x.session === session && x.author === author);
      for (const reserva of s.reservas) if (reserva.session === session) Object.assign(reserva, usuario);
    } else if (op === 'reservar' || op === 'soltar') {
      campo(key);
      s.reservas = s.reservas.filter(x => x.session !== session || (op === 'soltar' && x.key !== key));
      if (op === 'reservar') {
        comprobar(key);
        s.reservas.push({key, ...usuario});
      }
    } else {
      const edits = b.ediciones;
      validar(Array.isArray(edits) && edits.length > 0 && edits.length <= Object.keys(campos).length);
      const keys = new Set();
      for (const e of edits) {
        validar(e && typeof e === 'object' && !keys.has(e.key) && Number.isSafeInteger(e.base) && e.base >= 0);
        comprobar(e.key);
        keys.add(e.key);
        validar(typeof e.value === 'string' && [...e.value].length <= campos[e.key] && !e.value.includes('\0'));
        if (e.key.endsWith('.estado')) validar(['','revisada'].includes(e.value));
        if (e.key.endsWith('.reparto')) validar(!e.value || e.value === author);
      }
      const previas = await tx`select distinct on (key) * from revision.cambios where sala=${id}
          and key in ${tx([...keys])} order by key,rev desc`;
      const actual = new Map(previas.map(x => [x.key, entrada(x)]));
      for (const e of edits) {
        const previa = actual.get(e.key);
        if ((previa?.rev ?? 0) !== e.base) fallo(409, 'El texto cambió. Revisa la última propuesta antes de guardar.', previa);
        if (e.key.endsWith('.reparto') && previa?.value && previa.value !== author)
          fallo(409, 'Este capítulo ya lo tomó ' + previa.value + '.');
        entradas.push({key:e.key, value:e.value, author, at, rev:s.rev+1});
      }
      s.reservas = s.reservas.filter(x => x.session !== session || !keys.has(x.key));
      const filas = entradas.map(e => ({sala:id, key:e.key, rev:e.rev, value:e.value, author, at_ms:at}));
      await tx`insert into revision.cambios ${tx(filas)}`;
    }
    if (publicar) s.rev++;
    await tx`update revision.salas set rev=${s.rev}, reservas=${tx.json(s.reservas)}, usuarios=${tx.json(s.usuarios)} where id=${id}`;
    return respuesta(s, entradas);
  });
}
export default async function sala(req, res) {
  res.setHeader('Cache-Control', 'private, no-store, max-age=0');
  res.setHeader('Vary', 'Cookie');
  try {
    const r = await operar(req, res);
    if (r !== undefined) res.status(200).json(r);
  } catch (e) {
    if (res.writableEnded || res.destroyed) return;
    if (req.method === 'GET' && e.status === 401 && imagenSolicitada(req) === null) {
      res.writeHead(303, {Location:'/'}); res.end(); return;
    }
    if (e.status) res.status(e.status).json({error:e.message, actual:e.actual});
    else {
      console.error('Sala', e.name, e.code || 'interno', e.routine || '');
      res.status(503).json({error:'La sala no está disponible en este momento. Vuelve a intentarlo.'});
    }
  }
}
