// Cargar en la cabecera, antes de que el navegador pinte la página.
(() => {
  'use strict';
  const key = 'elbosque.dialogos.tema';
  const root = document.documentElement;
  const system = window.matchMedia('(prefers-color-scheme: dark)');
  const valid = value => value === 'dark' || value === 'light' ? value : null;
  let choice = null;
  let button;
  try {
    choice = valid(localStorage.getItem(key));
  } catch {
    // Algunos navegadores restringen el almacenamiento al abrir el HTML local.
  }

  const sun = '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>';
  const moon = '<path d="M20.9 13.4A9 9 0 0 1 10.6 3.1a9 9 0 1 0 10.3 10.3Z"/>';

  function apply() {
    const theme = choice || (system.matches ? 'dark' : 'light');
    root.dataset.theme = theme;
    if (!button) return;
    const dark = theme === 'dark';
    const name = dark ? 'modo claro' : 'modo oscuro';
    button.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
      + (dark ? sun : moon) + '</svg>' + (dark ? 'Modo claro' : 'Modo oscuro');
    button.setAttribute('aria-label', 'Cambiar a ' + name);
    button.title = 'Cambiar a ' + name;
  }

  apply();
  function bind() {
    button = document.getElementById('tema');
    if (!button) return;
    button.type = 'button';
    button.addEventListener('click', () => {
      choice = root.dataset.theme === 'dark' ? 'light' : 'dark';
      apply();
      try { localStorage.setItem(key, choice); } catch { /* La elección dura hasta cerrar esta vista. */ }
    });
    apply();
    button.hidden = false;
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind, { once: true });
  else bind();
  system.addEventListener('change', () => { if (!choice) apply(); });
  window.addEventListener('storage', event => {
    if (event.key !== key && event.key !== null) return;
    choice = valid(event.newValue);
    apply();
  });
})();
