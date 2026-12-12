using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string PipMemory = "El comedor del eco (C02.04)";
        const string PipRim = "Ranura de la cerradura (C02.04)";

        [MenuItem("El Bosque/Valdara/Cerradura de Pip y pliegue de la casa (C02.04–05)")]
        public static void ApplyPipKeyholeMenu() => Debug.Log(ApplyPipKeyhole());

        public static string ApplyPipKeyhole()
        {
            var scene = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || scene.path != ValdaraPath || !scene.isLoaded)
                throw new InvalidOperationException("Abre Valdara en edición para preparar la cerradura.");
            var roots = scene.GetRootGameObjects();
            Transform world = roots.Single(root => root.name == "Mundo").transform;
            Transform sector = world.Find("Sector de Pip");
            var cut = world.GetComponentsInChildren<Cutscene>(true).Single(c => c.PersistentId == "valdara.corto_casa_plegada");
            if (!sector || !world.Find("Elio (tarde)/Visual") || !sector.Find("Pip/Visual") ||
                roots.SelectMany(r => r.GetComponentsInChildren<CatMotor>(true)).Count() != 1 ||
                cut.Steps.Count(s => s.kind == CutsceneStepKind.Shot && s.start == 0f) != 1 ||
                cut.Steps.Count(s => s.kind == CutsceneStepKind.Shot && s.start > 0f && s.start < 3f) != 1)
                throw new InvalidOperationException("Faltan los actores o los dos planos del pliegue de Valdara.");

            Undo.IncrementCurrentGroup();
            int group = Undo.GetCurrentGroup();
            Undo.RegisterFullObjectHierarchyUndo(sector.gameObject, "Cerradura y comedor de Pip");
            Undo.RegisterCompleteObjectUndo(cut, "Encuadre y entrada de Elio");
            try
            {
                BuildPipKeyhole(sector);
                ApplyPliegueConElio();
                EditorSceneManager.MarkSceneDirty(scene);
                Undo.CollapseUndoOperations(group);
            }
            catch
            {
                Undo.RevertAllDownToGroup(group);
                throw;
            }
            return "Cerradura, comedor y pliegue preparados en Valdara. La escena sigue sin guardar.";
        }

        static void BuildPipKeyhole(Transform sector)
        {
            Transform Need(Transform parent, string path) => parent.Find(path) ??
                throw new InvalidOperationException("Falta " + path + " en " + parent.name);
            Transform visual = Need(sector, "Casa de Pip/Casa (visual)");
            Transform frame = Need(visual, "Puerta de Pip");
            var point = frame.GetComponent<InspectionPoint>();
            if (!point || point.PersistentId != "valdara.cerradura_pip")
                throw new InvalidOperationException("La puerta carece de la inspección de Pip.");
            var director = new SerializedObject(point).FindProperty("director").objectReferenceValue as CameraDirector;
            var pip = Need(sector, "Pip/Visual").GetComponent<Animator>();
            if (!director || !pip || !pip.runtimeAnimatorController ||
                !pip.runtimeAnimatorController.animationClips.Any(c => c && c.name == "Hablar"))
                throw new InvalidOperationException("Falta la cámara de inspección o el modelo animado de Pip.");

            var originals = new[] { Need(visual, "Mesa"), Need(visual, "Vela inmóvil"), Need(visual, "Copia de Pip") };
            var panels = new[] { Need(frame, "Panel alto"), Need(frame, "Panel bajo"), Need(frame, "Larguero izq."), Need(frame, "Larguero der.") };
            var actor = Need(frame, "Punto del gato (cerradura)");
            Material Load(string name) => AssetDatabase.LoadAssetAtPath<Material>($"{MaterialFolder}/{name}.mat")
                ?? throw new InvalidOperationException("Falta el material del comedor " + name);
            Material wood = Load("Madera de Pip"), dark = Load("Puerta"), brass = Load("Cobre viejo del cierre"),
                bronze = Load("Bronce"), ink = Load("Tinta de la hoja"), linen = Load("Hilo crema de las puntadas"),
                glaze = Load("Pintura verde"), wax = Load("Mora crema"), glow = Load("Llama del farol de Elio"),
                core = Load("Conexión blanca");
            string[] requiredBones = { "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "LeftFoot", "RightFoot",
                                       "RightArm", "RightForeArm", "RightHand" };
            var skeleton = pip.GetComponentsInChildren<Transform>(true);
            foreach (string name in requiredBones)
                if (skeleton.Count(b => b.name == name) != 1)
                    throw new InvalidOperationException("Revisa el esqueleto de Pip. Falta un hueso único " + name);

            // El menú solo reemplaza sus propias piezas. Los nodos de la maqueta siguen
            // disponibles para los pasos guardados del pliegue y para el constructor base.
            Remove(visual, PipMemory);
            foreach (Transform old in originals) old.gameObject.SetActive(false);
            foreach (Transform panel in panels) Remove(panel, PipRim);
            var room = Group(PipMemory, visual);
            room.gameObject.SetActive(false);
            var echo = frame.GetComponent<PipKeyhole>() ?? frame.gameObject.AddComponent<PipKeyhole>();
            SetRef(echo, "room", room.gameObject);
            SetRef(echo, "director", director);

            // La inspección conserva el punto de interacción y los ojos reales del gato.
            // Las cuatro piezas se llevan el reborde al plegarse. La abertura atraviesa
            // 7 cm de madera a 35 cm de los ojos al inclinarse.
            actor.localPosition = new Vector3(0f, 0f, -.8f);
            Transform focus = frame.Find("Mirada al comedor") ?? Group("Mirada al comedor", frame);
            focus.localPosition = new Vector3(0f, .529f, 1.46f);
            SetRef(point, "subject", focus);
            SetFloat(point, "lean", .25f);
            SetFloat(point, "fieldOfView", 34f);
            SetFloat(point, "yawLimit", 1.6f);
            Set(point, "pitchLimits", p => p.vector2Value = new Vector2(-1.2f, 1.2f));
            SetString(point, "body", "La llama no tiembla. Alguien con la cara de Pip apoya la mano en el mismo sitio y repite «Ya estoy en casa».");

            void Board(Transform parent, string name, Vector3 position, Vector3 size, Material material, float angle = 0f) =>
                Part(PrimitiveType.Cube, name, parent, position, size, material, Quaternion.Euler(0f, angle, 0f));
            void Round(Transform parent, string name, Vector3 position, Vector3 size, Material material) =>
                Part(PrimitiveType.Sphere, name, parent, position, size, material);
            void Disk(Transform parent, string name, Vector3 position, float diameter, float height, Material material) =>
                Part(PrimitiveType.Cylinder, name, parent, position, new Vector3(diameter, height * .5f, diameter), material);

            for (int i = 0; i < panels.Length; ++i)
            {
                var rim = Group(PipRim, frame);
                bool horizontal = i < 2;
                float side = i == 0 || i == 3 ? 1f : -1f;
                Board(rim, "Canto de nogal", horizontal ? new Vector3(0, i == 0 ? .673f : .372f, 0) : new Vector3(.139f * side, .525f, 0),
                    horizontal ? new Vector3(.301f, i == 0 ? .096f : .106f, .07f) : new Vector3(.024f, .201f, .07f), dark);
                Board(rim, "Bisel claro", horizontal ? new Vector3(0, .525f + side * .106f, -.037f) : new Vector3(.133f * side, .525f, -.037f),
                    horizontal ? new Vector3(.29f, .011f, .006f) : new Vector3(.011f, .201f, .006f), wood);
                if (horizontal)
                {
                    Board(rim, "Filete de cobre", new Vector3(0, .525f + side * .122f, -.037f), new Vector3(.29f, .004f, .006f), brass);
                    foreach (float x in new[] { -.128f, .128f })
                        Round(rim, "Remache", new Vector3(x, .525f + side * .122f, -.042f), new Vector3(.011f, .011f, .006f), bronze);
                }
                rim.SetParent(panels[i], true);
            }

            // Ramal visual de Pip. Ninguna copia de Talker, ScriptedWalk, colisión,
            // farol o lógica de misión. El controlador y los materiales siguen compartidos.
            var seat = Group("El eco de Pip", room);
            seat.SetLocalPositionAndRotation(new Vector3(-.012f, .12f, .07f), Quaternion.Euler(0, 180, 0));
            var model = UnityEngine.Object.Instantiate(pip, seat, false);
            model.name = "Visual";
            model.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            var bones = model.GetComponentsInChildren<Transform>(true);
            Transform Bone(string name) => bones.Single(b => b.name == name);
            Transform wrist = Bone("RightHand"), arm = Bone("RightArm");
            var reel = NpcPart(seat, "Carrete");
            if (reel) reel.SetActive(false);
            model.gameObject.SetActive(true);
            model.applyRootMotion = false;
            model.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            SetRef(echo, "echo", model);
            SetRef(echo, "arm", arm);
            SetRef(echo, "elbow", Bone("RightForeArm"));
            SetRef(echo, "wrist", wrist);
            SetRefs(echo, "thighs", Bone("LeftUpLeg"), Bone("RightUpLeg"));
            SetRefs(echo, "knees", Bone("LeftLeg"), Bone("RightLeg"));
            SetRefs(echo, "feet", Bone("LeftFoot"), Bone("RightFoot"));
            Remove(wrist, "Farol de mano");
            Transform place = Group("Lugar de la mano", seat);
            place.localPosition = new Vector3(Mathf.Sign(seat.InverseTransformPoint(arm.position).x) * .089f, .232f, .098f);
            SetRef(echo, "place", place);

            Board(room, "Banco", new Vector3(0, .204f, .10f), new Vector3(.56f, .036f, .20f), dark);
            Board(room, "Respaldo", new Vector3(0, .34f, .215f), new Vector3(.52f, .24f, .032f), wood);
            Board(room, "Tablero", new Vector3(0, .30f, -.245f), new Vector3(.99f, .036f, .49f), wood);
            Board(room, "Canto de la mesa", new Vector3(0, .269f, -.465f), new Vector3(.97f, .048f, .036f), dark);
            foreach (float x in new[] { -.417f, .417f })
                Board(room, "Pata de la mesa", new Vector3(x, .155f, -.41f), new Vector3(.048f, .25f, .048f), dark);
            Board(room, "Camino de lino", new Vector3(.18f, .320f, -.245f), new Vector3(.16f, .003f, .491f), linen);
            Board(room, "Caída del paño", new Vector3(.18f, .254f, -.493f), new Vector3(.16f, .136f, .004f), linen);
            Board(room, "Cenefa", new Vector3(.18f, .208f, -.496f), new Vector3(.16f, .012f, .002f), glaze);
            Disk(room, "Platillo", new Vector3(.179f, .326f, -.232f), .168f, .009f, wax);
            Disk(room, "Taza esmaltada", new Vector3(.179f, .371f, -.232f), .101f, .083f, glaze);
            Disk(room, "Labio de la taza", new Vector3(.179f, .412f, -.232f), .107f, .006f, wax);
            Disk(room, "Tisana oscura", new Vector3(.179f, .4155f, -.232f), .092f, .0015f, ink);
            for (int i = 0; i <= 8; i++)
            {
                float a = i * Mathf.PI / 8;
                Round(room, "Asa", new Vector3(.227f + .027f * Mathf.Sin(a), .375f + .024f * Mathf.Cos(a), -.232f), Vector3.one * .014f, glaze);
            }

            // El fondo está separado de Pip para que se lea la profundidad entre
            // ranura, vela, mano y estante. Nada sobresale del comedor real.
            Board(room, "Revestimiento", new Vector3(0, .58f, .91f), new Vector3(2.35f, 1.12f, .035f), dark);
            Board(room, "Estante", new Vector3(-.39f, .658f, .78f), new Vector3(.48f, .034f, .19f), wood);
            for (int i = 0; i < 3; ++i)
            {
                float x = -.555f + .123f * i;
                float h = .107f + .034f * (i % 2);
                Disk(room, "Tarro", new Vector3(x, .675f + h * .5f, .744f), .088f, h, i == 1 ? glaze : wax);
                Disk(room, "Tapón", new Vector3(x, .684f + h, .744f), .095f, .018f, brass);
            }

            var candle = Group("La vela inmóvil", room);
            candle.localPosition = new Vector3(-.272f, .318f, -.356f);
            Disk(candle, "Palmatoria", Vector3.up * .009f, .157f, .018f, brass);
            Disk(candle, "Plato bruñido", Vector3.up * .018f, .141f, .009f, bronze);
            Disk(candle, "Casquillo", Vector3.up * .039f, .088f, .044f, brass);
            Disk(candle, "Cera", Vector3.up * .120f, .068f, .159f, wax);
            Round(candle, "Borde ablandado", Vector3.up * .197f, new Vector3(.071f, .016f, .071f), linen);
            Disk(candle, "Cera derretida", Vector3.up * .205f, .046f, .002f, bronze);
            foreach (float a in new[] { -1.12f, -.38f, .42f, 1.28f })
            {
                float h = .042f + .023f * Mathf.Cos(5f * a);
                Round(candle, "Gota de cera", new Vector3(.032f * Mathf.Sin(a), .2f - h * .45f, -.032f * Mathf.Cos(a)),
                    new Vector3(.011f, h, .011f), linen);
            }
            Disk(candle, "Mecha", Vector3.up * .213f, .004f, .019f, ink);
            var flame = Group("Llama sin viento", candle);
            flame.localPosition = Vector3.up * .219f;
            SetRef(echo, "flame", flame.gameObject.AddComponent<MeshFilter>());
            flame.gameObject.AddComponent<MeshRenderer>().sharedMaterial = glow;
            Round(flame, "Centro claro", new Vector3(0, .016f, -.009f), new Vector3(.014f, .028f, .012f), core);
            var light = Group("Luz fija del comedor", candle).gameObject.AddComponent<Light>();
            light.transform.localPosition = new Vector3(.025f, .258f, .012f);
            light.type = LightType.Point;
            light.color = new Color(1f, .72f, .44f);
            light.intensity = .56f;
            light.range = 1.57f;
            light.shadows = LightShadows.None;
            foreach (Renderer renderer in room.GetComponentsInChildren<Renderer>(true))
            {
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
            }
        }
    }
}
