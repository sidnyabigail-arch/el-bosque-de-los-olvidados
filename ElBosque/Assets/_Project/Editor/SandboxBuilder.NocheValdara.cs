using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Cameras;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string NightCutscenesGroup = "Cortos de la primera noche";

        [MenuItem("El Bosque/Cortos/Aplicar la primera noche a Valdara")]
        public static void ApplyNightCutscenesMenu() => Debug.Log(ApplyNightCutscenes());

        public static string ApplyNightCutscenes()
        {
            var scene = SceneManager.GetActiveScene();
            if (EditorApplication.isPlaying || scene.path != ValdaraPath) return "Se necesita Valdara abierta fuera de Play.";
            BuildNightCutscenes(GameObject.Find("Mundo").transform, UnityEngine.Object.FindAnyObjectByType<DialogueRunner>(),
                UnityEngine.Object.FindAnyObjectByType<CatMotor>().transform, UnityEngine.Object.FindAnyObjectByType<NightSequence>());
            EditorSceneManager.MarkSceneDirty(scene);
            return "Primera noche montada en Valdara. Guarda la escena.";
        }

        [MenuItem("El Bosque/Valdara/Aplicar acceso por la primera noche")]
        public static void ApplyValdaraFirstNightFlow()
        {
            var scene = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || scene.path != ValdaraPath)
                throw new InvalidOperationException("Abre Valdara en edición para actualizar la primera noche.");
            Transform world = scene.GetRootGameObjects().Single(root => root.name == "Mundo").transform;
            var night = scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<NightSequence>(true)).Single();
            ConfigureValdaraFirstNightFlow(world, night);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void ConfigureValdaraFirstNightFlow(Transform world, NightSequence night)
        {
            var cuts = world.GetComponentsInChildren<Cutscene>(true);
            var box = cuts.Single(cut => cut.PersistentId == NightSequence.RibbonFilm);
            var sleep = cuts.Single(cut => cut.PersistentId == "valdara.corto_tres_golpes");
            var lockPoint = world.GetComponentsInChildren<InspectionPoint>(true).Single(point => point.PersistentId == "valdara.cerradura_pip");
            bool hasNightEvent = box.Steps.Any(step => step.kind == CutsceneStepKind.Event
                && Enumerable.Range(0, step.action.GetPersistentEventCount()).Any(i => step.action.GetPersistentTarget(i) == night
                    && step.action.GetPersistentMethodName(i) == nameof(night.BeginNightForChoice)));
            if (!hasNightEvent)
            {
                var script = new CutsceneScript();
                NightEvent(script, 0f, "La tarde cae sobre Valdara", night.BeginNightForChoice);
                box.Steps.Insert(0, script.Steps[0]);
                EditorUtility.SetDirty(box);
            }
            Set(box, "unless", keys =>
            {
                for (int i = keys.arraySize - 1; i >= 0; --i)
                    if (keys.GetArrayElementAtIndex(i).stringValue == "noche") keys.DeleteArrayElementAtIndex(i);
            });
            var finalShot = sleep.Steps.Single(step => step.kind == CutsceneStepKind.Shot && step.start > 3f);
            FrameWakeShot(finalShot, world.Find("Cabaña de Brumo/Cama"));
            EditorUtility.SetDirty(sleep);
            Set(sleep, "returnInsideRoom", field => field.boolValue = true);
            SetFloat(sleep, "blackoutStart", 1.24f);
            SetFloat(sleep, "blackoutEnd", 4.14f);
            Set(night, "requireNightBeforeRest", property => property.boolValue = true);
            SetString(lockPoint, "requiredFlag", NightSequence.DoorFlag);
            SetString(world.Find("Fase: Elio (tarde)").GetComponent<FlagGate>(), "hiddenFrom", "pip_desplazado");
            ConfigurePipNightEscort(world.Find("Cabaña de Brumo"), world.Find("Sector de Pip"), night);
            var brumo = world.Find("Brumo").GetComponent<Talker>().Conversation;
            foreach (var choice in brumo.Nodes.SelectMany(node => node.choices).Where(choice => choice.target == "descanso"))
                choice.hiddenAfter = NightSequence.WakeFlag;
            EditorUtility.SetDirty(brumo);
            AssetDatabase.SaveAssetIfDirty(brumo);

            void ReplaceMilestone(SerializedProperty entries, string field, string key)
            {
                for (int i = 0; i < entries.arraySize; ++i)
                {
                    var flag = entries.GetArrayElementAtIndex(i).FindPropertyRelative(field);
                    if (flag.stringValue == "noche") flag.stringValue = key;
                }
            }
            Set(night.GetComponent<RouteProgress>(), "steps", p => ReplaceMilestone(p, "key", NightSequence.WakeFlag));
            Set(night.GetComponent<SaveSystem>(), "fallbacks", p => ReplaceMilestone(p, "flag", NightSequence.DoorFlag));
        }

        static DialogueAsset PipHelpDialogue() => Dialogue("Pip_PideAyuda",
            Node("inicio", setFlag: NightSequence.HelpFlag, lines: new[] { Line("", "¡Mi casa no me abre y papá no contesta! ¡Ven, por favor!") }),
            Node("puerta", lines: new[] { Line("", "¡Papá, abre!") }));

        static void ConfigurePipNightEscort(Transform cabin, Transform sector, NightSequence night)
        {
            if (cabin == null || sector == null || night == null) return;
            Transform pip = sector.Find("Pip");
            if (pip == null) return;
            Transform pipWake = cabin.Find("Pip pide ayuda");
            if (pipWake == null) pipWake = Point(cabin, "Pip pide ayuda", cabin.TransformPoint(new Vector3(0f, 0f, -2.55f)), 0f);
            SetRef(night, "pipWakePoint", pipWake);
            GameObject systems = GameObject.Find("Sistemas");
            if (systems == null) return;
            PlayerInputReader input = UnityEngine.Object.FindAnyObjectByType<PlayerInputReader>();
            DialogueRunner runner = systems.GetComponent<DialogueRunner>();
            var walk = pip.GetComponent<ScriptedWalk>();
            if (walk == null) walk = pip.gameObject.AddComponent<ScriptedWalk>();
            SetRef(walk, "input", input);
            SetRef(walk, "runner", runner);
            SetRef(walk, "animator", pip.GetComponent<NpcAnimator>());
            SetString(walk, "guideKey", NightSequence.HelpFlag);
            SetFloat(walk, "guideRadius", 3.5f);
            SetFloat(walk, "guideWait", 14f);
            SetFloat(walk, "callSeconds", 1.2f);
            Set(walk, "legs", legs =>
            {
                legs.arraySize = 1;
                SerializedProperty leg = legs.GetArrayElementAtIndex(0);
                SerializedProperty when = leg.FindPropertyRelative("when");
                when.arraySize = 1;
                when.GetArrayElementAtIndex(0).stringValue = NightSequence.HelpFlag;
                leg.FindPropertyRelative("waitForControl").boolValue = true;
                leg.FindPropertyRelative("dropAt").intValue = -1;
                leg.FindPropertyRelative("speed").floatValue = 1.8f;
                leg.FindPropertyRelative("endYaw").floatValue = 180f;
                leg.FindPropertyRelative("arrivedFlag").stringValue = NightSequence.DoorFlag;
                int[] stops = { 1, 3, 5, 7, 9 };
                SerializedProperty waitAt = leg.FindPropertyRelative("waitAt");
                waitAt.arraySize = stops.Length;
                for (int i = 0; i < stops.Length; i++) waitAt.GetArrayElementAtIndex(i).intValue = stops[i];
                Vector3[] route =
                {
                    pipWake.position,
                    new Vector3(-25f, 0f, 1.3f), new Vector3(-22.5f, 0f, 2.4f), new Vector3(-17.5f, 0f, 3f),
                    new Vector3(-13.5f, 0f, 2.4f), new Vector3(-9.6f, 0f, .6f), new Vector3(-6f, 0f, -.9f),
                    new Vector3(4f, 0f, -2.5f), new Vector3(14f, 0f, -2.2f), new Vector3(23f, 0f, -3.4f),
                    new Vector3(27f, 0f, -1.6f), sector.TransformPoint(new Vector3(-.9f, 0f, -2.25f))
                };
                SerializedProperty points = leg.FindPropertyRelative("points");
                points.arraySize = route.Length;
                for (int i = 0; i < route.Length; i++) points.GetArrayElementAtIndex(i).vector3Value = route[i];
            });
            Talker talker = pip.GetComponent<Talker>();
            var request = PipHelpDialogue();
            SetRef(talker, "dialogue", request);
            SetString(talker, "branchFlag", NightSequence.DoorFlag);
            SetString(talker, "branchNode", "puerta");
            Set(talker, "branchWhenReached", p => p.boolValue = true);
            SetString(talker, "reminder", "Ven, te enseño dónde oí los golpes.");
            AssetDatabase.SaveAssetIfDirty(request);
            InstallHandLantern(pip);
            EditorUtility.SetDirty(pip.gameObject);
        }

        static void InstallHandLantern(Transform pip)
        {
            Transform hand = pip.GetComponentsInChildren<Transform>(true).First(bone => bone.name == "RightHand");
            var lamp = hand.Find("Farol de mano");
            if (lamp && lamp.Find("Farol_Colgante")) return;
            if (!lamp)
            {
                lamp = new GameObject("Farol de mano").transform;
                lamp.SetPositionAndRotation(hand.position, pip.rotation);
                lamp.SetParent(hand, true);
            }
            else
            {
                foreach (string oldPart in new[] { "Asa", "Tapa", "Cristal", "Base" }) Remove(lamp, oldPart);
            }
            const float size = .39f;
            var model = SKit("Farol_Colgante", lamp, Vector3.zero, scale: size);
            if (!model.GetComponent<MeshFilter>()) throw new InvalidOperationException("Falta el farol colgante del kit.");
            var glass = Group("Cristal", lamp);
            glass.localPosition = Vector3.down * (.525f * size);
            var glow = glass.gameObject.AddComponent<Light>();
            glow.type = LightType.Point;
            glow.color = new Color(1f, .73f, .39f);
            glow.range = 2.8f;
            glow.intensity = 1.4f;
            glow.shadows = LightShadows.None;
        }

        // Al fondo de la cama, lejos de la mesa, caben tanto el colchón como el apoyo de los pies en el suelo.
        static void FrameWakeShot(CutsceneStep shot, Transform bed)
        {
            shot.from = bed.TransformPoint(new Vector3(.14f, 1.13f, 1.28f));
            shot.lookAt = bed.TransformPoint(new Vector3(.28f, .56f, -.04f));
            shot.fieldOfView = 59f;
            shot.moves = false;
            shot.seconds = 0;
        }

        static void BuildNightCutscenes(Transform world, DialogueRunner runner, Transform player, NightSequence night)
        {
            Transform cabin = world.Find("Cabaña de Brumo"), sector = world.Find("Sector de Pip");
            ConfigurePipNightEscort(cabin, sector, night);
            var clips = AssetDatabase.LoadAllAssetsAtPath(CatModelPath).OfType<AnimationClip>().ToArray();
            var idle = clips.First(c => c.name == "Reposo");
            var sleep = clips.First(c => c.name == "Dormir");
            var wake = clips.First(c => c.name == "Despertar");
            AudioClip Sound(string name) => AssetDatabase.LoadAssetAtPath<AudioClip>($"{Root}/Audio/CortosValdara/{name}.wav")
                ?? throw new InvalidOperationException($"Falta el sonido original {name}.");

            var knock = Sound("Llamada");
            var creak = Sound("Viga en tension");
            var timber = Sound("Marco de madera");
            var splinters = Sound("Fibras sueltas");

            Remove(world, NightCutscenesGroup);
            Transform group = Group(NightCutscenesGroup, world);
            BuildDawnRetreat(group, runner, player, night, sector);
            Transform bed = cabin.Find("Cama"), wakePoint = cabin.Find("Despertar"), door = cabin.Find("Puerta");
            wakePoint.rotation = Quaternion.LookRotation(Vector3.ProjectOnPlane(door.position - wakePoint.position, Vector3.up));
            // Al recuperar TER, la puerta que dan ganas de abrir queda en el encuadre del refugio.
            SetRef(cabin.Find("Zona TER").GetComponent<CameraZone>(), "baseForward", wakePoint);
            Transform pillow = Group("Postura sobre el colchón", group);
            pillow.SetPositionAndRotation(bed.TransformPoint(new Vector3(-.03f, .44f, .36f)), bed.rotation);

            var s = new CutsceneScript { VillageSky = false };
            var place = s.Move(0f, "Al lado de la cama", player, 1f, -1f, wakePoint.position);
            place.setYaw = true;
            place.yaw = wakePoint.eulerAngles.y;
            var bedShot = s.Shot(0f, "Se hace un ovillo", CutsceneFrame.World,
                bed.TransformPoint(new Vector3(1.64f, 1.07f, .86f)), bed.TransformPoint(new Vector3(.27f, .45f, .02f)), 48f);
            bedShot.blend = .3f;
            CutsceneScript.Slide(bedShot, 2.24f, bed.TransformPoint(new Vector3(1.16f, .86f, .74f)),
                bed.TransformPoint(new Vector3(0f, .50f, -.02f)), 43f);
            NightEvent(s, 1.05f, "La tarde se convierte en noche", night.NightFalls);
            var wakeShot = s.Shot(3.22f, "El tercer golpe lo incorpora", CutsceneFrame.World,
                bed.TransformPoint(new Vector3(1.70f, .99f, -.39f)), bed.TransformPoint(new Vector3(.15f, .65f, -.02f)), 53f);
            FrameWakeShot(wakeShot, bed);
            s.Line(2.44f, null, "", "Toc… toc… ¡toc!", 1.35f);
            NightEvent(s, 4.97f, "De pie frente a la puerta", night.FinishWake);
            s.Return(5f, .67f);

            var sleepCut = AddCutscene(group, "Tres golpes", "valdara.corto_tres_golpes", s, runner, player, "", Array.Empty<string>(), null, 0, 0);
            Set(sleepCut, "returnInsideRoom", field => field.boolValue = true);
            SetFloat(sleepCut, "blackoutStart", 1.24f);
            SetFloat(sleepCut, "blackoutEnd", 4.14f);
            var acting = sleepCut.gameObject.AddComponent<BedPerformance>();
            sleepCut.gameObject.AddComponent<AudioSource>().playOnAwake = false;
            SetRef(acting, "actor", player.GetComponentInChildren<Animator>());
            SetRef(acting, "mattress", pillow);
            SetRef(acting, "idle", idle);
            SetRef(acting, "asleep", sleep);
            SetRef(acting, "awake", wake);
            SetRef(acting, "knock", knock);
            SetRef(night, "sleepCutscene", sleepCut);
            InstallCabinFurniture(cabin, acting);

            var f = new CutsceneScript { VillageSky = false };
            NightEvent(f, 0f, "Se despeja el volumen de la casa", night.MoveOutOfHouse);
            var close = f.Shot(0f, "Los largueros ceden hacia la cerradura", CutsceneFrame.World,
                sector.TransformPoint(new Vector3(.92f, 1.30f, -3.54f)), sector.TransformPoint(new Vector3(-.14f, .68f, -1.44f)), 51f);
            close.blend = .28f;
            var wide = f.Shot(1.16f, "La grieta recoge el ala y la fachada", CutsceneFrame.World,
                sector.TransformPoint(new Vector3(-1.85f, 2.32f, -7.75f)), sector.TransformPoint(new Vector3(1.48f, 1.17f, -.22f)), 42f);
            CutsceneScript.Slide(wide, 1.60f, sector.TransformPoint(new Vector3(-1.40f, 2.05f, -7.05f)),
                sector.TransformPoint(new Vector3(1.32f, .86f, -.26f)), 43f);
            NightEvent(f, 3.14f, "La casa deja sitio a la explanada", night.ApplyDisplacement);
            f.Return(3.80f, .64f);
            var foldCut = AddCutscene(group, "La casa que se pliega", "valdara.corto_casa_plegada", f, runner, player, "", Array.Empty<string>(), null, 0, 0);
            UnityEventTools.AddPersistentListener(foldCut.Finished, night.FinishDisplacement);
            EditorUtility.SetDirty(foldCut);
            SetRef(night, "foldCutscene", foldCut);

            var house = foldCut.gameObject.AddComponent<HouseFoldPerformance>();
            foldCut.gameObject.AddComponent<AudioSource>().playOnAwake = false;
            Transform visual = sector.Find("Casa de Pip/Casa (visual)");
            Transform frame = visual.Find("Puerta de Pip");
            SetRef(house, "threshold", frame);
            SetRef(house, "creak", creak);
            SetRef(house, "timber", timber);
            SetRef(house, "splinters", splinters);
            var folds = new List<HouseFoldPerformance.Fold>();
            void Hinge(Transform piece, float start, float seconds, Vector3 angles, Vector3 scale)
            {
                Vector3 seam = frame.TransformPoint(new Vector3(.06f, .06f, .05f));
                folds.Add(new HouseFoldPerformance.Fold { piece = piece, start = start, seconds = seconds,
                    endLocal = piece.parent.InverseTransformPoint(seam), endRotation = angles, scale = scale });
            }
            Vector3 flat = new Vector3(.035f, .02f, .12f);
            Hinge(frame.Find("Larguero izq."), .30f, .98f, new Vector3(6, -31, -79), flat);
            Hinge(frame.Find("Larguero der."), .48f, .92f, new Vector3(-5, 34, 74), flat);
            Hinge(frame.Find("Panel alto"), .67f, 1.13f, new Vector3(82, 4, -12), flat);
            Hinge(frame.Find("Panel bajo"), .88f, .96f, new Vector3(-82, -4, 16), flat);
            Hinge(frame.Find("Cerradura"), .88f, .96f, new Vector3(-82, -4, 16), flat);
            Hinge(visual.Find("Fachada y tejado/CasaPip_Fachada"), 1.26f, 1.43f, new Vector3(38, -12, -24), flat);
            Hinge(visual.Find("Muros traseros/CasaPip_Trasera"), 1.60f, 1.34f, new Vector3(-38, 17, 41), flat);
            Hinge(sector.Find("Casa de Pip/Ala de la casa/CasaPip_Ala"), 1.79f, 1.28f, new Vector3(10, 12, 74), flat);
            foreach (string name in new[] { "Mesa", "Vela inmóvil", "Copia de Pip", "Suelo" })
                Hinge(visual.Find(name), 1.91f, 1.1f, new Vector3(6, 17, 42), flat);
            Set(house, "folds", a => {
                a.arraySize = folds.Count;
                for (int i = 0; i < folds.Count; i++)
                {
                    var fold = folds[i];
                    var item = a.GetArrayElementAtIndex(i);
                    item.FindPropertyRelative("piece").objectReferenceValue = fold.piece;
                    item.FindPropertyRelative("start").floatValue = fold.start;
                    item.FindPropertyRelative("seconds").floatValue = fold.seconds;
                    item.FindPropertyRelative("endLocal").vector3Value = fold.endLocal;
                    item.FindPropertyRelative("endRotation").vector3Value = fold.endRotation;
                    item.FindPropertyRelative("scale").vector3Value = fold.scale;
                }
            });
        }

        static void NightEvent(CutsceneScript script, float t, string caption, UnityAction action) =>
            UnityEventTools.AddPersistentListener(script.Add(CutsceneStepKind.Event, t, caption).action, action);
    }
}
