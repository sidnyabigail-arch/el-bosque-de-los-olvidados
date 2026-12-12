using System;
using System.IO;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Interaction
{
    [DefaultExecutionOrder(-10000)]
    public sealed class SandboxPassage : Interactable
    {
        [SerializeField] bool returnToValdara;
        [SerializeField] GameDatabase database;
        [SerializeField] SaveSystem saves;
        [SerializeField] CameraDirector director;
        static string campaignPath;
        static bool resetSandbox;
        bool travelling;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetTrip()
        {
            campaignPath = null;
            resetSandbox = false;
        }

        void Awake()
        {
            if (!returnToValdara || !resetSandbox) return;
            resetSandbox = false;
            GameState.Import(Array.Empty<string>(), Array.Empty<string>(), Array.Empty<string>(), Array.Empty<float>());
            Inventory.Import(Array.Empty<string>(), Array.Empty<int>());
            Notebook.Import(Array.Empty<string>(), Array.Empty<string>(), "", Array.Empty<string>(), Array.Empty<string>(), database.FindEvidence);
        }

        public override string Prompt => returnToValdara ? "Volver a la biblioteca de Valdara" : "Entrar al Sandbox";

        public override Availability GetAvailability(Interactor interactor, out string reason)
        {
            reason = null;
            if (travelling || !director.CanInspect || (returnToValdara && campaignPath == null))
                return Availability.Hidden;
            if (Application.CanStreamedLevelBeLoaded(returnToValdara ? "Valdara" : "Sandbox"))
                return Availability.Ready;
            reason = "Este lugar no está incluido en esta versión.";
            return Availability.Blocked;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready) return null;
            if (returnToValdara)
            {
                if (SaveSystem.LoadFile(campaignPath, "Valdara", database)) campaignPath = null;
                else Messages.Show("No se pudo cargar el regreso a Valdara.");
                return null;
            }

            int written = saves.SavesWritten;
            try { saves.RequestSave("Biblioteca de Valdara · antes del Sandbox"); }
            catch (Exception error) when (error is IOException || error is UnauthorizedAccessException)
            {
                Debug.LogWarning(error.Message);
                Messages.Show("No se pudo guardar Valdara. Intenta entrar de nuevo.");
                return null;
            }
            if (saves.SavesWritten == written) return null;

            var transit = SceneManager.LoadSceneAsync("Sandbox");
            if (transit == null) return null;
            travelling = true;
            campaignPath = saves.FilePath;
            resetSandbox = true;
            return null;
        }
    }
}
