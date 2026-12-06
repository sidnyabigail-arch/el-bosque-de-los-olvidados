using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using ElBosque.Player;
using ElBosque.UI;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Escena de inicio: pantalla de título y cómic de apertura, que termina cargando Valdara.
    /// El cómic cuenta solo lo que se sabe fuera del bosque (la Noche Sin Cielo como leyenda) y el resumen
    /// del prólogo (§9.1: la carta, la campanilla y la advertencia de Alma). No nombra el pacto ni al
    /// Conservador: eso se descubre jugando.
    /// El guion, la maqueta de cada página y los textos están en <c>Art/Comic/apertura/paginas.json</c> (fuera del
    /// proyecto); las ilustraciones, en <c>Art/Comic/apertura/paneles/&lt;id&gt;.png</c>. Al construir se leen los dos
    /// y se copian al proyecto las imágenes que haya: para recoger imágenes nuevas basta con volver a construir.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string InicioPath = Root + "/Scenes/Inicio.unity";
        const string ComicFolder = Root + "/Data/Comics";
        /// <summary>Copias de las ilustraciones del cómic de apertura dentro del proyecto (una por id).</summary>
        const string OpeningArtFolder = Root + "/Art/Comic/Apertura";
        /// <summary>Sonidos del cómic: efecto_&lt;clave&gt;, ambiente_&lt;clave&gt;, paso_vineta y pasar_pagina (.wav u .ogg).</summary>
        const string ComicAudioFolder = Root + "/Audio/Comic";
        /// <summary>
        /// Fuentes de los rótulos (SIL Open Font License, cada familia con su OFL.txt; vienen de github.com/google/fonts):
        /// Cinzel Decorative para títulos, Alegreya (redonda) para leer, Alegreya Italic para cartas y subtítulos y
        /// Alegreya SC (versalitas) para rótulos cortos. La redonda viene de la variable Alegreya[wght].ttf, fijada en
        /// dos pesos con fontTools (varLib.instancer): Regular (400) y Medium (500).
        /// </summary>
        const string FontsFolder = UiFolder + "/Fonts";

        static string OpeningSourceFolder => Path.GetFullPath(Path.Combine(Application.dataPath, "../../Art/Comic/apertura"));

        static Font TitleFont() => LoadFont("CinzelDecorative/CinzelDecorative-Bold.ttf");
        static Font SmallCapsFont() => LoadFont("AlegreyaSC/AlegreyaSC-Medium.ttf");
        static Font ItalicFont() => LoadFont("Alegreya/Alegreya-Italic.ttf");
        /// <summary>Letra para leer textos largos (narrador y globos): redonda, en minúsculas. Medium aguanta mejor
        /// sobre las ilustraciones; si faltara, la Regular.</summary>
        static Font ReadingFont()
        {
            var medium = AssetDatabase.LoadAssetAtPath<Font>($"{FontsFolder}/Alegreya/Alegreya-Medium.ttf");
            return medium != null ? medium : LoadFont("Alegreya/Alegreya-Regular.ttf");
        }

        static Font LoadFont(string file)
        {
            var font = AssetDatabase.LoadAssetAtPath<Font>($"{FontsFolder}/{file}");
            if (font == null) Debug.LogWarning($"[El Bosque] Falta la fuente {FontsFolder}/{file}: el rótulo usará la del tema");
            return font;
        }

        [MenuItem("El Bosque/Construir Inicio (título y cómic)")]
        public static void BuildInicio()
        {
            string openingPath = BuildOpeningComic() != null ? AssetDatabase.GetAssetPath(OpeningComicAsset()) : null;

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            // La escena nueva descarga lo que no está en uso: el cómic se vuelve a cargar después de crearla.
            ComicAsset opening = openingPath != null ? AssetDatabase.LoadAssetAtPath<ComicAsset>(openingPath) : null;
            if (opening == null) Debug.LogError("[El Bosque] No se pudo cargar el cómic de apertura después de crear la escena");
            var cameraObject = new GameObject("Cámara") { tag = "MainCamera" };
            var camera = cameraObject.AddComponent<Camera>();
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = Color.black;
            camera.cullingMask = 0;
            cameraObject.AddComponent<AudioListener>();

            var systems = new GameObject("Inicio");
            var input = systems.AddComponent<PlayerInputReader>();
            SetRef(input, "actions", AssetDatabase.LoadAssetAtPath<InputActionAsset>(ControlsPath));
            var document = systems.AddComponent<UIDocument>();
            document.panelSettings = HudPanelSettings();
            var comic = systems.AddComponent<ComicView>();
            SetRef(comic, "input", input);
            SetRef(comic, "titleFont", TitleFont());
            SetRef(comic, "captionFont", ReadingFont());
            SetRef(comic, "letterFont", ItalicFont());
            SetRef(comic, "labelFont", SmallCapsFont());
            var start = systems.AddComponent<GameStartView>();
            SetRef(start, "input", input);
            SetRef(start, "comicView", comic);
            SetRef(start, "opening", opening);
            ConfigureGardenTitle(start);
            SetRef(start, "titleFont", TitleFont());

            EditorSceneManager.SaveScene(scene, InicioPath);
            RegisterScenes();
            AssetDatabase.SaveAssets();
            Debug.Log($"[El Bosque] Inicio construido en {InicioPath}");
        }

        // ---------- Cómic de apertura ----------

        // Espejo de paginas.json para JsonUtility. Las formas ([[x, y], …]) se aplanan antes de leer: JsonUtility no
        // lee listas de listas. «marco_dado» y «capa_dada» los añade la lectura para distinguir un 0 escrito de «no lo
        // dice» (sin capa = 1; sin marco = 4, o 0 si va a sangre), como en Art/scripts/comic_maqueta.py.
        [Serializable]
        class ComicJson
        {
            public bool lectura_por_encuadres;
            public float[] pagina;
            public ComicJsonPage[] paginas;
            public ComicJsonClose cierre;
        }

        [Serializable]
        class ComicJsonPage
        {
            public string titulo;
            public string tiempo;
            public string ambiente;
            public string fondo;
            public ComicJsonPanel[] vinetas;
        }

        [Serializable]
        class ComicJsonPanel
        {
            public string id;
            public float[] rect;
            public float[] foco;
            public float zoom;
            public string entrada;
            public string efecto;
            public string particulas;
            public string sonido;
            public string se_ve;
            public ComicJsonText[] textos;
            public float[] forma;
            public bool capa_dada;
            public int capa;
            public bool marco_dado;
            public float marco;
            public string color_marco;
            public float giro;
            public bool sombra;
            public bool sangre;
            public bool recorte;
            public string con;
            public float[] camara;
        }

        [Serializable]
        class ComicJsonText
        {
            public string texto;
            public float[] ancla;
            public string tipo;
            public float[] cola;
        }

        [Serializable]
        class ComicJsonClose
        {
            public string titulo;
        }

        const string OpeningComicPath = ComicFolder + "/Apertura.asset";

        static ComicAsset OpeningComicAsset() => AssetDatabase.LoadAssetAtPath<ComicAsset>(OpeningComicPath);

        static ComicAsset BuildOpeningComic()
        {
            EnsureFolder(ComicFolder);
            string path = OpeningComicPath;
            var comic = AssetDatabase.LoadAssetAtPath<ComicAsset>(path);
            if (comic == null)
            {
                comic = ScriptableObject.CreateInstance<ComicAsset>();
                AssetDatabase.CreateAsset(comic, path);
            }

            string source = OpeningSourceFolder;
            string jsonPath = Path.Combine(source, "paginas.json");
            if (!File.Exists(jsonPath))
            {
                Debug.LogError($"[El Bosque] No encuentro el guion del cómic en {jsonPath}: el cómic se queda como estaba");
                return comic;
            }
            string text = File.ReadAllText(jsonPath, Encoding.UTF8);
            text = FlattenJsonArrays(text, "forma");
            text = System.Text.RegularExpressions.Regex.Replace(text, "\"marco\"\\s*:", "\"marco_dado\": true, \"marco\":");
            text = System.Text.RegularExpressions.Regex.Replace(text, "\"capa\"\\s*:", "\"capa_dada\": true, \"capa\":");
            var data = JsonUtility.FromJson<ComicJson>(text);
            if (data?.paginas == null || data.paginas.Length == 0)
            {
                Debug.LogError($"[El Bosque] {jsonPath} no tiene páginas: el cómic se queda como estaba");
                return comic;
            }

            EnsureFolder(OpeningArtFolder);
            int images = 0, missing = 0;
            var missingSounds = new SortedSet<string>();
            var pages = new List<ComicAsset.Page>();
            foreach (ComicJsonPage jsonPage in data.paginas)
            {
                var page = new ComicAsset.Page
                {
                    title = jsonPage.titulo,
                    time = jsonPage.tiempo == "presente" ? ComicTime.Present : ComicTime.Past,
                    ambience = ComicSound("ambiente", jsonPage.ambiente, missingSounds),
                };
                if (!string.IsNullOrEmpty(jsonPage.fondo))
                {
                    if (ColorUtility.TryParseHtmlString(jsonPage.fondo, out Color background)) page.background = background;
                    else Debug.LogWarning($"[El Bosque] Cómic: color de página no válido «{jsonPage.fondo}»");
                }
                var panels = new List<ComicAsset.Panel>();
                foreach (ComicJsonPanel v in jsonPage.vinetas ?? Array.Empty<ComicJsonPanel>())
                {
                    var panel = new ComicAsset.Panel
                    {
                        id = v.id,
                        rect = ToRect(v.rect),
                        note = v.se_ve,
                        focus = v.foco != null && v.foco.Length >= 2 ? new Vector2(v.foco[0], v.foco[1]) : new Vector2(0.5f, 0.5f),
                        zoom = v.zoom > 0f ? Mathf.Max(1f, v.zoom) : 1f,
                        entrance = ComicEntranceOf(v.entrada, v.id),
                        motion = ComicMotionOf(v.efecto, v.id),
                        particles = ComicParticlesOf(v.particulas, v.id),
                        sound = ComicSound("efecto", v.sonido, missingSounds),
                        layer = v.capa_dada ? v.capa : 1,
                        rotation = v.giro,
                        shadow = v.sombra,
                        bleed = v.sangre,
                        cutout = v.recorte,
                        with = v.con,
                        camera = v.camara != null && v.camara.Length >= 4 ? ToRect(v.camara) : Rect.zero,
                    };
                    panel.frameWidth = v.marco_dado ? Mathf.Max(0f, v.marco) : v.sangre ? 0f : 4f;
                    if (!string.IsNullOrEmpty(v.color_marco))
                    {
                        if (ColorUtility.TryParseHtmlString(v.color_marco, out Color frame)) panel.frameColor = frame;
                        else Debug.LogWarning($"[El Bosque] Cómic: color de marco no válido «{v.color_marco}» en {v.id}");
                    }
                    if (v.forma != null && v.forma.Length >= 6)
                    {
                        panel.shape = new Vector2[v.forma.Length / 2];
                        for (int i = 0; i < panel.shape.Length; i++) panel.shape[i] = new Vector2(v.forma[2 * i], v.forma[2 * i + 1]);
                    }
                    var captions = new List<ComicAsset.Caption>();
                    foreach (ComicJsonText t in v.textos ?? Array.Empty<ComicJsonText>())
                    {
                        if (string.IsNullOrWhiteSpace(t.texto)) continue;
                        captions.Add(new ComicAsset.Caption
                        {
                            text = t.texto,
                            anchor = t.ancla != null && t.ancla.Length >= 2 ? new Vector2(t.ancla[0], t.ancla[1]) : new Vector2(0.05f, 0.05f),
                            kind = t.tipo == "carta" ? ComicCaptionKind.Letter
                                : t.tipo == "globo" ? ComicCaptionKind.Speech
                                : t.tipo == "pensamiento" ? ComicCaptionKind.Thought
                                : ComicCaptionKind.Narrator,
                            tail = t.cola != null && t.cola.Length >= 2 ? new Vector2(t.cola[0], t.cola[1]) : Vector2.zero,
                            hasTail = t.cola != null && t.cola.Length >= 2,
                        });
                    }
                    panel.captions = captions.ToArray();
                    panel.image = ImportComicImage(source, v.id, v.recorte);
                    if (panel.image != null) images++;
                    else missing++;
                    panels.Add(panel);
                }
                page.panels = panels.ToArray();
                pages.Add(page);
            }

            comic.pageSize = data.pagina != null && data.pagina.Length >= 2 ? new Vector2(data.pagina[0], data.pagina[1]) : new Vector2(1000f, 1500f);
            comic.lecturaPorEncuadres = data.lectura_por_encuadres;
            comic.pages = pages.ToArray();
            comic.closingTitle = data.cierre?.titulo ?? "";
            comic.travelSound = ComicSound("", "paso_vineta", missingSounds);
            comic.pageSound = ComicSound("", "pasar_pagina", missingSounds);
            EditorUtility.SetDirty(comic);
            AssetDatabase.SaveAssets();
            if (missingSounds.Count > 0) Debug.LogWarning($"[El Bosque] Cómic: sin sonido para {string.Join(", ", missingSounds)} (sonarán en silencio)");
            Debug.Log($"[El Bosque] Cómic de apertura: {pages.Count} páginas, {comic.PanelCount} viñetas, {images} imágenes, {missing} provisionales");
            return comic;
        }

        static Rect ToRect(float[] values) =>
            values != null && values.Length >= 4 ? new Rect(values[0], values[1], values[2], values[3]) : new Rect(0f, 0f, 100f, 100f);

        static ComicEntrance ComicEntranceOf(string value, string id)
        {
            switch (value)
            {
                case null:
                case "":
                case "fundido": return ComicEntrance.Fade;
                case "deslizar_izquierda": return ComicEntrance.SlideLeft;
                case "deslizar_derecha": return ComicEntrance.SlideRight;
                case "deslizar_arriba": return ComicEntrance.SlideUp;
                case "golpe": return ComicEntrance.Slam;
                default:
                    Debug.LogWarning($"[El Bosque] Cómic: entrada desconocida «{value}» en {id}; uso fundido");
                    return ComicEntrance.Fade;
            }
        }

        static ComicMotion ComicMotionOf(string value, string id)
        {
            switch (value)
            {
                case null:
                case "":
                case "ninguno": return ComicMotion.None;
                case "acercar": return ComicMotion.PushIn;
                case "deriva": return ComicMotion.Drift;
                case "temblor": return ComicMotion.Shake;
                default:
                    Debug.LogWarning($"[El Bosque] Cómic: efecto desconocido «{value}» en {id}; sin efecto");
                    return ComicMotion.None;
            }
        }

        static ComicParticleKind ComicParticlesOf(string value, string id)
        {
            switch (value)
            {
                case null:
                case "":
                case "ninguna": return ComicParticleKind.None;
                case "ascuas": return ComicParticleKind.Embers;
                case "motas": return ComicParticleKind.Motes;
                case "lluvia": return ComicParticleKind.Rain;
                default:
                    Debug.LogWarning($"[El Bosque] Cómic: partículas desconocidas «{value}» en {id}; sin partículas");
                    return ComicParticleKind.None;
            }
        }

        /// <summary>Clip de <see cref="ComicAudioFolder"/> (<c>prefijo_clave</c>, .wav u .ogg). Una clave sin clip
        /// no es un error: se apunta y la viñeta suena en silencio.</summary>
        static AudioClip ComicSound(string prefix, string key, ISet<string> missing)
        {
            if (string.IsNullOrEmpty(key)) return null;
            string name = string.IsNullOrEmpty(prefix) ? key : $"{prefix}_{key}";
            foreach (string extension in new[] { ".wav", ".ogg" })
            {
                var clip = AssetDatabase.LoadAssetAtPath<AudioClip>($"{ComicAudioFolder}/{name}{extension}");
                if (clip != null) return clip;
            }
            missing.Add(name);
            return null;
        }

        /// <summary>Copia (si falta o cambió) la ilustración de la viñeta al proyecto y la deja con los ajustes de
        /// importación del cómic. Devuelve null si todavía no hay imagen.</summary>
        static Texture2D ImportComicImage(string sourceFolder, string id, bool cutout)
        {
            if (string.IsNullOrEmpty(id)) return null;
            string source = Path.Combine(sourceFolder, "paneles", id + ".png");
            string asset = $"{OpeningArtFolder}/{id}.png";
            string copy = Path.GetFullPath(Path.Combine(Application.dataPath, "..", asset));
            if (!File.Exists(source))
            {
                // Sin imagen de origen se usa la copia que hubiera (por si se movieron las fuentes).
                return AssetDatabase.LoadAssetAtPath<Texture2D>(asset);
            }
            if (!File.Exists(copy) || !SameBytes(source, copy))
            {
                File.Copy(source, copy, true);
                AssetDatabase.ImportAsset(asset, ImportAssetOptions.ForceUpdate);
            }
            if (AssetImporter.GetAtPath(asset) is TextureImporter importer && ConfigureComicImporter(importer, cutout)) importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(asset);
        }

        /// <summary>Pinturas grandes vistas de cerca y de lejos: sRGB, con mipmaps trilineales (la página entera las
        /// reduce mucho), compresión de alta calidad (BC7), hasta 2048 y sin redimensionar a potencias de dos.</summary>
        static bool ConfigureComicImporter(TextureImporter importer, bool cutout)
        {
            bool changed = false;
            void Set<T>(T now, T wanted, Action<T> assign)
            {
                if (EqualityComparer<T>.Default.Equals(now, wanted)) return;
                assign(wanted);
                changed = true;
            }
            Set(importer.textureType, TextureImporterType.Default, v => importer.textureType = v);
            Set(importer.sRGBTexture, true, v => importer.sRGBTexture = v);
            Set(importer.alphaSource, TextureImporterAlphaSource.FromInput, v => importer.alphaSource = v);
            Set(importer.alphaIsTransparency, cutout, v => importer.alphaIsTransparency = v);
            Set(importer.mipmapEnabled, true, v => importer.mipmapEnabled = v);
            Set(importer.filterMode, FilterMode.Trilinear, v => importer.filterMode = v);
            Set(importer.anisoLevel, 2, v => importer.anisoLevel = v);
            Set(importer.wrapMode, TextureWrapMode.Clamp, v => importer.wrapMode = v);
            Set(importer.npotScale, TextureImporterNPOTScale.None, v => importer.npotScale = v);
            Set(importer.maxTextureSize, 2048, v => importer.maxTextureSize = v);
            Set(importer.textureCompression, TextureImporterCompression.CompressedHQ, v => importer.textureCompression = v);
            Set(importer.isReadable, false, v => importer.isReadable = v);
            return changed;
        }

        static bool SameBytes(string a, string b)
        {
            var infoA = new FileInfo(a);
            var infoB = new FileInfo(b);
            if (infoA.Length != infoB.Length) return false;
            byte[] bytesA = File.ReadAllBytes(a);
            byte[] bytesB = File.ReadAllBytes(b);
            for (int i = 0; i < bytesA.Length; i++)
            {
                if (bytesA[i] != bytesB[i]) return false;
            }
            return true;
        }

        static void EnsureFolder(string folder)
        {
            if (AssetDatabase.IsValidFolder(folder)) return;
            string parent = Path.GetDirectoryName(folder)?.Replace('\\', '/');
            if (!string.IsNullOrEmpty(parent)) EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(folder));
        }

        /// <summary>Quita los corchetes interiores de la lista que sigue a <paramref name="key"/>: [[1, 2], [3, 4]]
        /// pasa a [1, 2, 3, 4], que JsonUtility sí lee como float[].</summary>
        static string FlattenJsonArrays(string json, string key)
        {
            string token = "\"" + key + "\"";
            var result = new StringBuilder(json.Length);
            int index = 0;
            while (true)
            {
                int found = json.IndexOf(token, index, StringComparison.Ordinal);
                if (found < 0) break;
                int open = found + token.Length;
                while (open < json.Length && (char.IsWhiteSpace(json[open]) || json[open] == ':')) open++;
                if (open >= json.Length || json[open] != '[')
                {
                    result.Append(json, index, open - index);
                    index = open;
                    continue;
                }
                result.Append(json, index, open - index);
                result.Append('[');
                int depth = 0;
                int end = open;
                for (; end < json.Length; end++)
                {
                    char c = json[end];
                    if (c == '[') depth++;
                    else if (c == ']')
                    {
                        depth--;
                        if (depth == 0) break;
                    }
                    else result.Append(c);
                }
                result.Append(']');
                index = Math.Min(json.Length, end + 1);
            }
            result.Append(json, index, json.Length - index);
            return result.ToString();
        }
    }
}
