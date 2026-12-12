// El enlace privado sólo vive en el cuadro abierto y en el portapapeles si se pide.
(() => {
  'use strict';

  function abrir({ invitar }) {
    if (document.getElementById('invitacion')) return false;
    const dialogo = document.createElement('dialog');
    dialogo.id = 'invitacion';
    dialogo.setAttribute('aria-labelledby', 'invitacion-titulo');
    dialogo.setAttribute('aria-describedby', 'invitacion-aviso');
    dialogo.innerHTML = `
      <div class="inv-titulo">
        <h2 id="invitacion-titulo">Invitar a la revisión</h2>
        <p id="invitacion-aviso">Comparte este enlace solo con tu amiga. Quien lo tenga podrá leer y editar el guion. Los dos verán en directo el cursor y los borradores del otro.</p>
      </div>
      <div class="inv-contenido">
        <div id="invitacion-datos" hidden>
          <label for="invitacion-enlace">Enlace privado</label>
          <div class="inv-fila">
            <input id="invitacion-enlace" type="url" readonly spellcheck="false" autocomplete="off" dir="ltr">
            <button id="invitacion-copiar" type="button">Copiar enlace</button>
          </div>
        </div>
        <p id="invitacion-estado" role="status"></p>
        <p id="invitacion-error" role="alert"></p>
        <button type="button" id="invitacion-reintentar" hidden>Consultar enlace vigente</button>
        <button type="button" id="invitacion-renovar" aria-expanded="false" aria-controls="invitacion-pregunta" hidden>Renovar enlace</button>
        <section id="invitacion-pregunta" aria-labelledby="invitacion-advertencia" hidden>
          <strong id="invitacion-advertencia">¿Renovar el enlace privado?</strong>
          <p id="invitacion-consecuencia">Todas las invitaciones anteriores dejarán de dar acceso, también a quienes ya hayan entrado. Tendrás que enviarle el nuevo enlace a tu amiga.</p>
          <div class="inv-fila">
            <button type="button" id="invitacion-atras">Mantener enlace</button>
            <button type="button" id="invitacion-confirmar" aria-describedby="invitacion-consecuencia">Sí, renovar enlace</button>
          </div>
        </section>
      </div>
      <div class="inv-pie"><button type="button" id="invitacion-cerrar">Cerrar</button></div>`;

    const id = nombre => dialogo.querySelector('#invitacion-' + nombre);
    const enlace = id('enlace');
    const estado = id('estado');
    const error = id('error');
    const pregunta = id('pregunta');
    const renovar = id('renovar');
    const copiar = id('copiar');
    const reintentar = id('reintentar');
    let ocupado = false;

    function bloquear(valor) {
      ocupado = valor;
      copiar.disabled = renovar.disabled = reintentar.disabled = id('confirmar').disabled = valor;
    }

    function preguntar(mostrar) {
      pregunta.hidden = !mostrar;
      renovar.setAttribute('aria-expanded', String(mostrar));
      if (mostrar) id('atras').focus();
      else renovar.focus();
    }

    async function obtener(rotar) {
      if (ocupado || !dialogo.open || (rotar && pregunta.hidden)) return;
      bloquear(true);
      pregunta.hidden = renovar.hidden = reintentar.hidden = id('datos').hidden = true;
      renovar.setAttribute('aria-expanded', 'false');
      // Tras un fallo de red la rotación puede haberse aplicado en el servidor.
      // No volver a enseñar el enlace anterior ni repetir la rotación automáticamente.
      enlace.value = '';
      error.textContent = '';
      estado.textContent = rotar ? 'Renovando el enlace…' : 'Consultando el enlace…';
      try {
        const url = await invitar(rotar);
        if (!dialogo.open) return;
        if (typeof url !== 'string' || !/^https?:\/\//i.test(url) || !enlaceSeguro(url))
          throw new Error('La sala no devolvió un enlace válido.');
        enlace.value = url;
        id('datos').hidden = renovar.hidden = false;
        estado.textContent = rotar ? 'Enlace renovado. Las invitaciones anteriores ya no dan acceso.' : '';
      } catch (e) {
        if (!dialogo.open) return;
        estado.textContent = '';
        error.textContent = (rotar ? 'No se pudo confirmar la renovación. ' : '') +
          (e?.message || 'No se pudo obtener la invitación. Inténtalo de nuevo.');
        reintentar.hidden = false;
      } finally {
        bloquear(false);
        if (dialogo.open) (enlace.value ? copiar : reintentar).focus();
      }
    }

    function enlaceSeguro(url) {
      try {
        const destino = new URL(url);
        return !destino.username && !destino.password;
      } catch { return false; }
    }

    copiar.onclick = async evento => {
      if (ocupado || !enlace.value || evento.detail > 1) return;
      bloquear(true);
      try {
        await navigator.clipboard.writeText(enlace.value);
        if (dialogo.open) estado.textContent = 'Enlace copiado.';
      } catch {
        if (!dialogo.open) return;
        enlace.focus();
        enlace.select();
        estado.textContent = 'Enlace seleccionado. Usa Copiar en el menú de tu dispositivo o pulsa Ctrl + C (⌘ + C en Mac).';
      } finally {
        bloquear(false);
        if (dialogo.open && document.activeElement !== enlace) copiar.focus();
      }
    };

    enlace.onclick = () => enlace.select();
    enlace.onfocus = () => enlace.select();
    renovar.onclick = () => preguntar(true);
    id('atras').onclick = () => preguntar(false);
    id('confirmar').onclick = () => obtener(true);
    reintentar.onclick = () => obtener(false);
    id('cerrar').onclick = () => dialogo.close();
    dialogo.oncancel = evento => {
      if (!pregunta.hidden) { evento.preventDefault(); preguntar(false); }
    };
    dialogo.onclose = () => { enlace.value = ''; dialogo.remove(); };
    document.body.append(dialogo);
    dialogo.showModal();
    obtener(false);
    return true;
  }

  globalThis.Compartir = Object.freeze({ abrir });
})();
