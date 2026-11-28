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
            public string objective;
            public List<string> placeNames = new List<string>();
            public List<string> placeNotes = new List<string>();
            public Vector3 position;
            public float yaw;
            public string layout;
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
        [Tooltip("Versión del plano de la escena. Si una partida se guardó con otro, el gato reaparece en el último punto seguro cuyo hito se alcanzó.")]
        [SerializeField] string layout;
        [SerializeField] Fallback[] fallbacks = Array.Empty<Fallback>();

        // Sobrevive a la recarga de escena: el gato aparece en el punto guardado.
        static SaveData spawnAfterLoad;
        string pendingLabel;

        public string FilePath => Path.Combine(Application.persistentDataPath, fileName);
        public bool HasSave => File.Exists(FilePath);
        public bool SavePending => pendingLabel != null;
        public int SavesWritten { get; private set; }
        public string LastLabel { get; private set; }

        // Con el menú de pausa abierto cuenta el contexto de debajo: desde la pausa se guarda lo mismo que fuera (§12.5).
        bool IsSafe => director.IsCameraSafe && input.IsGameplayIgnoringPause && !director.CombatActive && !player.IsBusy && !player.IsLocked;

        void Start()
        {
            if (spawnAfterLoad == null) return;
            Transform fallback = (spawnAfterLoad.layout ?? "") == (layout ?? "") ? null : FallbackPoint();
            if (fallback != null)
            {
                player.Teleport(fallback.position, fallback.rotation);
                Messages.Show($"Partida cargada: {spawnAfterLoad.label}. El lugar cambió desde que guardaste: sigues en un punto seguro");
            }
            else
            {
                player.Teleport(spawnAfterLoad.position, Quaternion.Euler(0f, spawnAfterLoad.yaw, 0f));
                Messages.Show($"Partida cargada: {spawnAfterLoad.label}");
            }
            spawnAfterLoad = null;
        }

        void Update()
        {
            if (pendingLabel != null && IsSafe)
            {
                Write(pendingLabel);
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

        public void RequestSave(string label)
        {
            if (IsSafe)
            {
                Write(label);
                return;
            }
            pendingLabel = label;
            Messages.Show("Se guardará al terminar la acción en curso");
        }

        public bool Load()
        {
            if (!HasSave) return false;
            var data = JsonUtility.FromJson<SaveData>(File.ReadAllText(FilePath));
            GameState.Import(data.consumed, data.flags, data.valueKeys, data.values);
            Inventory.Import(data.itemIds, data.itemCounts);
            Notebook.Import(data.evidenceIds, data.evidenceWhere, data.objective, data.placeNames, data.placeNotes, database.FindEvidence);
            spawnAfterLoad = data;
            SceneManager.LoadScene(gameObject.scene.name);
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

        void Write(string label)
        {
            var data = new SaveData
            {
                label = label,
                objective = Notebook.Objective,
                position = player.transform.position,
                yaw = player.transform.eulerAngles.y,
                layout = layout,
            };
            GameState.Export(data.consumed, data.flags, data.valueKeys, data.values);
            Inventory.Export(data.itemIds, data.itemCounts);
            Notebook.Export(data.evidenceIds, data.evidenceWhere, data.placeNames, data.placeNotes);
            File.WriteAllText(FilePath, JsonUtility.ToJson(data, true));
            SavesWritten++;
            LastLabel = label;
            Messages.Show($"Partida guardada: {label}");
        }
    }
}
