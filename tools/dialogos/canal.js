// Sin dependencias de la vista. La sala remota y las pestañas locales mantienen
// el mismo contrato de revisión por campo, incluidas las vueltas al texto base.
(() => {
  'use strict';

  const duracion = 45000;
  const numero = n => Number.isSafeInteger(n) && n >= 0;
  const copiar = lista => lista.map(x => typeof x === 'object' && x ? { ...x } : x);
  const error = (mensaje, status, actual) => Object.assign(new Error(mensaje), { status, actual });
  const esEntrada = e => e && typeof e.key === 'string' && typeof e.value === 'string' &&
    typeof e.author === 'string' && numero(e.at) && numero(e.rev);

  function uuid() {
    if (crypto.randomUUID) return crypto.randomUUID();
    const b = crypto.getRandomValues(new Uint8Array(16));
    b[6] = (b[6] & 15) | 64;
    b[8] = (b[8] & 63) | 128;
    return Array.from(b, (v, i) => ([4, 6, 8, 10].includes(i) ? '-' : '') +
      v.toString(16).padStart(2, '0')).join('');
  }

  // En navegadores sin Web Locks, la transacción coordina las pestañas mientras
  // leen y escriben. Los datos se siguen guardando solo en localStorage.
  function exclusivo(nombre, ejecutar) {
    if (window.navigator?.locks?.request) return window.navigator.locks.request(nombre, ejecutar);
    if (!window.indexedDB)
      return Promise.reject(new Error('El navegador no permite coordinar el guardado entre pestañas.'));
    return new Promise((resolve, reject) => {
      const abrir = window.indexedDB.open('elbosque.dialogos.turnos', 1);
      abrir.onupgradeneeded = () => abrir.result.createObjectStore('turnos');
      abrir.onerror = () => reject(abrir.error);
      abrir.onsuccess = () => {
        const db = abrir.result;
        const tx = db.transaction('turnos', 'readwrite');
        db.close();
        tx.onabort = () => reject(tx.error);
        tx.objectStore('turnos').get(nombre).onsuccess = () => {
          try { resolve(ejecutar()); } catch (e) { reject(e); }
        };
      };
    });
  }

  function crear({ version, data, alCambiar, alEstado }) {
    const enRed = /^https?:$/.test(window.location.protocol) && window.__SALA__ === true;
    const session = uuid();
    const almacen = 'elbosque.dialogos.sala.1.' + version;
    const ultimas = new Map(), peticiones = new Set();
    let reservas = [], usuarios = [], owner = !enRed, rev = 0;
    let iniciado, cerrado = false, denegado = false, reloj, anterior = '', primera = true;
    let secuencia = 0, metadatos = 0, desde = 0, pausa = 750, generacion;

    function estado(tipo, mensaje) {
      if (cerrado || anterior === tipo + '\n' + (mensaje || '')) return;
      anterior = tipo + '\n' + (mensaje || '');
      alEstado(tipo, mensaje);
    }

    function recibir(r, orden) {
      if (cerrado || denegado) return;
      if (!numero(r?.rev) || !Array.isArray(r.entradas) || !r.entradas.every(e => esEntrada(e) && e.rev <= r.rev) ||
          (r.reservas !== undefined && !Array.isArray(r.reservas)) ||
          (r.usuarios !== undefined && !Array.isArray(r.usuarios)))
        throw new Error('La respuesta de la sala está incompleta.');
      let cambio = primera || r.rev > rev;
      for (const entrada of r.entradas) {
        if ((ultimas.get(entrada.key)?.rev ?? -1) >= entrada.rev) continue;
        ultimas.set(entrada.key, { ...entrada });
        cambio = true;
      }
      // Un sondeo puede haberse iniciado antes de un guardado que ya contestó.
      // Se incorporan sus otras líneas, sin deshacer reservas o datos más nuevos.
      if (r.rev > rev || (r.rev === rev && orden >= metadatos)) {
        const locks = r.reservas ?? reservas, gente = r.usuarios ?? usuarios;
        const responsable = r.owner ?? owner;
        if (responsable !== owner || JSON.stringify(locks) !== JSON.stringify(reservas) ||
            JSON.stringify(gente) !== JSON.stringify(usuarios)) cambio = true;
        reservas = copiar(locks);
        usuarios = copiar(gente);
        if (numero(r.generacion) && generacion !== r.generacion) {
          generacion = r.generacion;
          cambio = true;
        }
        owner = responsable;
        rev = r.rev;
        metadatos = orden;
      }
      if (cambio) {
        primera = false;
        alCambiar({ entradas: copiar([...ultimas.values()]), reservas: copiar(reservas),
          usuarios: copiar(usuarios), owner, rev, ...(generacion ? { generacion } : {}) });
      }
    }

    function disponible() {
      if (cerrado) throw new Error('Se cerró la sesión de revisión.');
      if (denegado) throw error('Se necesita una invitación válida para entrar.', 401);
    }

    async function post(solicitud) {
      disponible();
      const control = new AbortController();
      const limite = setTimeout(() => control.abort(), 30000);
      peticiones.add(control);
      try {
        const respuesta = await window.fetch('/api/sala', {
          method: 'POST', mode: 'same-origin', credentials: 'same-origin', cache: 'no-store',
          headers: { 'Content-Type': 'application/json', 'X-Revision': '1' },
          body: JSON.stringify({ ...solicitud, version, session }), signal: control.signal
        });
        const r = await respuesta.json().catch(() => null);
        disponible();
        if (!respuesta.ok)
          throw error(r?.error || 'La sala respondió con el código ' + respuesta.status + '.',
            respuesta.status, r?.actual);
        if (!r || typeof r !== 'object') throw new Error('La respuesta de la sala está vacía.');
        estado('conectado');
        return r;
      } catch (e) {
        if (e.status === 401 || e.status === 403) {
          denegado = true;
          clearTimeout(reloj);
          for (const otra of peticiones) if (otra !== control) otra.abort();
          estado('sin acceso', e.message);
        } else if (!denegado && (!e.status || e.status >= 500)) {
          estado('sin conexión', 'No se pudo contactar con la sala. Se volverá a intentar.');
        }
        throw e;
      } finally {
        clearTimeout(limite);
        peticiones.delete(control);
      }
    }

    async function sondear() {
      const orden = ++secuencia;
      let espera = 0;
      try {
        const r = await post({ op: 'sync', desde });
        recibir(r, orden);
        // Solo el sondeo confirma que se recibieron TODAS las novedades hasta r.rev.
        desde = Math.max(desde, r.rev);
        pausa = 750;
      } catch (e) {
        if (denegado || cerrado) return;
        estado('sin conexión', e.status ? e.message : 'No se pudo sincronizar. Se volverá a intentar.');
        espera = pausa;
        pausa = Math.min(15000, pausa * 2);
      }
      if (!cerrado && !denegado) reloj = setTimeout(sondear, espera);
    }

    function leerLocal() {
      const texto = window.localStorage.getItem(almacen);
      const s = texto === null ? { rev: 0, entradas: [], reservas: [], usuarios: [] } : JSON.parse(texto);
      if (!numero(s?.rev) || s.rev < rev || !Array.isArray(s.entradas) || !s.entradas.every(esEntrada) ||
          !Array.isArray(s.reservas) || !Array.isArray(s.usuarios))
        throw new Error('La revisión local ha cambiado o está dañada. Se conservó sin sobrescribirla.');
      const ahora = Date.now();
      s.reservas = s.reservas.filter(r => r.until > ahora);
      s.usuarios = s.usuarios.filter(u => u.until > ahora);
      return s;
    }

    function mostrarLocal(s) {
      if (cerrado) return;
      clearTimeout(reloj);
      const hasta = Math.min(...s.reservas.map(r => r.until), ...s.usuarios.map(u => u.until));
      if (Number.isFinite(hasta)) reloj = setTimeout(refrescar, Math.max(1, hasta - Date.now()));
      recibir({ ...s, owner: true }, ++secuencia);
      estado('local');
    }

    function falloLocal(e) {
      if (e.status === 409 || e.status === 400) return e;
      const cuota = e.name === 'QuotaExceededError' || e.name === 'NS_ERROR_DOM_QUOTA_REACHED';
      const mensaje = cuota ? 'No queda espacio en este navegador. Exporta los cambios antes de continuar.'
        : e instanceof SyntaxError ? 'No se puede leer la revisión local. El archivo se conservó intacto.'
        : e.message || 'El navegador bloqueó el almacenamiento local.';
      estado(cuota ? 'sin espacio' : 'sin acceso', mensaje);
      return new Error(mensaje);
    }

    function refrescar() {
      try { mostrarLocal(leerLocal()); }
      catch (e) { falloLocal(e); }
    }
    function alGuardar(e) {
      if (e.key === almacen || e.key === null) refrescar();
    }

    function comprobarCampo(key) {
      try { globalThis.Revision.original(data, key); }
      catch (e) { throw error(e.message, 400); }
    }

    function aplicarLocal({ op, author, key, ediciones }) {
      if (op !== 'cerrar') disponible();
      const s = leerLocal();
      const ahora = Date.now(), until = ahora + duracion;
      const resultado = [];
      if (op === 'cerrar') {
        if (![...s.reservas, ...s.usuarios].some(x => x.session === session)) return [];
        s.reservas = s.reservas.filter(x => x.session !== session);
        s.usuarios = s.usuarios.filter(x => x.session !== session);
        s.rev++;
      } else {
        if (typeof author !== 'string' || !author.trim() || Array.from(author).length > 40 || /\p{Cc}/u.test(author))
          throw error('Indica un nombre de hasta 40 caracteres.', 400);
        author = author.trim();
        const comprobarReserva = campo => {
          const otra = s.reservas.find(r => r.key === campo && r.session !== session);
          if (otra) throw error(otra.author + ' está editando este campo.', 409);
        };
        if (op === 'guardar') {
          if (!Array.isArray(ediciones) || !ediciones.length) throw error('Faltan las ediciones.', 400);
          const anteriores = new Map(s.entradas.map(e => [e.key, e])), lote = new Set();
          for (const e of ediciones) {
            comprobarCampo(e?.key);
            const limite = e.key.includes('.voz.') ? 120 : 8000;
            if (lote.has(e.key) || !numero(e.base) || typeof e.value !== 'string' ||
                Array.from(e.value).length > limite || e.value.includes('\0') ||
                (e.key.endsWith('.estado') && !['', 'revisada'].includes(e.value)) ||
                (e.key.endsWith('.reparto') && e.value && e.value !== author))
              throw error('Revisa la edición del campo ' + e.key + '.', 400);
            lote.add(e.key);
            const actual = anteriores.get(e.key);
            if ((actual?.rev ?? 0) !== e.base)
              throw error('El campo ' + e.key + ' tiene una versión más reciente.', 409, actual || null);
            comprobarReserva(e.key);
            if (e.key.endsWith('.reparto') && actual?.value && actual.value !== author)
              throw error('Este capítulo ya lo tomó ' + actual.value + '.', 409);
            resultado.push({ key: e.key, value: e.value, author, at: ahora, rev: s.rev + 1 });
          }
          s.entradas.push(...resultado);
          s.reservas = s.reservas.filter(r => !lote.has(r.key));
        } else if (op === 'reservar' || op === 'soltar') {
          comprobarCampo(key);
          if (op === 'reservar') comprobarReserva(key);
          s.reservas = s.reservas.filter(r => r.session !== session || (op === 'soltar' && r.key !== key));
          if (op === 'reservar') s.reservas.push({ key, session, author, until });
        } else if (op === 'presencia') {
          for (const r of s.reservas) if (r.session === session) Object.assign(r, { until, author });
        } else throw error('Operación de revisión desconocida.', 400);
        if (op !== 'presencia' || !s.usuarios.some(u => u.session === session && u.author === author)) s.rev++;
        s.usuarios = s.usuarios.filter(u => u.session !== session);
        s.usuarios.push({ author, session, until });
      }
      // Una sola escritura para el lote entero. Ni la memoria ni la vista avanzan
      // si una base es obsoleta o el navegador rechaza el guardado por cuota.
      window.localStorage.setItem(almacen, JSON.stringify(s));
      mostrarLocal(s);
      return copiar(resultado);
    }

    function iniciar() {
      if (iniciado) return iniciado;
      disponible();
      if (enRed) {
        estado('conectando');
        iniciado = sondear();
      } else {
        window.addEventListener('storage', alGuardar);
        refrescar();
        iniciado = Promise.resolve();
      }
      return iniciado;
    }

    async function enviar(solicitud) {
      disponible();
      if (!['guardar', 'reservar', 'soltar', 'presencia'].includes(solicitud.op))
        throw error('Operación de revisión desconocida.', 400);
      if (!enRed) {
        try { return await exclusivo(almacen, () => aplicarLocal(solicitud)); }
        catch (e) { throw falloLocal(e); }
      }
      const orden = ++secuencia;
      const r = await post(solicitud);
      recibir(r, orden);
      return copiar(r.entradas);
    }

    async function historial(key) {
      disponible();
      if (enRed) return (await post({ op: 'historial', key })).entradas;
      try { return leerLocal().entradas.filter(e => e.key === key).reverse(); }
      catch (e) { throw falloLocal(e); }
    }

    async function invitar(rotar = false) {
      disponible();
      if (!enRed) throw new Error('Abre la sala compartida para crear una invitación.');
      return (await post({ op: 'invitar', rotar })).url;
    }

    function cerrar() {
      if (cerrado) return;
      cerrado = true;
      clearTimeout(reloj);
      for (const control of peticiones) control.abort();
      if (!enRed) {
        window.removeEventListener('storage', alGuardar);
        // Si ya se cerró la pestaña, la reserva se libera también por caducidad.
        return exclusivo(almacen, () => aplicarLocal({ op: 'cerrar' })).catch(() => {});
      }
    }

    return { iniciar, enviar, historial, invitar, cerrar, enRed, session };
  }

  globalThis.Canal = Object.freeze({ crear });
})();
