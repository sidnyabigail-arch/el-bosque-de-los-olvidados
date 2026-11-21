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
            ["PizarraUmbria"] = PT("PizarraUmbria", new Color(0.278f, 0.271f, 0.325f), "PizarraUmbria", 1.25f),
            ["PizarraMalva"] = PT("PizarraMalva", new Color(0.400f, 0.380f, 0.463f), "PizarraMalva", 1.25f),
            ["PizarraLiquen"] = PT("PizarraLiquen", new Color(0.451f, 0.451f, 0.306f), "PizarraLiquen", 1.25f),
            ["PenaSol"] = PT("PenaSol", new Color(.52f,.46f,.57f), "PizarraMalva", 0.88f),
            ["PenaLateral"] = PT("PenaLateral", new Color(.36f,.34f,.46f), "Piedra", 1.13f),
            ["PenaGrieta"] = PT("PenaGrieta", new Color(.23f,.21f,.30f)),
            ["SedaMusgo"] = PT("SedaMusgo", new Color(.40f,.42f,.18f), "Musgo", 0.37f),
            ["SedaLuz"] = PT("SedaLuz", new Color(.54f,.51f,.22f)),
            ["EspumaVelada"] = PT("EspumaVelada", new Color(.38f,.63f,.67f)),
            ["VerdeEnea"] = PT("VerdeEnea", new Color(.30f,.53f,.49f)),
            ["FiloDeEnea"] = PT("FiloDeEnea", new Color(.59f,.64f,.39f)),
            ["MascaraEsquisto"] = PT("Esquisto tallado", new Color(.44f, .39f, .47f)),
            ["MascaraOcre"] = PT("Ocre tallado", new Color(.68f, .53f, .44f)),
            ["IrisAzul"] = PT("IrisAzul", new Color(0.408f, 0.490f, 0.769f)),
            ["IrisClaro"] = PT("IrisClaro", new Color(0.647f, 0.686f, 0.945f)),
            ["LiquenDorado"] = PT("LiquenDorado", new Color(0.671f, 0.580f, 0.298f)),
            ["TimoOliva"] = PT("TimoOliva", new Color(0.459f, 0.502f, 0.278f)),
            ["TimoSombra"] = PT("TimoSombra", new Color(0.294f, 0.322f, 0.216f)),
            ["TimoMarfil"] = PT("TimoMarfil", new Color(0.824f, 0.749f, 0.647f)),
            ["TimoCuero"] = PT("TimoCuero", new Color(0.471f, 0.329f, 0.251f)),
            ["TimoLente"] = PT("TimoLente", new Color(0.549f, 0.682f, 0.725f)),
            ["TimoOjo"] = PT("TimoOjo", new Color(0.153f, 0.129f, 0.165f)),
            ["LosaCoro"] = PT("LosaCoro", new Color(0.596f, 0.510f, 0.529f), "LosaCoro", 1.6f),
            ["SillarCoro"] = PT("SillarCoro", new Color(0.471f, 0.443f, 0.510f), "SillarCoro", 1.6f),
            ["ArgamasaHito"] = PT("ArgamasaHito", new Color(0.267f, 0.243f, 0.286f)),
            ["PiedraCalida"] = PT("PiedraCalida", new Color(0.655f, 0.525f, 0.447f), "PiedraCalida", 1.6f),
            ["TelaCiruela"] = PT("TelaCiruela", new Color(0.400f, 0.259f, 0.322f), "TelaCiruela", 1.6f),
            ["TelaBrezo"] = PT("TelaBrezo", new Color(0.569f, 0.353f, 0.412f), "TelaBrezo", 1.6f),
            ["LozaTe"] = PT("LozaTe", new Color(0.792f, 0.714f, 0.584f)),
            ["EspumaPantano"] = PT("EspumaPantano", new Color(0.639f, 0.824f, 0.816f)),
            ["Cuerda"] = PT("Cuerda", new Color(0.561f, 0.459f, 0.376f)),
            ["Musgo"] = PT("Musgo", new Color(0.451f, 0.451f, 0.282f), "Musgo", 1.2f),
            ["MaderaPantano"] = PT("Madera húmeda", new Color(0.42f, 0.24f, 0.16f), "Madera", 1.6f),
            ["MaderaHumeda"] = PT("Madera oscura", new Color(0.28f, 0.16f, 0.13f), "MaderaOscura", 1.6f),
            ["MaderaClara"] = PT("Madera clara", new Color(0.58f, 0.34f, 0.19f), "MaderaClara", 1.6f),
            ["CuerdaPantano"] = PT("Cuerda", new Color(0.40f, 0.29f, 0.20f)),
            ["MetalPantano"] = PT("Metal gris", new Color(0.22f, 0.27f, 0.30f)),
            ["MetalOxido"] = PT("Metal oxidado", new Color(0.45f, 0.25f, 0.16f)),
            ["PiedraPantano"] = PT("Piedra azul", new Color(0.36f, 0.40f, 0.48f), "Piedra", 1.6f),
            ["PiedraMusgo"] = PT("Piedra con musgo", new Color(0.38f, 0.47f, 0.39f), "Musgo", 1.2f),
            ["MusgoPantano"] = PT("Musgo", new Color(0.35f, 0.46f, 0.28f), "Musgo", 1.2f),
            ["RaizVoz"] = PT("Raíz blanca", new Color(0.74f, 0.71f, 0.65f), "Raiz", 1.6f),
            ["CortezaPantano"] = PLeaf("Corteza oscura", new Color(0.25f, 0.16f, 0.15f), "Corteza", PantanoWind.Tree),
            ["HojaVioleta"] = PLeaf("Hojas violetas", new Color(0.42f, 0.34f, 0.56f), null, PantanoWind.Tree),
            ["HojaVioletaLuz"] = PLeaf("Hojas violetas claras", new Color(0.64f, 0.52f, 0.78f), null, PantanoWind.Tree),
            ["FollajeVioletaSombra"] = PLeaf("Follaje violeta sombra", new Color(0.24f, 0.18f, 0.32f), null, PantanoWind.Tree),
            ["BarbaMusgo"] = PLeaf("Barba de musgo", new Color(0.52f, 0.48f, 0.34f), null, PantanoWind.Plant),
            ["HojaAzul"] = PLeaf("Hojas azules", new Color(0.29f, 0.42f, 0.49f), null, PantanoWind.Tree),
            ["JuncoPantano"] = PLeaf("Juncos", new Color(0.34f, 0.50f, 0.50f), "Juncos", PantanoWind.Plant),
            ["CabezaJunco"] = PT("Cabezas de junco", new Color(0.48f, 0.27f, 0.16f), "Madera"),
            ["NenufarSumergido"] = PT("Hoja vieja sumergida", new Color(.408f,.404f,.267f)),
            ["NenufarMostaza"] = PT("Nenúfar moteado", new Color(.561f,.545f,.329f)),
            ["NenufarNervio"] = PT("Nervio del nenúfar", new Color(.725f,.682f,.467f)),
            ["NenufarMalva"] = PT("Envés del nenúfar", new Color(.471f,.400f,.455f)),
            ["NenufarPantano"] = PLeaf("Nenúfar", new Color(.545f,.584f,.424f), null, PantanoWind.Plant),
            ["LotoPantano"] = PLeaf("Loto", new Color(0.78f, 0.52f, 0.76f), null, PantanoWind.Plant),
            ["LotoClaro"] = PLeaf("Loto claro", new Color(0.95f, 0.78f, 0.82f), null, PantanoWind.Plant),
            ["LotoCentro"] = PGlow("Centro de loto", new Color(.957f,.741f,.498f), .07f),
            ["CajaPantano"] = PT("Cajas", new Color(0.46f, 0.28f, 0.17f), "Madera"),
            ["PinturaRoja"] = PT("Tela granate", new Color(0.48f, 0.18f, 0.20f), "TelaCiruela", 1.6f),
            ["FangoPantano"] = PT("Fango", new Color(0.16f, 0.24f, 0.24f), "Fango"),
            ["TierraIsla"] = PT("Tierra de isla", new Color(0.32f, 0.29f, 0.22f), "TierraIsla", 4f, false),
            ["MascaraPantano"] = PT("Máscara", new Color(0.52f, 0.48f, 0.56f), "Mascara", 1.6f),
            ["MascaraTrazo"] = PT("Trazo de máscara", new Color(0.20f, 0.14f, 0.16f)),
            ["OroPantano"] = PGlow("Oro del pantano", new Color(0.78f, 0.50f, 0.18f), 0.35f),
            ["MascaraLuz"] = PGlow("Relieve de máscara", new Color(0.54f, 0.70f, 0.76f), 0.25f),
            ["VidrioPantano"] = PT("Vidrio del laboratorio", new Color(0.34f, 0.64f, 0.72f)),
            ["LuzPantano"] = PGlow("Farol ámbar", new Color(1.14f, .47f, .12f), 1.53f),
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
            foreach (string kit in new[] { "Embarcadero", "Hitos", "Ribera", "Estribos", "Timo", "Bajios", "Lotera", "Tocones", "Cauce" })
            {
                string path = $"{PantanoModelFolder}/Pantano_{kit}.fbx";
                if (!File.Exists(path)) throw new FileNotFoundException("Falta integrar un kit del Pantano", path);
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                GameObject model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (model == null) throw new InvalidDataException("Unity no pudo importar " + path);
                foreach (MeshFilter filter in model.GetComponentsInChildren<MeshFilter>(true))
                {
                    if (!filter.sharedMesh) continue;
                    // Unity llama al objeto raíz como al FBX cuando contiene una sola malla (Timo).
                    string key = filter.transform == model.transform ? filter.sharedMesh.name : filter.name;
                    if (pantanoPieces.ContainsKey(key)) throw new InvalidDataException("Pieza repetida: " + key);
                    pantanoPieces[key] = (filter.sharedMesh, filter.GetComponent<MeshRenderer>().sharedMaterials);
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
            if (key == "VidrioPantano" || key == "CristalPincelada")
            {
                bool brush = key == "CristalPincelada";
                Material glass = PantanoSpecial(brush ? "Luz sobre el vidrio" : "Cristal del humedal", "ElBosque/Cristal");
                glass.SetColor("_BaseColor", brush ? new Color(.55f,.64f,.68f) : new Color(.29f,.33f,.42f));
                glass.SetFloat("_Alpha", brush ? .32f : .12f);
                glass.SetFloat("_EdgeAlpha", brush ? .32f : .24f);
                glass.SetColor("_GlowColor", new Color(.8f, .55f, .32f));
                glass.SetFloat("_Glow", .055f);
                glass.SetFloat("_Streaks", .04f);
                pantanoMaterialCache[key] = glass;
                return glass;
            }
            if (key == "AguaPantano")
            {
                AssetDatabase.ImportAsset(Root + "/Shaders/AguaPantano.shader", ImportAssetOptions.ForceSynchronousImport);
                Material water = PantanoSpecial("Lámina del pantano", "ElBosque/Pantano/AguaPintada");
                water.SetTexture("_BrushMap", PantanoTexture("PinceladasAgua"));
                water.SetTexture("_BanksMap", PantanoTexture("VeladurasAgua"));
                water.SetColor("_BaseColor", Color.white);
                water.SetFloat("_MetersPerUnit", PantanoMetersPerUnit);
                pantanoMaterialCache[key] = water;
                return water;
            }
            if (!PantanoMaterials.TryGetValue(key, out PantanoMaterial spec))
                throw new System.ArgumentException($"Material de Pantano sin traducir: {key}");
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
            material.SetFloat("_HighlightBoost", .015f);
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

        static Material PantanoSpecial(string name, string shaderName)
        {
            if (!AssetDatabase.IsValidFolder(PantanoMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Pantano");
            string path = $"{PantanoMaterialFolder}/{name}.mat";
            Material result = AssetDatabase.LoadAssetAtPath<Material>(path);
            Shader shader = Shader.Find(shaderName);
            if (!shader) throw new System.Exception($"Falta el shader {shaderName}");
            if (!result) { result = new Material(shader); AssetDatabase.CreateAsset(result, path); }
            result.shader = shader;
            EditorUtility.SetDirty(result);
            return result;
        }

        static Texture2D PantanoTexture(string file)
        {
            string path = $"{PantanoTextureFolder}/{file}.png";
            if (!File.Exists(path)) throw new FileNotFoundException("Falta una textura del Pantano", path);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            TextureImporter importer = AssetImporter.GetAtPath(path) as TextureImporter;
            bool masks = file == "VeladurasAgua";
            TextureWrapMode wrap = masks ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            if (importer != null && (importer.filterMode != FilterMode.Trilinear || !importer.mipmapEnabled ||
                    importer.wrapMode != wrap || importer.sRGBTexture == masks))
            {
                importer.filterMode = FilterMode.Trilinear;
                importer.mipmapEnabled = true;
                importer.wrapMode = wrap;
                importer.sRGBTexture = !masks;
                importer.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        static Material PantanoWaterMaterial() => PMat("AguaPantano");
        static Material PantanoGlassMaterial() => PMat("VidrioPantano");
    }
}
