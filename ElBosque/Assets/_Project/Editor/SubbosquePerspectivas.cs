using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    /// <summary>Las estaciones del recorrido conservan el mismo objetivo y focal entre revisiones.</summary>
    public static class SubbosquePerspectivas
    {
        readonly struct Estacion
        {
            public readonly string nombre;
            public readonly Vector3 ojo, objetivo;
            public Estacion(string nombre,Vector3 ojo,Vector3 objetivo)
            {
                this.nombre=nombre;this.ojo=ojo;this.objetivo=objetivo;
            }
        }

        static IEnumerable<Estacion> Estaciones()
        {
            yield return new Estacion("pozo-desde-la-entrada",new Vector3(-11.37f,.75f,-20.25f),new Vector3(-16.3f,1.45f,-15.5f));
            yield return new Estacion("pozo-desde-el-descanso",new Vector3(-16.15f,1.93f,-16.15f),new Vector3(-12.30f,.3f,-19.70f));
            yield return new Estacion("mercado-a-pie",new Vector3(-6.8f,.77f,-17.70f),new Vector3(-5.15f,1.6f,-11.2f));
            yield return new Estacion("mercado-trasera",new Vector3(-1.10f,3.55f,-.65f),new Vector3(-5.66f,1.50f,-8.9f));
            yield return new Estacion("casas-del-oeste",new Vector3(-16.7f,1.3f,-.80f),new Vector3(-13.45f,3.1f,8.5f));
            yield return new Estacion("barrio-oeste-a-pie",new Vector3(-13.9f,2.15f,3.9f),new Vector3(-13.7f,3f,8.1f));
            yield return new Estacion("archivo-desde-la-planta-alta",new Vector3(-8.646f,5.10f,13.38f),new Vector3(-6.38f,5.02f,11.82f));
            yield return new Estacion("cauce-bajo-la-arcada",new Vector3(-5.0f,-.37f,4.20f),new Vector3(-7.45f,-1.22f,9.38f));
            yield return new Estacion("casas-contracampo",new Vector3(-16.4f,5.6f,17.55f),new Vector3(-12.4f,2.8f,8.8f));
            yield return new Estacion("andadura-archivo",new Vector3(-9.05f,2.76f,9.00f),new Vector3(-7.10f,4.1f,14.80f));
            yield return new Estacion("desde-el-balcon",new Vector3(-6.51f,4.97f,11.93f),new Vector3(.1f,1.95f,-.1f));
            yield return new Estacion("umbral-del-balcon",new Vector3(-6.51f,4.97f,11.93f),new Vector3(-7.37f,4.83f,13.12f));
            yield return new Estacion("archivo-por-detras",new Vector3(-10.20f,7.8f,23.55f),new Vector3(-6.3f,4.28f,14.5f));
            yield return new Estacion("refugio-desde-el-patio",new Vector3(2.65f,2.19f,6.58f),new Vector3(3.17f,3.25f,12.2f));
            yield return new Estacion("lector-por-el-costado",new Vector3(12.5f,4.25f,-12.1f),new Vector3(7.8f,3.70f,-5.05f));
            yield return new Estacion("biblioteca-trasera",new Vector3(14.2f,5.5f,2.3f),new Vector3(8.84f,4.2f,-4.08f));
            yield return new Estacion("sotopuente",new Vector3(-6.35f,-.45f,1.05f),new Vector3(-7.52f,.22f,9.0f));
            yield return new Estacion("regreso-hacia-el-pozo",new Vector3(-3.1f,.80f,-15.32f),new Vector3(-10.75f,2.4f,-26));
            yield return new Estacion("vista-a-la-boveda",new Vector3(.12f,2.2f,-2.42f),new Vector3(-2.35f,11.3f,-7.80f));
        }

        [MenuItem("El Bosque/Subbosque/Capturar recorrido en perspectiva")]
        static void CapturarParaElProyecto()
        {
            string carpeta=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Art/Subbosque/vistas/perspectiva"));
            Capturar(carpeta);
        }

        public static void Capturar(string carpeta)
        {
            if(SceneManager.GetActiveScene().name!="Subbosque")
                throw new System.InvalidOperationException("Abre la escena Subbosque para fotografiar sus calles.");
            Directory.CreateDirectory(carpeta);
            var go=new GameObject("Cámara temporal de recorrido"){hideFlags=HideFlags.HideAndDontSave};
            var camera=go.AddComponent<Camera>();camera.enabled=false;camera.fieldOfView=58;
            camera.nearClipPlane=.045f;camera.farClipPlane=160;camera.clearFlags=CameraClearFlags.SolidColor;
            camera.backgroundColor=new Color(.15f,.13f,.20f);
            camera.GetUniversalAdditionalCameraData().renderPostProcessing=true;
            const int w=1104,h=690;
            var target=RenderTexture.GetTemporary(w,h,24,RenderTextureFormat.Default);
            var anterior=RenderTexture.active;
            var imagen=new Texture2D(w,h,TextureFormat.RGB24,false);
            try
            {
                camera.targetTexture=target;
                foreach(var e in Estaciones())
                {
                    go.transform.SetPositionAndRotation(e.ojo,Quaternion.LookRotation(e.objetivo-e.ojo,Vector3.up));
                    camera.Render();
                    camera.Render();
                    RenderTexture.active=target;
                    imagen.ReadPixels(new Rect(0,0,w,h),0,0);imagen.Apply();
                    File.WriteAllBytes(Path.Combine(carpeta,e.nombre+".jpg"),imagen.EncodeToJPG(94));
                }
            }
            finally
            {
                RenderTexture.active=anterior;camera.targetTexture=null;
                RenderTexture.ReleaseTemporary(target);Object.DestroyImmediate(imagen);Object.DestroyImmediate(go);
            }
        }
    }
}
