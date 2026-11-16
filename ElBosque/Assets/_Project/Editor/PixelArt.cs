using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Aspecto pintado (H8): los assets son 3D normales con las texturas pintadas a partir del concepto de
    /// Valdara (Art/Textures/Referencia, ver ReferenceTiles), filtradas y con mipmaps. Los materiales sin
    /// textura pintada usan un dibujo de 32×32 generado aquí a partir de su color. También añade el pase
    /// de bordes (Shaders/Bordes.shader, contorno marrón oscuro) al renderizador de URP. Las escenas lo
    /// aplican al construirse.
    /// </summary>
    public static class PixelArt
    {
        const string TextureFolder = "Assets/_Project/Art/Textures/Pixel";
        const string ReferenceFolder = "Assets/_Project/Art/Textures/Referencia";
        const string EdgeMaterialPath = "Assets/_Project/Materials/Bordes.mat";
        const string EdgeFeatureName = "Bordes";
        const int Size = 32;

        enum Pattern { Grass, Dirt, Cobble, Water, Planks, Roof, Bricks, Bark, Leaves, Plaster, Rock, BankStones }

        static readonly Dictionary<string, Pattern> Patterns = new Dictionary<string, Pattern>
        {
            ["Hierba"] = Pattern.Grass, ["Seto"] = Pattern.Leaves, ["Copa"] = Pattern.Leaves, ["Copa clara"] = Pattern.Leaves,
            ["Camino"] = Pattern.Dirt, ["Sendero"] = Pattern.Dirt, ["Tierra clara"] = Pattern.Dirt, ["Tierra oscura"] = Pattern.Dirt,
            ["Losas"] = Pattern.Cobble, ["PiedraBlanca"] = Pattern.Cobble, ["Zócalo"] = Pattern.Cobble,
            ["Agua"] = Pattern.Water,
            ["MaderaCalida"] = Pattern.Planks, ["Suelo madera"] = Pattern.Planks, ["Puerta"] = Pattern.Planks,
            ["Madera de Pip"] = Pattern.Planks, ["Madera nueva"] = Pattern.Planks, ["Caja"] = Pattern.Planks,
            ["Tejado"] = Pattern.Roof, ["Tejado de Pip"] = Pattern.Roof,
            ["Piedra"] = Pattern.Bricks, ["Piedra del molino"] = Pattern.Bricks,
            ["Corteza árbol"] = Pattern.Bark, ["Corteza de árbol"] = Pattern.Bark, ["Corteza blanca"] = Pattern.Bark,
            ["Losas de plaza"] = Pattern.Cobble,
            ["Enlucido"] = Pattern.Plaster, ["Roca"] = Pattern.Rock,
            ["Talud"] = Pattern.Dirt, ["Borde de plaza"] = Pattern.Cobble, ["Musgo"] = Pattern.Leaves,
            ["Copa blanca"] = Pattern.Leaves, ["Valla"] = Pattern.Planks, ["Borde de camino"] = Pattern.Dirt,
        };

        /// <summary>
        /// Paleta común (los materiales con textura pintada llevan su albedo medio, ya dividido por la luz del
        /// juego: tejas ciruela, enlucido crema, empedrado rosado, copas oliva): manda sobre el color que
        /// pasa cada constructor, para que todas las escenas compartan el mismo acabado.
        /// </summary>
        static readonly Dictionary<string, Color> Palette = new Dictionary<string, Color>
        {
            ["Hierba"] = new Color(0.42f, 0.45f, 0.31f), ["Talud"] = new Color(0.29f, 0.33f, 0.32f), ["Borde de camino"] = new Color(0.56f, 0.45f, 0.31f),
            ["Camino"] = new Color(0.56f, 0.52f, 0.53f), ["Sendero"] = new Color(0.58f, 0.47f, 0.37f), ["Tierra clara"] = new Color(0.7f, 0.55f, 0.4f),
            ["Losas"] = new Color(0.57f, 0.55f, 0.58f), ["Losas de plaza"] = new Color(0.61f, 0.56f, 0.58f), ["Borde de plaza"] = new Color(0.58f, 0.49f, 0.42f),
            ["Agua"] = new Color(0.18f, 0.38f, 0.72f),
            ["Copa"] = new Color(0.23f, 0.3f, 0.25f), ["Copa clara"] = new Color(0.45f, 0.47f, 0.31f), ["Seto"] = new Color(0.26f, 0.32f, 0.23f),
            ["Mata"] = new Color(0.42f, 0.55f, 0.17f), ["Musgo"] = new Color(0.4f, 0.5f, 0.16f),
            ["Tejado"] = new Color(0.39f, 0.36f, 0.35f), ["Tejado de Pip"] = new Color(0.42f, 0.37f, 0.34f),
            ["Enlucido"] = new Color(0.74f, 0.66f, 0.62f), ["Viga"] = new Color(0.38f, 0.26f, 0.23f), ["Zócalo"] = new Color(0.62f, 0.57f, 0.5f),
            ["MaderaCalida"] = new Color(0.62f, 0.41f, 0.23f), ["Madera de Pip"] = new Color(0.72f, 0.51f, 0.31f), ["Puerta"] = new Color(0.47f, 0.27f, 0.14f),
            ["Madera nueva"] = new Color(0.8f, 0.6f, 0.36f), ["Caja"] = new Color(0.66f, 0.47f, 0.27f), ["Suelo madera"] = new Color(0.64f, 0.46f, 0.28f),
            ["Corteza árbol"] = new Color(0.25f, 0.23f, 0.21f), ["Corteza de árbol"] = new Color(0.25f, 0.23f, 0.21f), ["Valla"] = new Color(0.58f, 0.4f, 0.24f),
            ["Piedra"] = new Color(0.48f, 0.48f, 0.51f), ["Piedra del molino"] = new Color(0.72f, 0.65f, 0.54f), ["PiedraBlanca"] = new Color(0.9f, 0.86f, 0.78f),
            ["Roca"] = new Color(0.7f, 0.69f, 0.65f),
            ["Flor violeta"] = new Color(0.68f, 0.42f, 0.88f), ["Flor blanca"] = new Color(0.97f, 0.94f, 0.86f), ["Flor rosa"] = new Color(0.95f, 0.6f, 0.72f),
            ["Flor amarilla"] = new Color(0.98f, 0.82f, 0.3f), ["Calabaza"] = new Color(0.93f, 0.52f, 0.14f),
            ["Pintura verde"] = new Color(0.32f, 0.46f, 0.3f), ["Toldo violeta"] = new Color(0.58f, 0.36f, 0.74f),
        };

        /// <summary>
        /// Texturas pintadas a partir del concepto de Valdara (Art/Regions/conceptos-v1/01-valdara.png) con
        /// Art/scripts/texturas_concepto.py, en Art/Textures/Referencia: material → archivo, metros que cubre
        /// (tienen que coincidir con la tabla MATERIALES del script) y si va pegada al objeto. Ya tienen el
        /// color del concepto dividido por la luz del juego, así que el color del material no las tiñe.
        /// </summary>
        static readonly Dictionary<string, (string file, float meters, bool objectSpace)> ReferenceTiles =
            new Dictionary<string, (string, float, bool)>
            {
                // Suelos y muros: en la rejilla del mundo, para que encajen entre piezas.
                ["Hierba"] = ("Hierba", 8f, false), ["Camino"] = ("Camino", 4f, false), ["Sendero"] = ("Sendero", 4f, false),
                ["Losas"] = ("Losas", 4f, false), ["Borde de camino"] = ("Borde de camino", 4f, false),
                ["Tierra clara"] = ("Tierra clara", 2f, false), ["Tierra oscura"] = ("Tierra oscura", 2f, false),
                ["Talud"] = ("Talud", 4f, false), ["Piedra"] = ("Piedra", 4f, false),
                ["Piedra del molino"] = ("Piedra del molino", 4f, false), ["Zócalo"] = ("Zócalo", 2f, false),
                ["PiedraBlanca"] = ("PiedraBlanca", 2f, false),
                // Plaza: anillos alrededor del centro del cilindro (el centro de la textura está en su esquina).
                ["Losas de plaza"] = ("Losas de plaza", 20f, true), ["Borde de plaza"] = ("Borde de plaza", 20f, true),
                // Pegadas al objeto.
                ["Tejado"] = ("Tejado", 4f, true), ["Tejado de Pip"] = ("Tejado de Pip", 4f, true),
                ["Enlucido"] = ("Enlucido", 4f, true), ["Viga"] = ("Viga", 2f, true), ["Roca"] = ("Roca", 4f, true),
                ["MaderaCalida"] = ("MaderaCalida", 2f, true), ["Suelo madera"] = ("Suelo madera", 2f, true),
                ["Puerta"] = ("Puerta", 2f, true), ["Madera de Pip"] = ("Madera de Pip", 2f, true),
                ["Madera nueva"] = ("Madera nueva", 2f, true), ["Caja"] = ("Caja", 2f, true), ["Valla"] = ("Valla", 2f, true),
                ["Corteza árbol"] = ("Corteza de árbol", 2f, true), ["Corteza de árbol"] = ("Corteza de árbol", 2f, true),
                ["Copa"] = ("Copa", 4f, true), ["Copa clara"] = ("Copa clara", 4f, true), ["Seto"] = ("Seto", 2f, true),
                ["Musgo"] = ("Musgo", 2f, true), ["Mata"] = ("Mata", 2f, true),
            };

        /// <summary>
        /// Ajuste lineal sobre las texturas pintadas, medido en capturas de juego contra el concepto: la hierba
        /// tiraba a ocre, el empedrado salía gris amarillento y las tejas, apagadas.
        /// </summary>
        static readonly Dictionary<string, Color> TileTint = new Dictionary<string, Color>
        {
            ["Hierba"] = new Color(0.86f, 0.98f, 0.9f),
            ["Camino"] = new Color(1.05f, 0.95f, 0.97f), ["Losas"] = new Color(1.05f, 0.95f, 0.97f),
            ["Losas de plaza"] = new Color(1.05f, 0.95f, 0.97f), ["Borde de plaza"] = new Color(1.05f, 0.95f, 0.97f),
            ["Tejado"] = new Color(1.3f, 1.15f, 0.9f), ["Tejado de Pip"] = new Color(1.3f, 1.15f, 0.9f),
        };

        /// <summary>Color con el que se dibuja un material: el de la paleta si lo tiene, o el que se pide.</summary>
        public static Color Recolor(string name, Color color) => Palette.TryGetValue(name, out Color c) ? c : color;

        // Suelos y muros siguen la rejilla del mundo (encajan entre piezas); el resto va pegado al objeto.
        static readonly HashSet<Pattern> WorldSpace = new HashSet<Pattern> { Pattern.Grass, Pattern.Dirt, Pattern.Cobble, Pattern.Water, Pattern.Bricks, Pattern.BankStones };

        /// <summary>
        /// Pone la textura de 32×32 que corresponde al nombre del material, o la quita si no tiene. Todas las
        /// superficies comparten el sombreado de la referencia: sombra malva cálida y un toque de luz en las
        /// caras que miran al sol.
        /// </summary>
        public static void ApplyTexture(Material material, string name, Color color)
        {
            material.SetColor("_ShadeColor", new Color(0.6f, 0.5f, 0.62f));
            material.SetFloat("_HighlightBoost", 0.1f);
            // Manchas grandes de la hierba, suaves: la textura ya trae las suyas. El script de texturas
            // compensa el tono medio de estas dos (MANCHA_OSCURA y MANCHA_CLARA).
            bool grass = Patterns.TryGetValue(name, out Pattern kind) && kind == Pattern.Grass;
            material.SetFloat("_PatchStrength", grass ? 1f : 0f);
            material.SetColor("_PatchDark", new Color(0.9f, 0.95f, 0.93f));
            material.SetColor("_PatchLight", new Color(1.05f, 1.03f, 0.97f));
            if (ReferenceTiles.TryGetValue(name, out var tile))
            {
                Texture2D painted = ReferenceTexture(tile.file);
                if (painted != null)
                {
                    material.SetTexture("_BaseMap", painted);
                    material.SetColor("_BaseColor", TileTint.TryGetValue(name, out Color tint) ? tint.gamma : Color.white);
                    // Repeticiones por metro: cada textura cubre sus metros reales.
                    material.SetFloat("_MapScale", 1f / tile.meters);
                    material.SetFloat("_MapObjectSpace", tile.objectSpace ? 1f : 0f);
                    // Sin desplazar celdas: con mipmaps, el salto de coordenadas marcaría las juntas.
                    material.SetFloat("_TileShuffle", 0f);
                    return;
                }
            }
            if (!Patterns.TryGetValue(name, out Pattern pattern))
            {
                material.SetTexture("_BaseMap", null);
                return;
            }
            material.SetTexture("_BaseMap", Texture(name, pattern, color));
            material.SetColor("_BaseColor", Color.white);
            material.SetFloat("_MapScale", 1f);
            material.SetFloat("_MapObjectSpace", WorldSpace.Contains(pattern) ? 0f : 1f);
            material.SetFloat("_TileShuffle", pattern == Pattern.Grass || pattern == Pattern.Dirt || pattern == Pattern.Water ? 1f : 0f);
        }

        // ---------- Render ----------

        [MenuItem("El Bosque/Configurar render pixel art")]
        public static void SetupRenderer()
        {
            foreach (UniversalRenderPipelineAsset pipeline in Assets<UniversalRenderPipelineAsset>())
            {
                pipeline.upscalingFilter = UpscalingFilterSelection.Point;
                EditorUtility.SetDirty(pipeline);
            }

            var material = AssetDatabase.LoadAssetAtPath<Material>(EdgeMaterialPath);
            if (material == null)
            {
                material = new Material(Shader.Find("ElBosque/Bordes"));
                AssetDatabase.CreateAsset(material, EdgeMaterialPath);
            }

            foreach (UniversalRendererData renderer in Assets<UniversalRendererData>())
            {
                var feature = renderer.rendererFeatures.OfType<FullScreenPassRendererFeature>().FirstOrDefault(f => f.name == EdgeFeatureName);
                if (feature == null)
                {
                    feature = ScriptableObject.CreateInstance<FullScreenPassRendererFeature>();
                    feature.name = EdgeFeatureName;
                    AssetDatabase.AddObjectToAsset(feature, renderer);
                    renderer.rendererFeatures.Add(feature);
                    AssetDatabase.SaveAssets();
                    // La lista de identificadores locales tiene que seguir a la de características.
                    AssetDatabase.TryGetGUIDAndLocalFileIdentifier(feature, out string _, out long id);
                    var serialized = new SerializedObject(renderer);
                    SerializedProperty map = serialized.FindProperty("m_RendererFeatureMap");
                    map.arraySize++;
                    map.GetArrayElementAtIndex(map.arraySize - 1).longValue = id;
                    serialized.ApplyModifiedPropertiesWithoutUndo();
                }
                // Antes del posprocesado, con profundidad y normales de la cámara.
                feature.injectionPoint = FullScreenPassRendererFeature.InjectionPoint.BeforeRenderingPostProcessing;
                feature.fetchColorBuffer = true;
                feature.requirements = ScriptableRenderPassInput.Depth | ScriptableRenderPassInput.Normal;
                feature.passMaterial = material;
                // Contorno marrón oscuro cálido y a medias (el alfa es la intensidad), como el trazo del
                // concepto pintado; sin aclarar las aristas interiores.
                material.SetColor("_OutlineColor", new Color(0.16f, 0.1f, 0.07f, 0.65f));
                material.SetFloat("_CreaseLight", 0f);
                EditorUtility.SetDirty(material);
                feature.SetActive(true);
                EditorUtility.SetDirty(feature);
                EditorUtility.SetDirty(renderer);
            }
            AssetDatabase.SaveAssets();
        }

        static IEnumerable<T> Assets<T>() where T : Object =>
            AssetDatabase.FindAssets($"t:{typeof(T).Name}", new[] { "Assets/Settings" })
                .Select(guid => AssetDatabase.LoadAssetAtPath<T>(AssetDatabase.GUIDToAssetPath(guid)))
                .Where(asset => asset != null);

        // ---------- Texturas ----------

        static Texture2D Texture(string name, Pattern pattern, Color color)
        {
            var texture = new Texture2D(Size, Size, TextureFormat.RGBA32, false);
            for (int y = 0; y < Size; y++)
                for (int x = 0; x < Size; x++)
                    texture.SetPixel(x, y, Ramp(color, Mathf.Round(Tone(pattern, x, y) * 4f) / 4f));
            byte[] png = texture.EncodeToPNG();
            Object.DestroyImmediate(texture);

            Directory.CreateDirectory(TextureFolder);
            string path = $"{TextureFolder}/{name}.png";
            if (!File.Exists(path) || !File.ReadAllBytes(path).SequenceEqual(png))
            {
                File.WriteAllBytes(path, png);
                AssetDatabase.ImportAsset(path);
            }
            Configure(path, TextureImporterCompression.Uncompressed);
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        /// <summary>Textura pintada de Art/Textures/Referencia, o null si el script todavía no la ha creado.</summary>
        static Texture2D ReferenceTexture(string file)
        {
            string path = $"{ReferenceFolder}/{file}.png";
            if (!File.Exists(path)) return null;
            if (AssetImporter.GetAtPath(path) == null) AssetDatabase.ImportAsset(path);
            // Comprimidas en alta calidad: la de la plaza mide 2048×2048.
            Configure(path, TextureImporterCompression.CompressedHQ);
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        /// <summary>
        /// Estilo pintado: filtrado trilineal con mipmaps (el shader muestrea con sampler_TrilinearRepeat) y
        /// algo de anisotropía para los suelos vistos de lado en tercera persona.
        /// </summary>
        static void Configure(string path, TextureImporterCompression compression)
        {
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            if (importer == null) return;
            if (importer.filterMode == FilterMode.Trilinear && importer.mipmapEnabled && importer.anisoLevel == 4
                && importer.wrapMode == TextureWrapMode.Repeat && importer.textureCompression == compression) return;
            importer.filterMode = FilterMode.Trilinear;
            importer.mipmapEnabled = true;
            importer.anisoLevel = 4;
            importer.wrapMode = TextureWrapMode.Repeat;
            importer.textureCompression = compression;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.SaveAndReimport();
        }

        /// <summary>
        /// Rampa de pixel art a partir del color del material: t de −1 (sombra) a +1 (luz). Las sombras se
        /// oscurecen y van hacia el azul; las luces se aclaran, pierden algo de saturación y van hacia el
        /// amarillo, como en la referencia. Se cuantiza a cuartos: pocos tonos por material.
        /// </summary>
        static Color Ramp(Color color, float t)
        {
            Color.RGBToHSV(color, out float h, out float s, out float v);
            if (t < 0f)
            {
                v *= 1f + t * 0.5f;
                s = Mathf.Clamp01(s * (1f - t * 0.15f));
                h = TowardsHue(h, 0.68f, -t * 0.07f);
            }
            else
            {
                v = Mathf.Clamp01(v + (1f - v) * t * 0.5f + v * t * 0.18f);
                s = Mathf.Clamp01(s * (1f - t * 0.22f));
                h = TowardsHue(h, 0.13f, t * 0.06f);
            }
            Color result = Color.HSVToRGB(h, s, v);
            result.a = 1f;
            return result;
        }

        static float TowardsHue(float h, float target, float amount)
        {
            float d = Mathf.Repeat(target - h + 0.5f, 1f) - 0.5f;
            return Mathf.Repeat(h + Mathf.Clamp(d, -amount, amount), 1f);
        }

        static float Hash(int x, int y, int seed)
        {
            unchecked
            {
                uint h = (uint)(x * 374761393 + y * 668265263 + seed * 1442695041);
                h = (h ^ (h >> 13)) * 1274126177u;
                h ^= h >> 16;
                return (h & 0xFFFFFF) / 16777215f;
            }
        }

        static int Wrap(int v) => ((v % Size) + Size) % Size;

        /// <summary>
        /// Piedras o matas que encajan en mosaico (celdas de <paramref name="cell"/> px que repiten cada 32):
        /// distancia al centro más cercano, al segundo y posición relativa al centro.
        /// </summary>
        static void Cells(int x, int y, int cell, int seed, out float d1, out float d2, out Vector2 offset, out int id)
        {
            d1 = d2 = float.MaxValue;
            offset = Vector2.zero;
            id = 0;
            int n = Size / cell;
            int cx = x / cell, cy = y / cell;
            for (int j = -1; j <= 1; j++)
                for (int i = -1; i <= 1; i++)
                {
                    int gx = cx + i, gy = cy + j;
                    int wx = ((gx % n) + n) % n, wy = ((gy % n) + n) % n;
                    var center = new Vector2(gx * cell + 1f + Hash(wx, wy, seed) * (cell - 2f), gy * cell + 1f + Hash(wy, wx, seed + 1) * (cell - 2f));
                    var delta = new Vector2(x + 0.5f, y + 0.5f) - center;
                    float d = delta.magnitude;
                    if (d < d1)
                    {
                        d2 = d1;
                        d1 = d;
                        offset = delta;
                        id = wx + wy * n;
                    }
                    else if (d < d2) d2 = d;
                }
        }

        /// <summary>Tono de cada píxel (−1 sombra … +1 luz). Los dibujos se repiten cada 32 píxeles (un metro).</summary>
        static float Tone(Pattern pattern, int x, int y)
        {
            switch (pattern)
            {
                case Pattern.Grass:
                {
                    // Manchas grandes, matas en abanico con la punta clara y motas amarillas, como la referencia.
                    for (int k = 0; k < 2; k++)
                    {
                        int tx = (int)(Hash(k, 3, 30) * 29f), ty = (int)(Hash(k, 4, 30) * 29f);
                        for (int q = 0; q < 3; q++)
                        {
                            int bx = Wrap(tx + (int)(Hash(q, k, 31) * 26f)), by = Wrap(ty + (int)(Hash(k, q, 31) * 26f));
                            int dx = Wrap(x - bx), dy = Wrap(y - by);
                            if ((dx == 0 && dy <= 2) || (dx == 1 && dy == 1) || (dx == 31 && dy == 1)) return dy == 2 ? 0.5f : -0.5f;
                        }
                    }
                    if (Hash(x, y, 2) > 0.988f) return 0.5f;
                    if (Hash(x, y, 17) > 0.99f) return -0.5f;
                    if (Hash(x, y, 33) > 0.996f) return 1f;
                    return 0f;
                }
                case Pattern.Leaves:
                {
                    // Matas de hojas: cada celda se ilumina arriba a la izquierda y se oscurece abajo; huecos oscuros.
                    // Hojas sueltas: un trazo claro con su sombra debajo y algún hueco oscuro; sin rejilla,
                    // la forma la dan las matas redondas del kit y el sombreado en bandas.
                    if (Hash(x, y, 15) > 0.93f) return 0.5f;
                    if (Hash(x, Wrap(y + 1), 15) > 0.93f) return -0.25f;
                    if (Hash(x, y, 14) > 0.965f) return -0.5f;
                    float patch = Hash(x / 3, y / 3, 16);
                    return patch < 0.25f ? -0.25f : patch > 0.82f ? 0.25f : 0f;
                }
                case Pattern.Dirt:
                {
                    // Arena del camino con guijarros (sombra abajo, brillo arriba) y motas.
                    for (int k = 0; k < 9; k++)
                    {
                        int px = (int)(Hash(k, 1, 3) * 31f), py = (int)(Hash(k, 2, 3) * 31f);
                        int dx = Wrap(x - px), dy = Wrap(y - py);
                        if (dy == 0 && dx <= 1) return 0.5f;
                        if (dy == 31 && dx <= 1) return -0.5f;
                    }
                    if (Hash(x, y, 35) > 0.97f) return -0.25f;
                    if (Hash(x, y, 36) > 0.975f) return 0.5f;
                    float patch = Hash(x / 4, y / 4, 4);
                    return patch < 0.25f ? -0.25f : patch > 0.85f ? 0.25f : 0f;
                }
                case Pattern.Cobble:
                {
                    Cells(x, y, 8, 5, out float d1, out float d2, out Vector2 o, out int id);
                    if (d2 - d1 < 1.1f) return -1f;
                    float stone = (Hash(id, 1, 5) - 0.5f) * 0.5f;
                    float light = (-o.x + o.y) / 3.5f;
                    return Mathf.Clamp(stone + (light > 0.5f ? 0.5f : light < -0.6f ? -0.5f : 0f), -0.75f, 0.75f);
                }
                case Pattern.BankStones:
                {
                    // Orilla empedrada: cantos redondos sobre tierra oscura.
                    Cells(x, y, 8, 40, out float d1, out float d2, out Vector2 o, out int id);
                    if (d2 - d1 < 1.6f || d1 > 4.2f) return -1f;
                    float light = (-o.x + o.y) / 3f;
                    return (Hash(id, 2, 41) - 0.5f) * 0.4f + (light > 0.5f ? 0.75f : light < -0.5f ? -0.5f : 0f);
                }
                case Pattern.Water:
                {
                    // Azul con trazos claros horizontales, alguna chispa blanca y ondas oscuras.
                    // Olas: una cresta clara en arco (más alta en el centro), con su valle oscuro debajo.
                    int band = y / 8, row = y % 8;
                    int u = Wrap(x + (int)(Hash(band, 0, 6) * 32f)) % 16;
                    bool crest = (row == 2 && u >= 4 && u <= 9) || (row == 3 && (u == 3 || u == 10));
                    if (crest) return 0.75f;
                    if (row == 4 && u >= 4 && u <= 9) return -0.5f;
                    if (Hash(x, y, 37) > 0.988f) return 1f;
                    return Hash(x / 6, y / 4, 38) < 0.3f ? -0.25f : 0f;
                }
                case Pattern.Planks:
                {
                    // Tablas de un metro: junta oscura, canto de luz, vetas y algún nudo.
                    int row = y / 8, ly = y % 8;
                    int sx = Wrap(x + row * 11);
                    if (ly == 0) return -1f;
                    if (sx == 0) return -0.75f;
                    float board = (Hash(row, 0, 7) - 0.5f) * 0.5f;
                    if (ly == 7) return board + 0.5f;
                    int grain = (int)(Hash(row, sx / 5, 8) * 5f) + 1;
                    if (ly == grain && Hash(sx, row, 42) > 0.35f) return board - 0.5f;
                    if (Hash(x, y, 43) > 0.985f) return -0.75f;
                    return board;
                }
                case Pattern.Roof:
                {
                    // Tejas curvas: hilera de sombra arriba, cuerpo con luz y esquinas redondeadas.
                    int row = y / 6, ly = y % 6;
                    int sx = Wrap(x + (row % 2) * 3);
                    int lx = sx % 6;
                    float tile = (Hash(sx / 6, row, 9) - 0.5f) * 0.4f;
                    if (ly == 5) return -1f;
                    if (lx == 0 && ly < 5) return -0.75f;
                    if (ly == 0 && (lx == 1 || lx == 5)) return -0.75f;
                    if (ly == 4) return tile - 0.25f;
                    if (ly <= 2 && lx >= 2 && lx <= 4) return tile + 0.5f;
                    return tile;
                }
                case Pattern.Bricks:
                {
                    // Sillares de tamaños distintos con llagas oscuras y la arista de arriba clara.
                    int row = y / 7, ly = y % 7;
                    int width = 10 + (int)(Hash(row, 0, 44) * 6f);
                    int sx = Wrap(x + row * 7);
                    int lx = sx % width;
                    if (ly == 0 || lx == 0) return -1f;
                    float block = (Hash(sx / width, row, 10) - 0.5f) * 0.5f;
                    if (ly == 6) return block + 0.5f;
                    if (Hash(x, y, 11) > 0.97f) return block - 0.5f;
                    return block;
                }
                case Pattern.Bark:
                {
                    // Fibras verticales con surcos oscuros partidos.
                    int column = x / 3;
                    if (x % 3 == 0 && Hash(column, y / 5, 12) > 0.3f) return -0.75f;
                    float strip = (Hash(column, 0, 13) - 0.5f) * 0.5f;
                    return x % 3 == 1 ? strip + 0.25f : strip;
                }
                case Pattern.Plaster:
                {
                    if (Hash(x, y, 18) > 0.985f) return -0.25f;
                    if ((x == 21 && y >= 5 && y <= 9) || (y == 9 && x >= 21 && x <= 24)) return -0.5f;
                    float patch = Hash(x / 6, y / 5, 19);
                    return patch < 0.2f ? -0.25f : patch > 0.88f ? 0.25f : 0f;
                }
                case Pattern.Rock:
                {
                    Cells(x, y, 11, 22, out float d1, out float d2, out Vector2 o, out int id);
                    if (d2 - d1 < 0.8f) return -0.75f;
                    float light = (-o.x + o.y) / 5f;
                    return (Hash(id, 3, 23) - 0.5f) * 0.3f + (light > 0.4f ? 0.5f : light < -0.5f ? -0.5f : 0f);
                }
                default:
                    return 0f;
            }
        }
    }
}
