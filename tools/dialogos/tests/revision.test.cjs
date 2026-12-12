const test = require('node:test');
const assert = require('node:assert/strict');
require('../revision.js');
const { comparar, original, paquete, markdown, leer } = globalThis.Revision;

const data = [
  { num: '060', id: 'pip.farol', orden: '02.02.10', capitulo: 2,
    resumen: 'Pip se despide.', momento: 'Una cinta', accion: 'Cuelga el farol.', despues: 'Guarda la cinta.',
    lineas: [['Pip', '¡Papá, abre!'], ['Tú', 'He visto la luz.']] },
  { num: '061', id: 'brumo.caja', orden: '02.02.12', capitulo: 2,
    momento: 'Una caja', accion: 'Vuelve a hablar.', despues: '', lineas: [] },
  { num: '113', id: 'molino.ventana', orden: '03.04.20', capitulo: 3,
    resumen: 'Se abre la ventana.', momento: 'El molino', accion: 'Acércate.', despues: '', lineas: [] }
];
const version = 'documento-7';
const cambio = (key, value, extra = {}) =>
  ({ key, value, author: 'Inés', at: Date.UTC(2026, 11, 10, 17, 16, 23), rev: 0, ...extra });
const exportar = cambios => paquete(data, cambios, version);
const importar = obj => leer(JSON.parse(JSON.stringify(obj)), data, version);

test('compara palabras, tildes y signos sin tachar lo que se conserva', () => {
  const vista = comparar('¡Qué día, Pip!', '¡Qué tarde, Pip!');
  assert.match(vista, /class="original".*¡Qué <del>día<\/del>, Pip!.*class="propuesta".*¡Qué <ins>tarde<\/ins>, Pip!/);
  assert.match(comparar('¿Cuando?', '¿Cuándo?'), /¿<ins>Cuándo<\/ins>\?/);
  assert.match(comparar('¿Mora?', '¡Mora!'), /<del>¿<\/del>Mora<del>\?<\/del>/);
  assert.doesNotMatch(comparar('Vuelve mañana.', 'Vuelve mañana.'), /<del>|<ins>/);
  assert.doesNotMatch(comparar('Vuelve mañana.', 'Vuelve aquí mañana.'), /<del>/);
  assert.doesNotMatch(comparar('Vuelve aquí mañana.', 'Vuelve mañana.'), /<ins>/);
  assert.match(comparar('Pip, Pip, ven.', 'Pip, ven.'), /<del>Pip,<\/del>/);
});

test('representa sin ambigüedad un campo nuevo y la supresión completa', () => {
  assert.match(comparar('Adiós.', ''), /<del>Adiós\.<\/del>.*Suprimir este texto/);
  assert.match(comparar('', '¿Y hoy?'), /Sin texto.*<ins>¿Y hoy\?<\/ins>/);
  assert.doesNotMatch(comparar('', ''), /Suprimir|<del>|<ins>/);
});

test('cada bloque contiene exactamente su versión, incluso con emojis, HTML y saltos de línea', () => {
  const opciones = ['a  b', 'A\tB\nC', '¿Tú…?', 'n\u0303', '🐈‍⬛ 🐾', '  “¿Pip?”  ', 'a', '¡Ah! ¿Ah?',
    '<img src=x onerror=alert(1)>', '</del><script>malo()</script>', '&lt; & " \\ \''];
  const plano = s => s.replace(/<\/?(ins|del)>/g, '').replace(/&(?:amp|lt|gt|quot|#39);/g,
    k => ({ '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'" })[k]);
  for (const a of opciones) for (const b of opciones) {
    const vista = comparar(a, b);
    assert.doesNotMatch(vista, /<img|<script/i);
    const bloques = [...vista.matchAll(/<span class="contenido">(.*?)<\/span>/gs)];
    assert.deepEqual(bloques.map(m => plano(m[1])), [a, b]);
  }
});

test('lee campos originales con su clave exacta y controla el alcance de los de capítulo', () => {
  for (const campo of ['momento', 'accion', 'despues', 'resumen'])
    assert.equal(original(data, '060.' + campo), data[0][campo]);
  assert.equal(original(data, '060.voz.0'), 'Pip');
  assert.equal(original(data, '060.texto.1'), 'He visto la luz.');
  assert.equal(original(data, '113.resumen'), 'Se abre la ventana.');
  for (const key of ['060.reparto', '061.nota', '061.estado', '061.agregar', '113.reparto'])
    assert.equal(original(data, key), '');
  for (const key of ['061.resumen', '061.reparto', '060.texto.2', '060.texto.01', '060.texto.-1',
    '061.voz.0', '060.texto', '060.__proto__', '060.momento.extra', '000.nota', '60.nota', null])
    assert.throws(() => original(data, key), Error, String(key));
});

test('el paquete conserva autoría y originales, descarta secretos y permite ida y vuelta', () => {
  const cambios = [cambio('060.texto.0', '¡Papá, ya llegué!'), cambio('060.voz.1', 'Elio'),
    cambio('060.despues', ''), cambio('061.nota', 'Ver al amanecer.', { rev: 19 })];
  const obj = exportar(cambios.map(c => ({ ...c, token: 'secreto', cookie: 'secreto' })));
  assert.doesNotMatch(JSON.stringify(obj), /secreto/);
  assert.deepEqual(obj.cambios[0], { ...cambios[0], num: '060', id: 'pip.farol', orden: '02.02.10',
    momento: 'Una cinta', personaje: 'Pip', campo: 'texto.0', original: '¡Papá, abre!',
    fecha: '2026-12-10T17:16:23.000Z' });
  assert.equal(obj.cambios[1].personaje, 'Tú');
  assert.equal(obj.cambios[3].personaje, null);
  obj.cambios[0].session = 'secreto';
  assert.deepEqual(importar(obj), cambios);
  assert.deepEqual(importar(exportar([])), []);
});

test('las sinopsis y los diálogos nuevos se intercambian sin exponer el estado interno', () => {
  const cambios = [cambio('113.resumen', 'El molino vuelve a girar.'),
    cambio('061.agregar', 'Mora — ¡Hola!\nPip — ¿Qué tal?')];
  const obj = exportar([...cambios, cambio('060.reparto', 'privado'), cambio('061.estado', 'privado')]);
  assert.doesNotMatch(JSON.stringify(obj), /privado/);
  assert.deepEqual(importar(obj), cambios);
  const texto = markdown(obj);
  assert.match(texto, /Sinopsis del capítulo.*Se abre la ventana\..*El molino vuelve a girar\./s);
  assert.match(texto, /Diálogos nuevos.*Mora — ¡Hola!  \n> Pip — ¿Qué tal\?/s);
  assert.ok(texto.indexOf('Ficha 061') < texto.indexOf('Ficha 113'));
  assert.deepEqual(importar(obj), cambios);
  for (const key of ['060.reparto', '061.estado'])
    assert.throws(() => importar({ ...obj, cambios: [cambio(key, 'privado')] }), /interno/);
});

test('rechaza una revisión ajena, repetida, desactualizada o adulterada', () => {
  const a = cambio('060.texto.0', 'Buenas tardes.');
  const obj = exportar([a]);
  for (const malo of [null, [], {}, { ...obj, formato: 'otro' }, { ...obj, version: 'otro' },
    { ...obj, cambios: 'texto' }, { ...obj, cambios: [null] }, { ...obj, cambios: [...obj.cambios, ...obj.cambios] }])
    assert.throws(() => importar(malo), Error);
  for (const campo of ['num', 'id', 'orden', 'campo', 'personaje', 'original', 'fecha', 'momento']) {
    const alterado = { ...obj.cambios[0], [campo]: 'otro dato' };
    assert.throws(() => importar({ ...obj, cambios: [...obj.cambios.slice(0, 0), alterado] }), new RegExp(campo));
  }
  assert.throws(() => exportar([a, a]), /dos propuestas/);
});

test('aplica límites por puntos de código y verifica los metadatos de cada cambio', () => {
  const max = cambio('060.texto.0', '🐾'.repeat(8000), { author: '🐈'.repeat(40), at: 0, rev: Number.MAX_SAFE_INTEGER });
  assert.deepEqual(importar(exportar([max])), [max]);
  const voz = cambio('060.voz.0', 'ó'.repeat(120));
  assert.deepEqual(importar(exportar([voz])), [voz]);
  for (const extra of [{ value: null }, { value: '🐾'.repeat(8001) }, { author: 'a'.repeat(41) },
    { author: '' }, { author: '   ' }, { author: 'a\u0080b' }, { author: 'A\nB' }, { author: 1 },
    { at: 8640000000000001 }, { at: -1 }, { at: 1.2 }, { rev: -1 }, { rev: 1.5 }, { rev: 2 ** 53 }])
    assert.throws(() => exportar([{ ...max, ...extra }]), Error);
  assert.throws(() => exportar([{ ...voz, value: 'á'.repeat(121) }]), /120/);
});

test('Markdown agrupa por ficha, conserva los dos textos y escapa propuestas maliciosas', () => {
  const obj = exportar([cambio('060.texto.0', '<script>x</script> [abrir](javascript:alert)'),
    cambio('060.voz.1', ''), cambio('060.nota', 'Primera línea\nSegunda línea')]);
  const texto = markdown(obj);
  assert.equal(texto.match(/## Ficha 060/g).length, 1);
  assert.match(texto, /intervención 1 · Pip/);
  assert.match(texto, /Inés.*2026-12-10.*UTC/);
  assert.match(texto, /¡Papá, abre!/);
  assert.match(texto, /Suprimir este texto/);
  assert.doesNotMatch(texto, /<script>|\[abrir\]\(/);
  assert.match(texto, /Primera línea  \n> Segunda línea/);
});
