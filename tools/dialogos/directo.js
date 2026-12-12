// Broadcast efímero, sin almacenamiento ni reenvío de borradores al reconectar.
// https://supabase.com/docs/guides/realtime/protocol (Phoenix, tramas JSON 1.0.0)
(() => {
  'use strict';
  const hex = /^[a-f0-9]{64}$/i;
  const codificar = new TextEncoder();
  const decodificar = new TextDecoder('utf-8', { fatal: true });
  const objeto = valor => valor && typeof valor === 'object' && !Array.isArray(valor);
  const maximo = 65536; // También cabe un campo de 8000 caracteres de cuatro bytes.

  function base64(bytes) {
    let texto = '';
    for (let i = 0; i < bytes.length; i += 8192)
      texto += String.fromCharCode(...bytes.subarray(i, i + 8192));
    return btoa(texto);
  }
  const binario = texto => Uint8Array.from(atob(texto), c => c.charCodeAt(0));

  async function acceso(r) {
    if (!objeto(r) || !hex.test(r.canal) || !hex.test(r.llave) ||
        typeof r.anon !== 'string' || !r.anon || r.anon.startsWith('sb_secret_')) return null;
    const destino = new URL(r.url);
    if (destino.protocol !== 'https:' || !/^[a-z0-9-]+\.supabase\.co$/i.test(destino.hostname) ||
        destino.username || destino.password || destino.port || destino.pathname !== '/' ||
        destino.search || destino.hash) return null;
    destino.protocol = 'wss:';
    destino.pathname = '/realtime/v1/websocket';
    destino.searchParams.set('apikey', r.anon);
    destino.searchParams.set('vsn', '1.0.0');
    const bytes = Uint8Array.from(r.llave.match(/../g), par => parseInt(par, 16));
    try {
      const clave = await crypto.subtle.importKey('raw', bytes, 'AES-GCM', false, ['encrypt', 'decrypt']);
      return { clave, destino: destino.href, topic: 'realtime:' + r.canal };
    } finally { bytes.fill(0); }
  }

  function crear({ session, version, recibir, estado }) {
    let actual = null, reintento = null, listo = null, demora = 550, secuencia = 0;
    const vistos = new Map();

    function avisar(valor) {
      if (listo === valor) return;
      listo = valor;
      estado(valor);
    }

    // Cada intento tiene su propia identidad. Tras cerrar o renovar, ni respuestas
    // HTTP tardías ni operaciones criptográficas pendientes pueden llegar a la vista.
    function cortar(c, repetir) {
      if (!c || c !== actual) return;
      actual = null;
      clearTimeout(c.reloj);
      c.peticion.abort();
      c.clave = null;
      if (c.ws) {
        c.ws.onopen = c.ws.onmessage = c.ws.onerror = c.ws.onclose = null;
        c.ws.close();
      }
      if (repetir) {
        reintento = setTimeout(() => { reintento = null; iniciar(); }, demora + Math.random() * 300);
        demora = Math.min(15000, demora * 2);
      }
      avisar(false);
    }

    function publicar(c, evento, payload, ref) {
      if (actual !== c || c.ws.readyState !== 1) return false;
      const mensaje = { topic: c.topic, event: evento, payload, ref, join_ref: c.union };
      if (evento === 'heartbeat') {
        mensaje.topic = 'phoenix';
        delete mensaje.join_ref;
      }
      try { c.ws.send(JSON.stringify(mensaje)); return true; }
      catch { cortar(c, true); return false; }
    }

    function latido(c) {
      if (c !== actual) return;
      if (c.pendiente) return cortar(c, true);
      c.pendiente = String(++c.ref);
      if (publicar(c, 'heartbeat', {}, c.pendiente))
        c.reloj = setTimeout(() => latido(c), 20000);
    }

    async function abrir(c, sobre) {
      if (!objeto(sobre) || typeof sobre.iv !== 'string' || sobre.iv.length !== 16 ||
          typeof sobre.datos !== 'string' || sobre.datos.length > 87500) return;
      let paquete;
      try {
        const iv = binario(sobre.iv);
        if (iv.length !== 12) return;
        const plano = await crypto.subtle.decrypt({ name: 'AES-GCM', iv, additionalData: c.contexto },
          c.clave, binario(sobre.datos));
        if (c !== actual || plano.byteLength > maximo) return;
        paquete = JSON.parse(decodificar.decode(plano));
      } catch { return; } // Tramas inválidas o clave de otra generación.
      if (!objeto(paquete) || !objeto(paquete.contenido)) return;
      const { emisor, orden, fecha } = paquete;
      if (typeof emisor !== 'string' || !emisor || emisor.length > 128 || emisor === session ||
          !Number.isSafeInteger(orden) || orden <= 0 || !Number.isSafeInteger(fecha) ||
          Math.abs(Date.now() - fecha) > 45000 || orden <= (vistos.get(emisor) || 0)) return;
      vistos.set(emisor, orden);
      recibir({ ...paquete.contenido, session: emisor });
    }

    function mensaje(c, texto) {
      if (c !== actual || typeof texto !== 'string' || texto.length > 90000) return;
      let m;
      try { m = JSON.parse(texto); } catch { return; }
      if (!objeto(m)) return;
      if (m.topic === 'phoenix' && m.event === 'phx_reply' && m.ref === c.pendiente) {
        if (m.payload?.status === 'ok') c.pendiente = null;
        else cortar(c, true);
        return;
      }
      if (m.topic !== c.topic) return;
      if (m.event === 'phx_error' || m.event === 'phx_close' ||
          (m.event === 'system' && m.payload?.status === 'error')) return cortar(c, true);
      if (!c.unido && m.event === 'phx_reply' && m.ref === c.union) {
        if (m.payload?.status !== 'ok') return cortar(c, true);
        clearTimeout(c.reloj);
        demora = 550;
        c.unido = true;
        c.reloj = setTimeout(() => latido(c), 20000);
        avisar(true);
      } else if (c.unido && m.event === 'broadcast' && m.payload?.type === 'broadcast' &&
                 m.payload.event === 'v1') {
        return abrir(c, m.payload.payload);
      }
    }

    async function iniciar() {
      if (actual || reintento !== null) return;
      if (globalThis.location?.protocol === 'file:' || !globalThis.crypto?.subtle ||
          typeof WebSocket === 'undefined') return avisar(false);
      const c = { peticion: new AbortController(), ref: 1, union: '1', unido: false };
      actual = c;
      c.reloj = setTimeout(() => cortar(c, true), 15000);
      try {
        const r = await fetch('/api/sala', {
          method: 'POST', mode: 'same-origin', credentials: 'same-origin', cache: 'no-store', redirect: 'error',
          headers: { 'Content-Type': 'application/json', 'X-Revision': '1' },
          body: JSON.stringify({ op: 'enVivo', session, version }), signal: c.peticion.signal
        });
        if (actual !== c) return;
        if (!r.ok) return cortar(c, r.status === 429 || r.status >= 500);
        const config = await acceso(await r.json());
        if (actual !== c) return;
        if (!config) return cortar(c, false);
        c.clave = config.clave;
        c.topic = config.topic;
        c.contexto = codificar.encode(JSON.stringify(['v1', version, c.topic]));
        const ws = c.ws = new WebSocket(config.destino);
        ws.onopen = () => publicar(c, 'phx_join', { config: {
          broadcast: { self: false, ack: false }, presence: { enabled: false },
          postgres_changes: [], private: false
        } }, c.union);
        ws.onmessage = e => mensaje(c, e.data);
        ws.onclose = ws.onerror = () => cortar(c, true);
      } catch { cortar(c, true); }
    }

    async function enviar(obj) {
      const c = actual;
      if (!c?.unido || !objeto(obj) || c.ws.bufferedAmount > 262144) return false;
      try {
        const fecha = Date.now();
        secuencia = Math.max(secuencia + 1, fecha * 16);
        const plano = codificar.encode(JSON.stringify({ emisor: session, orden: secuencia, fecha, contenido: obj }));
        if (plano.length > maximo) return false;
        const iv = crypto.getRandomValues(new Uint8Array(12));
        const datos = await crypto.subtle.encrypt({ name: 'AES-GCM', iv, additionalData: c.contexto }, c.clave, plano);
        if (c !== actual) return false;
        return publicar(c, 'broadcast', { type: 'broadcast', event: 'v1',
          payload: { iv: base64(iv), datos: base64(new Uint8Array(datos)) }
        }, String(++c.ref));
      } catch { return false; }
    }

    function cerrar() {
      clearTimeout(reintento);
      reintento = null;
      demora = 550;
      cortar(actual, false);
    }
    function renovar() { cerrar(); return iniciar(); }
    return { iniciar, enviar, cerrar, renovar };
  }

  globalThis.Directo = Object.freeze({ crear });
})();
