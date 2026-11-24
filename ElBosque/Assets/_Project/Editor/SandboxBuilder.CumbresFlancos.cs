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
