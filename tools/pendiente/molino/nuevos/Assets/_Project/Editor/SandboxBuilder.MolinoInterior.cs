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

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Interior del molino (C03.02–C03.05): su acústica, el mecanismo que se sigue de oído y responde a la palanca, el altillo
    /// con su escalera y la trampilla del foso, el rincón del escritorio en TER, las hojas del diario, la figura que cruza, la
    /// ventana de memoria y el mapa de Mora. Los pasos y la lógica de siempre están en SandboxBuilder.Molino.cs; lo de
    /// fuera (placas, marcas y encuentro del patio), en SandboxBuilder.MolinoCamino.cs. Todo en el marco del molino.
    /// </summary>
    public static partial class SandboxBuilder
    {
        /// <summary>Interior entre muros, para el fondo y la acústica: del umbral al muro del fondo.</summary>
        static readonly Vector3 MillInsideCenter = new Vector3(0f, 2.35f, 7f);
        static readonly Vector3 MillInsideSize = new Vector3(7.7f, 4.9f, 13.9f);

        // ---------- Símbolos ----------

        /// <summary>Los cinco símbolos de las ruedas, en el orden en que se suceden al girarlas.</summary>
        static readonly string[] MillSymbols = { "rueda", "gota", "casa", "lazo", "campana" };

        static Material SymbolMat(string symbol)
        {
            switch (symbol)
            {
                case "rueda": return Mat("Símbolo rueda", new Color(0.85f, 0.6f, 0.3f), emissive: true);
                case "gota": return Mat("Símbolo gota", new Color(0.3f, 0.55f, 0.85f), emissive: true);
                case "lazo": return Mat("Símbolo lazo", new Color(0.62f, 0.36f, 0.82f), emissive: true);
                case "campana": return Mat("Símbolo campana", new Color(0.95f, 0.82f, 0.36f), emissive: true);
                default: return Mat("Símbolo casa", new Color(0.9f, 0.9f, 0.85f), emissive: true);
            }
        }

        /// <summary>
        /// Un símbolo en el plano XY, de cara a −Z, de <paramref name="size"/> m: las mismas siluetas que UI/MillGlyphs. Cada uno
        /// se distingue por su forma, con o sin color.
        /// </summary>
        static GameObject SymbolGlyph(Transform parent, string symbol, float size, Material material)
        {
            Transform glyph = Group(symbol, parent);
            glyph.localScale = Vector3.one * size;
            void Bit(PrimitiveType type, string name, float x, float y, float w, float h, float turn = 0f, float depth = 0.1f) =>
                Part(type, name, glyph, new Vector3(x, y, 0f), new Vector3(w, h, depth), material, Quaternion.Euler(0f, 0f, turn));
            switch (symbol)
            {
                case "rueda":
                    for (int i = 0; i < 12; i++)
                    {
                        float a = i * 30f * Mathf.Deg2Rad;
                        Bit(PrimitiveType.Cube, "Llanta", Mathf.Cos(a) * 0.4f, Mathf.Sin(a) * 0.4f, 0.09f, 0.22f, i * 30f);
                    }
                    for (int i = 0; i < 4; i++) Bit(PrimitiveType.Cube, "Radio", 0f, 0f, 0.8f, 0.06f, i * 45f, 0.08f);
                    Bit(PrimitiveType.Sphere, "Buje", 0f, 0f, 0.2f, 0.2f, 0f, 0.14f);
                    break;
                case "gota":
                    Bit(PrimitiveType.Sphere, "Panza", 0f, -0.2f, 0.62f, 0.6f);
                    Bit(PrimitiveType.Sphere, "Hombro", 0f, -0.02f, 0.5f, 0.66f);
                    Bit(PrimitiveType.Sphere, "Cuello", 0f, 0.13f, 0.31f, 0.62f);
                    Bit(PrimitiveType.Sphere, "Punta", 0f, 0.27f, 0.14f, 0.48f);
                    break;
                case "casa":
                    Bit(PrimitiveType.Cube, "Muros", 0f, -0.22f, 0.62f, 0.5f);
                    Bit(PrimitiveType.Cube, "Tejado", 0f, 0.06f, 0.58f, 0.58f, 45f, 0.08f);
                    Bit(PrimitiveType.Cube, "Alero", 0f, 0.02f, 0.94f, 0.08f, 0f, 0.12f);
                    break;
                case "lazo":
                    foreach (float side in new[] { -1f, 1f })
                    {
                        Bit(PrimitiveType.Cube, "Asa alta", side * 0.26f, 0.2f, 0.46f, 0.09f, side * 22f);
                        Bit(PrimitiveType.Cube, "Asa baja", side * 0.26f, -0.02f, 0.46f, 0.09f, side * -16f);
                        Bit(PrimitiveType.Cube, "Vuelta", side * 0.47f, 0.1f, 0.1f, 0.3f, side * -6f);
                        Bit(PrimitiveType.Cube, "Cabo", side * 0.17f, -0.27f, 0.1f, 0.44f, side * 28f);
                    }
                    Bit(PrimitiveType.Sphere, "Nudo", 0f, 0.08f, 0.2f, 0.2f, 0f, 0.16f);
                    break;
                case "campana":
                    Bit(PrimitiveType.Sphere, "Cuerpo", 0f, 0.06f, 0.52f, 0.6f);
                    Bit(PrimitiveType.Cube, "Falda", 0f, -0.14f, 0.56f, 0.3f);
                    Bit(PrimitiveType.Cube, "Labio", 0f, -0.31f, 0.78f, 0.1f, 0f, 0.12f);
                    Bit(PrimitiveType.Sphere, "Badajo", 0f, -0.43f, 0.16f, 0.16f);
                    Bit(PrimitiveType.Sphere, "Asa", 0f, 0.42f, 0.16f, 0.16f);
                    break;
            }
            return glyph.gameObject;
        }

        /// <summary>
        /// La firma de la cinta en la caja de testigos (C02.02): un lazo, el signo que el diagrama del molino repite junto al
        /// testigo del este (C03.03). Aparece al registrarla y se queda.
        /// </summary>
        static void BuildRibbonSign(Transform box)
        {
            if (box.Find("Firma de la cinta") != null) return;
            Transform sign = Group("Firma de la cinta", box);
            sign.SetLocalPositionAndRotation(new Vector3(0.15f, 0.332f, -0.07f), Quaternion.Euler(90f, 0f, 0f));
            SymbolGlyph(sign, "lazo", 0.11f, SymbolMat("lazo"));
            Gate(box, sign.gameObject, shownFrom: "prueba_cinta_preservada");
        }

        // ---------- Diario ----------

        /// <summary>
        /// Las dos hojas del diario (C03.03): el texto y el diagrama. Cada una se ve abierta sobre el atril mientras se lee y, a
        /// la vez, su texto y su diagrama ampliado salen en la interfaz. El orden de los símbolos solo está aquí.
        /// </summary>
        static void BuildDiaryPages(Transform desk, Transform diary, InspectionPoint inspection)
        {
            Material paper = Mat("Papel", new Color(0.92f, 0.86f, 0.7f));
            Material ink = MillInk;
            Transform book = Group("Hojas del diario", desk);
            book.SetLocalPositionAndRotation(diary.localPosition + diary.localRotation * new Vector3(0f, diary.localScale.y / 2f + 0.002f, 0f), diary.localRotation);
            foreach (float side in new[] { -1f, 1f })
                Part(PrimitiveType.Cube, "Hoja", book, new Vector3(side * 0.08f, 0.002f, 0f), new Vector3(0.154f, 0.005f, 0.2f), paper);
            Part(PrimitiveType.Cube, "Lomo", book, new Vector3(0f, 0.004f, 0f), new Vector3(0.006f, 0.004f, 0.2f), ink);

            void Writing(Transform page, float x, float top, int lines, int seed)
            {
                var random = new System.Random(seed);
                for (int i = 0; i < lines; i++)
                {
                    float w = 0.07f + 0.05f * (float)random.NextDouble();
                    Part(PrimitiveType.Cube, "Renglón", page, new Vector3(x - 0.062f + w / 2f, 0.0058f, top - i * 0.019f), new Vector3(w, 0.001f, 0.0045f), ink);
                }
            }

            Transform text = Group("Hoja 1: texto", book);
            Writing(text, -0.08f, 0.078f, 9, 3);
            Writing(text, 0.08f, 0.078f, 6, 8);

            Transform diagram = Group("Hoja 2: diagrama", book);
            string[] order = { "rueda", "gota", "lazo" };
            for (int i = 0; i < order.Length; i++)
            {
                Transform sign = Group("Signo", diagram);
                sign.SetLocalPositionAndRotation(new Vector3((i - 1) * 0.1f, 0.0075f, 0.04f), Quaternion.Euler(90f, 0f, 0f));
                SymbolGlyph(sign, order[i], 0.058f, ink);
                if (i > 0) Part(PrimitiveType.Cube, "Trazo", diagram, new Vector3((i - 1.5f) * 0.1f, 0.006f, 0.04f), new Vector3(0.034f, 0.001f, 0.004f), ink);
                Part(PrimitiveType.Cube, "Rótulo", diagram, new Vector3((i - 1) * 0.1f, 0.006f, -0.002f), new Vector3(0.05f, 0.001f, 0.005f), ink);
            }
            Writing(diagram, -0.08f, -0.03f, 4, 21);
            Writing(diagram, 0.08f, -0.03f, 4, 34);
            diagram.gameObject.SetActive(false);

            Set(inspection, "pages", p =>
            {
                p.arraySize = 2;
                SerializedProperty first = p.GetArrayElementAtIndex(0), second = p.GetArrayElementAtIndex(1);
                first.FindPropertyRelative("body").stringValue =
                    "«El mecanismo sigue la casa que recuerda, no la que está delante. He marcado la conexión del este para no volver a perderla».\n\nMás abajo, con otra tinta: «La pieza del eje no se toca: es lo que lo mantiene en pie».";
                first.FindPropertyRelative("diagram").arraySize = 0;
                first.FindPropertyRelative("diagramLabels").arraySize = 0;
                first.FindPropertyRelative("visual").objectReferenceValue = text.gameObject;
                second.FindPropertyRelative("body").stringValue =
                    "«Soporte, conexión y testigo, en este orden». Junto al tercero: «Testigo del este. No es la casa: es su señal».\n\n«Para rearmarlo: una pieza nueva, un fragmento de soporte y la placa testigo. Las defensas del camino están hechas de esos fragmentos. Después, la campanilla».";
                Strings(second.FindPropertyRelative("diagram"), order);
                Strings(second.FindPropertyRelative("diagramLabels"), "soporte", "conexión", "testigo");
                second.FindPropertyRelative("visual").objectReferenceValue = diagram.gameObject;
            });
        }

        static void Strings(SerializedProperty array, params string[] values)
        {
            array.arraySize = values.Length;
            for (int i = 0; i < values.Length; i++) array.GetArrayElementAtIndex(i).stringValue = values[i];
        }

        // ---------- Interior ----------

        static void BuildMillInterior(Transform mill, GameObject cat, CameraDirector director)
        {
            Transform room = mill.Find("Cuarto de mantenimiento");
            Transform divider = mill.Find("Muro divisorio");
            SlidingGate gate = divider.Find("Compuerta del cuarto").GetComponent<SlidingGate>();

            // El mecanismo: un engranaje sobre la palanca, unido por una cadena a la compuerta, y el del eje de la rueda en el
            // cuarto. Giran a tirones de raíz hasta la restauración; suenan desde donde están (§14.4).
            Transform gear = Gear(divider, "Engranaje de la palanca", new Vector3(1.2f, 2.35f, 7.4f), Quaternion.identity, 0.62f, 10);
            Material iron = Mat("Hierro", new Color(0.3f, 0.3f, 0.33f));
            Part(PrimitiveType.Cube, "Vástago de la palanca", divider, new Vector3(1.2f, 1.9f, 7.44f), new Vector3(0.04f, 0.7f, 0.04f), iron);
            Part(PrimitiveType.Cube, "Cadena", divider, new Vector3(-0.42f, 2.62f, 7.43f), new Vector3(2.9f, 0.035f, 0.035f), iron);
            Part(PrimitiveType.Cube, "Cadena de la compuerta", divider, new Vector3(-1.86f, 2.32f, 7.43f), new Vector3(0.035f, 0.62f, 0.035f), iron);
            Transform axle = Gear(room, "Engranaje del eje", new Vector3(3.6f, 1.6f, 10.6f), Quaternion.Euler(0f, 90f, 0f), 1f, 14);
            Part(PrimitiveType.Cylinder, "Eje de la rueda", room, new Vector3(3.5f, 1.6f, 10.6f), new Vector3(0.14f, 0.32f, 0.14f), Mat("Viga", new Color(0.3f, 0.2f, 0.13f)), Quaternion.Euler(0f, 0f, 90f));

            AmbientEmitter dryLever = MechanismEmitter(mill, "Mecanismo (palanca)", new Vector3(1.2f, 2.2f, 7.2f), SoundKeys.AmbMechanismDry, 1f, stopsWhenRestored: true);
            AmbientEmitter wetLever = MechanismEmitter(mill, "Mecanismo con agua (palanca)", new Vector3(1.2f, 2.2f, 7.2f), SoundKeys.AmbMechanismWater, 0.7f, stopsWhenRestored: false);
            AmbientEmitter dryAxle = MechanismEmitter(room, "Mecanismo (eje)", new Vector3(3.2f, 1.6f, 10.6f), SoundKeys.AmbMechanismDry, 0.9f, stopsWhenRestored: true);
            AmbientEmitter wetAxle = MechanismEmitter(room, "Mecanismo con agua (eje)", new Vector3(3.2f, 1.6f, 10.6f), SoundKeys.AmbMechanismWater, 1f, stopsWhenRestored: false);

            // Dentro suena a dentro: fondo propio (se funde con el de la aldea) y lo de fuera, apagado por los muros.
            Transform inside = Group("Ambiente del interior", mill);
            inside.localPosition = MillInsideCenter;
            inside.gameObject.AddComponent<AmbienceZone>().Configure(SoundKeys.AmbMillInterior, SoundKeys.AmbMillInterior, null, MillInsideSize, 0f, 3);
            var acoustics = inside.gameObject.AddComponent<InteriorAcoustics>();
            Set(acoustics, "size", p => p.vector3Value = MillInsideSize);
            SetRefs(acoustics, "inside", dryLever, wetLever);
            SetRefs(acoustics, "behindGate", dryAxle, wetAxle);
            SetRef(acoustics, "gate", gate);

            // Lo que se guarda en un molino, contra los muros del vestíbulo y lejos de la caja y de la puerta.
            Prop(mill, "Barril", new Vector3(-3.25f, 0.04f, 1.1f), 20f, new Vector3(0.55f, 0.7f, 0.55f));
            Prop(mill, "Barril", new Vector3(-3.3f, 0.04f, 1.8f), 75f, new Vector3(0.55f, 0.7f, 0.55f));
            Prop(mill, "Cajas", new Vector3(3.2f, 0.04f, 1.6f), 90f, new Vector3(1.4f, 0.8f, 0.8f), new Vector3(0f, 0f, 0.05f));

            BuildDeskCorner(room);
            Transform loft = BuildLoft(room);
            Transform hatch = BuildHatch(room);
            BuildFleetingFigure(room, cat, loft.Find("Tablón suelto"), hatch);
            BuildMechanismFeedback(mill, room, director, gear);
            BuildMillAutosaves(mill, cat, director);
        }

        /// <summary>Engranaje de madera con el eje en su Z local. Gira «por magia» hasta la restauración (Spinner) y con raíces blancas.</summary>
        static Transform Gear(Transform parent, string name, Vector3 position, Quaternion rotation, float diameter, int teeth)
        {
            Transform gear = Group(name, parent);
            gear.SetLocalPositionAndRotation(position, rotation);
            Material wood = Mat("Viga", new Color(0.3f, 0.2f, 0.13f));
            float r = diameter / 2f;
            Part(PrimitiveType.Cylinder, "Disco", gear, Vector3.zero, new Vector3(diameter * 0.86f, 0.035f, diameter * 0.86f), wood, Quaternion.Euler(90f, 0f, 0f));
            for (int i = 0; i < teeth; i++)
            {
                Quaternion turn = Quaternion.Euler(0f, 0f, i * 360f / teeth);
                Part(PrimitiveType.Cube, "Diente", gear, turn * new Vector3(0f, r * 0.94f, 0f), new Vector3(diameter * 0.1f, diameter * 0.16f, 0.07f), wood, turn);
            }
            for (int i = 0; i < 2; i++)
                Part(PrimitiveType.Cube, "Aspa", gear, new Vector3(0f, 0f, -0.045f), new Vector3(diameter * 0.8f, 0.05f, 0.03f), Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f)), Quaternion.Euler(0f, 0f, i * 90f));
            Part(PrimitiveType.Cylinder, "Buje", gear, Vector3.zero, new Vector3(diameter * 0.2f, 0.06f, diameter * 0.2f), Mat("Hierro", new Color(0.3f, 0.3f, 0.33f)), Quaternion.Euler(90f, 0f, 0f));
            var spinner = gear.gameObject.AddComponent<Spinner>();
            SetString(spinner, "requiredFlag", "molino_restaurado");
            Set(spinner, "degreesPerSecond", p => p.vector3Value = new Vector3(0f, 0f, 46f));
            Set(spinner, "degreesBeforeFlag", p => p.vector3Value = new Vector3(0f, 0f, 19f));

            Transform magic = Group("Raíces en el engranaje", gear);
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            for (int i = 0; i < 3; i++)
                Part(PrimitiveType.Capsule, "Raíz", magic, Quaternion.Euler(0f, 0f, i * 120f + 15f) * new Vector3(0f, r * 0.5f, -0.06f), new Vector3(0.045f, r * 0.42f, 0.045f), white,
                    Quaternion.Euler(0f, 0f, i * 120f + 28f));
            Gate(parent, magic.gameObject, hiddenFrom: "molino_restaurado");
            return gear;
        }

        static AmbientEmitter MechanismEmitter(Transform parent, string name, Vector3 position, string key, float volume, bool stopsWhenRestored)
        {
            Transform at = Group(name, parent);
            at.localPosition = position;
            var emitter = at.gameObject.AddComponent<AmbientEmitter>();
            emitter.Configure(key, volume, 1f, 10f, null, "molino_restaurado", stopsWhenRestored);
            return emitter;
        }

        /// <summary>El rincón del diario en TER (C03.03: «TER vuelve antes de devolver el movimiento»), mirando al otro lado del cuarto.</summary>
        static void BuildDeskCorner(Transform room)
        {
            Transform zone = Group("Zona TER del escritorio", room);
            zone.localPosition = new Vector3(2.2f, 1.5f, 12.55f);
            var volume = zone.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.size = new Vector3(3.1f, 3f, 2.7f);
            Transform look = Group("Mirada", zone);
            look.localRotation = Quaternion.Euler(0f, -90f, 0f);
            var cameraZone = zone.gameObject.AddComponent<CameraZone>();
            SetString(cameraZone, "zoneId", Id("molino.escritorio"));
            SetRef(cameraZone, "baseForward", look);

            Transform candle = Group("Vela", room.Find("Mesa"));
            candle.localPosition = new Vector3(0.36f, DeskHeight, 0.16f);
            Part(PrimitiveType.Cylinder, "Cera", candle, new Vector3(0f, 0.05f, 0f), new Vector3(0.05f, 0.05f, 0.05f), Mat("Papel", new Color(0.92f, 0.86f, 0.7f)));
            Part(PrimitiveType.Sphere, "Llama", candle, new Vector3(0f, 0.13f, 0f), new Vector3(0.035f, 0.07f, 0.035f), Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true));
            WarmLight(candle, "Luz de la vela", new Vector3(0f, 0.25f, 0f), 2.6f, 1.6f);
        }

        static Light WarmLight(Transform parent, string name, Vector3 position, float range, float intensity)
        {
            var light = new GameObject(name).AddComponent<Light>();
            light.transform.SetParent(parent, false);
            light.transform.localPosition = position;
            light.type = LightType.Point;
            light.color = new Color(1f, 0.76f, 0.46f);
            light.range = range;
            light.intensity = intensity;
            return light;
        }

        /// <summary>Altillo del fondo con su escalera: de ahí viene el golpe. No tapa nada del cuarto desde la isométrica (rumbo 35°, 38°).</summary>
        static Transform BuildLoft(Transform room)
        {
            Transform loft = Group("Altillo", room);
            Material beam = Mat("Viga", new Color(0.3f, 0.2f, 0.13f));
            Material plank = Mat("Suelo madera", new Color(0.62f, 0.47f, 0.3f));
            Part(PrimitiveType.Cube, "Tablado", loft, new Vector3(-2.82f, 2.4f, 13.18f), new Vector3(1.9f, 0.08f, 1.36f), plank);
            Part(PrimitiveType.Cube, "Viga", loft, new Vector3(-2.82f, 2.3f, 12.56f), new Vector3(1.9f, 0.14f, 0.12f), beam);
            Part(PrimitiveType.Cube, "Pie derecho", loft, new Vector3(-1.94f, 1.15f, 12.56f), new Vector3(0.1f, 2.3f, 0.1f), beam);
            Part(PrimitiveType.Cube, "Tablón suelto", loft, new Vector3(-2.3f, 2.48f, 12.62f), new Vector3(0.62f, 0.05f, 0.2f), plank, Quaternion.Euler(0f, 8f, 3f));
            foreach (float x in new[] { -3.62f, -3.22f })
                Part(PrimitiveType.Cube, "Larguero", loft, new Vector3(x, 1.28f, 12.36f), new Vector3(0.06f, 2.6f, 0.06f), beam, Quaternion.Euler(5f, 0f, 0f));
            for (int i = 0; i < 6; i++)
                Part(PrimitiveType.Cube, "Peldaño", loft, new Vector3(-3.42f, 0.3f + i * 0.4f, 12.28f + i * 0.035f), new Vector3(0.4f, 0.04f, 0.06f), beam);
            Blocker("Escalera (bloqueo)", loft, new Vector3(-3.42f, 0.7f, 12.34f), new Vector3(0.46f, 1.4f, 0.2f));
            return loft;
        }

        /// <summary>Trampilla abierta del foso, junto a la compuerta: por ahí se va la figura. Después se puede examinar.</summary>
        static Transform BuildHatch(Transform room)
        {
            Transform hatch = Group("Trampilla del foso", room);
            hatch.localPosition = new Vector3(-2.95f, 0.04f, 8.62f);
            Material beam = Mat("Viga", new Color(0.3f, 0.2f, 0.13f));
            Part(PrimitiveType.Cube, "Hueco", hatch, new Vector3(0f, 0.004f, 0f), new Vector3(0.6f, 0.006f, 0.6f), Mat("Hueco oscuro", new Color(0.05f, 0.04f, 0.04f)));
            foreach (float s in new[] { -1f, 1f })
            {
                Part(PrimitiveType.Cube, "Marco", hatch, new Vector3(s * 0.33f, 0.02f, 0f), new Vector3(0.07f, 0.04f, 0.73f), beam);
                Part(PrimitiveType.Cube, "Marco", hatch, new Vector3(0f, 0.02f, s * 0.33f), new Vector3(0.6f, 0.04f, 0.07f), beam);
            }
            Part(PrimitiveType.Cube, "Tapa", hatch, new Vector3(-0.42f, 0.32f, 0f), new Vector3(0.05f, 0.6f, 0.6f), Mat("Puerta", new Color(0.36f, 0.22f, 0.13f)), Quaternion.Euler(0f, 0f, 12f));
            Blocker("Hueco (bloqueo)", hatch, new Vector3(0f, 0.25f, 0f), new Vector3(0.62f, 0.5f, 0.62f));

            Transform detail = Group("Examinar la trampilla", hatch);
            Transform point = Group("Punto de interacción", detail);
            point.localPosition = new Vector3(0.36f, 0.3f, 0f);
            var examine = detail.gameObject.AddComponent<Examinable>();
            SetString(examine, "persistentId", Id("molino.trampilla"));
            SetString(examine, "label", "la trampilla");
            SetString(examine, "observation", "Abajo solo se oye el agua del foso. Por aquí no cabe nadie de mi tamaño.");
            SetString(examine, "placeName", "Trampilla del molino");
            SetString(examine, "note", "Algo pequeño y pálido cruzó el cuarto y bajó por la trampilla del foso. Se parecía a lo que vi por la cerradura de Pip.");
            SetRef(examine, "point", point);
            Gate(hatch, detail.gameObject, shownFrom: Id("molino.figura_fuera"));
            return hatch;
        }

        /// <summary>
        /// La figura que cruza tras el golpe (C03.03): la silueta de Pip, con su paso, pero toda de un color pálido y sin cinta
        /// ni carrete, como la copia de la cerradura. Si el modelo no está, la figura de primitivas de esa copia.
        /// </summary>
        static void BuildFleetingFigure(Transform room, GameObject cat, Transform rattled, Transform hatch)
        {
            Transform root = Group("Figura que cruza", room);
            Transform figure = Group("Figura", root);
            Material pale = Mat("Copia pálida", new Color(0.78f, 0.78f, 0.8f));
            if (NpcModel(figure, "Pip") != null)
            {
                foreach (string part in new[] { "Carrete", "Cinta_Violeta" })
                {
                    GameObject held = NpcPart(figure, part);
                    if (held != null) held.SetActive(false);
                }
                foreach (Renderer renderer in figure.GetComponentsInChildren<Renderer>(true))
                {
                    var materials = new Material[renderer.sharedMaterials.Length];
                    for (int i = 0; i < materials.Length; i++) materials[i] = pale;
                    renderer.sharedMaterials = materials;
                }
                NpcAnimator animation = AnimateNpc(figure, "Pip", null);
                // Nadie habla por ella y no lleva nada en las manos.
                if (animation != null) SetString(animation, "speaker", "");
                if (animation != null) SetString(animation, "heldPart", "");
            }
            else
            {
                BuildRabbit(figure, "Copia", Vector3.zero, 0f, pale, null).localScale = Vector3.one * 0.85f;
            }

            Vector3[] route = { new Vector3(-3.35f, 0.04f, 11.9f), new Vector3(-2.75f, 0.04f, 10.7f), new Vector3(-2.7f, 0.04f, 9.7f), hatch.localPosition };
            var path = new Transform[route.Length];
            for (int i = 0; i < route.Length; i++)
            {
                path[i] = Group($"Paso {i + 1}", root);
                path[i].localPosition = route[i];
            }
            var crossing = root.gameObject.AddComponent<FleetingFigure>();
            SetString(crossing, "persistentId", Id("molino.figura"));
            SetString(crossing, "goneId", Id("molino.figura_fuera"));
            SetRef(crossing, "figure", figure);
            SetRefs(crossing, "path", path);
            SetRef(crossing, "watched", cat.transform);
            SetRef(crossing, "rattled", rattled);
            root.gameObject.SetActive(false);
            SetRef(room.Find("Golpe en el piso de arriba").GetComponent<StoryBeat>(), "reveal", root.gameObject);
        }

        /// <summary>Respuesta física de la caja, la palanca y el soporte (MechanismFeedback).</summary>
        static void BuildMechanismFeedback(Transform mill, Transform room, CameraDirector director, Transform gear)
        {
            Transform support = room.Find("Soporte del molino");
            var feedback = support.gameObject.AddComponent<MechanismFeedback>();
            SetRef(feedback, "director", director);
            SetRef(feedback, "crate", mill.Find("Caja con asas").GetComponent<RailPushable>());
            SetRef(feedback, "crateVisual", mill.Find("Caja con asas/Cuerpo"));
            SetRef(feedback, "lever", mill.Find("Palanca alta").GetComponent<Lever>());
            SetRef(feedback, "gear", gear);
            SetRefs(feedback, "components", support.Find("Reparación").GetComponent<RepairSpot>(), support.Find("Ranura de la placa").GetComponent<RepairSpot>(),
                support.Find("Base del soporte").GetComponent<RepairSpot>());
            SetRef(feedback, "symbols", room.Find("Símbolos").GetComponent<SymbolLock>());
            SetRef(feedback, "supportLight", WarmLight(support, "Luz del soporte", new Vector3(0f, 1.1f, -0.2f), 2.4f, 0.5f));
            GameObject ready = Part(PrimitiveType.Cube, "Símbolos encendidos", room, new Vector3(-1.8f, 0.28f, 13.83f), new Vector3(2.3f, 0.04f, 0.03f), Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true));
            ready.SetActive(false);
            SetRef(feedback, "readyGlow", ready);
            SetString(feedback, "armedId", Id("molino.soporte_armado"));
        }

        /// <summary>Autoguardados del capítulo (§12.4–12.5): patio seguro, al entrar, tras el diagrama (pasada la figura) y restaurado.</summary>
        static void BuildMillAutosaves(Transform mill, GameObject cat, CameraDirector director)
        {
            var autosave = Group("Autoguardados", mill).gameObject.AddComponent<MissionAutosave>();
            SetRef(autosave, "saves", Object.FindAnyObjectByType<SaveSystem>());
            SetRef(autosave, "director", director);
            SetRef(autosave, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(autosave, "player", cat.GetComponent<CatMotor>());
            (string key, string label, float delay)[] points =
            {
                (PatioEncounterId, "Patio del molino", 3f),
                (Id("molino.puerta"), "Al entrar en el molino", 0.5f),
                // Tras el golpe y la figura, que duran unos doce segundos.
                (Id("molino.diario"), "Tras el diagrama del molino", 15f),
                ("molino_restaurado", "Molino restaurado", 2f),
            };
            Set(autosave, "points", p =>
            {
                p.arraySize = points.Length;
                for (int i = 0; i < points.Length; i++)
                {
                    SerializedProperty point = p.GetArrayElementAtIndex(i);
                    point.FindPropertyRelative("key").stringValue = points[i].key;
                    point.FindPropertyRelative("label").stringValue = points[i].label;
                    point.FindPropertyRelative("delay").floatValue = points[i].delay;
                }
            });
        }

        // ---------- Restauración y salida ----------

        /// <summary>
        /// La ventana de memoria (C03.04): un marco de luz sobre el soporte con la casa de Pip, pálida y pequeña, y a su lado el
        /// farol encendido de un refugio. Empieza apagada: la abre el momento de la restauración.
        /// </summary>
        static GameObject BuildMemoryWindow(Transform room, DialogueRunner runner)
        {
            Transform root = Group("Ventana de memoria", room);
            root.localPosition = new Vector3(-1.2f, 1.55f, 12.3f);
            Transform vision = Group("Visión", root);
            Material honey = Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true);
            // Pálida y con algo de luz propia, pero sin quemarse: las aristas y las ventanas de la casa se tienen que leer.
            Material pale = Mat("Memoria pálida", new Color(0.74f, 0.8f, 0.95f));
            pale.SetColor("_EmissionColor", new Color(0.2f, 0.23f, 0.32f));
            Part(PrimitiveType.Cube, "Fondo", vision, new Vector3(0f, 0f, 0.08f), new Vector3(1.5f, 0.96f, 0.02f), Mat("Memoria fondo", new Color(0.2f, 0.21f, 0.33f)));
            foreach (float s in new[] { -1f, 1f })
            {
                Part(PrimitiveType.Cube, "Marco", vision, new Vector3(s * 0.77f, 0f, 0f), new Vector3(0.05f, 1.06f, 0.07f), honey);
                Part(PrimitiveType.Cube, "Marco", vision, new Vector3(0f, s * 0.5f, 0f), new Vector3(1.54f, 0.05f, 0.07f), honey);
            }

            // La casa presente de Pip con su ala, la de su sector (BuildPipHouse, BuildPipWing), en miniatura y aplastada como un relieve.
            Transform house = Group("Casa de Pip (memoria)", vision);
            house.localPosition = new Vector3(-0.36f, -0.4f, 0f);
            house.localScale = new Vector3(0.14f, 0.14f, 0.04f);
            Kit("CasaPip_Fachada", house, Vector3.zero, shadows: false);
            Kit("CasaPip_Trasera", house, Vector3.zero, shadows: false);
            Kit("CasaPip_Ala", house, new Vector3(3.75f, 0f, 0.45f), shadows: false);
            foreach (Renderer renderer in house.GetComponentsInChildren<Renderer>(true))
            {
                var materials = new Material[renderer.sharedMaterials.Length];
                for (int i = 0; i < materials.Length; i++) materials[i] = pale;
                renderer.sharedMaterials = materials;
            }

            // La señal de refugio: un farol encendido bajo un tejadillo, lo único cálido de la visión.
            Transform refuge = Group("Señal de refugio", vision);
            refuge.localPosition = new Vector3(0.56f, -0.4f, -0.01f);
            Part(PrimitiveType.Cube, "Poste", refuge, new Vector3(0f, 0.17f, 0f), new Vector3(0.025f, 0.34f, 0.025f), pale);
            Part(PrimitiveType.Sphere, "Farol", refuge, new Vector3(0f, 0.37f, 0f), new Vector3(0.1f, 0.12f, 0.06f), honey);
            foreach (float s in new[] { -1f, 1f })
                Part(PrimitiveType.Cube, "Tejadillo", refuge, new Vector3(s * 0.065f, 0.5f, 0f), new Vector3(0.16f, 0.025f, 0.05f), honey, Quaternion.Euler(0f, 0f, -s * 32f));
            for (int i = 0; i < 4; i++)
                Part(PrimitiveType.Cube, "Rastro de luz", vision, new Vector3(0.2f + i * 0.09f, -0.41f, -0.01f), new Vector3(0.05f, 0.015f, 0.02f), honey);
            Light light = WarmLight(refuge, "Luz del refugio", new Vector3(0f, 0.4f, -0.3f), 2.6f, 2.4f);

            var window = root.gameObject.AddComponent<MemoryWindow>();
            SetString(window, "persistentId", Id("molino.ventana_memoria"));
            SetRef(window, "vision", vision);
            SetRef(window, "refuge", light);
            SetRef(window, "runner", runner);
            root.gameObject.SetActive(false);
            return root.gameObject;
        }

        /// <summary>
        /// El mapa de Mora abierto sobre una caja, junto a ella (C03.05): el camino del este, encendido, coincide por primera vez
        /// con la marca que no recordaba haber hecho.
        /// </summary>
        static void BuildMoraMap(Transform parent)
        {
            Transform table = Group("Mapa de Mora", parent);
            table.SetLocalPositionAndRotation(new Vector3(-4.6f, 0f, -6.5f), Quaternion.Euler(0f, 18f, 0f));
            Box("Caja", table, new Vector3(0f, 0.17f, 0f), new Vector3(0.62f, 0.34f, 0.46f), Mat("Caja", new Color(0.6f, 0.44f, 0.27f)));
            Part(PrimitiveType.Cube, "Pergamino", table, new Vector3(0f, 0.345f, 0f), new Vector3(0.56f, 0.008f, 0.4f), Mat("Papel", new Color(0.92f, 0.86f, 0.7f)));
            Material ink = MillInk;
            Material honey = Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true);
            void Stroke(string name, float x0, float z0, float x1, float z1, float width, Material material, float y)
            {
                Vector3 a = new Vector3(x0, y, z0), b = new Vector3(x1, y, z1);
                Part(PrimitiveType.Cube, name, table, (a + b) / 2f, new Vector3(width, 0.003f, (b - a).magnitude), material, Quaternion.LookRotation(b - a));
            }
            Stroke("Río", -0.24f, 0.1f, -0.02f, 0.06f, 0.012f, ink, 0.351f);
            Stroke("Río", -0.02f, 0.06f, 0.2f, 0.15f, 0.012f, ink, 0.351f);
            Stroke("Camino", -0.08f, -0.14f, -0.12f, 0.02f, 0.008f, ink, 0.351f);
            Part(PrimitiveType.Cylinder, "Plaza", table, new Vector3(-0.08f, 0.351f, -0.13f), new Vector3(0.05f, 0.002f, 0.05f), ink);
            Part(PrimitiveType.Cube, "Molino", table, new Vector3(-0.13f, 0.352f, 0.09f), new Vector3(0.035f, 0.003f, 0.035f), ink, Quaternion.Euler(0f, 45f, 0f));
            // La marca de Mora (blanca) y, encima, el camino del este que el molino acaba de devolver.
            Part(PrimitiveType.Cylinder, "Marca del este", table, new Vector3(0.17f, 0.351f, -0.06f), new Vector3(0.1f, 0.002f, 0.1f), Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true));
            Stroke("Camino del este", -0.13f, 0.09f, 0.06f, 0.0f, 0.014f, honey, 0.354f);
            Stroke("Camino del este", 0.06f, 0.0f, 0.17f, -0.06f, 0.014f, honey, 0.354f);
            Gate(parent, table.gameObject, shownFrom: "molino_restaurado");
        }

        // ---------- Rehacer solo el molino ----------

        /// <summary>
        /// Rehace el molino (con su acueducto, sus marcas y su encuentro), los objetivos del recorrido y la firma de la cinta en
        /// la escena de Valdara abierta, y la guarda. Reconstruir la región entera también reescribe materiales de otras.
        /// </summary>
        [MenuItem("El Bosque/Molino: rehacer en la escena abierta de Valdara")]
        public static string ApplyValdaraMolino()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath) return "La escena abierta no es Valdara: " + scene.path;
            GameObject root = GameObject.Find("Mundo");
            var cat = Object.FindAnyObjectByType<CatMotor>();
            var director = Object.FindAnyObjectByType<CameraDirector>();
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            if (root == null || cat == null || director == null || runner == null) return "Faltan «Mundo», el gato, la cámara o el diálogo";
            Transform world = root.transform;
            Ids = "valdara";
            DefineChannels();
            foreach (string old in new[] { "Molino", "Acueducto del molino", "Marcas del molino" })
            {
                Transform previous = world.Find(old);
                if (previous != null) Object.DestroyImmediate(previous.gameObject);
            }
            BuildMill(world, cat.gameObject, director, runner);
            var boxes = Object.FindObjectsByType<ElBosque.Resonance.WitnessBox>(FindObjectsInactive.Include);
            foreach (var box in boxes) BuildRibbonSign(box.transform);
            var route = Object.FindAnyObjectByType<RouteProgress>();
            if (route != null) SetRouteSteps(route);

            var materials = new System.Collections.Generic.HashSet<Material>();
            foreach (string rebuilt in new[] { "Molino", "Acueducto del molino", "Marcas del molino" })
                foreach (Renderer renderer in world.Find(rebuilt).GetComponentsInChildren<Renderer>(true))
                    foreach (Material material in renderer.sharedMaterials)
                        if (material != null) materials.Add(material);
            foreach (Material material in materials)
            {
                if (!material.HasProperty("_OutlineWidth")) continue;
                material.SetShaderPassEnabled("SRPDEFAULTUNLIT", material.GetFloat("_OutlineWidth") >= 0.01f);
                EditorUtility.SetDirty(material);
            }
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            string done = $"Molino rehecho: {world.Find("Molino").GetComponentsInChildren<Interactable>(true).Length} interactuables, {world.Find("Marcas del molino").GetComponentsInChildren<MaintenancePlate>(true).Length} placas, {materials.Count} materiales";
            Debug.Log("[El Bosque] " + done);
            return done;
        }
    }
}
