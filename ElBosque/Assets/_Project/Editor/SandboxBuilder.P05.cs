using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Parte de P05 del sandbox (§13.1, C02.02–C02.03): pulso de resonancia, cuaderno, la caja de
    /// testigos con la cinta y la elección de arraigo al oeste de la casa (atajo del puente o
    /// depósito), con una cama provisional que pasa al amanecer para ver la consecuencia.
    /// </summary>
    public static partial class SandboxBuilder
    {
        static void AddResonance(GameObject cat, CameraDirector director)
        {
            GameObject ring = Part(PrimitiveType.Cylinder, "Anillo del pulso", cat.transform, new Vector3(0f, 0.05f, 0f),
                new Vector3(0.5f, 0.005f, 0.5f), Mat("Pulso", new Color(1f, 0.95f, 0.8f), emissive: true));
            var pulse = cat.AddComponent<ResonancePulse>();
            SetRef(pulse, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(pulse, "motor", cat.GetComponent<CatMotor>());
            SetRef(pulse, "health", cat.GetComponent<Health>());
            SetRef(pulse, "director", director);
            SetRef(pulse, "ringVisual", ring.transform);
        }

        static void BuildP05(Transform world, Transform house, GameObject cat, CameraDirector director)
        {
            AnchorChoiceView choiceView = AddP05Interface(cat, director, "Busca a Nara, tu abuela. Antes de la noche, protege lo que puedas y guarda pruebas de lo que recuerdas.");
            ItemDefinition ribbon = Item("Cinta", "cinta", "cinta violeta", "cintas violetas");

            BuildRibbon(world, ribbon);
            BuildWitnessBox(house, ribbon, "Elige qué proteger con el soporte de Mora: el atajo del puente o el depósito.");
            BuildBed(house);

            Transform area = Group("Área P05 (arraigo)", world);
            BuildDitch(area);
            ItemDefinition support = Item("Soporte", "soporte", "soporte portátil", "soportes portátiles");
            BuildShortcutSite(area, director, choiceView, support);
            BuildDepositSite(area, director, choiceView, support);
            BuildConnection(area);
        }

        static AnchorChoiceView AddP05Interface(GameObject cat, CameraDirector director, string objective)
        {
            GameObject systems = GameObject.Find("Sistemas");
            GameObject hud = systems.transform.Find("HUD").gameObject;
            var input = cat.GetComponent<PlayerInputReader>();
            SetRef(hud.GetComponent<HudView>(), "pulse", cat.GetComponent<ResonancePulse>());

            var notebook = hud.AddComponent<NotebookView>();
            SetRef(notebook, "input", input);
            SetRef(notebook, "director", director);
            SetRef(notebook, "dialogue", systems.GetComponent<DialogueRunner>());

            var choice = hud.AddComponent<AnchorChoiceView>();
            SetRef(choice, "input", input);

            // La carta y la fotografía vienen de casa (§9.1): pruebas exteriores desde el principio.
            var seed = systems.AddComponent<NotebookSeed>();
            SetRefs(seed, "initialEvidence",
                Evidence("Carta", "carta_nara", "Carta de Nara",
                    "«Alma: los caminos están perdiendo sus nombres. Pronto no podré sostenerlos. Si aún tienes mi campanilla, conserva su sonido y busca la torre. He intentado volver. No quiero olvidarte antes de que sepas por qué me quedé. Mamá». Lleva el emblema de los campaneros.",
                    Provenance.Exterior),
                Evidence("Fotografia", "foto_alma_nara", "Fotografía de Alma con Nara",
                    "Venía dentro del sobre. Alma, muy joven, junto a Nara delante de una torre de campanas.",
                    Provenance.Exterior));
            SetString(seed, "objective", objective);
            Set(seed, "placeNames", p => { p.arraySize = 1; p.GetArrayElementAtIndex(0).stringValue = "Valdara"; });
            Set(seed, "placeNotes", p => { p.arraySize = 1; p.GetArrayElementAtIndex(0).stringValue = "La aldea del bosque. Aquí nadie parece recordar a Nara."; });
            return choice;
        }

        // ---------- Cinta, caja de testigos y cama ----------

        static void BuildRibbon(Transform world, ItemDefinition ribbon)
        {
            // Provisional: en el recorrido la cinta es el regalo de Pip (C02.02).
            GameObject pickup = Box("Cinta violeta", world, new Vector3(-6.9f, 0.03f, -1.1f), new Vector3(0.3f, 0.02f, 0.08f), Mat("Cinta violeta", new Color(0.55f, 0.3f, 0.75f), emissive: true), 30f);
            pickup.GetComponent<BoxCollider>().isTrigger = true;
            var component = pickup.AddComponent<Pickup>();
            SetString(component, "persistentId", "sandbox.cinta");
            SetRef(component, "item", ribbon);
        }

        static void BuildWitnessBox(Transform house, ItemDefinition ribbon, string objectiveAfter)
        {
            Material wood = Mat("Puerta", new Color(0.36f, 0.22f, 0.13f));
            Transform box = Group("Caja de testigos", house);
            box.localPosition = new Vector3(-1.5f, 0.04f, 1.0f);
            Box("Cuerpo", box, new Vector3(0f, 0.15f, 0f), new Vector3(0.5f, 0.3f, 0.35f), wood);
            Part(PrimitiveType.Cube, "Tapa", box, new Vector3(0f, 0.31f, 0f), new Vector3(0.52f, 0.03f, 0.37f), Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f)));
            GameObject proof = Part(PrimitiveType.Cube, "Cinta sobre la caja", box, new Vector3(0f, 0.34f, 0f), new Vector3(0.3f, 0.02f, 0.08f), Mat("Cinta violeta", new Color(0.55f, 0.3f, 0.75f), emissive: true), Quaternion.Euler(0f, 25f, 0f));

            var thread = new GameObject("Hilo dorado").AddComponent<LineRenderer>();
            thread.transform.SetParent(box, false);
            thread.useWorldSpace = false;
            thread.positionCount = 2;
            thread.SetPositions(new[] { new Vector3(0f, 0.35f, 0f), new Vector3(0f, 1.1f, 0f) });
            thread.widthMultiplier = 0.025f;
            thread.sharedMaterial = UnlitMat("Hilo dorado", new Color(1f, 0.8f, 0.35f));

            Transform point = Group("Punto de interacción", box);
            point.localPosition = new Vector3(0f, 0.32f, 0f);
            var witness = box.gameObject.AddComponent<WitnessBox>();
            SetString(witness, "persistentId", Id("caja_testigos.cinta"));
            SetRef(witness, "proofItem", ribbon);
            SetRef(witness, "evidence", Evidence("Cinta", "cinta_pip", "Cinta violeta de Pip",
                "Pip la regaló para distinguirlo entre los de la plaza. Su firma quedó registrada en la caja de testigos junto a la campanilla.",
                Provenance.WitnessBox));
            SetString(witness, "where", "Caja de testigos de la cabaña");
            SetString(witness, "objectiveAfter", objectiveAfter);
            SetRef(witness, "proofVisual", proof);
            SetRef(witness, "goldenThread", thread);
            SetRef(witness, "point", point);
        }

        static void BuildBed(Transform house)
        {
            Transform bed = Group("Cama", house);
            bed.localPosition = new Vector3(-1.4f, 0.04f, -0.85f);
            Box("Colchón", bed, new Vector3(0f, 0.12f, 0f), new Vector3(0.6f, 0.25f, 1.0f), Mat("Paño de la cama", new Color(0.45f, 0.55f, 0.7f)));
            Part(PrimitiveType.Cube, "Almohada", bed, new Vector3(0f, 0.27f, -0.35f), new Vector3(0.45f, 0.08f, 0.2f), Mat("Papel", new Color(0.92f, 0.86f, 0.7f)));
            Transform point = Group("Punto de interacción", bed);
            point.localPosition = new Vector3(0f, 0.3f, 0f);
        }

        // ---------- Elección de arraigo ----------

        static void BuildDitch(Transform area)
        {
            // Zanja en z = 4,5 con un único paso corto en x = −13: el atajo. Rodearla por sus
            // extremos es el camino principal, algo más largo pero siempre disponible.
            Transform ditch = Group("Zanja", area);
            Part(PrimitiveType.Cube, "Fondo", ditch, new Vector3(-13.25f, 0.012f, 4.5f), new Vector3(6.5f, 0.02f, 1f), Mat("Tierra oscura", new Color(0.25f, 0.2f, 0.15f)));
            Blocker("Zanja oeste (bloqueo)", ditch, new Vector3(-15.05f, 0.6f, 4.5f), new Vector3(2.9f, 1.2f, 1f));
            Blocker("Zanja este (bloqueo)", ditch, new Vector3(-11.2f, 0.6f, 4.5f), new Vector3(2.4f, 1.2f, 1f));
            Material wood = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            foreach (float z in new[] { 4.15f, 4.5f, 4.85f })
                Part(PrimitiveType.Cube, "Tablón del atajo", ditch, new Vector3(-13f, 0.05f, z), new Vector3(1.1f, 0.04f, 0.25f), wood);
        }

        static void BuildShortcutSite(Transform area, CameraDirector director, AnchorChoiceView view, ItemDefinition support)
        {
            Transform variantRoot = Group("Atajo del puente (variantes)", area);
            Transform clear = Group("Atajo despejado", variantRoot);
            Transform roots = Group("Raíces sobre el atajo", variantRoot);
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            for (int i = 0; i < 4; i++)
                Part(PrimitiveType.Capsule, "Raíz", roots, new Vector3(-13.4f + i * 0.27f, 0.12f, 4.5f), new Vector3(0.12f, 0.6f, 0.12f), white, Quaternion.Euler(90f, 15f * (i - 1.5f), 0f));
            Blocker("Raíces (bloqueo)", roots, new Vector3(-13f, 0.6f, 4.5f), new Vector3(1.2f, 1.2f, 1f));
            roots.gameObject.SetActive(false);
            var variant = variantRoot.gameObject.AddComponent<SectorVariant>();
            SetRef(variant, "present", clear.gameObject);
            SetRef(variant, "affected", roots.gameObject);

            InspectionPoint ficha = BuildFicha(area, director, "Ficha testigo del atajo", new Vector3(-11.9f, 0f, 3.55f),
                "sandbox.ficha_atajo", "ficha del atajo",
                "«Paso de la zanja. Lo cruzan cada día Mora y los vecinos que llevan provisiones al depósito».",
                Evidence("FichaAtajo", "ficha_atajo", "Ficha testigo del atajo",
                    "Placa grabada junto al puente de la zanja: el paso corto que usan Mora y los vecinos cada día.",
                    Provenance.ProtectedAnchor),
                "Junto al atajo del puente");

            BuildSite(area, view, support, ficha, variant, "sandbox.ancla_atajo", "atajo del puente", new Vector3(-14.1f, 0f, 3.55f),
                "conservas el paso corto sobre la zanja.",
                "al amanecer las raíces cubrirán el atajo del puente; habrá que rodear la zanja.",
                "El atajo resistió la noche: el paso corto sigue abierto.",
                "Las raíces blancas cubren el atajo. Rodear la zanja sigue llevando al otro lado.");
        }

        static void BuildDepositSite(Transform area, CameraDirector director, AnchorChoiceView view, ItemDefinition support)
        {
            Material wood = Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f));
            Transform shed = Group("Depósito", area);
            shed.localPosition = new Vector3(-13f, 0f, 7.4f);
            Box("Pared trasera", shed, new Vector3(0f, 0.6f, 0.7f), new Vector3(2f, 1.2f, 0.15f), wood);
            Box("Pared oeste", shed, new Vector3(-1f, 0.6f, 0f), new Vector3(0.15f, 1.2f, 1.4f), wood);
            Box("Pared este", shed, new Vector3(1f, 0.6f, 0f), new Vector3(0.15f, 1.2f, 1.4f), wood);
            SectorVariant variant = BuildDepositContents(shed, "sandbox.lote_deposito");

            InspectionPoint ficha = BuildFicha(area, director, "Ficha testigo del depósito", new Vector3(-14.6f, 0f, 6.6f),
                "sandbox.ficha_deposito", "ficha del depósito",
                "«Depósito de la zanja. Mora guarda aquí provisiones para las expediciones».",
                Evidence("FichaDeposito", "ficha_deposito", "Ficha testigo del depósito",
                    "Placa grabada en el depósito: Mora guarda aquí las provisiones de las expediciones.",
                    Provenance.ProtectedAnchor),
                "Junto al depósito");

            BuildSite(area, view, support, ficha, variant, "sandbox.ancla_deposito", "depósito", new Vector3(-11.4f, 0f, 6.6f),
                "conservas un lote de provisiones para las expediciones.",
                "al amanecer el depósito perderá su lote adicional.",
                "El depósito resistió: el lote de provisiones te espera dentro.",
                "Las raíces han entrado en el depósito y el lote se ha perdido. El camino principal sigue igual.");
        }

        /// <summary>Caja sellada (tarde), lote de provisiones (protegido) o raíces (perdido), en el suelo de <paramref name="shed"/>.</summary>
        static SectorVariant BuildDepositContents(Transform shed, string lotId)
        {
            // Antes del amanecer la caja está sellada: el lote no se puede coger sin haber elegido.
            Transform sealedCrate = Group("Caja sellada", shed);
            Box("Caja", sealedCrate, new Vector3(0f, 0.15f, 0.1f), new Vector3(0.45f, 0.3f, 0.35f), Mat("Caja", new Color(0.6f, 0.44f, 0.27f)));
            Transform lot = Group("Lote de suministros", shed);
            GameObject crate = Box("Lote", lot, new Vector3(0f, 0.15f, 0.1f), new Vector3(0.45f, 0.3f, 0.35f), Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true));
            crate.GetComponent<BoxCollider>().isTrigger = true;
            var pickup = crate.AddComponent<Pickup>();
            SetString(pickup, "persistentId", lotId);
            SetRef(pickup, "item", Item("Provisiones", "provisiones", "provisión", "provisiones"));
            Set(pickup, "amount", p => p.intValue = 2);
            lot.gameObject.SetActive(false);
            Transform overrun = Group("Raíces en el depósito", shed);
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
            for (int i = 0; i < 3; i++)
                Part(PrimitiveType.Capsule, "Raíz", overrun, new Vector3(-0.4f + i * 0.4f, 0.15f, 0.1f), new Vector3(0.12f, 0.45f, 0.12f), white, Quaternion.Euler(90f, 30f * (i - 1), 0f));
            overrun.gameObject.SetActive(false);
            var variant = shed.gameObject.AddComponent<SectorVariant>();
            SetRef(variant, "pending", sealedCrate.gameObject);
            SetRef(variant, "present", lot.gameObject);
            SetRef(variant, "affected", overrun.gameObject);
            return variant;
        }

        static InspectionPoint BuildFicha(Transform area, CameraDirector director, string name, Vector3 position, string id, string label, string body, EvidenceDefinition evidence, string where, float yaw = 0f)
        {
            // La placa mira hacia −Z local, por donde se acerca el gato.
            Transform ficha = Group(name, area);
            ficha.localPosition = position;
            ficha.localRotation = Quaternion.Euler(0f, yaw, 0f);
            GameObject plate = WitnessStone(ficha);
            Transform actor = Group("Punto del gato", ficha);
            actor.localPosition = new Vector3(0f, 0f, -0.65f);

            var inspection = ficha.gameObject.AddComponent<InspectionPoint>();
            SetString(inspection, "persistentId", id);
            SetString(inspection, "label", label);
            SetString(inspection, "title", name);
            SetString(inspection, "body", body);
            SetRef(inspection, "director", director);
            SetRef(inspection, "actorPoint", actor);
            SetRef(inspection, "subject", plate.transform);
            SetRef(inspection, "point", plate.transform);
            SetFloat(inspection, "lean", 0.15f);
            SetRef(inspection, "evidence", evidence);
            SetString(inspection, "evidenceWhere", where);
            return inspection;
        }

        /// <summary>
        /// Losa baja inclinada hacia atrás con la placa en la cara −Z: desde los ojos del gato
        /// (0,60 m, a 0,65 m) se lee casi de frente en vez de rozando una placa vertical.
        /// </summary>
        static GameObject WitnessStone(Transform parent)
        {
            Quaternion tilt = Quaternion.Euler(40f, 0f, 0f);
            Vector3 center = new Vector3(0f, 0.075f, 0f);
            Primitive(PrimitiveType.Cube, "Piedra", parent, center, new Vector3(0.35f, 0.3f, 0.12f), Mat("Piedra", new Color(0.55f, 0.55f, 0.58f)), tilt);
            return Primitive(PrimitiveType.Cube, "Placa", parent, center + tilt * new Vector3(0f, 0.01f, -0.065f), new Vector3(0.25f, 0.18f, 0.01f),
                Mat("Papel", new Color(0.92f, 0.86f, 0.7f)), tilt);
        }

        static void BuildSite(Transform area, AnchorChoiceView view, ItemDefinition support, InspectionPoint ficha, SectorVariant variant,
            string id, string label, Vector3 position, string benefit, string lossIfOther, string dawnProtected, string dawnLost)
        {
            Transform post = Group($"Soporte: {label}", area);
            post.localPosition = position;
            Primitive(PrimitiveType.Cylinder, "Poste", post, new Vector3(0f, 0.45f, 0f), new Vector3(0.12f, 0.45f, 0.12f), Mat("MaderaCalida", new Color(0.55f, 0.36f, 0.22f)));
            Part(PrimitiveType.Sphere, "Piedra del ancla", post, new Vector3(0f, 0.95f, 0f), new Vector3(0.16f, 0.16f, 0.16f), Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true));
            // Conexión cálida (§14.3): el mismo lenguaje que la caja de testigos.
            GameObject glow = Part(PrimitiveType.Cylinder, "Arraigo", post, new Vector3(0f, 0.02f, 0f), new Vector3(0.9f, 0.01f, 0.9f), Mat("Luz miel", new Color(1f, 0.78f, 0.4f), emissive: true));
            glow.SetActive(false);
            Transform point = Group("Punto de interacción", post);
            point.localPosition = new Vector3(0f, 0.7f, 0f);

            var site = post.gameObject.AddComponent<AnchorSite>();
            SetString(site, "persistentId", id);
            SetString(site, "label", label);
            SetString(site, "benefit", benefit);
            SetString(site, "lossIfOther", lossIfOther);
            SetRef(site, "testimony", ficha);
            SetRef(site, "support", support);
            SetRef(site, "protectedVisual", glow);
            SetRef(site, "variant", variant);
            SetRef(site, "view", view);
            SetString(site, "dawnNoteProtected", dawnProtected);
            SetString(site, "dawnNoteLost", dawnLost);
            SetString(site, "objectiveAfter", "Descansa en la cabaña hasta el amanecer.");
            SetRef(site, "point", point);
        }

        static void BuildConnection(Transform area)
        {
            // Raíz que solo se ve con el pulso: une el soporte del atajo con la puerta de la casa.
            var line = new GameObject("Conexión oculta").AddComponent<LineRenderer>();
            line.transform.SetParent(area, false);
            line.useWorldSpace = true;
            var points = new[] { new Vector3(-14.1f, 0.05f, 3.55f), new Vector3(-12f, 0.05f, 2.6f), new Vector3(-8.6f, 0.05f, 0.9f), new Vector3(-6f, 0.05f, 0.3f) };
            line.positionCount = points.Length;
            line.SetPositions(points);
            line.widthMultiplier = 0.07f;
            line.sharedMaterial = UnlitMat("Conexión blanca", new Color(0.95f, 0.95f, 0.9f));
            line.gameObject.AddComponent<ResonantConnection>();
        }

        // ---------- Utilidades ----------

        static EvidenceDefinition Evidence(string asset, string id, string title, string description, Provenance provenance)
        {
            string folder = DataFolder + "/Evidence";
            if (!AssetDatabase.IsValidFolder(folder)) AssetDatabase.CreateFolder(DataFolder, "Evidence");
            string path = $"{folder}/{asset}.asset";
            var evidence = AssetDatabase.LoadAssetAtPath<EvidenceDefinition>(path);
            if (evidence == null)
            {
                evidence = ScriptableObject.CreateInstance<EvidenceDefinition>();
                AssetDatabase.CreateAsset(evidence, path);
            }
            SetString(evidence, "id", id);
            SetString(evidence, "title", title);
            SetString(evidence, "description", description);
            Set(evidence, "provenance", p => p.enumValueIndex = (int)provenance);
            return evidence;
        }

        static Material UnlitMat(string name, Color color)
        {
            string path = $"{MaterialFolder}/{name}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                AssetDatabase.CreateAsset(material, path);
            }
            material.SetColor("_BaseColor", color);
            EditorUtility.SetDirty(material);
            return material;
        }
    }
}
