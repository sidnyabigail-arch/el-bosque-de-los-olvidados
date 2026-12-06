using System.Linq;
using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Resonance;
using UnityEditor;
using UnityEditor.Events;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// C02.02 «La cinta y la caja de testigos», en dos cortos alrededor de las dos acciones del jugador, que se conservan y
    /// son breves (colgar el farol, registrar la cinta):
    /// 1. «El farol y la cinta», al colgar el farol con Pip delante: Pip lo sujeta y le ata su cinta violeta «para
    ///    distinguirlo entre los de la plaza»; charlan de Elio (se avanza con A) y Pip corre a casa; se le ve llegar con su
    ///    padre a la puerta. De vuelta en la cabaña, Brumo ha sacado su caja de testigos, reconoce la campanilla y explica qué
    ///    hacer; el gato desata la cinta del farol para registrarla.
    /// 2. «La caja de testigos», al registrarla: suena la campanilla, el hilo dorado une la cinta y la caja un instante,
    ///    Brumo dice su frase del guion y la cinta vuelve al bolso.
    /// La cinta la regala Pip en la cabaña, como dice el guion.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string CabinCutsceneName = "Corto: El farol y la cinta";
        const string WitnessCutsceneName = "Corto: La caja de testigos";
        const string LanternRibbonName = "Cinta del farol";

        // Alrededor del gancho del farol (LanternHook), junto a la puerta: el gato delante del farol y Pip a su derecha.
        static Vector3 CatAtLantern => LanternHook + new Vector3(-0.3f, 0f, -0.85f);
        static Vector3 PipSteady => LanternHook + new Vector3(0.35f, 0f, -0.45f);
        static Vector3 CatUntie => LanternHook + new Vector3(-0.1f, 0f, -0.5f);
        /// <summary>Donde deja Brumo la caja de testigos que saca de la cabaña: a la izquierda de su banco, junto al farol.</summary>
        static readonly Vector3 WitnessBoxOut = new Vector3(-26.85f, 0f, 2.95f);
        const float WitnessBoxOutYaw = 15f;
        /// <summary>La cinta atada al poste del farol, a la altura de las manos de Pip (local al gancho).</summary>
        static readonly Vector3 LanternRibbonAt = new Vector3(0f, 0.5f, -0.045f);

        // Pip llega a casa: corre por el camino del sur hasta su padre, en el patio, delante de la puerta.
        static readonly Vector3 PipHomeFrom = new Vector3(28.05f, 0f, -1.15f);
        static readonly Vector3 PipHome = new Vector3(27.35f, 0f, 1f);
        const float PipHomeYaw = 230f;
        /// <summary>Trote de niño, como cuando guía al gato (ScriptedWalk): con el carrete, CorrerCarrete al ritmo de su avance.</summary>
        const float PipHomeRun = 1.9f;

        /// <summary>Los dos cortos de la cabaña. Pip, Elio, Brumo, el gancho y la caja ya están en la escena.</summary>
        static void BuildCabinCutscenes(Transform world, DialogueRunner runner, Transform player)
        {
            Transform cabin = world.Find("Cabaña de Brumo");
            Transform hook = world.Find("Gancho del farol");
            Transform box = cabin.Find("Caja de testigos");
            Transform brumo = world.Find("Brumo");
            Transform elio = world.Find("Elio (tarde)");
            Transform pip = world.Find("Plaza/Pip (tarde)");
            foreach (string name in new[] { CabinCutsceneName, WitnessCutsceneName }) Remove(cabin, name);

            // El farol ya no regala la cinta con un mensaje: lo hace el corto.
            Remove(hook, "Pip: la cinta violeta");
            var hang = hook.Find("Colgar el farol").GetComponent<RepairSpot>();
            for (int i = hang.Repaired.GetPersistentEventCount() - 1; i >= 0; i--) UnityEventTools.RemovePersistentListener(hang.Repaired, i);
            EditorUtility.SetDirty(hang);

            Transform ribbon = BuildLanternRibbon(hook);
            PrepareWitnessBox(box);
            // La cinta de la muñeca de Pip se queda en el farol: desde el corto ya no la lleva (también al cargar).
            GameObject wrist = NpcPart(pip, "Cinta_Violeta");
            if (wrist != null)
            {
                Remove(pip, "Fase: Cinta_Violeta");
                Gate(pip, wrist, hiddenFrom: Id("pip_farol"));
            }
            BuildElioChats(elio, runner);

            BuildLanternCutscene(cabin, runner, player, hook, ribbon, box, brumo, elio, pip);
            BuildWitnessCutscene(cabin, runner, player, box, brumo);
        }

        static Material PanoVioletaDelFarol() => Mat("Paño violeta del farol", new Color(.42f,.16f,.58f));

        public static void ApplyContinuidadDeLaCinta()
        {
            var corto = Object.FindObjectsByType<Cutscene>(FindObjectsInactive.Include)
                .Single(c => c.PersistentId == "valdara.corto_farol");
            var despegar = corto.Steps.Single(s => s.kind == CutsceneStepKind.Piece && s.part == "Cinta_Violeta" && s.pieceAction == CutscenePieceAction.Hide);
            var enPoste = corto.Steps.Single(s => s.note == "La cinta, en el poste").target;
            foreach (var lienzo in enPoste.GetComponentsInChildren<Renderer>(true)) lienzo.sharedMaterial = PanoVioletaDelFarol();
            SincronizarMunecaConPoste(corto.Steps, despegar.target);
            EditorUtility.SetDirty(corto);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(corto.gameObject.scene);
        }

        static void SincronizarMunecaConPoste(System.Collections.Generic.List<CutsceneStep> pasos, Transform pip)
        {
            Transform fase = pip.Find("Fase: Cinta_Violeta");
            if (!fase) return;
            const string alSoltar = "El corto toma el control de la cinta de Pip";
            const string alTerminar = "La muñeca vuelve a seguir el registro de la entrega";
            pasos.RemoveAll(p => p.note == alSoltar || p.note == alTerminar);
            var suelta = pasos.Single(p => p.kind == CutsceneStepKind.Piece && p.part == "Cinta_Violeta" && p.pieceAction == CutscenePieceAction.Hide);
            var entrega = pasos.Single(p => p.kind == CutsceneStepKind.Milestone && p.flag.EndsWith(".pip_farol"));
            var transicion = new CutsceneScript();
            transicion.Piece(suelta.start - .04f, alSoltar, fase, CutscenePieceAction.Hide);
            transicion.Piece(entrega.start + .04f, alTerminar, fase, CutscenePieceAction.Show);
            pasos.AddRange(transicion.Steps);
        }

        /// <summary>Un lazo violeta pequeño en el poste del farol (nudo, dos bucles y dos cabos), oculto hasta que Pip lo ata.</summary>
        static Transform BuildLanternRibbon(Transform hook)
        {
            Remove(hook, LanternRibbonName);
            Transform bow = Group(LanternRibbonName, hook);
            bow.localPosition = LanternRibbonAt;
            Material violet = PanoVioletaDelFarol();
            Part(PrimitiveType.Cube, "Nudo", bow, Vector3.zero, new Vector3(0.03f, 0.03f, 0.02f), violet);
            foreach (float side in new[] { -1f, 1f })
            {
                Part(PrimitiveType.Cube, "Bucle", bow, new Vector3(side * 0.035f, 0.012f, 0f), new Vector3(0.05f, 0.026f, 0.012f), violet,
                    Quaternion.Euler(0f, 0f, side * 28f));
                Part(PrimitiveType.Cube, "Cabo", bow, new Vector3(side * 0.014f, -0.045f, -0.002f), new Vector3(0.014f, 0.07f, 0.008f), violet,
                    Quaternion.Euler(0f, 0f, side * -12f));
            }
            bow.gameObject.SetActive(false);
            return bow;
        }

        /// <summary>
        /// La caja de testigos: Brumo la saca de la cabaña en el corto del farol y se queda fuera (MovedByStory). Su ceremonia
        /// dura lo que el corto de registrarla, que oculta antes el hilo dorado (un instante) y la cinta (vuelve al bolso).
        /// </summary>
        static void PrepareWitnessBox(Transform box)
        {
            var witness = box.GetComponent<WitnessBox>();
            SetFloat(witness, "ceremonySeconds", 9f);
            foreach (MovedByStory old in box.GetComponents<MovedByStory>()) Object.DestroyImmediate(old);
            var moved = box.gameObject.AddComponent<MovedByStory>();
            SetString(moved, "key", Id("pip_farol"));
            Set(moved, "position", p => p.vector3Value = OnGround(WitnessBoxOut) + Vector3.up * 0.04f);
            SetFloat(moved, "yaw", WitnessBoxOutYaw);
        }

        /// <summary>Elio, como Pip: una charla por fase en un hijo con su esfera. Después del corto, Pip ya está en casa.</summary>
        static void BuildElioChats(Transform elio, DialogueRunner runner)
        {
            if (elio == null) return;
            var old = elio.GetComponent<Talker>();
            if (old != null) Object.DestroyImmediate(old);
            Transform world = elio.parent;
            foreach (string name in new[] { "Charla (Pip fuera)", "Charla (Pip en casa)" })
            {
                Remove(elio, name);
                Remove(world, $"Fase: {name}");
            }
            Transform away = ChatChild(elio, "Charla (Pip fuera)", 0.3f);
            AddTalker(away, "Elio", SimpleDialogue("Elio_Puerta",
                Line("", "Pip ha ido a la plaza con flores. Si lo ves, recuérdale que vuelva antes de que oscurezca.")), runner);
            Gate(world, away.gameObject, hiddenFrom: Id("pip_farol"));
            Transform home = ChatChild(elio, "Charla (Pip en casa)", 0.3f);
            AddTalker(home, "Elio", SimpleDialogue("Elio_Casa",
                Line("", "Gracias por mandármelo a casa antes de que oscurezca. No para de hablar de tu farol.")), runner);
            Gate(world, home.gameObject, shownFrom: Id("pip_farol"));
            home.gameObject.SetActive(false);
        }

        const float InicioCharlaSobreElio = 7f;

        public static void ApplyLecturaDeLaCinta()
        {
            var lantern = Object.FindObjectsByType<Cutscene>(FindObjectsInactive.Include)
                .Single(c => c.PersistentId == "valdara.corto_farol");
            var opening = lantern.Steps.Single(s => s.kind == CutsceneStepKind.Dialogue && s.note == "Charla sobre Elio");
            float previous = opening.start;
            float offset = InicioCharlaSobreElio - previous;
            if (Mathf.Approximately(offset, 0f)) return;
            foreach (var step in lantern.Steps)
                if (step.start >= previous) step.start += offset;
            EditorUtility.SetDirty(lantern);
        }

        /// <summary>
        /// Corto 1 (C02.02), al colgar el farol. Lo que se avanza con A es la charla de Elio y lo que explica Brumo; lo demás va
        /// solo. Al final, «pip_farol»: Pip está en casa, la caja fuera y el objetivo es registrar la cinta.
        /// </summary>
        static void BuildLanternCutscene(Transform cabin, DialogueRunner runner, Transform player, Transform hook, Transform ribbon,
            Transform box, Transform brumo, Transform elio, Transform pip)
        {
            var s = new CutsceneScript();
            ItemDefinition ribbonItem = Item("Cinta", "cinta", "cinta violeta", "cintas violetas");

            // A1. Desde el sur y bajo: el gato a la izquierda, Pip a la derecha sujetando el farol recién colgado, el poste en
            //     medio con la fachada detrás y Brumo en el borde, en su banco (medido con tools/pendiente/cortos/medir).
            s.Shot(0f, "A1. El farol", CutsceneFrame.World, new Vector3(-27.05f, 0.8f, 0.55f), new Vector3(-27.4f, 0.52f, 2.4f), 40f);
            CutsceneStep catIn = s.Move(0f, "El gato, delante del farol", player, 1.2f, -1f, OnGround(CatAtLantern));
            catIn.fromCurrent = true;
            catIn.faceMovement = true;
            CutsceneStep pipIn = s.Move(0f, "Pip corre a sujetarlo", pip, 2f, 0.8f, OnGround(PipSteady));
            pipIn.fromCurrent = true;
            pipIn.faceMovement = true;
            s.Turn(0.6f, "Pip mira el farol", pip, hook, 0.3f);
            s.Turn(0.7f, "El gato mira el farol", player, hook, 0.3f);
            s.Animate(0.7f, "Lo sujeta", pip, "Llevar").seconds = 1.6f;
            s.Line(0.8f, pip, "Pip", "¡Quieto, que se balancea!… ¡Ya está!");
            // Se agacha al poste y le ata su cinta: la de la muñeca pasa al farol.
            s.Animate(2.6f, "Ata la cinta", pip, "Recoger").seconds = 1.3f;
            s.Line(2.7f, pip, "Pip", FraseCintaDePip);
            s.Piece(2.9f, "La cinta deja la muñeca", pip, CutscenePieceAction.Hide, "Cinta_Violeta");
            s.Piece(3.4f, "La cinta, en el poste", ribbon, CutscenePieceAction.Show);
            s.Sound(3.4f, SoundKeys.Place, hook, 0.5f);
            s.Turn(4.1f, "Pip mira al gato", pip, player, 0.35f);
            s.Turn(4.1f, "El gato mira a Pip", player, pip, 0.35f);

            // La charla sobre Elio, que se avanza con A.
            CutsceneStep elioTalk = s.Add(CutsceneStepKind.Dialogue, InicioCharlaSobreElio, "Charla sobre Elio");
            elioTalk.dialogue = Dialogue("Pip_Elio", Node("inicio", lines: new[]
            {
                Line("Tú", "¿Y tu padre? ¿No te espera?"),
                Line("", "Papá hace los ramos de toda la plaza. Siempre tiene las manos llenas de tierra."),
                Line("", "Dice que cada ramo es para acordarse de alguien."),
                Line("", "¡Uy, que oscurece! Me espera en la puerta. ¡Hasta mañana!"),
            }));
            elioTalk.speaker = "Pip";
            elioTalk.target2 = pip;

            // A2. Detrás del gato: Pip se va corriendo por el camino, delante de Brumo.
            const float away = InicioCharlaSobreElio + .01f;
            s.Shot(away, "A2. Pip se va", CutsceneFrame.World, new Vector3(-28.9f, 0.85f, 1.6f), new Vector3(-25.6f, 0.35f, 1.4f), 40f);
            CutsceneStep leaves = s.Move(away + 0.05f, "Corre a casa", pip, PipHomeRun, -1f,
                OnGround(PipSteady), OnGround(new Vector3(-26.9f, 0f, 1.4f)), OnGround(new Vector3(-24.6f, 0f, 0.9f)));
            leaves.fromCurrent = true;
            leaves.faceMovement = true;
            leaves.sound = SoundKeys.StepEarth;
            leaves.soundInterval = 0.2f;
            leaves.volume = 0.4f;
            CutsceneStep looks = s.Turn(away + 0.1f, "El gato lo mira irse", player, pip, 1.3f);
            looks.curve = AnimationCurve.Linear(0f, 0f, 1f, 1f);

            // A3. En casa de Pip: llega corriendo hasta su padre, en el patio delante de la puerta. Los dos juntos.
            float home = away + 1.95f;
            s.Shot(home, "A3. Pip y Elio en su puerta", CutsceneFrame.World, new Vector3(26.35f, 0.95f, -2.05f), new Vector3(27.25f, 0.55f, 1.05f), 34f);
            CutsceneStep arrives = s.Move(home, "Llega a casa", pip, PipHomeRun, 0.6f, OnGround(PipHomeFrom), OnGround(PipHome));
            arrives.faceMovement = true;
            arrives.sound = SoundKeys.StepEarth;
            arrives.soundInterval = 0.22f;
            arrives.volume = 0.35f;
            if (elio != null)
            {
                s.Turn(home + 0.5f, "Elio lo ve llegar", elio, pip, 0.45f);
                s.Line(home + 0.5f, elio, "Elio", "¡Ahí estás! Justo antes de que oscurezca.");
                s.Animate(home + 1.2f, "Elio lo saluda", elio, "Saludar");
                s.Turn(home + 1.5f, "Pip mira a su padre", pip, elio, 0.3f);
            }
            s.Line(home + 3.3f, pip, "Pip", "¡Papá, he sujetado el farol del viajero!");

            // Mientras, Brumo ha sacado la caja de testigos de la cabaña y la ha dejado junto a su banco.
            float back = home + 6.1f;
            CutsceneStep boxOut = s.Move(back - 0.05f, "La caja, fuera", box, 1f, -1f, OnGround(WitnessBoxOut) + Vector3.up * 0.04f);
            boxOut.faceMovement = false;
            boxOut.setYaw = true;
            boxOut.yaw = WitnessBoxOutYaw;

            // A4. Brumo junto a su caja; reconoce la campanilla y explica qué se hace (se avanza con A).
            s.Shot(back, "A4. Brumo y la caja", CutsceneFrame.World, new Vector3(-27.2f, 0.95f, 0.6f), new Vector3(-26.75f, 0.45f, 2.6f), 38f);
            Hold(s.Turn(back, "Brumo mira al gato", brumo, player, 0.5f), 3f);
            s.Turn(back + 0.1f, "El gato mira a Brumo", player, brumo, 0.4f);
            CutsceneStep brumoTalk = s.Add(CutsceneStepKind.Dialogue, back + 0.7f, "Brumo y la caja de testigos");
            brumoTalk.dialogue = Dialogue("Brumo_Caja", Node("inicio", lines: new[]
            {
                Line("", "Esa campanilla es de campanero. No sé qué te trae, pero sé lo que se hace con ella."),
                Line("", "He sacado de la cabaña mi caja de testigos.", "Senalar", OnGround(WitnessBoxOut)),
                Line("", "Pon dentro algo que te hayan dado hoy y haz sonar la campanilla."),
            }));
            brumoTalk.speaker = "Brumo";
            brumoTalk.target2 = brumo;

            // A5. Desde el oeste, de cerca: el gato de perfil desata la cinta del poste; detrás, la caja y Brumo.
            float untie = back + 0.71f;
            s.Shot(untie, "A5. La cinta", CutsceneFrame.World, new Vector3(-29f, 0.75f, 1.7f), new Vector3(-27.4f, 0.45f, 2.6f), 40f);
            CutsceneStep catOver = s.Move(untie, "El gato va al poste", player, 1f, -1f, OnGround(CatUntie));
            catOver.fromCurrent = true;
            catOver.faceMovement = true;
            s.Turn(untie + 0.45f, "Mira la cinta", player, hook, 0.25f);
            s.Animate(untie + 0.7f, "La desata", player, "Usar");
            s.Piece(untie + 1.05f, "La cinta deja el poste", ribbon, CutscenePieceAction.Hide);
            s.Sound(untie + 1.05f, SoundKeys.Pickup, hook, 0.7f);
            CutsceneStep give = s.Add(CutsceneStepKind.GiveItem, untie + 1.1f, "Al bolso");
            give.item = ribbonItem;
            give.amount = 1;
            s.Milestone(untie + 1.9f, Id("pip_farol"));
            s.Return(untie + 1.9f, 1.3f);

            // Al colgar el farol (también al cargar justo después), con el gato cerca. Pip y su ScriptedWalk esperan.
            var walk = pip.GetComponent<ScriptedWalk>();
            SincronizarMunecaConPoste(s.Steps, pip);
            AddCutscene(cabin, CabinCutsceneName, Id("corto_farol"), s, runner, player, Id("gancho_farol"), new[] { "noche", Id("pip_farol") },
                hook, 3f, 0.35f, walk);
        }

        /// <summary>Corto 2 (C02.02), al registrar la cinta en la caja: la campanilla, el hilo, Brumo y la cinta al bolso.</summary>
        static void BuildWitnessCutscene(Transform cabin, DialogueRunner runner, Transform player, Transform box, Transform brumo)
        {
            var s = new CutsceneScript();
            // Registrar la cinta es la señal visible para que la tarde caiga. El corto empieza todavía
            // de día y la transición de TimeOfDay ocurre sobre la caja, antes de mostrar el hilo dorado.
            // El evento queda guardado en el corto y NightSequence lo hace idempotente para partidas antiguas.
            NightSequence night = Object.FindAnyObjectByType<NightSequence>();
            if (night != null) NightEvent(s, 0f, "La tarde cae sobre Valdara", night.BeginNightForChoice);
            // B1. Desde el suroeste: la caja a la izquierda del gato (con su hilo), Brumo a la derecha y el farol al fondo.
            //     Desde el sur la caja queda tapada por el gato (medido con tools/pendiente/cortos/medir).
            CutsceneStep shot = s.Shot(0f, "B1. La caja", CutsceneFrame.World, new Vector3(-28.2f, 0.7f, 1f), new Vector3(-26.75f, 0.42f, 2.55f), 38f);
            CutsceneScript.Slide(shot, 7.5f, new Vector3(-28.05f, 0.7f, 1.15f), new Vector3(-26.75f, 0.42f, 2.58f), 36f);
            s.Turn(0f, "El gato mira la caja", player, box, 0.25f);
            s.Turn(1.2f, "Mira a Brumo", player, brumo, 0.35f);
            s.Turn(5.75f, "Vuelve a la caja", player, box, 0.3f);
            // El hilo dorado (WitnessBox) une la cinta y la campanilla un instante.
            s.Animate(0.15f, "Hace sonar la campanilla", player, "Resonar");
            s.Sound(0.2f, SoundKeys.BellRing, player, 0.9f);
            s.Piece(1.4f, "El hilo se apaga", box, CutscenePieceAction.Hide, "Hilo dorado");
            Hold(s.Turn(1f, "Brumo mira al gato", brumo, player, 0.5f), 6.6f);
            s.Line(1.5f, brumo, "Brumo", "El recuerdo de alguien puede fallar. Por eso guardamos también una prueba.");
            s.Animate(6.1f, "La recoge", player, "Usar");
            s.Piece(6.4f, "La cinta vuelve al bolso", box, CutscenePieceAction.Hide, "Cinta sobre la caja");
            s.Sound(6.4f, SoundKeys.Pickup, box, 0.7f);
            s.Line(6.5f, null, "", "La cinta vuelve al bolso.", 1.8f);
            s.Return(7.7f, 1.2f);
            AddCutscene(cabin, WitnessCutsceneName, Id("corto_caja_testigos"), s, runner, player, "prueba_cinta_preservada", new string[0],
                box, 3.5f, 0f);
        }

        /// <summary>
        /// Un giro que se sostiene: llega en lo que dure el giro y se queda así <paramref name="hold"/> segundos más, para
        /// que NpcAnimator (returnToStartYaw) no lo devuelva a su banco mientras habla sin conversación.
        /// </summary>
        static CutsceneStep Hold(CutsceneStep turn, float hold)
        {
            float total = turn.seconds + hold;
            float reach = Mathf.Clamp01(turn.seconds / total);
            turn.curve = new AnimationCurve(new Keyframe(0f, 0f, 0f, 0f), new Keyframe(reach, 1f, 0f, 0f), new Keyframe(1f, 1f, 0f, 0f));
            turn.seconds = total;
            return turn;
        }
    }
}
