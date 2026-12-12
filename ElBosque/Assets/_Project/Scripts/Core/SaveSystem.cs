using System;
using System.Collections.Generic;
using System.IO;
using ElBosque.Cameras;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Core
{
    /// <summary>
    /// Guardado y carga (§12.1, §12.5). Se guarda el estado de misión completo y un punto seguro, nunca
    /// una cámara a medias: al cargar se recarga la escena con el estado restaurado y cada sistema
    /// resuelve su aspecto en su arranque. Un guardado pedido durante una acción en curso se hace al
    /// llegar al siguiente estado seguro y se avisa.
    /// </summary>
    public class SaveSystem : MonoBehaviour
    {
        [Serializable]
        class SaveData
        {
            public string label;
            public List<string> consumed = new List<string>();
            public List<string> flags = new List<string>();
            public List<string> valueKeys = new List<string>();
            public List<float> values = new List<float>();
            public List<string> itemIds = new List<string>();
            public List<int> itemCounts = new List<int>();
            public List<string> evidenceIds = new List<string>();
            public List<string> evidenceWhere = new List<string>();
            public List<string> unreadEvidence = new List<string>();
            public List<string> unreadPlaces = new List<string>();
            public string objective;
            public List<string> placeNames = new List<string>();
            public List<string> placeNotes = new List<string>();
            public Vector3 position;
            public float yaw;
            public string zonaDeVuelta;
            public string layout;
            public string scene;
            public int hearts;
        }

        /// <summary>Punto seguro para una partida guardada con otro plano: vale si se alcanzó su hito.</summary>
        [Serializable]
        public class Fallback
        {
            public string flag;
            public Transform point;
        }

        [SerializeField] GameDatabase database;
        [SerializeField] CatMotor player;
        [SerializeField] CameraDirector director;
        [SerializeField] PlayerInputReader input;
        [SerializeField] string fileName = "sandbox_guardado.json";
        [Tooltip("Escena de los guardados anteriores a los viajes entre regiones. Vacío = la escena actual.")]
        [SerializeField] string legacyScene;
        [SerializeField] string campaignFlag, standaloneFile;
        [Tooltip("Versión del plano de la escena. Si una partida se guardó con otro, el gato reaparece en el último punto seguro cuyo hito se alcanzó.")]
        [SerializeField] string layout;
        [SerializeField] Fallback[] fallbacks = Array.Empty<Fallback>();

        // Sobrevive a la recarga de escena: el gato aparece en el punto guardado.
        static SaveData spawnAfterLoad;
        string pendingLabel;
        string pendingConfirmation;

        string SaveDirectory =>
#if BOSQUE_PRUEBAS_PLAZA
            ElBosque.DevTools.PlazaTestRoutes.Active ? ElBosque.DevTools.PlazaTestRoutes.SaveDirectory :
#endif
            Application.persistentDataPath;
        public string FilePath => Path.Combine(SaveDirectory,
            !string.IsNullOrEmpty(standaloneFile) && !GameState.HasFlag(campaignFlag) ? standaloneFile : fileName);
        public bool HasSave => File.Exists(FilePath);
        public bool SavePending => pendingLabel != null;
        public int SavesWritten { get; private set; }
        public string LastLabel { get; private set; }

        // Solo los mapas que registran una cota de rescate tienen este límite. Hay
        // interiores válidos bajo el origen en otras escenas, incluida Valdara.
        float lowestFloor = float.NegativeInfinity;
        Func<Vector3, Vector3> safeLanding;

        internal void SetFallRecovery(float floor, Func<Vector3, Vector3> landing)
        {
            lowestFloor = floor;
            safeLanding = landing;
        }

        bool OutsideFloor(Vector3 feet) => safeLanding != null && feet.y < lowestFloor;

        // Con el menú de pausa abierto cuenta el contexto de debajo: desde la pausa se guarda lo mismo que fuera (§12.5).
        bool IsSafe => director.IsCameraSafe && input.IsGameplayIgnoringPause && !director.CombatActive && !player.IsBusy && !player.IsLocked
            && !OutsideFloor(player.transform.position);

        void Start()
        {
            if (spawnAfterLoad == null) return;
            Transform fallback = (spawnAfterLoad.layout ?? "") == (layout ?? "") ? null : FallbackPoint();
            bool recover = fallback == null && OutsideFloor(spawnAfterLoad.position);
            if (recover)
            {
                player.Teleport(safeLanding(spawnAfterLoad.position), Quaternion.Euler(0f, spawnAfterLoad.yaw, 0f));
                Messages.Show("Partida recuperada. Vuelves a suelo firme con tus hallazgos.");
            }
            else if (fallback != null)
            {
                player.Teleport(fallback.position, fallback.rotation);
                Messages.Show($"Partida cargada: {spawnAfterLoad.label}. El lugar cambió desde que guardaste: sigues en un punto seguro");
            }
            else
            {
                player.Teleport(spawnAfterLoad.position, Quaternion.Euler(0f, spawnAfterLoad.yaw, 0f));
                Messages.Show($"Partida cargada: {spawnAfterLoad.label}");
            }
            director.EncuadrarPosicionGuardada(!recover && fallback == null ? spawnAfterLoad.zonaDeVuelta : null);
            if (spawnAfterLoad.hearts > 0 && player.TryGetComponent<ElBosque.Combat.Health>(out var health))
                health.Restore(spawnAfterLoad.hearts,0);
#if BOSQUE_PRUEBAS_PLAZA
            ElBosque.DevTools.PlazaTestRoutes.SeedSlotOnArrival(gameObject.scene.name,FilePath);
#endif
            spawnAfterLoad = null;
        }

        void Update()
        {
            if (safeLanding != null && OutsideFloor(player.transform.position))
            {
                player.Teleport(safeLanding(player.transform.position), player.transform.rotation);
                director.RestoreTravelView();
                Messages.Show("Has vuelto a suelo firme.");
            }
            if (pendingLabel != null && IsSafe)
            {
                Write(pendingLabel, pendingConfirmation);
                pendingConfirmation = null;
                pendingLabel = null;
            }
#if UNITY_EDITOR || DEBUG
            // Atajos de desarrollo. El jugador guarda y carga desde el menú de pausa (UI/PauseMenuView).
            var keyboard = UnityEngine.InputSystem.Keyboard.current;
            if (keyboard == null) return;
            if (keyboard.f5Key.wasPressedThisFrame) RequestSave("Guardado manual");
            if (keyboard.f9Key.wasPressedThisFrame) Load();
#endif
        }

        public void RequestSave(string label) => RequestSave(label, null);

        public void RequestSave(string label, string confirmation)
        {
            if (IsSafe)
            {
                Write(label, confirmation);
                return;
            }
            pendingLabel = label;
            pendingConfirmation = confirmation;
            Messages.Show("Se guardará al terminar la acción en curso");
        }

        public bool Load() => LoadFile(FilePath, string.IsNullOrEmpty(legacyScene) ? gameObject.scene.name : legacyScene, database);

        // Se restaura el estado antes de activar la escena. Así sus actores y objetos leen las marcas en Awake.
        public static bool LoadFile(string path, string legacyDestination, GameDatabase database)
        {
            if (!database || !File.Exists(path)) return false;
            SaveData data;
            try
            {
                data = JsonUtility.FromJson<SaveData>(File.ReadAllText(path));
            }
            catch (Exception error) when (error is IOException || error is UnauthorizedAccessException || error is ArgumentException)
            {
                return false;
            }
            if (data == null || string.IsNullOrEmpty(data.label)) return false;
            string destination = string.IsNullOrEmpty(data.scene) ? legacyDestination : data.scene;
            if (!Application.CanStreamedLevelBeLoaded(destination)) return false;
            GameState.Import(data.consumed ?? new(), data.flags ?? new(), data.valueKeys ?? new(), data.values ?? new());
            Inventory.Import(data.itemIds ?? new(), data.itemCounts ?? new());
            Notebook.Import(data.evidenceIds ?? new(), data.evidenceWhere ?? new(), data.objective,
                data.placeNames ?? new(), data.placeNotes ?? new(), database.FindEvidence, data.unreadEvidence, data.unreadPlaces);
            // Las partidas de campaña anteriores al croquis ya vivieron el prólogo.
            if (destination == "Valdara" || (destination != "Sandbox" &&
                (GameState.HasFlag(ElBosque.Interaction.GardenPassage.Started) || GameState.HasFlag(ElBosque.Mission.SwampInvestigation.Started)
                    || GameState.HasFlag("sumergida_llegada") || GameState.HasFlag("cumbres_llegada"))))
                database.RecordTravelKeepsakes();
            spawnAfterLoad = data;
            SceneManager.LoadScene(destination);
            return true;
        }

        Transform FallbackPoint()
        {
            Transform best = null;
            foreach (Fallback entry in fallbacks)
                if (entry.point != null && (string.IsNullOrEmpty(entry.flag) || GameState.Reached(entry.flag))) best = entry.point;
            return best;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => spawnAfterLoad = null;

        public void DeleteSave()
        {
            if (HasSave) File.Delete(FilePath);
        }

        SaveData Capture(string label)
        {
            var data = new SaveData
            {
                label = label,
                objective = Notebook.Objective,
                position = player.transform.position,
                yaw = player.transform.eulerAngles.y,
                zonaDeVuelta = director.Target == CameraDirector.Mode.Ter ? director.Ter.ZonaDeVuelta : null,
                layout = layout,
                scene = gameObject.scene.name,
                hearts = player.TryGetComponent<ElBosque.Combat.Health>(out var health) ? health.Current : 0,
            };
            GameState.Export(data.consumed, data.flags, data.valueKeys, data.values);
            Inventory.Export(data.itemIds, data.itemCounts);
            Notebook.Export(data.evidenceIds, data.evidenceWhere, data.placeNames, data.placeNotes, data.unreadEvidence, data.unreadPlaces);
            return data;
        }

#if BOSQUE_PRUEBAS_PLAZA
        internal void WritePlazaReturn(string path) =>
            File.WriteAllText(path, JsonUtility.ToJson(Capture("Regreso a los puestos de Valdara"), true));
#endif

        void Write(string label, string confirmation)
        {
            File.WriteAllText(FilePath, JsonUtility.ToJson(Capture(label), true));
            SavesWritten++;
            LastLabel = label;
            if (confirmation != string.Empty) Messages.Show(confirmation ?? $"Partida guardada: {label}");
        }
    }
}
