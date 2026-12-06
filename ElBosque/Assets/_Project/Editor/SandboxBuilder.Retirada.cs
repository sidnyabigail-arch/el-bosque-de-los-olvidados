using System.Linq;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        public static string ApplyRetiradaSandbox()
        {
            var scene = SceneManager.GetActiveScene();
            if (EditorApplication.isPlaying || scene.path != ScenePath) return "Abre Sandbox fuera de Play.";
            var world = GameObject.Find("Mundo").transform;
            BuildSandboxRetreat(world, Object.FindAnyObjectByType<CatMotor>().transform,
                Object.FindAnyObjectByType<NightSequence>(), world.Find("Sector de Pip"));
            EditorSceneManager.MarkSceneDirty(scene);
            return EditorSceneManager.SaveScene(scene) ? "Retirada guardada en Sandbox." : "No se pudo guardar Sandbox.";
        }

        // El pozo es la referencia de la plaza desde todos sus accesos. El límite incluye la retirada por el este.
        static readonly Vector3 CentroRetiradaValdara = new Vector3(0f, 0f, 0f);
        const float RadioRetiradaValdara = 9.1f;

        public static void ApplyRetiradaDesdeLaPlaza()
        {
            var escena = SceneManager.GetActiveScene();
            if (escena.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición.");
            var corte = Object.FindObjectsByType<Cutscene>(FindObjectsInactive.Include)
                .Single(c => c.PersistentId == "valdara.corto_retirada");
            var plaza = corte.transform.parent.Find(NightSequence.RetreatPointName);
            plaza.position = CentroRetiradaValdara;
            SetFloat(corte, "nearDistance", RadioRetiradaValdara);
            EditorSceneManager.MarkSceneDirty(escena);
        }

        static void BuildSandboxRetreat(Transform world, Transform player, NightSequence night, Transform sector)
        {
            Remove(world, "Amanecer en el camino");
            BuildDawnRetreat(Group("Amanecer en el camino", world), Object.FindAnyObjectByType<DialogueRunner>(), player, night, sector, true);
        }

        static void BuildDawnRetreat(Transform group, DialogueRunner runner, Transform player, NightSequence night, Transform sector, bool sandbox = false)
        {
            var plaza = Group(NightSequence.RetreatPointName, group);
            plaza.position = sandbox ? new Vector3(-.8f, 0f, 4f) : CentroRetiradaValdara;
            // La cinta es una pieza del corto. Solo su nudo cambia de sitio con la mano.
            var wrist = player.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "RightHand");
            var mount = wrist != null ? wrist : player;
            const string ribbonMount = "Cinta de Pip en la mano";
            Remove(mount, ribbonMount);
            var holder = Group(ribbonMount, mount);
            holder.localScale = Vector3.one / Mathf.Max(.001f, Mathf.Abs(mount.lossyScale.x));
            if (wrist == null) holder.localPosition = new Vector3(.18f,.42f,.15f);
            var ribbon = Group("Nudo y cabos de la cinta",holder);
            var cloth = AssetDatabase.LoadAssetAtPath<GameObject>(Root + "/Art/CabanaHuesped/CintaDePip.fbx").GetComponentInChildren<MeshFilter>(true);
            ribbon.gameObject.AddComponent<MeshFilter>().sharedMesh = cloth.sharedMesh;
            var velvet = Mat("Seda ciruela de Pip",new Color(.27f,.078f,.39f));
            var seam = Mat("Orillo violeta de Pip",new Color(.49f,.23f,.63f));
            var knot = Mat("Nudo ciruela de Pip",new Color(.34f,.12f,.44f));
            ribbon.gameObject.AddComponent<MeshRenderer>().sharedMaterials = cloth.GetComponent<MeshRenderer>().sharedMaterials
                .Select(m=>m.name=="NudoVioleta" ? knot : m.name=="BordeDeLavanda" ? seam : velvet).ToArray();
            ribbon.gameObject.SetActive(false);

            var s = new CutsceneScript { VillageSky = false };
            var shot = s.Shot(0, "Se detiene y mira hacia donde estaba la casa", CutsceneFrame.Follow,
                new Vector3(-1.58f, 1.1f, -1.60f), new Vector3(.12f,.63f,.02f), 47, player);
            shot.blend = .32f;
            s.Turn(.10f, "Vuelve la cabeza al este", player, sector, .77f);
            s.Animate(1.0f, "Busca la cinta en su bolsa", player, "Usar");
            s.Piece(1.18f, "Sostiene el nudo violeta", ribbon, CutscenePieceAction.Show);
            var close = s.Shot(1.29f, "La cinta sigue con él", CutsceneFrame.Facing,
                new Vector3(.54f,.70f,.67f), new Vector3(.075f,.47f,.095f), 38f, player);
            close.blend = .26f;
            NightEvent(s, 2.05f, "Amanece en la plaza", night.LightDawn);
            var morning = s.Shot(2.97f, "La explanada bajo la luz del alba", CutsceneFrame.Follow,
                new Vector3(-1.72f,1.25f,-1.05f), new Vector3(.76f,.71f,.1f), 52f, player);
            morning.blend = .40f;
            s.Piece(3.32f, "Guarda la cinta", ribbon, CutscenePieceAction.Hide);
            s.Return(4.15f,.69f);
            var cut = AddCutscene(group, "La cinta al amanecer", (sandbox ? "sandbox" : "valdara") + ".corto_retirada",
                s, runner, player, "pip_desplazado", new[] { "amanecer" }, plaza, sandbox ? 1.8f : RadioRetiradaValdara, .12f);
            var gesture=cut.gameObject.AddComponent<DawnRibbonGesture>();
            Transform Bone(string id) => player.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name==id);
            SetRef(gesture,"film",cut);
            SetRef(gesture,"actor",player);
            SetRef(gesture,"upperArm",Bone("RightArm")); SetRef(gesture,"forearm",Bone("RightForeArm"));
            SetRef(gesture,"head",Bone("Head")); SetRef(gesture,"hand",wrist); SetRef(gesture,"knot",holder);
            UnityEventTools.AddPersistentListener(cut.Finished, night.FinishDawn);
            EditorUtility.SetDirty(cut);
        }
    }
}
