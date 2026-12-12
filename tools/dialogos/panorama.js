// Vista de la campaña. El editor conserva la autoría, los permisos y el guardado.
(() => {
  'use strict';
  const abiertos = new WeakMap();
  const fecha = new Intl.DateTimeFormat('es', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
  const campos = { momento: 'Título', accion: 'Acción', despues: 'Después', nota: 'Nota',
    agregar: 'Añadir texto', resumen: 'Sinopsis', voz: 'Hablante', texto: 'Texto' };

  function el(tag, clase, texto) {
    const nodo = document.createElement(tag);
    if (clase) nodo.className = clase;
    if (texto !== undefined) nodo.textContent = texto;
    return nodo;
  }

  function boton(id, texto, accion, clase = '', etiqueta = '') {
    const b = el('button', clase, texto);
    b.type = 'button';
    b.dataset.pan = id;
    if (etiqueta) b.setAttribute('aria-label', etiqueta);
    b.addEventListener('click', accion);
    return b;
  }

  function avance(total, hechas) {
    const bloque = el('div', 'pan-avance');
    const barra = el('progress');
    barra.max = total || 1;
    barra.value = hechas;
    barra.setAttribute('aria-label', 'Fichas revisadas');
    bloque.append(barra, el('span', '', hechas + ' de ' + total + ' revisadas'));
    return bloque;
  }

  function preparar(ctx) {
    const mapa = new Map();
    const fichas = new Map();
    for (const r of ctx.data) {
      if (r.capitulo < 0 || r.capitulo > 14) continue;
      if (!mapa.has(r.capitulo)) mapa.set(r.capitulo, {
        n: r.capitulo, primera: r, total: 0, hechas: 0, responsable: '', cambios: [],
        sinopsis: r.resumen ?? ctx.resumenes.capitulos[r.capitulo].resumen
      });
      const cap = mapa.get(r.capitulo);
      cap.total++;
      fichas.set(r.num, { r, cap });
    }
    for (const c of ctx.cambios) {
      const [num, campo, indice] = c.key.split('.');
      const entrada = fichas.get(num);
      if (!entrada) continue;
      const { r, cap } = entrada;
      if (campo === 'estado') {
        if (c.value === 'revisada') cap.hechas++;
      } else if (campo === 'reparto') {
        if (r === cap.primera) cap.responsable = c.value;
      } else if (Object.hasOwn(campos, campo)) {
        if (campo === 'resumen') cap.sinopsis = c.value;
        cap.cambios.push({ ...c, r, campo, indice });
      }
    }
    return [...mapa.values()];
  }

  function render(root, ctx) {
    const caps = preparar(ctx);
    const vista = document.createDocumentFragment();
    const foco = root.contains(document.activeElement) && document.activeElement.dataset.pan;
    const recordar = abiertos.get(root) || new Set(['cap-0', 'ultimas-parte1', 'ultimas-parte2']);
    // El servidor puede actualizar el panel mientras el lector compara dos versiones.
    for (const d of root.querySelectorAll('details[data-grupo]')) {
      if (d.open) recordar.add(d.dataset.grupo);
      else recordar.delete(d.dataset.grupo);
    }
    abiertos.set(root, recordar);

    function desplegable(id, clase, titulo) {
      const d = el('details', clase);
      d.dataset.grupo = id;
      const s = el('summary', '', titulo);
      s.dataset.pan = id;
      d.append(s);
      d.open = recordar.has(id);
      d.addEventListener('toggle', () => {
        if (!root.contains(d)) return;
        if (d.open) recordar.add(id);
        else recordar.delete(id);
      });
      return d;
    }

    function reparto(grupo, id, parte) {
      const box = el('div', 'pan-reparto');
      const libres = grupo.filter(c => !c.responsable).map(c => c.n);
      const propios = ctx.autor ? grupo.filter(c => c.responsable === ctx.autor).map(c => c.n) : [];
      if (libres.length) {
        const texto = parte ? 'Asignarme ' + libres.length + (libres.length === 1 ? ' capítulo libre' : ' capítulos libres') : 'Asignarme este capítulo';
        box.append(boton('tomar-' + id, texto, () => ctx.asignar(libres, true)));
      }
      if (propios.length) {
        const texto = parte ? (propios.length === 1 ? 'Liberar mi capítulo' : 'Liberar mis ' + propios.length + ' capítulos') : 'Liberar este capítulo';
        box.append(boton('soltar-' + id, texto, () => ctx.asignar(propios, false)));
      }
      return box;
    }

    const reciente = (a, b) => b.at - a.at || b.rev - a.rev;

    function extracto(valor, limite) {
      const texto = Array.from(valor.trim());
      return texto.slice(0, limite).join('') + (texto.length > limite ? '…' : '');
    }

    function versionRevisada(cambios) {
      // Una sola entrada por escena, aunque se hayan corregido tanto la voz como el texto.
      const escenas = new Map();
      for (const c of cambios.slice().sort(reciente)) {
        if (c.campo === 'nota' || c.campo === 'resumen') continue;
        if (!escenas.has(c.r.num)) escenas.set(c.r.num, []);
        escenas.get(c.r.num).push(c);
      }
      if (!escenas.size) return null;
      const panel = el('div', 'pan-vigente');
      panel.append(el('h4', '', 'En la versión revisada'));
      const lista = el('ol');
      const ultimas = [...escenas.values()].slice(0, 3).sort((a, b) => a[0].r.num.localeCompare(b[0].r.num));
      for (const grupo of ultimas) {
        const { r } = grupo[0];
        const valores = new Map(grupo.map(c => [c.key.slice(4), c.value]));
        const fila = el('li');
        const cuerpo = el('div');
        const linea = (nombre, valor, baja) => {
          const p = el('p');
          p.append(el('strong', '', extracto(nombre, 64)), ' · ',
            valor.trim() ? extracto(valor, 148) : el('em', '', baja));
          cuerpo.append(p);
        };
        const titulo = (valores.get('momento') ?? r.momento).trim() || 'Título suprimido';
        if (valores.has('momento') || valores.has('accion')) {
          linea(titulo, valores.get('accion') ?? r.accion, 'Acción suprimida');
        }
        const dialogo = grupo.find(c => c.indice !== undefined);
        if (dialogo) {
          const i = dialogo.indice;
          const voz = (valores.get('voz.' + i) ?? r.lineas[i][0]).trim();
          linea(voz || 'Sin hablante', valores.get('texto.' + i) ?? r.lineas[i][1], 'Intervención suprimida');
        }
        if (valores.has('agregar')) linea('Diálogo añadido', valores.get('agregar'), 'Añadido retirado');
        if (valores.has('despues')) linea('Después · ' + titulo, valores.get('despues'), 'Texto posterior suprimido');
        fila.append(boton('vigente-' + r.num, 'Ficha ' + r.num, () => ctx.ir(r.num), 'pan-enlace'), cuerpo);
        lista.append(fila);
      }
      panel.append(lista);
      return panel;
    }

    function correcciones(grupo, id) {
      const cambios = grupo.flatMap(cap => cap.cambios).sort(reciente);
      const total = el('span', 'pan-total-cambios',
        cambios.length === 1 ? '1 corrección' : cambios.length + ' correcciones');
      total.setAttribute('aria-live', 'polite');
      if (!cambios.length) return total;

      const recientes = desplegable('ultimas-' + id, 'pan-recientes', 'Últimas correcciones');
      recientes.firstElementChild.append(total);
      const lista = el('ol');
      for (const c of cambios.slice(0, 3)) {
        const fila = el('li');
        const capitulo = ctx.titles[c.r.capitulo].split(' · ')[0];
        const destino = 'Ficha ' + c.r.num;
        const enlace = boton('reciente-' + c.key, destino, () => ctx.ir(c.r.num), 'pan-enlace',
          destino + ' · ' + capitulo + ' · ' + c.author);
        const breve = extracto(c.value.replace(/\s+/g, ' ').trim() || 'Suprimir este texto', 86);
        fila.append(enlace, el('span', 'pan-autor', capitulo + ' · ' + c.author),
          el('p', '', campos[c.campo] + ' · ' + breve));
        lista.append(fila);
      }
      recientes.append(lista);
      return recientes;
    }

    function mitad(parte, i, grupo) {
      const id = 'parte' + (i + 1);
      const panel = el('div', 'pan-parte');
      panel.append(el('div', 'pan-rango', 'Parte ' + (i + 1) + ' · ' + parte.capitulos),
        el('h2', '', parte.titulo), el('p', 'pan-relato', parte.relato));
      const pistas = desplegable('pistas-' + id, 'pan-pistas', 'Claves de continuidad');
      const lista = el('ul');
      for (const pista of parte.continuidad) lista.append(el('li', '', pista));
      pistas.append(lista);
      panel.append(pistas, correcciones(grupo, id));
      const base = el('div', 'pan-balance');
      base.append(avance(grupo.reduce((n, c) => n + c.total, 0), grupo.reduce((n, c) => n + c.hechas, 0)));
      const personas = new Map();
      for (const c of grupo) personas.set(c.responsable, (personas.get(c.responsable) || 0) + 1);
      const turno = [...personas].map(([nombre, n]) => nombre
        ? nombre + ' · ' + n + (n === 1 ? ' capítulo' : ' capítulos')
        : n + (n === 1 ? ' capítulo sin asignar' : ' capítulos sin asignar'));
      base.append(el('p', 'pan-turno', turno.join('   /   ')));
      const acciones = reparto(grupo, id, true);
      acciones.prepend(boton('leer-' + id, 'Leer parte ' + (i + 1), () => ctx.filtrar(id), 'pan-principal'));
      base.append(acciones);
      panel.append(base);
      return panel;
    }

    function cambio(c) {
      const { r, campo, indice } = c;
      let nombre = campos[campo];
      if (indice !== undefined) nombre += ' · Línea ' + (Number(indice) + 1) + ' · ' + r.lineas[indice][0];
      const fila = el('li', 'pan-cambio');
      const titulo = el('div', 'pan-cabecera');
      titulo.append(boton('ir-' + c.key, 'Ficha ' + r.num, () => ctx.ir(r.num), 'pan-enlace'),
        el('strong', '', nombre), el('span', 'pan-autor', c.author + ' · ' + fecha.format(c.at)));
      fila.append(titulo, el('p', 'pan-momento', r.momento));
      const cotejo = el('div', 'pan-comparar');
      // comparar escapa tanto el original como los aportes antes de marcar las diferencias.
      cotejo.innerHTML = globalThis.Revision.comparar(globalThis.Revision.original(ctx.data, c.key), c.value);
      fila.append(cotejo, boton('editar-' + c.key, 'Editar propuesta', () => ctx.editar(c.key), 'pan-enlace',
        'Editar propuesta de ' + nombre + ' en ficha ' + r.num));
      return fila;
    }

    function capitulo(cap) {
      const { n, primera, responsable, cambios } = cap;
      const info = ctx.resumenes.capitulos[n];
      const titulo = ctx.titles[n];
      const grupo = desplegable('cap-' + n, 'pan-capitulo');
      const cab = el('span', 'pan-fila');
      const nombre = el('span', 'pan-nombre');
      nombre.append(el('span', 'pan-num', titulo.split(' · ')[0]), el('span', 'pan-titulo', info.titulo));
      const estado = el('span', 'pan-estado');
      estado.append(el('span', responsable ? 'pan-asignado' : '', responsable || 'Sin asignar'),
        el('span', 'pan-total', cap.hechas + ' / ' + cap.total + ' revisadas'));
      cab.append(nombre, estado, el('span', 'pan-cuenta' + (cambios.length ? ' pan-con-cambios' : ''),
        cambios.length === 1 ? '1 cambio' : cambios.length + ' cambios'));
      grupo.firstElementChild.append(cab);
      const interior = el('div', 'pan-detalle');
      interior.append(el('p', 'pan-sinopsis', cap.sinopsis || 'Se propone quitar la sinopsis.'));
      const revisada = versionRevisada(cambios);
      if (revisada) interior.append(revisada);
      const acciones = reparto([cap], 'cap-' + n, false);
      acciones.prepend(boton('leer-cap-' + n, 'Leer capítulo', () => ctx.filtrar(String(n)), 'pan-principal', 'Leer capítulo · ' + titulo),
        boton('sinopsis-' + n, 'Corregir sinopsis', () => ctx.editar(primera.num + '.resumen'), '', 'Corregir sinopsis · ' + titulo));
      interior.append(acciones);
      if (cambios.length) {
        const lista = el('ol', 'pan-lista');
        lista.setAttribute('aria-label', 'Cambios de ' + titulo);
        const cargar = () => {
          if (!grupo.open || lista.childElementCount) return;
          cambios.sort(reciente);
          for (const aporte of cambios) lista.append(cambio(aporte));
        };
        grupo.addEventListener('toggle', cargar);
        cargar();
        interior.append(lista);
      }
      grupo.append(interior);
      return grupo;
    }

    const partes = el('div', 'pan-partes');
    const grupos = [caps.filter(c => c.n <= 4), caps.filter(c => c.n >= 5)];
    ctx.resumenes.partes.forEach((parte, i) => partes.append(mitad(parte, i, grupos[i])));
    vista.append(partes, el('h2', 'pan-revision', 'Revisión por capítulos'),
      el('p', 'pan-ayuda', 'Abre un capítulo para leer o corregir su sinopsis, revisar los cambios y repartir el trabajo.'));
    grupos.forEach((grupo, i) => {
      vista.append(el('h3', 'pan-rango', 'Parte ' + (i + 1) + ' · ' + ctx.resumenes.partes[i].capitulos));
      for (const cap of grupo) vista.append(capitulo(cap));
    });
    root.replaceChildren(vista);
    if (foco) {
      const controles = [...root.querySelectorAll('[data-pan]')];
      const destino = controles.find(b => b.dataset.pan === foco) ||
        controles.find(b => b.dataset.pan === foco.replace(/^(?:tomar|soltar)-/, 'leer-'));
      if (destino) destino.focus({ preventScroll: true });
    }
  }
  globalThis.Panorama = Object.freeze({ render });
})();
