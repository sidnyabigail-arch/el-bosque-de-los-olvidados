using System.Collections;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Regions.Archive;
using UnityEngine;
using UnityEngine.SceneManagement;
using Paso = ElBosque.Mission.PuestoDePip.Paso;
using Arte = ElBosque.Mission.PuestoDePipArte;

namespace ElBosque.Mission
{
    public sealed class PuestoDePipMontaje : MonoBehaviour
    {
        Transform pip, viejo, montado;
        readonly Transform[] marcas = new Transform[2];
        readonly Transform[] sitios = new Transform[2];
        Transform taller;
        DialogueRunner dialogo;
        bool hablando;
        Paso anterior;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Registrar()
        {
            SceneManager.sceneLoaded -= Instalar;
            SceneManager.sceneLoaded += Instalar;
        }

        static void Instalar(Scene escena, LoadSceneMode modo)
        {
            if (escena.name != "Valdara" || !GameState.Reached(ArchiveExpedition.Rescued)) return;
            foreach (var raiz in escena.GetRootGameObjects())
                if (raiz.GetComponent<PuestoDePipMontaje>()) return;
            var host = new GameObject("El puesto de flores de Pip");
            SceneManager.MoveGameObjectToScene(host, escena);
            host.AddComponent<PuestoDePipMontaje>();
        }

        void Start()
        {
            foreach (var estacion in FindObjectsByType<ArchiveStation>(FindObjectsInactive.Include))
            {
                if (estacion.gameObject.scene == gameObject.scene && estacion.PersistentId == "subbosque.familia_en_valdara")
                {
                    pip = estacion.transform.parent.Find("Pip · archivo");
                    break;
                }
            }
            dialogo = FindAnyObjectByType<DialogueRunner>();
            if (!pip || !dialogo) { Debug.LogError("Faltan Pip o su conversación en el altillo de Brumo."); return; }
            Accion(pip, "pip_puesto.charlar", 0, new Vector3(0,.44f,.15f));
            taller = Ancla("El puesto viejo", Arte.PuestoViejo, Arte.GiroPuestoViejo);
            Accion(taller,"pip_puesto.reparar",-1,new Vector3(0,.44f,.65f));
            for (int n = 0; n < sitios.Length; n++)
            {
                var lugar = Arte.Lugares[n];
                sitios[n] = Ancla(lugar.nombre,lugar.posicion,lugar.giroY);
                Accion(sitios[n],"pip_puesto.lugar_" + (n+1),n+1,new Vector3(0,.44f,.65f));
            }
            PuestoDePip.Cambio += Actualizar;
            Actualizar();
        }

        Transform Ancla(string nombre, Vector3 posicion, float giro)
        {
            var t = new GameObject(nombre).transform;
            t.SetParent(transform,false);
            t.SetPositionAndRotation(posicion,Quaternion.Euler(0,giro,0));
            return t;
        }

        void Accion(Transform padre, string id, int indice, Vector3 local)
        {
            var t = new GameObject(id).transform;
            t.SetParent(padre,false);
            t.localPosition = local;
            t.gameObject.AddComponent<Estacion>().Configurar(this,id,indice);
        }

        static void Retirar(ref Transform pieza)
        {
            if (!pieza) return;
            pieza.gameObject.SetActive(false);
            Destroy(pieza.gameObject);
            pieza = null;
        }

        void Actualizar()
        {
            Paso paso = PuestoDePip.Actual;
            bool necesitaViejo = paso == Paso.Ofrecer || paso == Paso.Reparar || paso == Paso.Elegir;
            bool recto = paso == Paso.Elegir;
            if (!necesitaViejo || (recto && anterior != Paso.Elegir)) Retirar(ref viejo);
            if (necesitaViejo && !viejo)
                viejo = Arte.Construir(taller, recto ? Arte.Estado.Arreglado : Arte.Estado.Roto);
            for (int i = 0; i < sitios.Length; i++)
            {
                if (!recto) Retirar(ref marcas[i]);
                else if (!marcas[i]) marcas[i] = Arte.MarcaDeLugar(sitios[i],i+1);
            }
            if (PuestoDePip.LugarElegido != 0 && !montado)
                montado = Arte.Construir(sitios[PuestoDePip.LugarElegido-1],Arte.Estado.Montado);
            anterior = paso;
        }

        IEnumerator Conversar()
        {
            hablando = true;
            var paso = PuestoDePip.Actual;
            var texto = paso == Paso.Ofrecer ? PuestoDePipDialogos.Oferta()
                : paso == Paso.Cerrar ? PuestoDePipDialogos.Cierre(GameState.Reached(ArchiveExpedition.RibbonGiven),PuestoDePip.LugarElegido)
                : PuestoDePipDialogos.Recordatorio();
            dialogo.Begin(texto,PuestoDePipDialogos.Hablante);
            var acepta = paso == Paso.Ofrecer ? texto.Find(PuestoDePipDialogos.AceptaOferta) : null;
            bool aceptada = false;
            while (dialogo.IsRunning)
            {
                if (acepta != null && acepta.lines.Contains(dialogo.CurrentLine)) aceptada = true;
                yield return null;
            }
            if (aceptada) PuestoDePip.Aceptar();
            if (paso == Paso.Cerrar) PuestoDePip.CerrarHistoria();
            hablando = false;
        }

        void OnDestroy()
        {
            PuestoDePip.Cambio -= Actualizar;
        }

        sealed class Estacion : PersistentInteractable
        {
            PuestoDePipMontaje m;
            int indice;
            public void Configurar(PuestoDePipMontaje montaje,string id,int lugar)
            {
                m = montaje;
                indice = lugar;
                SetRuntimeId(id);
                SetRuntimePriority(lugar == 0 ? 3 : 4);
            }
            public override string Prompt => indice == 0 ? "Hablar con Pip de su puesto"
                : indice < 0 ? "Enderezar el puesto de flores" : "Montar el puesto · " + Arte.Lugares[indice-1].nombre;
            public override float HoldSeconds => indice < 0 ? .7f : 0f;
            public override Availability GetAvailability(Interactor actor,out string reason)
            {
                reason = null;
                if (!m || !m.dialogo || m.hablando || m.dialogo.IsRunning || Cutscene.AnyPlaying)
                    return Availability.Hidden;
                var paso = PuestoDePip.Actual;
                bool activa = indice == 0 ? paso != Paso.Terminado && paso != Paso.NoDisponible
                    : indice < 0 ? paso == Paso.Reparar : paso == Paso.Elegir;
                return activa ? Availability.Ready : Availability.Hidden;
            }
            public override IInteractionSession Interact(Interactor actor)
            {
                if (GetAvailability(actor,out _) != Availability.Ready) return null;
                if (indice == 0) m.StartCoroutine(m.Conversar());
                else if (indice < 0)
                {
                    PuestoDePip.Reparar();
                    PuestoDePipGesto.Reparar(m.viejo);
                }
                else
                {
                    PuestoDePip.Elegir(indice);
                    m.StartCoroutine(PuestoDePipGesto.Colocar(m.montado, actor ? actor.transform : null));
                }
                return null;
            }
        }
    }
}
