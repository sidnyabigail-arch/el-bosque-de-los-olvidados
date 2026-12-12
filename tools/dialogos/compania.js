// Los datos de presencia pertenecen al canal. Esta vista no escribe en disco ni envía datos.
(() => {
  'use strict';

  const campos = { voz: 'Hablante', texto: 'Diálogo', momento: 'Título', accion: 'Acción',
    despues: 'Después', resumen: 'Sinopsis', nota: 'Nota', agregar: 'Diálogo nuevo' };

  function lugar(u) {
    const p = u.pos;
    const [num, campo, i] = (u.editando || '').split('.');
    const vista = { lectura: 'Guion', cambios: 'Cambios', resumen: 'Resumen' }[p?.vista];
    const cap = p?.cap;
    const tramo = cap === 0 ? 'Prólogo' : cap === 14 ? 'Epílogo' : cap === 99 ? 'Anexo' :
      Number.isInteger(cap) ? 'Cap. ' + cap : '';
    const ficha = num || p?.num;
    const edicion = campo ? (campos[campo] || 'Edición') + (i === undefined ? '' : ' ' + (Number(i) + 1)) : '';
    return [vista === 'Guion' && (tramo || ficha) ? '' : vista, tramo, ficha && 'Ficha ' + ficha, edicion]
      .filter(Boolean).join(' · ') || 'En la sala';
  }

  function iniciales(nombre) {
    const palabras = nombre.trim().split(/\s+/);
    return [palabras[0], palabras.length > 1 ? palabras.at(-1) : '']
      .map(s => Array.from(s)[0] || '').join('').toLocaleUpperCase('es');
  }

  function crear({ ir }) {
    const raiz = document.getElementById('compania');
    const vida = new AbortController();
    const escuchar = (nodo, evento, fn, opciones = {}) =>
      nodo.addEventListener(evento, fn, { ...opciones, signal: vida.signal });
    raiz.innerHTML = `
      <div class="co-barra">
        <div class="co-usuario">
          <span class="co-avatar" aria-hidden="true" hidden></span>
          <strong class="co-nombre"></strong>
          <select class="co-lista" aria-label="Elegir a quién ver" hidden></select>
          <span class="co-ubicacion"></span>
        </div>
        <div class="co-acciones" hidden>
          <button type="button" class="co-borrador" aria-haspopup="dialog" hidden>Ver borrador</button>
          <button type="button" class="co-ir">Ir</button>
          <button type="button" class="co-seguir">Seguir</button>
        </div>
        <span class="co-estado" role="status" aria-live="polite"></span>
      </div>
      <dialog class="co-detalle" aria-labelledby="co-detalle-titulo">
        <h2 id="co-detalle-titulo">Borrador en directo</h2>
        <p class="co-firma"></p>
        <p class="co-nota">Texto provisional · Sin guardar · Solo lectura</p>
        <div class="co-texto" tabindex="0"></div>
        <div class="co-pie"><button type="button" class="co-cerrar" autofocus>Cerrar</button></div>
      </dialog>`;
    const busca = nombre => raiz.querySelector('.co-' + nombre);
    const nombre = busca('nombre'), lista = busca('lista'), ubicacion = busca('ubicacion');
    const avatar = busca('avatar'), acciones = busca('acciones'), salto = busca('ir'), seguir = busca('seguir');
    const ver = busca('borrador'), estado = busca('estado'), usuario = busca('usuario'), detalle = busca('detalle');
    const texto = busca('texto'), firma = busca('firma');
    const escribir = (nodo, s) => { if (nodo.textContent !== s) nodo.textContent = s; };
    let personas = [], actual, enLinea = false;
    let siguiendo = false, ultimoDestino = '', lectura = null, marco = 0;
    const tieneTexto = u => u?.editando && typeof u.borrador === 'string';
    const enDialogo = () => document.querySelector('dialog[open], [aria-modal="true"]:not([hidden])');
    const punto = p => [p.vista, p.cap, p.num].join('/');

    function navegar() {
      if (!actual?.pos || !enLinea || enDialogo() || document.hidden) return;
      const destino = punto(actual.pos);
      if (siguiendo && destino === ultimoDestino) return;
      ultimoDestino = destino;
      ir(actual.pos);
      // El cambio de ficha de la propia aplicación genera también un evento de scroll.
      lectura = window.scrollY;
    }

    function seguimiento(si) {
      siguiendo = si;
      ultimoDestino = '';
      lectura = null;
      seguir.setAttribute('aria-pressed', String(si));
      escribir(seguir, si ? 'Dejar de seguir' : 'Seguir');
      seguir.title = si ? 'Dejar de seguir con Escape o al desplazarte' : 'Seguir sus cambios de ficha';
      if (si) navegar();
    }

    function cancelar() { if (siguiendo) seguimiento(false); }

    function limpiarBorrador() {
      if (detalle.open) detalle.close();
      delete detalle.dataset.campo;
      escribir(texto, '');
      escribir(firma, '');
    }

    function dibujar() {
      const varios = personas.length > 1;
      nombre.hidden = varios;
      lista.hidden = !varios;
      avatar.hidden = !actual;
      usuario.hidden = !enLinea;
      escribir(nombre, actual?.author || (enLinea ? 'Nadie más en la sala' : ''));
      if (actual) {
        escribir(avatar, iniciales(actual.author));
        nombre.title = actual.author;
        // Mantener el mismo color de sesión que el puntero de cursores.js.
        let color = 0;
        for (const c of String(actual.session)) color = (color * 31 + c.charCodeAt(0)) % 6;
        if (avatar.dataset.color !== String(color)) avatar.dataset.color = String(color);
        if (varios && lista.value !== actual.session) lista.value = actual.session;
      } else {
        nombre.removeAttribute('title');
        escribir(avatar, '');
        delete avatar.dataset.color;
      }
      const que = actual ? lugar(actual) : '';
      escribir(ubicacion, que);
      ubicacion.title = que;
      ubicacion.hidden = !que;
      salto.hidden = seguir.hidden = !actual?.pos;
      ver.hidden = !tieneTexto(actual);
      acciones.hidden = ver.hidden && salto.hidden;
      if (!actual?.pos) cancelar();
      if (detalle.open) {
        if (!tieneTexto(actual) || detalle.dataset.campo !== actual.editando) limpiarBorrador();
        else {
          escribir(firma, actual.author + ' · ' + que);
          escribir(texto, actual.borrador || 'El campo está vacío.');
        }
      }
      if (siguiendo) navegar();
    }

    function actualizar(remotos, conectado) {
      if (vida.signal.aborted) return;
      enLinea = conectado;
      raiz.hidden = false;
      raiz.dataset.conectado = String(conectado);
      escribir(estado, conectado ? 'Cursor y borrador en directo' : 'Sin conexión en directo');
      personas = conectado ? remotos : [];
      const anterior = actual?.session;
      actual = personas.find(u => u.session === anterior) || personas[0];
      if (anterior !== actual?.session) { cancelar(); limpiarBorrador(); }
      // No reconstruir el selector abierto al recibir punteros, texto u otro orden de llegada.
      const pendientes = new Map(personas.length > 1 ? personas.map(u => [u.session, u.author]) : []);
      for (const opcion of [...lista.options]) {
        if (!pendientes.has(opcion.value)) opcion.remove();
        else {
          escribir(opcion, pendientes.get(opcion.value));
          pendientes.delete(opcion.value);
        }
      }
      for (const [session, author] of pendientes) lista.add(new Option(author, session));
      dibujar();
    }

    escuchar(lista, 'change', () => {
      cancelar(); limpiarBorrador();
      actual = personas.find(u => u.session === lista.value);
      dibujar();
    });
    escuchar(salto, 'click', () => { cancelar(); navegar(); });
    escuchar(seguir, 'click', () => seguimiento(!siguiendo));
    escuchar(ver, 'click', () => {
      if (!tieneTexto(actual)) return;
      detalle.dataset.campo = actual.editando;
      detalle.showModal();
      dibujar();
    });
    escuchar(busca('cerrar'), 'click', () => detalle.close());
    escuchar(detalle, 'close', () => { if (!detalle.open) limpiarBorrador(); });

    function retomar() {
      if (!siguiendo || marco) return;
      marco = requestAnimationFrame(() => { marco = 0; if (siguiendo) navegar(); });
    }

    escuchar(document, 'close', retomar, { capture: true });
    escuchar(document, 'visibilitychange', retomar);
    for (const evento of ['wheel', 'touchmove']) {
      escuchar(window, evento, e => { if (!enDialogo() && (e.deltaY || evento === 'touchmove')) cancelar(); }, { passive: true });
    }
    escuchar(window, 'scroll', () => {
      if (siguiendo && lectura !== null && Math.abs(window.scrollY - lectura) > 1 && !enDialogo()) cancelar();
    }, { passive: true });
    escuchar(document, 'keydown', e => {
      if (e.key === 'Escape') cancelar();
      else if (!enDialogo() && !e.target.closest?.('input,textarea,select,button,[contenteditable]') &&
        ['ArrowDown', 'ArrowUp', 'PageDown', 'PageUp', 'Home', 'End', ' '].includes(e.key)) cancelar();
    });
    seguimiento(false);

    function cerrar() {
      if (vida.signal.aborted) return;
      vida.abort();
      cancelAnimationFrame(marco);
      limpiarBorrador();
      personas = [];
      actual = null;
      raiz.hidden = true;
      raiz.replaceChildren();
    }
    return { actualizar, cerrar };
  }

  globalThis.Compania = Object.freeze({ crear });
})();
