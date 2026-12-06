using System.Collections;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Interaction
{
    /// <summary>Un viaje entre dos escenas de la misma partida. Cada extremo guarda su punto de llegada.</summary>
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
        static string entering;
        static int hearts;
        bool crossing;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ClearTransit() => entering = null;

        public override string Prompt => returnToLibrary ? "Volver a la biblioteca de Lira" : "Viajar al Jardín del Último Atardecer";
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

        IEnumerator Depart()
        {
            crossing = true;
            cat.Lock(this);
            try
            {
                for (float t = 0; t < .24f; t += Time.deltaTime)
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
            try
            {
                yield return null;
                yield return null;
                while (!director.IsCameraSafe) yield return null;
                for (float t = 0; t < .26f; t += Time.deltaTime)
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
        }
    }
}
