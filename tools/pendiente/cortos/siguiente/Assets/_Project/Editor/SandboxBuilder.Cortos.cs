using System.Collections.Generic;
using System.Linq;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Cortos animados dentro del juego (Cutscene): las ayudas para escribirlos por código y los montados hasta ahora.
    /// C01.04 «El carrete»: al acabar la bienvenida, Pip cruza corriendo delante del gato, tropieza, el carrete se le escapa
    /// rodando hacia un charco y él se queda recogiendo sus flores; el carrete sigue rodando despacio con el jugador al
    /// mando. «Gracias»: al devolvérselo, Pip lo abraza, dice su frase del guion, se presenta y corre a la plaza.
    /// Para el siguiente corto: un <see cref="CutsceneScript"/> con sus pasos y <see cref="AddCutscene"/>. El último plano
    /// conviene que mire al noreste y hacia abajo (rumbo 45°, como la isométrica): así la vuelta al juego es un alejarse
    /// limpio y no un giro por medio de los árboles.
    /// </summary>
    public static partial class SandboxBuilder
    {
        // ---------- Escribir un corto ----------

        /// <summary>Los pasos de un corto según se escriben. Los segundos cuentan desde que empieza.</summary>
        sealed class CutsceneScript
        {
            public readonly List<CutsceneStep> Steps = new List<CutsceneStep>();

            public CutsceneStep Add(CutsceneStepKind kind, float start, string note, Transform target = null, float seconds = 0f)
            {
                var step = new CutsceneStep { kind = kind, start = start, note = note, target = target, seconds = seconds };
                Steps.Add(step);
                return step;
            }

            /// <summary>Plano: sitio y mirada en el marco que se diga. Corte, salvo que se le dé mezcla.</summary>
            public CutsceneStep Shot(float start, string note, CutsceneFrame frame, Vector3 from, Vector3 lookAt, float fov, Transform target = null, Transform target2 = null)
            {
                CutsceneStep step = Add(CutsceneStepKind.Shot, start, note, target);
                step.frame = frame;
                step.from = from;
                step.lookAt = lookAt;
                step.fieldOfView = step.fieldOfViewTo = fov;
                step.target2 = target2;
                return step;
            }

            /// <summary>El plano se desliza hasta otro sitio en esos segundos.</summary>
            public static void Slide(CutsceneStep shot, float seconds, Vector3 to, Vector3 lookTo, float fov)
            {
                shot.moves = true;
                shot.seconds = seconds;
                shot.to = to;
                shot.lookTo = lookTo;
                shot.fieldOfViewTo = fov;
            }

            /// <summary>Recorrido por puntos del mundo; aparece en el primero. Devuelve el paso; su duración, <see cref="Seconds"/>.</summary>
            public CutsceneStep Move(float start, string note, Transform target, float speed, float endSpeed, params Vector3[] points)
            {
                CutsceneStep step = Add(CutsceneStepKind.Move, start, note, target);
                step.speed = speed;
                step.endSpeed = endSpeed;
                step.points = points;
                return step;
            }

            /// <summary>Vuelo o salto de lo que duren <paramref name="seconds"/>, desde donde esté (o desde otro objeto).</summary>
            public CutsceneStep Toss(float start, string note, Transform target, Vector3 to, float seconds, float arc, Transform from = null)
            {
                CutsceneStep step = Move(start, note, target, 0f, -1f, to);
                step.seconds = seconds;
                step.fromCurrent = true;
                step.target2 = from;
                step.arc = arc;
                return step;
            }

            /// <summary>Se gira hacia otro actor (o hacia un rumbo, con setYaw).</summary>
            public CutsceneStep Turn(float start, string note, Transform target, Transform towards, float seconds)
            {
                CutsceneStep step = Add(CutsceneStepKind.Turn, start, note, target, seconds);
                step.target2 = towards;
                return step;
            }

            public CutsceneStep Animate(float start, string note, Transform target, string clips)
            {
                CutsceneStep step = Add(CutsceneStepKind.Animate, start, note, target);
                step.clip = clips;
                return step;
            }

            public CutsceneStep Piece(float start, string note, Transform target, CutscenePieceAction action, string part = "", Transform target2 = null)
            {
                CutsceneStep step = Add(CutsceneStepKind.Piece, start, note, target);
                step.pieceAction = action;
                step.part = part;
                step.target2 = target2;
                return step;
            }

            /// <summary>Subtítulo. Con <paramref name="seconds"/> 0, lo que se tarda en leerlo.</summary>
            public CutsceneStep Line(float start, Transform speaking, string speaker, string text, float seconds = 0f)
            {
                CutsceneStep step = Add(CutsceneStepKind.Line, start, "", speaking, seconds > 0f ? seconds : ReadingSeconds(text));
                step.speaker = speaker;
                step.text = text;
                return step;
            }

            /// <summary>Subtítulo con una línea de un diálogo: el texto se cambia allí.</summary>
            public CutsceneStep Line(float start, Transform speaking, string speaker, DialogueAsset dialogue, int line)
            {
                CutsceneStep step = Line(start, speaking, speaker, dialogue.Nodes[0].lines[line].text);
                step.text = "";
                step.dialogue = dialogue;
                step.dialogueLine = line;
                return step;
            }

            public CutsceneStep Sound(float start, string key, Transform at, float volume = 1f)
            {
                CutsceneStep step = Add(CutsceneStepKind.Sound, start, "", at);
                step.sound = key;
                step.volume = volume;
                return step;
            }

            public CutsceneStep Milestone(float start, string flag)
            {
                CutsceneStep step = Add(CutsceneStepKind.Milestone, start, "");
                step.flag = flag;
                return step;
            }

            public CutsceneStep Return(float start, float seconds) => Add(CutsceneStepKind.ReturnToGame, start, "Se aleja hasta la isométrica", null, seconds);

            /// <summary>Segundos que se lee un subtítulo: unas 17 letras por segundo, y nunca menos de 1,5 s.</summary>
            public static float ReadingSeconds(string text) => Mathf.Clamp(0.3f + (text ?? "").Length / 17f, 1.5f, 6f);

            /// <summary>Lo que dura un recorrido por esos puntos con esas velocidades (frena o acelera de forma uniforme).</summary>
            public static float Seconds(float speed, float endSpeed, params Vector3[] points)
            {
                float length = 0f;
                for (int i = 1; i < points.Length; i++) length += Vector3.Distance(points[i - 1], points[i]);
                return 2f * length / (speed + (endSpeed >= 0f ? endSpeed : speed));
            }
        }

        /// <summary>El corto en la escena: un objeto siempre activo con sus pasos, las fuentes y el cielo de la bienvenida.</summary>
        static Cutscene AddCutscene(Transform parent, string name, string id, CutsceneScript script, DialogueRunner runner, Transform player,
            string playWhen, string[] unless, Transform near, float nearDistance, float startDelay, params Object[] paused)
        {
            var cutscene = Group(name, parent).gameObject.AddComponent<Cutscene>();
            SetString(cutscene, "persistentId", id);
            SetRef(cutscene, "director", Object.FindAnyObjectByType<CameraDirector>());
            SetRef(cutscene, "player", player.GetComponent<CatMotor>());
            SetRef(cutscene, "input", player.GetComponent<PlayerInputReader>());
            SetRef(cutscene, "runner", runner);
            SetString(cutscene, "playWhen", playWhen);
            Set(cutscene, "unless", p =>
            {
                p.arraySize = unless.Length;
                for (int i = 0; i < unless.Length; i++) p.GetArrayElementAtIndex(i).stringValue = unless[i];
            });
            SetRef(cutscene, "near", near);
            SetFloat(cutscene, "nearDistance", nearDistance);
            SetFloat(cutscene, "startDelay", startDelay);
            SetRefs(cutscene, "pausedBehaviours", paused);
            SetRef(cutscene, "skyMaterial", FlightSkyMaterial());
            SetRef(cutscene, "nameFont", SmallCapsFont());
            SetRef(cutscene, "textFont", ItalicFont());
            cutscene.Steps.Clear();
            cutscene.Steps.AddRange(script.Steps);
            EditorUtility.SetDirty(cutscene);
            return cutscene;
        }

        // ---------- Conversaciones en modo corto ----------

        const string StagingName = "Puesta en escena de conversaciones";

        /// <summary>
        /// Cualquier conversación con un personaje se pone en escena sola (DialogueStaging): un corto sin pasos propios hace
        /// de escenario. Los ajustes de una conversación concreta, en un DialogueStage junto a su Talker.
        /// </summary>
        static void BuildDialogueStaging(Transform world, DialogueRunner runner, Transform player)
        {
            Remove(world, StagingName);
            Cutscene stage = AddCutscene(world, StagingName, "", new CutsceneScript(), runner, player, "", new string[0], null, 0f, 0f);
            Set(stage, "skippable", p => p.boolValue = false);
            var staging = stage.gameObject.AddComponent<DialogueStaging>();
            SetRef(staging, "runner", runner);
            SetRef(staging, "stage", stage);
            SetRef(staging, "cat", player);
        }

        // ---------- C01.04: El carrete ----------

        /// <summary>Hito: a Pip se le ha caído el carrete (lo marca el corto en el tropezón).</summary>
        const string ReelFallenFlag = "pip_carrete_caido";
        const string ReelCutsceneName = "Corto: El carrete";
        const string ThanksCutsceneName = "Corto: Gracias por el carrete";

        // Pip entra corriendo desde su árbol (PipCrossFrom), tropieza delante del gato y se queda recogiendo las flores que se
        // le caen al norte, de espaldas al carrete, que rueda hacia el este.
        static readonly Vector3 PipTrip = new Vector3(-1.15f, 0f, -12.5f);
        static readonly Vector3 PipStumble = new Vector3(-0.75f, 0f, -12.55f);
        static readonly Vector3 PipFirstHop = new Vector3(-0.87f, 0f, -12.3f);
        /// <summary>Donde se queda Pip después del corto, con las flores recogidas (también al cargar la partida).</summary>
        static readonly Vector3 PipGather = new Vector3(-0.72f, 0f, -12.02f);
        const float PipGatherYaw = 335f;
        /// <summary>Primer punto de su tramo a la plaza en ScriptedWalk (BuildPipEvening): hasta ahí corre al irse en el corto 2.</summary>
        static readonly Vector3 PipPlazaEntry = new Vector3(-1.1f, 0f, -9.6f);
        static readonly Vector3[] PipFlowerSpots = { new Vector3(-1f, 0f, -12.05f), new Vector3(-0.58f, 0f, -11.76f), new Vector3(-0.92f, 0f, -11.74f) };

        // El agua más cercana no sirve: el río está a 16 m del tropezón, tras el arco, donde manda la cámara en tercera persona
        // (z < −25,6), y la copa de un arce tapa el camino en la isométrica desde z ≈ −21; el pozo tiene brocal. Así que la
        // amenaza es el charco que deja el barril con que Elio riega los parterres de la plaza, a 4 m.
        static readonly Vector3 PuddleCenter = new Vector3(2.62f, 0f, -10.92f);
        static readonly Vector3 WateringBarrel = new Vector3(2.98f, 0f, -10.2f);
        /// <summary>Camino del carrete: donde cae, una curva por el camino y la hierba, y la orilla del charco.</summary>
        static readonly Vector3[] ReelRoute =
        {
            new Vector3(-0.1f, 0f, -12.55f), new Vector3(0.75f, 0f, -12.75f), new Vector3(1.45f, 0f, -12.55f),
            new Vector3(1.9f, 0f, -12f), new Vector3(2.12f, 0f, -11.25f),
        };
        /// <summary>Metros de ese camino que rueda dentro del corto; el resto, despacio y con el jugador al mando.</summary>
        const float ReelCutsceneMeters = 2f;
        /// <summary>El carrete mide 8 cm: jugando, en isométrica, se dibuja a 1,8 veces (unos 17 píxeles a 1080p).</summary>
        const float ReelGameScale = 1.8f;

        /// <summary>
        /// Segundos desde que Pip tropieza hasta que se le abren las manos y sale el carrete: fotograma 8 de Tropezar a 30 fps
        /// (el clip dura 22, 0,73 s). Con CorrerCarrete a 2 m/s el tropezón es el segundo 2,23 del corto y el carrete sale en el
        /// 2,50; sin él (Llevar a 1,35 m/s), en el 3,20 y el 3,47. BuildReelCutscene lo calcula: cambiar esto lo reajusta todo.
        /// </summary>
        const float ReelReleaseAfterTrip = 8f / 30f;
        /// <summary>Segundos desde el tropezón hasta Sorpresa (se mira las manos vacías y mira atrás): después de Tropezar (0,73 s).</summary>
        const float StumbleReactionAfterTrip = 0.8f;

        /// <summary>
        /// A qué corre Pip en los cortos. Con CorrerCarrete (un trotecito: 0,43 m por ciclo de 10 fotogramas, 1,29 m/s a su
        /// paso) cruza a 2 m/s, o un poco por encima del umbral con que NpcAnimator pasa a correr si lo suben: por encima de él lo
        /// elige solo y lo acelera en proporción con «Paso» (1,55 veces a 2 m/s), así que no patina. Sin el clip, Llevar, que no
        /// patina hasta 1,2 m/s (0,4 m/s a tres veces su cadencia). Se decide al montar el corto porque de ello salen sus
        /// segundos: si el clip llega después, se vuelve a montar (ApplyPipCutscenes).
        /// </summary>
        static float PipRunSpeed(Transform pip)
        {
            // Los números de su NpcAnimator (los pone el constructor de personajes con los del modelador): así el corto va
            // a la velocidad con que él elige y acelera el clip. NpcImport.ClipSpeed mide 0,61 m/s para CorrerCarrete.
            var npc = pip.GetComponent<NpcAnimator>();
            var so = npc != null ? new SerializedObject(npc) : null;
            float Read(string field, float fallback) => so?.FindProperty(field) is SerializedProperty p ? p.floatValue : fallback;
            float carrying = Read("runCarryClipSpeed", 0f);
            if (carrying <= 0f) carrying = NpcImport.ClipSpeed("Pip", "CorrerCarrete");
            if (carrying <= 0f) return 1.35f;
            return Mathf.Min(Mathf.Max(2f, Read("runThreshold", 1.9f) + 0.1f), carrying * Read("maxStepRate", 3f));
        }

        /// <summary>
        /// Trote de niño de Pip cuando guía al gato a la cabaña (los tramos a la plaza y a la cabaña): algo más lento que el
        /// paso del gato (2,2 m/s), para que se le pueda seguir andando. NpcAnimator ajusta el ritmo del clip al avance.
        /// </summary>
        const float PipToPlazaSpeed = 1.8f;
        const float PipGuideSpeed = 1.8f;
        // Dónde se para a esperar al gato: en su sitio de la plaza y cada unos 7 m del camino del oeste.
        static readonly int[] PipPlazaStops = { 1 }, PipCabinStops = { 1, 3, 5 };

        /// <summary>
        /// Pip guía de verdad: tras el corto de las gracias (PipGuideFlag) corre unos metros, se para, se vuelve hacia el
        /// gato, lo llama y sigue cuando el gato se acerca; si el jugador se va por otro lado, a los 12 s sigue solo hasta la
        /// cabaña (ScriptedWalk: guideKey, waitAt). Sirve para la escena nueva y para subir de nivel una montada antes.
        /// </summary>
        static void ConfigurePipGuide(ScriptedWalk walk)
        {
            SetString(walk, "guideKey", PipGuideFlag);
            SetFloat(walk, "guideRadius", 4f);
            SetFloat(walk, "guideWait", 12f);
            Set(walk, "legs", p =>
            {
                void Leg(int index, float speed, int[] stops)
                {
                    if (p.arraySize <= index) return;
                    SerializedProperty leg = p.GetArrayElementAtIndex(index);
                    leg.FindPropertyRelative("speed").floatValue = speed;
                    SerializedProperty waitAt = leg.FindPropertyRelative("waitAt");
                    waitAt.arraySize = stops.Length;
                    for (int i = 0; i < stops.Length; i++) waitAt.GetArrayElementAtIndex(i).intValue = stops[i];
                }
                Leg(1, PipToPlazaSpeed, PipPlazaStops);
                Leg(2, PipGuideSpeed, PipCabinStops);
            });
        }

        /// <summary>Qué hace correr a Pip a la cabaña (ScriptedWalk): que lo anuncie en el corto de las gracias, o hablar con Brumo.</summary>
        static readonly string[] PipCabinLegWhen = { "brumo_conocido", PipGuideFlag };

        /// <summary>Qué hace arrancar el primer tramo de Pip (ScriptedWalk): el corto o, en partidas sin él, lo que viene después.</summary>
        static readonly string[] PipFirstLegWhen = { ReelFallenFlag, "pip_conocido", "brumo_conocido" };

        /// <summary>Hito: Pip ha dicho que enseña el camino a la cabaña de Brumo (corto de las gracias); su tramo a la cabaña arranca.</summary>
        const string PipGuideFlag = "pip_guia_cabana";
        const string CabinObjective = "Sigue a Pip hasta la cabaña de Brumo, al oeste de la plaza.";

        /// <summary>
        /// La conversación del corto de las gracias (C01.04), que se avanza con A: las gracias de siempre, su nombre y lo que antes
        /// contaba en la plaza (Pip_Plaza), y por qué corre a la cabaña. Deja «pip_conocido» al empezar, también si se omite.
        /// </summary>
        static DialogueAsset PipThanksDialogue() => Dialogue("Pip_Carrete", Node("inicio", setFlag: "pip_conocido", lines: new[]
        {
            Line("Tú", "Se te ha caído esto."),
            Line("", "¡Gracias! Si se moja, papá dice que se convierte en una sopa carísima."),
            Line("", "Soy Pip.", "Oreja"),
            Line("", "¿Tú traes la campanilla? Mora dice que vienes de fuera."),
            Line("Tú", "Busco a mi abuela, Nara."),
            Line("", "No conozco a ninguna Nara…"),
            Line("", "Vivo con mi padre, Elio, en la casa de las flores, al este."),
            Line("", "Si buscas dónde dormir, Brumo tiene una cabaña para viajeros al oeste, pasada la plaza."),
            Line("", "A cada viajero le da un farol para la puerta, y alguien tiene que sujetárselo mientras lo cuelga. ¡Ese soy yo!"),
            Line("", "¡Ven, te enseño el camino!"),
        }));

        /// <summary>
        /// Charlar con Pip es opcional (lo que contaba lo dice el corto de las gracias): antes de que el gato recoja el carrete
        /// lo busca; después de devolvérselo, recuerda dónde está la cabaña, hasta que llega a ella; en casa, con su padre. Una charla por fase,
        /// cada una en un hijo con su FlagGate y su esfera (como «Devolver el carrete»: la línea de visión del Interactor la
        /// encuentra antes que la cápsula de Pip), y nunca dos a la vez con la de devolver. Quita la de antes, en la raíz.
        /// </summary>
        static void BuildPipChats(Transform plaza, Transform pip, DialogueRunner runner)
        {
            var old = pip.GetComponent<Talker>();
            if (old != null) Object.DestroyImmediate(old);
            if (pip.GetComponent<Collider>() == null)
            {
                var body = pip.gameObject.AddComponent<CapsuleCollider>();
                body.center = new Vector3(0f, 0.4f, 0f);
                body.height = 0.8f;
                body.radius = 0.18f;
            }
            foreach (string name in new[] { "Charla (sin carrete)", "Charla (con carrete)", "Charla (en casa)" })
            {
                Remove(pip, name);
                Remove(plaza, $"Fase: {name}");
            }
            Transform before = ChatChild(pip, "Charla (sin carrete)");
            AddTalker(before, "Pip", Dialogue("Pip_Plaza", Node("inicio", lines: new[]
            {
                Line("", "¡Mis flores, por todas partes! Y mi carrete… ¿Dónde habrá ido a parar?"),
            })), runner);
            Gate(plaza, before.gameObject, hiddenFrom: Id("carrete"));
            Transform after = ChatChild(pip, "Charla (con carrete)");
            AddTalker(after, "Pip", Dialogue("Pip_Camino", Node("inicio", setFlag: "pip_conocido", lines: new[]
            {
                Line("", "La cabaña de Brumo es la del oeste, pasada la plaza. Yo sujeto el farol y tú lo cuelgas."),
            })), runner);
            // En la cabaña calla: a su lado está el gancho del farol, y «Colgar farol» no tiene que competir con él.
            Gate(plaza, after.gameObject, shownFrom: Id("carrete_devuelto"), hiddenFrom: "pip_en_cabana");
            after.gameObject.SetActive(false);
            // En casa, con su padre (corto del farol, SandboxBuilder.Cabana.cs).
            Transform home = ChatChild(pip, "Charla (en casa)");
            AddTalker(home, "Pip", Dialogue("Pip_Casa", Node("inicio", lines: new[]
            {
                Line("", "Papá dice que los viajeros siempre vuelven por la plaza. ¡Allí te espero mañana!"),
            })), runner);
            Gate(plaza, home.gameObject, shownFrom: Id("pip_farol"));
            home.gameObject.SetActive(false);
        }

        static Transform ChatChild(Transform character, string name, float radius = 0.24f)
        {
            Transform chat = Group(name, character);
            var sphere = chat.gameObject.AddComponent<SphereCollider>();
            sphere.center = new Vector3(0f, 0.5f, 0f);
            sphere.radius = radius;
            return chat;
        }

        /// <summary>
        /// Los dos cortos de Pip sobre lo que ya monta BuildPipEvening (Pip de la tarde, su recorrido, el carrete del suelo y
        /// la devolución): el barril y el charco, la cesta, las flores que se le caen, el carrete que rueda y los pasos de cada corto.
        /// </summary>
        static void BuildPipCutscenes(Transform plaza, DialogueRunner runner, Transform player)
        {
            Transform pip = plaza.Find("Pip (tarde)");
            Transform reel = plaza.Find("Carrete (suelo)");
            var walk = pip.GetComponent<ScriptedWalk>();
            GameObject held = NpcPart(pip, "Carrete");

            BuildWateringBarrel(plaza);
            Transform basket = BuildBasket(pip);
            Transform[] flowers = BuildSpilledFlowers(plaza);
            Transform roll = LayReelOnItsSide(reel, out float radius);
            RollingProp rolling = BuildRollingReel(plaza, reel, roll, radius);

            BuildPipChats(plaza, pip, runner);
            ConfigurePipGuide(walk);
            BuildReelCutscene(plaza, runner, player, pip, reel, roll, radius, held != null ? held.transform : null, basket, flowers, rolling, walk);
            BuildThanksCutscene(plaza, runner, player, pip, walk);
        }

        /// <summary>Corto 1, unos 10,7 s (11,7 sin CorrerCarrete). Los segundos salen de lo que tarda Pip en llegar y de lo que rueda el carrete.</summary>
        static void BuildReelCutscene(Transform plaza, DialogueRunner runner, Transform player, Transform pip, Transform reel, Transform roll, float radius,
            Transform held, Transform basket, Transform[] flowers, RollingProp rolling, ScriptedWalk walk)
        {
            float run = PipRunSpeed(pip);
            Vector3 from = OnGround(PipCrossFrom), trip = OnGround(PipTrip), stumble = OnGround(PipStumble);
            Vector3[] route = ReelRoute.Select(OnGround).ToArray();
            Vector3[] first = Along(route, ReelCutsceneMeters);
            Vector3 cat = OnGround(WelcomeLanding) + Vector3.up * 0.05f;

            const float enter = 0.2f;
            float tripAt = enter + CutsceneScript.Seconds(run, -1f, from, trip);
            float release = tripAt + ReelReleaseAfterTrip;
            float landAt = release + 0.5f;
            float rolledAt = landAt + CutsceneScript.Seconds(0.85f, 0.3f, first);
            float lowShot = landAt + 0.5f, flowersShot = lowShot + 2.4f, back = flowersShot + 3.2f;
            var s = new CutsceneScript();

            // El gato, en su sitio del final de la bienvenida (si en el medio segundo de antes se movió, el corte no lo deja ver).
            CutsceneStep place = s.Move(0f, "El gato, en su sitio", player, 1f, -1f, cat);
            place.faceMovement = false;
            place.setYaw = true;
            place.yaw = 8f;

            // 1. A la altura de los ojos del gato (0,6 m) y detrás de él, que queda a la derecha del cuadro: Pip entra corriendo
            //    por la izquierda con el carrete en las manos y la cesta en el brazo, sin que el gato lo tape.
            CutsceneStep shoulder = s.Shot(0f, "1. Por encima del hombro del gato", CutsceneFrame.World,
                cat + new Vector3(-0.8f, 0.62f, -1.6f), cat + new Vector3(-0.1f, 0.4f, 2.4f), 40f);
            CutsceneScript.Slide(shoulder, tripAt, cat + new Vector3(-0.72f, 0.6f, -1.42f), cat + new Vector3(0.02f, 0.4f, 2.4f), 38f);
            // Sin clip: NpcAnimator elige CorrerCarrete o Llevar por la velocidad, y con los dos se le ve el carrete.
            CutsceneStep enters = s.Move(enter, "Pip entra corriendo", pip, run, -1f, from, trip);
            enters.sound = SoundKeys.StepEarth;
            enters.soundInterval = 0.2f;
            enters.volume = 0.4f;

            // 2. De cerca y de frente: tropieza y el carrete le salta de las manos hacia la cámara.
            // Abierto para que se vea a Pip entero al tropezar; baja al carrete cuando ya ha salido de sus manos (ReelReleaseAfterTrip).
            CutsceneStep close = s.Shot(tripAt - 0.35f, "2. El carrete salta", CutsceneFrame.World,
                OnGround(new Vector3(0.85f, 0f, -13.55f)) + Vector3.up * 0.4f, trip + new Vector3(0.25f, 0.42f, 0f), 42f);
            CutsceneScript.Slide(close, 1.75f, OnGround(new Vector3(0.82f, 0f, -13.45f)) + Vector3.up * 0.3f, route[0] + new Vector3(0.15f, 0.08f, -0.04f), 36f);
            CutsceneStep stumbles = s.Move(tripAt, "Tropieza", pip, 1.4f, 0.5f, trip, stumble);
            stumbles.arc = 0.06f;
            stumbles.clip = "Tropezar";
            s.Sound(tripAt, SoundKeys.StepEarth, pip);
            // Con la pieza todavía en la mano (Tropezar la sujeta): de ahí sale el carrete del suelo, y solo entonces se
            // esconde la de la mano. Ver ReelReleaseAfterTrip.
            CutsceneStep jumps = s.Toss(release, "El carrete sale de sus manos", reel, route[0], landAt - release, 0.3f, held);
            jumps.turnSpeed = 0f;
            jumps.roll = roll;
            jumps.rollRadius = radius;
            s.Piece(release, "Se queda sin él", pip, CutscenePieceAction.Hide, "Carrete");
            // La cesta se queda en su brazo; se le salen unas flores (matas del kit, lavanda y margaritas como las suyas).
            for (int i = 0; i < flowers.Length; i++)
            {
                s.Piece(release, "Se le salen flores de la cesta", flowers[i], CutscenePieceAction.Show);
                CutsceneStep falls = s.Toss(release, "", flowers[i], OnGround(PipFlowerSpots[i]), 0.5f + 0.06f * i, 0.3f + 0.05f * i, basket != null ? basket : held);
                falls.faceMovement = false;
            }
            s.Milestone(release, ReelFallenFlag);
            s.Sound(landAt, SoundKeys.Place, reel, 0.8f);
            s.Animate(tripAt + StumbleReactionAfterTrip, "Se mira las manos vacías y mira atrás", pip, "Sorpresa");
            s.Turn(landAt, "El gato lo sigue con la mirada", player, reel, 1.1f);

            // 3. A ras de suelo tras el carrete, que rueda soltando cinta hacia el charco.
            CutsceneStep rolls = s.Move(landAt, "Rueda soltando cinta", reel, 0.85f, 0.3f, first);
            rolls.turnSpeed = 0f;
            rolls.roll = roll;
            rolls.rollRadius = radius;
            CutsceneStep low = s.Shot(lowShot, "3. A ras de suelo, tras el carrete", CutsceneFrame.Follow,
                new Vector3(-0.62f, 0.2f, -0.34f), new Vector3(0.55f, 0.05f, 0.3f), 40f, reel);
            CutsceneScript.Slide(low, 2.4f, new Vector3(-0.5f, 0.24f, -0.6f), new Vector3(0.45f, 0.05f, 0.7f), 38f);
            CutsceneStep keeps = s.Add(CutsceneStepKind.Event, rolledAt + 0.01f, "Sigue solo, despacio, hasta la orilla");
            UnityEventTools.AddPersistentListener(keeps.action, rolling.Creep);

            // 4. Desde arriba y por detrás: Pip recoge sus flores a saltitos; a su derecha, al fondo, el carrete se aleja. Mira
            //    al noreste y hacia abajo, como la isométrica: la vuelta al juego es este mismo plano alejándose.
            // Más cerca que la primera prueba (Pip ocupaba un 31 % del alto; ahora un 42 %) sin acercar la vuelta a las copas.
            s.Shot(flowersShot, "4. Pip, de espaldas, con sus flores", CutsceneFrame.World,
                new Vector3(-2.17f, 1.64f, -14.04f), new Vector3(0.1f, 0.15f, -12f), 34f);
            CutsceneStep turned = s.Turn(flowersShot - 0.4f, "Se vuelve hacia las flores", pip, null, 0.35f);
            turned.setYaw = true;
            turned.yaw = PipGatherYaw;
            // Recoger es un bucle de 24 fotogramas (0,8 s): una flor por vuelta, cogida a mitad de clip.
            // Acaba antes del segundo Recoger: al dejar de hablar, NpcAnimator cambia de bucle.
            s.Line(flowersShot + 0.25f, pip, "", "¡Mis flores!", 1.4f);
            CutsceneStep hop1 = s.Toss(flowersShot + 0.1f, "Un saltito", pip, OnGround(PipFirstHop), 0.35f, 0.08f);
            hop1.faceMovement = false;
            Gather(s, flowersShot + 0.5f, pip, flowers[0]);
            CutsceneStep hop2 = s.Toss(flowersShot + 1.35f, "Otro", pip, OnGround(PipGather), 0.4f, 0.1f);
            hop2.faceMovement = false;
            Gather(s, flowersShot + 1.8f, pip, flowers[1], flowers[2]);
            s.Turn(flowersShot, "El gato sigue mirando el carrete", player, reel, 1.6f);

            s.Return(back, 1.6f);
            AddCutscene(plaza, ReelCutsceneName, Id("corto_carrete"), s, runner, player, "bienvenida_valdara",
                PipFirstLegWhen, null, 0f, 0.5f, walk);
        }

        const float GatherCycle = 24f / 30f;

        /// <summary>Recoge flores del suelo: una vuelta de Recoger por flor (si no tiene el clip, solo desaparecen), con su sonido.</summary>
        static void Gather(CutsceneScript script, float start, Transform pip, params Transform[] flowers)
        {
            script.Animate(start, "Recoge flores", pip, "Recoger").seconds = GatherCycle * flowers.Length;
            for (int i = 0; i < flowers.Length; i++)
            {
                float picked = start + GatherCycle * (i + 0.5f);
                script.Piece(picked, "Coge una flor", flowers[i], CutscenePieceAction.PickUp);
                script.Sound(picked, SoundKeys.Pickup, pip, 0.45f);
            }
        }

        /// <summary>
        /// Corto 2 (C01.04), donde esté Pip al devolvérselo; los planos van respecto a él y al gato. Lo abraza y la conversación
        /// sigue sola, avanzando con A, con la cámara por encima del hombro de quien escucha: las gracias, su nombre, dónde vive y
        /// por qué corre a la cabaña de Brumo. Después corre delante para enseñar el camino y queda el objetivo de seguirlo.
        /// Registra lo mismo que el momento de antes: «pip_gracias» consumido y «pip_conocido».
        /// </summary>
        static void BuildThanksCutscene(Transform plaza, DialogueRunner runner, Transform player, Transform pip, ScriptedWalk walk)
        {
            var s = new CutsceneScript();

            // A. Los dos de perfil. Pip ya abraza el carrete; se miran.
            CutsceneStep two = s.Shot(0f, "A. Los dos", CutsceneFrame.Pair, new Vector3(1.75f, 0.62f, 0.5f), new Vector3(0f, 0.48f, 0.5f), 40f, player, pip);
            two.nearSide = true;
            s.Turn(0f, "Pip mira al gato", pip, player, 0.4f);
            s.Turn(0f, "El gato mira a Pip", player, pip, 0.4f);
            s.Piece(0.1f, "Lo abraza", pip, CutscenePieceAction.PickUp, "Carrete");

            // B. La conversación entera (Pip_Carrete), que el jugador avanza con A; el corto espera a que acabe.
            CutsceneStep talk = s.Add(CutsceneStepKind.Dialogue, 1.1f, "Las gracias, su nombre, dónde vive y la cabaña");
            talk.dialogue = PipThanksDialogue();
            talk.speaker = "Pip";
            talk.target2 = pip;

            // C. Desde arriba, como la isométrica: corre delante hacia la cabaña con su carrete (CorrerCarrete, que NpcAnimator
            //    elige por la velocidad). Solo hasta la entrada de la plaza, donde empieza su tramo de ScriptedWalk, que sigue
            //    hacia la cabaña: si pasara de ella, al acabar el corto volvería atrás a buscarla.
            // Justo detrás de la conversación (que para el reloj en 1,1): el plano C sale en el mismo fotograma en que acaba.
            const float away = 1.11f;
            s.Milestone(away, PipGuideFlag);
            CutsceneStep objective = s.Add(CutsceneStepKind.Objective, away, "Sigue a Pip");
            objective.text = CabinObjective;
            // Si ya habló con Brumo, el objetivo que vale es el del farol.
            objective.skipIfReached = "brumo_conocido";
            s.Shot(away, "C. Corre delante", CutsceneFrame.Follow, new Vector3(-2.3f, 2.2f, -2.3f), new Vector3(-0.2f, 0.3f, 1f), 36f, player);
            CutsceneStep leaves = s.Move(away + 0.05f, "Corre hacia la cabaña", pip, Mathf.Max(1.6f, PipRunSpeed(pip)), -1f, OnGround(PipPlazaEntry));
            leaves.fromCurrent = true;
            leaves.seconds = 2.2f;
            leaves.sound = SoundKeys.StepEarth;
            leaves.soundInterval = 0.2f;
            leaves.volume = 0.4f;
            // Si ya fue a la plaza (o a la cabaña de Brumo), sigue desde donde está con ScriptedWalk.
            leaves.skipIfReached = "plaza_cruzada|brumo_conocido";
            CutsceneStep looks = s.Turn(away + 0.1f, "El gato lo mira irse", player, pip, 1.6f);
            looks.curve = AnimationCurve.Linear(0f, 0f, 1f, 1f);
            s.Return(away + 0.75f, 1.5f);

            // Con la devolución registrada basta (también al cargar una partida guardada justo entonces), cerca de Pip.
            AddCutscene(plaza, ThanksCutsceneName, Id("pip_gracias"), s, runner, player, Id("carrete_devuelto"), new[] { "noche" }, pip, 3f, 0f, walk);
        }

        // ---------- Piezas del corto ----------

        /// <summary>El barril de regar los parterres y su charco, en la hierba del borde sur de la plaza (fuera de los pasos).</summary>
        static void BuildWateringBarrel(Transform plaza)
        {
            Transform group = Group("Barril de regar y charco", plaza);
            Prop(group, "Barril", OnGround(WateringBarrel), 20f, new Vector3(0.55f, 0.7f, 0.55f));
            // Tierra mojada y, encima, el agua: dos manchas cada una para que el borde no sea un óvalo perfecto.
            Material wet = ExistingMat("Tierra oscura", new Color(0.25f, 0.2f, 0.15f)), water = ExistingMat("Agua", new Color(0.24f, 0.45f, 0.6f));
            foreach (var (at, size, yaw) in new[] { (PuddleCenter, new Vector2(1.34f, 0.92f), 18f), (PuddleCenter + new Vector3(0.24f, 0f, 0.42f), new Vector2(0.78f, 0.62f), -30f) })
                Stain(group, "Tierra mojada", at, size, yaw, 0.006f, wet);
            foreach (var (at, size, yaw) in new[] { (PuddleCenter, new Vector2(1.1f, 0.7f), 18f), (PuddleCenter + new Vector3(0.22f, 0f, 0.36f), new Vector2(0.5f, 0.4f), -30f) })
                Stain(group, "Charco", at, size, yaw, 0.011f, water);
        }

        static void Stain(Transform parent, string name, Vector3 at, Vector2 size, float yaw, float height, Material material)
        {
            GameObject stain = Part(PrimitiveType.Cylinder, name, parent, OnGround(at) + Vector3.up * height, new Vector3(size.x, 0.002f, size.y), material, Quaternion.Euler(0f, yaw, 0f));
            stain.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
        }

        /// <summary>El material del juego si ya existe, sin volver a escribirlo.</summary>
        static Material ExistingMat(string name, Color color, bool emissive = false)
        {
            var material = AssetDatabase.LoadAssetAtPath<Material>($"{MaterialFolder}/{name}.mat");
            return material != null ? material : Mat(name, color, emissive);
        }

        const string BasketPath = Root + "/Art/Models/Cesta.fbx";
        const string BasketBone = "LeftForeArm";
        /// <summary>Del modelador: con Pip en CorrerCarrete, fotograma 0, y la raíz en el origen, el origen de la cesta (su base).</summary>
        static readonly Vector3 BasketInRunPose = new Vector3(-0.1309f, 0.1625f, 0.0509f);
        /// <summary>Grados que se ladea la boca de la cesta hacia el cuerpo (Pip mira a +Z; la cesta va a su izquierda, en −X).</summary>
        const float BasketTilt = 24f;

        /// <summary>
        /// La cesta de flores (Cesta.fbx: margaritas y lavanda, 0,103 m) colgada de su antebrazo izquierdo. Se coloca en la pose
        /// del modelador y se emparenta al hueso conservando el sitio; la pose se saca de una copia de Pip en una escena de
        /// vista previa, así que su modelo en la escena no se toca. Va con él siempre: en el tropezón se queda en el brazo.
        /// </summary>
        static Transform BuildBasket(Transform pip)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(BasketPath);
            Transform bone = Child(pip.Find("Visual"), BasketBone);
            if (model == null || bone == null)
            {
                Debug.LogWarning($"[El Bosque] Pip sin cesta: falta {BasketPath} o su hueso {BasketBone}");
                return null;
            }
            Matrix4x4 local = BonePose("Pip", BasketBone, "CorrerCarrete").inverse
                * Matrix4x4.TRS(BasketInRunPose, Quaternion.Euler(0f, 0f, -BasketTilt), Vector3.one);
            var basket = (GameObject)PrefabUtility.InstantiatePrefab(model, bone);
            basket.name = "Cesta";
            basket.transform.localPosition = local.GetColumn(3);
            basket.transform.localRotation = local.rotation;
            basket.transform.localScale = local.lossyScale;
            foreach (Renderer renderer in basket.GetComponentsInChildren<Renderer>(true))
                renderer.sharedMaterials = renderer.sharedMaterials.Select(m => NpcMat("Pip", m)).ToArray();
            return basket.transform;
        }

        /// <summary>Dónde queda un hueso con el personaje en el origen y un clip en su primer fotograma.</summary>
        static Matrix4x4 BonePose(string character, string boneName, string clipName)
        {
            string path = NpcImport.ModelPath(character);
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            AnimationClip clip = AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().FirstOrDefault(c => c.name == clipName);
            if (clip == null) Debug.LogWarning($"[El Bosque] {character} no tiene {clipName}: la cesta se coloca con la pose de reposo del modelo");
            var scene = EditorSceneManager.NewPreviewScene();
            try
            {
                var copy = (GameObject)Object.Instantiate(model);
                UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(copy, scene);
                copy.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                if (clip != null) clip.SampleAnimation(copy, 0f);
                Transform bone = Child(copy.transform, boneName);
                return bone != null ? bone.localToWorldMatrix : Matrix4x4.identity;
            }
            finally
            {
                EditorSceneManager.ClosePreviewScene(scene);
            }
        }

        static Transform Child(Transform root, string name) =>
            root == null ? null : root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == name);

        /// <summary>
        /// Las flores que se le salen de la cesta en el tropezón: tres matas pequeñas del kit (lavanda y margaritas, como las de
        /// la cesta), abiertas hacia fuera, escondidas hasta entonces. Las recoge en el mismo corto: después no existen.
        /// </summary>
        static Transform[] BuildSpilledFlowers(Transform plaza)
        {
            Transform group = Group("Flores que se caen", plaza);
            var flowers = new List<Transform>();
            foreach (var (piece, scale, yaw, lean) in new[] { ("Flores_Violetas", 0.3f, 10f, 24f), ("Flores_Blancas", 0.26f, 130f, 34f), ("Flores_Violetas", 0.24f, 250f, 30f) })
            {
                Transform flower = Group("Flor", group);
                flower.localRotation = Quaternion.Euler(0f, yaw, 0f);
                GameObject visual = Kit(piece, flower, Vector3.zero, 0f, scale);
                visual.transform.localRotation = Quaternion.Euler(lean, 0f, 0f);
                flower.gameObject.SetActive(false);
                flowers.Add(flower);
            }
            return flowers.ToArray();
        }

        /// <summary>
        /// El carrete del suelo, tumbado sobre su canto para que ruede: un eje a la altura de su radio con el modelo dentro, el
        /// agujero del carrete hacia los lados. Su colisión y su punto de interacción no cambian.
        /// </summary>
        static Transform LayReelOnItsSide(Transform reel, out float radius)
        {
            Transform axle = reel.Find("Eje");
            Transform model = axle != null ? axle.Find("Carrete") : reel.Find("Carrete");
            reel.localScale = Vector3.one;
            if (axle != null && model != null)
            {
                radius = axle.localPosition.y;
                return axle;
            }
            if (model == null)
            {
                // Sin el FBX todavía: se mueve igual, pero no se ve.
                radius = 0.041f;
                axle = Group("Eje", reel);
                axle.localPosition = Vector3.up * radius;
                return axle;
            }
            // Sin girar: la caja de un cilindro girado saldría más ancha que él.
            reel.rotation = Quaternion.identity;
            Bounds bounds = MeshBounds(model);
            radius = bounds.extents.x;
            axle = Group("Eje", reel);
            axle.localPosition = Vector3.up * radius;
            model.SetParent(axle, true);
            model.position += axle.position - bounds.center;
            axle.localRotation = Quaternion.Euler(0f, 0f, 90f);
            return axle;
        }

        /// <summary>Caja de las mallas en el mundo, también con el objeto apagado.</summary>
        static Bounds MeshBounds(Transform root)
        {
            Bounds? bounds = null;
            foreach (MeshFilter filter in root.GetComponentsInChildren<MeshFilter>(true))
            {
                if (filter.sharedMesh == null) continue;
                Bounds local = filter.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    Vector3 corner = local.center + Vector3.Scale(local.extents, new Vector3((i & 1) * 2 - 1, (i >> 1 & 1) * 2 - 1, (i >> 2 & 1) * 2 - 1));
                    Vector3 world = filter.transform.localToWorldMatrix.MultiplyPoint3x4(corner);
                    if (bounds == null) bounds = new Bounds(world, Vector3.zero);
                    else
                    {
                        Bounds b = bounds.Value;
                        b.Encapsulate(world);
                        bounds = b;
                    }
                }
            }
            return bounds ?? new Bounds(root.position, Vector3.one * 0.08f);
        }

        /// <summary>Lo que hace rodar el carrete fuera del corto, con su cinta por el suelo y su brillo en isométrica.</summary>
        static RollingProp BuildRollingReel(Transform plaza, Transform reel, Transform roll, float radius)
        {
            Vector3[] route = ReelRoute.Select(OnGround).ToArray();
            reel.SetPositionAndRotation(route[0], Quaternion.LookRotation(Vector3.ProjectOnPlane(route[1] - route[0], Vector3.up)));

            // De cara a la cámara: el material del juego descarta las caras de atrás, y tumbada mirando arriba no se veía.
            Transform ribbon = Group("Cinta desenrollada", reel);
            var line = ribbon.gameObject.AddComponent<LineRenderer>();
            line.useWorldSpace = true;
            line.alignment = LineAlignment.View;
            line.generateLightingData = true;
            line.shadowCastingMode = ShadowCastingMode.Off;
            line.widthMultiplier = 0.028f;
            line.numCornerVertices = 3;
            line.positionCount = 0;
            line.sharedMaterial = ExistingMat("Cinta violeta", new Color(0.55f, 0.3f, 0.75f), emissive: true);

            Transform glow = Group("Brillo", reel);
            glow.localPosition = new Vector3(0f, 0.16f, 0f);
            var light = glow.gameObject.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = new Color(0.86f, 0.72f, 1f);
            light.range = 1.3f;
            light.intensity = 1.6f;
            light.shadows = LightShadows.None;
            var hover = glow.gameObject.AddComponent<Hover>();
            SetFloat(hover, "height", 0f);
            SetFloat(hover, "period", 1.4f);
            SetFloat(hover, "pulseAmount", 0.55f);
            SetRef(hover, "pulse", light);
            glow.gameObject.SetActive(false);

            var rolling = Group("Carrete rodando", plaza).gameObject.AddComponent<RollingProp>();
            SetRef(rolling, "prop", reel);
            SetRef(rolling, "roll", roll);
            SetFloat(rolling, "radius", radius);
            Set(rolling, "path", p =>
            {
                p.arraySize = route.Length;
                for (int i = 0; i < route.Length; i++) p.GetArrayElementAtIndex(i).vector3Value = route[i];
            });
            SetFloat(rolling, "creepSpeed", 0.3f);
            SetFloat(rolling, "gameScale", ReelGameScale);
            SetRef(rolling, "glow", glow.gameObject);
            SetRef(rolling, "trail", line);
            SetString(rolling, "fallenKey", ReelFallenFlag);
            SetString(rolling, "takenKey", Id("carrete"));
            return rolling;
        }

        /// <summary>Los primeros <paramref name="meters"/> de un camino.</summary>
        static Vector3[] Along(Vector3[] path, float meters)
        {
            var cut = new List<Vector3> { path[0] };
            for (int i = 1; i < path.Length; i++)
            {
                float span = Vector3.Distance(path[i - 1], path[i]);
                if (meters <= span)
                {
                    cut.Add(Vector3.Lerp(path[i - 1], path[i], meters / span));
                    return cut.ToArray();
                }
                meters -= span;
                cut.Add(path[i]);
            }
            return cut.ToArray();
        }

        // ---------- Aplicar a la escena abierta ----------

        /// <summary>
        /// Monta (o rehace) los cortos de Pip en la escena de Valdara abierta, sin reconstruir la región, y la guarda. También
        /// pone al día una escena montada antes de los cortos: quita el momento «gracias por el carrete», cambia el primer
        /// tramo de Pip y deja el carrete del suelo a cargo de RollingProp.
        /// </summary>
        [MenuItem("El Bosque/Cortos/Montar los cortos de Pip en la escena abierta")]
        public static void ApplyPipCutscenesMenu() => Debug.Log(ApplyPipCutscenes());

        public static string ApplyPipCutscenes()
        {
            if (EditorApplication.isPlaying) return "Sal de Play antes de montar los cortos";
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath) return "La escena abierta no es Valdara: " + scene.path;
            GameObject world = GameObject.Find("Mundo");
            Transform plaza = world != null ? world.transform.Find("Plaza") : null;
            Transform pip = plaza != null ? plaza.Find("Pip (tarde)") : null;
            Transform reel = plaza != null ? plaza.Find("Carrete (suelo)") : null;
            var motor = Object.FindAnyObjectByType<CatMotor>();
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            if (pip == null || reel == null || motor == null || runner == null) return "Faltan Pip, el carrete, el gato o el diálogo: reconstruye Valdara";
            if (pip.Find("Visual") == null) return "Pip no tiene su modelo: instala antes los personajes y reconstruye Valdara";

            Ids = "valdara";
            DefineChannels();
            foreach (string name in new[] { ReelCutsceneName, ThanksCutsceneName, "Barril de regar y charco", "Carrete rodando", "Flores que se caen", "Fase: Ramo de Pip", "Pip: gracias por el carrete" })
                Remove(plaza, name);
            Remove(pip, "Ramo de Pip");
            Transform arm = Child(pip.Find("Visual"), BasketBone);
            if (arm != null) Remove(arm, "Cesta");
            Remove(reel, "Cinta desenrollada");
            Remove(reel, "Brillo");

            var handOver = pip.Find("Devolver el carrete").GetComponent<RepairSpot>();
            for (int i = handOver.Repaired.GetPersistentEventCount() - 1; i >= 0; i--) UnityEventTools.RemovePersistentListener(handOver.Repaired, i);
            EditorUtility.SetDirty(handOver);

            var walk = pip.GetComponent<ScriptedWalk>();
            SetRef(walk, "dropped", null);
            Set(walk, "legs", p =>
            {
                SerializedProperty leg = p.GetArrayElementAtIndex(0);
                SerializedProperty when = leg.FindPropertyRelative("when");
                when.arraySize = PipFirstLegWhen.Length;
                for (int i = 0; i < PipFirstLegWhen.Length; i++) when.GetArrayElementAtIndex(i).stringValue = PipFirstLegWhen[i];
                SerializedProperty points = leg.FindPropertyRelative("points");
                points.arraySize = 1;
                points.GetArrayElementAtIndex(0).vector3Value = OnGround(PipGather);
                leg.FindPropertyRelative("endYaw").floatValue = PipGatherYaw;
                leg.FindPropertyRelative("dropAt").intValue = 0;
                if (p.arraySize > 2)
                {
                    SerializedProperty cabin = p.GetArrayElementAtIndex(2).FindPropertyRelative("when");
                    cabin.arraySize = PipCabinLegWhen.Length;
                    for (int i = 0; i < PipCabinLegWhen.Length; i++) cabin.GetArrayElementAtIndex(i).stringValue = PipCabinLegWhen[i];
                }
                // A casa, con su padre, al acabar el corto del farol (donde lo deja el corto: no vuelve a caminar).
                if (p.arraySize == 3)
                {
                    p.arraySize = 4;
                    SerializedProperty home = p.GetArrayElementAtIndex(3);
                    SerializedProperty homeWhen = home.FindPropertyRelative("when");
                    homeWhen.arraySize = 1;
                    homeWhen.GetArrayElementAtIndex(0).stringValue = Id("pip_farol");
                    home.FindPropertyRelative("waitForControl").boolValue = false;
                    SerializedProperty homePoints = home.FindPropertyRelative("points");
                    homePoints.arraySize = 1;
                    homePoints.GetArrayElementAtIndex(0).vector3Value = OnGround(PipHome);
                    home.FindPropertyRelative("speed").floatValue = 3.4f;
                    home.FindPropertyRelative("endYaw").floatValue = PipHomeYaw;
                    home.FindPropertyRelative("dropAt").intValue = -1;
                    home.FindPropertyRelative("arrivedFlag").stringValue = "pip_en_casa";
                }
            });

            BuildPipCutscenes(plaza, runner, motor.transform);
            BuildCabinCutscenes(world.transform, runner, motor.transform);
            BuildBridgeCutscene(world.transform, runner, motor.transform);
            BuildDialogueStaging(world.transform, runner, motor.transform);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            return "Cortos montados: " + string.Join(", ", world.GetComponentsInChildren<Cutscene>(true).Select(c => $"{c.name} ({c.Steps.Count} pasos)"));
        }

        static void Remove(Transform parent, string name)
        {
            Transform found = parent.Find(name);
            if (found != null) Object.DestroyImmediate(found.gameObject);
        }
    }
}
