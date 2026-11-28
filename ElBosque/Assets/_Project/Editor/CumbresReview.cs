using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static class CumbresReview
    {
        const string Escena = "Assets/_Project/Scenes/CumbresEco.unity";
        const string Carpeta = "../Art/CumbresEco/";
        const float Ancho = 1536f, Alto = 1024f, Focal = 3000f, Horizonte = -480f;
        public static readonly Vector3 PosicionConcepto = new Vector3(6.592819f,35.631f,-88.692637f);

        [MenuItem("El Bosque/Cumbres del Eco/Capturar pintura v3")]
        public static void CaptureConcept() => Capture(Carpeta+"unity-vista-concepto.png",1536,1024,true);

        [MenuItem("El Bosque/Cumbres del Eco/Capturar vista ISO completa")]
        public static void CaptureIso() => Capture(Carpeta+"unity-vista-iso.png",1920,1280,false);

        static void Encuadrar(Camera cam, bool concepto, Rect area)
        {
            cam.nearClipPlane = .3f;
            cam.farClipPlane = 600f;
            cam.rect = new Rect(0f,0f,1f,1f);
            cam.usePhysicalProperties = false;
            cam.ResetProjectionMatrix();
            if (concepto)
            {
                cam.transform.SetPositionAndRotation(PosicionConcepto,Quaternion.identity);
                cam.orthographic = false;
                float n = cam.nearClipPlane;
                cam.projectionMatrix = Matrix4x4.Frustum((area.xMin-Ancho/2f)*n/Focal,(area.xMax-Ancho/2f)*n/Focal,
                    (Horizonte-area.yMax)*n/Focal,(Horizonte-area.yMin)*n/Focal,n,cam.farClipPlane);
                return;
            }
            var rot = Quaternion.Euler(34,0,0);
            cam.transform.SetPositionAndRotation(new Vector3(6f,5f,18f)-rot*Vector3.forward*105f,rot);
            cam.orthographic = true;
            cam.orthographicSize = Mathf.Max(32f,43f/cam.aspect);
        }

        public static string Capture(string path, int width, int height, bool concept, Rect? crop = null)
        {
            var escena = SceneManager.GetActiveScene();
            if (escena.path != Escena) throw new InvalidOperationException("Para capturar Cumbres, abre "+Escena);
            if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling || EditorApplication.isUpdating)
                throw new InvalidOperationException("Se necesita Unity en edición y fuera de una importación o compilación.");
            Rect area = crop ?? new Rect(0f,0f,Ancho,Alto);
            if (width<=0 || height<=0 || area.width<=0 || area.height<=0)
                throw new ArgumentOutOfRangeException(nameof(crop),"El destino y el recorte deben tener medidas positivas.");
            Camera modelo = null;
            foreach (var root in escena.GetRootGameObjects())
                if (root.name == "Mundo") modelo = root.transform.Find("Vista de revisión")?.GetComponent<Camera>();
            if (!modelo) throw new InvalidOperationException("Falta Mundo/Vista de revisión en la escena de Cumbres.");
            string archivo = Path.GetFullPath(Path.Combine(Application.dataPath,"..",path));
            Directory.CreateDirectory(Path.GetDirectoryName(archivo));
            var anterior = RenderTexture.active;
            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            float sombras = urp ? urp.shadowDistance : 0f;
            int bordeID = Shader.PropertyToID("_ElBosqueOutlinePixels");
            float borde = Shader.GetGlobalFloat(bordeID);
            GameObject go = null;
            Camera cam = null;
            RenderTexture rt = null;
            Texture2D tex = null;
            try
            {
                go = EditorUtility.CreateGameObjectWithHideFlags("Cumbres · captura temporal",HideFlags.HideAndDontSave,typeof(Camera));
                cam = go.GetComponent<Camera>();
                cam.CopyFrom(modelo);
                cam.enabled = false;
                cam.scene = escena;
                if (modelo.TryGetComponent<UniversalAdditionalCameraData>(out var datosOriginales))
                {
                    var duplicados = go.AddComponent<UniversalAdditionalCameraData>();
                    EditorUtility.CopySerialized(datosOriginales,duplicados);
                    // Es una captura del mundo. La pila de la cámara de juego puede incluir cámaras de interfaz.
                    duplicados.renderType = CameraRenderType.Base;
                    duplicados.cameraStack?.Clear();
                }
                rt = new RenderTexture(width,height,24)
                    { hideFlags=HideFlags.HideAndDontSave, name="Revisión Cumbres", antiAliasing=1 };
                if (!rt.Create()) throw new InvalidOperationException("No se pudo crear el destino de captura.");
                cam.targetTexture = rt;
                cam.aspect = width/(float)height;
                Encuadrar(cam,concept,area);
                if (urp) urp.shadowDistance = Mathf.Max(200f,sombras);
                Shader.SetGlobalFloat(bordeID,Mathf.Max(1f,1.5f*height/1080f));
                // URP prepara las sombras al usar una cámara nueva; la segunda exposición es la que se guarda.
                cam.Render();
                cam.Render();
                RenderTexture.active = rt;
                tex = new Texture2D(width,height,TextureFormat.RGB24,false) { hideFlags=HideFlags.HideAndDontSave };
                tex.ReadPixels(new Rect(0,0,width,height),0,0);
                tex.Apply();
                File.WriteAllBytes(archivo,tex.EncodeToPNG());
            }
            finally
            {
                if (cam) cam.targetTexture = null;
                RenderTexture.active = anterior;
                Shader.SetGlobalFloat(bordeID,borde);
                if (urp) urp.shadowDistance = sombras;
                if (tex) Object.DestroyImmediate(tex);
                if (rt) { rt.Release(); Object.DestroyImmediate(rt); }
                if (go) Object.DestroyImmediate(go);
            }
            return archivo;
        }
    }
}
