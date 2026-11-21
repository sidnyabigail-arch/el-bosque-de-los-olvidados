using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Kit de Valdara (H8): las piezas 3D de Art/scripts/valdara_kit.py (casas de entramado, molino,
    /// pozo, faroles, árboles, vallas, rocas, flores) en un solo FBX. Cada pieza se copia como malla con
    /// los materiales del juego (Dibujo + textura de 32×32 de PixelArt). Las colisiones siguen siendo las
    /// cajas simples del bloqueo, ahora invisibles (Solid): el recorrido y las pruebas no cambian.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string KitPath = Root + "/Art/Models/Valdara_Kit.fbx";

        // Clave del material en Blender → material del juego. Los nombres compartidos con el bloqueo
        // llevan su mismo color.
        static readonly Dictionary<string, (string name, Color color, bool emissive)> KitMaterials = new Dictionary<string, (string, Color, bool)>
        {
            ["Enlucido"] = ("Enlucido", new Color(0.86f, 0.79f, 0.64f), false),
            ["Viga"] = ("Viga", new Color(0.3f, 0.2f, 0.13f), false),
            ["Zocalo"] = ("Zócalo", new Color(0.55f, 0.53f, 0.5f), false),
            ["Tejado"] = ("Tejado", new Color(0.42f, 0.2f, 0.18f), false),
            ["TejadoPip"] = ("Tejado de Pip", new Color(0.3f, 0.35f, 0.42f), false),
            ["MaderaPip"] = ("Madera de Pip", new Color(0.62f, 0.45f, 0.3f), false),
            // Ventanas con luz cálida dentro, como en la referencia.
            ["Ventana"] = ("Ventana", new Color(0.98f, 0.72f, 0.34f), true),
            ["Piedra"] = ("Piedra", new Color(0.55f, 0.55f, 0.58f), false),
            ["PiedraBlanca"] = ("PiedraBlanca", new Color(0.86f, 0.85f, 0.8f), false),
            ["PiedraMolino"] = ("Piedra del molino", new Color(0.62f, 0.58f, 0.5f), false),
            ["MaderaCalida"] = ("MaderaCalida", new Color(0.55f, 0.36f, 0.22f), false),
            ["Puerta"] = ("Puerta", new Color(0.36f, 0.22f, 0.13f), false),
            ["Hierro"] = ("Hierro", new Color(0.3f, 0.3f, 0.33f), false),
            ["LuzMiel"] = ("Luz miel", new Color(1f, 0.78f, 0.4f), true),
            ["Corteza"] = ("Corteza árbol", new Color(0.35f, 0.25f, 0.18f), false),
            ["Copa"] = ("Copa", new Color(0.31f, 0.46f, 0.22f), false),
            ["CopaClara"] = ("Copa clara", new Color(0.5f, 0.58f, 0.24f), false),
            ["Seto"] = ("Seto", new Color(0.22f, 0.36f, 0.2f), false),
            ["Roca"] = ("Roca", new Color(0.52f, 0.51f, 0.48f), false),
            ["FlorVioleta"] = ("Flor violeta", new Color(0.62f, 0.38f, 0.84f), false),
            ["FlorBlanca"] = ("Flor blanca", new Color(0.93f, 0.91f, 0.86f), false),
            ["Mata"] = ("Mata", new Color(0.38f, 0.52f, 0.27f), false),
            ["Valla"] = ("Valla", new Color(0.5f, 0.37f, 0.24f), false),
            ["Agua"] = ("Agua", new Color(0.24f, 0.45f, 0.6f), false),
            ["Barro"] = ("Barro", new Color(0.68f, 0.36f, 0.22f), false),
            ["Cuerda"] = ("Cuerda", new Color(0.62f, 0.52f, 0.36f), false),
            ["TierraOscura"] = ("Tierra oscura", new Color(0.25f, 0.2f, 0.15f), false),
            // Aldea (kit v2).
            ["Estandarte"] = ("Estandarte", new Color(0.47f, 0.14f, 0.2f), false),
            ["Bronce"] = ("Bronce", new Color(0.75f, 0.58f, 0.28f), false),
            ["Cobre"] = ("Cobre", new Color(0.72f, 0.43f, 0.27f), false),
            ["Musgo"] = ("Musgo", new Color(0.38f, 0.48f, 0.22f), false),
            ["Calabaza"] = ("Calabaza", new Color(0.88f, 0.5f, 0.16f), false),
            ["FlorRosa"] = ("Flor rosa", new Color(0.93f, 0.62f, 0.72f), false),
            ["FlorAmarilla"] = ("Flor amarilla", new Color(0.95f, 0.8f, 0.32f), false),
            ["ToldoVioleta"] = ("Toldo violeta", new Color(0.55f, 0.38f, 0.7f), false),
            ["Lona"] = ("Lona", new Color(0.9f, 0.84f, 0.68f), false),
            ["PinturaVerde"] = ("Pintura verde", new Color(0.33f, 0.44f, 0.33f), false),
            ["Nenufar"] = ("Nenúfar", new Color(0.33f, 0.52f, 0.3f), false),
            ["Junco"] = ("Junco", new Color(0.5f, 0.52f, 0.27f), false),
            ["Caja"] = ("Caja", new Color(0.6f, 0.44f, 0.27f), false),
            ["MaderaNueva"] = ("Madera nueva", new Color(0.72f, 0.52f, 0.32f), false),
            ["RaizBlanca"] = ("Raíz blanca", new Color(0.92f, 0.92f, 0.88f), true),
            // Rediseño v4 (kit v3).
            ["Losas"] = ("Losas", new Color(0.62f, 0.6f, 0.55f), false),
            ["Papel"] = ("Papel", new Color(0.92f, 0.86f, 0.7f), false),
            ["CortezaBlanca"] = ("Corteza blanca", new Color(0.88f, 0.87f, 0.9f), false),
            ["CopaBlanca"] = ("Copa blanca", new Color(0.95f, 0.94f, 0.97f), false),
            // Árboles de la referencia (kit v6): tronco y ramas, con viento.
            ["CortezaArbol"] = ("Corteza de árbol", new Color(0.42f, 0.28f, 0.17f), false),
        };

        static readonly string[] TreeVariants = { "Arbol_A", "Arbol_B", "Arbol_C" };

        // Un material por clave en cada sesión del editor (Mat regenera la textura y la compara).
        static readonly Dictionary<string, Material> kitMaterialCache = new Dictionary<string, Material>();

        /// <summary>Copia una pieza del kit (solo dibujo, sin colisión) bajo <paramref name="parent"/>.</summary>
        static GameObject Kit(string piece, Transform parent, Vector3 position, float yaw = 0f, float scale = 1f, bool shadows = true)
        {
            var kit = AssetDatabase.LoadAssetAtPath<GameObject>(KitPath);
            Transform source = kit.transform.Find(piece);
            var go = new GameObject(piece);
            go.transform.SetParent(parent, false);
            go.transform.SetLocalPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = Vector3.one * scale;
            go.AddComponent<MeshFilter>().sharedMesh = source.GetComponent<MeshFilter>().sharedMesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = source.GetComponent<MeshRenderer>().sharedMaterials.Select(KitMat).ToArray();
            if (!shadows) renderer.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }

        static Material KitMat(Material source)
        {
            if (kitMaterialCache.TryGetValue(source.name, out Material cached) && cached != null) return cached;
            Material material = KitMaterials.TryGetValue(source.name, out var m)
                ? Mat(m.name, m.color, m.emissive)
                : Mat(source.name, source.GetColor("_BaseColor"));
            kitMaterialCache[source.name] = material;
            return material;
        }

        /// <summary>Deja solo la colisión de una pieza del bloqueo: el dibujo lo pone el kit.</summary>
        static GameObject Solid(GameObject go)
        {
            Object.DestroyImmediate(go.GetComponent<MeshRenderer>());
            Object.DestroyImmediate(go.GetComponent<MeshFilter>());
            return go;
        }

        /// <summary>
        /// Colisiones finas que siguen las dos aguas de un tejado. No las alcanza nadie: sirven para que
        /// la ocultación de ISO (OcclusionFader) encuentre el tejado alto cuando tapa al gato.
        /// </summary>
        static void GableColliders(Transform parent, Vector3 ridgeCenter, float length, float half, float rise, bool alongX)
        {
            float slope = Mathf.Atan2(rise, half) * Mathf.Rad2Deg;
            float span = Mathf.Sqrt(half * half + rise * rise);
            foreach (int s in new[] { -1, 1 })
            {
                var go = new GameObject("Tejado (ocultación)");
                go.transform.SetParent(parent, false);
                Vector3 across = alongX ? Vector3.forward : Vector3.right;
                go.transform.localPosition = ridgeCenter + across * (s * half / 2f) + Vector3.down * (rise / 2f);
                go.transform.localRotation = alongX ? Quaternion.Euler(s * slope, 0f, 0f) : Quaternion.Euler(0f, 0f, -s * slope);
                go.AddComponent<BoxCollider>().size = alongX ? new Vector3(length, 0.15f, span) : new Vector3(span, 0.15f, length);
            }
        }

        /// <summary>Árbol del kit con la colisión de siempre: tronco y, si se pide, copa.</summary>
        static void PlaceTree(Transform parent, Vector3 position, float size, bool crownCollider = false)
        {
            Transform tree = Group("Árbol", parent);
            tree.localPosition = position;
            placedTrees.Add(position);
            tree.gameObject.AddComponent<IsoOccluder>();
            Solid(Primitive(PrimitiveType.Cylinder, "Tronco", tree, new Vector3(0f, 1.25f * size, 0f), new Vector3(0.45f * size, 1.25f * size, 0.45f * size), null));
            if (crownCollider)
                Solid(Primitive(PrimitiveType.Sphere, "Copa", tree, new Vector3(0f, 3.4f * size, 0f), new Vector3(2.6f * size, 2.2f * size, 2.6f * size), null));
            int hash = Mathf.Abs(Mathf.RoundToInt(position.x * 7f + position.z * 13f));
            Kit(TreeVariants[hash % TreeVariants.Length], tree, Vector3.zero, (position.x * 37f + position.z * 53f) % 360f, size);
        }

        // ---------- Decorado de Valdara ----------

        /// <summary>
        /// Matas, flores, matorrales y rocas sueltas, sin colisión (salvo las rocas grandes) y fuera de
        /// caminos, agua, plaza, casas y colisiones. Semilla fija: la aldea sale igual en cada construcción.
        /// </summary>
        static void BuildDecor(Transform world)
        {
            Transform decor = Group("Decorado", world);
            Physics.SyncTransforms();
            var strips = world.GetComponentsInChildren<Transform>()
                .Where(t => t.name == "Camino" || t.name == "Losas del patio" || t.name == "Piedra")
                .ToArray();
            // Plaza, casas, patios, huertos, puentes, el molino con su patio y la biblioteca.
            Vector3 millInside = MillDoor + Quaternion.Euler(0f, MillYaw, 0f) * new Vector3(0f, 0f, 7f);
            var areas = new[]
            {
                (Vector3.zero, 10.6f), (CabinCenter, 4f), (CabinGarden, 4.4f), (PipSectorCenter + new Vector3(1.6f, 0f, 0f), 6.2f),
                (DepositCenter, 3.4f), (Footbridge, 4.4f), (BridgeB, 4f), (BridgeD, 4.6f), (BridgeA, 3.6f), (EntranceArch, 3.2f),
                (millInside, 8.6f), (MillDoor + new Vector3(-6f, 0f, 2f), 6.8f), (LibraryCenter, 7f), (HallCenter + new Vector3(0f, 0f, -1.2f), 6.8f),
                (CarpentryCenter, 5.4f), (TinkererCenter, 4.6f), (NaraHouse, 3.6f), (NorthEastHouse, 3.6f), (MillRoadHouse, 3f),
                (RefugePlot, 3.6f), (SealedArch, 3.4f), (new Vector3(-19.8f, 0f, 55.6f), 2.8f), (ReadingCircle, 4f), (new Vector3(-38f, 0f, 32.5f), 3f),
            };

            bool Free(Vector3 p, float margin, bool solids = true, bool banks = false)
            {
                // Nada en los taludes ni en el agua; las rocas de la orilla sí se asoman al borde.
                if (!banks && ChannelClearance(p) < margin + 0.35f) return false;
                foreach (var (center, radius) in areas)
                    if ((p - center).sqrMagnitude < (radius + margin) * (radius + margin)) return false;
                // Nada que estorbe en el tramo de entrada (ahí queda el gato tras la bienvenida); las matas y flores sí.
                if (margin >= 1f && (p - ClearingCenter).sqrMagnitude < 8f * 8f) return false;
                foreach (Transform strip in strips)
                {
                    Vector3 local = Quaternion.Inverse(strip.rotation) * (p - strip.position);
                    Vector3 size = strip.lossyScale;
                    if (Mathf.Abs(local.x) < size.x / 2f + margin && Mathf.Abs(local.z) < size.z / 2f + margin) return false;
                }
                // Solo dentro de la zona de juego y en el llano: la loma tiene su propio sotobosque.
                if (!InsidePlayArea(p) || BaseHeight(p) > 0.01f) return false;
                // El sendero de llegada tiene su propia vegetación (BuildSenderoForest).
                if (InSenderoZone(p)) return false;
                if (!solids) return true;
                float r = 0.45f + margin;
                return !Physics.CheckCapsule(p + Vector3.up * (r + 0.05f), p + Vector3.up * (r + 1.5f), r, ~0, QueryTriggerInteraction.Ignore);
            }

            var random = new System.Random(23);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            Vector3 RandomPoint() => new Vector3(Range(-47f, 43f), 0f, Range(-97f, 59f));

            void Scatter(string group, int count, float margin, System.Func<Transform, Vector3, GameObject> place)
            {
                Transform parent = Group(group, decor);
                for (int placed = 0, tries = 0; placed < count && tries < count * 20; tries++)
                {
                    Vector3 p = RandomPoint();
                    if (!Free(p, margin)) continue;
                    place(parent, p);
                    placed++;
                }
            }

            Scatter("Matas", 1400, 0.1f, (parent, p) => Kit("Mata", parent, p, Range(0f, 360f), Range(0.8f, 1.3f), shadows: false));
            // Las flores van en corros, como en los conceptos.
            Scatter("Flores", 620, 0.2f, (parent, p) =>
            {
                string piece = random.NextDouble() < 0.65 ? "Flores_Violetas" : "Flores_Blancas";
                for (int i = 0, n = random.Next(2, 5); i < n; i++)
                {
                    Vector3 q = p + new Vector3(Range(-0.9f, 0.9f), 0f, Range(-0.9f, 0.9f));
                    if (i == 0 || Free(q, 0f)) Kit(piece, parent, q, Range(0f, 360f), Range(0.85f, 1.2f), shadows: false);
                }
                return null;
            });
            Scatter("Matorrales", 240, 1.2f, (parent, p) => Kit("Arbusto", parent, p, Range(0f, 360f), Range(0.8f, 1.4f)));
            Scatter("Rocas", 40, 1.2f, (parent, p) => Kit("Roca_B", parent, p, Range(0f, 360f), Range(0.8f, 1.3f)));
            Scatter("Setas", 45, 0.5f, (parent, p) => Kit("Setas", parent, p, Range(0f, 360f), Range(0.8f, 1.3f), shadows: false));
            Scatter("Rocas grandes", 14, 3f, (parent, p) =>
            {
                GameObject rock = Kit("Roca_A", parent, p, Range(0f, 360f), Range(0.9f, 1.4f));
                var capsule = rock.AddComponent<CapsuleCollider>();
                capsule.center = new Vector3(0.1f, 0.4f, 0f);
                capsule.radius = 0.62f;
                capsule.height = 1.4f;
                return rock;
            });

            // Rocas en las orillas del río.
            Transform banks = Group("Rocas de la orilla", decor);
            for (int i = 1; i < River.Length; i++)
            {
                Vector3 a = River[i - 1], b = River[i];
                Vector3 side = Vector3.Cross(Vector3.up, (b - a).normalized);
                for (float t = Range(0f, 1f); t < Vector3.Distance(a, b); t += Range(0.9f, 1.9f))
                {
                    Vector3 p = Vector3.Lerp(a, b, t / Vector3.Distance(a, b)) + side * (random.NextDouble() < 0.5 ? -1f : 1f) * Range(1.75f, 2.2f);
                    // Las orillas tienen bloqueos invisibles: aquí solo se evitan los caminos y los puentes. Cantos de
                    // varios tamaños y matas entre ellos, como la orilla de la referencia.
                    if (!Free(p, 0.6f, solids: false, banks: true)) continue;
                    bool big = random.NextDouble() < 0.3;
                    Kit(big ? "Roca_A" : "Roca_B", banks, p, Range(0f, 360f), big ? Range(0.55f, 0.85f) : Range(0.9f, 1.6f));
                    if (random.NextDouble() < 0.5) Kit("Mata", banks, p + side * Range(0.3f, 0.6f) * (random.NextDouble() < 0.5 ? -1f : 1f), Range(0f, 360f), Range(1f, 1.4f), shadows: false);
                }
            }
        }

        static void Fence(Transform parent, Vector3 position, float yaw)
        {
            GameObject fence = Kit("Valla", parent, position, yaw);
            var box = fence.AddComponent<BoxCollider>();
            box.center = new Vector3(0f, 0.4f, -0.04f);
            box.size = new Vector3(2.1f, 0.8f, 0.16f);
        }
    }
}
