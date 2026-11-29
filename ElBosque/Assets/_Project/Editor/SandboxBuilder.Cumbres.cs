using System;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    [Serializable] public class CumbresPunto { public Vector2 pintura; public Vector3 mundo; }
    [Serializable] public class CumbresEstacion : CumbresPunto { public string id; }
    [Serializable] public class CumbresCamara { public int ancho,alto; public float f,horizonte,escalaMundo; public Vector3 posicion; }
    [Serializable] public class CumbresTerraza { public string id,clase,sector; public float cota,cotaPie; public CumbresPunto[] puntos; }
    [Serializable] public class CumbresRuta { public string id,nombre; public float ancho,longitud,pendienteMax; public CumbresPunto[] puntos; }
    [Serializable] public class CumbresRecorte { public string archivo; public float x,y,ancho,alto; public Vector2 marca; }
    [Serializable] public class CumbresVano { public float centroLocalX,anchoVano,claveLocalY,anchoTablero,extradosLocalY; public string tipologia; }
    [Serializable] public class CumbresPieza
    {
        public string id,kit,pivote,tipoMarca,origen,rasgos,sector,montaje;
        public Vector3 tamano,centroCajaLocal; public float giroY; public int triangulosMax;
        public string[] materiales; public CumbresRecorte pintura; public CumbresVano vano;
    }
    [Serializable] public class CumbresColocacion : CumbresEstacion
    {
        public string pieza,tipo,sector; public float giroY,longitudEntrePostes;
        public Vector2 marcaFuente,marcaSitio;
    }
    [Serializable] public class CumbresAgua : CumbresEstacion { public string nombre,tipo; public float ancho; }
    [Serializable] public class CumbresCierre : CumbresEstacion { public string pieza,entrada,salida,abreCon; public float anchoLibre; public CumbresPunto[] jambasYEmpalmes; }
    [Serializable] public class CumbresBaranda { public string id,sector,material; public CumbresPunto[] puntos; }
    [Serializable] public class CumbresCorredor { public string nombre,rangoZ,uso; public CumbresPunto[] puntos; }
    [Serializable] public class CumbresConexion { public string desde,hasta,requiere,recorrido; }
    [Serializable] public class CumbresAccion { public string sitio,verbo,otorga,icono; public string[] condiciones,melodia; }
    [Serializable] public class CumbresContacto { public string id,objetivo,sitio,efecto; public Vector3 mundo; public float alcance; }
    [Serializable] public class CumbresHazRaiz { public string id,ruta,objetivo; public CumbresPunto[] puntos; }
    [Serializable] public class CumbresFranja { public string id,uso; }
    [Serializable] public class CumbresPlano
    {
        public CumbresContacto[] contactos; public CumbresHazRaiz[] hacesRaiz;
        public int version; public string pintura; public CumbresCamara camara;
        public CumbresTerraza[] terrazas; public CumbresRuta[] rutas; public CumbresPieza[] piezas;
        public CumbresColocacion[] colocaciones; public CumbresAgua[] cauce; public CumbresEstacion[] estaciones;
        public CumbresCierre[] cierres; public CumbresBaranda[] barandas; public CumbresConexion[] conexiones;
        public CumbresAccion[] acciones; public CumbresCorredor[] corredorDecoracion; public CumbresFranja[] franjasCierre;
    }

    public static partial class SandboxBuilder
    {
        public const string CumbresEscena = Root + "/Scenes/CumbresEco.unity";
        const string CumbresRelieve = Root + "/Art/Models/Cumbres/Relieve";
        const string CumbresMateriales = Root + "/Materials/Cumbres";

        public static CumbresPlano CumbresLeerPlano()
        {
            var archivo = Path.GetFullPath(Path.Combine(Application.dataPath, "../../Art/CumbresEco/plano-datos.json"));
            var p = JsonUtility.FromJson<CumbresPlano>(File.ReadAllText(archivo));
            if (p == null || p.version != 1 || p.terrazas?.Length != 6 || p.rutas?.Length != 14 ||
                p.cierres?.Length != 5 || p.estaciones == null || p.estaciones.Length < 19 || p.piezas == null || p.colocaciones == null)
                throw new InvalidDataException("El plano de Cumbres está incompleto: " + archivo);
            if (p.rutas.Any(r => r.puntos.Length < 2 || r.ancho < 1f) || p.terrazas.Any(t => t.puntos.Length < 3 || t.cotaPie >= t.cota))
                throw new InvalidDataException("Hay una terraza o un paso sin medidas suficientes.");
            return p;
        }
        [MenuItem("El Bosque/Cumbres del Eco/Construir escena base")]
        public static void BuildCumbresBase() => CumbresConstruir(false);
        [MenuItem("El Bosque/Cumbres del Eco/Construir con sus piezas")]
        public static void BuildCumbres() => CumbresConstruir(true);

        static void CumbresConstruir(bool final)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling || EditorApplication.isUpdating)
                throw new InvalidOperationException("Cumbres sólo se reconstruye en el Editor en reposo.");
            for (int i = 0; i < SceneManager.sceneCount; i++)
                if (SceneManager.GetSceneAt(i).isDirty) throw new InvalidOperationException("Guarda los cambios de " + SceneManager.GetSceneAt(i).name);
            var plano = CumbresLeerPlano();
            CumbresCarpeta(CumbresRelieve); CumbresCarpeta(CumbresMateriales);
            var modelos=final?CuCargaModelos():null;
            if(final) {
                foreach(var sitio in plano.colocaciones)
                    if(sitio.pieza!="Cumbre_Nevada" && sitio.pieza!="Cascada_De_Cabecera" &&
                       sitio.pieza!="Cascada_Bajo_Puente" && !modelos.ContainsKey(sitio.pieza))
                        throw new InvalidDataException("Falta integrar "+sitio.pieza+" para "+sitio.id+".");
            }
            var escena = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Ids="cumbres"; channels.Clear(); placedTrees.Clear();
            var mundo = new GameObject("Mundo").transform;
            CumbresIluminar(mundo);
            var inicio = plano.estaciones.Single(e => e.id == "inicio").mundo;
            var gato=BuildCat(inicio + Vector3.up * .035f, 27f);
            var camara=BuildCamera(gato.transform);
            camara.clearFlags=CameraClearFlags.SolidColor;
            camara.backgroundColor=CumbresColor("aeb4ca"); camara.farClipPlane=420;
            var rig=camara.GetComponent<CameraRigISO>();
            SetFloat(rig,"azimuth",0); SetFloat(rig,"visibleHeight",10.5f);
            var interactuar=WireCat(gato,camara.transform);
            var director=BuildDirector(camara,gato);
            AddCatCombat(gato,director); AddResonance(gato,director); AddCatAnimation(gato);
            BuildSystems(gato.GetComponent<PlayerInputReader>(),interactuar,director,camara);
            AddP05Interface(gato,director,"Las tres campanas guardan el camino al taller de Nara.");
            var vista=Group("Vista de revisión",mundo).gameObject.AddComponent<Camera>();
            vista.CopyFrom(camara); vista.enabled=false;
            vista.GetUniversalAdditionalCameraData().renderPostProcessing=camara.GetUniversalAdditionalCameraData().renderPostProcessing=false;
            if(final)
            {
                CuContrasteAlpino(mundo);
                camara.GetUniversalAdditionalCameraData().renderPostProcessing=true;
                vista.GetUniversalAdditionalCameraData().renderPostProcessing=true;
                int perfil=CuPerfilDeCamara();
                camara.GetUniversalAdditionalCameraData().SetRenderer(perfil);
                vista.GetUniversalAdditionalCameraData().SetRenderer(perfil);
            }
            vista.transform.SetPositionAndRotation(CumbresReview.PosicionConcepto,Quaternion.identity);
            CumbresSuelo(mundo,plano,final);
            CumbresEntorno(mundo,plano);
            CumbresMontarArte(mundo,plano,final,gato,modelos);
            Group(final ? "Estado con piezas" : "Estado de trazado", mundo);
            if (final)
            {
                MontaReflejos(escena, "CumbresEco");
                MontaVida(escena, "CumbresEco");
                MontarClima(escena, "CumbresEco");
            }
            AssetDatabase.SaveAssets();
            if (!EditorSceneManager.SaveScene(escena,CumbresEscena)) throw new IOException("No se pudo guardar "+CumbresEscena);
            if (final && !EditorBuildSettings.scenes.Any(item=>item.path==CumbresEscena))
                EditorBuildSettings.scenes=EditorBuildSettings.scenes.Append(new EditorBuildSettingsScene(CumbresEscena,true)).ToArray();
            if (SceneView.lastActiveSceneView)
                SceneView.lastActiveSceneView.LookAt(new Vector3(7,3,17),Quaternion.Euler(34,0,0),44,true);
        }
        static void CumbresIluminar(Transform mundo)
        {
            RenderSettings.ambientMode=AmbientMode.Trilight;
            RenderSettings.ambientSkyColor=CumbresColor("c9ccdc");
            RenderSettings.ambientEquatorColor=CumbresColor("ab9e9e");
            RenderSettings.ambientGroundColor=CumbresColor("796d69");
            RenderSettings.fog=true; RenderSettings.fogMode=FogMode.Linear;
            RenderSettings.fogStartDistance=137; RenderSettings.fogEndDistance=280;
            RenderSettings.fogColor=CumbresColor("afb1c9");
            var sol=Group("Sol de la ladera",mundo).gameObject.AddComponent<Light>();
            sol.type=LightType.Directional; sol.color=CumbresColor("fff1df"); sol.intensity=1.02f;
            sol.transform.rotation=Quaternion.LookRotation(new Vector3(-.45f,-.89f,-.06f),Vector3.up);
            sol.shadows=LightShadows.Soft; sol.shadowStrength=.64f; sol.shadowBias=.045f;
            sol.GetUniversalAdditionalLightData(); RenderSettings.sun=sol;
        }
        public static Color CumbresColor(string hex)
        {
            if (!ColorUtility.TryParseHtmlString("#"+hex.TrimStart('#'),out var color)) throw new ArgumentException(hex);
            return color;
        }
        static void CumbresCarpeta(string ruta)
        {
            if (AssetDatabase.IsValidFolder(ruta)) return;
            string padre=Path.GetDirectoryName(ruta).Replace('\\','/');
            CumbresCarpeta(padre);
            AssetDatabase.CreateFolder(padre,Path.GetFileName(ruta));
        }
        public static Material CumbresMat(string nombre,string hex,string textura=null,float porMetro=1f,float emision=0)
        {
            string ruta=CumbresMateriales+"/"+nombre+".mat";
            var m=AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if (!m)
            {
                var shader=Shader.Find("ElBosque/Dibujo");
                if (!shader) throw new InvalidOperationException("Falta el shader de dibujo del proyecto.");
                m=new Material(shader); AssetDatabase.CreateAsset(m,ruta);
            }
            var color=CumbresColor(hex);
            m.SetColor("_BaseColor",color); m.SetColor("_ShadeColor",CumbresColor("a29aa5"));
            m.SetColor("_EmissionColor",color.linear*emision);
            m.SetFloat("_MapScale",porMetro); m.SetFloat("_PatchStrength",0);
            Texture2D tex=null;
            if (textura!=null)
            {
                tex=AssetDatabase.LoadAssetAtPath<Texture2D>(textura);
                if (!tex) throw new FileNotFoundException("Textura de Cumbres",textura);
            }
            m.SetTexture("_BaseMap",tex);
            EditorUtility.SetDirty(m);
            return m;
        }
        public static Mesh CumbresGuardaMalla(string nombre,Mesh nueva)
        {
            nueva.name=nombre;
            string ruta=CumbresRelieve+"/"+nombre+".asset";
            var guardada=AssetDatabase.LoadAssetAtPath<Mesh>(ruta);
            if (!guardada) { AssetDatabase.CreateAsset(nueva,ruta); return nueva; }
            guardada.Clear(false); EditorUtility.CopySerialized(nueva,guardada);
            guardada.MarkModified(); EditorUtility.SetDirty(guardada); Object.DestroyImmediate(nueva);
            return guardada;
        }
    }
}
