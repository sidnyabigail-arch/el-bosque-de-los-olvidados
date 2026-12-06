using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Parte de P06 del sandbox (§13.1, C02.04–C02.06): guardado, fases horarias y la primera noche
    /// en la casa de Pip, al este: porche en TER, cerradura con ventanita, raíces, dos Cortezas,
    /// desaparición y explanada con una marca investigable al amanecer.
    /// </summary>
    public static partial class SandboxBuilder
    {
        static readonly Vector3 PipHouse = new Vector3(6.5f, 0f, 16f);

        static void BuildP06(Transform world, Transform house, GameObject cat, CameraDirector director)
        {
            Transform sector = Group("Sector de Pip", world);
            sector.localPosition = PipHouse;
            var night = BuildNight(world, house, sector, cat, director);
            BuildSandboxRetreat(world, cat.transform, night, sector);
        }

        /// <summary>
        /// Guardado, fases horarias y la noche completa. <paramref name="sector"/> es el marco de la casa
        /// de Pip: origen en su centro y la puerta hacia −Z local, con el porche y la arena delante.
        /// </summary>
        static NightSequence BuildNight(Transform world, Transform house, Transform sector, GameObject cat, CameraDirector director)
        {
            GameObject systems = GameObject.Find("Sistemas");
            var input = cat.GetComponent<PlayerInputReader>();
            var motor = cat.GetComponent<CatMotor>();

            var timeOfDay = systems.AddComponent<TimeOfDay>();
            SetRef(timeOfDay, "sun", GameObject.Find("Sol (tarde)").GetComponent<Light>());

            var saves = systems.AddComponent<SaveSystem>();
            SetRef(saves, "player", motor);
            SetRef(saves, "director", director);
            SetRef(saves, "input", input);

            Transform present = Group("Casa de Pip", sector);
            Transform explanade = Group("Explanada", sector);
            Transform houseVisual = BuildPipHouse(present);
            InspectionPoint lockPoint = BuildDoorAndLock(houseVisual, director);
            BuildLantern(present);
            BuildPorchZone(present);
            Transform pipWake = Point(house, "Pip pide ayuda", house.TransformPoint(new Vector3(0f, 0f, -2.55f)), 0f);
            GameObject pip = BuildPip(sector, systems.GetComponent<DialogueRunner>());
            var pipWalk = pip.AddComponent<ScriptedWalk>();
            SetRef(pipWalk, "input", input);
            SetRef(pipWalk, "runner", systems.GetComponent<DialogueRunner>());
            SetRef(pipWalk, "animator", pip.GetComponent<NpcAnimator>());
            SetString(pipWalk, "guideKey", "pip_urgente");
            SetFloat(pipWalk, "guideRadius", 3.5f);
            SetFloat(pipWalk, "guideWait", 14f);
            SetFloat(pipWalk, "callSeconds", 1.2f);
            Set(pipWalk, "legs", legs =>
            {
                legs.arraySize = 1;
                SerializedProperty leg = legs.GetArrayElementAtIndex(0);
                leg.FindPropertyRelative("when").arraySize = 1;
                leg.FindPropertyRelative("when").GetArrayElementAtIndex(0).stringValue = "pip_llamada_atendida";
                leg.FindPropertyRelative("waitForControl").boolValue = true;
                leg.FindPropertyRelative("speed").floatValue = 1.8f;
                leg.FindPropertyRelative("endYaw").floatValue = 180f;
                leg.FindPropertyRelative("arrivedFlag").stringValue = "pip_en_puerta";
                int[] stops = { 1, 3, 5, 7 };
                SerializedProperty waitAt = leg.FindPropertyRelative("waitAt");
                waitAt.arraySize = stops.Length;
                for (int i = 0; i < stops.Length; i++) waitAt.GetArrayElementAtIndex(i).intValue = stops[i];
                Vector3[] route =
                {
                    pipWake.position,
                    new Vector3(-25f, 0f, 1.3f),
                    new Vector3(-22.5f, 0f, 2.4f),
                    new Vector3(-17.5f, 0f, 3f),
                    new Vector3(-13.5f, 0f, 2.4f),
                    new Vector3(-9.6f, 0f, .6f),
                    new Vector3(-6f, 0f, -.9f),
                    new Vector3(4f, 0f, -2.5f),
                    sector.TransformPoint(new Vector3(0f, 0f, -2.55f))
                };
                SerializedProperty points = leg.FindPropertyRelative("points");
                points.arraySize = route.Length;
                for (int i = 0; i < route.Length; i++) points.GetArrayElementAtIndex(i).vector3Value = route[i];
            });
            GameObject roots = BuildIsolatingRoots(sector);
            BuildExplanade(explanade, director);
            explanade.gameObject.SetActive(false);
            var variant = sector.gameObject.AddComponent<SectorVariant>();
            SetRef(variant, "present", present.gameObject);
            SetRef(variant, "affected", explanade.gameObject);

            var volume = sector.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.center = new Vector3(0f, 0.9f, 0f);
            volume.size = new Vector3(3.2f, 1.8f, 2.8f);

            Transform enemies = Group("Cortezas de la noche", world);
            float yaw = sector.eulerAngles.y;
            Corteza left = BuildCorteza(enemies, director, sector.TransformPoint(new Vector3(-1.9f, 0f, -4.8f)), yaw + 20f, Id("fragmento_noche_1"), sweep: true);
            Corteza right = BuildCorteza(enemies, director, sector.TransformPoint(new Vector3(1.9f, 0f, -4.8f)), yaw - 20f, Id("fragmento_noche_2"), sweep: true);
            enemies.gameObject.SetActive(false);
            EncounterController encounter = BuildNightEncounter(world, sector, cat, director, left, right);

            Transform focus = Point(sector, "Encuadre de la casa", sector.TransformPoint(new Vector3(0f, 0.8f, 0f)), yaw);
            Transform safe = Point(sector, "Punto seguro", sector.TransformPoint(new Vector3(0f, 0f, -4f)), yaw);
            Transform wake = Group("Despertar", house);
            wake.localPosition = new Vector3(-0.7f, 0f, -0.8f);

            var night = systems.AddComponent<NightSequence>();
            SetRef(night, "input", input);
            SetRef(night, "director", director);
            SetRef(night, "isoRig", director.GetComponent<CameraRigISO>());
            SetRef(night, "player", motor);
            SetRef(night, "runner", systems.GetComponent<DialogueRunner>());
            SetRef(night, "saves", saves);
            SetRef(night, "timeOfDay", timeOfDay);
            SetRef(night, "lockPoint", lockPoint);
            SetRef(night, "lockDialogue", SimpleDialogue("Pip_Cerradura", Line("Tú", "No abras. Hay alguien con tu cara."), Line("", "Mi padre sigue dentro.")));
            SetRef(night, "pip", pip);
            SetRef(night, "isolatingRoots", roots);
            SetRef(night, "nightEnemies", enemies.gameObject);
            SetRef(night, "encounter", encounter);
            SetRef(night, "pipSector", variant);
            SetRef(night, "houseVisual", houseVisual);
            SetRef(night, "houseVolume", volume);
            SetRef(night, "safePoint", safe);
            SetRef(night, "houseFocus", focus);
            SetRef(night, "wakePoint", wake);
            SetRef(night, "pipWakePoint", pipWake);

            Transform bed = house.Find("Cama");
            var rest = bed.gameObject.AddComponent<RestPoint>();
            SetString(rest, "persistentId", Id("cama"));
            SetRef(rest, "night", night);
            SetRef(rest, "point", bed.Find("Punto de interacción"));

            SetRef(saves, "database", Database());
            return night;
        }

        // ---------- Casa de Pip ----------

        static Transform BuildPipHouse(Transform present)
        {
            Material wood = Mat("Madera de Pip", new Color(0.62f, 0.45f, 0.3f));
            Transform visual = Group("Casa (visual)", present);

            // Huella 3,2 × 2,8 m; la puerta da al sur (z = −1,4 local), hacia el porche y el pasillo.
            const float w = 3.2f, d = 2.8f, h = 1.8f, t = 0.18f, doorW = 0.8f, doorH = 1.25f;
            Box("Suelo", visual, new Vector3(0f, 0.02f, 0f), new Vector3(w, 0.04f, d), Mat("Suelo madera", new Color(0.62f, 0.47f, 0.3f)));
            // Casa de tablas claras con jardineras (kit); las cajas quedan como colisión.
            Transform front = Group("Fachada y tejado", visual);
            front.gameObject.AddComponent<IsoOccluder>();
            float side = (w - doorW) / 2f;
            Solid(Box("Muro sur izq.", front, new Vector3(-(doorW + side) / 2f, h / 2, -d / 2), new Vector3(side, h, t), null));
            Solid(Box("Muro sur der.", front, new Vector3((doorW + side) / 2f, h / 2, -d / 2), new Vector3(side, h, t), null));
            Solid(Box("Dintel", front, new Vector3(0f, (h + doorH) / 2f, -d / 2), new Vector3(doorW, h - doorH, t), null));
            Solid(Box("Muro oeste", front, new Vector3(-w / 2, h / 2, 0f), new Vector3(t, h, d), null));
            Solid(Box("Tejado", front, new Vector3(0f, h + 0.1f, 0f), new Vector3(w + 0.3f, 0.2f, d + 0.3f), null));
            GableColliders(front, new Vector3(0f, h + 1.3f, 0f), w + t, (d + t) / 2f, 1.3f, alongX: true);
            Kit("CasaPip_Fachada", front, Vector3.zero);
            Transform back = Group("Muros traseros", visual);
            back.gameObject.AddComponent<IsoOccluder>();
            Solid(Box("Muro norte", back, new Vector3(0f, h / 2, d / 2), new Vector3(w, h, t), null));
            Solid(Box("Muro este", back, new Vector3(w / 2, h / 2, 0f), new Vector3(t, h, d), null));
            Kit("CasaPip_Trasera", back, Vector3.zero);

            // Comedor que no es el de Pip (C02.04): una vela inmóvil y una copia antigua de Pip.
            Box("Mesa", visual, new Vector3(0f, 0.4f, 0.4f), new Vector3(0.8f, 0.05f, 0.5f), wood);
            GameObject candle = Part(PrimitiveType.Cylinder, "Vela inmóvil", visual, new Vector3(0.2f, 0.5f, 0.35f), new Vector3(0.05f, 0.07f, 0.05f), Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true));
            var candleLight = new GameObject("Luz de la vela").AddComponent<Light>();
            candleLight.transform.SetParent(candle.transform, false);
            candleLight.transform.localPosition = new Vector3(0f, 2f, 0f);
            candleLight.type = LightType.Point;
            candleLight.color = new Color(1f, 0.75f, 0.45f);
            candleLight.range = 2.5f;
            candleLight.intensity = 2f;
            BuildRabbit(visual, "Copia de Pip", new Vector3(0f, 0f, 0.95f), 180f, Mat("Copia pálida", new Color(0.78f, 0.78f, 0.8f)), null);
            return visual;
        }

        static InspectionPoint BuildDoorAndLock(Transform visual, CameraDirector director)
        {
            // Puerta cerrada con una ventanita centrada en la cámara INS: ojos a 0,60 m que bajan a
            // 0,50 m al inclinarse (0,32–0,72 m).
            Material doorMat = Mat("Puerta", new Color(0.36f, 0.22f, 0.13f));
            Transform door = Group("Puerta de Pip", visual);
            door.localPosition = new Vector3(0f, 0f, -1.4f);
            Box("Panel bajo", door, new Vector3(0f, 0.16f, 0f), new Vector3(0.8f, 0.32f, 0.06f), doorMat);
            Box("Panel alto", door, new Vector3(0f, 0.985f, 0f), new Vector3(0.8f, 0.53f, 0.06f), doorMat);
            Box("Larguero izq.", door, new Vector3(-0.275f, 0.52f, 0f), new Vector3(0.25f, 0.4f, 0.06f), doorMat);
            Box("Larguero der.", door, new Vector3(0.275f, 0.52f, 0f), new Vector3(0.25f, 0.4f, 0.06f), doorMat);
            GameObject plate = Box("Cerradura", door, new Vector3(0.3f, 0.42f, -0.04f), new Vector3(0.08f, 0.12f, 0.02f), Mat("Hierro", new Color(0.3f, 0.3f, 0.33f)));
            // A 0,8 m: al inclinarse la cámara queda a unos 35 cm de la puerta y se ve el marco de la ventanita.
            Transform actor = Group("Punto del gato (cerradura)", door);
            actor.localPosition = new Vector3(0f, 0f, -0.8f);

            var inspection = door.gameObject.AddComponent<InspectionPoint>();
            SetString(inspection, "persistentId", Id("cerradura_pip"));
            SetString(inspection, "requiredFlag", "noche");
            SetString(inspection, "label", "cerradura");
            SetString(inspection, "title", "Por la cerradura");
            SetString(inspection, "body", "Un comedor que no es el de Pip: una vela que no tiembla y alguien con su cara, sentado a la mesa, que repite: «Ya estoy en casa».");
            SetRef(inspection, "director", director);
            SetRef(inspection, "actorPoint", actor);
            SetRef(inspection, "subject", visual.Find("Copia de Pip/Cabeza"));
            SetRef(inspection, "point", plate.transform);
            SetFloat(inspection, "lean", 0.25f);
            return inspection;
        }

        static void BuildLantern(Transform present)
        {
            // Señal cálida que orienta de noche (§14.3).
            Transform lantern = Group("Farol de Pip", present);
            lantern.localPosition = new Vector3(1.4f, 0f, -1.75f);
            Solid(Primitive(PrimitiveType.Cylinder, "Poste", lantern, new Vector3(0f, 0.5f, 0f), new Vector3(0.07f, 0.5f, 0.07f), null));
            Kit("Farol", lantern, Vector3.zero, 0f, 0.62f);
            var glow = new GameObject("Luz del farol").AddComponent<Light>();
            glow.transform.SetParent(lantern, false);
            glow.transform.localPosition = new Vector3(0f, 1.05f, 0f);
            glow.type = LightType.Point;
            glow.color = new Color(1f, 0.72f, 0.4f);
            glow.range = 4.5f;
            glow.intensity = 2.5f;
        }

        static void BuildPorchZone(Transform present)
        {
            // Umbral seguro para TER (§9.5): se mira hacia la puerta.
            Transform zone = Group("Zona TER del porche", present);
            var volume = zone.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.center = new Vector3(0f, 1f, -2.25f);
            volume.size = new Vector3(2.4f, 2f, 1.6f);
            SetString(zone.gameObject.AddComponent<CameraZone>(), "zoneId", Id("porche_pip"));
        }

        static GameObject BuildPip(Transform sector, DialogueRunner runner)
        {
            // El modelo de Blender (SandboxBuilder.Personajes.cs), sin el carrete; la cinta, solo si aún no la ha regalado.
            Transform pip = Group("Pip", sector);
            pip.SetLocalPositionAndRotation(new Vector3(-0.8f, 0f, -2.1f), Quaternion.Euler(0f, 30f, 0f));
            NpcModel(pip, "Pip");
            GameObject reel = NpcPart(pip, "Carrete");
            if (reel != null) reel.SetActive(false);
            var capsule = pip.gameObject.AddComponent<CapsuleCollider>();
            capsule.center = new Vector3(0f, 0.4f, 0f);
            capsule.height = 0.8f;
            capsule.radius = 0.18f;
            Transform point = Group("Punto de interacción", pip);
            point.localPosition = new Vector3(0f, 0.45f, 0f);
            var talker = pip.gameObject.AddComponent<Talker>();
            SetString(talker, "displayName", "Pip");
            SetRef(talker, "dialogue", Dialogue("Pip_PideAyuda", Node("inicio", setFlag: "pip_llamada_atendida", lines: new[] { Line("", "¡Mi casa no me abre y papá no contesta! ¡Ven, por favor!"), Line("", "¡Papá, abre!") })));
            SetRef(talker, "runner", runner);
            SetRef(talker, "point", point);
            NpcAnimator animation = AnimateNpc(pip, "Pip", runner);
            if (animation != null) SetString(animation, "givenAwayKey", Id("pip_farol"));
            pip.gameObject.SetActive(false);
            return pip.gameObject;
        }

        static Transform BuildRabbit(Transform parent, string name, Vector3 position, float yaw, Material fur, Material ribbon)
        {
            Transform rabbit = Group(name, parent);
            rabbit.localPosition = position;
            rabbit.localRotation = Quaternion.Euler(0f, yaw, 0f);
            Material cream = Mat("Mora crema", new Color(0.95f, 0.88f, 0.75f));
            Part(PrimitiveType.Capsule, "Cuerpo", rabbit, new Vector3(0f, 0.3f, 0f), new Vector3(0.24f, 0.22f, 0.2f), fur);
            Part(PrimitiveType.Sphere, "Cabeza", rabbit, new Vector3(0f, 0.62f, 0f), new Vector3(0.22f, 0.2f, 0.2f), fur);
            Part(PrimitiveType.Sphere, "Hocico", rabbit, new Vector3(0f, 0.6f, 0.1f), new Vector3(0.09f, 0.07f, 0.06f), cream);
            Part(PrimitiveType.Capsule, "Oreja izq.", rabbit, new Vector3(-0.05f, 0.85f, -0.02f), new Vector3(0.05f, 0.14f, 0.03f), fur, Quaternion.Euler(-10f, 0f, 10f));
            Part(PrimitiveType.Capsule, "Oreja der.", rabbit, new Vector3(0.05f, 0.85f, -0.02f), new Vector3(0.05f, 0.14f, 0.03f), fur, Quaternion.Euler(-10f, 0f, -10f));
            Part(PrimitiveType.Sphere, "Cola", rabbit, new Vector3(0f, 0.2f, -0.13f), new Vector3(0.08f, 0.08f, 0.08f), cream);
            if (ribbon != null) Part(PrimitiveType.Cube, "Cinta", rabbit, new Vector3(0.06f, 0.78f, -0.03f), new Vector3(0.1f, 0.03f, 0.03f), ribbon, Quaternion.Euler(0f, 0f, 25f));
            return rabbit;
        }

        static GameObject BuildIsolatingRoots(Transform sector)
        {
            // Raíces blancas a lo largo de los muros y delante de la puerta (C02.05). El porche queda libre.
            Transform roots = Group("Raíces que aíslan la casa", sector);
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            for (int i = 0; i < 6; i++)
            {
                float x = -1.5f + i * 0.6f;
                Part(PrimitiveType.Capsule, "Raíz sur", roots, new Vector3(x, 0.12f, -1.58f), new Vector3(0.12f, 0.35f, 0.12f), white, Quaternion.Euler(90f, 60f + i * 25f, 0f));
                Part(PrimitiveType.Capsule, "Raíz norte", roots, new Vector3(x, 0.12f, 1.58f), new Vector3(0.12f, 0.35f, 0.12f), white, Quaternion.Euler(90f, 30f + i * 25f, 0f));
            }
            Blocker("Raíces delante de la puerta (bloqueo)", roots, new Vector3(0f, 0.6f, -1.6f), new Vector3(1f, 1.2f, 0.2f));
            roots.gameObject.SetActive(false);
            return roots.gameObject;
        }

        static void BuildExplanade(Transform explanade, CameraDirector director)
        {
            Part(PrimitiveType.Cube, "Tierra removida", explanade, new Vector3(0f, 0.01f, 0f), new Vector3(3.2f, 0.02f, 2.8f), Mat("Tierra clara", new Color(0.55f, 0.47f, 0.36f)));
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            for (int i = 0; i < 4; i++)
                Part(PrimitiveType.Capsule, "Raíz cortada", explanade, new Vector3(-1.2f + i * 0.8f, 0.05f, 0.6f - (i % 2) * 0.9f), new Vector3(0.1f, 0.18f, 0.1f), white, Quaternion.Euler(90f, i * 40f, 0f));

            // Marca investigable que conecta con el molino (§12.3, C02.06).
            Transform mark = Group("Marca del mapa", explanade);
            mark.localPosition = new Vector3(0f, 0f, -0.4f);
            GameObject plate = WitnessStone(mark);
            GrabarMarcaDelSolar(plate.transform);
            Transform actor = Group("Punto del gato", mark);
            actor.localPosition = new Vector3(0f, 0f, -0.65f);
            var inspection = mark.gameObject.AddComponent<InspectionPoint>();
            SetString(inspection, "persistentId", Id("marca_explanada"));
            SetString(inspection, "requiredFlag", "amanecer");
            SetString(inspection, "label", "marca");
            SetString(inspection, "title", "Marca del mapa");
            SetString(inspection, "body", TextoGrabadoDelSolar);
            SetRef(inspection, "director", director);
            SetRef(inspection, "actorPoint", actor);
            SetRef(inspection, "subject", plate.transform);
            SetRef(inspection, "point", plate.transform);
            SetFloat(inspection, "lean", 0.15f);
            SetRef(inspection, "evidence", Evidence("MarcaMapa", "marca_mapa_mora", "Marca protegida del mapa de Mora",
                "La casa y el ramal del molino aparecen en la losa y en el mapa. Mora reconoce su trazo, aunque ya no recuerda la casa.",
                Provenance.ProtectedAnchor));
            SetString(inspection, "evidenceWhere", "Explanada de la casa de Pip");
        }

        public static void ApplyGrabadoDelSolar()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición.");
            foreach (var root in scene.GetRootGameObjects())
                foreach (var inspection in root.GetComponentsInChildren<InspectionPoint>(true))
                    if (inspection.PersistentId == "valdara.marca_explanada")
                    {
                        GrabarMarcaDelSolar(inspection.transform.Find("Placa"));
                        SetString(inspection, "body", TextoGrabadoDelSolar);
                        EditorUtility.SetDirty(inspection);
                        UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
                        return;
                    }
            throw new System.InvalidOperationException("Falta la placa del solar de Pip.");
        }

        const string TextoGrabadoDelSolar = "Una casa grabada, justo donde ahora hay tierra. El trazo llega hasta una rueda de agua. Mora tiene su mapa abierto en la plaza.";

        static void GrabarMarcaDelSolar(Transform plate)
        {
            const string nombre = "Grabado de la casa y el molino";
            Transform anterior = plate.parent.Find(nombre);
            if (anterior) Object.DestroyImmediate(anterior.gameObject);
            Transform grabado = Group(nombre, plate.parent);
            grabado.localRotation = plate.localRotation;
            grabado.localPosition = plate.localPosition + plate.localRotation * Vector3.back * .0065f;
            Material tinta = Mat("Grabado en pizarra", new Color(.18f, .115f, .085f));

            // Frente de la losa, en metros. El techo, la bifurcación y la rueda caben en una sola mirada.
            void Trazar(string motivo, float grosor, params Vector2[] puntos)
            {
                for (int n = 1; n < puntos.Length; n++)
                {
                    Vector2 tramo = puntos[n] - puntos[n-1];
                    var linea = Part(PrimitiveType.Cube, motivo, grabado, (puntos[n]+puntos[n-1]) * .5f,
                        new Vector3(tramo.magnitude + grosor * .35f, grosor, .0015f), tinta,
                        Quaternion.Euler(0, 0, Mathf.Atan2(tramo.y, tramo.x) * Mathf.Rad2Deg));
                    linea.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                }
            }

            Trazar("Tejado", .006f, new(-.106f,.018f), new(-.066f,.057f), new(-.024f,.019f));
            Trazar("Casa", .005f, new(-.096f,.026f), new(-.096f,-.02f), new(-.038f,-.02f), new(-.038f,.028f));
            Trazar("Puerta", .004f, new(-.076f,-.02f), new(-.076f,.005f), new(-.060f,.005f), new(-.060f,-.02f));
            Trazar("Camino de la plaza", .004f, new(-.067f,-.023f), new(-.050f,-.045f), new(-.009f,-.047f), new(.015f,-.060f));
            Trazar("Derivación hacia el molino", .005f, new(-.010f,-.046f), new(.012f,-.023f), new(.026f,.005f), new(.043f,.012f));
            Vector2 eje = new(.074f,.019f);
            Vector2[] rueda = new Vector2[9];
            for (int i = 0; i < 8; i++)
            {
                float angulo = i * Mathf.PI / 4;
                rueda[i] = eje + .029f * new Vector2(Mathf.Cos(angulo), Mathf.Sin(angulo));
                if (i % 2 == 0) Trazar("Radio de la rueda", .0035f, eje, rueda[i]);
            }
            rueda[8] = rueda[0];
            Trazar("Rueda de agua", .005f, rueda);
        }

        static EncounterController BuildNightEncounter(Transform world, Transform sector, GameObject cat, CameraDirector director, params Corteza[] cortezas)
        {
            // Delante del porche, en el marco de la casa.
            Transform encounter = Group("Encuentro: noche", world);
            encounter.SetPositionAndRotation(sector.position, sector.rotation);
            var volume = encounter.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.center = new Vector3(0f, 0.6f, -3.4f);
            volume.size = new Vector3(7f, 1.2f, 4.8f);
            Transform checkpoint = Point(world, "Punto de control: noche", sector.TransformPoint(new Vector3(0f, 0f, -6.6f)), sector.eulerAngles.y);
            var controller = encounter.gameObject.AddComponent<EncounterController>();
            SetString(controller, "persistentId", Id("encuentro_noche"));
            SetString(controller, "requiredFlag", "noche_combate");
            SetRefs(controller, "enemies", cortezas);
            SetRef(controller, "director", director);
            SetRef(controller, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(controller, "player", cat.GetComponent<CatMotor>());
            SetRef(controller, "playerHealth", cat.GetComponent<Health>());
            SetRef(controller, "playerCombat", cat.GetComponent<CatCombat>());
            SetRef(controller, "checkpoint", checkpoint);
            return controller;
        }

        // ---------- utilidades ----------

        static Transform Point(Transform parent, string name, Vector3 worldPosition, float yaw)
        {
            Transform point = Group(name, parent);
            point.position = worldPosition;
            point.rotation = Quaternion.Euler(0f, yaw, 0f);
            return point;
        }

        static DialogueAsset SimpleDialogue(string assetName, params DialogueLine[] lines) => Dialogue(assetName, Node("inicio", lines: lines));

        static GameDatabase Database()
        {
            string path = DataFolder + "/GameDatabase.asset";
            var database = AssetDatabase.LoadAssetAtPath<GameDatabase>(path);
            if (database == null)
            {
                database = ScriptableObject.CreateInstance<GameDatabase>();
                AssetDatabase.CreateAsset(database, path);
            }
            database.Evidence.Clear();
            foreach (string guid in AssetDatabase.FindAssets("t:EvidenceDefinition", new[] { DataFolder }))
                database.Evidence.Add(AssetDatabase.LoadAssetAtPath<EvidenceDefinition>(AssetDatabase.GUIDToAssetPath(guid)));
            EditorUtility.SetDirty(database);
            return database;
        }
    }
}
