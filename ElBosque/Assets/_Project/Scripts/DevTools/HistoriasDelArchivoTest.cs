#if UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering.Universal;

namespace ElBosque.DevTools
{
    public sealed class HistoriasDelArchivoTest : RecorridoConMandoTest
    {
        static string carpeta;
        static bool soloLibro;
        protected override string OutputFolder=>carpeta;
        protected override string Title=>"La casa de Brumo y las dos residencias de Vela";
        public static void Run(string salida){soloLibro=false;carpeta=salida;Directory.CreateDirectory(salida);Launch<HistoriasDelArchivoTest>();}
        public static void RunLibro(string salida){soloLibro=true;carpeta=salida;Directory.CreateDirectory(salida);Launch<HistoriasDelArchivoTest>();}
        void FotografiarLibro(string nombre,Transform libro,bool detalle)
        {
            var cam=Camera.main;
            var objetivo=cam.targetTexture;var activa=RenderTexture.active;
            var urp=cam.GetComponent<UniversalAdditionalCameraData>();bool posproceso=urp&&urp.renderPostProcessing;
            Vector3 pos=cam.transform.position;Quaternion rot=cam.transform.rotation;
            float campo=cam.fieldOfView;bool ortogonal=cam.orthographic;float apertura=cam.orthographicSize;
            var rt=RenderTexture.GetTemporary(1280,720,24,RenderTextureFormat.ARGB32);
            var foto=new Texture2D(1280,720,TextureFormat.RGB24,false);
            try
            {
                if(detalle)
                {
                    // Plano de inspección situado del objeto real; el otro fotograma conserva íntegra la vista de juego.
                    Vector3 centro=libro.TransformPoint(new Vector3(0,.033f,0));
                    cam.transform.position=centro+libro.TransformVector(new Vector3(0,.85f,-.17f));
                    cam.transform.rotation=Quaternion.LookRotation(centro-cam.transform.position,libro.forward);
                    cam.orthographic=true;cam.orthographicSize=.235f;
                    if(urp)urp.renderPostProcessing=false;
                }
                cam.targetTexture=rt;cam.Render();cam.Render();RenderTexture.active=rt;
                foto.ReadPixels(new Rect(0,0,1280,720),0,0);foto.Apply();
                File.WriteAllBytes(Path.Combine(carpeta,nombre+".png"),foto.EncodeToPNG());
            }
            finally
            {
                cam.transform.SetPositionAndRotation(pos,rot);cam.orthographic=ortogonal;
                cam.fieldOfView=campo;cam.orthographicSize=apertura;cam.targetTexture=objetivo;
                if(urp)urp.renderPostProcessing=posproceso;
                RenderTexture.active=activa;RenderTexture.ReleaseTemporary(rt);Destroy(foto);
            }
        }
        IEnumerator ComprobarLibro(string seed)
        {
            string anterior=Environment.GetEnvironmentVariable("HISTORIAS_ARCHIVO_ANTES");
            yield return Cargar(anterior);if(blocked)yield break;
            var puntos=FindObjectsByType<PersistentInteractable>(FindObjectsInactive.Include)
                .Where(a=>a.PersistentId!=null&&a.PersistentId.StartsWith("lira.libro.")).ToArray();
            var volumenes=FindObjectsByType<MeshFilter>(FindObjectsInactive.Include).Where(f=>f.name=="Los dos finales de Vela").ToArray();
            if(!Check(!HistoriasDelArchivo.Accesible&&puntos.Length>=6&&puntos.All(a=>
                a.GetAvailability(Interactor,out _)==Availability.Hidden&&!a.GetComponent<Collider>())&&
                volumenes.Length==2&&volumenes.All(f=>!f.gameObject.activeInHierarchy),
                "Las dos mesas y sus estaciones dejan libres las interacciones de la biblioteca antes del rescate"))yield break;
            yield return Cargar(seed);if(blocked)yield break;
            var libro=FindObjectsByType<MeshFilter>().SingleOrDefault(f=>f.name=="Los dos finales de Vela");
            var pergamino=Resources.Load<Material>("LibroDeVela/TintaSobrePergamino");
            if(!Check(libro&&libro.sharedMesh&&libro.sharedMesh.vertexCount==1088&&pergamino&&
                libro.GetComponent<Renderer>().sharedMaterial==pergamino&&pergamino.GetTexture("_BaseMap")?.name=="LosDosFinales",
                "El objeto del archivo usa la encuadernación y el pergamino impreso en el material expuesto"))yield break;
            yield return Actuar("lira.libro.margen",true);if(blocked)yield break;
            FotografiarLibro("01-mesa-y-prensa-vista-de-juego",libro.transform,false);
            FotografiarLibro("02-dos-finales-detalle",libro.transform,true);
            yield return Actuar("lira.libro.original");if(blocked)yield break;
            Check(Notebook.Places.Any(n=>n.Name=="Los dos finales preservados"&&n.Note.Contains("Guardé la llave")&&
                n.Note.Contains("Quiero saber quién viene")), "La prensa conserva en el cuaderno el texto de ambos finales");
        }
        IEnumerator Cargar(string path)
        {
            var old=FindAnyObjectByType<SaveSystem>();
            var db=Resources.FindObjectsOfTypeAll<GameDatabase>().First(x=>x.name=="GameDatabase");
            if(!File.Exists(path)||!SaveSystem.LoadFile(path,"Subbosque",db)){Stop("Partida ilegible: "+path);yield break;}
            yield return WaitFor(()=>!old,25);
            yield return Frames(14);Bind();yield return WaitFor(()=>director.IsCameraSafe && Reader.IsGameplay,12);
        }
        IEnumerator Actuar(string id,bool oferta=false,bool servicio=false)
        {
            var t=Spot(id);
            if(!t||t.GetAvailability(Interactor,out _)!=Availability.Ready){Stop("Estación no disponible: "+id);yield break;}
            bool reached=false;
            foreach(float radio in new[]{.78f,1.03f,.58f})
            {
                for(int i=0;i<16;i++)
                {
                    float yaw=i*22.5f;
                    Vector3 from=t.InteractionPoint-Quaternion.Euler(0,yaw,0)*Vector3.forward*radio;
                    if(!Physics.Raycast(from+Vector3.up*.32f,Vector3.down,out var suelo,2.5f,~0,QueryTriggerInteraction.Ignore)||
                        suelo.normal.y<.75f||!Motor.IsSpaceFree(suelo.point+Vector3.up*.025f))continue;
                    Teleport(suelo.point+Vector3.up*.025f,yaw);yield return Wait(.28f);
                    if(Reader.IsGameplay&&director.IsCameraSafe&&Same(Interactor.Current,t)){reached=true;break;}
                }
                if(reached)break;
            }
            if(!reached){Stop("Foco de "+id+" ocupado por "+Describe(Interactor.Current));yield break;}
            Check(true,"Foco real · "+t.Prompt);
            yield return HoldState(new GamepadState().WithButton(GamepadButton.South),(t.HoldSeconds>0?t.HoldSeconds+1.2f:.18f));
            yield return Wait(.18f);
            if(talk.IsRunning)yield return Lines();
            if(oferta){yield return Choose("aceptar");yield return Lines();}
            yield return Wait(.35f);
            if(soloLibro&&id=="lira.libro.margen")
            {
                var film=FindObjectsByType<Cutscene>().FirstOrDefault(c=>c.IsPlaying);
                if(!film){Stop("Falta el plano jugable de las dos páginas");yield break;}
                yield return WaitFor(()=>film.CurrentTime>.85f,5);
                var impreso=t.transform.parent.GetComponentsInChildren<MeshFilter>().Single(f=>f.name=="Los dos finales de Vela");
                FotografiarLibro("03-libro-vista-jugable",impreso.transform,false);
            }
            if(id=="brumo.casa.huesped")
            {
                yield return Wait(.6f);
                var cam=Camera.main;
                if(cam)
                {
                    var rt=RenderTexture.GetTemporary(960,540,24);
                    var previo=cam.targetTexture;var activo=RenderTexture.active;
                    var foto=new Texture2D(960,540,TextureFormat.RGB24,false);
                    try
                    {
                        cam.targetTexture=rt;cam.Render();RenderTexture.active=rt;
                        foto.ReadPixels(new Rect(0,0,960,540),0,0);foto.Apply();
                        File.WriteAllBytes(Path.Combine(carpeta,"Sila-"+(GameState.Reached("brumo.casa.mesa")?"mesa":"puerta")+".png"),foto.EncodeToPNG());
                    }
                    finally{cam.targetTexture=previo;RenderTexture.active=activo;RenderTexture.ReleaseTemporary(rt);Destroy(foto);}
                }
            }
            if(!servicio&&!GameState.Reached(id)){Stop("Acción sin marca: "+id);yield break;}
            yield return WaitFor(()=>!Motor.IsLocked&&director.IsCameraSafe&&Reader.IsGameplay,10);
        }
        static string[] MarcasDeLasHistorias()
        {
            var flags=new List<string>();var consumidas=new List<string>();
            GameState.Export(consumidas,flags,new List<string>(),new List<float>());
            return flags.Concat(consumidas).Where(k=>k.StartsWith("brumo.casa.")||k.StartsWith("lira.libro.")).OrderBy(k=>k).ToArray();
        }
        IEnumerator Rama(string seed,bool lira,bool alternativa)
        {
            yield return Cargar(seed); if(blocked)yield break;
            string pre=lira?"lira.libro.":"brumo.casa.";
            string[] archivo=lira?new[]{"margen","original","respuesta","procedencia"}:new[]{"huella","planos","registro"};
            foreach(var id in archivo){yield return Actuar(pre+id,id==archivo[0]);if(blocked)yield break;}
            var antes=MarcasDeLasHistorias();
            if(!Check(antes.SequenceEqual(archivo.Select(id=>pre+id).OrderBy(id=>id)), "Solo se obtuvieron las marcas de las acciones jugadas en el archivo")){blocked=true;yield break;}
            // El transporte entre mapas queda fuera de esta prueba focalizada; se conserva el estado vivo.
            SceneManager.LoadScene("Valdara");yield return Frames(15);Bind();
            yield return WaitFor(()=>director.IsCameraSafe&&Reader.IsGameplay,12);
            if(!Check(antes.SequenceEqual(MarcasDeLasHistorias()),"El traslado conserva las marcas de ambas historias sin añadir ninguna")){blocked=true;yield break;}
            string eleccion=lira?(alternativa?"viajar":"quedarse"):(alternativa?"puerta":"mesa");
            string[] pueblo=lira?new[]{"consulta","soporte",eleccion,"nombre"}:new[]{"banco",eleccion,"huesped","recuerdo"};
            foreach(var id in pueblo){yield return Actuar(pre+id);if(blocked)yield break;}
            var save=FindAnyObjectByType<SaveSystem>();
            string fin=pre+pueblo.Last();
            yield return WaitFor(()=>save.HasSave&&!save.SavePending&&File.ReadAllText(save.FilePath).Contains(fin),15);
            if(!save.HasSave||!File.ReadAllText(save.FilePath).Contains(fin)){Stop("No llegó el guardado del desenlace");yield break;}
            string copia=Path.Combine(carpeta,eleccion+".json");File.Copy(save.FilePath,copia,true);
            yield return Cargar(copia);if(blocked)yield break;
            string otra=lira?(alternativa?"quedarse":"viajar"):(alternativa?"mesa":"puerta");
            if(!Check(GameState.Reached(fin)&&GameState.Reached(pre+eleccion)&&!GameState.Reached(pre+otra),"Tras cargar, desenlace exclusivo "+eleccion))
            {blocked=true;yield break;}
            yield return Actuar(pre+(lira?(alternativa?"cartera":"servicio"):"descanso"),false,true);
        }
        protected override IEnumerator Checks()
        {
            Bind();
            string perfil=Environment.GetEnvironmentVariable("XDG_CONFIG_HOME");
            string seed=Environment.GetEnvironmentVariable("HISTORIAS_ARCHIVO_SEMILLA");
            if(string.IsNullOrEmpty(perfil)||!FindAnyObjectByType<SaveSystem>().FilePath.StartsWith(Path.GetFullPath(perfil)+"/")||!File.Exists(seed))
            {Stop("Falta perfil privado o HISTORIAS_ARCHIVO_SEMILLA");yield break;}
            Log("Partida auténtica tras el rescate. Aproximación situada, foco y acciones por mando; transferencia de escena conservando estado.");
            if(soloLibro){yield return ComprobarLibro(seed);yield break;}
            foreach(bool lira in new[]{false,true})foreach(bool alterna in new[]{false,true})
            {
                blocked=false;
                Log("Comienza rama "+(lira?"Lira":"Brumo")+" · "+(alterna?"segunda":"primera"));
                yield return Rama(seed,lira,alterna);
            }
        }
    }
}
#endif
