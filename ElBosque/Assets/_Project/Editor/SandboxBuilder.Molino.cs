using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEditor;
using UnityEditor.Events;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// El molino de Valdara (S08–S09, §9.7) acción por acción: el pulso en el patio revela una
    /// conexión bajo la puerta; la puerta y el vestíbulo están en TER; una caja guiada por un carril
    /// con tope sirve de peldaño para la palanca alta, que abre el cuarto de mantenimiento; el diario
    /// se lee en INS y al cerrarlo suena un golpe único; placa testigo, pieza, soporte y tres símbolos;
    /// la resonancia restaura el circuito (rueda, conexión del este, voces y copia de la placa) y
    /// Mora espera en el patio. El cuarto queda en ISO porque el pulso solo se usa en ISO (§11).
    /// Origen local: el umbral de la puerta, mirando al norte (hacia dentro).
    /// </summary>
    public static partial class SandboxBuilder
    {
        static void BuildMill(Transform world, GameObject cat, CameraDirector director, DialogueRunner runner)
        {
            var input = cat.GetComponent<PlayerInputReader>();
            Transform mill = Group("Molino", world);
            mill.localPosition = MillDoor;

            BuildMillShell(mill);
            BuildMillDoor(mill);
            BuildPatio(mill, runner);
            BuildVestibule(mill);
            BuildMaintenanceRoom(mill, director, input, runner);
        }

        // ---------- Edificio ----------

        static void BuildMillShell(Transform mill)
        {
            // Interior de 7,6 × 14 m y 3,2 m de alto; el muro divisorio (z = 7,6) separa el vestíbulo
            // del cuarto de mantenimiento. Cada muro se oculta por separado si tapa al gato (§11.9).
            Material stone = Mat("Piedra del molino", new Color(0.62f, 0.58f, 0.5f));
            Material roof = Mat("Tejado", new Color(0.42f, 0.2f, 0.18f));
            const float h = 3.2f, t = 0.25f, doorW = 1.1f, doorH = 1.9f;
            Box("Suelo", mill, new Vector3(0f, 0.02f, 7f), new Vector3(7.6f, 0.04f, 14f), Mat("Suelo madera", new Color(0.62f, 0.47f, 0.3f)));

            Transform south = Occluder("Fachada sur", mill);
            float side = (8.1f - doorW) / 2f;
            Box("Muro sur izq.", south, new Vector3(-(doorW + side) / 2f, h / 2, 0f), new Vector3(side, h, t), stone);
            Box("Muro sur der.", south, new Vector3((doorW + side) / 2f, h / 2, 0f), new Vector3(side, h, t), stone);
            Box("Dintel", south, new Vector3(0f, (h + doorH) / 2f, 0f), new Vector3(doorW, h - doorH, t), stone);
            Box("Muro oeste", Occluder("Muro oeste", mill), new Vector3(-3.925f, h / 2, 7f), new Vector3(t, h, 14.25f), stone);
            Box("Muro este", Occluder("Muro este", mill), new Vector3(3.925f, h / 2, 7f), new Vector3(t, h, 14.25f), stone);
            Box("Muro norte", Occluder("Muro norte", mill), new Vector3(0f, h / 2, 14f), new Vector3(8.1f, h, t), stone);

            // Muro divisorio con el vano del cuarto (x −2,7 … −1,3), que cierra una compuerta.
            Transform divider = Occluder("Muro divisorio", mill);
            Box("Tramo oeste", divider, new Vector3(-3.25f, h / 2, 7.6f), new Vector3(1.1f, h, t), stone);
            Box("Tramo este", divider, new Vector3(1.25f, h / 2, 7.6f), new Vector3(5.1f, h, t), stone);
            Box("Dintel del cuarto", divider, new Vector3(-2f, 2.6f, 7.6f), new Vector3(1.4f, 1.2f, t), stone);

            // El tejado y la torre se ven desde la plaza: referencia alta hacia el norte (§9.5).
            Transform top = Occluder("Tejado y torre", mill);
            Box("Tejado", top, new Vector3(0f, h + 0.12f, 7f), new Vector3(8.6f, 0.25f, 14.8f), roof);
            Box("Torre", top, new Vector3(0f, h + 1.7f, 10.5f), new Vector3(4f, 3f, 4f), stone);
            Box("Remate", top, new Vector3(0f, h + 3.6f, 10.5f), new Vector3(3f, 1.2f, 3f), roof, 45f);

            foreach (Vector3 p in new[] { new Vector3(0f, 2.6f, 3.6f), new Vector3(0f, 2.6f, 11f) })
            {
                var light = new GameObject("Luz interior").AddComponent<Light>();
                light.transform.SetParent(mill, false);
                light.transform.localPosition = p;
                light.type = LightType.Point;
                light.color = new Color(1f, 0.82f, 0.6f);
                light.range = 7f;
                light.intensity = 1.8f;
            }

            // La rueda, en el muro oeste sobre el arroyo: quieta hasta restaurar el circuito.
            // También se oculta si tapa al gato: en ISO queda entre la cámara y el cuarto.
            Transform wheel = Occluder("Rueda", mill);
            wheel.localPosition = new Vector3(-4.55f, 1.7f, 9f);
            Material wood = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            Part(PrimitiveType.Cylinder, "Disco", wheel, Vector3.zero, new Vector3(3.2f, 0.06f, 3.2f), Mat("Puerta", new Color(0.36f, 0.22f, 0.13f)), Quaternion.Euler(0f, 0f, 90f));
            for (int i = 0; i < 8; i++)
            {
                float a = i * 45f * Mathf.Deg2Rad;
                Part(PrimitiveType.Cube, "Pala", wheel, new Vector3(0f, Mathf.Sin(a) * 1.5f, Mathf.Cos(a) * 1.5f), new Vector3(0.4f, 0.1f, 0.55f), wood, Quaternion.Euler(-i * 45f, 0f, 0f));
            }
            var spinner = wheel.gameObject.AddComponent<Spinner>();
            SetString(spinner, "requiredFlag", "molino_restaurado");
            Set(spinner, "degreesPerSecond", p => p.vector3Value = new Vector3(-50f, 0f, 0f));
            Blocker("Rueda (bloqueo)", mill, new Vector3(-4.55f, 1.5f, 9f), new Vector3(0.6f, 3f, 3.4f));
        }

        static void BuildMillDoor(Transform mill)
        {
            // Como la puerta de la casa, a escala del molino. Se abre hacia dentro; de noche está atrancada.
            Transform doorRoot = Group("Puerta", mill);
            Transform doorway = Group("Centro del vano", doorRoot);
            doorway.localPosition = new Vector3(0f, 0.6f, 0f);
            Transform hinge = Group("Bisagra", doorRoot);
            hinge.localPosition = new Vector3(0.55f, 0f, 0f);
            Box("Hoja de puerta", hinge, new Vector3(-0.55f, 0.95f, 0f), new Vector3(1.08f, 1.88f, 0.08f), Mat("Puerta", new Color(0.36f, 0.22f, 0.13f)));
            var door = doorRoot.gameObject.AddComponent<Door>();
            SetRef(door, "hinge", hinge);
            SetRef(door, "point", doorway);
            SetString(door, "persistentId", Id("molino.puerta"));
            SetString(door, "requiredFlag", "amanecer");
            SetString(door, "lockedReason", "Está atrancada por dentro. De noche nadie entra en el molino");
        }

        // ---------- Patio (pasos 1 y 14) ----------

        static void BuildPatio(Transform mill, DialogueRunner runner)
        {
            Transform patio = Group("Patio", mill);
            Part(PrimitiveType.Cube, "Losas del patio", patio, new Vector3(0f, 0.008f, -7f), new Vector3(16f, 0.006f, 12f), Mat("Losas", new Color(0.62f, 0.6f, 0.55f)));

            // Paso 1: el pulso revela una raíz que entra bajo la puerta. Es una pista, no una ruta.
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            Part(PrimitiveType.Capsule, "Raíz del patio", patio, new Vector3(-3.2f, 0.08f, -8.3f), new Vector3(0.14f, 0.4f, 0.14f), white, Quaternion.Euler(90f, 30f, 0f));
            var line = new GameObject("Conexión bajo la puerta").AddComponent<LineRenderer>();
            line.transform.SetParent(patio, false);
            line.useWorldSpace = true;
            Vector3[] points = { new Vector3(-3f, 0.05f, -8f), new Vector3(-1.2f, 0.05f, -3.5f), new Vector3(0f, 0.05f, -0.2f), new Vector3(0f, 0.05f, 1.5f) };
            for (int i = 0; i < points.Length; i++) points[i] = mill.TransformPoint(points[i]);
            line.positionCount = points.Length;
            line.SetPositions(points);
            line.widthMultiplier = 0.07f;
            line.sharedMaterial = UnlitMat("Conexión blanca", new Color(0.95f, 0.95f, 0.9f));
            line.gameObject.AddComponent<ResonantConnection>();
            Transform hint = Hint(patio, "Ayuda: pulso en el patio", TutorialHint.Action.Resonate, "Haz sonar la campanilla cerca de la puerta",
                new Vector3(0f, 0.6f, -5f), new Vector3(10f, 1.2f, 8f));
            Gate(patio, hint.gameObject, shownFrom: "brumo_mapa", hiddenFrom: Id("molino.puerta"));

            // Paso 14: Mora espera en el patio cuando el molino vuelve a girar.
            Transform mora = Group("Mora (patio)", patio);
            BuildMora(mora, runner, new Vector3(4.2f, 0f, -6.5f), -120f, Dialogue("Mora_Patio",
                Node("inicio", setFlag: "fin_vista_previa", lines: new[]
                {
                    Line("", "He oído la rueda desde aquí. Hacía años que no giraba."),
                    Line("Tú", "Pip y Elio están vivos. El molino sabe dónde."),
                    Line("", "Entonces el camino del este existe de verdad. Lo seguiremos."),
                    Line("", "Pero antes, descansa. Valdara te debe una noche tranquila."),
                })), "Mora");
            Gate(patio, mora.gameObject, shownFrom: "molino_restaurado");
        }

        // ---------- Vestíbulo (pasos 2–6) ----------

        static void BuildVestibule(Transform mill)
        {
            Transform zone = Group("Zona TER del vestíbulo", mill);
            var volume = zone.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.center = new Vector3(0f, 1.5f, 3.85f);
            volume.size = new Vector3(7.3f, 3f, 7.1f);
            SetString(zone.gameObject.AddComponent<CameraZone>(), "zoneId", Id("molino.vestibulo"));

            // Carril de 2,2 m pegado al muro divisorio; el tope deja libre el vano del cuarto.
            Material iron = Mat("Hierro", new Color(0.3f, 0.3f, 0.33f));
            Transform rail = Group("Carril", mill);
            Transform start = Group("Inicio", rail);
            start.localPosition = new Vector3(-1f, 0f, 7f);
            Transform end = Group("Fin", rail);
            end.localPosition = new Vector3(1.2f, 0f, 7f);
            Part(PrimitiveType.Cube, "Raíl norte", rail, new Vector3(0.1f, 0.045f, 7.2f), new Vector3(2.9f, 0.02f, 0.05f), iron);
            Part(PrimitiveType.Cube, "Raíl sur", rail, new Vector3(0.1f, 0.045f, 6.8f), new Vector3(2.9f, 0.02f, 0.05f), iron);
            Box("Tope", rail, new Vector3(1.56f, 0.15f, 7f), new Vector3(0.12f, 0.3f, 0.7f), iron);

            Transform crate = Group("Caja con asas", mill);
            crate.localPosition = start.localPosition;
            GameObject body = Box("Cuerpo", crate, new Vector3(0f, 0.25f, 0f), new Vector3(0.6f, 0.5f, 0.6f), Mat("Caja", new Color(0.6f, 0.44f, 0.27f)));
            Part(PrimitiveType.Cube, "Asa", crate, new Vector3(-0.32f, 0.35f, 0f), new Vector3(0.04f, 0.05f, 0.3f), iron);
            var pushable = crate.gameObject.AddComponent<RailPushable>();
            SetString(pushable, "persistentId", Id("molino.caja"));
            SetRef(pushable, "railStart", start);
            SetRef(pushable, "railEnd", end);
            SetRef(pushable, "body", body.GetComponent<BoxCollider>());

            // Paso 6: en su tope, la caja es el peldaño hasta la palanca.
            Transform step = Group("Peldaño", crate);
            Transform edge = Group("Arista", step);
            edge.localPosition = new Vector3(0f, 0.5f, -0.3f);
            edge.localRotation = Quaternion.LookRotation(Vector3.back);
            Transform landing = Group("Llegada", step);
            landing.localPosition = new Vector3(0f, 0.5f, 0f);
            var contextual = step.gameObject.AddComponent<ContextualStep>();
            SetString(contextual, "prompt", "Subir a la caja");
            SetRef(contextual, "edge", edge);
            SetRef(contextual, "landing", landing);
            SetRef(contextual, "platform", pushable);

            // Compuerta del cuarto: baja al suelo al accionar la palanca.
            Material darkWood = Mat("Puerta", new Color(0.36f, 0.22f, 0.13f));
            // Dentro del grupo del muro divisorio, para ocultarse con él en ISO.
            GameObject gate = Box("Compuerta del cuarto", mill.Find("Muro divisorio"), new Vector3(-2f, 1f, 7.6f), new Vector3(1.4f, 2f, 0.2f), darkWood);
            var sliding = gate.AddComponent<SlidingGate>();
            SetFloat(sliding, "drop", 2.05f);
            SetFloat(sliding, "seconds", 0.8f);

            // Palanca alta (1,55 m): fuera del alcance desde el suelo, a mano desde la caja.
            Transform lever = Group("Palanca alta", mill);
            lever.localPosition = new Vector3(1.2f, 1.1f, 7.33f);
            Box("Base", lever, new Vector3(0f, 0.1f, 0f), new Vector3(0.3f, 0.2f, 0.16f), iron);
            Transform pivot = Group("Eje", lever);
            pivot.localPosition = new Vector3(0f, 0.2f, 0f);
            Box("Vara", pivot, new Vector3(0f, 0.2f, 0f), new Vector3(0.05f, 0.4f, 0.05f), darkWood);
            Primitive(PrimitiveType.Sphere, "Pomo", pivot, new Vector3(0f, 0.42f, 0f), new Vector3(0.09f, 0.09f, 0.09f), Mat("Marca borde", new Color(0.95f, 0.78f, 0.25f), emissive: true));
            Transform point = Group("Punto de interacción", lever);
            point.localPosition = new Vector3(0f, 0.45f, 0f);
            var component = lever.gameObject.AddComponent<Lever>();
            SetString(component, "persistentId", Id("molino.palanca"));
            SetRef(component, "handle", pivot);
            SetRef(component, "point", point);
            UnityEventTools.AddPersistentListener(component.Activated, sliding.Open);
            EditorUtility.SetDirty(component);

            Transform hint = Hint(mill, "Ayuda: empujar", TutorialHint.Action.Interact, "Mantén y empuja la caja hacia la palanca",
                new Vector3(-1.6f, 0.6f, 6f), new Vector3(2.4f, 1.2f, 2.4f));
            Gate(mill, hint.gameObject, hiddenFrom: Id("molino.palanca"));
        }

        // ---------- Cuarto de mantenimiento (pasos 7–13) ----------

        static void BuildMaintenanceRoom(Transform mill, CameraDirector director, PlayerInputReader input, DialogueRunner runner)
        {
            Transform room = Group("Cuarto de mantenimiento", mill);
            Material wood = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            Material honey = Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true);
            Material paper = Mat("Papel", new Color(0.92f, 0.86f, 0.7f));
            Material stone = Mat("Piedra", new Color(0.55f, 0.55f, 0.58f));

            // Paso 7–8: el diario con el diagrama, y un golpe único al cerrarlo.
            var knock = Group("Golpe en la puerta", room).gameObject.AddComponent<StoryBeat>();
            SetString(knock, "persistentId", Id("molino.golpe"));
            SetRef(knock, "director", director);
            SetRef(knock, "input", input);
            SetString(knock, "message", "¡Pum! Un golpe en la puerta del molino. Cuando miras, no hay nadie");
            SetFloat(knock, "shake", 0.25f);

            Transform desk = Group("Mesa", room);
            desk.localPosition = new Vector3(2.6f, 0f, 13.2f);
            Box("Tablero", desk, new Vector3(0f, 0.42f, 0f), new Vector3(1f, 0.05f, 0.6f), wood);
            foreach (Vector2 leg in new[] { new Vector2(-0.45f, -0.25f), new Vector2(0.45f, -0.25f), new Vector2(-0.45f, 0.25f), new Vector2(0.45f, 0.25f) })
                Box("Pata", desk, new Vector3(leg.x, 0.2f, leg.y), new Vector3(0.05f, 0.4f, 0.05f), wood);
            GameObject diary = Box("Diario de la molinera", desk, new Vector3(-0.1f, 0.46f, 0f), new Vector3(0.2f, 0.03f, 0.15f), Mat("Diario", new Color(0.3f, 0.32f, 0.5f)), 10f);
            Transform reader = Group("Punto del gato (diario)", room);
            reader.localPosition = new Vector3(2.5f, 0f, 12.45f);
            var inspection = diary.AddComponent<InspectionPoint>();
            SetString(inspection, "persistentId", Id("molino.diario"));
            SetString(inspection, "label", "diario");
            SetString(inspection, "title", "Diario de la molinera");
            SetString(inspection, "body", "«El mecanismo sigue la casa que recuerda, no la que está delante».\n\nDebajo, el diagrama del soporte: tres símbolos en orden, una gota, una rueda y una casa. Al margen: «Si el circuito se apaga, coloca la placa testigo y haz sonar la campanilla».");
            SetRef(inspection, "director", director);
            SetRef(inspection, "actorPoint", reader);
            SetRef(inspection, "subject", diary.transform);
            SetFloat(inspection, "lean", 0.2f);
            SetRef(inspection, "evidence", Evidence("DiagramaMolino", "diagrama_molino", "Diagrama del soporte del molino",
                "Del diario de la molinera: el soporte ordena tres símbolos, primero la gota, después la rueda y al final la casa. Con la placa testigo colocada, la campanilla restaura el circuito.",
                Provenance.ProtectedAnchor));
            SetString(inspection, "evidenceWhere", "Cuarto de mantenimiento del molino");
            UnityEventTools.AddPersistentListener(inspection.FirstReadClosed, knock.Play);
            EditorUtility.SetDirty(inspection);

            // Paso 9: la placa testigo en un estante y la pieza de reparación junto a la entrada.
            Box("Estante", room, new Vector3(-3.45f, 0.15f, 9.6f), new Vector3(0.5f, 0.3f, 0.5f), wood);
            ItemDefinition plate = Item("PlacaTestigo", "placa_testigo", "placa testigo", "placas testigo");
            ItemDefinition piece = Item("Pieza", "pieza", "pieza de reparación", "piezas de reparación");
            MillPickup(room, "Placa testigo", Id("molino.placa"), plate, new Vector3(-3.45f, 0.32f, 9.6f), new Vector3(0.25f, 0.03f, 0.18f), paper);
            MillPickup(room, "Pieza de reparación", Id("molino.pieza"), piece, new Vector3(3.2f, 0.04f, 8.5f), new Vector3(0.25f, 0.08f, 0.18f), honey);
            // La pieza que mantiene unida la rueda no se toca (§9.7): solo se ve.
            Part(PrimitiveType.Cube, "Pieza instalada en el eje", room, new Vector3(-3.7f, 1.7f, 9f), new Vector3(0.15f, 0.3f, 0.3f), honey);

            // Paso 10: el soporte (pieza y placa) y los tres símbolos.
            Transform support = Group("Soporte del molino", room);
            support.localPosition = new Vector3(-1.2f, 0f, 11.4f);
            Primitive(PrimitiveType.Cylinder, "Poste", support, new Vector3(0f, 0.4f, 0f), new Vector3(0.18f, 0.4f, 0.18f), stone);
            RepairSpot repair = MillRepair(support, "Reparación", new Vector3(0f, 0f, 0f), new Vector3(0f, 0.45f, -0.45f), "Reparar", "soporte del molino", piece, Id("molino.soporte"),
                broken => Part(PrimitiveType.Cube, "Hueco", broken, new Vector3(0f, 0.82f, 0f), new Vector3(0.14f, 0.06f, 0.14f), Mat("Tierra oscura", new Color(0.25f, 0.2f, 0.15f))),
                fixedPart => Part(PrimitiveType.Cube, "Pieza colocada", fixedPart, new Vector3(0f, 0.86f, 0f), new Vector3(0.16f, 0.12f, 0.16f), honey));
            Box("Atril", support, new Vector3(-0.75f, 0.2f, 0f), new Vector3(0.3f, 0.4f, 0.2f), wood);
            RepairSpot placeSlot = MillRepair(support, "Ranura de la placa", new Vector3(-0.75f, 0f, 0f), new Vector3(0f, 0.5f, -0.35f), "Colocar", "placa testigo", plate, Id("molino.ranura_placa"),
                broken => { },
                fixedPart => Part(PrimitiveType.Cube, "Placa colocada", fixedPart, new Vector3(0f, 0.47f, -0.05f), new Vector3(0.25f, 0.14f, 0.02f), paper, Quaternion.Euler(-20f, 0f, 0f)));

            SymbolLock symbols = BuildSymbols(room, repair, placeSlot);

            // Pasos 11–13: la campanilla restaura el circuito y se guarda la prueba de vida.
            var restoration = Group("Restauración", room).gameObject.AddComponent<StoryBeat>();
            SetString(restoration, "persistentId", Id("molino.restauracion"));
            SetRef(restoration, "director", director);
            SetRef(restoration, "input", input);
            SetString(restoration, "setFlag", "molino_restaurado");
            SetString(restoration, "message", "La rueda del molino vuelve a girar");
            SetRef(restoration, "evidence", Evidence("PruebaDeVida", "prueba_vida_pip", "Prueba de vida de Pip y Elio",
                "El circuito restaurado del molino registró la conexión del este: Elio cuida de Pip en un refugio, al otro lado del sector desplazado. Están vivos.",
                Provenance.ProtectedAnchor));
            SetString(restoration, "evidenceWhere", "Soporte del molino");
            SetRef(restoration, "runner", runner);
            SetRef(restoration, "dialogue", Dialogue("Molino_Restauracion",
                Node("inicio", lines: new[]
                {
                    Line("Voz de la molinera", "Circuito del molino: activo. La casa que recuerda vuelve a su sitio."),
                    Line("Mora, desde el patio", "¡La rueda! Desde aquí veo el camino del este. Es el de verdad."),
                    Line("Elio, a lo lejos", "Pip, quédate junto a la luz. Alguien vendrá."),
                    Line("Tú", "Están vivos."),
                })));
            SetString(restoration, "speaker", "Voz de la molinera");

            GameObject glow = Part(PrimitiveType.Cylinder, "Circuito activo", support, new Vector3(0f, 0.02f, 0f), new Vector3(1.2f, 0.01f, 1.2f), honey);
            var east = new GameObject("Conexión del este").AddComponent<LineRenderer>();
            east.transform.SetParent(room, false);
            east.useWorldSpace = true;
            Vector3[] eastPoints = { new Vector3(-1.2f, 0.06f, 11.4f), new Vector3(4.5f, 0.06f, 11.4f), new Vector3(14f, 0.06f, 2f), new Vector3(30f, 0.06f, -12f) };
            for (int i = 0; i < eastPoints.Length; i++) eastPoints[i] = mill.TransformPoint(eastPoints[i]);
            east.positionCount = eastPoints.Length;
            east.SetPositions(eastPoints);
            east.widthMultiplier = 0.08f;
            east.sharedMaterial = UnlitMat("Conexión blanca", new Color(0.95f, 0.95f, 0.9f));
            GameObject copy = MillPickup(room, "Copia de la placa", Id("molino.copia_placa"), Item("CopiaPlaca", "copia_placa", "copia de la placa", "copias de la placa"),
                new Vector3(-0.4f, 0.04f, 10.7f), new Vector3(0.22f, 0.03f, 0.16f), paper);

            foreach (GameObject restored in new[] { glow, east.gameObject, copy }) restored.SetActive(false);
            var anchor = support.gameObject.AddComponent<MillAnchor>();
            SetString(anchor, "persistentId", Id("molino.ancla"));
            SetRef(anchor, "symbols", symbols);
            SetRefs(anchor, "restoredVisuals", glow, east.gameObject, copy);
            UnityEventTools.AddPersistentListener(anchor.Restored, restoration.Play);
            EditorUtility.SetDirty(anchor);
            Transform hint = Hint(room, "Ayuda: pulso en el soporte", TutorialHint.Action.Resonate, "Haz sonar la campanilla junto al soporte",
                new Vector3(-1.2f, 0.6f, 11.2f), new Vector3(4f, 1.2f, 4f));
            Gate(room, hint.gameObject, shownFrom: Id("molino.simbolos"), hiddenFrom: "molino_restaurado");

            BuildAuxiliarySupport(room, director);
        }

        static SymbolLock BuildSymbols(Transform room, params RepairSpot[] requires)
        {
            // Cada rueda empieza en un símbolo distinto del correcto; el indicador nombra el visible.
            Transform group = Group("Símbolos", room);
            var symbolLock = group.gameObject.AddComponent<SymbolLock>();
            (string label, string[] order, int solution)[] dials =
            {
                ("primer símbolo", new[] { "rueda", "gota", "casa" }, 1),
                ("segundo símbolo", new[] { "casa", "gota", "rueda" }, 2),
                ("tercer símbolo", new[] { "gota", "rueda", "casa" }, 2),
            };
            var components = new SymbolDial[dials.Length];
            Material disc = Mat("Piedra", new Color(0.55f, 0.55f, 0.58f));
            for (int i = 0; i < dials.Length; i++)
            {
                Transform dial = Group($"Rueda de símbolo {i + 1}", group);
                dial.localPosition = new Vector3(-2.6f + i * 0.8f, 0.6f, 13.8f);
                Part(PrimitiveType.Cylinder, "Disco", dial, Vector3.zero, new Vector3(0.42f, 0.03f, 0.42f), disc, Quaternion.Euler(90f, 0f, 0f));
                var visuals = new GameObject[3];
                for (int s = 0; s < 3; s++) visuals[s] = SymbolVisual(dial, dials[i].order[s]);
                Transform point = Group("Punto de interacción", dial);
                point.localPosition = new Vector3(0f, 0f, -0.1f);
                var component = dial.gameObject.AddComponent<SymbolDial>();
                SetString(component, "persistentId", Id($"molino.simbolo_{i + 1}"));
                SetString(component, "label", dials[i].label);
                SetRef(component, "owner", symbolLock);
                string[] order = dials[i].order;
                Set(component, "symbols", p =>
                {
                    p.arraySize = order.Length;
                    for (int s = 0; s < order.Length; s++) p.GetArrayElementAtIndex(s).stringValue = order[s];
                });
                SetRefs(component, "visuals", visuals);
                SetRef(component, "point", point);
                components[i] = component;
            }
            SetString(symbolLock, "persistentId", Id("molino.simbolos"));
            SetRefs(symbolLock, "dials", components);
            Set(symbolLock, "solution", p =>
            {
                p.arraySize = dials.Length;
                for (int i = 0; i < dials.Length; i++) p.GetArrayElementAtIndex(i).intValue = dials[i].solution;
            });
            SetRefs(symbolLock, "requires", requires);
            return symbolLock;
        }

        static GameObject SymbolVisual(Transform dial, string symbol)
        {
            Transform visual = Group(symbol, dial);
            visual.localPosition = new Vector3(0f, 0f, -0.05f);
            switch (symbol)
            {
                case "gota":
                    Part(PrimitiveType.Sphere, "Gota", visual, Vector3.zero, new Vector3(0.12f, 0.18f, 0.04f), Mat("Símbolo gota", new Color(0.3f, 0.55f, 0.85f), emissive: true));
                    break;
                case "rueda":
                    Part(PrimitiveType.Cylinder, "Rueda", visual, Vector3.zero, new Vector3(0.22f, 0.01f, 0.22f), Mat("Símbolo rueda", new Color(0.85f, 0.6f, 0.3f), emissive: true), Quaternion.Euler(90f, 0f, 0f));
                    break;
                default:
                    Material house = Mat("Símbolo casa", new Color(0.9f, 0.9f, 0.85f), emissive: true);
                    Part(PrimitiveType.Cube, "Casa", visual, new Vector3(0f, -0.03f, 0f), new Vector3(0.14f, 0.11f, 0.03f), house);
                    Part(PrimitiveType.Cube, "Tejado", visual, new Vector3(0f, 0.05f, 0f), new Vector3(0.1f, 0.1f, 0.03f), house, Quaternion.Euler(0f, 0f, 45f));
                    break;
            }
            return visual.gameObject;
        }

        static void BuildAuxiliarySupport(Transform room, CameraDirector director)
        {
            // Opcional (§9.6): el lote del depósito repara un soporte auxiliar y revela una anotación.
            Transform aux = Group("Soporte auxiliar", room);
            aux.localPosition = new Vector3(3f, 0f, 10.6f);
            Primitive(PrimitiveType.Cylinder, "Poste", aux, new Vector3(0f, 0.3f, 0f), new Vector3(0.14f, 0.3f, 0.14f), Mat("Piedra", new Color(0.55f, 0.55f, 0.58f)));
            Material paper = Mat("Papel", new Color(0.92f, 0.86f, 0.7f));
            MillRepair(aux, "Reparación", Vector3.zero, new Vector3(0f, 0.45f, -0.45f), "Reparar", "soporte auxiliar", Item("Provisiones", "provisiones", "provisión", "provisiones"), Id("molino.auxiliar"),
                broken => Part(PrimitiveType.Cube, "Grieta", broken, new Vector3(0f, 0.62f, 0f), new Vector3(0.12f, 0.04f, 0.12f), Mat("Tierra oscura", new Color(0.25f, 0.2f, 0.15f))),
                fixedPart => Part(PrimitiveType.Cube, "Anotación", fixedPart, new Vector3(0f, 0.63f, 0f), new Vector3(0.18f, 0.02f, 0.13f), paper, Quaternion.Euler(0f, 15f, 0f)));

            Transform note = aux.Find("Reparación/Reparado/Anotación");
            Transform reader = Group("Punto del gato (anotación)", aux);
            reader.localPosition = new Vector3(0f, 0f, -0.6f);
            var inspection = note.gameObject.AddComponent<InspectionPoint>();
            SetString(inspection, "persistentId", Id("molino.anotacion"));
            SetString(inspection, "requiredFlag", Id("molino.auxiliar"));
            SetString(inspection, "label", "anotación");
            SetString(inspection, "title", "Anotación de la molinera");
            SetString(inspection, "body", "«Si alguna vez hay que sacar a alguien de un sector desplazado, el refugio del este tiene agua y luz. Lo dejé preparado. Que no se apague el farol».");
            SetRef(inspection, "director", director);
            SetRef(inspection, "actorPoint", reader);
            SetRef(inspection, "subject", note);
            SetFloat(inspection, "lean", 0.15f);
            SetRef(inspection, "evidence", Evidence("AnotacionMolinera", "anotacion_molinera", "Anotación de la molinera",
                "Guardada en el soporte auxiliar del molino: el refugio del este tiene agua y luz para quienes salen de un sector desplazado.",
                Provenance.ProtectedAnchor));
            SetString(inspection, "evidenceWhere", "Soporte auxiliar del molino");
        }

        // ---------- Utilidades ----------

        static Transform Occluder(string name, Transform parent)
        {
            Transform group = Group(name, parent);
            group.gameObject.AddComponent<IsoOccluder>();
            return group;
        }

        static GameObject MillPickup(Transform parent, string name, string id, ItemDefinition item, Vector3 position, Vector3 size, Material material)
        {
            GameObject pickup = Box(name, parent, position, size, material);
            pickup.GetComponent<BoxCollider>().isTrigger = true;
            var component = pickup.AddComponent<Pickup>();
            SetString(component, "persistentId", id);
            SetRef(component, "item", item);
            return pickup;
        }

        /// <summary>Reparación con su visual roto y reparado; el punto es donde se coloca el gato al mirar.</summary>
        static RepairSpot MillRepair(Transform parent, string name, Vector3 position, Vector3 pointPosition, string verb, string label, ItemDefinition item, string id,
            System.Action<Transform> brokenVisual, System.Action<Transform> repairedVisual)
        {
            Transform root = Group(name, parent);
            root.localPosition = position;
            Transform broken = Group("Roto", root);
            brokenVisual(broken);
            Transform repaired = Group("Reparado", root);
            repairedVisual(repaired);
            Transform point = Group("Punto de interacción", root);
            point.localPosition = pointPosition;
            var spot = root.gameObject.AddComponent<RepairSpot>();
            SetString(spot, "persistentId", id);
            SetString(spot, "verb", verb);
            SetString(spot, "label", label);
            SetRef(spot, "requiredItem", item);
            SetRef(spot, "brokenVisual", broken.gameObject);
            SetRef(spot, "repairedVisual", repaired.gameObject);
            SetRef(spot, "point", point);
            return spot;
        }
    }
}
