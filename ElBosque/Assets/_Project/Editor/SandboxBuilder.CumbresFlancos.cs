using System;
using System.Linq;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Los retornos pertenecen al muro fijo. Las hojas animadas conservan su paso útil y pueden
        // moverse hasta sus topes, mientras los dos extremos quedan cosidos a un pretil o a la ladera.
        static void CumbresCerrarFlancos(Transform raiz,CumbresPlano plano,Func<string,Vector3,float,GameObject> colocar)
        {
            var grupo=Group("Encuentros de las puertas con el terreno",raiz);
            var fichas=plano.piezas.ToDictionary(f=>f.id);
            void Muro(string cierre,params Vector3[] nodos)
            {
                Transform conjunto=Group(cierre,grupo);
                for(int i=1;i<nodos.Length;i++)
                {
                    var a=nodos[i-1];var b=nodos[i];var dir=b-a;float largo=CumbresHorizontal(dir).magnitude;
                    int n=Math.Max(1,Mathf.RoundToInt(largo/fichas["Pretil_De_Silleria"].tamano.x));
                    float yaw=-Mathf.Atan2(dir.z,dir.x)*Mathf.Rad2Deg;
                    for(int j=0;j<n;j++)
                    {
                        var centro=Vector3.Lerp(a,b,(j+.5f)/n);
                        var obj=colocar("Pretil_De_Silleria",centro,yaw);
                        obj.transform.SetParent(conjunto,true);
                        var k=obj.transform.localScale;k.x*=largo/n/fichas["Pretil_De_Silleria"].tamano.x;
                        obj.transform.localScale=k;
                        var mesh=obj.GetComponent<MeshFilter>();
                        if(!mesh||!mesh.sharedMesh)throw new InvalidOperationException("El retorno necesita la malla de sillería completa.");
                        if(!obj.GetComponent<Collider>())obj.AddComponent<MeshCollider>().sharedMesh=mesh.sharedMesh;
                    }
                }
            }
            // Al unirse dos caminos en ángulo, el extremo recto de sus rampas puede dejar una
            // esquina sin tierra debajo. Cada encuentro tiene embocaduras sólo hacia suelo existente.
            void Descanso(string nombre,Vector3 centro,float radio)
            {
                var forma=new CumbresCaras(1);
                centro.y-=.035f;
                const int n=20;
                Vector3 Radio(float fase)=>new Vector3(Mathf.Cos(2*Mathf.PI*fase/n),0,Mathf.Sin(2*Mathf.PI*fase/n));
                bool Continuacion(Vector3 p)
                {
                    foreach(var patio in plano.terrazas)
                        if(Mathf.Abs(patio.cota-p.y)<.30f && CumbresDentro(p,patio.puntos))return true;
                    foreach(var r in plano.rutas)
                        for(int i=1;i<r.puntos.Length;i++)
                            if(CumbresSegmento(p,r.puntos[i-1].mundo,r.puntos[i].mundo,out var q)<r.ancho*.5f+.12f && Mathf.Abs(q.y-p.y)<.30f)return true;
                    return false;
                }
                for(int i=0;i<n;i++)
                {
                    var p=centro+Radio(i)*radio;var q=centro+Radio(i+1)*radio;
                    forma.Tri(0,centro,q,p);forma.Quad(0,p,q,q-Vector3.up*.65f,p-Vector3.up*.65f);
                    var borde=centro+Radio(i+.5f)*(radio+.18f);
                    if(Continuacion(borde))continue;
                    if(nombre=="Umbral de llegada")
                    {
                        var talud=Vector3.up*.54f;
                        forma.Quad(0,p,q,q+talud,p+talud);forma.Quad(0,q,p,p+talud,q+talud);
                        if(i%2==0)
                        {
                            var baseRoca=centro+Radio(i+.55f)*(radio+.40f)-Vector3.up*.12f;
                            colocar("Bloque_Rodado",baseRoca,18*i).transform.SetParent(grupo,true);
                        }
                    }
                    else Muro(nombre+" · borde "+(i+1),p,q);
                }
                var material=CumbresMat("Tierra ocre del camino","c5ae84",Root+"/Art/Textures/Sumergida/Tierra huerto.png",.53f);
                forma.Instalar("Cumbres_Encuentro_"+nombre,grupo,nombre=="Umbral de llegada"?null:new[]{material},true);
            }
            Vector3 Ruta(string id,int i)=>plano.rutas.Single(r=>r.id==id).puntos[i].mundo;
            Descanso("Umbral de llegada",Ruta("r01",0),1.36f);
            Descanso("Giro al primer patio",Ruta("r02",0),1.14f);
            Descanso("Rellano del atajo",Ruta("r12",11),1.04f);
            Descanso("Arranque de la grada alta",Ruta("r09",0),1.18f);
            // El antepecho del patio medio describe un arco más amplio que la terraza en su
            // último paño. La banqueta de piedra rellena hasta la cara del pasamanos y apoya su pilar.
            var pilares=plano.colocaciones.Where(c=>c.id.StartsWith("media_frente_este_p",StringComparison.Ordinal)).OrderBy(c=>c.id).ToArray();
            var banqueta=new CumbresCaras(2);
            for(int i=1;i<pilares.Length;i++)
            {
                var a=pilares[i-1].mundo-Vector3.up*.022f;var b=pilares[i].mundo-Vector3.up*.022f;
                var dentro=Vector3.left*1.2f;
                banqueta.Tapa(0,a+dentro,a,b,b+dentro);
                banqueta.Quad(1,b,a,a-Vector3.up*.78f,b-Vector3.up*.78f);
            }
            var posteFinal=pilares[pilares.Length-1].mundo;
            var encastre=new Vector3(6.06f,posteFinal.y,20.53f);
            var f=posteFinal-Vector3.up*.022f;var e=encastre-Vector3.up*.022f;
            banqueta.Tapa(0,f+Vector3.left*1.2f,f,e,e+Vector3.left*.5f);
            banqueta.Quad(1,e,f,f-Vector3.up*.78f,e-Vector3.up*.78f);
            var piedraPatio=CumbresMat("Losa rosada de los patios","e9c8b9",Root+"/Art/Textures/Sumergida/Adoquin.png",.64f);
            var sillar=CumbresMat("Sillar del muro de contención","c9ada6",Root+"/Art/Textures/Sumergida/Sillar claro.png",.62f);
            banqueta.Instalar("Cumbres_Banqueta_Del_Patio_Medio",grupo,new[]{piedraPatio,sillar},true);
            Muro("Patio medio · cierre desde el último poste hasta la cornisa",posteFinal,encastre);
            Vector3 Punto(string id,float x,float z)
            {
                var pie=plano.cierres.Single(c=>c.id==id).mundo;
                return new Vector3(x,pie.y-.025f,z);
            }
            Vector3 Bajo(float x,float z)=>Punto("rastrillo",x,z);
            Muro("Rastrillo · oeste",Bajo(-1.13f,6.57f),Bajo(-3.60f,6.92f),Bajo(-5.64f,7.21f));
            Muro("Rastrillo · este",Bajo(.87f,6.29f),Bajo(2.36f,6.08f),Bajo(3.85f,5.87f));
            Vector3 Retorno(float x,float z)=>Punto("atajo",x,z);
            Muro("Atajo · desde el estribo oriental hasta la jamba izquierda",
                Retorno(12.50f,12.94f),Retorno(13.24f,12.35f),Retorno(13.22f,10.46f),Retorno(13.55f,10.49f));
            Muro("Atajo · jamba derecha hasta el talud",Retorno(15.47f,10.76f),Retorno(16.25f,10.87f));
            var centro=plano.cierres.Single(c=>c.id=="discos").mundo-Vector3.up*.015f;
            var pieza=plano.colocaciones.Single(c=>c.id=="Hoja_Del_Puente_Alto");
            var cruce=Quaternion.Euler(0,pieza.giroY,0)*Vector3.right;
            Muro("Discos · costado del primer pretil",centro-cruce*1.06f,centro-cruce*1.62f);
            Muro("Discos · cajón junto al segundo pretil",centro+cruce*1.06f,centro+cruce*1.62f);
        }
    }
}
