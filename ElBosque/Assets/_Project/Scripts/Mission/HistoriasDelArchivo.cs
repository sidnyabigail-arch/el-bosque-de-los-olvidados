using System;
using System.Collections;
using System.Linq;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Regions.Archive;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Mission
{
    // Las historias personales escriben una página propia. El objetivo principal sigue siendo el de la campaña.
    public abstract class HistoriasDelArchivo : MonoBehaviour
    {
        protected abstract string Prefijo { get; }
        protected abstract string Pagina { get; }
        protected abstract bool Disponible(string id);
        protected abstract void Usar(string id);
        protected abstract void Montar(bool enArchivo);
        protected virtual void Refrescar() {}
        protected Transform mundo;
        protected CatMotor gato;
        protected bool conversando;
        protected Material madera, claro, metal;
        protected bool Tiene(string id) => GameState.Reached(Prefijo + id);
        public static bool Accesible => GameState.Reached(ArchiveExpedition.Rescued) || GameState.Reached(HeartJourney.Restored);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Registrar()
        {
            SceneManager.sceneLoaded -= Instalar;
            SceneManager.sceneLoaded += Instalar;
        }
        static void Instalar(Scene scene, LoadSceneMode modo)
        {
            if (scene.name != "Subbosque" && scene.name != "Valdara") return;
            var host = new GameObject("Historias opcionales del archivo");
            SceneManager.MoveGameObjectToScene(host, scene);
            host.AddComponent<CasaDeBrumo>();
            host.AddComponent<LibroDeLira>();
        }
        protected virtual void Start()
        {
            mundo = gameObject.scene.GetRootGameObjects().Select(o=>o.transform).FirstOrDefault(t=>t.name=="Mundo");
            if (!mundo) return;
            gato = FindAnyObjectByType<CatMotor>();
            bool archivo = gameObject.scene.name == "Subbosque";
            // Materiales ya incluidos en las escenas horneadas.
            var materiales = Resources.FindObjectsOfTypeAll<Material>();
            Material Buscar(params string[] claves) => claves.Select(clave => materiales.FirstOrDefault(m =>
                m.name.IndexOf(clave,StringComparison.OrdinalIgnoreCase)>=0)).FirstOrDefault(m=>m);
            madera = Buscar("MaderaAvellana","Madera nueva","Madera");
            claro = Buscar("PapelArchivo","Pergamino","Papel","Piedra clara");
            metal = Buscar("LatonArchivo","Latón","Bronce");
            Montar(archivo);
            Refrescar();
        }
        protected void Marcar(string id, string nota)
        {
            GameState.SetFlag(Prefijo+id);
            Notebook.NotePlace(Pagina,nota);
            Refrescar();
            FindAnyObjectByType<SaveSystem>()?.RequestSave(Pagina,string.Empty);
            ElBosque.UI.Messages.Show(nota);
        }
        protected Transform Grupo(Transform padre, string nombre, Vector3 pos)
        {
            var t = new GameObject(nombre).transform;
            t.SetParent(padre,false); t.localPosition=pos; return t;
        }
        protected Transform Pieza(Transform padre,string nombre,Vector3 pos,Vector3 tam,Material mat,float giro=0)
        {
            var g=GameObject.CreatePrimitive(PrimitiveType.Cube);
            g.name=nombre; var t=g.transform; t.SetParent(padre,false); t.localPosition=pos; t.localScale=tam;
            t.localRotation=Quaternion.Euler(0,giro,0);
            g.GetComponent<Collider>().enabled=false;
            if(mat)g.GetComponent<Renderer>().sharedMaterial=mat;
            return t;
        }
        protected Transform Puesto(Transform padre,string id,string verbo,Vector3 pos, float mantener=0)
        {
            var t=Grupo(padre,verbo,pos);
            t.gameObject.AddComponent<Accion>().Configurar(this,id,verbo,mantener);
            return t;
        }
        protected void Hablar(string voz, string texto, Action alTerminar, bool aplazable=false)
        {
            if (conversando) return;
            StartCoroutine(Decir(voz,texto,alTerminar,aplazable));
        }
        IEnumerator Decir(string voz,string texto,Action terminar,bool aplazable)
        {
            var dialogo=FindAnyObjectByType<DialogueRunner>();
            if (!dialogo || dialogo.IsRunning) yield break;
            conversando=true;
            var asset=ScriptableObject.CreateInstance<DialogueAsset>();
            var inicio=new DialogueNode {id="inicio",focusFirstChoice=true};
            inicio.lines.Add(new DialogueLine{speaker=voz,text=texto});
            asset.Nodes.Add(inicio);
            var acepta=new DialogueLine{speaker="Tú",text="Sí. Vamos a hacerlo."};
            if (aplazable)
            {
                inicio.choices.Add(new DialogueChoice{text="Te ayudo",target="aceptar"});
                inicio.choices.Add(new DialogueChoice{text="Volveré más tarde"});
                var si=new DialogueNode{id="aceptar"};si.lines.Add(acepta);asset.Nodes.Add(si);
            }
            bool hecho=!aplazable;
            dialogo.Begin(asset,voz);
            while(dialogo.IsRunning){if(dialogo.CurrentLine==acepta)hecho=true;yield return null;}
            conversando=false;
            Destroy(asset);
            if(hecho)terminar();
        }
        protected void Plano(string id,Transform objetivo,string linea)
        {
            GardenFountainLoop.ShowLandmark(gameObject,gato,Prefijo+id,objetivo,
                new Vector3(1.25f,1.25f,-2.05f),Vector3.up*.12f,linea);
        }
        sealed class Accion : PersistentInteractable
        {
            HistoriasDelArchivo historia;string id,verbo;float mantener;
            public void Configurar(HistoriasDelArchivo h,string clave,string nombre,float espera)
            {historia=h;id=clave;verbo=nombre;mantener=espera;SetRuntimeId(h.Prefijo+clave);SetRuntimePriority(4);}
            public override string Prompt=>verbo;
            public override float HoldSeconds=>mantener;
            public override Availability GetAvailability(Interactor actor,out string razon)
            {
                razon=null;
                return historia && Accesible && !historia.conversando && historia.Disponible(id) ? Availability.Ready : Availability.Hidden;
            }
            public override IInteractionSession Interact(Interactor actor)
            {
                if(GetAvailability(actor,out _)==Availability.Ready)historia.Usar(id);
                return null;
            }
        }
    }
}
