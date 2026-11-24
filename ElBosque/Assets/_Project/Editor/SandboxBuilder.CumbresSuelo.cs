using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Todas las coordenadas de construcción son mundiales; los vértices persistidos son locales al centro de cada obra.
        sealed class CumbresCaras
        {
            readonly List<Vector3> vertices = new List<Vector3>();
            readonly List<int>[] caras;
            public CumbresCaras(int materiales) { caras=Enumerable.Range(0,materiales).Select(i=>new List<int>()).ToArray(); }
            public void Tri(int sitio,Vector3 a,Vector3 b,Vector3 c)
            {
                if(Vector3.Cross(b-a,c-a).sqrMagnitude<.000000001f) return;
                int n=vertices.Count;
                vertices.Add(a); vertices.Add(b); vertices.Add(c);
                caras[sitio].Add(n); caras[sitio].Add(n+1); caras[sitio].Add(n+2);
            }
            public void Quad(int sitio,Vector3 a,Vector3 b,Vector3 c,Vector3 d)
            { Tri(sitio,a,b,c); Tri(sitio,a,c,d); }
            public void Tapa(int sitio,Vector3 a,Vector3 b,Vector3 c,Vector3 d)
            {
                if(Vector3.Cross(b-a,c-a).y>=0) Quad(sitio,a,b,c,d);
                else Quad(sitio,d,c,b,a);
            }
            public GameObject Instalar(string id,Transform padre,Material[] materiales,bool pisable)
            {
                if (vertices.Count == 0) return null;
                var caja=new Bounds(vertices[0],Vector3.zero);
                foreach(var vert in vertices) caja.Encapsulate(vert);
                var centro=caja.center;
                var m=new Mesh { name=id };
                if(vertices.Count>65535) m.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;
                m.SetVertices(vertices.Select(p=>p-centro).ToList());
                m.subMeshCount=caras.Length;
                for(int i=0;i<caras.Length;i++) m.SetTriangles(caras[i],i);
                m.RecalculateNormals(); m.RecalculateBounds();
                m=CumbresGuardaMalla(id,m);
                var go=Group(id,padre).gameObject; go.transform.position=centro;
                if (materiales != null)
                {
                    go.AddComponent<MeshFilter>().sharedMesh=m;
                    go.AddComponent<MeshRenderer>().sharedMaterials=materiales;
                }
                if(pisable) go.AddComponent<MeshCollider>().sharedMesh=m;
                return go;
            }
        }

        sealed class CumbresSeccion
        {
            public Vector3 a,b;
            public Vector3 izA,deA,izB,deB;
            public CumbresRuta ruta;
        }
        static Vector3 CumbresHorizontal(Vector3 v) => new Vector3(v.x,0,v.z);
        static Vector3 CumbresDerecha(Vector3 v) => Vector3.Cross(Vector3.up,CumbresHorizontal(v).normalized);
        static float CumbresCruzXZ(Vector3 a,Vector3 b,Vector3 p) => (b.x-a.x)*(p.z-a.z)-(b.z-a.z)*(p.x-a.x);
        static List<CumbresSeccion> CumbresSecciones(CumbresRuta ruta)
        {
            var pts=ruta.puntos.Select(p=>p.mundo).ToArray();
            var lados=new Vector3[pts.Length];
            for (int i=0;i<pts.Length;i++)
            {
                var antes=CumbresDerecha(pts[Math.Max(1,i)]-pts[Math.Max(0,i-1)]);
                var despues=CumbresDerecha(pts[Math.Min(i+1,pts.Length-1)]-pts[Math.Min(i,pts.Length-2)]);
                var bisectriz=(antes+despues).normalized;
                if (bisectriz.sqrMagnitude<.01f) bisectriz=despues;
                lados[i]=bisectriz*(ruta.ancho*.5f/Mathf.Max(.55f,Vector3.Dot(bisectriz,despues)));
            }
            var resultado=new List<CumbresSeccion>();
            for(int i=1;i<pts.Length;i++)
                resultado.Add(new CumbresSeccion { a=pts[i-1],b=pts[i],izA=pts[i-1]-lados[i-1],deA=pts[i-1]+lados[i-1],
                    izB=pts[i]-lados[i],deB=pts[i]+lados[i],ruta=ruta });
            return resultado;
        }
        static bool CumbresDentro(Vector3 p,CumbresPunto[] contorno)
        {
            bool dentro=false;
            for (int i=0,j=contorno.Length-1;i<contorno.Length;j=i++)
            {
                var a=contorno[i].mundo; var b=contorno[j].mundo;
                if ((a.z>p.z)!=(b.z>p.z) && p.x<(b.x-a.x)*(p.z-a.z)/(b.z-a.z)+a.x) dentro=!dentro;
            }
            return dentro;
        }
        static float CumbresSegmento(Vector3 p,Vector3 a,Vector3 b,out Vector3 pie)
        {
            Vector3 ab=CumbresHorizontal(b-a);
            float t=Mathf.Clamp01(Vector3.Dot(CumbresHorizontal(p-a),ab)/Mathf.Max(.000001f,ab.sqrMagnitude));
            pie=Vector3.Lerp(a,b,t);
            return CumbresHorizontal(p-pie).magnitude;
        }
        static List<Vector3[]> CumbresTriangulos(CumbresPunto[] puntos)
        {
            var lista=puntos.Select(p=>p.mundo).ToList();
            float signo=0;
            for(int i=0;i<lista.Count;i++) signo+=CumbresCruzXZ(Vector3.zero,lista[i],lista[(i+1)%lista.Count]);
            if(signo<0) lista.Reverse();
            var resultado=new List<Vector3[]>();
            while(lista.Count>2)
            {
                bool encontro=false;
                for(int i=0;i<lista.Count;i++)
                {
                    int ant=(i+lista.Count-1)%lista.Count,sig=(i+1)%lista.Count;
                    var a=lista[ant];var b=lista[i];var c=lista[sig];
                    if(CumbresCruzXZ(a,b,c)<=.000001f) continue;
                    bool solapa=false;
                    for(int j=0;j<lista.Count;j++)
                        if(j!=ant && j!=sig && j!=i && CumbresCruzXZ(a,b,lista[j])>=-.000001f &&
                            CumbresCruzXZ(b,c,lista[j])>=-.000001f && CumbresCruzXZ(c,a,lista[j])>=-.000001f) { solapa=true;break; }
                    if(solapa) continue;
                    resultado.Add(new[]{a,b,c}); lista.RemoveAt(i); encontro=true;break;
                }
                if(!encontro) throw new InvalidOperationException("Terraza con un contorno degenerado o que se cruza.");
            }
            return resultado;
        }

        // Resta la huella de una escalera que entra por debajo del patio. La descomposición en polígonos
        // convexos permite agujeros verdaderos y caras sólidas desde el fondo de la quebrada.
        static List<Vector3> CumbresSemiplano(List<Vector3> pol,Vector3 a,Vector3 b,bool dentro)
        {
            var result=new List<Vector3>();
            if(pol.Count<3) return result;
            Vector3 ultimo=pol[pol.Count-1]; float d0=CumbresCruzXZ(a,b,ultimo);
            foreach(var v in pol)
            {
                float d1=CumbresCruzXZ(a,b,v);
                bool prev=dentro?d0>=0:d0<=0,al=dentro?d1>=0:d1<=0;
                if(prev!=al)result.Add(Vector3.LerpUnclamped(ultimo,v,d0/(d0-d1)));
                if(al)result.Add(v);
                ultimo=v;d0=d1;
            }
            return result;
        }
        static IEnumerable<List<Vector3>> CumbresRestar(List<Vector3> pol,Vector3[] clip)
        {
            if (!pol.Any()) yield break;
            for(int i=0;i<4;i++)
                if(pol.All(p=>CumbresCruzXZ(clip[i],clip[(i+1)%4],p)<0)) {yield return pol;yield break;}
            var queda=pol;
            for(int i=0;i<4 && queda.Count>=3;i++)
            {
                var fuera=CumbresSemiplano(queda,clip[i],clip[(i+1)%4],false);
                if(fuera.Count>=3) yield return fuera;
                queda=CumbresSemiplano(queda,clip[i],clip[(i+1)%4],true);
            }
        }
        static void CumbresTerrazaSuelo(Transform padre,CumbresTerraza t,List<CumbresSeccion> todas,Material[] material,bool final)
        {
            var originales=CumbresTriangulos(t.puntos);
            var partes=originales.Select(x=>x.ToList()).ToList();
            var suelo=new CumbresCaras(2);
            var cortan=todas.Where(s=>Mathf.Min(s.a.y,s.b.y)<t.cota-.035f && Mathf.Max(s.a.y,s.b.y)>t.cota-1.6f).ToArray();
            foreach(var s in cortan)
            {
                var dir=CumbresHorizontal(s.b-s.a).normalized;var lat=CumbresDerecha(dir)*(s.ruta.ancho*.5f+.26f);
                var a=s.a-dir*.24f;var b=s.b+dir*.24f;
                var recorte=new[]{a-lat,a+lat,b+lat,b-lat};
                partes=partes.SelectMany(p=>CumbresRestar(p,recorte)).ToList();
                if(final)
                {
                    // La abertura deja 26 cm a cada lado para las jambas de la escalera. Una solera a la
                    // cota del camino recoge esas juntas y las de los ingletes dentro de la planta del patio.
                    // En un cruce a dos alturas la solera elige la calle inferior para conservar ambos pasos.
                    foreach(var triangulo in originales)
                    {
                        var pol=recorte.ToList();
                        for(int i=0;i<3 && pol.Count>=3;i++)
                            pol=CumbresSemiplano(pol,triangulo[i],triangulo[(i+1)%3],true);
                        if(pol.Count<3)continue;
                        for(int i=0;i<pol.Count;i++)
                        {
                            var p=pol[i];CumbresSegmento(p,s.a,s.b,out var camino);float cota=Mathf.Min(t.cota,camino.y);
                            foreach(var prox in cortan)
                                if(CumbresSegmento(p,prox.a,prox.b,out var q)<prox.ruta.ancho*.5f+.025f)cota=Mathf.Min(cota,q.y);
                            p.y=cota-.055f;pol[i]=p;
                        }
                        for(int i=1;i+1<pol.Count;i++)
                            if(Vector3.Cross(pol[i]-pol[0],pol[i+1]-pol[0]).y>0)suelo.Tri(0,pol[0],pol[i],pol[i+1]);
                            else suelo.Tri(0,pol[0],pol[i+1],pol[i]);
                    }
                }
            }
            foreach(var pol in partes)
                for(int i=1;i+1<pol.Count;i++) suelo.Tri(0,pol[0],pol[i+1],pol[i]);
            for(int i=0;i<t.puntos.Length;i++)
            {
                Vector3 a=t.puntos[i].mundo,b=t.puntos[(i+1)%t.puntos.Length].mundo;
                int n=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(a,b)/.44f));
                for(int j=0;j<n;j++)
                {
                    var v=Vector3.Lerp(a,b,(float)j/n); var w=Vector3.Lerp(a,b,(float)(j+1)/n);
                    var medio=(v+w)*.5f;
                    if(cortan.Any(s=>CumbresSegmento(medio,s.a,s.b,out var pie)<s.ruta.ancho*.5f+.32f)) continue;
                    var pieV=new Vector3(v.x,t.cotaPie,v.z); var pieW=new Vector3(w.x,t.cotaPie,w.z);
                    // El polígono medido puede venir en cualquier sentido; la normal de la cara mira hacia fuera.
                    bool izDentro=CumbresDentro(medio-CumbresDerecha(w-v)*.03f,t.puntos);
                    if(izDentro) suelo.Quad(1,v,w,pieW,pieV); else suelo.Quad(1,w,v,pieV,pieW);
                }
            }
            suelo.Instalar("Cumbres_Terraza_"+t.sector,padre,material,true);
        }

        static int CumbresPeldaños(string id)
        {
            switch(id){ case "r02": return 9; case "r05": return 6; case "r06": return 12; case "r09": return 9; case "r13": return 19; default:return 0; }
        }
        static bool CumbresTablero(CumbresSeccion s,Vector3 p)
        {
            return (s.ruta.id=="r10" && p.x>3 && p.x<15.6f) || (s.ruta.id=="r12" && p.x>3.5f && p.x<13.7f);
        }
        static void CumbresRutaSuelo(Transform padre,CumbresRuta r,List<CumbresSeccion> tramos,Material[] materiales,List<CumbresHuella> huellas)
        {
            var transito=new CumbresCaras(1); var vista=new CumbresCaras(2);
            const float margen=.018f;
            float min=tramos.Min(s=>Mathf.Min(s.a.y,s.b.y)),max=tramos.Max(s=>Mathf.Max(s.a.y,s.b.y));
            int peldaños=CumbresPeldaños(r.id);
            float subida=peldaños>0?(max-min)/peldaños:0;
            foreach(var s in tramos)
            {
                var cortes=new List<float>{0,1};
                if(peldaños>0 && s.b.y>s.a.y+.0001f)
                    for(int j=1;j<peldaños;j++)
                    {
                        float k=(min+j*subida-s.a.y)/(s.b.y-s.a.y);
                        if(k>.0001f && k<.9999f)cortes.Add(k);
                    }
                cortes.Sort();
                // En el codo del rastrillo dos curvas seguidas son más cortas que el ancho de la calle.
                // Una diagonal entre los ingletes se invierte ahí y deja el eje de marcha sin cara superior.
                // Dos bandas rectas llevan siempre una arista a cada lado de la línea de apoyo medida.
                var normal=CumbresDerecha(s.b-s.a)*(.5f*r.ancho);
                transito.Tapa(0,s.a-normal,s.a,s.b,s.b-normal);
                transito.Tapa(0,s.a,s.a+normal,s.b+normal,s.b);
                int indice=tramos.IndexOf(s);
                if(indice>0)
                {
                    // Sólo la cuña EXTERIOR entre los dos tramos reales. Un disco horizontal entero
                    // prolongaba la cota de una esquina sobre la pendiente del tramo anterior.
                    var anterior=tramos[indice-1];
                    var n0=CumbresDerecha(anterior.b-anterior.a)*(.5f*r.ancho);
                    float curva=CumbresCruzXZ(anterior.a,s.a,s.b);
                    if(curva>0) transito.Tri(0,s.a,s.a+normal,s.a+n0);
                    if(curva<0) transito.Tri(0,s.a,s.a-n0,s.a-normal);
                }
                for(int i=1;i<cortes.Count;i++)
                {
                    var a=Vector3.Lerp(s.izA,s.izB,cortes[i-1]); var b=Vector3.Lerp(s.deA,s.deB,cortes[i-1]);
                    var c=Vector3.Lerp(s.deA,s.deB,cortes[i]); var d=Vector3.Lerp(s.izA,s.izB,cortes[i]);
                    bool tablero=CumbresTablero(s,(a+c)*.5f);
                    float pie=tablero?(a.y+c.y)*.5f-.21f:-4.15f;
                    if (peldaños>0)
                    {
                        float h=min+Mathf.Clamp(Mathf.FloorToInt(((a.y+c.y)*.5f-min)/subida+.0001f),0,peldaños)*subida;
                        a.y=b.y=c.y=d.y=h;
                    }
                    a.y+=margen;b.y+=margen;c.y+=margen;d.y+=margen;
                    var intersecciones=huellas?.Where(h=>Mathf.Abs(h.frente.y+margen-a.y)<.04f).ToList();
                    if(intersecciones!=null && intersecciones.Count>0)
                    {
                        var secciones=new List<List<Vector3>>{new List<Vector3>{a,b,c},new List<Vector3>{a,c,d}};
                        foreach(var h in intersecciones)
                            secciones=secciones.SelectMany(pol=>CumbresRestar(pol,h.planta)).ToList();
                        foreach(var pol in secciones)
                            for(int j=1;j<pol.Count-1;j++)
                                if(Vector3.Cross(pol[j]-pol[0],pol[j+1]-pol[0]).y>0)vista.Tri(0,pol[0],pol[j],pol[j+1]);
                                else vista.Tri(0,pol[0],pol[j+1],pol[j]);
                    }
                    else vista.Tapa(0,a,b,c,d);
                    if (peldaños>0 && a.y>min+margen+.005f && (intersecciones==null || !intersecciones.Any(h=>CumbresHorizontal(h.frente-(a+b)*.5f).magnitude<.17f)))
                        vista.Quad(1,a,b,b-Vector3.up*subida,a-Vector3.up*subida);
                    // El tramo elevado mantiene el vano libre en la base. En las laderas el apoyo llega a la roca.
                    var ab=new Vector3(a.x,pie,a.z); var bb=new Vector3(b.x,pie,b.z);
                    var cb=new Vector3(c.x,pie,c.z); var db=new Vector3(d.x,pie,d.z);
                    if(r.id=="r01" || r.id=="r14")
                    {
                        // En la entrada y la senda del exterior se pisa tierra. Un talud corto baja
                        // al suelo natural a ambos lados; el camino deja de tener costados de mampostería.
                        var empuje=CumbresDerecha(s.b-s.a)*.39f;
                        ab=a-empuje-Vector3.up*.35f;db=d-empuje-Vector3.up*.35f;
                        bb=b+empuje-Vector3.up*.35f;cb=c+empuje-Vector3.up*.35f;
                        vista.Tapa(0,d,a,ab,db);vista.Tapa(0,b,c,cb,bb);
                    }
                    else {vista.Quad(1,d,a,ab,db);vista.Quad(1,b,c,cb,bb);}
                }
            }
            var obra=vista.Instalar("Cumbres_Sendero_"+r.id,padre,materiales,false);
            transito.Instalar("Cumbres_Rampa_"+r.id,obra.transform,null,true);
        }


        static void CumbresBordes(Transform mundo,CumbresPlano plano,List<CumbresSeccion> tramos,Material mat,Material talud,bool final)
        {
            // Acotar sólo la caída libre. Probar el lado exterior y los ejes de paso evita cerrar
            // con un bordillo la desembocadura de una escalera, un acceso lateral o un descanso.
            bool Comun(Vector3 punto,CumbresRuta propia,CumbresTerraza patio)
            {
                foreach(var t in plano.terrazas)
                    if(t!=patio && Mathf.Abs(t.cota-punto.y)<.42f && CumbresDentro(punto,t.puntos))return true;
                foreach(var s in tramos)
                {
                    float d=CumbresSegmento(punto,s.a,s.b,out var pie);
                    if(s.ruta!=propia && Mathf.Abs(pie.y-punto.y)<.56f && d < s.ruta.ancho*.5f+.20f)return true;
                }
                return false;
            }
            bool EnEje(Vector3 p)
            {
                return tramos.Any(s=>CumbresSegmento(p,s.a,s.b,out var pie)<Mathf.Min(.67f,s.ruta.ancho*.40f) && Mathf.Abs(pie.y-p.y)<.66f);
            }
            static bool ConBaranda(Vector3 p,CumbresPlano plan)
            {
                foreach(var l in plan.barandas)
                    for(int i=1;i<l.puntos.Length;i++)
                        if(CumbresSegmento(p,l.puntos[i-1].mundo,l.puntos[i].mundo,out var q)<.55f && Mathf.Abs(p.y-q.y)<.40f)return true;
                return false;
            }
            void Borde(Transform padre,string etiqueta,Vector3 a,Vector3 b,Vector3 afuera,CumbresRuta r,CumbresTerraza t)
            {
                int n=Math.Max(1,Mathf.CeilToInt(CumbresHorizontal(b-a).magnitude/.24f));
                int primer=-1;
                for(int j=0;j<=n;j++)
                {
                    var medio=Vector3.Lerp(a,b,(j+.5f)/n);
                    var fuera=medio+afuera*.32f;
                    var ini=Vector3.Lerp(a,b,(float)j/n);
                    var fin=Vector3.Lerp(a,b,(j+1f)/n);
                    bool libre=j<n && !Comun(fuera,r,t) && !EnEje(medio) && !EnEje(fuera) && !EnEje(ini) && !EnEje(fin);
                    bool baranda=final && ConBaranda(medio,plano);
                    libre &= !baranda;
                    if(libre && primer<0)primer=j;
                    if(libre || primer<0)continue;
                    var p=Vector3.Lerp(a,b,(float)primer/n);var q=Vector3.Lerp(a,b,(float)j/n);
                    // Un pretil visible del kit en la misma huella será dueño de su propia colisión.
                    bool ladera=final && r!=null && (r.id=="r01" || r.id=="r14");
                    
                    {
                        var caras=new CumbresCaras(1);
                        var f=p+afuera*.01f;var g=q+afuera*.01f;
                        var h=g+afuera*.20f;var k=f+afuera*.20f;
                        var altura=Vector3.up*.50f;
                        if(ladera)
                        {
                            // A lo largo del camino la roca rompió en nervaduras. Las mismas
                            // caras de los cantos sostienen el gato y reciben tierra y brezo.
                            int piezas=Math.Max(2,Mathf.CeilToInt(Vector3.Distance(f,g)/.34f));
                            Vector3[] Perfil(Vector3 pie)
                            {
                                float panza=CuRuido(pie.x*1.6f,pie.z*1.6f,17);
                                float veta=CuRuido(pie.x*.63f,pie.z*.63f,29);
                                float corona=.49f+.16f*(panza-.42f);
                                return new[]{
                                    pie-Vector3.up*.035f,
                                    pie+afuera*(.043f+.036f*veta)+Vector3.up*corona*.48f,
                                    pie+afuera*(.145f+.10f*veta)+Vector3.up*corona,
                                    pie+afuera*(.27f+.13f*panza)+Vector3.up*(corona-.045f),
                                    pie+afuera*(.55f+.12f*veta)+Vector3.up*(.18f*panza),
                                    pie+afuera*(.90f+.25f*veta)-Vector3.up*.40f
                                };
                            }
                            var anterior=Perfil(f);
                            var inicial=anterior;
                            for(int j2=1;j2<=piezas;j2++)
                            {
                                var siguiente=Perfil(Vector3.Lerp(f,g,j2/(float)piezas));
                                for(int k2=1;k2<siguiente.Length;k2++)
                                    caras.Tapa(0,anterior[k2-1],siguiente[k2-1],siguiente[k2],anterior[k2]);
                                anterior=siguiente;
                            }
                            var origen=(f+g)*.5f+afuera*.20f;
                            foreach(var extremo in new[]{inicial,anterior})
                                for(int k2=1;k2<extremo.Length-1;k2++)
                                    if(Vector3.Dot(Vector3.Cross(extremo[k2]-extremo[0],extremo[k2+1]-extremo[0]),extremo[0]-origen)>0)caras.Tri(0,extremo[0],extremo[k2],extremo[k2+1]);
                                    else caras.Tri(0,extremo[0],extremo[k2+1],extremo[k2]);
                        }
                        else
                        {
                            caras.Tapa(0,f+altura,g+altura,h+altura,k+altura);
                            Vector3[] esq={f,g,h,k};
                            for(int m=0;m<4;m++)
                            {
                                var uno=esq[m];var dos=esq[(m+1)%4];
                                if(Vector3.Dot(Vector3.Cross(dos-uno,altura),((uno+dos-f-h)*.5f))>0)
                                    caras.Quad(0,uno,dos,dos+altura,uno+altura);
                                else caras.Quad(0,dos,uno,uno+altura,dos+altura);
                            }
                        }
                        caras.Instalar("Cumbres_Borde_"+etiqueta+"_"+primer,padre,new[]{ladera?talud:mat},true);
                    }
                    primer=-1;
                }
            }
            foreach(var t in plano.terrazas)
            {
                var padre=mundo.Find("Patios y cornisas/Cumbres_Terraza_"+t.sector);
                for(int i=0;i<t.puntos.Length;i++)
                {
                    var a=t.puntos[i].mundo;var b=t.puntos[(i+1)%t.puntos.Length].mundo;
                    var dir=CumbresDerecha(b-a);
                    if(CumbresDentro((a+b)*.5f+dir*.06f,t.puntos))dir=-dir;
                    Borde(padre,t.id+"_"+i,a,b,dir,null,t);
                }
            }
            foreach(var r in plano.rutas)
            {
                var padre=mundo.Find("Senderos, puentes y escaleras/Cumbres_Sendero_"+r.id);
                int i=0;
                foreach(var s in tramos.Where(t=>t.ruta==r))
                {
                    var der=CumbresDerecha(s.b-s.a);
                    Borde(padre,r.id+"_i"+i,s.izA,s.izB,-der,r,null);
                    Borde(padre,r.id+"_d"+i,s.deA,s.deB,der,r,null); i++;
                }
            }
        }
        static void CumbresSuelo(Transform mundo,CumbresPlano plano,bool final)
        {
            var terrazas=Group("Patios y cornisas",mundo);
            var senderos=Group("Senderos, puentes y escaleras",mundo);
            var piedra=CumbresMat("Losa rosada de los patios","e9c8b9",Root+"/Art/Textures/Sumergida/Adoquin.png",.64f);
            var corte=CumbresMat("Sillar del muro de contención","c9ada6",Root+"/Art/Textures/Sumergida/Sillar claro.png",.62f);
            var tierra=CumbresMat("Tierra ocre del camino","c5ae84",Root+"/Art/Textures/Sumergida/Tierra huerto.png",.53f);
            var materiales=new[]{piedra,corte};
            var tramos=plano.rutas.ToDictionary(r=>r.id,CumbresSecciones);
            var todos=tramos.Values.SelectMany(s=>s).ToList();
            foreach(var t in plano.terrazas) CumbresTerrazaSuelo(terrazas,t,todos,materiales,final);
            foreach(var r in plano.rutas)
                CumbresRutaSuelo(senderos,r,tramos[r.id],r.id=="r01"||r.id=="r14"?new[]{tierra,corte}:materiales,
                    final && r.id=="r13" ? CumbresTramosDeHuella(r,plano.piezas.Single(f=>f.id=="Escalera_Al_Taller")) : null);
            CumbresBordes(mundo,plano,todos,corte,final?CuMaterialDeLadera():tierra,final);
        }
    }
}
