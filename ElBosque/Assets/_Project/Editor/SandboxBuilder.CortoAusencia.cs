using System.Collections.Generic;
using System.Linq;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.Events;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // ---------- C00.02: la campanilla de Alma ----------

        /// <summary>
        /// Lugares y notas con que empieza el cuaderno (NotebookSeed). «La campanilla» es la semilla de C00.02: lo que Alma
        /// enseña antes del viaje, resumido como pide el guion.
        /// </summary>
        static readonly string[] SeedPlaceNames = { "Valdara", "La campanilla" };
        static readonly string[] SeedPlaceNotes =
        {
            "La aldea del bosque. Aquí nadie parece recordar a Nara.",
            "Alma: «Suena distinto cuando algo no está donde debe». La campanilla contrasta lo que está en su sitio y cambia su respuesta cuando algo no encaja.",
        };

        static void SeedPlaces(NotebookSeed seed)
        {
            Set(seed, "placeNames", p =>
            {
                p.arraySize = SeedPlaceNames.Length;
                for (int i = 0; i < SeedPlaceNames.Length; i++) p.GetArrayElementAtIndex(i).stringValue = SeedPlaceNames[i];
            });
            Set(seed, "placeNotes", p =>
            {
                p.arraySize = SeedPlaceNotes.Length;
                for (int i = 0; i < SeedPlaceNotes.Length; i++) p.GetArrayElementAtIndex(i).stringValue = SeedPlaceNotes[i];
            });
        }

        [MenuItem("El Bosque/Cortos/Aplicar C00.02 (campanilla de Alma)")]
        static void ApplyCampanillaDeAlmaMenu() => Debug.Log("[El Bosque] " + ApplyCampanillaDeAlma());

        /// <summary>
        /// C00.02 en lo ya construido, sin rehacer ninguna escena: reimporta el cómic de apertura (tercer globo de Alma en
        /// c_alma_sobre) y, con Valdara abierta y limpia, pone la nota «La campanilla» en la semilla del cuaderno y guarda.
        /// </summary>
        public static string ApplyCampanillaDeAlma()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) return "Sal de Play.";
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path == ValdaraPath && scene.isDirty) return "Valdara tiene cambios sin guardar: no aplico nada.";
            BuildOpeningComic();
            AssetDatabase.SaveAssets();
            if (scene.path != ValdaraPath) return "Cómic de apertura reimportado. Abre Valdara para aplicar también la nota del cuaderno.";
            var seed = Object.FindAnyObjectByType<NotebookSeed>();
            if (seed == null) return "Cómic reimportado; Valdara no tiene NotebookSeed.";
            SeedPlaces(seed);
            EditorUtility.SetDirty(seed);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
            bool saved = UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
            return "Cómic reimportado y nota «La campanilla» puesta en Valdara (guardada=" + saved + ").";
        }

        // ---------- C01.05: el cobertizo que desaparece ----------

        const string ShedModelPath = Root + "/Art/Models/CobertizoEste.fbx";
        const string ShedGroupName = "Síntoma del este · C01.05";
        /// <summary>Dónde está el cobertizo, en el sector de Pip. Su frente (la puerta y el farol) mira hacia −z, a la calle.</summary>
        static readonly Vector3 ShedInSector = new Vector3(-4.2f, 0f, -4.4f);
        /// <summary>
        /// Gate de fase: el anochecer real del juego es la caída de la tarde (flag «noche», TimeOfDay.Night) que provoca el
        /// registro de la cinta; el corto vale hasta que el gato duerme. Nunca con el despertar de Pip, la escolta, la
        /// cerradura, el combate ni el amanecer.
        /// </summary>
        static readonly string[] ShedUnless =
        {
            NightSequence.WakeFlag, NightSequence.HelpFlag, NightSequence.DoorFlag, "noche_combate", "pip_desplazado", "amanecer",
        };

        [MenuItem("El Bosque/Cortos/Aplicar síntoma C01.05")]
        public static void ApplyCortoObjetoAusenteMenu()
        {
            if (EditorApplication.isPlaying) return;
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath) return;
            if (scene.isDirty)
            {
                Debug.LogWarning("[El Bosque] Valdara tiene cambios sin guardar: no aplico el síntoma C01.05.");
                return;
            }
            Ids = "valdara";
            Transform world = GameObject.Find("Mundo").transform;
            Transform sector = world.Find("Sector de Pip");
            Remove(sector, ShedGroupName);
            BuildCortoObjetoAusente(world, Object.FindAnyObjectByType<DialogueRunner>(), Object.FindAnyObjectByType<CatMotor>().transform, sector);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
            UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
        }

        static int ShedOrder(string name)
        {
            if (name.StartsWith("Tejado") || name == "Cumbrera") return 0;
            if (name.StartsWith("Tira_Fondo")) return 1;
            if (name.StartsWith("Tira_Izq") || name.StartsWith("Tira_Der")) return 2;
            if (name.StartsWith("Tira_Frente")) return 3;
            if (name == "Puerta") return 4;
            if (name.StartsWith("Farol")) return 5;
            return 6;
        }

        /// <summary>
        /// C01.05: síntoma pequeño al anochecer, antes de la primera noche, sin sustituir una casa. El cobertizo es el modelo de
        /// Art/Valdara/cobertizo-este (piezas sueltas con pivote propio); el corto se deshace en tiras y luz pálida mientras
        /// las raíces blancas lo envuelven y Pip cruza sin mirar.
        /// </summary>
        static void BuildCortoObjetoAusente(Transform world, DialogueRunner runner, Transform player, Transform sector)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(ShedModelPath);
            if (model == null)
            {
                Debug.LogError($"[El Bosque] Falta {ShedModelPath}: no monto el cobertizo del este (C01.05).");
                return;
            }
            Transform group = Group(ShedGroupName, sector);
            group.localPosition = ShedInSector;
            group.position = OnGround(group.position);
            Transform shed = Group("Cobertizo que no encaja", group);
            Transform roots = Group("Raíces blancas del síntoma", group);

            var strips = new List<Transform>();
            var core = new List<Transform>();
            var rootPieces = new List<Transform>();
            MeshFilter lanternGlass = null;
            foreach (MeshFilter source in model.GetComponentsInChildren<MeshFilter>(true)
                .OrderBy(f => ShedOrder(f.name)).ThenBy(f => f.name, System.StringComparer.Ordinal))
            {
                if (source.sharedMesh == null) continue;
                bool isRoot = source.name.StartsWith("Raiz_", System.StringComparison.Ordinal);
                Transform part = Group(source.name, isRoot ? roots : shed);
                // El FBX está montado con pivotes individuales y sus mallas ya están en los ejes de Unity.
                part.localPosition = model.transform.InverseTransformPoint(source.transform.position);
                part.gameObject.AddComponent<MeshFilter>().sharedMesh = source.sharedMesh;
                part.gameObject.AddComponent<MeshRenderer>().sharedMaterials =
                    source.GetComponent<MeshRenderer>().sharedMaterials.Select(KitMat).ToArray();
                if (isRoot) rootPieces.Add(part);
                else if (source.name == "Cimiento" || source.name == "Estructura") core.Add(part);
                else strips.Add(part);
                if (source.name == "Farol_Cristal") lanternGlass = source;
            }

            // El farol: luz cálida solo de noche (TimeOfDay enciende y apaga los faroles de la aldea).
            Vector3 glassCenter = lanternGlass != null
                ? model.transform.InverseTransformPoint(lanternGlass.transform.TransformPoint(lanternGlass.sharedMesh.bounds.center))
                : new Vector3(.85f, 1f, -.95f);
            var light = new GameObject("Luz cálida").AddComponent<Light>();
            light.transform.SetParent(shed, false);
            light.transform.localPosition = glassCenter + new Vector3(0f, 0f, -.12f);
            light.type = LightType.Point;
            light.range = 2.8f;
            light.intensity = .8f;
            light.color = new Color(1f, .67f, .35f);
            RegisterShedLamp(light);

            BoxCollider blocker = Blocker("Cobertizo (bloqueo)", group, new Vector3(0f, .75f, 0f), new Vector3(2.1f, 1.5f, 1.6f));

            Transform grass = Group("Hierba lisa que queda", group);
            grass.localPosition = new Vector3(0f, .03f, 0f);
            grass.gameObject.AddComponent<MeshFilter>().sharedMesh = SmoothGrassMesh();
            var grassRenderer = grass.gameObject.AddComponent<MeshRenderer>();
            grassRenderer.sharedMaterial = SmoothGrassMaterial();
            grassRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            grass.gameObject.SetActive(false);
            roots.gameObject.SetActive(false);

            var result = group.gameObject.AddComponent<ObjetoAusenteCorto>();
            SetRef(result, "objectVisual", shed.gameObject);
            SetRef(result, "roots", roots.gameObject);
            SetRef(result, "smoothGrass", grass.gameObject);
            SetRefs(result, "solids", blocker);
            SetRefs(result, "strips", strips.ToArray());
            SetRefs(result, "core", core.ToArray());
            SetRefs(result, "rootPieces", rootPieces.ToArray());

            Transform pip = world.Find("Plaza/Pip (tarde)");
            var paused = new List<Object>();
            if (pip != null)
            {
                // Mientras dura el corto ni su paseo lo mueve ni la puerta «desde la noche está en casa» lo apaga; al acabar,
                // la puerta lo vuelve a esconder.
                var walk = pip.GetComponent<ScriptedWalk>();
                if (walk != null) paused.Add(walk);
                paused.AddRange(world.Find("Plaza").GetComponentsInChildren<FlagGate>(true)
                    .Where(gate => new SerializedObject(gate).FindProperty("target").objectReferenceValue == pip.gameObject));
            }
            AddCutscene(group, "Lo que nadie ve", Id("corto_objeto_ausente"), ShedScript(group, shed, player, pip, result), runner, player,
                "noche", ShedUnless, group, 7.5f, .25f, paused.ToArray());
        }

        /// <summary>
        /// El corto (≈10 s, omitible): plano fijo desde el suroeste con el farol encendido y el gato mirando desde la calle;
        /// la campanilla suena sola; raíces blancas; el cobertizo se deshace; Pip cruza el borde del solar sin mirarlo y solo lo niega
        /// si se le pregunta; nota y objetivo del guion. Pip está en casa a esta hora: se aparta en el corte y llega por la calle
        /// (su sitio al cargar).
        /// </summary>
        static CutsceneScript ShedScript(Transform group, Transform shed, Transform player, Transform pip, ObjetoAusenteCorto result)
        {
            Vector3 c = group.position;
            var s = new CutsceneScript { VillageSky = false };
            CutsceneStep shot = s.Shot(0f, "El cobertizo del este", CutsceneFrame.World, c + new Vector3(-4.6f, 2.3f, -7.2f), c + new Vector3(.5f, .9f, 0f), 42f);
            shot.blend = 0f;
            CutsceneScript.Slide(shot, 9f, c + new Vector3(-3.6f, 2.1f, -6.2f), c + new Vector3(.7f, .95f, 0f), 38f);
            shot.stillWhenReduced = true;
            // En el corte, el gato pasa a un sitio desde donde se le ve de espaldas, abajo, mirando: lo que ocurre lo ve él.
            CutsceneStep watch = s.Move(0f, "El gato mira desde la calle", player, 1f, -1f, OnGround(c + new Vector3(-2.4f, 0f, -3.4f)));
            watch.seconds = .1f;
            s.Turn(.2f, "La campanilla escucha", player, shed, .4f);
            s.Sound(1.4f, SoundKeys.BellRing, group, .45f);
            CutsceneStep grow = s.Add(CutsceneStepKind.Event, .9f, "Las raíces asoman");
            UnityEventTools.AddPersistentListener(grow.action, result.Brotar);
            CutsceneStep undo = s.Add(CutsceneStepKind.Event, 2.4f, "El cobertizo se deshace");
            UnityEventTools.AddPersistentListener(undo.action, result.Deshacer);
            s.Sound(3.3f, SoundKeys.BellNoAnswer, group, .85f);

            if (pip != null)
            {
                s.Piece(0f, "Pip no está en el plano", pip, CutscenePieceAction.Hide);
                s.Piece(3.4f, "Pip aparece por la calle", pip, CutscenePieceAction.Show);
                CutsceneStep walkHome = s.Move(3.4f, "Pip vuelve a casa sin mirar", pip, 2.2f, -1f,
                    OnGround(c + new Vector3(-3.4f, 0f, -1.5f)), OnGround(c + new Vector3(-1.4f, 0f, -2f)), OnGround(c + new Vector3(.9f, 0f, -2f)),
                    OnGround(c + new Vector3(2.7f, 0f, -.8f)), OnGround(PipHome));
                walkHome.setYaw = true;
                walkHome.yaw = PipHomeYaw;
                // La pregunta de C01.05 queda en manos del jugador. El corto se detiene aquí y muestra
                // dos respuestas. Los flags de cada rama viajan en el guardado, así la elección no se
                // pierde al cargar antes de volver a hablar con Brumo.
                CutsceneStep question = s.Add(CutsceneStepKind.Dialogue, 5.72f, "Preguntar a Pip por el cobertizo");
                question.dialogue = PipShedQuestionDialogue();
                question.speaker = "Pip";
                question.target2 = pip;
                question.twoShotFirst = true;
            }
            CutsceneStep apply = s.Add(CutsceneStepKind.Event, 8.4f, "Apunta la segunda contradicción");
            UnityEventTools.AddPersistentListener(apply.action, result.Apply);
            s.Milestone(8.41f, ObjetoAusenteCorto.EvidenceFlag);
            s.Return(8.5f, 1.2f);
            return s;
        }

        static DialogueAsset PipShedQuestionDialogue()
        {
            DialogueNode first = Node("inicio", choices: new[]
            {
                Choice("Preguntarle por el cobertizo", "preguntar"),
                Choice("Dejarlo pasar", "seguir")
            });
            first.focusFirstChoice = true;
            return Dialogue("Pip_Cobertizo_Noche", first,
                Node("preguntar", setFlag: ObjetoAusenteCorto.PipAskedFlag, lines: new[]
                {
                    Line("Tú", "¿Viste lo del cobertizo?"),
                    Line("Pip", "¿Qué cobertizo? Ahí nunca hubo nada.")
                }),
                Node("seguir", setFlag: ObjetoAusenteCorto.PipSkippedFlag));
        }

        /// <summary>El farol del cobertizo se enciende con la noche como los demás de la aldea (TimeOfDay.lamps).</summary>
        static void RegisterShedLamp(Light light)
        {
            var time = Object.FindAnyObjectByType<TimeOfDay>();
            if (time == null) return;
            var so = new SerializedObject(time);
            SerializedProperty lamps = so.FindProperty("lamps");
            for (int i = lamps.arraySize - 1; i >= 0; i--)
                if (lamps.GetArrayElementAtIndex(i).objectReferenceValue == null) lamps.DeleteArrayElementAtIndex(i);
            lamps.arraySize++;
            lamps.GetArrayElementAtIndex(lamps.arraySize - 1).objectReferenceValue = light;
            so.ApplyModifiedProperties();
            EditorUtility.SetDirty(time);
        }

        /// <summary>La misma hierba pintada del suelo, un punto más clara y sin matas: como recién alisada.</summary>
        static Material SmoothGrassMaterial()
        {
            Material smooth = Mat("Hierba lisa", new Color(.42f, .51f, .24f));
            var lawn = AssetDatabase.LoadAssetAtPath<Material>($"{MaterialFolder}/Hierba.mat");
            if (lawn == null) return smooth;
            smooth.CopyPropertiesFromMaterial(lawn);
            smooth.SetColor("_BaseColor", lawn.GetColor("_BaseColor") * new Color(1.14f, 1.16f, 1.08f, 1f));
            EditorUtility.SetDirty(smooth);
            return smooth;
        }

        /// <summary>La franja de hierba lisa que queda: un óvalo suave, plano, de unos 3,2 × 2,5 m.</summary>
        static Mesh SmoothGrassMesh()
        {
            const int n = 40;
            var vertices = new Vector3[n + 1];
            var uv = new Vector2[n + 1];
            for (int i = 0; i < n; i++)
            {
                float angle = i * Mathf.PI * 2f / n;
                float wobble = 1f + .05f * Mathf.Sin(angle * 3f) + .03f * Mathf.Cos(angle * 5f);
                vertices[i + 1] = new Vector3(Mathf.Cos(angle) * 1.6f * wobble, 0f, Mathf.Sin(angle) * 1.25f * wobble);
                uv[i + 1] = new Vector2(vertices[i + 1].x, vertices[i + 1].z);
            }
            var triangles = new int[n * 3];
            for (int i = 0; i < n; i++)
            {
                triangles[i * 3] = 0;
                triangles[i * 3 + 1] = (i + 1) % n + 1;
                triangles[i * 3 + 2] = i + 1;
            }
            var mesh = new Mesh { name = "Hierba lisa del cobertizo", vertices = vertices, uv = uv, triangles = triangles };
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }
    }
}
