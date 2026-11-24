using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        sealed class CumbresHuella
        {
            public Vector3 centro,frente;
            public float giro;
            public Vector3[] planta;
        }
        static List<CumbresHuella> CumbresTramosDeHuella(CumbresRuta ruta,CumbresPieza modulo)
        {
            const int escalones=19;
            var eje=ruta.puntos.Select(p=>p.mundo).ToArray();
            float pie=eje.Min(p=>p.y),alto=eje.Max(p=>p.y);
            var huellas=new List<CumbresHuella>();
            for(int peldaño=1;peldaño<=escalones;peldaño++)
            {
                float cota=Mathf.Lerp(pie,alto,peldaño/(float)escalones);
                int i=Array.FindIndex(eje,1,v=>v.y>=cota-.0001f);
                if(i<1||eje[i].y-eje[i-1].y<=.0001f)throw new InvalidOperationException("Sin contrahuella para r13, escalón "+peldaño);
                float fr=Mathf.InverseLerp(eje[i-1].y,eje[i].y,cota);
                Vector3 umbral=Vector3.Lerp(eje[i-1],eje[i],fr);
                var dir=CumbresHorizontal(eje[i]-eje[i-1]).normalized;
                var lat=CumbresDerecha(dir)*(modulo.tamano.x*.5f);
                var centro=umbral+dir*(modulo.tamano.z*.5f)+Vector3.up*(.018f-modulo.tamano.y);
                var z=dir*(modulo.tamano.z*.5f);
                var perimetro=new[]{centro-z-lat,centro-z+lat,centro+z+lat,centro+z-lat};
                huellas.Add(new CumbresHuella{centro=centro,frente=umbral,giro=Mathf.Atan2(dir.x,dir.z)*Mathf.Rad2Deg,planta=perimetro});
            }
            return huellas;
        }

        // El callback devuelve UNA instancia nueva del FBX con nombre de malla original. El grupo de cada
        // huella conserva su índice y el usuario puede accionar la selección de cada escalón independiente.
        static int CumbresMontarHuellas(Transform raiz,CumbresPlano plano,Func<string,Vector3,float,GameObject> colocar)
        {
            var conjunto=Group("Vuelo de diecinueve peldaños del taller",raiz);
            var ruta=plano.rutas.Single(r=>r.id=="r13");
            var ficha=plano.piezas.Single(f=>f.id=="Escalera_Al_Taller");
            var pasos=CumbresTramosDeHuella(ruta,ficha);
            for(int i=0;i<pasos.Count;i++)
            {
                var h=pasos[i];
                var go=colocar(ficha.id,h.centro,h.giro);
                if(!go || !go.TryGetComponent<MeshFilter>(out var filtro) || !filtro.sharedMesh)
                    throw new InvalidOperationException("Falta la malla real de Escalera_Al_Taller.");
                var grupo=Group("Peldaño "+(i+1).ToString("00"),conjunto);
                grupo.position=h.centro;go.transform.SetParent(grupo,true);
                if(!go.GetComponent<Collider>())go.AddComponent<MeshCollider>().sharedMesh=filtro.sharedMesh;
            }
            var porton=plano.colocaciones.Single(c=>c.id=="Porton_De_Raices");
            var canto=plano.piezas.Single(p=>p.id=="Porton_De_Raices").tamano.z*.5f+.05f;
            var cruce=Quaternion.Euler(0,porton.giroY,0);
            var rampa=new CumbresCaras(1);
            var escalon=CumbresMat("Losa rosada de los patios","e9c8b9",Root+"/Art/Textures/Sumergida/Adoquin.png",.64f);
            Vector3[] labio(float dz,float dy)
            {
                var medio=porton.mundo+cruce*Vector3.forward*dz+Vector3.up*dy;
                var ancho=cruce*Vector3.right*.90f;return new[]{medio-ancho,medio+ancho};
            }
            // La plataforma de piedra del portal empieza 1,01 m por delante del pivote y
            // sobresale 19 cm. Una cuña asciende desde la última cota de tierra hasta su canto.
            var d0=labio(-canto-.72f,-.10f);var d1=labio(-canto+.10f,.194f);var fondo=labio(-canto+.10f,-.10f);
            rampa.Tapa(0,d0[0],d1[0],d1[1],d0[1]);
            rampa.Tri(0,d0[0],fondo[0],d1[0]);rampa.Tri(0,d0[1],d1[1],fondo[1]);
            rampa.Instalar("Cumbres_Acceso_Sobre_El_Umbral",conjunto.parent,new[]{escalon},true);
            return pasos.Count;
        }
    }
}
