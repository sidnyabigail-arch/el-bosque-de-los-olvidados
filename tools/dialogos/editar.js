// Editor de un campo. La reserva, el borrador local y la escritura pertenecen al llamador.
(() => {
  'use strict';

  let sesion = null;
  const fecha = new Intl.DateTimeFormat('es', { dateStyle: 'medium', timeStyle: 'short' });
  const firma = entrada => entrada.author + ' · ' + fecha.format(entrada.at) + ' · Revisión ' + entrada.rev;
  const elemento = (tipo, texto) => {
    const nodo = document.createElement(tipo);
    nodo.textContent = texto;
    return nodo;
  };

  function abrir(ctx) {
    if (sesion) return false;
    const panel = document.createElement('dialog');
    panel.id = 'edicion';
    panel.setAttribute('aria-labelledby', 'edicion-titulo');
    panel.setAttribute('aria-describedby', 'edicion-ficha');
    panel.innerHTML = `
      <form novalidate>
        <div class="ed-cabecera">
          <div id="edicion-ficha"></div>
          <h2 id="edicion-titulo"></h2>
          <div class="ed-firma"></div>
        </div>
        <div class="ed-cuerpo">
          <section class="ed-conflicto" aria-labelledby="edicion-aviso" hidden>
            <strong id="edicion-aviso" role="alert"></strong>
            <p class="ed-remoto"></p>
            <div class="ed-acciones">
              <button type="button" id="edicion-usar">Usar la versión nueva</button>
              <button type="button" id="edicion-conservar" class="ed-secundario">Conservar mi borrador</button>
            </div>
            <small>Tu borrador seguirá disponible en esta ventana. Ninguna opción guarda cambios.</small>
          </section>
          <div class="ed-linea">
            <label for="edicion-texto"></label>
            <button type="button" class="ed-enlace" id="edicion-restaurar">Restaurar original</button>
          </div>
          <textarea id="edicion-texto" autofocus rows="4" aria-describedby="edicion-limite edicion-nota"></textarea>
          <div class="ed-linea ed-pie-campo">
            <span id="edicion-nota" role="status"></span><span id="edicion-limite"></span>
          </div>
          <button type="button" class="ed-enlace" id="edicion-recuperar" hidden>Recuperar mi borrador</button>
          <div class="ed-comparacion" role="group" aria-label="Comparación con el original"></div>
          <details class="ed-historial">
            <summary>Cambios previos</summary>
            <ol></ol>
          </details>
        </div>
        <div class="ed-pie">
          <div class="ed-error" role="alert"></div>
          <div class="ed-acciones">
            <button type="button" class="ed-secundario" id="edicion-cancelar">Cancelar</button>
            <button type="submit" id="edicion-guardar">Guardar</button>
          </div>
        </div>
      </form>`;
    const buscar = selector => panel.querySelector(selector);
    if (!ctx.key.endsWith('.resumen')) {
      buscar('.ed-cabecera').insertAdjacentHTML('beforeend', window.Visuales?.boton(ctx.num, ctx.key) || '');
    }
    const texto = buscar('textarea');
    const error = buscar('.ed-error');
    const guardar = buscar('#edicion-guardar');
    const cancelar = buscar('#edicion-cancelar');
    const recuperar = buscar('#edicion-recuperar');
    const conflicto = buscar('.ed-conflicto');
    const historial = buscar('.ed-historial');
    const maximo = ctx.maximo || 8000;
    let base = ctx.actual;
    let pendiente = null;
    const respaldos = [];
    let comparado;
    let ocupado = false;
    let fin = false;
    let consulta = 0;
    const valor = () => base ? base.value : ctx.original;
    const revision = () => base ? base.rev : 0;
    const recuperado = typeof ctx.inicial === 'string' && ctx.inicial !== valor();
    texto.value = recuperado ? ctx.inicial : valor();
    buscar('#edicion-ficha').textContent = 'Ficha ' + ctx.num + '  ·  ' + ctx.autor +
      (ctx.enRed ? '  ·  La sala puede ver tu borrador mientras escribes' : '');
    buscar('h2').textContent = ctx.titulo;
    buscar('label').textContent = ctx.etiqueta;

    function refrescar() {
      const v = texto.value;
      const n = Array.from(v).length;
      const excede = n > maximo;
      // Vaciar una aportación ya guardada la devuelve a su base sin texto.
      // Un campo nuevo en blanco nunca crea una entrada.
      const vacio = !v.trim() && (v.length > 0 || (!ctx.original && !valor()));
      const modificado = v !== valor();
      const invalido = excede || (modificado && vacio);
      guardar.disabled = ocupado || !!pendiente || !modificado || invalido;
      texto.setAttribute('aria-invalid', String(invalido));
      buscar('#edicion-restaurar').disabled = ocupado || v === ctx.original;
      buscar('#edicion-limite').textContent = n + ' / ' + maximo;
      const nota =
        excede ? 'El texto supera el límite.' :
        modificado && vacio ? 'Escribe algo para guardar este campo.' :
        modificado && !v && !ctx.original ? 'Se retirará el texto añadido.' :
        !v && ctx.original ? 'Se propone suprimir este texto.' :
        recuperado && v === ctx.inicial ? 'Borrador recuperado de este dispositivo.' :
        modificado ? 'Cambios sin guardar' : 'Sin cambios';
      if (buscar('#edicion-nota').textContent !== nota) buscar('#edicion-nota').textContent = nota;
      buscar('.ed-firma').textContent = base ? 'Última versión · ' + firma(base) : 'Sin propuestas anteriores';
      // comparar escapa ambos textos antes de insertar las marcas de revisión.
      if (comparado !== v) {
        buscar('.ed-comparacion').innerHTML = excede ? '' : Revision.comparar(ctx.original, v);
        comparado = v;
      }
      recuperar.hidden = !respaldos.some(t => t !== v);
    }

    function cambio() {
      error.textContent = '';
      refrescar();
      try { ctx.borrador(texto.value); }
      catch (e) { error.textContent = e.message || 'No se pudo conservar el borrador local.'; }
    }

    function preparar(v) {
      texto.value = v;
      cambio();
      texto.focus();
    }

    async function anteriores() {
      const id = ++consulta;
      if (!ctx.historial) { historial.hidden = true; return; }
      const lista = buscar('ol');
      lista.replaceChildren(elemento('li', 'Cargando…'));
      try {
        const entradas = await ctx.historial();
        if (fin || id !== consulta) return;
        buscar('summary').textContent = 'Cambios previos (' + entradas.length + ')';
        lista.replaceChildren();
        for (const entrada of entradas) {
          const fila = document.createElement('li');
          fila.append(elemento('strong', firma(entrada)), elemento('p', entrada.value || 'Sin texto'));
          lista.append(fila);
        }
        if (!entradas.length) lista.append(elemento('li', 'Todavía no se ha guardado ninguna propuesta.'));
      } catch (e) {
        if (!fin && id === consulta) lista.replaceChildren(elemento('li', e.message || 'No se pudo consultar el historial.'));
      }
    }

    function actualizar(entrada) {
      if (fin || !entrada || entrada.key !== ctx.key || entrada.rev <= (pendiente?.rev ?? base?.rev ?? -1)) return;
      pendiente = entrada;
      conflicto.hidden = false;
      buscar('#edicion-aviso').textContent = 'Hay una versión más reciente · ' + firma(entrada);
      buscar('.ed-remoto').textContent = entrada.value || 'Se ha propuesto suprimir el texto.';
      buscar('.ed-cuerpo').scrollTop = 0;
      refrescar();
      anteriores();
    }

    function resolver(usarNueva) {
      if (ocupado || !pendiente) return;
      if (usarNueva && texto.value !== valor() && texto.value !== pendiente.value) {
        respaldos.push(texto.value);
      }
      base = pendiente;
      pendiente = null;
      conflicto.hidden = true;
      if (usarNueva && texto.value !== base.value) {
        preparar(base.value);
      } else {
        error.textContent = '';
        refrescar();
        texto.focus();
      }
    }

    function bloquear(si) {
      ocupado = si;
      texto.readOnly = si;
      panel.setAttribute('aria-busy', String(si));
      for (const boton of panel.querySelectorAll('button')) boton.disabled = si;
      refrescar();
    }

    function terminar() {
      fin = true;
      sesion = null;
      panel.close();
      panel.remove();
      ctx.terminar?.();
    }

    async function cerrar() {
      if (fin || ocupado) return;
      bloquear(true);
      try {
        await ctx.cancelar();
        terminar();
      } catch (e) {
        bloquear(false);
        error.textContent = e.message || 'No se pudo cancelar la edición.';
      }
    }

    buscar('form').addEventListener('submit', async evento => {
      evento.preventDefault();
      if (guardar.disabled || ocupado || fin) return;
      error.textContent = '';
      bloquear(true);
      guardar.textContent = 'Guardando…';
      try {
        const guardada = await ctx.guardar(texto.value, revision());
        // Una notificación propia puede llegar antes que la respuesta de guardar.
        if (!pendiente || guardada.rev >= pendiente.rev) { terminar(); return; }
        error.textContent = 'Se guardó tu propuesta. Hay un cambio posterior que debes revisar.';
      } catch (e) {
        if (e.actual) actualizar(e.actual);
        error.textContent = e.message || 'No se pudo guardar. Tu texto sigue aquí.';
      }
      guardar.textContent = 'Guardar';
      bloquear(false);
    });

    buscar('#edicion-usar').onclick = () => resolver(true);
    buscar('#edicion-conservar').onclick = () => resolver(false);
    buscar('#edicion-restaurar').onclick = () => {
      if (texto.value !== valor()) respaldos.push(texto.value);
      preparar(ctx.original);
    };
    recuperar.onclick = () => {
      // Una segunda actualización remota no debe borrar el primer borrador.
      while (respaldos.length && respaldos.at(-1) === texto.value) respaldos.pop();
      if (!respaldos.length) return;
      if (texto.value !== valor()) respaldos.unshift(texto.value);
      preparar(respaldos.pop());
    };
    texto.addEventListener('input', cambio);
    cancelar.onclick = cerrar;
    panel.addEventListener('cancel', evento => { evento.preventDefault(); cerrar(); });
    sesion = { key: ctx.key, actualizar, cerrar };
    document.body.append(panel);
    refrescar();
    panel.showModal();
    anteriores();
    return true;
  }

  globalThis.Edicion = Object.freeze({
    abrir,
    actualizar(entrada) { sesion?.actualizar(entrada); },
    cerrar() { return sesion?.cerrar(); },
    get activa() { return sesion?.key ?? null; }
  });
})();
