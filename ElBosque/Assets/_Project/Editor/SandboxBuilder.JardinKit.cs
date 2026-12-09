using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Piezas y materiales del Jardín del Último Atardecer (C05; concepto
    /// Art/Regions/conceptos-v1/02-jardin-ultimo-atardecer.png). Las piezas salen de los kits de Blender de
    /// Art/scripts/jardin_*.py (sobre kit_base.py), exportados a Art/Models/Jardin/*.fbx: se buscan por nombre
    /// en todos los FBX de la carpeta. Cada clave de material de Blender se traduce aquí a un material del
    /// juego (Dibujo.shader) en Materials/Jardin, con su textura pintada de Art/Textures/Jardin si existe
    /// (Art/scripts/texturas_jardin.py), su viento y, en hojas y flores, las dos caras.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string JardinModelFolder = Root + "/Art/Models/Jardin";
        const string JardinMaterialFolder = Root + "/Materials/Jardin";
        const string JardinTextureFolder = Root + "/Art/Textures/Jardin";

        enum JardinWind { None, Tree, Plant }

        class JardinMaterial
        {
            public string Name;
            public Color Color;
            /// <summary>Emisión como múltiplo del color (0 = no brilla).</summary>
            public float Emission;
            /// <summary>Láminas de una cara (hojas, pétalos, telas): se dibujan por los dos lados.</summary>
            public bool TwoSided;
            public JardinWind Wind;
            /// <summary>Textura pintada (sin extensión) y metros que cubre; pegada al objeto o a la rejilla del mundo.</summary>
            public string Tile;
            public float Meters = 2f;
            public bool ObjectSpace = true;
            /// <summary>Suelos sin juntas: mezcla desplazamientos de la textura para que no se note la repetición.</summary>
            public bool Shuffle;
            /// <summary>Manchas grandes y ráfagas de viento de la hierba.</summary>
            public bool Patches;
            /// <summary>Tinte de la textura (lineal); el color solo se usa si no hay textura.</summary>
            public Color Tint = Color.white;
            /// <summary>Tono de las caras en sombra; por defecto, el malva cálido del atardecer.</summary>
            public Color? Shade;
            /// <summary>Centro y anchura del paso de la sombra a la luz (Dibujo.shader).</summary>
            public float ShadeThreshold = 0.05f, LightWrap = 0.45f;
        }

        // Sombra del atardecer: las caras que no miran al sol quedan melocotón apagado, no grises.
        static readonly Color JardinShade = new Color(0.74f, 0.56f, 0.6f);

        // Luz del jardín en lineal (la misma cuenta que Art/scripts/texturas_jardin.py): lo que recibe una cara
        // al sol (suelos y caras de arriba) y una en sombra (las caras sur, que son las que ve la cámara). Es una
        // luz muy cálida: un material sin textura tiene que ser mucho más pálido que el color que se quiere ver.
        static readonly Vector3 JardinSunLight = new Vector3(1.484f, 0.918f, 0.556f);
        static readonly Vector3 JardinShadeLight = new Vector3(0.824f, 0.337f, 0.271f);

        /// <summary>
        /// Color de material con el que una cara en sombra (o al sol) se ve en pantalla del color dado
        /// (0–255, medido en el concepto). Con el de sombra, las caras al sol salen solas con su luz.
        /// </summary>
        static Color Seen(float r, float g, float b, bool sun = false)
        {
            Vector3 light = sun ? JardinSunLight : JardinShadeLight;
            Color target = new Color(r / 255f, g / 255f, b / 255f).linear;
            return new Color(Mathf.Min(target.r / light.x, 1f), Mathf.Min(target.g / light.y, 1f), Mathf.Min(target.b / light.z, 1f)).gamma;
        }

        static JardinMaterial JM(string name, Color color) => new JardinMaterial { Name = name, Color = color };

        static JardinMaterial Leaf(string name, Color color) =>
            new JardinMaterial { Name = name, Color = color, TwoSided = true, Wind = JardinWind.Tree, ShadeThreshold = 0.32f, LightWrap = 0.3f };

        static JardinMaterial Flower(string name, Color color) =>
            new JardinMaterial { Name = name, Color = color, TwoSided = true, Wind = JardinWind.Plant, Shade = new Color(0.8f, 0.66f, 0.74f) };

        /// <summary>Material que brilla: el color (lineal) es el de la emisión; su fondo apenas refleja.</summary>
        static JardinMaterial Glow(string name, float r, float g, float b, float emission = 1f) =>
            new JardinMaterial { Name = name, Color = new Color(r, g, b), Emission = emission };

        static JardinMaterial Tiled(string name, string tile, float meters, bool objectSpace = true) =>
            new JardinMaterial { Name = name, Color = Seen(176, 103, 80), Tile = tile, Meters = meters, ObjectSpace = objectSpace };

        // Clave del material en Blender (kit_base.MATERIALS y las que añade cada kit) → material del juego.
        // Los colores van como «lo que se ve en el concepto» (Seen) y las texturas ya vienen calibradas.
        static readonly Dictionary<string, JardinMaterial> JardinMaterials = new Dictionary<string, JardinMaterial>
        {
            // Piedra y suelos.
            // La piedra del concepto es parda y más oscura que su textura: se tiñe aquí.
            ["PiedraJardin"] = new JardinMaterial { Name = "Piedra", Color = Seen(176, 103, 80), Tile = "Piedra", Meters = 2f, Tint = new Color(0.6f, 0.66f, 0.58f) },
            // Sillares modelados uno a uno (dovelas, basas, dados): piedra sin juntas pintadas.
            ["PiedraBloque"] = new JardinMaterial { Name = "Piedra de sillar", Color = Seen(182, 106, 82), Tile = "Piedra clara", Meters = 2f, Tint = new Color(0.56f, 0.56f, 0.5f) },
            ["PiedraClara"] = new JardinMaterial { Name = "Piedra clara", Color = Seen(176, 103, 80), Tile = "Piedra clara", Meters = 2f, Tint = new Color(0.68f, 0.72f, 0.62f) },
            ["LosaJardin"] = new JardinMaterial { Name = "Losa", Color = Seen(176, 103, 80), Tile = "Losa", Meters = 2f, Tint = new Color(0.74f, 0.78f, 0.7f) },
            // La textura se calibró en sombra con una roca oscura; las del concepto reciben luz rosada de frente.
            ["Roca"] = new JardinMaterial { Name = "Roca", Color = Seen(146, 90, 81), Tile = "Roca", Meters = 3f, Tint = new Color(0.9f, 0.95f, 0.72f) },
            ["Musgo"] = Tiled("Musgo", "Musgo", 2f),
            ["Tierra"] = Tiled("Tierra", "Tierra", 2f),
            ["RelieveFlor"] = JM("Relieve de flor", Seen(200, 110, 60)),
            // Madera y metal.
            ["MaderaBanco"] = new JardinMaterial { Name = "Madera de banco", Color = Seen(140, 80, 50), Tile = "Madera", Meters = 1f, Tint = new Color(0.5f, 0.36f, 0.32f) },
            ["MarcoInvernadero"] = new JardinMaterial { Name = "Marco del invernadero", Color = Seen(132, 62, 36), Tile = "Marco", Meters = 1f, Tint = new Color(0.46f, 0.36f, 0.36f) },
            ["PuertaInvernadero"] = new JardinMaterial { Name = "Puerta del invernadero", Color = Seen(140, 80, 50), Tile = "Madera", Meters = 1f, Tint = new Color(0.5f, 0.34f, 0.3f) },
            ["Hierro"] = JM("Hierro", Seen(84, 44, 38)),
            ["Laton"] = JM("Latón", Seen(200, 130, 60)),
            ["Oro"] = Glow("Oro", 0.9f, 0.46f, 0.12f, 0.7f),
            ["Barro"] = JM("Barro", Seen(190, 95, 60)),
            ["Cuerda"] = JM("Cuerda", Seen(170, 110, 70)),
            ["Cera"] = Glow("Cera", 0.9f, 0.6f, 0.34f, 0.5f),
            ["TrazoOscuro"] = JM("Trazo oscuro", Seen(70, 35, 30)),
            // Luz y cristal (emisión en lineal: por encima de 1,1 alimenta el resplandor).
            ["LuzFarol"] = Glow("Luz de farol", 0.95f, 0.38f, 0.07f),
            ["Llama"] = Glow("Llama", 1.1f, 0.6f, 0.16f),
            ["CristalLuz"] = Glow("Cristal de luz", 0.95f, 0.44f, 0.07f),
            ["CristalRosa"] = Glow("Cristal rosa", 1.06f, 0.5f, 0.42f),
            ["Ventana"] = Glow("Ventana", 0.9f, 0.42f, 0.1f),
            ["Vidriera"] = Glow("Vidriera", 0.92f, 0.42f, 0.22f),
            // Follaje de otoño: tono del lado en sombra; la cara al sol sale naranja o amarilla por la luz.
            ["HojaRoja"] = Leaf("Hoja roja", Seen(152, 46, 36)),
            ["HojaRojaClara"] = Leaf("Hoja roja clara", Seen(198, 62, 42)),
            ["HojaNaranjaClara"] = Leaf("Hoja naranja clara", Seen(206, 92, 26)),
            ["HojaNaranja"] = Leaf("Hoja naranja", Seen(190, 74, 22)),
            ["HojaAmarilla"] = Leaf("Hoja amarilla", Seen(218, 122, 30)),
            ["HojaDorada"] = Leaf("Hoja dorada", Seen(236, 160, 58)),
            ["HojaVerde"] = Leaf("Hoja verde", Seen(84, 74, 34)),
            ["FollajeRojoSombra"] = new JardinMaterial { Name = "Follaje rojo (interior)", Color = Seen(100, 40, 32), Wind = JardinWind.Tree },
            ["FollajeNaranjaSombra"] = new JardinMaterial { Name = "Follaje naranja (interior)", Color = Seen(122, 56, 30), Wind = JardinWind.Tree },
            ["FollajeDoradoSombra"] = new JardinMaterial { Name = "Follaje dorado (interior)", Color = Seen(142, 82, 30), Wind = JardinWind.Tree },
            ["FollajeVerdeSombra"] = new JardinMaterial { Name = "Follaje verde (interior)", Color = Seen(72, 56, 26), Wind = JardinWind.Tree },
            // Troncos rojizos del concepto: la textura salió de un tronco en sombra cerrada.
            ["CortezaOtono"] = new JardinMaterial { Name = "Corteza", Color = Seen(150, 56, 36), Tile = "Corteza", Meters = 2f, Wind = JardinWind.Tree, Tint = new Color(2.3f, 1.6f, 1.5f) },
            ["Tallo"] = Flower("Tallo", Seen(112, 100, 44, sun: true)),
            ["HojaOliva"] = Flower("Hoja oliva", Seen(176, 124, 44, sun: true)),
            ["HojaLima"] = Flower("Hoja lima", Seen(160, 130, 50, sun: true)),
            // Flores.
            ["FlorRosa"] = Flower("Flor rosa", Seen(240, 120, 135, sun: true)),
            ["FlorRosaClara"] = Flower("Flor rosa clara", Seen(250, 176, 172, sun: true)),
            ["FlorMagenta"] = Flower("Flor magenta", Seen(214, 82, 112, sun: true)),
            ["FlorCoral"] = Flower("Flor coral", Seen(242, 116, 86, sun: true)),
            ["FlorCrema"] = Flower("Flor crema", Seen(250, 204, 146, sun: true)),
            ["FlorNaranja"] = Flower("Flor naranja", Seen(246, 144, 50, sun: true)),
            ["FlorAmarilla"] = Flower("Flor amarilla", Seen(250, 190, 72, sun: true)),
            ["FlorLila"] = Flower("Flor lila", Seen(236, 156, 196, sun: true)),
            // Estatuas, raíces y espíritus.
            ["EstatuaCrema"] = Tiled("Estatua", "Estatua", 2f),
            // Blancos: al sol dan (242, 178, 132) y en sombra (184, 110, 92), como la cierva y las raíces pintadas.
            ["CiervaBlanca"] = JM("Cierva blanca", new Color(0.96f, 0.87f, 0.82f)),
            ["CiervaRosa"] = JM("Cierva rosa", Seen(226, 126, 116)),
            ["RaizBlanca"] = JM("Raíz blanca", new Color(0.97f, 0.92f, 0.94f)),
            ["AstaLuz"] = Glow("Asta de luz", 1.1f, 0.74f, 0.36f),
            ["EspirituDorado"] = Glow("Espíritu dorado", 0.95f, 0.44f, 0.1f),
            // Varios.
            ["Estandarte"] = new JardinMaterial { Name = "Estandarte", Color = Seen(134, 40, 44), TwoSided = true },
            ["Nenufar"] = new JardinMaterial { Name = "Nenúfar", Color = Seen(92, 96, 50, sun: true), TwoSided = true },
            ["Loto"] = new JardinMaterial { Name = "Loto", Color = Seen(245, 140, 160, sun: true), TwoSided = true },
            ["Naranja"] = JM("Naranja", Seen(235, 125, 35)),
            // Suelos que dibuja el constructor (no vienen de Blender).
            ["Hierba"] = new JardinMaterial { Name = "Hierba", Color = Seen(165, 104, 40, sun: true), Tile = "Hierba", Meters = 8f, ObjectSpace = false, Shuffle = true, Patches = true, Tint = new Color(0.66f, 0.72f, 0.9f) },
            // Fuera del jardín, bajo los arces: el mismo césped, más oscuro y rojizo, sin ráfagas.
            ["SueloBosque"] = new JardinMaterial { Name = "Suelo del bosque", Color = Seen(110, 60, 40, sun: true), Tile = "Hierba", Meters = 8f, ObjectSpace = false, Shuffle = true, Tint = new Color(0.5f, 0.36f, 0.42f) },
            ["Sendero"] = new JardinMaterial { Name = "Sendero", Color = Seen(237, 157, 108, sun: true), Tile = "Sendero", Meters = 4f, ObjectSpace = false, Tint = new Color(1.12f, 1.02f, 1.06f) },
            ["Anillo"] = new JardinMaterial { Name = "Anillo de la fuente", Color = Seen(231, 148, 103, sun: true), Tile = "Anillo", Meters = 16f, Tint = new Color(1.12f, 1.02f, 1.06f) },
            ["Mosaico"] = new JardinMaterial { Name = "Mosaico de la terraza", Color = Seen(176, 103, 80), Tile = "Mosaico", Meters = 16f, Tint = new Color(0.94f, 0.9f, 0.8f) },
            ["Bordillo"] = new JardinMaterial { Name = "Bordillo", Color = Seen(176, 103, 80), Tile = "Piedra clara", Meters = 2f, ObjectSpace = false, Tint = new Color(0.74f, 0.76f, 0.66f) },
        };

        // Cambios de material según la pieza: en el kit las luces de los arces rojos son «HojaNaranja» y las
        // de los naranjas «HojaAmarilla», que al sol salen demasiado amarillas frente al concepto.
        static readonly (string prefix, string from, string to)[] JardinPieceMaterials =
        {
            ("Arce_Alto_Rojo", "HojaNaranja", "HojaRojaClara"), ("Arce_Bajo_Rojo", "HojaNaranja", "HojaRojaClara"),
            ("Arce_Fondo_Rojo", "HojaNaranja", "HojaRojaClara"), ("Arce_Jardin_Rojo", "HojaNaranja", "HojaRojaClara"),
            ("Arbusto_Rojo", "HojaNaranja", "HojaRojaClara"),
            ("Arce_Alto_Naranja", "HojaAmarilla", "HojaNaranjaClara"), ("Arce_Bajo_Naranja", "HojaAmarilla", "HojaNaranjaClara"),
            ("Arce_Fondo_Naranja", "HojaAmarilla", "HojaNaranjaClara"), ("Arce_Jardin_Naranja", "HojaAmarilla", "HojaNaranjaClara"),
            ("Arbusto_Naranja", "HojaAmarilla", "HojaNaranjaClara"),
        };

        static string JardinMaterialKey(string piece, string key)
        {
            foreach (var (prefix, from, to) in JardinPieceMaterials)
                if (key == from && piece.StartsWith(prefix)) return to;
            return key;
        }

        // Piezas de todos los FBX del jardín: nombre → malla y materiales de Blender.
        static Dictionary<string, (Mesh mesh, Material[] materials)> jardinPieces;
        static readonly Dictionary<string, Material> jardinMaterialCache = new Dictionary<string, Material>();
        static readonly HashSet<string> jardinMissing = new HashSet<string>();

        static void LoadJardinPieces()
        {
            jardinPieces = new Dictionary<string, (Mesh, Material[])>();
            jardinMaterialCache.Clear();
            jardinMissing.Clear();
            if (!AssetDatabase.IsValidFolder(JardinModelFolder)) return;
            foreach (string guid in AssetDatabase.FindAssets("t:Model", new[] { JardinModelFolder }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (model == null) continue;
                foreach (MeshFilter filter in model.GetComponentsInChildren<MeshFilter>(true))
                {
                    if (filter.sharedMesh == null) continue;
                    if (jardinPieces.ContainsKey(filter.name))
                        Debug.LogWarning($"[El Bosque] Jardín: la pieza «{filter.name}» está en más de un FBX; se usa la primera ({path} se ignora)");
                    else
                        jardinPieces[filter.name] = (filter.sharedMesh, filter.GetComponent<MeshRenderer>().sharedMaterials);
                }
            }
        }

        static bool HasJardinPiece(string piece)
        {
            if (jardinPieces == null) LoadJardinPieces();
            return jardinPieces.ContainsKey(piece);
        }

        /// <summary>Límites de la malla de una pieza (sin escala), o unos de 1 m si falta.</summary>
        static Bounds JardinBounds(string piece)
        {
            if (jardinPieces == null) LoadJardinPieces();
            return jardinPieces.TryGetValue(piece, out var found) ? found.mesh.bounds : new Bounds(Vector3.up * 0.5f, Vector3.one);
        }

        /// <summary>
        /// Copia una pieza del jardín (solo dibujo, sin colisión) bajo <paramref name="parent"/>. Si la pieza
        /// todavía no existe en ningún FBX, deja un objeto vacío con su nombre y lo apunta en el informe.
        /// </summary>
        static GameObject JKit(string piece, Transform parent, Vector3 position, float yaw = 0f, float scale = 1f, bool shadows = true, bool reuseMaterials = false)
        {
            if (jardinPieces == null) LoadJardinPieces();
            var go = new GameObject(piece);
            go.transform.SetParent(parent, false);
            go.transform.SetLocalPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = Vector3.one * scale;
            if (!jardinPieces.TryGetValue(piece, out var found))
            {
                jardinMissing.Add(piece);
                return go;
            }
            go.AddComponent<MeshFilter>().sharedMesh = found.mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = found.materials.Select(m => JMat(JardinMaterialKey(piece, m != null ? m.name : "PiedraJardin"), reuseMaterials)).ToArray();
            if (!shadows) renderer.shadowCastingMode = ShadowCastingMode.Off;
            return go;
        }

        /// <summary>Material del juego para una clave de Blender (o del constructor). Lo crea o lo actualiza.</summary>
        static Material JMat(string key, bool reuseExisting = false)
        {
            if (reuseExisting)
            {
                string name = key == "Agua" ? "Agua quieta" : key == "Vidrio" ? "Vidrio del invernadero" :
                    JardinMaterials.TryGetValue(key, out var source) ? source.Name : null;
                if (name != null)
                {
                    var existing = AssetDatabase.LoadAssetAtPath<Material>($"{JardinMaterialFolder}/{name}.mat");
                    if (existing) return existing;
                }
            }
            if (jardinMaterialCache.TryGetValue(key, out Material cached) && cached != null) return cached;
            // El agua y el vidrio tienen su propio sombreador (SandboxBuilder.JardinEfectos.cs).
            if (key == "Agua" || key == "Vidrio")
            {
                Material special = key == "Agua" ? JardinPondMaterial() : JardinGlassMaterial();
                jardinMaterialCache[key] = special;
                return special;
            }
            if (!JardinMaterials.TryGetValue(key, out JardinMaterial spec))
            {
                Debug.LogWarning($"[El Bosque] Jardín: material de Blender sin traducir: «{key}»");
                spec = JM(key, Color.magenta);
            }
            if (!AssetDatabase.IsValidFolder(JardinMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Jardin");
            string path = $"{JardinMaterialFolder}/{spec.Name}.mat";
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

            Texture2D tile = spec.Tile != null ? JardinTexture(spec.Tile) : null;
            material.SetTexture("_BaseMap", tile);
            // Las texturas pintadas ya traen el color del concepto; sin textura manda el color.
            material.SetColor("_BaseColor", tile != null ? spec.Tint.gamma : spec.Emission > 0f ? (spec.Color * 0.2f).gamma : spec.Color);
            material.SetFloat("_MapScale", 1f / spec.Meters);
            material.SetFloat("_MapObjectSpace", spec.ObjectSpace ? 1f : 0f);
            material.SetFloat("_TileShuffle", spec.Shuffle && tile != null ? 1f : 0f);
            material.SetColor("_ShadeColor", spec.Shade ?? JardinShade);
            material.SetFloat("_HighlightBoost", 0.1f);
            material.SetFloat("_ShadeThreshold", spec.ShadeThreshold);
            material.SetFloat("_LightWrap", spec.LightWrap);
            material.SetFloat("_PatchStrength", spec.Patches ? 1f : 0f);
            material.SetColor("_PatchDark", new Color(0.9f, 0.92f, 0.88f));
            material.SetColor("_PatchLight", new Color(1.08f, 1.03f, 0.9f));
            // La emisión es HDR: el color se da ya en lineal.
            material.SetColor("_EmissionColor", spec.Emission > 0f ? spec.Color * spec.Emission : Color.black);
            material.SetFloat("_Cull", spec.TwoSided ? (float)CullMode.Off : (float)CullMode.Back);

            // Viento (como Editor/Viento.cs): los árboles se mecen desde 1 m y de lleno a 4,5 m; las plantas
            // bajas, desde el suelo, y solo cerca de su pie (las flores de arcos y fachadas quedan quietas).
            float strength = 0f, start = 0f, full = 1f, ceiling = 1000f, radius = 1000f;
            if (spec.Wind == JardinWind.Tree) { strength = 0.065f; start = 1f; full = 4.5f; }
            else if (spec.Wind == JardinWind.Plant) { strength = 0.034f; start = 0f; full = 0.7f; ceiling = 1.3f; radius = 1f; }
            material.SetFloat("_WindStrength", strength);
            material.SetFloat("_WindStart", start);
            material.SetFloat("_WindHeight", full);
            material.SetFloat("_WindCeiling", ceiling);
            material.SetFloat("_WindRadius", radius);
            EditorUtility.SetDirty(material);
            jardinMaterialCache[key] = material;
            return material;
        }

        /// <summary>Textura pintada de Art/Textures/Jardin (trilineal, con mipmaps), o null si aún no existe.</summary>
        static Texture2D JardinTexture(string file)
        {
            string path = $"{JardinTextureFolder}/{file}.png";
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
