using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// C03.01, seguir una conexión: las placas y marcas de mantenimiento que van de la explanada de Pip al molino, y el
    /// encuentro del patio, donde la campanilla hace falta de verdad (revela la raíz que sujeta a la Corteza y la aturde).
    /// El resto del molino está en SandboxBuilder.Molino.cs y SandboxBuilder.MolinoInterior.cs.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string PatioSafeFlag = "molino_patio_seguro";
        static string PatioEncounterId => Id("molino.encuentro_patio");

        /// <summary>Volumen del encuentro del patio (marco del molino): de la puerta al nudo, con las dos llegadas dentro.</summary>
        static readonly Vector3 PatioArenaCenter = new Vector3(-0.8f, 0f, -4.6f);
        static readonly Vector3 PatioArenaSize = new Vector3(8.4f, 1.2f, 8f);
        /// <summary>El nudo del que sale el tirante: donde nace la conexión que entra bajo la puerta.</summary>
        static readonly Vector3 PatioKnot = new Vector3(-3f, 0f, -8f);
        static readonly Vector3 PatioCorteza = new Vector3(-1.9f, 0f, -6.5f);
        /// <summary>Reintento: en el camino de la ribera, fuera del volumen y de su margen de salida.</summary>
        static readonly Vector3 PatioRetry = new Vector3(-9.2f, 0f, 53.9f);

        static Material MillPaint => Mat("Pintura de mantenimiento", new Color(0.88f, 0.7f, 0.36f));
        static Material MillBrass => Mat("Latón del molino", new Color(0.76f, 0.58f, 0.3f));
        static Material MillInk => Mat("Tinta del molino", new Color(0.2f, 0.15f, 0.12f));

        // ---------- Placas y marcas ----------

        static void BuildMillTrail(Transform world)
        {
            Transform trail = Group("Marcas del molino", world);
            EvidenceDefinition plates = Evidence("PlacasMolino", "placas_molino", "Placas de mantenimiento del molino",
                "Los soportes del este, del depósito y de la pasarela llevan una placa con el signo de la rueda: el molino alimentaba varias anclas. La del este está cortada.",
                Provenance.ProtectedAnchor);
            // Junto a cada soporte, a un paso del camino. El del este es el que falló la primera noche (C02.05).
            MaintenancePost(trail, "este", new Vector3(24f, 0f, 3.6f), 18f, plates,
                "«Molino de Valdara. Ramal del este». Debajo, el signo de la rueda. El soporte está cortado.",
                "Soporte del este", "Tiene una placa del molino: era su ramal. Está cortado, como toda la raíz del este.", broken: true);
            MaintenancePost(trail, "depósito", new Vector3(23.1f, 0f, 40.2f), 336f, plates,
                "«Molino de Valdara. Ramal del depósito». El mismo signo de la rueda.",
                "Soporte del depósito", "Otra placa del molino: también alimentaba esta ancla.");
            MaintenancePost(trail, "pasarela", new Vector3(-16.2f, 0f, 37.9f), 66f, plates,
                "«Molino de Valdara. Ramal de la pasarela». El signo de la rueda, gastado.",
                "Soporte de la pasarela", "Otra placa del molino: también alimentaba esta ancla.");

            // Marcas pintadas sobre losas a ras del camino: de la cancela de Pip, por las dos rutas. Cada una señala la siguiente.
            foreach (Vector3[] route in new[]
            {
                new[]
                {
                    new Vector3(22.6f, 0f, -3.4f), new Vector3(14f, 0f, -2.2f), new Vector3(8.4f, 0f, 3.2f), new Vector3(10f, 0f, 11f),
                    new Vector3(16.8f, 0f, 22f), new Vector3(24.2f, 0f, 30f), new Vector3(24.8f, 0f, 37.4f), new Vector3(14.4f, 0f, 45.6f),
                    new Vector3(6f, 0f, 52.4f), new Vector3(-4f, 0f, 54.2f), new Vector3(-13f, 0f, 52.7f),
                },
                new[] { new Vector3(-6.3f, 0f, 6.6f), new Vector3(-9.6f, 0f, 12f), new Vector3(-14.4f, 0f, 22.4f), new Vector3(-17f, 0f, 31.6f), new Vector3(-17.9f, 0f, 36.2f) },
            })
                for (int i = 0; i < route.Length; i++)
                    MaintenanceMark(trail, route[i], i + 1 < route.Length ? route[i + 1] - route[i] : route[i] - route[i - 1]);
        }

        /// <summary>Poste de piedra con la placa de latón inclinada hacia quien la lee (su −Z) y el signo de la rueda.</summary>
        static void MaintenancePost(Transform parent, string branch, Vector3 position, float yaw, EvidenceDefinition evidence,
            string observation, string placeName, string note, bool broken = false)
        {
            Transform post = Group($"Placa del ramal: {branch}", parent);
            post.SetLocalPositionAndRotation(OnGround(position), Quaternion.Euler(0f, yaw, 0f));
            Material stone = Mat("Piedra", new Color(0.55f, 0.55f, 0.58f));
            Primitive(PrimitiveType.Cylinder, "Poste", post, new Vector3(0f, 0.22f, 0f), new Vector3(0.24f, 0.22f, 0.24f), stone);
            if (broken)
            {
                // El soporte del este: la piedra del ancla caída al lado y las raíces blancas cortadas.
                Part(PrimitiveType.Sphere, "Piedra del ancla caída", post, new Vector3(0.42f, 0.07f, 0.2f), new Vector3(0.16f, 0.14f, 0.16f), stone);
                Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);
                for (int i = 0; i < 3; i++)
                    Part(PrimitiveType.Capsule, "Raíz cortada", post, new Vector3(-0.24f + i * 0.24f, 0.05f, 0.34f), new Vector3(0.07f, 0.16f, 0.07f), white,
                        Quaternion.Euler(82f, -35f + i * 40f, 0f));
            }
            Quaternion tilt = Quaternion.Euler(38f, 0f, 0f);
            var plateAt = new Vector3(0f, 0.47f, -0.06f);
            Part(PrimitiveType.Cube, "Placa", post, plateAt, new Vector3(0.3f, 0.22f, 0.025f), MillBrass, tilt);
            Transform sign = Group("Signo", post);
            sign.SetLocalPositionAndRotation(plateAt + tilt * new Vector3(0f, 0.015f, -0.016f), tilt);
            SymbolGlyph(sign, "rueda", 0.13f, MillInk);
            Transform point = Group("Punto de interacción", post);
            point.localPosition = new Vector3(0f, 0.5f, -0.2f);

            var plate = post.gameObject.AddComponent<MaintenancePlate>();
            SetString(plate, "persistentId", Id($"molino.placa_{branch}"));
            SetString(plate, "observation", observation);
            SetString(plate, "placeName", placeName);
            SetString(plate, "note", note);
            SetString(plate, "group", Id("molino.placas"));
            SetRef(plate, "evidence", evidence);
            SetString(plate, "evidenceWhere", "Camino del molino");
            SetRef(plate, "point", point);
        }

        /// <summary>Losa pintada con el signo de la rueda y una flecha, pegada al suelo aunque haga pendiente. Sin colisión.</summary>
        static void MaintenanceMark(Transform parent, Vector3 position, Vector3 toward)
        {
            toward.y = 0f;
            const float d = 0.4f;
            var normal = new Vector3(GroundHeight(position + Vector3.left * d) - GroundHeight(position + Vector3.right * d), 2f * d,
                GroundHeight(position + Vector3.back * d) - GroundHeight(position + Vector3.forward * d)).normalized;
            Transform mark = Group("Marca de mantenimiento", parent);
            mark.SetLocalPositionAndRotation(OnGround(position), Quaternion.FromToRotation(Vector3.up, normal) * Quaternion.LookRotation(toward));
            Part(PrimitiveType.Cylinder, "Losa", mark, new Vector3(0f, 0.016f, 0f), new Vector3(0.74f, 0.016f, 0.74f), Mat("Piedra", new Color(0.55f, 0.55f, 0.58f)));
            Material paint = MillPaint;
            Transform sign = Group("Signo", mark);
            sign.SetLocalPositionAndRotation(new Vector3(0f, 0.037f, -0.1f), Quaternion.Euler(90f, 0f, 0f));
            SymbolGlyph(sign, "rueda", 0.36f, paint);
            Part(PrimitiveType.Cube, "Flecha", mark, new Vector3(0f, 0.034f, 0.2f), new Vector3(0.05f, 0.008f, 0.12f), paint);
            foreach (float side in new[] { -1f, 1f })
                Part(PrimitiveType.Cube, "Punta de la flecha", mark, new Vector3(side * 0.045f, 0.034f, 0.265f), new Vector3(0.05f, 0.008f, 0.14f), paint,
                    Quaternion.Euler(0f, -side * 45f, 0f));
        }

        // ---------- Encuentro del patio ----------

        /// <summary>
        /// La Corteza del patio sale de la raíz que entra bajo la puerta y está sujeta a ella (CortezaTether): sin la
        /// campanilla los golpes rebotan. Al ganarla, la raíz suelta la puerta del molino y queda un fragmento de soporte.
        /// </summary>
        static void BuildPatioEncounter(Transform mill, GameObject cat, CameraDirector director)
        {
            Transform patio = mill.Find("Patio");
            Transform arena = Group("Encuentro del patio", patio);
            Material white = Mat("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), emissive: true);

            // El nudo: un tocón de raíz medio enterrado, con su propia salud (dos zarpazos, solo a la vista).
            Transform knot = Group("Nudo de la raíz", arena);
            knot.localPosition = PatioKnot;
            Transform knotVisual = Group("Dibujo", knot);
            Part(PrimitiveType.Sphere, "Tocón", knotVisual, new Vector3(0f, 0.06f, 0f), new Vector3(0.46f, 0.34f, 0.46f), Mat("Corteza árbol", new Color(0.35f, 0.25f, 0.18f)));
            for (int i = 0; i < 5; i++)
                Part(PrimitiveType.Capsule, "Raíz", knotVisual, Quaternion.Euler(0f, i * 72f, 0f) * new Vector3(0f, 0.06f, 0.26f), new Vector3(0.09f, 0.2f, 0.09f), white,
                    Quaternion.Euler(0f, i * 72f, 0f) * Quaternion.Euler(72f, 0f, 0f));
            GameObject glow = Part(PrimitiveType.Sphere, "Nudo a la vista", knot, new Vector3(0f, 0.2f, 0f), new Vector3(0.3f, 0.26f, 0.3f), Mat("Pulso", new Color(1f, 0.95f, 0.8f), emissive: true));
            var block = knot.gameObject.AddComponent<CapsuleCollider>();
            block.center = new Vector3(0f, 0.22f, 0f);
            block.radius = 0.22f;
            block.height = 0.5f;
            var knotHealth = knot.gameObject.AddComponent<Health>();
            SetInt(knotHealth, "maxHits", 2);
            SetFloat(knotHealth, "hitProtection", 0.15f);
            knot.gameObject.AddComponent<HitFlash>();

            Corteza corteza = BuildCorteza(arena, director, PatioCorteza, 0f, Id("molino.fragmento"));
            corteza.name = "Corteza del patio";
            Set(corteza, "emerges", p => p.boolValue = true);
            // «El pulso la aturde» (C03.01): el doble que a las demás, para llegar al nudo.
            SetFloat(corteza, "stunSeconds", 1.6f);

            var line = new GameObject("Tirante").AddComponent<LineRenderer>();
            line.transform.SetParent(arena, false);
            line.useWorldSpace = true;
            line.widthMultiplier = 0.08f;
            line.numCornerVertices = 2;
            line.sharedMaterial = UnlitMat("Conexión blanca", new Color(0.95f, 0.95f, 0.9f));

            var tether = arena.gameObject.AddComponent<CortezaTether>();
            SetRef(tether, "corteza", corteza);
            SetRef(tether, "knot", knotHealth);
            SetRef(tether, "knotVisual", knotVisual);
            SetRef(tether, "knotGlow", glow);
            SetRef(tether, "tether", line);
            SetRef(tether, "connection", patio.Find("Conexión bajo la puerta").GetComponent<ResonantConnection>());
            SetString(tether, "deflectId", Id("molino.rebote"));
            SetString(tether, "deflectMessage", "El golpe rebota: una raíz la sostiene");
            SetString(tether, "cutId", Id("molino.sujecion"));

            // El volumen del encuentro, con el marco del molino.
            Transform encounter = Group("Encuentro: patio", arena);
            encounter.localPosition = PatioArenaCenter;
            var volume = encounter.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.center = new Vector3(0f, 0.6f, 0f);
            volume.size = PatioArenaSize;
            var controller = encounter.gameObject.AddComponent<EncounterController>();
            SetString(controller, "persistentId", PatioEncounterId);
            // Brumo marca el molino al amanecer: antes, el patio está en calma.
            SetString(controller, "requiredFlag", "brumo_mapa");
            SetRefs(controller, "enemies", corteza);
            SetRef(controller, "director", director);
            SetRef(controller, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(controller, "player", cat.GetComponent<CatMotor>());
            SetRef(controller, "playerHealth", cat.GetComponent<Health>());
            SetRef(controller, "playerCombat", cat.GetComponent<CatCombat>());
            SetRef(tether, "drop", corteza.transform.Find("Fragmento de soporte"));
            SetRef(tether, "dropArea", volume);
            SetRef(controller, "checkpoint", Point(arena, "Punto de control: patio", OnGround(PatioRetry), 232f));

            var outcome = Group("Resultado del encuentro", arena).gameObject.AddComponent<EncounterOutcome>();
            SetRef(outcome, "encounter", controller);
            SetString(outcome, "setFlag", PatioSafeFlag);
            SetString(outcome, "message", "La raíz del umbral se afloja: la puerta del molino ya cede");
            SetString(outcome, "skipIfReached", Id("molino.palanca"));

            // La ayuda aparece cuando el jugador ya ha visto rebotar un golpe, y se retira al cortar el nudo.
            Transform hint = Hint(arena, "Ayuda: la raíz que la sostiene", TutorialHint.Action.Resonate, "Haz sonar la campanilla para ver qué la sostiene",
                PatioArenaCenter + new Vector3(0f, 0.6f, 0f), PatioArenaSize);
            Gate(arena, hint.gameObject, shownFrom: Id("molino.rebote"), hiddenFrom: Id("molino.sujecion"));
        }
    }
}
