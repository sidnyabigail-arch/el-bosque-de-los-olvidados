// Solo se comparten referencias del guion y fracciones de su área visible en el documento.
// La sesión y el transporte pertenecen al llamador.
(() => {
  'use strict';
  const ficha = '#main article[id^="f"]';
  const capitulo = '#panorama .pan-capitulo[data-grupo^="cap-"]';
  const privado = 'button,input,textarea,select,a,dialog,[role="dialog"],[contenteditable],header,nav,footer,[popover],.firma,.pan-autor,.pan-reparto';
  const numero = /^\d{3}$/;
  const esCap = n => Number.isInteger(n) && ((n >= 0 && n <= 14) || n === 99);
  const fraccion = v => Math.round(Math.min(1, Math.max(0, v)) * 1000) / 1000;
  const vista = () => document.querySelector('.vistas [aria-pressed="true"]')?.id || 'lectura';
  const bloqueado = () => document.hidden || document.querySelector('dialog[open], [aria-modal="true"]:not(dialog, [hidden])');
  const sinPosicion = v => ({ vista: v, num: null, cap: null, key: null, x: .5, y: .5, puntero: false });

  function crear({ mover }) {
    const capitulos = new Map();
    if (typeof data !== 'undefined' && Array.isArray(data)) {
      for (const fila of data) capitulos.set(fila.num, fila.capitulo);
    }
    const capa = document.createElement('div');
    capa.className = 'cursores-remotos';
    capa.setAttribute('aria-hidden', 'true');
    document.body.append(capa);
    const remotos = new Map();
    let raton = null;
    let fotograma = 0;
    let ultima = '';
    let cerrado = false;
    let recolocar = false;

    function posicion(nodo, x, y, v, puntero) {
      if (!nodo || (puntero && nodo.closest(privado))) return null;
      const resumen = v === 'resumen';
      const fila = nodo.closest(resumen ? capitulo : ficha);
      if (!fila) return null;
      const num = resumen ? null : fila.id.slice(1);
      const cap = resumen ? Number(fila.dataset.grupo.slice(4)) : capitulos.get(num);
      if (resumen ? !esCap(cap) : !numero.test(num)) return null;
      // Los lápices son controles. El marco de referencia es el texto que se lee.
      const valor = puntero && !resumen && nodo.closest('.campo > .valor');
      const key = valor ? valor.parentElement.querySelector(':scope > [data-editar]')?.dataset.editar : null;
      const r = (key ? valor : fila).getBoundingClientRect();
      if (!r.width || !r.height) return null;
      return { vista: v, num, cap: esCap(cap) ? cap : null, key: key || null,
        x: fraccion((x - r.left) / r.width), y: fraccion((y - r.top) / r.height), puntero };
    }

    function medir() {
      const v = vista();
      if (cerrado || bloqueado()) { raton = null; return sinPosicion(v); }
      // Averiguar qué hay ahora debajo del ratón, incluso si sólo cambió el scroll.
      if (raton) {
        const { x, y } = raton;
        const punto = posicion(document.elementFromPoint(x, y), x, y, v, true);
        if (punto) return punto;
      }
      // Al leer en táctil o desde el teclado se indica una ficha, sin atribuir un puntero.
      const zona = document.getElementById(v === 'resumen' ? 'panorama' : 'main');
      const rect = zona?.getBoundingClientRect();
      if (!rect?.height) return sinPosicion(v);
      const arriba = Math.max(0, rect.top, document.querySelector('nav')?.getBoundingClientRect().bottom || 0);
      const abajo = Math.min(innerHeight, rect.bottom);
      if (abajo <= arriba) return sinPosicion(v);
      const x = (Math.max(0, rect.left) + Math.min(innerWidth, rect.right)) / 2;
      // Evitar recorrer cientos de fichas durante cada gesto. Saltar huecos y títulos.
      for (const t of [.5, .38, .62, .25, .75, .1, .9, .01, .99]) {
        const y = arriba + (abajo - arriba) * t;
        const punto = posicion(document.elementFromPoint(x, y), x, y, v, false);
        if (punto) return punto;
      }
      return sinPosicion(v);
    }

    function destino(pos) {
      if (!pos || !['lectura', 'cambios', 'resumen'].includes(pos.vista) ||
          ![pos.x, pos.y].every(n => Number.isFinite(n) && n >= 0 && n <= 1)) return null;
      // Guion y Cambios contienen las mismas fichas. El resumen usa otra geometría.
      if (pos.vista === 'resumen') {
        if (vista() !== 'resumen' || !esCap(pos.cap)) return null;
        return document.querySelector('#panorama .pan-capitulo[data-grupo="cap-' + pos.cap + '"]');
      }
      if (vista() === 'resumen' || typeof pos.num !== 'string' || !numero.test(pos.num)) return null;
      const fila = document.getElementById('f' + pos.num);
      if (!fila?.matches(ficha)) return null;
      if (!pos.key) return fila;
      if (typeof pos.key !== 'string' || !pos.key.startsWith(pos.num + '.') || !/^[a-z0-9.]+$/.test(pos.key)) return null;
      const lapiz = fila.querySelector('.campo > [data-editar="' + pos.key + '"]');
      return lapiz?.parentElement.querySelector(':scope > .valor');
    }

    function colocar(cursor, interpolar) {
      const { marca, pos } = cursor;
      const nodo = destino(pos);
      const r = nodo?.getBoundingClientRect();
      if (!r?.width || !r.height) { marca.hidden = true; return; }
      const x = r.left + r.width * pos.x;
      const y = r.top + r.height * pos.y;
      const debajo = document.elementFromPoint(x, y);
      if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight || !nodo.contains(debajo) || debajo.closest(privado)) {
        marca.hidden = true;
        return;
      }
      // Al actualizar la barra el navegador puede reajustar el ancla una fracción
      // de píxel. Evitar que ese redondeo corte la transición del otro lector.
      if (marca.hidden || Math.abs(cursor.x - x) >= .5 || Math.abs(cursor.y - y) >= .5) {
        marca.classList.toggle('en-movimiento', interpolar && !marca.hidden);
        marca.style.transform = 'translate3d(' + x + 'px,' + y + 'px,0)';
        cursor.x = x;
        cursor.y = y;
      }
      marca.classList.toggle('sin-puntero', !pos.puntero);
      marca.classList.toggle('a-izquierda', x > innerWidth / 2);
      marca.classList.toggle('arriba', y > innerHeight - 54);
      marca.hidden = false;
    }

    function dibujar(session, nombre, pos) {
      if (cerrado || !session) return;
      if (!pos || (pos.num == null && pos.cap == null)) { ocultar(session); return; }
      let cursor = remotos.get(session);
      if (!cursor) {
        const marca = document.createElement('div');
        marca.className = 'cursor-remoto';
        marca.hidden = true;
        let color = 0;
        for (const c of String(session)) color = (color * 31 + c.charCodeAt(0)) % 6;
        marca.dataset.color = String(color);
        marca.innerHTML = '<svg width="19" height="22" viewBox="0 0 19 22" aria-hidden="true"><path d="M1 1L17 12L9 13L5 20Z" stroke-linejoin="round" stroke-width="1.6"/></svg><span dir="auto"></span>';
        capa.append(marca);
        cursor = { marca };
        remotos.set(session, cursor);
      }
      const previo = cursor.pos;
      cursor.pos = pos;
      const etiqueta = cursor.marca.lastElementChild;
      const texto = String(nombre || 'Lector').slice(0, 80);
      if (etiqueta.textContent !== texto) etiqueta.textContent = texto;
      if (bloqueado()) { cursor.marca.hidden = true; return; }
      colocar(cursor, previo && previo.num === pos.num && previo.cap === pos.cap && previo.key === pos.key);
    }

    function ocultar(session) {
      remotos.get(session)?.marca.remove();
      remotos.delete(session);
    }

    function actualizar() {
      fotograma = 0;
      if (cerrado) return;
      if (recolocar) {
        recolocar = false;
        const tapado = bloqueado();
        for (const c of remotos.values()) {
          if (tapado) c.marca.hidden = true;
          else colocar(c, false);
        }
      }
      const pos = medir();
      const valor = JSON.stringify(pos);
      if (valor !== ultima) { ultima = valor; mover(pos); }
    }

    function pedir() {
      if (!cerrado && !fotograma) fotograma = requestAnimationFrame(actualizar);
    }

    function desplazar() { recolocar = true; pedir(); }
    function moverPuntero(e) {
      if (!e.isPrimary) return;
      // Nunca reutilizar las coordenadas de un formulario después de cerrarlo.
      if (!e.target.closest?.(ficha + ', ' + capitulo) || e.target.closest(privado) || bloqueado()) {
        retirar();
        return;
      }
      raton = { x: e.clientX, y: e.clientY };
      pedir();
    }
    function retirar() { raton = null; pedir(); }

    const eventos = new AbortController();
    const opciones = { passive: true, signal: eventos.signal };
    document.addEventListener('pointermove', moverPuntero, opciones);
    document.addEventListener('pointerdown', moverPuntero, opciones);
    document.addEventListener('pointerup', e => { if (e.pointerType === 'touch') retirar(); }, opciones);
    document.addEventListener('pointercancel', retirar, opciones);
    document.documentElement.addEventListener('pointerleave', retirar, opciones);
    window.addEventListener('blur', retirar, opciones);
    window.addEventListener('scroll', desplazar, { ...opciones, capture: true });
    window.addEventListener('resize', desplazar, opciones);
    document.addEventListener('visibilitychange', desplazar, opciones);
    // Los filtros, capítulos desplegables y propuestas remotas sustituyen nodos sin scroll.
    const cambios = new MutationObserver(lista => {
      if (lista.some(c => !capa.contains(c.target))) desplazar();
    });
    cambios.observe(document.body, { subtree: true, childList: true, attributes: true,
      attributeFilter: ['hidden', 'open', 'aria-pressed', 'aria-modal'] });
    const medidas = new ResizeObserver(desplazar);
    for (const n of document.querySelectorAll('header, nav, #main, #panorama')) medidas.observe(n);
    desplazar();

    function cerrar() {
      cerrado = true;
      eventos.abort();
      medidas.disconnect();
      cambios.disconnect();
      cancelAnimationFrame(fotograma);
      remotos.clear();
      capa.remove();
    }
    return { medir, dibujar, ocultar, cerrar };
  }

  globalThis.Cursores = Object.freeze({ crear });
})();
