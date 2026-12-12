using System.Linq;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string ValdaraDawnObjective = "Encuentra una prueba de dónde está la casa";

        /// <summary>Actualiza solamente los aldeanos, sus diálogos y el objetivo que deja el amanecer.</summary>
        public static string ApplyValdaraPeople()
        {
            Scene scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlaying)
                return "Abre Valdara en edición.";
            Transform world = GameObject.Find("Mundo").transform;
            ConfigureVillagePeople(world);
            foreach (var dialogue in new[] { MoraEntranceDialogue(), MoraPlazaDialogue(), BrumoDialogue() })
                AssetDatabase.SaveAssetIfDirty(dialogue);
            SetString(Object.FindAnyObjectByType<NightSequence>(), "dawnObjective", ValdaraDawnObjective);
            EditorSceneManager.MarkSceneDirty(scene);
            return EditorSceneManager.SaveScene(scene) ? "Aldeanos de Valdara preparados." : "Error al guardar Valdara.";
        }

        static void ConfigureVillagePeople(Transform world)
        {
            var player = Object.FindAnyObjectByType<PlayerInputReader>();
            // Los caminos se recorren en los dos sentidos. El banco queda a 2,25 m del eje de la calle de 2,6 m.
            var carpenter = world.Find("Brumo");
            Vector3 work = new Vector3(-17.2f, 0f, 5.5f);
            Transform bench = world.Find("Banco de trabajo de Brumo");
            bench.SetPositionAndRotation(work + Vector3.forward * .33f, Quaternion.identity);
            carpenter.SetPositionAndRotation(work, Quaternion.identity);
            Set(carpenter.GetComponent<NpcAnimator>(), "returnToStartYaw", p => p.boolValue = false);
            Routine(carpenter, VillageRoutine.Resident.Brumo, 4, 0f, 110f, player,
                new Vector3(-16f, 0f, 5.15f), work, new Vector3(-20.4f, 0f, 4.25f),
                new Vector3(-24.4f, 0f, 3.65f), new Vector3(-26.1f, 0f, 3.45f), new Vector3(-26.61f, 0f, 3.67f));
            SetRef(carpenter.GetComponent<VillageRoutine>(), "nightWindow", NightWindow(carpenter, new Vector3(-26.61f, 0f, 3.67f), "Ventana de la carpintería"));

            Transform mora = world.Find("Plaza/Mora (plaza)/Mora");
            Routine(mora, VillageRoutine.Resident.Mora, 1, -110f, 14f, player,
                new Vector3(5.8f, 0f, -.56f), mora.position, new Vector3(9.55f, 0f, -.34f), new Vector3(9.65f, 0f, 2.05f));
            SetRef(mora.GetComponent<VillageRoutine>(), "nightWindow", NightWindow(mora, new Vector3(9.65f, 0f, 2.05f), "Ventana de la casa comunal"));
            Transform elio = world.Find("Elio (tarde)");
            if (elio.GetComponent<NpcAnimator>() != null)
            {
                Routine(elio, VillageRoutine.Resident.Elio, 1, 200f, 200f, player,
                    elio.position + new Vector3(-1.15f, 0f, .1f), elio.position);
                SetRef(elio.GetComponent<VillageRoutine>(), "nightWindow", NightWindow(elio, elio.position, "Ventana de la casa de Elio"));
            }

            Talker[] villagers = world.GetComponentsInChildren<Talker>(true)
                .Where(t => t.Conversation != null && t.Conversation.name != "Mora_Patio").ToArray();
            foreach (var npc in villagers) SetString(npc, "reminder", ReminderFor(npc.Conversation.name));
            var hud = Object.FindAnyObjectByType<HudView>();
            var markers = hud.GetComponent<VillageTalkMarkers>();
            if (markers == null) markers = hud.gameObject.AddComponent<VillageTalkMarkers>();
            SetRefs(markers, "villagers", villagers);
            SetRef(markers, "worldCamera", Camera.main);
            SetRef(markers, "interactor", player.GetComponent<Interactor>());
        }

        static Light NightWindow(Transform actor, Vector3 at, string name)
        {
            var existing = actor.parent.Find(name);
            var light = existing ? existing.GetComponent<Light>() : new GameObject(name).AddComponent<Light>();
            light.transform.SetParent(actor.parent, true);
            light.transform.position = OnGround(at) + Vector3.up * 1.25f;
            light.type = LightType.Point;
            light.color = new Color(1f, .68f, .36f);
            light.range = 3.2f;
            light.intensity = .9f;
            light.enabled = false;
            return light;
        }

        static void Routine(Transform actor, VillageRoutine.Resident resident, int storyStop, float workYaw, float storyYaw,
            PlayerInputReader player, params Vector3[] path)
        {
            var routine = actor.GetComponent<VillageRoutine>();
            if (routine == null) routine = actor.gameObject.AddComponent<VillageRoutine>();
            Set(routine, "resident", p => p.enumValueIndex = (int)resident);
            SetInt(routine, "storyStop", storyStop);
            SetFloat(routine, "workYaw", workYaw);
            SetFloat(routine, "storyYaw", storyYaw);
            SetRef(routine, "player", player);
            Set(routine, "path", p =>
            {
                p.arraySize = path.Length;
                for (int i = 0; i < path.Length; i++) p.GetArrayElementAtIndex(i).vector3Value = OnGround(path[i]);
            });
        }

        static string ReminderFor(string dialogue) => dialogue switch
        {
            "Pip_Plaza" => "¿Has visto mi carrete por el camino?",
            "Pip_Camino" => "¡Sígueme! Es la cabaña del otro lado de la plaza.",
            "Pip_Casa" => "¡Hasta mañana!",
            "Pip_Puerta" => "Papá sigue dentro…",
            "Elio_Puerta" => "Pip debe de seguir en la plaza.",
            "Elio_Casa" => "Ya estamos los dos en casa.",
            _ => "Aquí estaré si me necesitas."
        };
    }
}
