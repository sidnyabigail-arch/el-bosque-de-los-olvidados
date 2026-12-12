using System.Collections;
using System.IO;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Un viaje entre dos escenas de la misma partida. Cada extremo guarda su punto de llegada. En Valdara el extremo es el arco
    /// de raíces bajo el árbol de Lira (con <see cref="GardenTransit"/>); en el Jardín, el poste de regreso, que deja al gato
    /// bajo ese mismo arco, mirando a la biblioteca. Antes de partir guarda en un punto seguro y al llegar actualiza la captura
    /// de destino, con la política de <see cref="RegionPassage"/> y sin escribir de más.
    /// </summary>
    public sealed class GardenPassage : PersistentInteractable
    {
        public const string Garden = "JardinUltimo";
        public const string Started = "jardin_expedicion_iniciada";
        public const string Map = "valdara.expedicion.jardin";
        public const string Sign = "jardin.expedicion.valdara";
        [SerializeField] Transform arrival;
        [SerializeField] CameraDirector director;
        [SerializeField] CatMotor cat;
        [SerializeField] bool returnToLibrary;
        [SerializeField] SaveSystem saves;
        static string entering;
        static int hearts;
        bool crossing;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ClearTransit() => entering = null;

        public override string Prompt => returnToLibrary ? "Volver al arco de Lira" : "Viajar al Jardín";
        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            reason = null;
            if (crossing || !director.CanInspect || !GameState.HasFlag(returnToLibrary ? Started : "nara_rutas_leidas")) return Availability.Hidden;
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) == Availability.Ready) StartCoroutine(Depart());
            return null;
        }

        // El Jardín se guardó antes sin componente de guardado en el poste: se busca en la escena si falta el enlace.
        SaveSystem Saves => saves ? saves : saves = FindAnyObjectByType<SaveSystem>();
        GardenTransit Transit => transit ? transit : transit = GetComponentInParent<GardenTransit>();
        GardenTransit transit;

        IEnumerator Depart()
        {
            crossing = true;
            var store = Saves;
            if (store)
            {
                // Misma política que RegionPassage: se guarda en un punto seguro y, si no se pudo, no se viaja.
                int previous = store.SavesWritten;
                try
                {
                    store.RequestSave("Antes de viajar · " + gameObject.scene.name);
                }
                catch (System.Exception error) when (error is IOException || error is System.UnauthorizedAccessException)
                {
                    crossing = false;
                    Debug.LogWarning("No se pudo guardar antes del viaje: " + error.Message);
                    Messages.Show("No se pudo guardar. Puedes volver a intentar el viaje desde aquí.");
                    yield break;
                }
                yield return null;
                if (store.SavesWritten == previous)
                {
                    crossing = false;
                    Messages.Show("Espera a que termine la acción antes de viajar.");
                    yield break;
                }
            }
            cat.Lock(this);
            try
            {
                // El arco se aviva mientras el gato lo mira (con movimiento reducido no hay avivado: solo el fundido).
                var arch = Transit;
                if (arch) yield return arch.Surge(.9f);
                for (float t = 0; t < .24f; t += Time.unscaledDeltaTime)
                {
                    director.OverlayFade = Mathf.SmoothStep(0, 1, t / .24f);
                    yield return null;
                }
                director.OverlayFade = 1;
                string destination = returnToLibrary ? "Valdara" : Garden;
                hearts = cat.GetComponent<Health>().Current;
                entering = destination;
                yield return SceneManager.LoadSceneAsync(destination);
            }
            finally
            {
                if (cat) cat.Unlock(this);
                if (director) director.OverlayFade = 0;
                crossing = false;
            }
        }

        IEnumerator Start()
        {
            if (entering != gameObject.scene.name) yield break;
            entering = null;
            if (returnToLibrary)
            {
                GameState.SetFlag(Started);
                Notebook.SetObjective(GardenFountainLoop.GuideText);
            }
            cat.Teleport(arrival.position, arrival.rotation);
            cat.GetComponent<Health>().Restore(hearts, 0);
            crossing = true;
            cat.Lock(this);
            director.OverlayFade = 1;
            var arch = Transit;
            if (arch) arch.StartSurged();
            try
            {
                yield return TravelArrival.Settle(cat, director, arrival);
                if (arch) StartCoroutine(arch.Settle(.8f));
                for (float t = 0; t < .26f; t += Time.unscaledDeltaTime)
                {
                    director.OverlayFade = Mathf.SmoothStep(1, 0, t / .26f);
                    yield return null;
                }
            }
            finally
            {
                if (director) director.OverlayFade = 0;
                if (cat) cat.Unlock(this);
                crossing = false;
            }
            // La captura de destino se actualiza al llegar, como en RegionPassage (una sola vez por viaje).
            var store = Saves;
            if (store) store.RequestSave("Llegada · " + gameObject.scene.name);
        }
    }
}
