const $=id=>document.getElementById(id), norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase(), esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
function isSpeaker(s,a){
 const v=s.split(' · ')[0].split(',')[0];
 if(v===a)return true;
 if(v==='Lira y Brumo')return a==='Lira'||a==='Brumo';
 return ({'Voz de Elio':'Elio','Maestra':'Maestra de las mechas','Mora en la grabación':'Mora','Eco de Brumo':'Brumo','Eira en la grabación':'Eira'})[v]===a
}
const people=new Set(['Tú','Pip','Mora','Brumo','Elio','Timo','Lira','Nara','Alma','Conservador','Barquero','Guardiana','Habitante','Cervatilla','Ciro','Maestra de las mechas','Voz de la molinera','Voz del cuarto contiguo','Voz del refugio','Eira','Eco de Brumo','Eira en la grabación','Mora en la grabación','Máscaras']);
const add=(id,value,label)=>$(id).add(new Option(label,value));
for (const [n, cap] of Object.entries(resumenes.capitulos)) {
  data.find(r => String(r.capitulo) === n).resumen = cap.resumen;
}
const parte = n => n === 99 ? '99' : (n <= 4 ? 'parte1' : 'parte2');
for (const [i,p] of resumenes.partes.entries()) add('chapter','parte'+(i+1),'Parte '+(i+1)+' · '+p.capitulos);
for (const [id,t] of Object.entries(titles)) add('chapter',id,t);
for (const s of [...people].sort((a,b)=>a.localeCompare(b,'es'))) add('actor',s,s);
add('kind','visual','Con ayuda visual');
for (const k of new Set(data.map(r=>r.tipo))) add('kind',k,k==='Guion'?'Contexto del guion':k);
const fichas = new Map(data.map(r=>[r.num,r]));
for (const r of data) r.text=norm(['ficha '+r.num,r.orden,r.momento,r.accion,r.escena,r.despues,...r.lineas.flat()].join(' '));
const fecha = new Intl.DateTimeFormat('es', {day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});
const campos = {momento:'Título',accion:'Acción',despues:'Después',nota:'Nota de revisión',agregar:'Diálogos nuevos',
  voz:'Quién habla',texto:'Diálogo',resumen:'Sinopsis del capítulo'};
const personal = 'elbosque.dialogos.nombre';
function leer(k) { try {return localStorage.getItem(k);} catch {return null;} }
function quitar(k) { try {localStorage.removeItem(k);} catch {} }
let autor = leer(personal) || '', vista='lectura', sincronizado=false, abriendo=false, reloj;
let entradas = new Map(), activas = new Map(), porFicha=new Map(), turnos=new Map(), usuarios=[];
let ultimoEstado='', vivo, lector='';
const canal=Canal.crear({version, data, alCambiar, alEstado});
const guardar = ediciones => canal.enviar({op:'guardar',author:autor,ediciones});
const edit = (key,value) => ({key,value,base:entradas.get(key)?.rev || 0});
const original = key => Revision.original(data,key);
const internas = key => key.endsWith('.estado') || key.endsWith('.reparto');
const propuestas = () => [...activas.values()].filter(e=>!internas(e.key));
const principal = n => data.find(r=>r.capitulo===n).num;
function aviso(texto) {
  clearTimeout(reloj);
  $('aviso').textContent=texto; $('aviso').hidden=false;
  reloj=setTimeout(()=>$('aviso').hidden=true,5500);
}
function alEstado(estado,mensaje) {
  const nombre = {'local':'Copia local · Solo en este dispositivo','conectado':'En línea','sin acceso':'Acceso vencido · Abre la nueva invitación'};
  $('conexion').textContent=nombre[estado] || mensaje || estado;
  $('conexion').dataset.estado=estado;
  $('conexion').title=mensaje || '';
  $('web').hidden=canal.enRed && estado!=='sin acceso';
  if (estado==='sin acceso') $('invitar').hidden=true;
  vivo?.estado(estado==='conectado');
}
function perfil() {
  $('nombre').textContent=autor || 'Poner mi nombre';
  $('nombre').title='Cambiar nombre';
  $('gente').textContent=[...new Set(usuarios.filter(x=>x.session!==canal.session && x.until>Date.now()).map(x=>x.author))].join(' · ');
}
function presencia() {
  if ((autor||lector) && sincronizado && (!document.hidden || Edicion.activa))
    canal.enviar({op:'presencia',author:autor||lector}).catch(()=>{});
}
function pedirNombre(cambiar=false) {
  if (autor && !cambiar) return Promise.resolve(true);
  const d=$('perfil'), i=$('autor');
  if (d.open) return Promise.resolve(false);
  i.value=autor;
  return new Promise(resolve=>{
    d.onclose=()=>resolve(d.returnValue==='ok');
    $('atras').onclick=()=>d.close('cancelar');
    $('aceptar').onclick=()=>{
      const s=i.value.trim();
      if (!s || /\p{Cc}/u.test(s)) {i.focus();return;}
      autor=s;
      try {localStorage.setItem(personal,s);} catch {}
      perfil(); presencia(); d.close('ok');
      if (vista==='resumen') panorama();
    };
    i.onkeydown=e=>{if(e.key==='Enter' && !e.isComposing) $('aceptar').click();};
    d.returnValue=''; d.showModal(); i.select();
  });
}
function alCambiar(r) {
  const primer=!sincronizado;
  sincronizado=true;
  usuarios=r.usuarios || [];
  if (canal.enRed && r.generacion) {
    lector=r.owner?'Titular':'Invitado';
    vivo ??= Presencia.crear({session:canal.session,version,ir:irEnDirecto,
      fichas,original,principal});
    vivo.actualizar(r);
  }
  perfil();
  $('invitar').hidden=!canal.enRed || !r.owner;
  const nueva=new Map(r.entradas.map(e=>[e.key,e]));
  const antes=entradas;
  entradas=nueva;
  const cambios=r.entradas.filter(e=>e.rev!==antes.get(e.key)?.rev);
  const remotas=r.reservas.filter(x=>x.session!==canal.session && x.until>Date.now());
  const estado=JSON.stringify(remotas.map(x=>[x.key,x.author]));
  if (primer) presencia();
  if (!primer && !cambios.length && ultimoEstado===estado) return;
  const afectadas = new Set([...cambios.map(e=>e.key), ...turnos.keys(), ...remotas.map(e=>e.key)].map(k=>k.split('.')[0]));
  ultimoEstado=estado;
  turnos=new Map(remotas.map(x=>[x.key,x.author]));
  activas=new Map(r.entradas.filter(e=>e.value!==original(e.key)).map(e=>[e.key,e]));
  porFicha=new Map();
  Visuales.actualizar();
  for (const e of propuestas()) {
    const num=e.key.split('.')[0];
    if (!porFicha.has(num)) porFicha.set(num,[]);
    porFicha.get(num).push(e);
  }
  if (Edicion.activa) Edicion.actualizar(entradas.get(Edicion.activa));
  const todas=propuestas().sort((a,b)=>b.at-a.at);
  $('cantidad').textContent=todas.length;
  const ultimo=todas[0];
  $('ultimo').hidden=!ultimo;
  if (ultimo) {
    const num=ultimo.key.slice(0,3);
    $('ultimo').textContent='Último cambio · '+ultimo.author+' · '+num;
    $('ultimo').onclick=()=>ir(num);
  }
  // Mantener el punto de lectura al llegar una propuesta de otra persona.
  if (vista==='resumen') panorama();
  else if (vista==='cambios'||$('q').value||$('actor').value||cambios.some(e=>e.key.endsWith('.reparto'))) render();
  else {
    for (const num of afectadas) {
      const elemento=$('f'+num);
      if (elemento) elemento.outerHTML=card(fichas.get(num));
    }
  }
}
function etiqueta(key) {
  const [num,k,i]=key.split('.');
  if (i===undefined) return campos[k];
  return campos[k]+' · Línea '+(Number(i)+1)+' · '+fichas.get(num).lineas[i][0];
}
async function editar(key) {
  if (abriendo || Edicion.activa) return;
  abriendo=true;
  try {
    if (!await pedirNombre()) return;
    const num=key.slice(0,3), r=fichas.get(num);
    const antes=entradas.get(key);
    await canal.enviar({op:'reservar',key,author:autor});
    const actual=entradas.get(key) || antes;
    const borrador='elbosque.borrador.'+version+'.'+autor+'.'+key;
    let copia=null;
    try {copia=JSON.parse(leer(borrador));} catch {}
    // Un borrador recuperado conserva la base sobre la cual se escribió.
    const base=copia && typeof copia.value==='string' ? copia.base : actual;
    Edicion.abrir({key, num, titulo:key.endsWith('.resumen')?titles[r.capitulo]:r.momento,
      etiqueta:etiqueta(key), original:original(key), actual:base || null, inicial:copia?.value,
      autor, enRed:canal.enRed, maximo:key.includes('.voz.')?120:8000,
      historial:()=>canal.historial(key),
      borrador:value=>{
        vivo?.edicion(key,value);
        localStorage.setItem(borrador,JSON.stringify({value,base:base||null}));
      },
      terminar:()=>vivo?.edicion(null),
      cancelar:async()=>{
        quitar(borrador);
        await canal.enviar({op:'soltar',key,author:autor}).catch(()=>{});
      },
      guardar:async(value,rev)=>{
        const [e]=await guardar([{key,value,base:rev}]);
        quitar(borrador);
        aviso(canal.enRed?'Guardado en la sala':'Guardado en este navegador');
        return e;
      }
    });
    // Al reabrir un borrador, transmitir solo la propuesta que el editor muestra.
    vivo?.edicion(key,typeof copia?.value==='string'?copia.value:null);
    if (actual) Edicion.actualizar(actual);
  } catch(e) {aviso(e.message);}
  finally {abriendo=false;}
}
async function asignar(caps,tomar) {
  if (!await pedirNombre()) return;
  const lote=caps.map(n=>principal(n)+'.reparto')
    .filter(key=>tomar?!activas.has(key):activas.get(key)?.value===autor)
    .map(key=>edit(key,tomar?autor:''));
  if (!lote.length) return aviso('El reparto acaba de cambiar. Revisa los capítulos disponibles.');
  try {await guardar(lote);aviso(tomar?'Capítulos asignados a '+autor:'Capítulos liberados');}
  catch(e){aviso(e.message);}
}
async function revisar(num) {
  if (!await pedirNombre()) return;
  const key=num+'.estado';
  try {await guardar([edit(key,activas.has(key)?'':'revisada')]);}
  catch(e){aviso(e.message);}
}
const pluma='<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="m3 21 4.8-1 13-13a2.9 2.9 0 0 0-4-4l-13 13zM14.5 5.5l4 4"/></svg>';
function boton(key,texto='') {
  const titulo='Editar '+etiqueta(key)+' · Ficha '+key.slice(0,3);
  const ocupado=turnos.get(key);
  return '<button type="button" data-editar="'+key+'" class="lapiz'+(texto?' con-texto':'')+'" aria-label="'+esc(titulo).replaceAll('"','&quot;')+'" title="'+esc(titulo).replaceAll('"','&quot;')+'">'+
    (ocupado?'<small>'+esc(ocupado)+' está editando</small>':(texto?esc(texto):pluma))+'</button>';
}
function campo(key, base, tag='div', clase='',prefijo='') {
  const e=activas.get(key);
  const html=e?'<div class="firma">'+esc(e.author)+' · '+fecha.format(e.at)+'</div>'+Revision.comparar(base,e.value):esc(base);
  return '<div class="campo '+clase+(e?' editado':'')+'"><div class="valor">'+prefijo+(e?html:'<'+tag+'>'+html+'</'+tag+'>')+'</div>'+boton(key)+'</div>';
}
function card(r) {
  const ref=r.tipo==='Guion', id='f'+r.num, k=r.num+'.', hecha=activas.get(k+'estado');
  let html='<article id="'+id+'" class="'+(ref?'ref':'')+'"><aside><a href="#'+id+'">Ficha '+r.num+'</a><strong>'+esc(ref?'Contexto del guion':r.tipo)+'</strong>'+esc(ref?r.orden.slice(0,5):r.escena)+
    Visuales.boton(r.num)+'<button type="button" data-estado="'+r.num+'" class="marca" aria-pressed="'+!!hecha+'">'+(hecha?'✓ Revisada · '+esc(hecha.author):'Marcar revisada')+'</button></aside><div>';
  html+=campo(k+'momento',r.momento,'h3','titulo')+campo(k+'accion',r.accion,'p','accion');
  html+=r.lineas.map(([s,t],i)=>'<div class="say '+(s==='Acción'?'stage':s.toLowerCase().includes('opción')?'opt':'')+'">'+
    campo(k+'voz.'+i,s,'b','voz')+campo(k+'texto.'+i,t,'span','frase')+'</div>').join('');
  if (r.despues || activas.has(k+'despues')) html+=campo(k+'despues',r.despues,'p','after','<b>Después</b> ');
  for (const [a,b] of [['agregar','Diálogos nuevos'],['nota','Nota'],['resumen','Sinopsis del capítulo']]) {
    if (activas.has(k+a)) html+=campo(k+a,original(k+a),'div','extra','<b>'+b+'</b>');
  }
  return html+'<div class="extras">'+(!activas.has(k+'nota')?boton(k+'nota','+ Nota'):'')+
    (!activas.has(k+'agregar')?boton(k+'agregar','+ Diálogo'):'')+'</div></div></article>';
}
function panorama() {
  $('count').textContent='15 capítulos · 2 partes';
  Panorama.render($('panorama'),{data,titles,resumenes,cambios:[...activas.values()],autor,editar,ir,asignar,filtrar});
}
function render() {
  const resumen=vista==='resumen';
  for (const v of ['lectura','resumen','cambios']) $(v).setAttribute('aria-pressed',String(v===vista));
  $('main').hidden=$('filters').hidden=$('imprimir').hidden=resumen;
  $('panorama').hidden=!resumen;
  if (resumen) return panorama();
  // Al volver desde el resumen, la página de lectura refleja la última versión.
  const q=norm($('q').value.trim()), c=$('chapter').value, a=$('actor').value, k=$('kind').value;
  let last=-1,html='',n=0;
  for (const r of data) {
    const cambios=porFicha.get(r.num)||[];
    if (vista==='cambios' && !cambios.length) continue;
    if (c ? String(r.capitulo)!==c && parte(r.capitulo)!==c : r.capitulo===99 && vista!=='cambios') continue;
    if (a && !r.lineas.some(([s],i)=>isSpeaker(s,a)||isSpeaker(activas.get(r.num+'.voz.'+i)?.value||'',a))) continue;
    if (k==='visual' ? !Visuales.tiene(r.num) : k && r.tipo!==k) continue;
    if (q && !r.text.includes(q) && !cambios.some(e=>norm(e.value+' '+e.author).includes(q))) continue;
    if (last!==r.capitulo) {
      last=r.capitulo;
      const asignada=activas.get(principal(last)+'.reparto');
      html+='<h2>'+esc(titles[last])+'</h2>'+(asignada?'<div class="responsable">En revisión · '+esc(asignada.value)+'</div>':'');
    }
    html+=card(r); n++;
  }
  $('main').innerHTML=html||'<p class="empty">'+(vista==='cambios'&&!activas.size?'Cuando guarden una propuesta, aparecerá aquí.':'No hay coincidencias. Prueba otra frase o quita un filtro.')+'</p>';
  $('count').textContent=n+' fichas · '+(c==='99'?'Anexo de pruebas':vista==='cambios'?'Con propuestas':'Incluye las variantes de cada decisión');
}
function quitarAncla(){ if (location.hash) history.replaceState(null,'',location.href.split('#')[0]); }
function changed() { quitarAncla(); render(); window.scrollTo(0,0); }
function limpiar() {for (const id of ['q','actor','kind','chapter']) $(id).value='';}
function filtrar(id){limpiar();$('chapter').value=id;vista='lectura';changed();}
function ir(num) {
  const anchor='f'+num;
  if (!fichas.has(num)) return;
  if (vista!=='lectura'||!$(anchor)) {
    limpiar();vista='lectura';
    if (fichas.get(num).capitulo===99) $('chapter').value='99';
    render();
  }
  if (location.hash!=='#'+anchor) history.pushState(null,'','#'+anchor);
  $(anchor).scrollIntoView();
}
function irEnDirecto(pos) {
  if (document.querySelector('dialog[open]')) return;
  let objetivo;
  if (pos.vista==='resumen') {
    if (vista!=='resumen') {vista='resumen';quitarAncla();render();}
    objetivo=$('panorama').querySelector('[data-grupo="cap-'+pos.cap+'"]');
    if (objetivo) objetivo.open=true;
  } else {
    const id='f'+pos.num;
    if (vista==='resumen'||!$(id)) {
      limpiar();
      vista='lectura';
      if (pos.cap===99) $('chapter').value='99';
      render();
    }
    const ficha=$(id);
    objetivo=(pos.key && ficha?.querySelector('[data-editar="'+pos.key+'"]')?.closest('.campo'))||ficha;
    if (ficha && location.hash!=='#'+id) history.replaceState(null,'','#'+id);
  }
  if (!objetivo) return;
  const nav=document.querySelector('nav');
  const margen=getComputedStyle(nav).position==='sticky'?nav.getBoundingClientRect().height:0;
  const rect=objetivo.getBoundingClientRect();
  const centro=rect.top+rect.height*(pos.puntero?pos.y:.5);
  const destino=pos.vista==='resumen'||rect.height>innerHeight-margen?
    rect.top-margen-12:centro-(innerHeight+margen)/2;
  window.scrollBy({top:destino,behavior:'instant'});
}
function goToCard(){ if (/^#f\d{3}$/.test(location.hash)) ir(location.hash.slice(2)); }
$('filters').oninput=changed;
$('filters').onreset=()=>setTimeout(changed,0);
$('filters').onsubmit=e=>e.preventDefault();
$('main').onclick=e=>{
  const b=e.target.closest('button');
  if (b?.dataset.editar) editar(b.dataset.editar);
  if (b?.dataset.estado) revisar(b.dataset.estado);
};
for (const v of ['lectura','resumen','cambios']) $(v).onclick=()=>{
  if(v==='cambios') limpiar();
  vista=v;changed();
};
$('nombre').onclick=()=>pedirNombre(true);
$('invitar').onclick=()=>Compartir.abrir({invitar:canal.invitar});
$('imprimir').onclick=()=>window.print();
window.addEventListener('hashchange',goToCard);
function paquete() {return Revision.paquete(data,propuestas(),version);}
$('exportar').onclick=()=>{
  const n=propuestas().length;
  $('total').textContent=(n===1?'Una corrección':n+' correcciones')+' de todos los capítulos. El archivo incluye el original, las propuestas, las notas y los nombres de quienes editaron.';
  $('descarga').disabled=$('legible').disabled=!n;
  $('archivo').showModal();
};
$('cerrar').onclick=()=>$('archivo').close();
function descargar(md) {
  const p=paquete(), texto=md?Revision.markdown(p):JSON.stringify(p,null,2);
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([texto],{type:md?'text/markdown;charset=utf-8':'application/json'}));
  a.download='El-bosque-correcciones-'+new Date().toISOString().slice(0,10)+(md?'.md':'.json');
  a.click(); setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
$('descarga').onclick=()=>descargar(false);
$('legible').onclick=()=>descargar(true);
$('importar').onclick=()=>$('cargar').click();
$('cargar').onchange=async e=>{
  const file=e.target.files[0]; e.target.value='';
  if (!file) return;
  $('archivo').close();
  try {
    const cambios=Revision.leer(JSON.parse(await file.text()),data,version);
    if (!await pedirNombre()) return;
    const lote=[], conflictos=[];
    for (const c of cambios) {
      const actual=activas.get(c.key);
      if (actual && actual.value!==c.value) conflictos.push(c.key);
      else if (!actual && c.value!==original(c.key)) lote.push(edit(c.key,c.value));
    }
    const omitidos=conflictos.length===1?'Se omite 1 campo':'Se omiten '+conflictos.length+' campos';
    const mensaje=conflictos.length?omitidos+' con otra propuesta. '+conflictos.slice(0,10).join(', '):'';
    if (!lote.length) return window.alert('No se encontraron cambios nuevos que se puedan añadir. '+mensaje);
    if (!window.confirm('Se incorporarán '+lote.length+' cambios con tu nombre, '+autor+'. '+mensaje+' ¿Continuar?')) return;
    await guardar(lote);
    aviso('Incorporados '+lote.length+' cambios.');
  } catch(err){aviso(err.message);}
};
perfil(); render(); goToCard();
canal.iniciar();
setInterval(presencia,15000);
document.addEventListener('visibilitychange',presencia);
window.addEventListener('pagehide',e=>{
  if (e.persisted) return;
  // En una recarga, permitir recuperar el borrador sin esperar a que caduque la reserva.
  vivo?.cerrar();
  if (canal.enRed && sincronizado && (autor||lector)) fetch('/api/sala',{
    method:'POST', credentials:'same-origin', keepalive:true,
    headers:{'Content-Type':'application/json','X-Revision':'1'},
    body:JSON.stringify({op:'salir',session:canal.session,version})
  }).catch(()=>{});
  canal.cerrar();
});
