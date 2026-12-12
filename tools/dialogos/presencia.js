// La vista en directo usa únicamente la lista de sesiones autorizadas de la sala.
// Las posiciones y el texto provisional nunca entran al historial de revisiones.
(() => {
  'use strict';
  function crear({session,version,ir,fichas,original,principal}) {
    let presentes=[], generacion, conectado=false;
    let pos=null, editor=null, borrador=null, ultimoEnvio=0, temporizador, inactivo;
    let habilitado=true, cerrado=false;
    const detalles=new Map(), marca=new Map();
    const cursores=Cursores.crear({mover:p=>{pos=p;if (!editor) programar();}});
    const barra=Compania.crear({ir});
    const directo=Directo.crear({session,version,recibir,estado:si=>{
      conectado=si;
      if (!si) limpiar();
      mostrar();
      if (si) publicar(true);
    }});
    function limpiar() {
      for (const id of detalles.keys()) cursores.ocultar(id);
      detalles.clear();
      marca.clear();
    }
    function mostrar() {
      if (cerrado) return;
      const ahora=Date.now();
      const otros=presentes.filter(p=>p.session!==session && p.until>ahora);
      for (const id of detalles.keys()) {
        if (!otros.some(p=>p.session===id) || ahora-marca.get(id)>22000) {
          detalles.delete(id);
          marca.delete(id);
          cursores.ocultar(id);
        }
      }
      barra.actualizar(otros.map(u=>({...u,...detalles.get(u.session)})),conectado);
    }
    // No ejecutar selectores ni navegar con valores sin comprobar que vengan de otros navegadores.
    function campoValido(key,num) {
      if (typeof key!=='string' || key.length>40 || !key.startsWith(num+'.')) return false;
      try {original(key);return true;} catch {return false;}
    }
    function validarPos(p) {
      if (!p || !['lectura','cambios','resumen'].includes(p.vista)) return null;
      const resumen=p.vista==='resumen';
      if (resumen ? !Number.isInteger(p.cap)||p.cap<0||p.cap>14 : !fichas.has(p.num)) return null;
      const num=resumen?principal(p.cap):p.num;
      const cap=fichas.get(num).capitulo;
      const key=campoValido(p.key,num)?p.key:null;
      const fraccion=n=>Number.isFinite(n)?Math.min(1,Math.max(0,n)):.5;
      return {vista:p.vista,num,cap,key,x:fraccion(p.x),y:fraccion(p.y),puntero:p.puntero===true};
    }
    function recibir(p) {
      if (cerrado || !habilitado || !conectado || document.hidden) return;
      const u=presentes.find(x=>x.session===p.session && x.until>Date.now());
      if (!u || p.session===session) return;
      const lugar=validarPos(p.pos);
      const key=lugar && campoValido(p.editando,lugar.num)?p.editando:null;
      const texto=key && typeof p.borrador==='string' && p.borrador.length<=16000?p.borrador:null;
      detalles.set(p.session,{pos:lugar,editando:key,borrador:texto});
      marca.set(p.session,Date.now());
      if (lugar) cursores.dibujar(p.session,u.author,lugar);
      else cursores.ocultar(p.session);
      mostrar();
      if (p.saludo) programar();
    }
    function publicar(saludo=false) {
      clearTimeout(temporizador);
      temporizador=null;
      if (cerrado || !conectado || !habilitado) return;
      const visible=!document.hidden;
      let lugar=visible?pos:null;
      if (visible && editor) {
        const num=editor.slice(0,3), cap=fichas.get(num).capitulo;
        lugar={num,cap,key:editor,vista:editor.endsWith('.resumen')?'resumen':'lectura',x:.5,y:.5,puntero:false};
      }
      if (!saludo && !presentes.some(p=>p.session!==session && p.until>Date.now())) return;
      ultimoEnvio=performance.now();
      directo.enviar({saludo,pos:lugar,editando:visible?editor:null,borrador:visible?borrador:null});
    }
    function programar() {
      if (!conectado || !habilitado || document.hidden || temporizador || cerrado) return;
      temporizador=setTimeout(publicar,Math.max(0,180-(performance.now()-ultimoEnvio)));
    }
    function actualizar(r) {
      const anterior=presentes;
      presentes=r.usuarios;
      const renovar=generacion && generacion!==r.generacion;
      generacion=r.generacion;
      if (renovar) {
        limpiar();
        directo.renovar();
      } else if (habilitado && !document.hidden) directo.iniciar();
      mostrar();
      if (presentes.some(u=>u.session!==session && !anterior.some(a=>a.session===u.session))) publicar(true);
    }
    function estado(permitido) {
      if (permitido===habilitado || cerrado) return;
      habilitado=permitido;
      if (!habilitado) {directo.cerrar();limpiar();mostrar();}
      else if (!document.hidden) directo.iniciar();
    }
    function visibilidad() {
      clearTimeout(inactivo);
      if (document.hidden) {
        publicar();
        limpiar(); mostrar();
        inactivo=setTimeout(()=>directo.cerrar(),10000);
      } else if (habilitado) {
        directo.iniciar();
        pos=cursores.medir();
        publicar(true);
      }
    }
    document.addEventListener('visibilitychange',visibilidad);
    const pulso=setInterval(()=>{
      if (document.hidden) return;
      mostrar();
      programar();
    },7500);
    function edicion(key,valor=null) {
      editor=key;
      borrador=key && typeof valor==='string' && valor.length<=16000?valor:null;
      if (!key) pos=cursores.medir();
      programar();
    }
    function cerrar() {
      cerrado=true;
      clearInterval(pulso);
      clearTimeout(temporizador);
      clearTimeout(inactivo);
      document.removeEventListener('visibilitychange',visibilidad);
      directo.cerrar();cursores.cerrar();barra.cerrar();
    }
    return {actualizar,estado,edicion,cerrar};
  }
  globalThis.Presencia=Object.freeze({crear});
})();
