using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>Loader de piezas del Pantano, separado del kit del Jardín para poder regenerar C06 sin tocar C05.</summary>
    public static partial class SandboxBuilder
    {
        const string PantanoModelFolder = Root + "/Art/Models/Pantano";
        const string PantanoMaterialFolder = Root + "/Materials/Pantano";
        const string PantanoTextureFolder = Root + "/Art/Textures/Pantano";

        enum PantanoWind { None, Tree, Plant }

        sealed class PantanoMaterial
        {
            public string Name;
            public Color Color;
            public float Emission;
            public bool TwoSided;
            public PantanoWind Wind;
            public string Tile;
            public float Meters = 2f;
            public bool ObjectSpace = true;
            public bool Shuffle;
            public Color Shade = new Color(0.42f, 0.36f, 0.38f);
        }

        static PantanoMaterial PT(string name, Color color, string tile = null, float meters = 2f, bool objectSpace = true) =>
            new PantanoMaterial { Name = name, Color = color, Tile = tile, Meters = meters, ObjectSpace = objectSpace };
        static PantanoMaterial PGlow(string name, Color color, float emission = 1f) =>
            new PantanoMaterial { Name = name, Color = color, Emission = emission };
        static PantanoMaterial PLeaf(string name, Color color, string tile, PantanoWind wind) =>
            new PantanoMaterial { Name = name, Color = color, Tile = tile, TwoSided = true, Wind = wind, Shade = new Color(0.23f, 0.27f, 0.35f) };

        static readonly Dictionary<string, PantanoMaterial> PantanoMaterials = new Dictionary<string, PantanoMaterial>
        {
            ["MaderaPantano"] = PT("Madera húmeda", new Color(0.42f, 0.24f, 0.16f), "Madera"),
            ["MaderaHumeda"] = PT("Madera oscura", new Color(0.28f, 0.16f, 0.13f), "Madera"),
            ["MaderaClara"] = PT("Madera clara", new Color(0.58f, 0.34f, 0.19f), "MaderaClara"),
            ["CuerdaPantano"] = PT("Cuerda", new Color(0.40f, 0.29f, 0.20f)),
            ["MetalPantano"] = PT("Metal gris", new Color(0.22f, 0.27f, 0.30f)),
            ["MetalOxido"] = PT("Metal oxidado", new Color(0.45f, 0.25f, 0.16f)),
            ["PiedraPantano"] = PT("Piedra azul", new Color(0.36f, 0.40f, 0.48f), "Piedra"),
            ["PiedraMusgo"] = PT("Piedra con musgo", new Color(0.38f, 0.47f, 0.39f), "Musgo"),
            ["PiedraMusgo"] = PT("Piedra con musgo", new Color(0.38f, 0.47f, 0.39f), "Musgo"),
            ["MusgoPantano"] = PT("Musgo", new Color(0.35f, 0.46f, 0.28f), "Musgo"),
            ["RaizVoz"] = PT("Raíz blanca", new Color(0.74f, 0.71f, 0.65f), "Raiz"),
            ["CortezaPantano"] = PLeaf("Corteza oscura", new Color(0.25f, 0.16f, 0.15f), "Corteza", PantanoWind.Tree),
            ["HojaVioleta"] = PLeaf("Hojas violetas", new Color(0.42f, 0.34f, 0.56f), null, PantanoWind.Tree),
            ["HojaVioletaLuz"] = PLeaf("Hojas violetas claras", new Color(0.64f, 0.52f, 0.78f), null, PantanoWind.Tree),
            ["FollajeVioletaSombra"] = PLeaf("Follaje violeta sombra", new Color(0.24f, 0.18f, 0.32f), null, PantanoWind.Tree),
            ["BarbaMusgo"] = PLeaf("Barba de musgo", new Color(0.52f, 0.48f, 0.34f), null, PantanoWind.Plant),
            ["HojaAzul"] = PLeaf("Hojas azules", new Color(0.29f, 0.42f, 0.49f), null, PantanoWind.Tree),
            ["JuncoPantano"] = PLeaf("Juncos", new Color(0.34f, 0.50f, 0.50f), "Juncos", PantanoWind.Plant),
            ["CabezaJunco"] = PT("Cabezas de junco", new Color(0.48f, 0.27f, 0.16f), "Madera"),
            ["NenufarPantano"] = PLeaf("Nenúfar", new Color(0.32f, 0.53f, 0.42f), null, PantanoWind.Plant),
            ["LotoPantano"] = PLeaf("Loto", new Color(0.78f, 0.52f, 0.76f), null, PantanoWind.Plant),
            ["LotoClaro"] = PLeaf("Loto claro", new Color(0.95f, 0.78f, 0.82f), null, PantanoWind.Plant),
            ["LotoCentro"] = PGlow("Centro de loto", new Color(0.95f, 0.70f, 0.22f), 0.20f),
            ["CajaPantano"] = PT("Cajas", new Color(0.46f, 0.28f, 0.17f), "Madera"),
            ["PinturaRoja"] = PT("Tela granate", new Color(0.48f, 0.18f, 0.20f)),
            ["FangoPantano"] = PT("Fango", new Color(0.16f, 0.24f, 0.24f), "Fango"),
            ["TierraIsla"] = PT("Tierra de isla", new Color(0.32f, 0.29f, 0.22f), "TierraIsla", 4f, false),
            ["MascaraPantano"] = PT("Máscara", new Color(0.52f, 0.48f, 0.56f), "Mascara"),
            ["MascaraTrazo"] = PT("Trazo de máscara", new Color(0.20f, 0.14f, 0.16f)),
            ["OroPantano"] = PGlow("Oro del pantano", new Color(0.78f, 0.50f, 0.18f), 0.35f),
            ["MascaraLuz"] = PGlow("Relieve de máscara", new Color(0.54f, 0.70f, 0.76f), 0.25f),
            ["VidrioPantano"] = PT("Vidrio del laboratorio", new Color(0.34f, 0.64f, 0.72f)),
            ["LuzPantano"] = PGlow("Farol ámbar", new Color(1.15f, 0.43f, 0.08f), 1.1f),
            ["LuzFriaPantano"] = PGlow("Bobina fría", new Color(0.32f, 0.75f, 1.05f), 1.1f),
            ["AguaPantano"] = PT("Agua", new Color(0.10f, 0.37f, 0.45f)),
        };

        static Dictionary<string, (Mesh mesh, Material[] materials)> pantanoPieces;
        static readonly Dictionary<string, Material> pantanoMaterialCache = new Dictionary<string, Material>();
        static readonly HashSet<string> pantanoMissing = new HashSet<string>();

        static void LoadPantanoPieces()
        {
            pantanoPieces = new Dictionary<string, (Mesh, Material[])>();
            pantanoMaterialCache.Clear();
            pantanoMissing.Clear();
            if (!AssetDatabase.IsValidFolder(PantanoModelFolder)) return;
            foreach (string guid in AssetDatabase.FindAssets("t:Model", new[] { PantanoModelFolder }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                GameObject model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (model == null) continue;
                foreach (MeshFilter filter in model.GetComponentsInChildren<MeshFilter>(true))
                {
                    if (filter.sharedMesh == null || pantanoPieces.ContainsKey(filter.name)) continue;
                    pantanoPieces[filter.name] = (filter.sharedMesh, filter.GetComponent<MeshRenderer>().sharedMaterials);
                }
            }
        }

        static GameObject PantanoKit(string piece, Transform parent, Vector3 position, float yaw = 0f, float scale = 1f, bool shadows = true)
        {
            if (pantanoPieces == null) LoadPantanoPieces();
            GameObject go = new GameObject(piece);
            go.transform.SetParent(parent, false);
            go.transform.SetLocalPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = Vector3.one * scale;
            if (!pantanoPieces.TryGetValue(piece, out var found))
            {
                pantanoMissing.Add(piece);
                return go;
            }
            go.AddComponent<MeshFilter>().sharedMesh = found.mesh;
            MeshRenderer renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = found.materials.Select(m => PMat(m != null ? m.name : "PiedraPantano")).ToArray();
            if (!shadows) renderer.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }

        static Material PMat(string key)
        {
            if (pantanoMaterialCache.TryGetValue(key, out Material cached) && cached != null) return cached;
            if (key == "VidrioPantano")
            {
                Material glass = new Material(Shader.Find("ElBosque/Cristal"));
                glass.SetColor("_BaseColor", new Color(0.28f, 0.58f, 0.68f, 1f));
                glass.SetFloat("_Alpha", 0.08f);
                glass.SetFloat("_EdgeAlpha", 0.30f);
                glass.SetColor("_GlowColor", new Color(0.18f, 0.64f, 0.84f, 1f));
                glass.SetFloat("_Glow", 0.35f);
                pantanoMaterialCache[key] = glass;
                return glass;
            }
            if (key == "AguaPantano")
            {
                Material water = new Material(Shader.Find("ElBosque/Estanque"));
                water.SetColor("_BaseColor", new Color(0.08f, 0.39f, 0.46f));
                water.SetColor("_DeepColor", new Color(0.025f, 0.13f, 0.18f));
                water.SetColor("_RippleColor", new Color(0.36f, 0.69f, 0.70f));
                water.SetColor("_SkyColor", new Color(0.20f, 0.44f, 0.54f));
                water.SetColor("_ShadeColor", new Color(0.20f, 0.30f, 0.38f));
                water.SetFloat("_Speed", 0.30f);
                water.SetFloat("_Scale", 0.65f);
                water.SetFloat("_Sparkle", 0.20f);
                pantanoMaterialCache[key] = water;
                return water;
            }
            if (!PantanoMaterials.TryGetValue(key, out PantanoMaterial spec))
                spec = PT(key, Color.magenta);
            if (!AssetDatabase.IsValidFolder(PantanoMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Pantano");
            string path = $"{PantanoMaterialFolder}/{spec.Name}.mat";
            Material material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(Shader.Find("ElBosque/Dibujo"));
                AssetDatabase.CreateAsset(material, path);
            }
            Texture2D tile = spec.Tile == null ? null : PantanoTexture(spec.Tile);
            material.SetTexture("_BaseMap", tile);
            material.SetColor("_BaseColor", tile == null ? spec.Color : Color.white);
            material.SetFloat("_MapScale", 1f / spec.Meters);
            material.SetFloat("_MapObjectSpace", spec.ObjectSpace ? 1f : 0f);
            material.SetFloat("_TileShuffle", spec.Shuffle ? 1f : 0f);
            material.SetColor("_ShadeColor", spec.Shade);
            material.SetFloat("_HighlightBoost", 0.08f);
            material.SetFloat("_ShadeThreshold", 0.04f);
            material.SetFloat("_LightWrap", 0.54f);
            material.SetColor("_EmissionColor", spec.Emission > 0f ? spec.Color * spec.Emission : Color.black);
            material.SetFloat("_Cull", spec.TwoSided ? (float)CullMode.Off : (float)CullMode.Back);
            float strength = spec.Wind == PantanoWind.Tree ? 0.055f : spec.Wind == PantanoWind.Plant ? 0.030f : 0f;
            material.SetFloat("_WindStrength", strength);
            material.SetFloat("_WindStart", spec.Wind == PantanoWind.Tree ? 1f : 0f);
            material.SetFloat("_WindHeight", spec.Wind == PantanoWind.Tree ? 4.0f : 0.7f);
            material.SetFloat("_WindCeiling", spec.Wind == PantanoWind.Plant ? 1.3f : 1000f);
            material.SetFloat("_WindRadius", spec.Wind == PantanoWind.Plant ? 1f : 1000f);
            EditorUtility.SetDirty(material);
            pantanoMaterialCache[key] = material;
            return material;
        }

        static Texture2D PantanoTexture(string file)
        {
            string path = $"{PantanoTextureFolder}/{file}.png";
            if (!File.Exists(path)) return null;
            if (AssetImporter.GetAtPath(path) == null) AssetDatabase.ImportAsset(path);
            TextureImporter importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer != null && importer.filterMode != FilterMode.Trilinear)
            {
                importer.filterMode = FilterMode.Trilinear;
                importer.mipmapEnabled = true;
                importer.wrapMode = TextureWrapMode.Repeat;
                importer.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        static Material PantanoWaterMaterial() => PMat("AguaPantano");
        static Material PantanoGlassMaterial() => PMat("VidrioPantano");
    }
}
