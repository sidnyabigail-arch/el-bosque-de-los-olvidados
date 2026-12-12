using System.Collections;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.SceneManagement;
using ElBosque.UI;

namespace ElBosque.Interaction
{
    /// <summary>Extremos de un viaje de campaña. La carga de partida conserva su propio punto y nunca inventa un
    /// viaje.</summary>
    public sealed class RegionPassage : PersistentInteractable
    {
        [SerializeField]
        string caption, destinationScene, destinationId, required, alsoRequired, arrivingFlag;
        [SerializeField]
        Transform arrival;
        [SerializeField]
        GameDatabase database;
        [SerializeField]
        SaveSystem saves;
        [SerializeField]
        string lockReason;
        [SerializeField]
        CameraDirector director;
        [SerializeField]
        CatMotor cat;
        static string incomingScene, incomingStation;
        static int incomingHearts;
        static string fallbackPath, fallbackScene;
        static GameDatabase fallbackDatabase;
        static bool returningToSafety;
        bool busy;
        Vector3? rescueEdge;

        // En el borde donde acaba de caer el gato, una pulsación para trepar
        // puede enfocar el barco. El HUD ya explica las acciones mantenidas.
        internal void RequireHoldAtRescueEdge(Vector3 edge)
        {
            bool watching = rescueEdge.HasValue;
            rescueEdge = edge;
            if (!watching) StartCoroutine(WatchRescueEdge());
        }

        IEnumerator WatchRescueEdge()
        {
            while (cat && rescueEdge.HasValue &&
                Vector3.ProjectOnPlane(cat.transform.position - rescueEdge.Value, Vector3.up).sqrMagnitude < .55f * .55f)
                yield return null;
            rescueEdge = null;
        }

        public override float HoldSeconds => rescueEdge.HasValue ? .65f : 0f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnPlay()
        {
            ClearTransit();
            returningToSafety = false;
            SceneManager.sceneLoaded -= ValidateArrival;
            SceneManager.sceneLoaded += ValidateArrival;
        }
        static void ClearTransit()
        {
            incomingScene = null;
            incomingStation = null;
        }
        static void ValidateArrival(Scene loaded, LoadSceneMode mode)
        {
            if (loaded.name != incomingScene)
                return;
            int matches = 0;
            foreach (var root in loaded.GetRootGameObjects())
                foreach (var endpoint in root.GetComponentsInChildren<RegionPassage>(false))
                    if (endpoint.PersistentId == incomingStation && endpoint.arrival)
                        matches++;
            if (matches == 1)
                return;
            ClearTransit();
            returningToSafety = true;
            Debug.LogWarning("El camino no tiene un punto de llegada único en " + loaded.name);
            if (!SaveSystem.LoadFile(fallbackPath, fallbackScene, fallbackDatabase))
            {
                // Los archivos dañados no dejan al gato en un punto inventado. La escena de origen
                // se vuelve a abrir en su entrada de juego y la señal de retorno sigue disponible.
                SceneManager.LoadScene(fallbackScene);
            }
        }

        public override string Prompt => caption;
        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            reason = null;
            if (busy || !director.CanInspect || !GameState.Reached(required))
                return Availability.Hidden;
            if (!string.IsNullOrEmpty(alsoRequired) && !GameState.Reached(alsoRequired))
            {
                reason = lockReason;
                return Availability.Blocked;
            }
            if (Application.CanStreamedLevelBeLoaded(destinationScene))
                return Availability.Ready;
            reason = "Este camino todavía no está abierto.";
            return Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) == Availability.Ready && incomingStation == null)
                StartCoroutine(Depart());
            return null;
        }

        IEnumerator Depart()
        {
            busy = true;
            fallbackPath = saves.FilePath;
            fallbackScene = gameObject.scene.name;
            fallbackDatabase = database;
            int previous = saves.SavesWritten;
            try
            {
                saves.RequestSave("Antes de viajar · " + gameObject.scene.name);
            }
            catch (System.Exception error)
                when (error is System.IO.IOException || error is System.UnauthorizedAccessException)
            {
                busy = false;
                Debug.LogWarning("No se pudo guardar antes del viaje: " + error.Message);
                Messages.Show("No se pudo guardar. Puedes volver a intentar el viaje desde este poste.");
                yield break;
            }
            yield return null;
            if (saves.SavesWritten == previous)
            {
                busy = false;
                Messages.Show("Espera a que termine la acción antes de viajar.");
                yield break;
            }
            cat.Lock(this);
            try
            {
                for (float t = 0; t < .24f; t += Time.unscaledDeltaTime)
                {
                    director.OverlayFade = Mathf.SmoothStep(0, 1, t / .24f);
                    yield return null;
                }
                director.OverlayFade = 1;
                incomingScene = destinationScene;
                incomingStation = destinationId;
                incomingHearts = cat.GetComponent<Health>().Current;
                AsyncOperation travel = null;
                try
                {
                    travel = SceneManager.LoadSceneAsync(destinationScene);
                }
                catch (System.Exception error)
                {
                    Debug.LogException(error);
                }
                if (travel == null)
                {
                    ClearTransit();
                    yield break;
                }
                yield return travel;
            }
            finally
            {
                if (cat)
                    cat.Unlock(this);
                if (director)
                    director.OverlayFade = 0;
                busy = false;
            }
        }

        IEnumerator Start()
        {
            if (returningToSafety && gameObject.scene.name == fallbackScene)
            {
                returningToSafety = false;
                yield return null;
                Messages.Show("La ruta de llegada está cerrada. Has vuelto al lado seguro del camino.");
            }
            if (incomingScene != gameObject.scene.name || incomingStation != PersistentId)
                yield break;
            ClearTransit();
            if (!string.IsNullOrEmpty(arrivingFlag))
                GameState.SetFlag(arrivingFlag);
            cat.Teleport(arrival.position, arrival.rotation);
            cat.GetComponent<Health>().Restore(incomingHearts, 0);
            busy = true;
            cat.Lock(this);
            director.OverlayFade = 1;
            try
            {
                yield return TravelArrival.Settle(cat, director, arrival);
                for (float t = 0; t < .25f; t += Time.unscaledDeltaTime)
                {
                    director.OverlayFade = Mathf.SmoothStep(1, 0, t / .25f);
                    yield return null;
                }
            }
            finally
            {
                if (cat)
                    cat.Unlock(this);
                if (director)
                    director.OverlayFade = 0;
                busy = false;
            }
            saves.RequestSave("Llegada · " + gameObject.scene.name);
        }
    }
}
