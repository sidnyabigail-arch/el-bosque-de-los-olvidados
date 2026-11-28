using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEngine;
using Object=UnityEngine.Object;

namespace ElBosque.EditorTools
{
    // Las rutas del plano validan escaleras y apoyo. Esta segunda prueba de la escena final busca, en el
    // espacio físico de la escena, caminos laterales para saltarse una compuerta cerrada.
    public static class CumbresAccesosCheck
    {
        const float Rejilla=.22f;
        sealed class Celda
        {
            public int ix,iz,puerta;
            public Vector3 pos;
            public readonly List<(Celda vecino,int mascara)> vecinos=new List<(Celda,int)>(4);
        }
        static readonly string[] Hojas={"rastrillo","cadenas","discos","atajo","torre","gruta"};

        // La rejilla avisa de huecos bajo un rayo; la cápsula real del gato puede apoyar
        // parte del pie en una junta o detenerse en una barandilla oblicua. Caminar hacia
        // cada candidato contrasta ambas mediciones utilizando las dimensiones de la escena.
        static bool CaidaConControlador(CharacterController sonda,Vector3 pie,Vector3 afuera,float rapidez,float gravedad)
        {
            try
            {
                sonda.enabled=false;sonda.transform.position=pie+Vector3.up*.022f;
                sonda.enabled=true;Physics.SyncTransforms();
                for(int i=0;i<4;i++)sonda.Move(Vector3.down*.014f);
                const float dt=1f/60f;float vertical=-2f;
                int avance=Mathf.CeilToInt(1.0f/(rapidez*dt));
                for(int i=0;i<avance+44;i++)
                {
                    if(sonda.isGrounded && vertical<0)vertical=-2f;
                    vertical+=gravedad*dt;
                    sonda.Move(((i<avance?afuera*rapidez:Vector3.zero)+Vector3.up*vertical)*dt);
                    if(sonda.transform.position.y<pie.y-.68f)return true;
                }
                return false;
            }
            finally{sonda.enabled=false;Physics.SyncTransforms();}
        }
        public static void Revisar(CumbresPlano plano,CharacterController gato,Transform mundo,StringBuilder informe,List<string> errores,Action<bool> posarHojas)
        {
            var comp=new Dictionary<string,Collider[]>();
            foreach(var mb in mundo.GetComponentsInChildren<MonoBehaviour>(true))
            {
                if(!mb || mb.GetType().FullName!="ElBosque.Regiones.Cumbres.CumbresBarrera")continue;
                var id=(string)mb.GetType().GetProperty("Id").GetValue(mb);
                comp[id]=((IEnumerable<Collider>)mb.GetType().GetProperty("Obstaculos").GetValue(mb)).Where(c=>c).Distinct().ToArray();
            }
            foreach(string id in Hojas)if(!comp.ContainsKey(id)||comp[id].Length==0)
            {errores.Add("No se puede auditar la progresión, falta la hoja "+id);return;}
            var indices=new Dictionary<Collider,int>();
            var originales=new Dictionary<Collider,bool>();
            for(int i=0;i<Hojas.Length;i++)
                foreach(var col in comp[Hojas[i]]) {indices[col]=1<<i;originales[col]=col.enabled;}
            var nodos=new List<Celda>();
            try
            {
                foreach(var col in originales.Keys)col.enabled=false;
                Physics.SyncTransforms();
                var pisos=plano.terrazas.SelectMany(t=>t.puntos).Concat(plano.rutas.SelectMany(r=>r.puntos)).Select(p=>p.mundo).ToArray();
                float xmin=pisos.Min(v=>v.x)-1.8f,zmin=pisos.Min(v=>v.z)-1.8f;
                int nx=Mathf.CeilToInt((pisos.Max(v=>v.x)+1.8f-xmin)/Rejilla);
                int nz=Mathf.CeilToInt((pisos.Max(v=>v.z)+1.8f-zmin)/Rejilla);
                var columnas=new List<Celda>[nx,nz];var hits=new RaycastHit[48];
                var radio=gato.radius;var altura=gato.height;var paso=gato.stepOffset;
                Vector3 Base(Vector3 q)=>q+Vector3.up*(radio+paso+.018f);
                Vector3 Tope(Vector3 q)=>q+Vector3.up*(altura-radio);
                for(int iz=0;iz<nz;iz++)for(int ix=0;ix<nx;ix++)
                {
                    var arriba=new Vector3(xmin+ix*Rejilla,8,zmin+iz*Rejilla);
                    int n=Physics.RaycastNonAlloc(arriba,Vector3.down,hits,9.5f,~0,QueryTriggerInteraction.Ignore);
                    for(int i=0;i<n;i++)
                    {
                        var h=hits[i];if(h.normal.y < Mathf.Cos(gato.slopeLimit*Mathf.Deg2Rad))continue;
                        var p=h.point;
                        if(Physics.CheckCapsule(Base(p),Tope(p),radio,~0,QueryTriggerInteraction.Ignore))continue;
                        var col=columnas[ix,iz]??(columnas[ix,iz]=new List<Celda>(1));
                        if(col.Any(other=>Mathf.Abs(other.pos.y-p.y)<.055f))continue;
                        var celda=new Celda{ix=ix,iz=iz,pos=p};col.Add(celda);nodos.Add(celda);
                    }
                }
                if(nodos.Count==0){errores.Add("La rejilla física no encontró suelos en Cumbres.");return;}
                foreach(var nodo in nodos)
                {
                    foreach(var dir in new[]{Vector2Int.right,Vector2Int.up})
                    {
                        int x=nodo.ix+dir.x,z=nodo.iz+dir.y;
                        if(x>=nx||z>=nz||columnas[x,z]==null)continue;
                        foreach(var sig in columnas[x,z])
                        {
                            if(Mathf.Abs(sig.pos.y-nodo.pos.y)>paso+Rejilla*.8f)continue;
                            Vector3 delta=sig.pos-nodo.pos;
                            if(Physics.CapsuleCast(Base(nodo.pos),Tope(nodo.pos),radio,delta.normalized,delta.magnitude,~0,QueryTriggerInteraction.Ignore))continue;
                            nodo.vecinos.Add((sig,0));sig.vecinos.Add((nodo,0));
                        }
                    }
                }
                // Restablece todas las hojas en la posición inicial de la escena guardada. Clasifica las celdas
                // y los enlaces que intercepta cada hoja para probar seis combinaciones sin guardar ni entrar en Play.
                foreach(var par in originales)par.Key.enabled=par.Value;
                Physics.SyncTransforms();
                for(int pose=0;pose<2;pose++)
                {
                    posarHojas(pose==1);
                    int desplazamiento=6*pose;
                    var bordes=new Dictionary<Collider,Bounds>();
                    foreach(var item in originales)
                    {
                        if(!item.Value){errores.Add("La barrera inicial ya estaba desactivada: "+item.Key.name);continue;}
                        var volumen=item.Key.bounds;volumen.Expand(new Vector3(.97f,1.8f,.97f));bordes[item.Key]=volumen;
                    }
                    var colliders=new Collider[64];
                    foreach(var n in nodos)
                    {
                        if(!bordes.Values.Any(b=>b.Contains(n.pos+Vector3.up*.39f)))continue;
                        int cuenta=Physics.OverlapCapsuleNonAlloc(Base(n.pos),Tope(n.pos),radio,colliders,~0,QueryTriggerInteraction.Ignore);
                        for(int i=0;i<cuenta;i++)if(indices.TryGetValue(colliders[i],out int m))n.puerta|=m<<desplazamiento;
                        for(int k=0;k<n.vecinos.Count;k++)
                        {
                            var sig=n.vecinos[k].vecino;var delta=sig.pos-n.pos;
                            int m=n.vecinos[k].mascara|n.puerta|sig.puerta;
                            int encontrados=Physics.CapsuleCastNonAlloc(Base(n.pos),Tope(n.pos),radio,delta.normalized,hits,delta.magnitude,~0,QueryTriggerInteraction.Ignore);
                            for(int i=0;i<encontrados;i++)if(indices.TryGetValue(hits[i].collider,out int en))m|=en<<desplazamiento;
                            n.vecinos[k]=(sig,m);
                        }
                    }
                }
                posarHojas(false);
                var posiciones=plano.estaciones.ToDictionary(e=>e.id,e=>e.mundo);
                // Los centros de las hojas son estaciones para mirar/usar el mecanismo: el gato no necesita
                // pisar una hoja cerrada. Los puntos de progresión sí quedan a ambos lados de la barrera.
                var inicio=nodos.Where(n=>Mathf.Abs(n.pos.y-posiciones["inicio"].y)<.26f)
                    .OrderBy(n=>(n.pos-posiciones["inicio"]).sqrMagnitude).First();
                Dictionary<Celda,Celda> historial=null;
                HashSet<Celda> Alcanzables(int cerradas)
                {
                    var salida=new HashSet<Celda>();var cola=new Queue<Celda>();
                    historial=new Dictionary<Celda,Celda>();
                    cola.Enqueue(inicio);salida.Add(inicio);
                    while(cola.Count>0)
                    {
                        var n=cola.Dequeue();
                        foreach(var e in n.vecinos)
                        {
                            if(((e.mascara|e.vecino.puerta)&cerradas)!=0 || !salida.Add(e.vecino))continue;
                            historial[e.vecino]=n;cola.Enqueue(e.vecino);
                        }
                    }
                    return salida;
                }
                bool AlLado(HashSet<Celda> visitas,string id)
                {
                    var meta=posiciones[id];
                    return visitas.Any(n=>Mathf.Abs(n.pos.y-meta.y)<.31f && (new Vector2(n.pos.x-meta.x,n.pos.z-meta.z)).sqrMagnitude<.43f*.43f);
                }
                string[] etapas={"al llegar","primera campana","segunda campana","tercera campana","atajo abierto","oficio reconocido"};
                int[] abiertos={0,1,3,7,15,31};
                // El rastrillo limita el atril medio; las cadenas el alto; los discos dan paso a la torre.
                // Nunca se abre la gruta. La apertura del atajo se comprueba enseguida directamente sobre las hojas.
                string[] hitos={"atril1","usar_anilla","atril2","atril3","otro_lado_puente_alto","palanca","usar_discos_oficio"};
                int[] primerEstado={0,1,1,2,3,3,3};
                int fisicas=0,total=0;
                for(int i=0;i<etapas.Length;i++)
                {
                    var visitas=Alcanzables((63 & ~abiertos[i]) | (abiertos[i]<<6));
                    var visibles=new List<string>();
                    for(int j=0;j<hitos.Length;j++)
                    {
                        bool llega=AlLado(visitas,hitos[j]);total++;
                        if(llega)visibles.Add(hitos[j]);
                        if(llega==(i>=primerEstado[j]))fisicas++;
                        else errores.Add(etapas[i]+": "+hitos[j]+(llega?" se alcanza antes de abrir su paso":" no se alcanza después de abrirlo"));
                    }
                    if(i==0 || i==1 || i==2)
                    {
                        string metaId=i==0?"atril2":"otro_lado_puente_alto";
                        var meta=posiciones[metaId];
                        var n=visitas.OrderBy(c=>(c.pos-meta).sqrMagnitude).First();
                        if((n.pos-meta).sqrMagnitude<.45f*.45f)
                        {
                            var camino=new List<Vector3>();var actual=n;
                            do {camino.Add(actual.pos);} while(historial.TryGetValue(actual,out actual));
                            camino.Reverse();
                            informe.AppendLine("Traza del rodeo "+etapas[i]+" a "+metaId+": "+string.Join(" ",camino.Where((c,k)=>k%7==0 || k==camino.Count-1).Select(c=>c.ToString("F1"))));
                        }
                    }
                    informe.AppendLine($"{etapas[i]}: {visitas.Count} celdas conectadas, accesos {string.Join(", ",visibles)}.");
                    if(i==etapas.Length-1)
                    {
                        posarHojas(true);
                        var motor=UnityEngine.Object.FindAnyObjectByType<ElBosque.Player.CatMotor>();
                        if(!motor)throw new InvalidOperationException("Falta el CatMotor de Cumbres.");
                        var datos=new UnityEditor.SerializedObject(motor);
                        float velocidad=datos.FindProperty("walkSpeed").floatValue,gravedad=datos.FindProperty("gravity").floatValue;
                        int sospechas=0;
                        var fugas=new List<Vector3>();
                        var desglose=new List<string>();
                        var cardinales=new[]{Vector2Int.up,Vector2Int.left,Vector2Int.right,Vector2Int.down};
                        foreach(var n in visitas)
                        {
                            foreach(var d in cardinales)
                            {
                                bool Continua(int pasoCelda)
                                {
                                    int x=n.ix+pasoCelda*d.x,z=n.iz+pasoCelda*d.y;
                                    return x>=0&&z>=0&&x<nx&&z<nz&&columnas[x,z]!=null &&
                                        columnas[x,z].Any(v=>visitas.Contains(v)&&Mathf.Abs(v.pos.y-n.pos.y)<.52f);
                                }
                                if(Continua(1)||Continua(2))continue;
                                var dir=new Vector3(d.x,0,d.y);
                                if(Physics.CapsuleCast(Base(n.pos),Tope(n.pos),radio,dir,Rejilla*2.35f,~0,QueryTriggerInteraction.Ignore))continue;
                                var destino=n.pos+dir*Rejilla*2.12f;
                                if(Physics.Raycast(destino+Vector3.up*.15f,Vector3.down,out var piso,1.05f,~0,QueryTriggerInteraction.Ignore)
                                    && piso.normal.y>.64f)continue;
                                sospechas++;
                                if(!CaidaConControlador(gato,n.pos,dir,velocidad,gravedad))continue;
                                fugas.Add(n.pos);
                                var s=Physics.RaycastAll(n.pos+Vector3.up*.07f,Vector3.down,.18f,~0,QueryTriggerInteraction.Ignore)
                                    .Where(h=>h.normal.y>.60f).OrderBy(h=>Mathf.Abs(h.point.y-n.pos.y)).FirstOrDefault();
                                desglose.Add(n.pos.ToString("F2")+"/"+d.x+","+d.y+"/"+(s.collider?s.collider.name:"sin superficie"));
                                break;
                            }
                        }
                        informe.AppendLine($"Candidatos de borde por rayos de soporte: {sospechas}. Caídas reproducidas con CharacterController: {fugas.Count}.");
                        informe.AppendLine($"Celdas físicamente conectadas con salida al vacío: {fugas.Count}.");
                        if(fugas.Count>0)
                        {
                            informe.AppendLine("Bordes en recorridos físicos: "+string.Join("; ",desglose));
                            var grupos=new List<Vector3>();
                            foreach(var v in fugas)if(grupos.All(g=>(g-v).sqrMagnitude>1.1f*1.1f))grupos.Add(v);
                            errores.Add("Caídas sin protección: "+string.Join(", ",grupos.Take(14).Select(v=>v.ToString("F2"))));
                        }
                    }
                }
                informe.AppendLine($"Progresión en suelo real y cierres físicos: {fisicas}/{total} estados de acceso.");
            }
            finally{posarHojas(false);foreach(var it in originales)if(it.Key)it.Key.enabled=it.Value;Physics.SyncTransforms();}
        }
    }
}
