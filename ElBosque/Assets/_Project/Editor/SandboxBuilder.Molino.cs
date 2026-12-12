using System.Collections.Generic;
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
    /// Origen local: el umbral de la puerta, mirando hacia dentro (+z local). En Valdara la puerta da al
    /// oeste, al patio, y la rueda queda en el muro sur sobre el río; el canal elevado le trae el agua
    /// del noreste (BuildMillRace). Hasta restaurar el circuito la rueda gira sin agua: la contradicción
    /// de C03.01. Después la compuerta se abre y gira solo con el agua que le llega (C03.04).
    /// </summary>
    public static partial class SandboxBuilder
    {
        static void BuildMill(Transform world, GameObject cat, CameraDirector director, DialogueRunner runner)
        {
            var input = cat.GetComponent<PlayerInputReader>();
            Transform mill = Group("Molino", world);
            mill.SetLocalPositionAndRotation(MillDoor, Quaternion.Euler(0f, MillYaw, 0f));

            BuildMillShell(mill);
            BuildMillDoor(mill);
            BuildPatio(mill, runner);
            BuildVestibule(mill);
            BuildMaintenanceRoom(mill, director, input, runner);
            VestirInteriorDelMolino(mill);
            MontarZonaTerDelCuarto(mill);
            BuildMillRace(world, mill);
        }

        // ---------- Edificio ----------

        static void BuildMillShell(Transform mill)
        {
            // Interior de 7,6 × 14 m; el muro divisorio (z = 7,6) separa el vestíbulo, en el anexo bajo (3,2 m),
            // del cuarto de mantenimiento, en la casa alta de dos plantas (4,8 m) que lleva la rueda, como el
            // molino de la referencia. Los muros se dibujan con el kit (entramado); las cajas quedan como
            // colisión. Cada muro se oculta por separado si tapa al gato (§11.9).
            Material stone = Mat("Piedra del molino", new Color(0.62f, 0.58f, 0.5f));
            const float h = 3.2f, high = 4.8f, t = 0.25f, doorW = 1.1f, doorH = 1.9f, split = 7.6f;
            Box("Suelo", mill, new Vector3(0f, 0.02f, 7f), new Vector3(7.6f, 0.04f, 14f), Mat("Suelo madera", new Color(0.62f, 0.47f, 0.3f)));

            Transform south = Occluder("Fachada sur", mill);
            float side = (8.1f - doorW) / 2f;
            Solid(Box("Muro sur izq.", south, new Vector3(-(doorW + side) / 2f, h / 2, 0f), new Vector3(side, h, t), null));
            Solid(Box("Muro sur der.", south, new Vector3((doorW + side) / 2f, h / 2, 0f), new Vector3(side, h, t), null));
            Solid(Box("Dintel", south, new Vector3(0f, (h + doorH) / 2f, 0f), new Vector3(doorW, h - doorH, t), null));
            Kit("Molino_Fachada", south, Vector3.zero);
            Transform west = Occluder("Muro oeste", mill);
            Solid(Box("Muro oeste", west, new Vector3(-3.925f, high / 2, 7f), new Vector3(t, high, 14.25f), null));
            Kit("Molino_Muro_Norte", west, Vector3.zero);
            Transform east = Occluder("Muro este", mill);
            Solid(Box("Muro este", east, new Vector3(3.925f, high / 2, 7f), new Vector3(t, high, 14.25f), null));
            Kit("Molino_Muro_Rio", east, Vector3.zero);
            Transform north = Occluder("Muro norte", mill);
            Solid(Box("Muro norte", north, new Vector3(0f, high / 2, 14f), new Vector3(8.1f, high, t), null));
            Kit("Molino_Muro_Fondo", north, Vector3.zero);

            // Muro divisorio con el vano del cuarto (x −2,7 … −1,3), que cierra una compuerta.
            Transform divider = Occluder("Muro divisorio", mill);
            Box("Tramo oeste", divider, new Vector3(-3.25f, h / 2, split), new Vector3(1.1f, h, t), stone);
            Box("Tramo este", divider, new Vector3(1.25f, h / 2, split), new Vector3(5.1f, h, t), stone);
            Box("Dintel del cuarto", divider, new Vector3(-2f, 2.6f, split), new Vector3(1.4f, 1.2f, t), stone);

            SenalarVueltaAlPatio(mill);
            // Tejados: el del anexo y el de la casa alta con su chimenea (sin torre: el molino de la referencia).
            Transform top = Occluder("Tejados", mill);
            Solid(Box("Tejado del anexo", top, new Vector3(0f, h + 0.12f, 3.74f), new Vector3(8.6f, 0.25f, 8.3f), null));
            Solid(Box("Tejado de la casa", top, new Vector3(0f, high + 0.12f, 10.86f), new Vector3(8.6f, 0.25f, 7.2f), null));
            GableColliders(top, new Vector3(0f, h + 2.1f, 3.74f), 8.3f, 4.05f, 2.1f, alongX: false);
            GableColliders(top, new Vector3(0f, high + 2.8f, 10.86f), 7.2f, 4.05f, 2.8f, alongX: false);
            Kit("Molino_Tejado", top, Vector3.zero);
            Smoke(top, new Vector3(-2f, high + 3.7f, 12.6f), 0.3f);

            foreach (Vector3 p in new[] { new Vector3(0f, 2.6f, 3.6f), new Vector3(0f, 3.4f, 11f) })
            {
                var light = new GameObject("Luz interior").AddComponent<Light>();
                light.transform.SetParent(mill, false);
                light.transform.localPosition = p;
                light.type = LightType.Point;
                light.color = new Color(1f, 0.82f, 0.6f);
                light.range = 7f;
                light.intensity = 1.8f;
            }

            // La rueda, grande, en el muro del río de la casa alta (+x local, al sur): gira sin agua hasta
            // restaurar el circuito (C03.01) y después con el agua del acueducto, que cae por su lado de aguas
            // abajo. También se oculta si tapa al gato: en ISO queda entre la cámara y el cuarto.
            Transform wheel = Occluder("Rueda", mill);
            // Baja hasta mojarse en el foso: el agua corre por debajo de las orillas (Terreno).
            wheel.localPosition = MillWheelLocal;
            // La pieza tiene el eje hacia +x; girada, el eje entra en el muro.
            wheel.localRotation = Quaternion.Euler(0f, 180f, 0f);
            wheel.localScale = Vector3.one * MillWheelScale;
            Kit("Molino_Rueda", wheel, Vector3.zero);
            var spinner = wheel.gameObject.AddComponent<Spinner>();
            SetString(spinner, "requiredFlag", "molino_restaurado");
            Set(spinner, "degreesPerSecond", p => p.vector3Value = new Vector3(MillWheelSpin, 0f, 0f));
            Set(spinner, "degreesBeforeFlag", p => p.vector3Value = new Vector3(MillWheelSpin * 0.45f, 0f, 0f));
            // La «magia»: raíces blancas en los radios mientras gira sin agua.
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            Transform magic = Group("Raíces en la rueda", wheel);
            for (int i = 0; i < 4; i++)
                Part(PrimitiveType.Capsule, "Raíz", magic, Quaternion.Euler(i * 90f + 20f, 0f, 0f) * new Vector3(0f, 0.75f, 0f) + new Vector3(0.28f, 0f, 0f),
                    new Vector3(0.07f, 0.55f, 0.07f), white, Quaternion.Euler(i * 90f + 20f, 0f, 0f));
            Gate(mill, magic.gameObject, hiddenFrom: "molino_restaurado");
            Blocker("Rueda (bloqueo)", mill, MillWheelLocal + new Vector3(0f, 0.2f, 0f), new Vector3(0.8f, 3.8f, 4.7f));
            // Zócalo de piedra bajo el muro del río: el foso de la rueda baja por debajo del suelo.
            Box("Muro del foso", mill, new Vector3(4.12f, -0.5f, 7.05f), new Vector3(0.38f, 1f, 14.35f), stone);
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

        public static void ApplyAvisoDeLaRaizDelCanal()
        {
            var escena = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (escena.path != ValdaraPath || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición para aplicar el aviso del canal.");
            var mundo = System.Array.Find(escena.GetRootGameObjects(), o => o.name == "Mundo").transform;
            var fase = mundo.Find("Molino/Patio/Fase: Ayuda: pulso en el patio").GetComponent<FlagGate>();
            var datos = new UnityEditor.SerializedObject(fase);
            datos.FindProperty("shownFrom").stringValue = "valdara.molino.defensa";
            datos.FindProperty("hiddenFrom").stringValue = "valdara.molino.raiz_del_canal";
            if (datos.ApplyModifiedPropertiesWithoutUndo())
                UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(escena);
        }

        static void BuildPatio(Transform mill, DialogueRunner runner)
        {
            Transform patio = Group("Patio", mill);
            // Entre la orilla del río (+x local) y el linde del bosque; la pasarela C llega a su esquina.
            Part(PrimitiveType.Cube, "Losas del patio", patio, new Vector3(-1.8f, 0.008f, -5.75f), new Vector3(12.4f, 0.006f, 10.5f), Mat("Losas", new Color(0.62f, 0.6f, 0.55f)));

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
            Gate(patio, hint.gameObject, shownFrom: "valdara.molino.defensa", hiddenFrom: "valdara.molino.raiz_del_canal");

            // Paso 14: Mora espera en el patio cuando el molino vuelve a girar.
            Transform mora = Group("Mora (patio)", patio);
            BuildMora(mora, runner, new Vector3(-3.5f, 0f, -6f), 30f, Dialogue("Mora_Patio",
                Node("inicio", setFlag: "fin_vista_previa", lines: new[]
                {
                    Line("", "He oído la rueda desde aquí. Hacía años que no giraba."),
                    Line("Tú", "Pip y Elio están vivos. El molino sabe dónde."),
                    Line("", "Entonces el camino del este existe de verdad. Lo seguiremos."),
                    Line("", "Pero antes, descansa. Valdara te debe una noche tranquila."),
                })), "Mora");
            Gate(patio, mora.gameObject, shownFrom: "molino_restaurado");

            // C03.01: la rueda gira, pero el canal que la alimenta está seco. Se ve desde la esquina del patio.
            Transform corner = Group("Rueda sin agua", patio);
            corner.localPosition = new Vector3(3.3f, 0f, -0.9f);
            Transform point = Group("Punto de interacción", corner);
            point.localPosition = new Vector3(0.3f, 0.55f, 0.6f);
            var examine = corner.gameObject.AddComponent<Examinable>();
            SetString(examine, "persistentId", Id("molino.rueda_sin_agua"));
            SetString(examine, "label", "la rueda");
            SetString(examine, "observation", "La rueda gira, pero por el acueducto apenas baja un hilo de agua. Con eso no debería moverse.");
            SetString(examine, "placeName", "Molino");
            SetString(examine, "note", "La rueda gira sin recibir agua suficiente: la compuerta de la toma está casi cerrada.");
            SetString(examine, "hiddenFrom", "molino_restaurado");
            SetRef(examine, "point", point);
        }

        // ---------- Vestíbulo (pasos 2–6) ----------

        static void BuildVestibule(Transform mill)
        {
            Transform zone = Group("Zona TER del vestíbulo", mill);
            var volume = zone.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.center = new Vector3(0f, 1.5f, 3.85f);
            volume.size = new Vector3(7.3f, 3f, 7.1f);
            var camaraVestibulo = zone.gameObject.AddComponent<CameraZone>();
            SetString(camaraVestibulo, "zoneId", Id("molino.vestibulo"));
            Set(camaraVestibulo, "encuadrarSegunUmbral", p => p.boolValue = true);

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

        }

        // ---------- Cuarto de mantenimiento (pasos 7–13) ----------

        public static void ApplyMesaDelDiarioVisible()
        {
            var escena = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (escena.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición.");
            foreach (var raiz in escena.GetRootGameObjects())
                foreach (var diario in raiz.GetComponentsInChildren<InspectionPoint>(true))
                    if (diario.PersistentId == "valdara.molino.diario")
                    {
                        var sala = diario.transform.parent.parent;
                        SituarMesaDelDiario(diario.transform, sala.Find("Punto del gato (diario)"));
                        SituarGrapaEnElUmbral(sala.Find("Pieza de reparación"));
                        UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(escena);
                        return;
                    }
            throw new System.InvalidOperationException("Falta el diario del molino.");
        }

        static void SituarGrapaEnElUmbral(Transform pieza)
        {
            // En la jamba interior, fuera de la proyección de la rueda. La placa se sigue recogiendo en su estante.
            pieza.localPosition = new Vector3(-2.90f, .05f, 8.55f);
            const string nombre = "Patillas de la grapa";
            Remove(pieza, nombre);
            var patillas = Group(nombre, pieza);
            var cobre = Mat("Cobre viejo del cierre", new Color(.52f,.28f,.09f));
            foreach (float lado in new[] { -.36f, .36f })
                Part(PrimitiveType.Cube,"Patilla de cobre",patillas,new Vector3(lado,.68f,0),
                     new Vector3(.18f,.84f,.67f),cobre);
        }

        static void SituarMesaDelDiario(Transform libro, Transform lector)
        {
            Transform mesa = libro.parent;
            // La rueda exterior se proyectaba sobre la esquina derecha del cuarto en ISO.
            mesa.localPosition = new Vector3(-2.68f, 0f, 12.84f);
            lector.localPosition = mesa.localPosition + new Vector3(-.1f, 0f, -.69f);
            const string nombre = "Puesto de lectura de la molinera";
            Transform previo = mesa.Find(nombre);
            if (previo) Object.DestroyImmediate(previo.gameObject);
            Transform puesto = Group(nombre, mesa);
            Transform hojas = Group("Diario abierto", puesto);
            hojas.localPosition = libro.localPosition + libro.localRotation * Vector3.up * .021f;
            hojas.localRotation = libro.localRotation;
            var lectura = libro.GetComponent<BookReading>() ?? libro.gameObject.AddComponent<BookReading>();
            SetRef(lectura, "foliosEnMesa", hojas.gameObject);
            for (int i = 0; i < 2; i++)
                Part(PrimitiveType.Quad, i == 0 ? "Folio izquierdo" : "Folio derecho", hojas,
                    new Vector3(i == 0 ? -.085f : .085f, 0, 0), new Vector3(.167f, .22f, 1f),
                    TestimonyPage(i == 0 ? "Diario01a" : "Diario01b"), Quaternion.Euler(90f, 0, 0));
            Transform farol = Kit("Farol", puesto, new Vector3(.31f, DeskHeight, .06f), 14f, .60f).transform;
            var mecha = Group("Mecha de lectura", farol);
            mecha.localPosition = Vector3.up * .32f;
            var luz = mecha.gameObject.AddComponent<Light>();
            luz.type = LightType.Point;
            luz.color = new Color(1f, .76f, .45f);
            luz.range = 1.5f;
            luz.intensity = .85f;
            luz.shadows = LightShadows.None;
        }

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
            Box("Tablero", desk, new Vector3(0f, DeskHeight - 0.025f, 0f), new Vector3(1f, 0.05f, 0.6f), wood);
            foreach (Vector2 leg in new[] { new Vector2(-0.45f, -0.25f), new Vector2(0.45f, -0.25f), new Vector2(-0.45f, 0.25f), new Vector2(0.45f, 0.25f) })
                Box("Pata", desk, new Vector3(leg.x, (DeskHeight - 0.05f) / 2f, leg.y), new Vector3(0.05f, DeskHeight - 0.05f, 0.05f), wood);
            GameObject diary = Lectern(desk, wood, "Diario de la molinera", new Vector3(-0.1f, DeskHeight, 0f), new Vector3(0.2f, 0.03f, 0.15f), 10f);
            Transform reader = Group("Punto del gato (diario)", room);
            SituarMesaDelDiario(diary.transform, reader);
            var inspection = diary.AddComponent<InspectionPoint>();
            SetString(inspection, "persistentId", Id("molino.diario"));
            SetString(inspection, "label", "diario");
            SetString(inspection, "title", "Diario de la molinera");
            SetString(inspection, "body", "«El mecanismo sigue la casa que recuerda, no la que está delante».\n\nDebajo, el diagrama del soporte: tres símbolos en orden, una gota, una rueda y una casa. Al margen: «Si el circuito se apaga, coloca la placa testigo y haz sonar la campanilla».");
            SetRef(inspection, "director", director);
            SetRef(inspection, "actorPoint", reader);
            SetRef(inspection, "subject", diary.transform);
            SetFloat(inspection, "lean", 0.1f);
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
            GameObject pieza = MillPickup(room, "Pieza de reparación", Id("molino.pieza"), piece, Vector3.zero,
                new Vector3(.25f, .08f, .18f), honey);
            SituarGrapaEnElUmbral(pieza.transform);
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
            // Del soporte, por el muro del fondo, hacia el sector de Pip al sureste.
            Vector3[] eastPoints =
            {
                mill.TransformPoint(new Vector3(-1.2f, 0.06f, 11.4f)), mill.TransformPoint(new Vector3(-1.2f, 0.06f, 14.6f)),
                new Vector3(12f, 0.06f, 48f), new Vector3(24.6f, 0.06f, 31f), PipSectorCenter + new Vector3(-1f, 0.06f, -3f),
            };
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
            // A la altura del pecho del gato: la anotación queda por debajo de sus ojos (0,60 m).
            Primitive(PrimitiveType.Cylinder, "Poste", aux, new Vector3(0f, 0.15f, 0f), new Vector3(0.14f, 0.15f, 0.14f), Mat("Piedra", new Color(0.55f, 0.55f, 0.58f)));
            Material paper = Mat("Papel", new Color(0.92f, 0.86f, 0.7f));
            MillRepair(aux, "Reparación", Vector3.zero, new Vector3(0f, 0.35f, -0.45f), "Reparar", "soporte auxiliar", Item("Provisiones", "provisiones", "provisión", "provisiones"), Id("molino.auxiliar"),
                broken => Part(PrimitiveType.Cube, "Grieta", broken, new Vector3(0f, 0.32f, 0f), new Vector3(0.12f, 0.04f, 0.12f), Mat("Tierra oscura", new Color(0.25f, 0.2f, 0.15f))),
                fixedPart => Part(PrimitiveType.Cube, "Anotación", fixedPart, new Vector3(0f, 0.34f, 0f), new Vector3(0.18f, 0.02f, 0.13f), paper, Quaternion.Euler(-35f, 15f, 0f)));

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

        // ---------- Canal elevado y compuerta ----------

        /// <summary>Grados por segundo de la rueda con agua (en x de la pieza girada): la cima va hacia el oeste, aguas abajo.</summary>
        const float MillWheelSpin = 50f;
        /// <summary>La rueda del kit (3,7 m con las paletas) a la escala de la casa alta, como en la referencia.</summary>
        const float MillWheelScale = 1.25f;

        /// <summary>
        /// Recorrido del agua del molino (v4): en la loma, encima de la cascada del puente de piedra, una toma de
        /// piedra con compuerta desvía agua a un acueducto de tablas sobre caballetes con zapatas de piedra. El
        /// acueducto baja recto y apenas inclinado hasta la cima de la rueda; el agua cae por el lado de aguas
        /// abajo al foso y sigue por el río hacia el oeste. Antes de restaurar el circuito la compuerta está casi
        /// cerrada y por la artesa solo corre un hilo de agua que no llega a mover la rueda (C03.01); después se
        /// abre y el agua llena la artesa y cae sobre la rueda (FlagGate de «molino_restaurado»).
        /// </summary>
        static void BuildMillRace(Transform world, Transform mill)
        {
            Transform race = Group("Acueducto del molino", world);
            float radius = 1.84f * MillWheelScale;
            Vector3 hub = WheelCenter + Vector3.up * MillWheelLocal.y;
            // Fondo de la artesa sobre la cima de la rueda, un poco aguas arriba del eje.
            var end = new Vector3(hub.x + 0.45f, hub.y + radius + 0.18f, hub.z);
            // Toma en la orilla oeste del arroyo, en lo alto de la loma; el acueducto sale hacia la rueda.
            var dam = new Vector3(21.9f, 0f, 54.4f);
            var bank = new Vector3(-0.72f, 0f, 0.7f);
            Vector3 gate = dam + bank * 2.55f;
            Vector3 direction = new Vector3(end.x - gate.x, 0f, end.z - gate.z).normalized;
            Vector3 start = gate + direction * 1.1f;
            start.y = BaseHeight(dam) + WaterLevel - 0.22f;

            Transform head = Group("Toma", race);
            head.SetLocalPositionAndRotation(OnGround(dam) + Vector3.down * 0.05f, Quaternion.LookRotation(-bank));
            Kit("Canal_Toma", head, Vector3.zero);
            Material board = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            GameObject closed = Part(PrimitiveType.Cube, "Tablilla cerrada", head, new Vector3(-1.25f, 1.05f, -2.55f), new Vector3(0.06f, 1.4f, 0.55f), board);
            GameObject open = Part(PrimitiveType.Cube, "Tablilla abierta", head, new Vector3(-1.25f, 2.05f, -2.55f), new Vector3(0.06f, 1.4f, 0.55f), board);
            Gate(race, closed, hiddenFrom: "molino_restaurado");
            Gate(race, open, shownFrom: "molino_restaurado");

            Material water = AguaMaterial.Get();
            Transform flow = Group("Agua del canal", race);
            Transform trickle = Group("Hilo de agua", race);
            // Cada tramo de agua cuelga de un pivote en su comienzo: el corto del canal lo hace avanzar (CutsceneWaterFront, C03.04).
            var pivots = new List<Transform>();
            var lengths = new List<float>();
            // Caminos que pasan por debajo: ahí no hay caballetes.
            Vector3[] path = { new Vector3(14f, 0f, 45.6f), new Vector3(11f, 0f, 48.3f), new Vector3(6f, 0f, 52.4f), new Vector3(3f, 0f, 53.6f) };
            float length = Vector3.Distance(start, end);
            int n = Mathf.Max(1, Mathf.RoundToInt(length / 3f));
            // La artesa del kit va a lo largo de x: se gira para que siga el tramo, con su leve pendiente.
            Quaternion rotation = Quaternion.LookRotation(end - start) * Quaternion.Euler(0f, -90f, 0f);
            Quaternion yaw = Quaternion.LookRotation(new Vector3(end.x - start.x, 0f, end.z - start.z)) * Quaternion.Euler(0f, -90f, 0f);
            for (int k = 0; k < n; k++)
            {
                float t0 = (float)k / n, t1 = (float)(k + 1) / n;
                Vector3 p = Vector3.Lerp(start, end, (t0 + t1) / 2f);
                GameObject trough = Kit("Canal_Tramo", race, p);
                trough.transform.localRotation = rotation;
                trough.transform.localScale = new Vector3(length / n / 3.04f, 1f, 1f);
                Vector3 a = Vector3.Lerp(start, end, t0), b = Vector3.Lerp(start, end, t1);
                Transform reach = Group("Tramo de agua", flow);
                Vector3 run = b - a;
                run.y = 0f;
                reach.SetPositionAndRotation(new Vector3(a.x, p.y + 0.36f, a.z), Quaternion.LookRotation(run));
                Part(PrimitiveType.Cube, "Agua", reach, new Vector3(0f, 0f, run.magnitude / 2f), new Vector3(0.78f, 0.01f, run.magnitude + 0.78f), water);
                pivots.Add(reach);
                lengths.Add(run.magnitude);
                Strip("Hilo", trickle, a, b, 0.24f, water, p.y + 0.04f);

                // Caballetes con zapata de piedra, salvo sobre el camino de la ribera y donde la artesa toca la loma.
                bool overPath = false;
                for (int j = 1; j < path.Length; j++)
                    if (DistanceToSegment(p, path[j - 1], path[j]) < 2.2f) overPath = true;
                float ground = GroundHeight(p);
                if (overPath || p.y - ground < 0.8f) continue;
                float footing = Mathf.Max(ground, WaterLevel - 0.3f);
                GameObject trestle = Kit("Canal_Caballete", race, p);
                trestle.transform.localRotation = yaw;
                trestle.transform.localScale = new Vector3(1f, (p.y - footing - 0.2f) / 4.36f, 1f);
                GameObject stone = Kit("Canal_Zapata", race, new Vector3(p.x, footing, p.z));
                stone.transform.localRotation = yaw;
                if (ground > -0.1f && BaseHeight(p) < 0.05f)
                    Blocker("Caballete (bloqueo)", race, new Vector3(p.x, ground + 0.9f, p.z), new Vector3(0.7f, 1.8f, 2.3f)).transform.localRotation = yaw;
            }

            // Caída sobre la rueda: el agua sale por el extremo de la artesa y baja pegada al lado oeste
            // (aguas abajo) hasta el foso, donde hace espuma.
            Transform fall = Group("Caída sobre la rueda", flow);
            Material foam = Mat("Espuma", new Color(0.86f, 0.9f, 0.92f));
            float arc = radius + 0.12f;
            for (int i = 0; i < 8; i++)
            {
                float a0 = Mathf.Lerp(86f, 210f, i / 8f) * Mathf.Deg2Rad, a1 = Mathf.Lerp(86f, 210f, (i + 1) / 8f) * Mathf.Deg2Rad;
                Vector3 p0 = hub + new Vector3(Mathf.Cos(a0), Mathf.Sin(a0), 0f) * arc;
                Vector3 p1 = hub + new Vector3(Mathf.Cos(a1), Mathf.Sin(a1), 0f) * arc;
                Vector3 mid = (p0 + p1) / 2f, d = p1 - p0;
                Part(PrimitiveType.Cube, "Lámina de agua", fall, mid, new Vector3(0.62f, 0.06f, d.magnitude + 0.06f), water,
                    Quaternion.LookRotation(d, (mid - hub).normalized));
            }
            Part(PrimitiveType.Cube, "Chorro", fall, new Vector3(end.x - 0.05f, end.y + 0.12f, end.z), new Vector3(0.4f, 0.2f, 0.62f), water);
            // Espuma en láminas planas a ras del agua (sin relieve, el contorno no las dibuja como discos).
            for (int i = 0; i < 9; i++)
                Part(PrimitiveType.Cube, "Espuma", fall, WheelCenter + new Vector3(-3f + i * 0.42f, WaterLevel + 0.012f, -0.45f + (i % 3) * 0.35f),
                    new Vector3(0.5f, 0.01f, 0.2f), foam, Quaternion.Euler(0f, i * 41f, 0f));
            Gate(race, flow.gameObject, shownFrom: "molino_restaurado");
            Gate(race, trickle.gameObject, hiddenFrom: "molino_restaurado");
            foreach (Renderer renderer in race.GetComponentsInChildren<Renderer>(true))
                if (renderer.transform.IsChildOf(flow) || renderer.transform.IsChildOf(trickle)) renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            MontarFrenteDeAgua(race, mill, pivots, lengths, fall.gameObject);
        }

        static float DistanceToSegment(Vector3 p, Vector3 a, Vector3 b)
        {
            Vector3 d = b - a;
            float t = Mathf.Clamp01(Vector3.Dot(p - a, d) / d.sqrMagnitude);
            Vector3 q = a + d * t;
            return new Vector2(p.x - q.x, p.z - q.z).magnitude;
        }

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
