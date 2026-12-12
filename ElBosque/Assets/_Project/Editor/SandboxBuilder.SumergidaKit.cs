using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Piezas y materiales de la Aldea Sumergida. Las piezas salen de los kits de Blender de
    /// Art/scripts/sumergida_*.py, exportados a Art/Models/Sumergida/*.fbx, y se buscan por nombre; lo que no
    /// esté ahí se busca en los FBX del jardín (faroles, flores, árboles), que se reutilizan. Cada clave de
    /// material de Blender se traduce a un material del juego (Dibujo.shader) en Materials/Sumergida, con su
    /// textura de Art/Textures/Sumergida si ya existe; las claves del jardín usan sus materiales del jardín,
    /// salvo las que <see cref="SumergidaPieceMaterials"/> cambia por pieza.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string SumergidaTextureFolder = Root + "/Art/Textures/Sumergida";

        // Sombra de un día cubierto junto al agua: las caras que no miran al sol quedan gris verdoso.
        static readonly Color SumergidaShade = new Color(0.62f, 0.7f, 0.74f);

        // Luz de la aldea en lineal: sol (1, 0.93, 0.8) × 1,15 más el ambiente × 0,45 al sol, y con el tono de
        // sombra en las caras que no lo miran. Si cambia BuildSumergidaLighting, se recalculan.
        static readonly Vector3 SumergidaSunLight = new Vector3(1.268f, 1.163f, 0.897f);
        static readonly Vector3 SumergidaShadeLight = new Vector3(0.511f, 0.625f, 0.554f);

        /// <summary>Color de material con el que una cara en sombra (o al sol) se ve del color dado (0–255, medido en la pintura).</summary>
        static Color SSeen(float r, float g, float b, bool sun = false)
        {
            Vector3 light = sun ? SumergidaSunLight : SumergidaShadeLight;
            Color target = new Color(r / 255f, g / 255f, b / 255f).linear;
            return new Color(Mathf.Min(target.r / light.x, 1f), Mathf.Min(target.g / light.y, 1f), Mathf.Min(target.b / light.z, 1f)).gamma;
        }

        static JardinMaterial SM(string name, Color color) => new JardinMaterial { Name = "Aldea " + name, Color = color };

        static JardinMaterial STile(string name, Color color, string tile, float meters, bool objectSpace = true) =>
            new JardinMaterial { Name = "Aldea " + name, Color = color, Tile = tile, Meters = meters, ObjectSpace = objectSpace };

        static JardinMaterial SSheet(string name, Color color, JardinWind wind = JardinWind.None) =>
            new JardinMaterial { Name = "Aldea " + name, Color = color, TwoSided = true, Wind = wind, ShadeThreshold = 0.25f, LightWrap = 0.35f };

        /// <summary>Lámina de dos caras con textura: lonas y cojines de musgo.</summary>
        static JardinMaterial SCloth(string name, Color color, string tile, float meters) =>
            new JardinMaterial { Name = "Aldea " + name, Color = color, Tile = tile, Meters = meters, TwoSided = true, ShadeThreshold = 0.25f, LightWrap = 0.35f };

        /// <summary>Material que brilla: el color es la emisión, en lineal (cerca de 1 para que no se queme a blanco).</summary>
        static JardinMaterial SGlow(string name, float r, float g, float b, float emission = 1f) =>
            new JardinMaterial { Name = "Aldea " + name, Color = new Color(r, g, b), Emission = emission };

        // Clave del material en Blender (sumergida_base.MATERIALS y las que añade cada kit) → material del juego.
        // Los colores son «lo que se ve en la pintura»; las tejas y los suelos, al sol; los muros, en sombra plena
        // (la cara que mira a la izquierda). Ojo: un color medido en una cara a media luz y puesto como de sombra
        // sale quemado al sol; los de sillar, yeso, madera oscura, risco, adoquín, musgo y tierra son los que el kit
        // de texturas calibró con las cuentas del sombreador (python3 Art/scripts/texturas_sumergida.py --colores).
        static readonly Dictionary<string, JardinMaterial> SumergidaMaterials = new Dictionary<string, JardinMaterial>
        {
            ["TejaRoja"] = STile("teja roja", SSeen(190, 112, 96, sun: true), "Teja", 1f),
            ["TejaClara"] = STile("teja clara", SSeen(214, 140, 114, sun: true), "Teja", 1f),
            ["TejaOscura"] = STile("teja oscura", SSeen(134, 86, 84, sun: true), "Teja", 1f),
            // El musgo de los tejados pintados es oliva apagado, (120–150, 125–140, 60–75): más vivo, los tejados salen a parches.
            ["TejaMusgo"] = STile("teja con musgo", SSeen(138, 132, 68, sun: true), "Teja", 1f),
            ["TejadoSombra"] = SM("sombra del tejado", SSeen(46, 36, 38)),
            ["YesoAldea"] = STile("yeso", SSeen(139, 133, 133), "Yeso", 2f),
            ["EntramadoAldea"] = STile("entramado", SSeen(81, 67, 61), "Madera oscura", 1f),
            ["PiedraAldea"] = STile("sillar", SSeen(119, 118, 112), "Sillar", 2f),
            ["PiedraAldeaClara"] = STile("sillar claro", SSeen(137, 134, 136), "Sillar claro", 2f),
            ["PiedraAldeaOscura"] = SM("hueco de piedra", SSeen(44, 52, 56)),
            // Tablas al sol en la pintura: (193, 142, 122) de media y (218, 168, 140) las claras; más oscuras y anaranjadas salían a teja.
            ["MaderaAldea"] = STile("madera", SSeen(178, 131, 111, sun: true), "Madera vieja", 1f),
            ["MaderaAldeaClara"] = STile("madera clara", SSeen(212, 160, 134, sun: true), "Madera vieja", 1f),
            ["MaderaAldeaOscura"] = STile("madera oscura", SSeen(81, 67, 61), "Madera oscura", 1f),
            ["CuerdaAldea"] = SM("cuerda", SSeen(190, 150, 106, sun: true)),
            ["HierroAldea"] = SM("hierro", SSeen(58, 54, 58)),
            ["LatonAldea"] = SM("latón", SSeen(190, 150, 72)),
            ["VentanaLuz"] = SGlow("ventana encendida", 1f, 0.7f, 0.28f),
            ["VentanaOscura"] = SM("ventana apagada", SSeen(40, 52, 58)),
            ["LuzFarolAldea"] = SGlow("luz de farol", 1f, 0.76f, 0.34f),
            ["MusgoAldea"] = SCloth("musgo", SSeen(158, 154, 64, sun: true), "Musgo aldea", 2f),
            ["HiedraAldea"] = SSheet("hiedra", SSeen(96, 130, 70), JardinWind.Plant),
            ["HiedraAldeaClara"] = SSheet("hiedra clara", SSeen(150, 170, 82), JardinWind.Plant),
            ["Adoquin"] = STile("adoquín", SSeen(188, 163, 150, sun: true), "Adoquin", 4f),
            ["LonaCrema"] = SCloth("lona crema", SSeen(226, 190, 160, sun: true), "Lona", 2f),
            ["LonaRoja"] = SCloth("lona granate", SSeen(176, 96, 90, sun: true), "Lona", 2f),
            ["TierraHuerto"] = STile("tierra del huerto", SSeen(140, 105, 80, sun: true), "Tierra huerto", 2f),
            ["RiscoAldea"] = STile("risco", SSeen(82, 97, 114), "Risco", 4f),
            // Las cimas y los planos tendidos de la roca, al sol: (155, 151, 158)–(175, 164, 171) en la pintura.
            ["RiscoAldeaClaro"] = STile("risco claro", SSeen(165, 158, 165, sun: true), "Risco", 4f),

            // Terreno de las orillas (SandboxBuilder.SumergidaTerreno.cs).
            // La hierba de lo alto de los riscos, con manchas grandes claras y oscuras (como la del jardín): lisa, desde la
            // cámara de juego se leía como mesetas de un solo color.
            ["HierbaAldea"] = new JardinMaterial { Name = "Aldea hierba", Color = SSeen(126, 142, 74, sun: true), Tile = "Musgo aldea", Meters = 3f, Patches = true },
            ["HierbaAldeaOscura"] = new JardinMaterial { Name = "Aldea hierba umbría", Color = SSeen(96, 122, 70, sun: true), Tile = "Musgo aldea", Meters = 3f, Patches = true },
            ["SendaAldea"] = STile("senda", SSeen(152, 130, 100, sun: true), "Tierra huerto", 2.5f),

            // Kit de casas.
            ["TejaVieja"] = STile("teja vieja", SSeen(150, 136, 140, sun: true), "Teja", 1f),
            ["HumoAldea"] = SSheet("humo", SSeen(214, 220, 224, sun: true)),

            // Kit de hitos.
            ["AguaDeCarta"] = SM("agua de la carta del muelle", SSeen(55, 141, 143, sun: true)),
            ["ClarosDeCarta"] = SM("orilla de la carta del muelle", SSeen(120, 193, 180, sun: true)),
            ["EsferaReloj"] = SM("esfera del reloj", SSeen(238, 218, 178, sun: true)),
            ["BronceAldea"] = SM("bronce", SSeen(160, 112, 70)),
            ["PiedraCalida"] = STile("mampostería parda", SSeen(150, 112, 84), "Sillar", 2f),

            // Kit de piedra.
            ["PiedraAldeaAzul"] = STile("sillar azulado", SSeen(150, 160, 172), "Sillar", 2f),

            // Kit de madera.
            ["MaderaGranate"] = STile("madera granate", SSeen(170, 88, 84, sun: true), "Madera vieja", 1f),
            ["MaderaVerdin"] = STile("madera con verdín", SSeen(70, 92, 96), "Madera oscura", 1f),
            ["HierroClaroAldea"] = SM("hierro claro", SSeen(120, 130, 146)),

            // Kit de naturaleza: colores medidos en la pintura (los del guion de Blender, en sRGB).
            ["RiscoAldeaSombra"] = STile("risco en sombra", SSeen(45, 80, 96), "Risco", 4f),
            ["HojaVerdeAldea"] = SSheet("hoja verde", SSeen(116, 136, 84), JardinWind.Tree),
            ["HojaVerdeClaraAldea"] = SSheet("hoja verde clara", SSeen(182, 178, 82, sun: true), JardinWind.Tree),
            ["HojaVerdeOscuraAldea"] = SSheet("hoja verde oscura", SSeen(84, 109, 84), JardinWind.Tree),
            ["FollajeAldeaSombra"] = SM("interior del follaje", SSeen(40, 66, 64)),
            ["CortezaAldea"] = STile("corteza", SSeen(104, 90, 74), "Madera oscura", 1f),
            ["PinoClaro"] = SSheet("pino claro", SSeen(136, 162, 85, sun: true), JardinWind.Tree),
            ["PinoOscuro"] = SSheet("pino oscuro", SSeen(76, 108, 72), JardinWind.Tree),
            ["PinoSombra"] = SSheet("interior del pino", SSeen(36, 56, 46), JardinWind.Tree),
            ["CortezaPino"] = STile("corteza de pino", SSeen(98, 72, 56), "Madera oscura", 1f),
            ["MataVerdeAldea"] = SSheet("mata verde", SSeen(104, 130, 74), JardinWind.Plant),
            ["MataVerdeClaraAldea"] = SSheet("mata verde clara", SSeen(170, 172, 78, sun: true), JardinWind.Plant),
            ["MataSombraAldea"] = SM("interior de la mata", SSeen(44, 62, 50)),
            ["TalloAldea"] = SSheet("tallo", SSeen(92, 118, 68), JardinWind.Plant),
            ["FlorVioleta"] = SSheet("flor violeta", SSeen(140, 117, 182), JardinWind.Plant),
            ["FlorVioletaClara"] = SSheet("flor violeta clara", SSeen(190, 166, 218, sun: true), JardinWind.Plant),
            ["FlorVioletaOscura"] = SSheet("flor violeta oscura", SSeen(104, 96, 152), JardinWind.Plant),
            ["FlorBlancaAldea"] = SSheet("flor blanca", SSeen(238, 234, 220, sun: true), JardinWind.Plant),
            ["FlorCentroAldea"] = SSheet("centro de flor", SSeen(218, 170, 62, sun: true), JardinWind.Plant),
            ["Col"] = SSheet("col", SSeen(140, 168, 88), JardinWind.Plant),
            ["ColClara"] = SSheet("col clara", SSeen(178, 204, 100, sun: true), JardinWind.Plant),
            ["Tomate"] = SSheet("tomate", SSeen(198, 74, 46, sun: true), JardinWind.Plant),
            ["TomateNaranja"] = SSheet("tomate naranja", SSeen(222, 138, 58, sun: true), JardinWind.Plant),
            ["NenufarAldea"] = SSheet("nenúfar", SSeen(170, 196, 79, sun: true)),
            ["LotoAldea"] = SSheet("loto", SSeen(232, 140, 160, sun: true)),
            ["LotoAldeaClaro"] = SSheet("loto claro", SSeen(244, 226, 232, sun: true)),
        };

        // Piezas del jardín reutilizadas con otros colores: (prefijo de la pieza, clave del jardín, clave de la aldea).
        static readonly (string piece, string from, string to)[] SumergidaPieceMaterials = { };

        static string SumergidaMaterialKey(string piece, string key)
        {
            foreach (var (prefix, from, to) in SumergidaPieceMaterials)
                if (key == from && piece.StartsWith(prefix)) return to;
            return key;
        }

        // Piezas de los FBX de la aldea y, detrás, las del jardín: nombre → malla y materiales de Blender.
        static Dictionary<string, (Mesh mesh, Material[] materials)> sumergidaPieces;
        static readonly Dictionary<string, Material> sumergidaMaterialCache = new Dictionary<string, Material>();
        static readonly HashSet<string> sumergidaMissing = new HashSet<string>();

        static void LoadSumergidaPieces()
        {
            sumergidaPieces = new Dictionary<string, (Mesh, Material[])>();
            sumergidaMaterialCache.Clear();
            sumergidaTextureMeans.Clear();
            sumergidaMissing.Clear();
            foreach (string folder in new[] { SumergidaModelFolder, JardinModelFolder })
            {
                if (!AssetDatabase.IsValidFolder(folder)) continue;
                foreach (string guid in AssetDatabase.FindAssets("t:Model", new[] { folder }))
                {
                    var model = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
                    if (model == null) continue;
                    foreach (MeshFilter filter in model.GetComponentsInChildren<MeshFilter>(true))
                        if (filter.sharedMesh != null && !sumergidaPieces.ContainsKey(filter.name))
                            sumergidaPieces[filter.name] = (filter.sharedMesh, filter.GetComponent<MeshRenderer>().sharedMaterials);
                }
            }
        }

        static bool HasSumergidaPiece(string piece)
        {
            if (sumergidaPieces == null) LoadSumergidaPieces();
            return sumergidaPieces.ContainsKey(piece);
        }

        /// <summary>
        /// Copia una pieza (solo dibujo, sin colisión) bajo <paramref name="parent"/>. Si todavía no existe en
        /// ningún FBX, deja un objeto vacío con su nombre y lo apunta para el informe del constructor.
        /// </summary>
        static GameObject SKit(string piece, Transform parent, Vector3 position, float yaw = 0f, float scale = 1f, bool shadows = true)
        {
            if (sumergidaPieces == null) LoadSumergidaPieces();
            var go = new GameObject(piece);
            go.transform.SetParent(parent, false);
            go.transform.SetLocalPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = Vector3.one * scale;
            if (!sumergidaPieces.TryGetValue(piece, out var found))
            {
                sumergidaMissing.Add(piece);
                return go;
            }
            go.AddComponent<MeshFilter>().sharedMesh = found.mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = found.materials.Select(m => SMat(SumergidaMaterialKey(piece, m != null ? m.name : "PiedraAldea"))).ToArray();
            if (!shadows) renderer.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }

        /// <summary>Material del juego para una clave de Blender. Lo crea o lo actualiza.</summary>
        static Material SMat(string key)
        {
            if (sumergidaMaterialCache.TryGetValue(key, out Material cached) && cached != null) return cached;
            if (!SumergidaMaterials.TryGetValue(key, out JardinMaterial spec))
            {
                // Claves de las piezas reutilizadas del jardín: su material del jardín.
                if (JardinMaterials.ContainsKey(key) || key == "Agua" || key == "Vidrio") return sumergidaMaterialCache[key] = JMat(key);
                Debug.LogWarning($"[El Bosque] Aldea Sumergida: material de Blender sin traducir: «{key}»");
                spec = SM(key, Color.magenta);
            }
            if (!AssetDatabase.IsValidFolder(SumergidaMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Sumergida");
            string path = $"{SumergidaMaterialFolder}/{spec.Name}.mat";
            Shader shader = Shader.Find("ElBosque/Dibujo");
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader)
            {
                material.shader = shader;
            }

            Texture2D tile = spec.Tile != null ? SumergidaTexture(spec.Tile) : null;
            material.SetTexture("_BaseMap", tile);
            // Con textura, el tinte lleva su color medio al color del material: la textura pone el dibujo y la
            // tabla de arriba, el color medido en la pintura. (Si la clave trae su propio tinte, manda ese.)
            Color tint = spec.Tint;
            if (tile != null && spec.Tint == Color.white)
            {
                Color mean = SumergidaTextureMean(spec.Tile), target = spec.Color.linear;
                tint = new Color(Mathf.Clamp(target.r / Mathf.Max(mean.r, 0.02f), 0.05f, 3f), Mathf.Clamp(target.g / Mathf.Max(mean.g, 0.02f), 0.05f, 3f),
                    Mathf.Clamp(target.b / Mathf.Max(mean.b, 0.02f), 0.05f, 3f));
            }
            material.SetColor("_BaseColor", tile != null ? tint.gamma : spec.Emission > 0f ? (spec.Color * 0.2f).gamma : spec.Color);
            material.SetFloat("_MapScale", 1f / spec.Meters);
            material.SetFloat("_MapObjectSpace", spec.ObjectSpace ? 1f : 0f);
            material.SetFloat("_TileShuffle", spec.Shuffle && tile != null ? 1f : 0f);
            material.SetColor("_ShadeColor", spec.Shade ?? SumergidaShade);
            material.SetFloat("_HighlightBoost", 0.1f);
            material.SetFloat("_ShadeThreshold", spec.ShadeThreshold);
            material.SetFloat("_LightWrap", spec.LightWrap);
            material.SetFloat("_PatchStrength", spec.Patches ? 0.85f : 0f);
            material.SetColor("_PatchDark", new Color(0.74f, 0.86f, 0.8f));
            material.SetColor("_PatchLight", new Color(1.16f, 1.1f, 0.82f));
            material.SetColor("_EmissionColor", spec.Emission > 0f ? spec.Color * spec.Emission : Color.black);
            material.SetFloat("_Cull", spec.TwoSided ? (float)CullMode.Off : (float)CullMode.Back);
            float strength = 0f, start = 0f, full = 1f, ceiling = 1000f, radius = 1000f;
            if (spec.Wind == JardinWind.Tree) { strength = 0.05f; start = 1f; full = 4.5f; }
            else if (spec.Wind == JardinWind.Plant) { strength = 0.03f; start = 0f; full = 0.7f; }
            material.SetFloat("_WindStrength", strength);
            material.SetFloat("_WindStart", start);
            material.SetFloat("_WindHeight", full);
            material.SetFloat("_WindCeiling", ceiling);
            material.SetFloat("_WindRadius", radius);
            EditorUtility.SetDirty(material);
            sumergidaMaterialCache[key] = material;
            return material;
        }

        static readonly Dictionary<string, Color> sumergidaTextureMeans = new Dictionary<string, Color>();

        /// <summary>Color medio de una textura de la aldea, en lineal. Se lee del PNG, que no hace falta que sea legible en Unity.</summary>
        static Color SumergidaTextureMean(string file)
        {
            if (sumergidaTextureMeans.TryGetValue(file, out Color known)) return known;
            var image = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            Color mean = Color.gray;
            if (image.LoadImage(File.ReadAllBytes($"{SumergidaTextureFolder}/{file}.png")))
            {
                Color32[] pixels = image.GetPixels32();
                double r = 0, g = 0, b = 0;
                int step = Mathf.Max(1, pixels.Length / 16384), count = 0;
                for (int i = 0; i < pixels.Length; i += step)
                {
                    Color c = ((Color)pixels[i]).linear;
                    r += c.r; g += c.g; b += c.b;
                    count++;
                }
                mean = new Color((float)(r / count), (float)(g / count), (float)(b / count));
            }
            Object.DestroyImmediate(image);
            return sumergidaTextureMeans[file] = mean;
        }

        /// <summary>Textura pintada de Art/Textures/Sumergida (trilineal, con mipmaps), o null si aún no existe.</summary>
        static Texture2D SumergidaTexture(string file)
        {
            string path = $"{SumergidaTextureFolder}/{file}.png";
            if (!File.Exists(path)) return null;
            if (AssetImporter.GetAtPath(path) == null) AssetDatabase.ImportAsset(path);
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            if (importer != null && !(importer.filterMode == FilterMode.Trilinear && importer.mipmapEnabled && importer.anisoLevel == 4
                && importer.wrapMode == TextureWrapMode.Repeat && importer.textureCompression == TextureImporterCompression.CompressedHQ))
            {
                importer.filterMode = FilterMode.Trilinear;
                importer.mipmapEnabled = true;
                importer.anisoLevel = 4;
                importer.wrapMode = TextureWrapMode.Repeat;
                importer.textureCompression = TextureImporterCompression.CompressedHQ;
                importer.maxTextureSize = 2048;
                importer.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }
    }
}
