using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Los polígonos delimitan manchas visibles en la pintura. Cada apoyo se obtiene de un rayo a la
        // ladera real; todos los árboles y peñascos resultantes son modelos cerrados en su propio objeto.
        static void CuVegetacionDeCornisa(Transform raiz,CumbresPlano plano,Dictionary<string,CuModelo> modelos)
        {
            var bosque=Group("Pinar y floración de altura",raiz);
            var rocas=Group("Estratos aflorantes del desfiladero",raiz);
            var laderas=raiz.parent.GetComponentsInChildren<MeshFilter>().Where(f=>f.name.StartsWith("Cumbres_Risco_Ladera_")).ToArray();
            var superficies=new List<MeshCollider>();
            foreach(var f in laderas) {
                var apoyo=f.gameObject.AddComponent<MeshCollider>();apoyo.sharedMesh=f.sharedMesh;superficies.Add(apoyo);
            }
            Physics.SyncTransforms();
            var arboles=raiz.GetComponentsInChildren<CapsuleCollider>().Select(c=>c.transform.position).ToList();
            var piedras=new List<Vector3>();
            // Observadores y anchuras de copa reales. Se protege toda la banda de agua y la
            // entrada de los arcos desde los dos tableros, el ramal bajo y la vista de la pintura.
            var visuales=new List<Ray>();
            var distancias=new List<float>();
            void AbrirVista(Vector3 ojo,Vector3 blanco)
            {
                var curso=blanco-ojo;
                if(curso.sqrMagnitude<.16f)return;
                visuales.Add(new Ray(ojo,curso.normalized));distancias.Add(curso.magnitude);
            }
            foreach(var q in plano.cauce)
            {
                foreach(float lado in new[]{-.47f,0,.47f})
                    AbrirVista(plano.camara.posicion,q.mundo+Vector3.right*(q.ancho*lado));
                foreach(var id in new[]{"r10","r12","r14"})
                {
                    foreach(var sitio in plano.rutas.Single(x=>x.id==id).puntos)
                    {
                        var ojo=sitio.mundo+Vector3.up*.78f;
                        if(Mathf.Abs(ojo.z-q.mundo.z)>13 || Mathf.Abs(ojo.x-q.mundo.x)>17)continue;
                        AbrirVista(ojo,q.mundo);
                    }
                }
            }
            foreach(var z in plano.estaciones.Where(e=>e.id=="inicio"||e.id=="exterior"||e.id=="puerta_de_nara"))
                AbrirVista(plano.camara.posicion,z.mundo+Vector3.up*.8f);
            var portal=plano.colocaciones.Single(c=>c.pieza=="Porton_De_Raices");
            for(int pano=-1;pano<=1;pano++)foreach(float y in new[]{.55f,1.45f,2.65f,3.8f})
                AbrirVista(plano.camara.posicion,portal.mundo+new Vector3(pano*1.85f,y,-.5f));
            bool TapaLaEntradaOElAgua(Vector3 pie,Bounds local)
            {
                var radio=Mathf.Max(local.size.x,local.size.z)*.5f;
                foreach(float fraccion in new[]{.31f,.57f,.8f})
                {
                    float ancho=radio*(1.18f-fraccion);
                    var volumen=new Bounds(pie+Vector3.up*(local.size.y*fraccion),
                        new Vector3(ancho*2,local.size.y*.25f,ancho*2));
                    for(int i=0;i<visuales.Count;i++)
                        if(volumen.IntersectRay(visuales[i],out var ent)&&ent<distancias[i]-.15f)return true;
                }
                return false;
            }
            var rnd=new System.Random(7219);
            float Valor(float a,float b)=>(float)(a+(b-a)*rnd.NextDouble());
            bool EnCamino(Vector3 p,float margen)
            {
                foreach(var t in plano.terrazas) if(CuEnPatio(p,t.puntos) && p.y>t.cota-2.5f) return true;
                foreach(var r in plano.rutas)
                    for(int i=1;i<r.puntos.Length;i++) {
                        var a=r.puntos[i-1].mundo;var b=r.puntos[i].mundo;
                        if(CuEje(p,a,b,out float t)<r.ancho*.5f+margen && p.y>Mathf.Lerp(a.y,b.y,t)-2.8f) return true;
                    }
                return false;
            }
            bool Dentro(Vector2 p,Vector2[] vs)
            {
                bool dentro=false;
                for(int i=0,j=vs.Length-1;i<vs.Length;j=i++) {
                    var a=vs[i];var b=vs[j];
                    if((a.y>p.y)!=(b.y>p.y) && p.x<(b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x) dentro=!dentro;
                }
                return dentro;
            }
            bool Suelo(float px,float py,out Vector3 pos)
            {
                var c=plano.camara; var ray=new Ray(c.posicion,new Vector3((px-c.ancho*.5f)/c.f,(c.horizonte-py)/c.f,1).normalized);
                pos=Vector3.zero;float limite=235;bool hay=false;
                foreach(var col in superficies) {
                    if(!col.bounds.IntersectRay(ray) || !col.Raycast(ray,out var golpe,limite)) continue;
                    limite=golpe.distance; pos=golpe.point; hay=true;
                }
                return hay;
            }
            try {
                // Antes de poblar los claros, asentar las coníferas inventariadas en la cara superior
                // que ocupa su mismo píxel. Las de terrazas ya descansan sobre su losa medida.
                foreach(var s in plano.colocaciones.Where(s=>s.pieza.StartsWith("Pino_") || s.pieza=="Arbol_Dorado")) {
                    if(plano.terrazas.Any(t=>CuEnPatio(s.mundo,t.puntos)&&Mathf.Abs(s.mundo.y-t.cota)<.15f)) continue;
                    bool medido=Suelo(s.pintura.x,s.pintura.y,out var pie);
                    if(!medido || EnCamino(pie,.36f)) pie=new Vector3(s.mundo.x,CuSueloNatural(s.mundo,plano),s.mundo.z);
                    var arbol=raiz.Find(s.sector+"/"+s.id);
                    if(arbol)
                    {
                        arboles.Remove(arbol.position);
                        if(TapaLaEntradaOElAgua(pie,modelos[s.pieza].mesh.bounds))
                        {
                            // Replantar el ejemplar en la misma ladera, buscando una ventana entre
                            // las ramas del pinar. El tronco sigue teniendo el tamaño de su modelo.
                            var primerPie=pie;
                            float orilla=primerPie.x<9f?-1f:1f;
                            for(int fila=0;fila<6;fila++)
                            {
                                var candidato=primerPie+new Vector3(orilla*(2.6f+fila*1.5f),0,(fila%3-1)*1.3f);
                                candidato.y=CuSueloNatural(candidato,plano);
                                if(EnCamino(candidato,1.1f)||TapaLaEntradaOElAgua(candidato,modelos[s.pieza].mesh.bounds))continue;
                                pie=candidato;break;
                            }
                        }
                        arbol.position=pie-Vector3.up*.065f;arboles.Add(arbol.position);
                    }
                }
                // Fractura de granito junto al campanario bajo, medida en la v3 y verificada
                // desde el camino. El pinar natural crece a ambos lados de la roca expuesta.
                var ejeDelAfloramiento=new[] {new Vector3(-8.46f,0,-1.28f),new Vector3(-8.37f,0,-4.67f),
                    new Vector3(-8.82f,0,-7.06f),new Vector3(-6.59f,0,-10.81f)};
                bool SobreElAfloramiento(Vector3 pie)
                {
                    for(int i=1;i<ejeDelAfloramiento.Length;i++)
                        if(CuEje(pie,ejeDelAfloramiento[i-1],ejeDelAfloramiento[i],out _) < .72f)return true;
                    return false;
                }
                int sec=0;
                void Mancha(string especie,int n,float separacion,float libre,params int[] coords)
                {
                    // Cada mancha conserva su distribución al retocar otra familia de árboles.
                    int semilla=coords.Aggregate(7219,(h,v)=>unchecked(h*31+v));
                    foreach(char l in especie)semilla=unchecked(semilla*31+l);
                    rnd=new System.Random(semilla);
                    var pol=new Vector2[coords.Length/2];
                    for(int i=0;i<pol.Length;i++) pol[i]=new Vector2(coords[i*2],coords[i*2+1]);
                    float iz=pol.Min(p=>p.x),de=pol.Max(p=>p.x),arr=pol.Min(p=>p.y),ab=pol.Max(p=>p.y);
                    bool grande=especie.StartsWith("Pino")||especie=="Arbol_Dorado";
                    bool mineral=especie=="Aguja_De_Esquisto"||especie=="Laja_De_Cornisa"||especie=="Cornisa_De_Granito"||especie=="Bloque_Rodado";
                    for(int i=0,logradas=0;i<n*14&&logradas<n;i++) {
                        var pixel=new Vector2(Valor(iz,de),Valor(arr,ab));
                        if(!Dentro(pixel,pol)||!Suelo(pixel.x,pixel.y,out var p)||EnCamino(p,libre)) continue;
                        bool agua=false;
                        for(int m=1;m<plano.cauce.Length;m++) {
                            var a=plano.cauce[m-1];var b=plano.cauce[m];
                            if(CuEje(p,a.mundo,b.mundo,out float t)<.35f+Mathf.Lerp(a.ancho,b.ancho,t)*.48f && p.y<Mathf.Lerp(a.mundo.y,b.mundo.y,t)+.4f) {agua=true;break;}
                        }
                        if(agua || (grande && TapaLaEntradaOElAgua(p,modelos[especie].mesh.bounds))) continue;
                        var vecinos=grande?arboles:piedras;
                        if((mineral||grande) && vecinos.Any(q=>CumbresHorizontal(q-p).sqrMagnitude<separacion*separacion)) continue;
                        if(mineral||grande) vecinos.Add(p);
                        p.y-=mineral?(especie=="Aguja_De_Esquisto"?.93f:especie=="Cornisa_De_Granito"?.72f:especie=="Bloque_Rodado"?.24f:.37f):.035f;
                        string nombre=especie+" "+(++sec).ToString("000");
                        float giro=especie=="Pino_Abanderado"?Valor(-22,24):Valor(0,360);
                        logradas++;
                        // Reservar el espacio y consumir el giro también en el claro conserva
                        // la separación entre copas y el emplazamiento de los vecinos.
                        if(especie.StartsWith("Pino_") && SobreElAfloramiento(p))continue;
                        var go=modelos[especie].Colocar(mineral?rocas:bosque,nombre,p,giro);
                        if(grande) CuColision(go,especie);
                    }
                }
                Mancha("Pino_De_Risco",12,3.7f,1.35f,-55,45,375,10,358,174,239,286,139,460,-40,375);
                Mancha("Pino_De_Cauce",13,2.5f,1f,-30,320,267,293,298,466,375,529,228,634,76,572,-30,639);
                Mancha("Pino_De_Risco",11,3.0f,1.3f,-50,479,282,600,223,777,152,905,8,965,-55,825);
                Mancha("Pino_De_Cauce",16,2.25f,1.2f,-60,733,262,746,329,920,196,1035,-30,1060);
                Mancha("Pino_De_Risco",14,2.9f,1.2f,450,8,849,-20,902,88,729,103,602,58,494,140);
                Mancha("Pino_De_Cauce",15,2.45f,1.3f,856,28,1124,39,1123,247,1047,323,948,271);
                Mancha("Pino_De_Risco",14,3f,1.2f,1371,57,1596,57,1597,393,1488,405,1432,249);
                Mancha("Pino_De_Cauce",10,2.45f,1.22f,1406,501,1631,436,1627,1040,1278,1063,1378,900,1518,799);
                // El estrato del primer plano en la boca del río es bajo: aquí se ven ambas orillas.
                Mancha("Pino_Abanderado",7,3.1f,1.20f,-39,128,262,218,238,564,130,726,-40,741);
                Mancha("Pino_Abanderado",6,2.85f,1.12f,1432,205,1572,140,1601,880,1450,781);
                Mancha("Pino_Joven",11,1.70f,.83f,-23,357,308,377,284,651,184,888,31,1012,-34,883);
                Mancha("Pino_Joven",13,1.42f,.84f,986,842,1226,692,1559,545,1605,894,1362,990,1041,984);
                Mancha("Arbol_Dorado",10,1.65f,.85f,4,859,476,778,412,979,99,1050,-26,1019);
                Mancha("Arbol_Dorado",9,1.55f,.8f,1045,825,1505,665,1524,827,1243,1006,1091,954);
                Mancha("Arbol_Dorado",5,1.4f,.85f,416,341,751,299,790,453,466,484);
                int[][] cortes={
                    new[]{85,760,321,517,458,498,419,704,309,850,130,862},
                    new[]{381,909,481,767,685,701,853,779,767,897,652,955},
                    new[]{713,723,816,501,1034,519,1100,609,945,784,827,851},
                    new[]{852,552,1034,369,1167,325,1290,421,1113,609,1047,697},
                    new[]{484,392,569,141,764,62,841,30,912,122,791,324,667,439},
                    new[]{683,472,756,339,867,307,954,347,903,492,833,521},
                    new[]{1007,401,1200,320,1455,320,1530,437,1347,530,1175,490},
                    new[]{1107,762,1235,589,1433,542,1526,587,1458,729,1245,817},
                    new[]{-17,1040,110,921,339,921,429,1049},
                    new[]{564,1075,693,937,967,914,1092,1067}
                };
                foreach(var corte in cortes){
                    Mancha("Cornisa_De_Granito",6,2.42f,1.0f,corte);
                    Mancha("Bloque_Rodado",6,.85f,.55f,corte);
                    Mancha("Cesped_De_Altura",26,.25f,.22f,corte);
                    Mancha("Aulaga_Florida",6,.65f,.65f,corte);
                    Mancha("Aguja_De_Esquisto",8,1.6f,.65f,corte);
                    Mancha("Laja_De_Cornisa",17,1.1f,.58f,corte);
                    Mancha("Cojin_De_Flores",22,.2f,.18f,corte);
                    Mancha("Flores_De_Campanilla",13,.2f,.19f,corte);
                }
                int orla=0;
                foreach(var senda in plano.rutas.Where(r=>r.id=="r01"||r.id=="r14")) {
                    for(int i=1;i<senda.puntos.Length;i++) {
                        var a=senda.puntos[i-1].mundo;var b=senda.puntos[i].mundo;
                        int n=Mathf.CeilToInt(Vector3.Distance(a,b)/.44f);
                        for(int j=0;j<n;j++)foreach(int lado in new[]{-1,1})
                        {
                            // Matillas en grupos con huecos, escalonadas hasta la falda de la montaña.
                            var centro=Vector3.Lerp(a,b,(j+Valor(.15f,.84f))/n);
                            float densidad=CuRuido(centro.x*.42f,centro.z*.43f,19+lado);
                            if(densidad<.29f)continue;
                            int matas=densidad>.55f?3:1;
                            for(int k=0;k<matas;k++)
                            {
                                var pie=centro+CumbresDerecha(b-a)*(senda.ancho*.5f+Valor(.05f,.55f)+k*.43f)*lado;
                                var rayo=new Ray(pie+Vector3.up*2.5f,Vector3.down);
                                float d=5f;
                                foreach(var sup in superficies)
                                    if(sup.bounds.IntersectRay(rayo)&&sup.Raycast(rayo,out var golpe,d))d=golpe.distance;
                                if(d>=4.9f||d<1.1f)continue;
                                pie=rayo.GetPoint(d)-Vector3.up*.025f;
                                float especie=Valor(0,1);
                                string modelo=especie>.89f && k>0?"Aulaga_Florida":especie>.74f?"Cojin_De_Flores":
                                    especie>.57f?"Flores_De_Campanilla":"Cesped_De_Altura";
                                modelos[modelo].Colocar(bosque,"Orla de la senda "+(++orla),pie,Valor(0,360));
                            }
                        }
                    }
                }
                // Bordes del terreno que el gato realmente ve desde las plazas, incluso detrás
                // de los altares. La raíz se sienta sobre un triángulo real de la ladera.
                var repechos=Group("Tomillo y gencianas al pie de las terrazas",bosque);
                foreach(var patio in plano.terrazas)
                {
                    var borde=patio.puntos;
                    for(int i=0;i<borde.Length;i++)
                    {
                        var a=borde[i].mundo;var b=borde[(i+1)%borde.Length].mundo;
                        var afuera=CumbresDerecha(b-a);
                        if(CuEnPatio((a+b)*.5f+afuera*.1f,borde))afuera=-afuera;
                        int grupos=Mathf.CeilToInt(Vector3.Distance(a,b)/1.12f);
                        for(int j=0;j<grupos;j++)
                        {
                            var centro=Vector3.Lerp(a,b,(j+.44f)/grupos);
                            float mata=CuRuido(centro.x*.45f,centro.z*.43f,18);
                            if(mata<.31f)continue;
                            int cantidad=mata>.54f?4:2;
                            for(int k=0;k<cantidad;k++)
                            {
                                var p=centro+afuera*Valor(.34f,2.35f)+CumbresHorizontal(b-a).normalized*Valor(-.54f,.54f);
                                var rayo=new Ray(p+Vector3.up*.4f,Vector3.down);
                                float d=4.5f;
                                foreach(var sup in superficies)
                                    if(sup.bounds.IntersectRay(rayo)&&sup.Raycast(rayo,out var hit,d)&&hit.normal.y>.59f)d=hit.distance;
                                if(d>4.48f)continue;
                                p=rayo.GetPoint(d);if(EnCamino(p,.25f))continue;
                                float tinte=Valor(0,1);
                                string especie=tinte<.46f?"Cesped_De_Altura":tinte<.64f?"Flores_De_Campanilla":
                                    tinte<.80f?"Cojin_De_Flores":tinte<.94f?"Saxifraga_Blanca":"Aulaga_Florida";
                                modelos[especie].Colocar(repechos,especie+" "+(++orla),p-Vector3.up*.025f,Valor(0,360));
                            }
                        }
                    }
                }
                var ribera=Group("Piedras lavadas y saxífragas de los cinco saltos",raiz);
                var piedrasDePoza=new List<Vector3>();
                var floresDeGrieta=new List<Vector3>();
                var rocaDeAsiento=new List<MeshCollider>();
                MeshCollider ParaPlantacion(MeshFilter filtro)
                {
                    var col=filtro.gameObject.AddComponent<MeshCollider>();
                    col.sharedMesh=filtro.sharedMesh;rocaDeAsiento.Add(col);
                    return col;
                }
                bool OrillaEn(Vector3 muestra,IEnumerable<MeshCollider> caras,out RaycastHit pie)
                {
                    var rayo=new Ray(new Vector3(muestra.x,45f,muestra.z),Vector3.down);
                    float distancia=115f;pie=default;
                    foreach(var cara in caras)
                    {
                        if(!cara.bounds.IntersectRay(rayo)||!cara.Raycast(rayo,out var golpe,distancia)||golpe.normal.y<.16f)continue;
                        distancia=golpe.distance;pie=golpe;
                    }
                    return pie.collider!=null;
                }
                int florecidas=0;
                bool PlantarEnGrieta(Vector3 muestra,Vector3 eje,IEnumerable<MeshCollider> caras,string sitio)
                {
                    if(floresDeGrieta.Any(v=>CumbresHorizontal(v-muestra).sqrMagnitude<1.22f*1.22f))return false;
                    if(!OrillaEn(muestra,caras,out var baseFlor)||baseFlor.normal.y<.65f||EnCamino(baseFlor.point,.56f))return false;
                    var ejeSobreRoca=Vector3.ProjectOnPlane(eje,baseFlor.normal).normalized;
                    if(ejeSobreRoca.sqrMagnitude<.75f)return false;
                    // El eje X de la mata sigue la grieta. Los tres puntos corresponden a las rosetas
                    // reales del FBX. La normal sostiene los tallos; el pétalo alto conserva su cara hacia la luz.
                    var rot=Quaternion.LookRotation(Vector3.Cross(ejeSobreRoca,baseFlor.normal),baseFlor.normal);
                    var apoyos=new[]{new Vector3(-.31f,.010f,.045f),new Vector3(.022f,.010f,-.036f),new Vector3(.42f,.012f,.044f)};
                    float minimo=float.PositiveInfinity,maximo=float.NegativeInfinity;
                    foreach(var apoyo in apoyos)
                    {
                        var local=rot*apoyo;
                        if(!OrillaEn(baseFlor.point+local,caras,out var sueloFlor)||sueloFlor.normal.y<.44f)return false;
                        float cota=sueloFlor.point.y-local.y;
                        minimo=Mathf.Min(minimo,cota);maximo=Mathf.Max(maximo,cota);
                    }
                    if(maximo-minimo>.067f)return false;
                    var posicion=baseFlor.point;posicion.y=minimo-.006f;
                    var flor=modelos["Saxifraga_Blanca"].Colocar(ribera,"Saxifraga_Blanca · "+sitio+" "+(++florecidas),posicion,0);
                    flor.transform.rotation=rot;floresDeGrieta.Add(posicion);return true;
                }
                try
                {
                    for(int j=1;j<plano.cauce.Length-1;j++)
                    {
                        var recepcion=plano.cauce[j];if(recepcion.tipo!="caida")continue;
                        var despues=plano.cauce[j+1];
                        var curso=CumbresHorizontal(despues.mundo-recepcion.mundo).normalized;
                        var lado=CumbresDerecha(curso);
                        // Dos orillas a distinta distancia de la recepción. El cauce central y su espuma
                        // quedan libres; el eje largo de cada bloque apunta aproximadamente aguas abajo.
                        foreach(int signo in new[]{-1,1})
                        {
                            float parte=signo<0?.25f:.79f;
                            var agua=Vector3.Lerp(recepcion.mundo,despues.mundo,parte);
                            float ancho=Mathf.Lerp(recepcion.ancho,despues.ancho,parte);
                            Vector3 mejor=default;
                            float costeMin=float.PositiveInfinity;
                            float yaw=-Mathf.Atan2(curso.z,curso.x)*Mathf.Rad2Deg+signo*(8+j%17);
                            foreach(float paso in new[]{-.29f,0f,.36f})
                                for(int k=0;k<15;k++)
                                {
                                    var sonda=agua+curso*paso+lado*(ancho*.5f+.35f+k*.13f)*signo;
                                    if(!OrillaEn(sonda,superficies,out var centroPiedra)||EnCamino(centroPiedra.point,.92f))continue;
                                    var local=Quaternion.Euler(0,yaw,0);
                                    float masAlta=centroPiedra.point.y;
                                    foreach(var baseLocal in new[]{new Vector3(-.53f,0,-.30f),new Vector3(.49f,0,-.27f),new Vector3(.44f,0,.28f),new Vector3(-.48f,0,.34f)})
                                        if(OrillaEn(sonda+local*baseLocal,superficies,out var toe))masAlta=Mathf.Max(masAlta,toe.point.y);
                                    // La cota superior limita la banda de cal al nivel del agua. El macizo
                                    // se empotra al menos cinco cm en una cara real del terreno.
                                    sonda.y=Mathf.Min(agua.y-.14f,masAlta-.055f);
                                    float coste=Mathf.Abs(sonda.y-(agua.y-.15f))*3.2f+Mathf.Abs(masAlta-(agua.y+.075f))*.8f+k*.026f+Mathf.Abs(paso)*.14f;
                                    if(coste>=costeMin||piedrasDePoza.Any(v=>CumbresHorizontal(v-sonda).sqrMagnitude<1.72f*1.72f))continue;
                                    mejor=sonda;costeMin=coste;
                                }
                            if(float.IsPositiveInfinity(costeMin))continue;
                            var roca=modelos["Piedra_De_Poza"].Colocar(ribera,"Piedra_De_Poza · "+recepcion.nombre+(signo<0?" oeste":" este"),mejor,yaw);
                            piedrasDePoza.Add(mejor);var cumbreRoca=ParaPlantacion(roca.GetComponent<MeshFilter>());
                            Physics.SyncTransforms();
                            foreach(float giro in new[]{yaw+12,yaw+45,yaw-28})
                            {
                                var axis=Quaternion.Euler(0,giro,0)*Vector3.right;
                                if(PlantarEnGrieta(mejor+curso*.04f,axis,new[]{cumbreRoca},recepcion.nombre))break;
                            }
                            for(int v=0;v<6;v++)
                            {
                                var muestra=mejor+lado*(.58f+.16f*v)*signo+curso*(v%2==0?.82f:-.97f);
                                if(PlantarEnGrieta(muestra,curso,superficies,recepcion.nombre))break;
                            }
                        }
                    }
                    int elegidas=0;
                    var afloramientos=rocas.GetComponentsInChildren<MeshFilter>().Where(f=>f.name.StartsWith("Laja_De_Cornisa",StringComparison.Ordinal)||
                        f.name.StartsWith("Cornisa_De_Granito",StringComparison.Ordinal)).ToArray();
                    for(int j=0;j<afloramientos.Length && elegidas<22;j+=4)
                    {
                        var filtro=afloramientos[j];var piedra=ParaPlantacion(filtro);
                        Physics.SyncTransforms();
                        var eje=filtro.transform.right;
                        foreach(float x in new[]{0f,.27f,-.25f})
                        {
                            var canto=filtro.transform.position+eje*x;
                            if(!PlantarEnGrieta(canto,eje,new[]{piedra},"cornisa"))continue;
                            elegidas++;break;
                        }
                    }
                }
                finally {foreach(var cara in rocaDeAsiento)UnityEngine.Object.DestroyImmediate(cara);}
                // Matitas escalonadas sobre la cara de la misma piedra que las sujeta.
                // El borde exterior de la terraza determina el giro real del faldón.
                int cortina=0;
                foreach(var patio in plano.terrazas) {
                    for(int i=0;i<patio.puntos.Length;i++) {
                        var a=patio.puntos[i].mundo;var b=patio.puntos[(i+1)%patio.puntos.Length].mundo;
                        var labio=b-a;var exterior=CumbresDerecha(labio);var medio=(a+b)*.5f;
                        if(CuEnPatio(medio+exterior*.12f,patio.puntos)) exterior=-exterior;
                        int n=Mathf.FloorToInt(labio.magnitude/1.86f);
                        for(int j=0;j<n;j++) {
                            var p=Vector3.Lerp(a,b,(j+.40f)/n)+exterior*.015f;
                            bool paso=plano.rutas.Any(r=>r.puntos.Skip(1).Select((t,k)=>CuEje(p,t.mundo,r.puntos[k].mundo,out _)).Min()<r.ancho*.5f+.36f);
                            if(paso||Valor(0,1)>.64f) continue;
                            float giro=Quaternion.LookRotation(-exterior,Vector3.up).eulerAngles.y;
                            modelos["Cortina_De_Liquen"].Colocar(bosque,"Liquen del muro "+(++cortina),p+Vector3.up*.018f,giro);
                        }
                    }
                }
            }
            finally {foreach(var col in superficies) UnityEngine.Object.DestroyImmediate(col);}
        }
    }
}
