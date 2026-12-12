// Las láminas son evidencia de la versión del juego revisada. Las propuestas solo cambian el texto contiguo.
(() => {
  'use strict';
  const {fichas: indice, mini} = __INDICE_VISUAL__;
  const local = __IMAGENES_LOCALES__;
  const src = id => local[id] || '/api/sala?imagen=' + encodeURIComponent(id);
  const icono = '<svg aria-hidden="true" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="m3 17 5-5 4 4 3-3 6 6"/><circle cx="15.5" cy="9" r="1.5"/></svg>';
  let actual = null;
  const seguro = s => esc(s).replaceAll('"','&quot;');
  function boton(num, key) {
    const ficha = indice[num];
    if (!ficha) return '';
    const portada = ficha.vistas[0].imagenes;
    const foto = key ? '' : '<span class="vv-mini">' + portada.map(k =>
      '<img alt="" loading="lazy" src="' + mini[k] + '">').join('') + '</span>';
    return '<button type="button" class="vv-abrir" data-visual="' + num + '" ' +
      (key ? 'data-desde="' + seguro(key) + '" ' : '') + 'aria-haspopup="dialog">' +
      foto + '<span class="vv-rotulo">' + icono + seguro(ficha.boton) + '</span></button>';
  }

  function actualizar() {
    if (!actual) return;
    const {num, ficha, indiceVista, key, panel} = actual;
    const r = fichas.get(num), vista = ficha.vistas[indiceVista];
    const lineas = vista.lineas || r.lineas.map((_,i) => i);
    const borrador = document.querySelector('#edicion[open] #edicion-texto');
    const texto = (k, base) => {
      const editada = activas.get(k);
      const provisional = borrador && key === k;
      const propuesta = provisional ? borrador.value : editada?.value;
      if (propuesta === undefined || propuesta === base) return esc(base);
      const autor = provisional ? 'Tu borrador' : editada.author;
      return '<div class="firma">' + esc(autor) + '</div>' + Revision.comparar(base, propuesta);
    };
    const otros = ['momento','accion','despues','nota','agregar'].filter(c => key === num + '.' + c);
    const html = otros.map(c => '<div class="vv-cita"><b>' + esc(campos[c]) + '</b>' +
      texto(key, r[c] || '') + '</div>').join('') + lineas.map(i => {
        const [voz, frase] = r.lineas[i];
        return '<div class="vv-cita"><div class="vv-voz">' + texto(num+'.voz.'+i,voz) + '</div>' +
          texto(num+'.texto.'+i,frase) + '</div>';
      }).join('');
    const cuerpo = panel.querySelector('.vv-lectura');
    if (html !== actual.contenido) {
      cuerpo.innerHTML = html || '<p>'+esc(r.accion)+'</p>';
      actual.contenido = html;
    }
  }

  function abrir(b) {
    const num = b.dataset.visual, ficha = indice[num], key = b.dataset.desde;
    if (!ficha || actual) return;
    const panel = document.createElement('dialog');
    panel.id = 'visor-visual';
    panel.setAttribute('aria-labelledby','vv-titulo');
    panel.innerHTML = '<div class="vv-cab"><div class="vv-id"><small>Ficha ' + num +
      '</small><h2 id="vv-titulo"></h2></div><button type="button" class="vv-cerrar" aria-label="Cerrar referencia" autofocus>×</button></div>' +
      '<div class="vv-opciones" role="group" aria-label="Vistas de la referencia"></div>' +
      '<div class="vv-cuerpo"><div class="vv-arte"><div class="vv-barra"><span aria-live="polite"></span>' +
      '<button type="button" class="vv-zoom" aria-pressed="false">Ampliar</button></div>' +
      '<div class="vv-marco" tabindex="0" role="region" aria-label="Imágenes del juego"><div class="vv-hoja"></div></div>' +
      '<p class="vv-pie"></p></div><section class="vv-textos" aria-label="Texto en revisión">' +
      '<div class="vv-subtitulo">En el guion</div><div class="vv-lectura"></div></section></div>';
    const q = selector => panel.querySelector(selector);
    q('h2').textContent = ficha.titulo;
    if (ficha.persona) {
      const retrato = new Image();
      retrato.alt = ficha.nombre;
      retrato.className = 'vv-cara';
      retrato.src = src(ficha.persona);
      retrato.onerror = () => retrato.remove();
      q('.vv-cab').prepend(retrato);
    }
    const grupo = q('.vv-opciones'), marco = q('.vv-marco'), hoja = q('.vv-hoja'), zoom = q('.vv-zoom');
    const cuerpo = q('.vv-cuerpo');
    actual = {num, ficha, key, panel};
    function ampliar(si) {
      marco.classList.toggle('vv-grande',si);
      zoom.setAttribute('aria-pressed',String(si));
      zoom.textContent = si ? 'Ajustar' : 'Ampliar';
      marco.scrollTo(0,0);
    }
    function mostrar(i) {
      actual.indiceVista = i;
      const vista = ficha.vistas[i];
      Array.from(grupo.children).forEach((el,j)=>el.setAttribute('aria-pressed',String(i===j)));
      q('.vv-barra span').textContent = vista.tipo;
      q('.vv-pie').textContent = vista.pie;
      hoja.replaceChildren();
      hoja.classList.toggle('vv-doble',vista.imagenes.length === 2);
      for (const [j,id] of vista.imagenes.entries()) {
        const imagen = new Image();
        imagen.alt = ficha.titulo + ' · ' + vista.label +
          (vista.imagenes.length > 1 ? (j ? ' · Hoja derecha' : ' · Hoja izquierda') : '') + '. ' + vista.pie;
        imagen.draggable = false;
        imagen.onerror = () => {
          const error = document.createElement('p');
          error.textContent = 'No se pudo abrir esta imagen. ';
          const reintentar = document.createElement('button');
          reintentar.type = 'button';
          reintentar.textContent = 'Reintentar';
          reintentar.onclick = () => mostrar(i);
          error.append(reintentar);
          imagen.replaceWith(error);
        };
        imagen.src = src(id);
        hoja.append(imagen);
      }
      ampliar(false);
      actualizar();
      cuerpo.scrollTop = q('.vv-textos').scrollTop = 0;
    }
    grupo.hidden = ficha.vistas.length < 2;
    ficha.vistas.forEach((vista,i) => {
      const opcion = document.createElement('button');
      opcion.type = 'button';
      opcion.textContent = vista.label.replace(/^En escena$/, 'Captura').replace(/^Escena /, 'Captura ');
      opcion.onclick = () => mostrar(i);
      grupo.append(opcion);
    });
    zoom.onclick = () => ampliar(!marco.classList.contains('vv-grande'));
    hoja.onclick = e => {
      if (e.target.tagName !== 'IMG') return;
      const x = e.offsetX / e.target.clientWidth, y = e.offsetY / e.target.clientHeight;
      zoom.click();
      if (marco.classList.contains('vv-grande')) {
        const a = e.target.getBoundingClientRect(), m = marco.getBoundingClientRect();
        marco.scrollTo(a.left-m.left+a.width*x-m.width/2,a.top-m.top+a.height*y-m.height/2);
      }
    };
    q('.vv-cerrar').onclick = () => panel.close();
    panel.onclose = () => {
      actual = null;
      panel.remove();
      const origen = b.isConnected ? b : document.querySelector('#f'+num+' [data-visual]');
      origen?.focus({preventScroll:true});
    };
    document.body.append(panel);
    const linea = key?.match(/\.(?:voz|texto)\.(\d+)$/);
    const inicio = linea ? ficha.vistas.findIndex(v=>v.lineas?.includes(Number(linea[1]))) : 0;
    mostrar(Math.max(0,inicio));
    panel.showModal();
  }
  document.addEventListener('click',e => {
    const b = e.target.closest('button[data-visual]');
    if (b) abrir(b);
  });
  window.Visuales = {boton,actualizar,tiene: num => Object.hasOwn(indice,num)};
})();
