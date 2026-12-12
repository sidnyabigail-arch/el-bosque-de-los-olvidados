// Mismo módulo para la página local, la compartida y las pruebas sin navegador.
(() => {
  'use strict';

  const formato = 'el-bosque/revision-dialogos/1';
  const entidades = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  const html = texto => texto.replace(/[&<>"']/g, c => entidades[c]);
  const segmentos = typeof Intl !== 'undefined' && Intl.Segmenter
    ? new Intl.Segmenter('es', { granularity: 'word' }) : null;

  // Conservamos las posiciones del texto exacto para reconstruir también los huecos.
  // Las palabras tienen más peso que la puntuación al decidir qué se mantuvo.
  function palabras(texto) {
    const lista = [];
    const partes = segmentos ? segmentos.segment(texto) : texto.matchAll(/[\p{L}\p{M}\p{N}]+|[^\s]/gu);
    for (const parte of partes) {
      const t = segmentos ? parte.segment : parte[0];
      if (/\S/u.test(t)) lista.push({ t, i: parte.index, peso: /[\p{L}\p{N}]/u.test(t) ? 4 : 1 });
    }
    return lista;
  }

  // Subsecuencia común por mitades (Hirschberg). Solo se almacena una fila de
  // puntuaciones por dirección, incluso al comparar dos párrafos largos.
  function fila(a, b) {
    const puntos = new Uint32Array(b.length + 1);
    for (const palabra of a) {
      let diagonal = 0;
      for (let j = 1; j <= b.length; j++) {
        const arriba = puntos[j];
        puntos[j] = palabra.t === b[j - 1].t
          ? diagonal + palabra.peso : Math.max(arriba, puntos[j - 1]);
        diagonal = arriba;
      }
    }
    return puntos;
  }

  function coincidir(a, b, emitir) {
    let i = 0, x = a.length, y = b.length;
    while (i < x && i < y && a[i].t === b[i].t) {
      emitir(a[i], b[i]);
      i++;
    }
    while (i < x && i < y && a[x - 1].t === b[y - 1].t) { x--; y--; }
    if (x - i === 1) {
      for (let j = i; j < y; j++) {
        if (a[i].t === b[j].t) { emitir(a[i], b[j]); break; }
      }
    } else if (x > i && y > i) {
      const m = Math.floor((i + x) / 2);
      const izq = fila(a.slice(i, m), b.slice(i, y));
      const der = fila(a.slice(m, x).reverse(), b.slice(i, y).reverse());
      let corte = i, mejor = 0;
      for (let j = i; j <= y; j++) {
        const valor = izq[j - i] + der[y - j];
        if (valor > mejor) { mejor = valor; corte = j; }
      }
      if (mejor) {
        coincidir(a.slice(i, m), b.slice(i, corte), emitir);
        coincidir(a.slice(m, x), b.slice(corte, y), emitir);
      }
    }
    while (x < a.length) emitir(a[x++], b[y++]);
  }

  function marcar(texto, etiqueta, soloEspacios) {
    if (!texto) return '';
    if (!soloEspacios && !texto.trim()) return html(texto);
    const centro = soloEspacios ? texto : texto.trim();
    const inicio = texto.indexOf(centro);
    return html(texto.slice(0, inicio)) + '<' + etiqueta + '>' + html(centro) +
      '</' + etiqueta + '>' + html(texto.slice(inicio + centro.length));
  }

  function comparar(original, propuesto) {
    let anterior = '', nuevo = '', i = 0, j = 0;
    function hasta(x, y) {
      const a = original.slice(i, x), b = propuesto.slice(j, y);
      const espacios = !a.trim() && !b.trim();
      anterior += a === b ? html(a) : marcar(a, 'del', espacios);
      nuevo += a === b ? html(b) : marcar(b, 'ins', espacios);
    }
    coincidir(palabras(original), palabras(propuesto), (a, b) => {
      hasta(a.i, b.i);
      anterior += html(a.t);
      nuevo += html(b.t);
      i = a.i + a.t.length;
      j = b.i + b.t.length;
    });
    hasta(original.length, propuesto.length);
    const vacio = '<em class="vacio">Sin texto</em>';
    const baja = '<em class="vacio">Suprimir este texto</em>';
    return '<div class="original"><strong>Original</strong> <span class="contenido">' +
      (anterior || vacio) + '</span></div><div class="propuesta"><strong>Propuesta</strong> ' +
      '<span class="contenido">' + (nuevo || (original ? baja : vacio)) + '</span></div>';
  }

  const clave = /^([0-9]{3})\.(momento|accion|despues|nota|resumen|reparto|estado|agregar|(?:texto|voz)\.(0|[1-9][0-9]*))$/;
  const sinBase = new Set(['nota', 'reparto', 'estado', 'agregar']);
  const internos = new Set(['reparto', 'estado']);
  function localizar(data, key) {
    const partes = typeof key === 'string' && clave.exec(key);
    if (!partes) throw new Error('La clave de la ficha o del campo no es válida.');
    const [, num, campo, indice] = partes;
    const ficha = data.find(r => r.num === num);
    if (!ficha) throw new Error('La ficha ' + num + ' no existe en este documento.');
    if ((campo === 'resumen' || campo === 'reparto') && data.find(r => r.capitulo === ficha.capitulo) !== ficha)
      throw new Error('El campo ' + campo + ' solo corresponde a la primera ficha del capítulo.');
    const linea = indice === undefined ? null : ficha.lineas[indice];
    if (indice !== undefined && !Array.isArray(linea))
      throw new Error('La intervención de ' + key + ' no existe.');
    const base = linea ? linea[campo.startsWith('voz.') ? 0 : 1] : sinBase.has(campo) ? '' : ficha[campo];
    if (typeof base !== 'string') throw new Error('Falta el original de ' + key + '.');
    return { num, id: ficha.id, orden: ficha.orden, momento: ficha.momento, campo,
      personaje: linea ? linea[0] : null, original: base };
  }

  function original(data, key) {
    return localizar(data, key).original;
  }

  const esObjeto = x => !!x && typeof x === 'object' && !Array.isArray(x);
  const cabe = (s, n) => typeof s === 'string' && s.length <= n * 2 && Array.from(s).length <= n;
  function validar(data, cambios, version, importar) {
    if (!(typeof version === 'string' && version.trim()) && !Number.isSafeInteger(version))
      throw new Error('Falta la versión del documento.');
    if (!Array.isArray(cambios)) throw new Error('Se esperaba una lista de cambios.');
    const vistas = new Set();
    return cambios.map((c, i) => {
      if (!esObjeto(c)) throw new Error('El cambio ' + (i + 1) + ' no es válido.');
      const { key, value, author, at, rev } = c;
      const info = localizar(data, key);
      if (importar && internos.has(info.campo))
        throw new Error('El campo interno ' + key + ' no se puede importar.');
      if (vistas.has(key)) throw new Error('Hay dos propuestas para el campo ' + key + '.');
      vistas.add(key);
      const limite = info.campo.startsWith('voz.') ? 120 : 8000;
      if (!cabe(value, limite)) throw new Error(key + ' debe ser texto de hasta ' + limite + ' caracteres.');
      if (!cabe(author, 40) || !author.trim() || /\p{Cc}/u.test(author))
        throw new Error('El nombre de autor en ' + key + ' debe tener de 1 a 40 caracteres sin controles.');
      if (!Number.isSafeInteger(at) || at < 0 || at > 8640000000000000)
        throw new Error('La fecha de ' + key + ' no es válida.');
      if (!Number.isSafeInteger(rev) || rev < 0) throw new Error('La revisión de ' + key + ' no es válida.');
      info.fecha = new Date(at).toISOString();
      // Solo viajan los campos de la revisión, nunca el estado interno del editor.
      const cambio = { key, value, author, at, rev };
      if (!importar) return { ...cambio, ...info };
      for (const [campo, esperado] of Object.entries(info)) {
        if (c[campo] !== esperado)
          throw new Error('El dato «' + campo + '» de ' + key + ' no coincide con este documento.');
      }
      return cambio;
    });
  }

  function paquete(data, cambios, version) {
    const lista = validar(data, cambios, version, false).filter(c => !internos.has(c.campo));
    return { formato, version, cambios: lista };
  }

  function leer(obj, data, version) {
    if (!esObjeto(obj) || obj.formato !== formato)
      throw new Error('El archivo no es una revisión de diálogos de El bosque de los olvidados.');
    if (obj.version !== version) throw new Error('Esta revisión pertenece a otra versión del documento.');
    return validar(data, obj.cambios, version, true);
  }

  // Se escapa también Markdown para que una propuesta se pueda leer literalmente.
  const md = texto => String(texto).replace(/[&<>]/g, c => entidades[c]).replace(/[\\\x60*_[\]~|#]/g, '\\$&');
  const enLinea = texto => md(texto).replace(/[\r\n]+/g, ' ');
  const cita = texto => '> ' + md(texto).replace(/\r\n?|\n/g, '  \n> ');
  const campos = { momento: 'Título', accion: 'Acción', despues: 'Después', nota: 'Nota de la ficha',
    resumen: 'Sinopsis del capítulo', agregar: 'Diálogos nuevos' };
  function markdown(obj) {
    const salida = ['# Revisión de diálogos · El bosque de los olvidados', '',
      'Versión ' + enLinea(obj.version) + ' · ' + obj.cambios.length +
        (obj.cambios.length === 1 ? ' propuesta' : ' propuestas')];
    let ficha;
    const cambios = obj.cambios.slice().sort((a, b) => a.num.localeCompare(b.num));
    for (const c of cambios) {
      if (ficha !== c.num) {
        ficha = c.num;
        salida.push('', '## Ficha ' + ficha + ' · ' + enLinea(c.momento), '',
          enLinea(c.orden) + ' · ' + enLinea(c.id));
      }
      const [tipo, i] = c.campo.split('.');
      const titulo = campos[tipo] || (tipo === 'voz' ? 'Voz' : 'Texto') +
        ' de la intervención ' + (Number(i) + 1) + ' · ' + enLinea(c.personaje);
      salida.push('', '### ' + titulo, '', enLinea(c.author) + ' · ' +
        c.fecha.replace('T', ' ').replace('Z', ' UTC') + ' · Revisión ' + c.rev);
      if (!sinBase.has(tipo)) salida.push('', '**Original**', '', c.original ? cita(c.original) : '*Sin texto*');
      salida.push('', tipo === 'nota' ? '**Nota**' : '**Propuesta**', '',
        c.value ? cita(c.value) : tipo === 'nota' ? '*Quitar esta nota*' : '*Suprimir este texto*');
    }
    return salida.join('\n') + '\n';
  }

  globalThis.Revision = Object.freeze({ comparar, original, paquete, markdown, leer });
})();
