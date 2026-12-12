using System.Linq;
using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// C02.02 «La cinta y la caja» hecha visible (paquete R3): las dos puntadas de la cinta, Brumo que la mira a la luz del farol,
    /// la caja que se abre (hoja, aguja, campanilla), el hilo dorado y las dos puntadas que quedan en la hoja. Orden: cinta → caja
    /// (guardar la prueba) → fragmento → soporte (elegir el ancla). La caja guarda la firma, no a Pip.
    /// Todo es incremental e idempotente sobre Valdara: <see cref="ApplyCintaYCaja"/> y el menú. Las notas de los pasos que añade
    /// empiezan por «C02.02 ·» para poder quitarlas y volver a ponerlas.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string NotaC0202 = "C02.02 · ";
        const string RibbonModelPath = Root + "/Art/CabanaHuesped/CintaDePip.fbx";
        const string LightRibbonName = "Cinta a la luz";
        const string RibbonFilmId = "valdara.corto_caja_testigos";
        const string LanternFilmId = "valdara.corto_farol";

        /// <summary>Dónde se queda el gato al lado de la caja mientras dura su corto (oeste-suroeste de la caja).</summary>
        static Vector3 CatAtBox => OnGround(CajaLocal(new Vector3(-0.62f, 0f, -0.34f)));
        /// <summary>Brumo se acerca un paso al farol para sostener la cinta a su luz.</summary>
        static readonly Vector3 BrumoAtLamp = new Vector3(-26.55f, 0f, 3.3f);

        /// <summary>La caja de testigos ya fuera de la cabaña (donde la deja Brumo en el corto del farol).</summary>
        static Vector3 CajaFuera => OnGround(WitnessBoxOut) + Vector3.up * 0.04f;
        static Vector3 CajaLocal(Vector3 local) => CajaFuera + Quaternion.Euler(0f, WitnessBoxOutYaw, 0f) * local;

        // ---------- Diálogos ----------

        /// <summary>
        /// Brumo presta la caja después del regalo de Pip. El efecto se descubre al usarla.
        /// </summary>
        static DialogueAsset BrumoCajaDialogue() => Dialogue("Brumo_Caja", Node("inicio", lines: new[]
        {
            Line("", "Mira, te presto mi caja de testigos. Aquí puedes guardar tus cosas.", "Senalar", OnGround(WitnessBoxOut)),
            Line("", "¿Probamos con la cinta que te regaló Pip?"),
            Line("", "Desátala del farol, ponla sobre la hoja y toca la campanilla."),
            Line("", "Luego te dejaré la caja dentro de la cabaña, junto a la cama."),
        }));

        // ---------- Piezas ----------

        /// <summary>El modelo de la cinta de Pip (el mismo de la retirada del amanecer) con sus tres materiales.</summary>
        static void DressAsRibbon(GameObject go)
        {
            var cloth = AssetDatabase.LoadAssetAtPath<GameObject>(RibbonModelPath).GetComponentInChildren<MeshFilter>(true);
            var velvet = Mat("Seda ciruela de Pip", new Color(.27f, .078f, .39f));
            var seam = Mat("Orillo violeta de Pip", new Color(.49f, .23f, .63f));
            var knot = Mat("Nudo ciruela de Pip", new Color(.34f, .12f, .44f));
            var filter = go.GetComponent<MeshFilter>();
            if (!filter) filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = cloth.sharedMesh;
            var render = go.GetComponent<MeshRenderer>();
            if (!render) render = go.AddComponent<MeshRenderer>();
            render.sharedMaterials = cloth.GetComponent<MeshRenderer>().sharedMaterials
                .Select(m => m.name == "NudoVioleta" ? knot : m.name == "BordeDeLavanda" ? seam : velvet).ToArray();
        }

        /// <summary>La cinta que Brumo sostiene a la luz: una pieza suelta del mundo, oculta hasta el corto.</summary>
        static Transform BuildLightRibbon(Transform parent)
        {
            Remove(parent, LightRibbonName);
            var go = new GameObject(LightRibbonName);
            go.transform.SetParent(parent, false);
            DressAsRibbon(go);
            go.SetActive(false);
            return go.transform;
        }

        /// <summary>
        /// Dos puntadas desiguales en el cabo del lazo violeta del farol (distintas de largo, de sitio y de inclinación): lo que
        /// Pip cosió con su hilo. Se ven en el primer plano del corto del farol.
        /// </summary>
        static void AddRibbonStitches(Transform bow)
        {
            Remove(bow, "Puntadas");
            Transform stitches = Group("Puntadas", bow);
            Material thread = Mat("Hilo crema de las puntadas", new Color(0.95f, 0.88f, 0.66f));
            // El cabo derecho del lazo (BuildLanternRibbon): centro (0,014; −0,045; −0,002) y inclinación −12° en z.
            Vector3 tail = new Vector3(0.014f, -0.045f, -0.002f);
            Quaternion tilt = Quaternion.Euler(0f, 0f, -12f);
            foreach (var (along, length, angle) in new[] { (-0.008f, 0.0125f, 9f), (0.014f, 0.0078f, -17f) })
            {
                Vector3 at = tail + tilt * new Vector3(0f, along, -0.0046f);
                Part(PrimitiveType.Cube, "Puntada", stitches, at, new Vector3(length, 0.0016f, 0.0012f), thread, tilt * Quaternion.Euler(0f, 0f, angle));
            }
        }

        /// <summary>
        /// La caja de testigos abierta: tapa levantada, forro, hoja con sus renglones, aguja y campanilla; la cinta sobre la hoja, el
        /// hilo dorado de la campanilla a la cinta y las dos puntadas doradas que quedan dibujadas. Todo oculto salvo la tapa cerrada: el
        /// corto lo enseña por piezas. También, mientras la cinta está sin registrar, un brillo suave en el borde de la tapa (señal en el
        /// mundo, no solo en el cuaderno). La ceremonia la lleva el corto, no WitnessBox.
        /// </summary>
        static void DressWitnessBox(Transform box)
        {
            foreach (string name in new[] { "Tapa abierta", "Interior de la caja", "Brillo de la caja", "Fase: Brillo de la caja" }) Remove(box, name);
            Material wood = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            // Tapa levantada 100° sobre el borde de atrás (z +0,185): su centro sube y se echa un poco atrás.
            Part(PrimitiveType.Cube, "Tapa abierta", box, new Vector3(0f, 0.492f, 0.217f), new Vector3(0.52f, 0.03f, 0.37f), wood,
                Quaternion.Euler(100f, 0f, 0f)).SetActive(false);

            Transform inside = Group("Interior de la caja", box);
            Part(PrimitiveType.Cube, "Forro", inside, new Vector3(0f, 0.3035f, 0f), new Vector3(0.46f, 0.007f, 0.31f),
                Mat("Forro de la caja", new Color(0.2f, 0.065f, 0.07f)));
            // Pergamino apagado, no «Papel»: la lámpara de la puerta está a medio metro y un blanco se quema.
            Material paper = Mat("Pergamino de testigos", new Color(0.5f, 0.43f, 0.31f));
            Transform sheet = Group("Hoja", inside);
            sheet.localPosition = new Vector3(-0.02f, 0.3095f, 0f);
            sheet.localRotation = Quaternion.Euler(0f, -3f, 0f);
            Part(PrimitiveType.Cube, "Papel", sheet, Vector3.zero, new Vector3(0.26f, 0.004f, 0.20f), paper);
            Material ink = Mat("Tinta de la hoja", new Color(0.17f, 0.13f, 0.11f));
            foreach (float z in new[] { -0.06f, -0.025f, 0.01f, 0.045f })
                Part(PrimitiveType.Cube, "Renglón", sheet, new Vector3(0f, 0.0023f, z), new Vector3(0.2f, 0.0006f, 0.0025f), ink);
            Part(PrimitiveType.Cylinder, "Aguja", inside, new Vector3(0.145f, 0.3125f, -0.09f), new Vector3(0.004f, 0.045f, 0.004f),
                Mat("Acero de la aguja", new Color(0.62f, 0.66f, 0.72f)), Quaternion.Euler(0f, 25f, 90f));

            // Una campanilla pequeña: boca ancha, cuerpo estrecho y mango con pomo.
            // Comparte el bronce del soporte de la plaza. El menú del porche debe conservar su acabado.
            Material bronze = AssetDatabase.LoadAssetAtPath<Material>(MaterialFolder + "/Bronce de los testigos.mat");
            if (!bronze) bronze = Mat("Bronce de los testigos", new Color(.71f, .48f, .17f));
            Transform bell = Group("Campanilla de la caja", inside);
            bell.localPosition = new Vector3(-0.175f, 0.307f, 0.075f);
            Part(PrimitiveType.Cylinder, "Boca", bell, new Vector3(0f, 0.005f, 0f), new Vector3(0.052f, 0.004f, 0.052f), bronze);
            Part(PrimitiveType.Sphere, "Cuerpo", bell, new Vector3(0f, 0.022f, 0f), new Vector3(0.038f, 0.044f, 0.038f), bronze);
            Part(PrimitiveType.Cylinder, "Mango", bell, new Vector3(0f, 0.055f, 0f), new Vector3(0.008f, 0.013f, 0.008f), wood);
            Part(PrimitiveType.Sphere, "Pomo", bell, new Vector3(0f, 0.072f, 0f), new Vector3(0.016f, 0.016f, 0.016f), wood);

            Transform marks = Group("Puntadas en la hoja", inside);
            Material gold = Mat("Puntada dorada", new Color(1f, 0.74f, 0.22f), emissive: true);
            // Las mismas dos de la cinta: una más larga y otra más corta, torcidas al revés. En la parte de la hoja que la
            // cinta no tapa (atrás, a la izquierda), con grosor suficiente para verse en el plano de la hoja.
            Part(PrimitiveType.Cube, "Puntada larga", marks, new Vector3(-0.088f, 0.3127f, 0.062f), new Vector3(0.068f, 0.002f, 0.008f), gold, Quaternion.Euler(0f, 9f, 0f));
            Part(PrimitiveType.Cube, "Puntada corta", marks, new Vector3(-0.1f, 0.3127f, 0.022f), new Vector3(0.042f, 0.002f, 0.008f), gold, Quaternion.Euler(0f, -16f, 0f));
            marks.gameObject.SetActive(false);
            inside.gameObject.SetActive(false);

            // La cinta puesta sobre la hoja: la del modelo, tumbada (el nudo hacia el sur y arriba, los cabos hacia el norte).
            Transform proof = box.Find("Cinta sobre la caja");
            proof.gameObject.SetActive(false);
            DressAsRibbon(proof.gameObject);
            proof.localScale = Vector3.one;
            proof.localPosition = new Vector3(0.03f, 0.335f, -0.055f);
            proof.localRotation = Quaternion.Euler(-90f, 14f, 0f);

            // El hilo dorado une el latón de la campanilla y la tela de la cinta (guion C02.02), con una comba.
            Transform threadObject = box.Find("Hilo dorado");
            var line = threadObject.GetComponent<LineRenderer>();
            line.positionCount = 3;
            line.SetPositions(new[] { new Vector3(-0.175f, 0.38f, 0.075f), new Vector3(-0.07f, 0.415f, 0.02f), new Vector3(0.03f, 0.345f, -0.055f) });
            line.widthMultiplier = 0.007f;
            // Emisivo y con normales: sin ellas el sombreador no puede iluminar la línea y salía como una vara oscura.
            line.generateLightingData = true;
            line.sharedMaterial = Mat("Hilo de la campanilla", new Color(1f, 0.74f, 0.24f), emissive: true);
            line.enabled = true;
            threadObject.gameObject.SetActive(false);
            // La ceremonia la lleva el corto: WitnessBox ya no enseña ni esconde estas dos piezas.
            var witness = box.GetComponent<WitnessBox>();
            SetRef(witness, "proofVisual", null);
            SetRef(witness, "goldenThread", null);

            // Señal en el mundo: borde dorado de la tapa y una luz suave, desde que el gato lleva la cinta hasta que se registra.
            Transform glow = Group("Brillo de la caja", box);
            Material rim = Mat("Brillo dorado de la caja", new Color(1f, 0.78f, 0.35f), emissive: true);
            // Ancho a propósito: desde la cámara isométrica la caja ocupa unos 70 píxeles y un filo de 1 cm no se ve.
            foreach (float z in new[] { -0.17f, 0.17f }) Part(PrimitiveType.Cube, "Borde", glow, new Vector3(0f, 0.332f, z), new Vector3(0.54f, 0.014f, 0.045f), rim);
            foreach (float x in new[] { -0.245f, 0.245f }) Part(PrimitiveType.Cube, "Borde", glow, new Vector3(x, 0.332f, 0f), new Vector3(0.045f, 0.014f, 0.39f), rim);
            var light = Group("Luz", glow).gameObject.AddComponent<Light>();
            light.transform.localPosition = new Vector3(0f, 0.5f, 0f);
            light.type = LightType.Point;
            light.color = new Color(1f, 0.8f, 0.45f);
            light.range = 1.6f;
            light.intensity = 1.6f;
            light.shadows = LightShadows.None;
            Gate(box, glow.gameObject, shownFrom: Id("pip_farol"), hiddenFrom: "prueba_cinta_preservada");
            glow.gameObject.SetActive(false);
            EditorUtility.SetDirty(box.gameObject);
        }

        // ---------- Corto del farol: primer plano de las dos puntadas ----------

        /// <summary>
        /// Al atar Pip su cinta al farol, un primer plano del cabo con las dos puntadas, y de vuelta al plano del porche. El resto del
        /// corto no cambia de tiempos (los planos A2–A5 empiezan después).
        /// </summary>
        static void AddRibbonCloseUp(CutsceneScript s, Transform hook)
        {
            Vector3 bow = hook.TransformPoint(LanternRibbonAt);
            CutsceneStep close = s.Shot(3.55f, NotaC0202 + "Primer plano: las dos puntadas", CutsceneFrame.World,
                bow + new Vector3(-0.18f, 0.07f, -0.64f), bow + new Vector3(0.005f, -0.035f, 0f), 22f);
            close.blend = 0.25f;
            CutsceneStep back = s.Shot(5.35f, NotaC0202 + "Vuelve al porche", CutsceneFrame.World,
                new Vector3(-27.05f, 0.8f, 0.55f), new Vector3(-27.4f, 0.52f, 2.4f), 40f);
            back.blend = 0.3f;
        }

        // ---------- Corto de la caja ----------

        /// <summary>
        /// La ceremonia de C02.02 en cámara: Brumo sube la cinta a la luz del farol, abre la caja, el gato coloca la cinta sobre la
        /// hoja y suena la campanilla. Las puntadas quedan en el papel. La cinta vuelve al bolso y la caja a la cabaña.
        /// El plano del pozo lo añade <see cref="PresentarDerivacionEnLaCaja"/>.
        /// </summary>
        static void AddWitnessCeremony(CutsceneScript s, Transform player, Transform box, Transform brumo, Transform lightRibbon)
        {
            // Brumo, de tres cuartos entre el farol y la cámara: la mano derecha (0,21; 0,40; 0,10 en su postura de reposo) queda
            // a la vista y del lado de la luz, y la cinta va en ella, no flotando.
            const float brumoYaw = 215f;
            Vector3 hold = OnGround(BrumoAtLamp) + Quaternion.Euler(0f, brumoYaw, 0f) * new Vector3(0.21f, 0.4f, 0.1f)
                + new Vector3(0f, 0.03f, -0.06f);
            // Alta, para que la tapa de la caja no tape la mano.
            Vector3 lampView = hold + new Vector3(-0.16f, 0.48f, -1.53f);
            Vector3 onSheet = CajaLocal(new Vector3(0.03f, 0.335f, -0.055f));

            // B1. Desde el suroeste: la caja, el farol detrás y Brumo en el borde.
            CutsceneStep wide = s.Shot(0f, "B1. La caja", CutsceneFrame.World, new Vector3(-28.2f, 0.7f, 1f), new Vector3(-26.75f, 0.42f, 2.55f), 38f);
            CutsceneScript.Slide(wide, 3.3f, new Vector3(-28.05f, 0.7f, 1.15f), new Vector3(-26.75f, 0.42f, 2.58f), 36f);
            // WitnessBox ya no enseña nada: la cinta y el hilo salen cuando toca.
            s.Piece(0f, NotaC0202 + "La cinta aún no está en la caja", box, CutscenePieceAction.Hide, "Cinta sobre la caja");
            s.Piece(0f, NotaC0202 + "El hilo aún no", box, CutscenePieceAction.Hide, "Hilo dorado");
            // Brumo deja el mazo: en esa mano va la cinta.
            s.Piece(0f, NotaC0202 + "Brumo deja el mazo", brumo, CutscenePieceAction.Hide, "Brumo_Mazo");
            CutsceneStep catIn = s.Move(0f, NotaC0202 + "El gato, junto a la caja", player, 1.4f, -1f, CatAtBox);
            catIn.fromCurrent = true;
            catIn.faceMovement = true;
            s.Turn(0.9f, "El gato mira la caja", player, box, 0.3f);

            // Brumo se acerca al farol y sostiene la cinta a su luz.
            CutsceneStep walk = s.Move(0.1f, NotaC0202 + "Brumo se acerca al farol", brumo, 1.2f, -1f, OnGround(BrumoAtLamp));
            walk.fromCurrent = true;
            walk.faceMovement = true;
            CutsceneStep toLight = s.Turn(0.9f, NotaC0202 + "Brumo mira el farol", brumo, null, 0.3f);
            toLight.setYaw = true;
            toLight.yaw = brumoYaw;
            Hold(toLight, 2.3f);
            s.Animate(1.0f, NotaC0202 + "Brumo alza la cinta", brumo, "Senalar").seconds = 2.3f;
            CutsceneStep place = s.Move(1.02f, NotaC0202 + "La cinta, a la altura de su mano", lightRibbon, 1f, -1f, hold);
            place.faceMovement = false;
            place.setYaw = true;
            place.yaw = Mathf.Atan2(lampView.x - hold.x, lampView.z - hold.z) * Mathf.Rad2Deg;
            s.Piece(1.05f, NotaC0202 + "Brumo sostiene la cinta", lightRibbon, CutscenePieceAction.Show);
            s.Sound(1.05f, SoundKeys.Pickup, lightRibbon, 0.6f);
            // B1b. Desde el sur: la cinta en la mano de Brumo, su cara y el farol que la ilumina.
            s.Shot(1.1f, NotaC0202 + "B1b. A la luz del farol", CutsceneFrame.World, lampView, hold + new Vector3(-0.06f, 0.09f, 0f), 40f).blend = 0.5f;
            s.Line(1.2f, brumo, "Brumo", "Mira esas dos puntadas. Una larga y otra cortita.", 3.1f);

            // La caja se abre.
            const float open = 3.5f;
            s.Piece(open, NotaC0202 + "La tapa se levanta", box, CutscenePieceAction.Hide, "Tapa");
            s.Piece(open, NotaC0202 + "La tapa, abierta", box, CutscenePieceAction.Show, "Tapa abierta");
            s.Piece(open, NotaC0202 + "Hoja, aguja y campanilla", box, CutscenePieceAction.Show, "Interior de la caja");
            s.Sound(open, SoundKeys.Place, box, 0.7f);
            s.Turn(open, "Brumo mira al gato", brumo, player, 0.4f);
            s.Shot(open + 0.05f, NotaC0202 + "B2. Dentro de la caja", CutsceneFrame.World, CajaLocal(new Vector3(0.1f, 0.64f, -0.8f)),
                CajaLocal(new Vector3(0f, 0.33f, 0.03f)), 34f).blend = 0.45f;
            // El gato la coloca.
            s.Animate(open + 0.4f, NotaC0202 + "El gato coloca la cinta", player, "Usar").seconds = 0.8f;
            s.Toss(open + 0.45f, NotaC0202 + "La cinta va a la caja", lightRibbon, onSheet, 0.7f, 0.09f);
            s.Piece(open + 1.15f, NotaC0202 + "La cinta deja la mano", lightRibbon, CutscenePieceAction.Hide);
            s.Piece(open + 1.15f, NotaC0202 + "La cinta, sobre la hoja", box, CutscenePieceAction.Show, "Cinta sobre la caja");
            s.Sound(open + 1.15f, SoundKeys.Place, box, 0.5f);

            // Suena la campanilla; el hilo dorado une el latón a la tela; la hoja guarda las dos puntadas.
            const float ring = open + 1.75f;
            s.Animate(ring, "Hace sonar la campanilla", player, "Resonar");
            s.Sound(ring + 0.05f, SoundKeys.BellRing, player, 0.9f);
            s.Piece(ring + 0.25f, NotaC0202 + "El hilo une el latón y la tela", box, CutscenePieceAction.Show, "Hilo dorado");
            CutsceneStep sheet = s.Shot(ring + 0.4f, NotaC0202 + "B3. La hoja", CutsceneFrame.World, CajaLocal(new Vector3(0.02f, 0.6f, -0.46f)),
                CajaLocal(new Vector3(0f, 0.31f, 0f)), 28f);
            sheet.blend = 0.4f;
            CutsceneScript.Slide(sheet, 4.2f, CajaLocal(new Vector3(0.02f, 0.58f, -0.5f)), CajaLocal(new Vector3(0f, 0.31f, 0f)), 30f);
            s.Piece(ring + 0.95f, NotaC0202 + "Las dos puntadas, en la hoja", box, CutscenePieceAction.Show, "Puntadas en la hoja");
            s.Sound(ring + 0.95f, SoundKeys.Place, box, 0.35f);
            s.Piece(ring + 2.0f, "El hilo se apaga", box, CutscenePieceAction.Hide, "Hilo dorado");
            s.Line(ring + 1.1f, brumo, "Brumo", "¿Ves? Ahora están en el papel. La cinta te la quedas tú.", 3.6f);

            // La cinta vuelve al bolso y la caja se cierra. R = «La cinta vuelve al bolso»: de él cuentan los tiempos del final.
            const float returns = ring + 5.1f;
            s.Animate(returns - 0.35f, "La recoge", player, "Usar").seconds = 0.7f;
            s.Piece(returns, "La cinta vuelve al bolso", box, CutscenePieceAction.Hide, "Cinta sobre la caja");
            s.Sound(returns, SoundKeys.Pickup, box, 0.7f);
            s.Piece(returns + 0.3f, NotaC0202 + "La caja se cierra (tapa)", box, CutscenePieceAction.Show, "Tapa");
            s.Piece(returns + 0.3f, NotaC0202 + "La caja se cierra (abierta)", box, CutscenePieceAction.Hide, "Tapa abierta");
            s.Piece(returns + 0.3f, NotaC0202 + "La caja se cierra (interior)", box, CutscenePieceAction.Hide, "Interior de la caja");
            s.Sound(returns + 0.3f, SoundKeys.Place, box, 0.6f);
            // Un corte al interior evita que la caja atraviese la fachada. Su destino es la
            // posición de autoría, junto a la cama, también al omitir la secuencia o recargar.
            Vector3 home = box.position;
            float inside = returns + .55f;
            s.Shot(inside, NotaC0202 + "Junto a la cama", CutsceneFrame.World,
                home + new Vector3(.75f, .69f, -.72f), home + Vector3.up * .2f, 42f);
            var putAway = s.Move(inside, NotaC0202 + "Brumo guarda la caja", box, 0f, -1f, home + Vector3.up * .12f, home);
            putAway.seconds = .38f;
            putAway.setYaw = true;
            putAway.yaw = box.eulerAngles.y;
            putAway.faceMovement = false;
            s.Sound(inside + .36f, SoundKeys.Place, box, .48f);
            s.Piece(inside, NotaC0202 + "Brumo recupera el mazo", brumo, CutscenePieceAction.Show, "Brumo_Mazo");
            s.Line(inside + .65f, brumo, "Brumo", InvitacionAlPozo, 4.15f).note = NotaInvitacionAlPozo;
            s.Return(inside + 4.85f, 1.2f);
        }

        // ---------- Aplicar a Valdara ----------

        [MenuItem("El Bosque/Cortos/Aplicar la cinta y la caja de testigos (C02.02)")]
        public static void ApplyCintaYCajaMenu() => Debug.Log(ApplyCintaYCaja());

        /// <summary>
        /// Pone en Valdara abierta lo de C02.02: diálogos de Brumo, puntadas del lazo, caja abierta, primer plano en el corto del farol
        /// y el corto de la caja entero (y su final hacia el soporte). No guarda la escena: quien lo llame la guarda en su turno.
        /// </summary>
        public static string ApplyCintaYCaja()
        {
            var scene = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || scene.path != ValdaraPath) return "Abre Valdara en edición.";
            // Los menús sueltos no pasan por la construcción de la escena: sin esto, Id() daría «sandbox.…» y las puertas no abrirían.
            Ids = "valdara";
            Transform world = scene.GetRootGameObjects().Single(root => root.name == "Mundo").transform;
            Transform cabin = world.Find("Cabaña de Brumo"), hook = world.Find("Gancho del farol"), brumo = world.Find("Brumo");
            Transform box = cabin.Find("Caja de testigos");
            Transform player = Object.FindAnyObjectByType<CatMotor>().transform;

            BrumoDialogue();
            BrumoCajaDialogue();
            MoraPlazaDialogue();
            AssetDatabase.SaveAssetIfDirty(AssetDatabase.LoadAssetAtPath<DialogueAsset>(DataFolder + "/Dialogues/Mora_Plaza.asset"));
            Set(Object.FindAnyObjectByType<RouteProgress>(), "steps", steps =>
            {
                for (int i = 0; i < steps.arraySize; i++)
                {
                    var step = steps.GetArrayElementAtIndex(i);
                    if (step.FindPropertyRelative("key").stringValue == Id("pip_farol"))
                        step.FindPropertyRelative("objective").stringValue = "Pon la cinta de Pip en la caja del porche y toca la campanilla.";
                }
            });
            SetString(box.GetComponent<MovedByStory>(), "until", RibbonFilmId);
            var pipCamino = world.GetComponentsInChildren<Talker>(true)
                .FirstOrDefault(t => t.Conversation && t.Conversation.name == "Pip_Camino");
            if (pipCamino) SetString(pipCamino, "reminder", ReminderFor("Pip_Camino"));
            AssetDatabase.SaveAssetIfDirty(AssetDatabase.LoadAssetAtPath<DialogueAsset>(DataFolder + "/Dialogues/Brumo.asset"));
            AssetDatabase.SaveAssetIfDirty(AssetDatabase.LoadAssetAtPath<DialogueAsset>(DataFolder + "/Dialogues/Brumo_Caja.asset"));

            AddRibbonStitches(hook.Find(LanternRibbonName));
            DressWitnessBox(box);
            Transform lightRibbon = BuildLightRibbon(world);

            var cuts = world.GetComponentsInChildren<Cutscene>(true);
            var lantern = cuts.Single(c => c.PersistentId == LanternFilmId);
            // Conservar el relevo del farol y las animaciones instaladas. Solo cambia el
            // parlamento en el patio y el instante de regreso a Brumo. Repetir no suma desfases.
            float home = lantern.Steps.Single(step => step.note == "A3. Pip y Elio en su puerta").start;
            var greeting = lantern.Steps.Single(step => step.kind == CutsceneStepKind.Line &&
                step.speaker == "Pip" && Mathf.Abs(step.start - (home + 3.3f)) < .01f);
            greeting.text = PipCuentaElFarol;
            greeting.seconds = CutsceneScript.ReadingSeconds(PipCuentaElFarol);
            float back = lantern.Steps.Single(step => step.note == "A4. Brumo y la caja").start;
            float shift = greeting.start + greeting.seconds + .15f - back;
            foreach (var step in lantern.Steps)
                if (step.start >= back - .06f) step.start += shift;
            lantern.Steps.RemoveAll(step => step.note != null && step.note.StartsWith(NotaC0202));
            var closeUp = new CutsceneScript();
            AddRibbonCloseUp(closeUp, hook);
            lantern.Steps.AddRange(closeUp.Steps);
            EditorUtility.SetDirty(lantern);

            var film = cuts.Single(c => c.PersistentId == RibbonFilmId);
            var script = new CutsceneScript();
            NightSequence night = Object.FindAnyObjectByType<NightSequence>();
            if (night != null) NightEvent(script, 0f, "La tarde cae sobre Valdara", night.BeginNightForChoice);
            AddWitnessCeremony(script, player, box, brumo, lightRibbon);
            film.Steps.Clear();
            film.Steps.AddRange(script.Steps);
            EditorUtility.SetDirty(film);
            Transform stage = world.Find(GrupoClaridad);
            Transform post = stage != null ? stage.Find(NombreSoporte) : null;
            if (post != null) PresentarDerivacionEnLaCaja(world, post);

            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
            return $"Cinta y caja (C02.02) aplicadas: corto del farol {lantern.Steps.Count} pasos, corto de la caja {film.Steps.Count} pasos. Guarda la escena.";
        }
    }
}
