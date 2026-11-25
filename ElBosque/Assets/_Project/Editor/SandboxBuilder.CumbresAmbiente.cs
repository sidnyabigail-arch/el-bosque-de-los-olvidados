using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void CuAcabadoMaterial(Material m,string k)
        {
            bool Tiene(params string[] claves)=>claves.Any(g=>k.IndexOf(g,StringComparison.OrdinalIgnoreCase)>=0);
            string textura=null;
            float escala=.82f;
            if(Tiene("Fanal","Ventana","Luz","Eco","Cristal","Vidrio")) return;
            if(k=="CumOrillaMojada" || k=="CumOrillaHumedad") {
                textura="Vetas del risco"; escala=.53f;
                m.SetFloat("_HighlightBoost",k=="CumOrillaMojada"?.16f:.085f);
                m.SetColor("_ShadeColor",CumbresColor("8391a1"));
                m.SetFloat("_ShadeSoftness",.19f);
            } else if(Tiene("Roca","MuroPeña","Esquisto","Granito","Cuarzo","Laja","Pizarra","Fisura","Fractura")) {
                textura="Vetas del risco";escala=.52f;
                m.SetColor("_BaseColor",m.GetColor("_BaseColor")*new Color(.84f,.86f,.91f,1));
            } else if(Tiene("Duramen","Madera","TablaMiel","Tronco","Corteza","Viga","Alerce")) {
                textura="Fibra de alerce";escala=.76f;
            } else if(Tiene("Cal","Moldura","Sillar","Dovela","Canter","Revoco","Grada","Jamba","Piedra","Enluc","SombraDeCal")) {
                textura="Cal batida al sol";escala=.98f;
            } else if(Tiene("Teja")&&!Tiene("Canto")) {
                textura="Cal batida al sol";escala=1.26f;
            }
            if(textura!=null) {
                var tile=AssetDatabase.LoadAssetAtPath<Texture2D>(CuDirectorioTexturas+textura+".png");
                if(!tile) throw new InvalidOperationException("No se importó la textura "+textura);
                m.SetTexture("_BaseMap",tile);
                m.SetFloat("_MapScale",escala);
                m.SetFloat("_MapObjectSpace",1);
            }
            if(Tiene("Acicula","Brote"))
            {
                var ramillas=AssetDatabase.LoadAssetAtPath<Texture2D>(CuDirectorioTexturas+"Pincel de ramillas alpinas.png");
                if(!ramillas)throw new InvalidOperationException("Falta la pincelada de acículas");
                m.SetTexture("_BaseMap",ramillas);m.SetFloat("_MapScale",.86f);m.SetFloat("_MapObjectSpace",1);
                m.SetFloat("_WindStrength",.023f);
                m.SetFloat("_WindStart",1.7f);
                m.SetFloat("_WindHeight",5.6f);
                m.SetColor("_ShadeColor",CumbresColor("748b9b"));
                m.SetFloat("_ShadeThreshold",.34f);m.SetFloat("_LightWrap",.34f);m.SetFloat("_ShadeSoftness",.13f);
            }
            else if(Tiene("Tallo","Hoja","Petalo","Flor","Brezal","Gencian"))
            {
                m.SetFloat("_WindStrength",.014f);
                m.SetFloat("_WindStart",.06f);
                m.SetFloat("_WindHeight",1.08f);
            }
            if(Tiene("Bronce","Laton","CampMetal","ToqueOro","Oro")){
                m.SetFloat("_HighlightBoost",.16f);
                m.SetFloat("_ShadeThreshold",.23f);
            }
            EditorUtility.SetDirty(m);
        }

        static Material CuMaterialParticulas(string nombre,string hex)
        {
            string ruta=CumbresMateriales+"/"+nombre+".mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if(!mat){
                var shader=Shader.Find("Universal Render Pipeline/Particles/Unlit");
                if(!shader)throw new InvalidOperationException("Falta el shader URP de partículas");
                mat=new Material(shader);AssetDatabase.CreateAsset(mat,ruta);
            }
            var mapa=AssetDatabase.LoadAssetAtPath<Texture2D>(CuDirectorioTexturas+"Velo de vapor.png");
            if(!mapa)throw new InvalidOperationException("No está importada la pincelada de vapor");
            mat.SetTexture("_BaseMap",mapa);mat.SetColor("_BaseColor",CumbresColor(hex));
            mat.SetFloat("_Surface",1);mat.SetFloat("_ZWrite",0);
            mat.SetFloat("_SrcBlend",(float)BlendMode.SrcAlpha);
            mat.SetFloat("_DstBlend",(float)BlendMode.OneMinusSrcAlpha);
            mat.SetOverrideTag("RenderType","Transparent");
            mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");mat.renderQueue=(int)RenderQueue.Transparent;
            EditorUtility.SetDirty(mat);return mat;
        }

        static void CuPenacho(Transform padre,string nombre,Vector3 pos,Material mat,bool chimenea,int seed)
        {
            var tr=Group(nombre,padre);tr.position=pos;
            var fx=tr.gameObject.AddComponent<ParticleSystem>();
            fx.Stop(true,ParticleSystemStopBehavior.StopEmittingAndClear);
            fx.useAutoRandomSeed=false;fx.randomSeed=(uint)seed;
            var m=fx.main;m.loop=true;m.prewarm=true;m.playOnAwake=true;
            m.duration=5;m.maxParticles=chimenea?22:16;
            m.simulationSpace=ParticleSystemSimulationSpace.World;
            m.startSpeed=new ParticleSystem.MinMaxCurve(0);
            m.startLifetime=new ParticleSystem.MinMaxCurve(chimenea?2.6f:.48f,chimenea?3.6f:.98f);
            m.startSize=new ParticleSystem.MinMaxCurve(chimenea?.19f:.18f,chimenea?.37f:.34f);
            m.startRotation=new ParticleSystem.MinMaxCurve(0,Mathf.PI*2);
            m.startColor=Color.white;
            var e=fx.emission;e.rateOverTime=chimenea?3:8;
            var shape=fx.shape;shape.enabled=true;shape.shapeType=ParticleSystemShapeType.Sphere;shape.radius=chimenea?.07f:.24f;
            var v=fx.velocityOverLifetime;v.enabled=true;v.space=ParticleSystemSimulationSpace.World;
            v.x=new ParticleSystem.MinMaxCurve(chimenea?.11f:-.10f,chimenea?.32f:.1f);
            v.y=new ParticleSystem.MinMaxCurve(chimenea?.57f:.30f,chimenea?.86f:.68f);
            v.z=new ParticleSystem.MinMaxCurve(-.09f,.09f);
            var tam=fx.sizeOverLifetime;tam.enabled=true;tam.size=new ParticleSystem.MinMaxCurve(1,
                new AnimationCurve(new Keyframe(0,.55f),new Keyframe(.5f,1.06f),new Keyframe(1,chimenea?2.85f:1.6f)));
            var color=fx.colorOverLifetime;color.enabled=true;
            var g=new Gradient();g.SetKeys(new[]{new GradientColorKey(Color.white,0),new GradientColorKey(Color.white,1)},
                new[]{new GradientAlphaKey(0,0),new GradientAlphaKey(chimenea?.43f:.37f,.18f),
                      new GradientAlphaKey(chimenea?.22f:.18f,.65f),new GradientAlphaKey(0,1)});
            color.color=new ParticleSystem.MinMaxGradient(g);
            var render=fx.GetComponent<ParticleSystemRenderer>();render.sharedMaterial=mat;
            render.shadowCastingMode=ShadowCastingMode.Off;render.receiveShadows=false;
        }

        static void CuAcabadosEnElMundo(Transform raiz,CumbresPlano plano,GameObject casa,GameObject invernadero)
        {
            CumbresMat("Losa rosada de los patios","f1e5df",CuDirectorioTexturas+"Calzada de los campanarios.png",.30f);
            CumbresMat("Sillar del muro de contención","bdacb0",CuDirectorioTexturas+"Lajas de terraza.png",.47f);
            CumbresMat("Tierra ocre del camino","e8cfb9",CuDirectorioTexturas+"Grava y losas de la senda.png",.41f);
            var grupo=Group("Humo del obrador y bruma en los saltos",raiz);
            // Boca del conducto modelado en casa(), del mismo kit que la cubierta.
            var pos=casa.transform.TransformPoint(new Vector3(.78f,5.74f,.63f));
            foreach(float x in new[]{-.92f,.92f}) {
                var lampara=Group("Lámpara de cultivo",grupo).gameObject.AddComponent<Light>();
                lampara.type=LightType.Point;lampara.color=CumbresColor("ffd493");lampara.range=3.6f;
                lampara.intensity=2.6f;lampara.shadows=LightShadows.None;
                lampara.transform.position=invernadero.transform.TransformPoint(new Vector3(x,3.15f,0));
            }
            CuPenacho(grupo,"Humo de la casa de Nara",pos,CuMaterialParticulas("Humo del obrador","c9bbba"),true,4181);
            var bruma=CuMaterialParticulas("Agua pulverizada","dfecf2");
            int i=0;
            foreach(var a in plano.cauce.Where(a=>a.tipo=="caida"))
                CuPenacho(grupo,"Rocío de la caída "+(++i),a.mundo+Vector3.up*.12f,bruma,false,399+i);
        }
    }
}
