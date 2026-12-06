using System.Runtime.CompilerServices;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>
    /// Barras negras y subtítulos de los cortos (<see cref="Mission.Cutscene"/>), con las fuentes y el aspecto de los
    /// rótulos de la bienvenida (VillageFlyover): nombre en versalitas doradas y texto en cursiva crema sobre un halo
    /// oscuro. Va detrás de los demás elementos del HUD, así que el aviso «Omitir» (HudView) se ve encima de la barra de
    /// abajo; los subtítulos quedan justo por encima de esa barra para no pisarlo.
    /// </summary>
    public sealed class CutsceneOverlay
    {
        /// <summary>Alto de cada barra: deja la imagen en 2,39:1 sobre una pantalla de 16:9.</summary>
        const float BarPercent = 12.8f;
        const float LineFadeSeconds = 0.18f;

        static readonly Color Cream = new Color(0.99f, 0.95f, 0.86f);
        static readonly Color Gold = new Color(0.97f, 0.86f, 0.6f);
        static readonly Color Halo = new Color(0.02f, 0.03f, 0.03f, 0.74f);
        static readonly TextShadow Shadow = new TextShadow { offset = new Vector2(0f, 2f), blurRadius = 10f, color = new Color(0f, 0f, 0f, 1f) };
        // Uno por HUD; al recargar la escena el HUD viejo se va con el suyo.
        static readonly ConditionalWeakTable<VisualElement, CutsceneOverlay> existing = new ConditionalWeakTable<VisualElement, CutsceneOverlay>();
        static Texture2D glow;

        readonly VisualElement root;
        readonly VisualElement topBar;
        readonly VisualElement bottomBar;
        readonly VisualElement lineBlock;
        readonly VisualElement shade;
        readonly Label nameLabel;
        readonly Label textLabel;
        bool lineShown;
        float lineOpacity;

        /// <summary>El de ese HUD: se crea la primera vez y lo comparten todos los cortos de la escena.</summary>
        public static CutsceneOverlay For(VisualElement hud, Font nameFont, Font textFont)
        {
            if (existing.TryGetValue(hud, out CutsceneOverlay overlay) && overlay.root.parent == hud) return overlay;
            existing.Remove(hud);
            overlay = new CutsceneOverlay(hud, nameFont, textFont);
            existing.Add(hud, overlay);
            return overlay;
        }

        CutsceneOverlay(VisualElement hud, Font nameFont, Font textFont)
        {
            root = new VisualElement { name = "corto", pickingMode = PickingMode.Ignore };
            root.style.position = Position.Absolute;
            root.style.left = root.style.right = root.style.top = root.style.bottom = 0f;
            hud.Insert(0, root);

            topBar = Bar();
            topBar.style.top = 0f;
            root.Add(topBar);
            bottomBar = Bar();
            bottomBar.style.bottom = 0f;
            root.Add(bottomBar);

            var row = new VisualElement { pickingMode = PickingMode.Ignore };
            row.style.position = Position.Absolute;
            row.style.left = row.style.right = 0f;
            row.style.bottom = Length.Percent(BarPercent + 1.2f);
            row.style.alignItems = Align.Center;
            root.Add(row);

            lineBlock = new VisualElement { pickingMode = PickingMode.Ignore };
            lineBlock.style.alignItems = Align.Center;
            lineBlock.style.maxWidth = Length.Percent(72f);
            lineBlock.style.paddingLeft = lineBlock.style.paddingRight = 110f;
            lineBlock.style.paddingTop = 26f;
            lineBlock.style.paddingBottom = 32f;
            lineBlock.style.backgroundImage = new StyleBackground(Glow());
            lineBlock.style.backgroundSize = new BackgroundSize(Length.Percent(100f), Length.Percent(100f));
            lineBlock.style.unityBackgroundImageTintColor = Halo;
            row.Add(lineBlock);

            nameLabel = Text(nameFont, 32, Gold, 4f, 0.6f);
            lineBlock.Add(nameLabel);
            textLabel = Text(textFont, 44, Cream, 0.8f, 1.2f);
            textLabel.style.whiteSpace = WhiteSpace.Normal;
            lineBlock.Add(textLabel);

            shade = new VisualElement { pickingMode = PickingMode.Ignore };
            shade.style.position = Position.Absolute;
            shade.style.left = shade.style.right = shade.style.top = shade.style.bottom = 0f;
            shade.style.backgroundColor = Color.black;
            root.Add(shade);
            Hide();
        }

        public void Show()
        {
            root.style.display = DisplayStyle.Flex;
            lineShown = false;
            lineOpacity = 0f;
            lineBlock.style.opacity = 0f;
            Bars = 0f;
            Shade = 0f;
        }

        public void Hide() => root.style.display = DisplayStyle.None;

        /// <summary>Cuánto han entrado las barras: 0 fuera, 1 del todo.</summary>
        public float Bars
        {
            set
            {
                Length height = Length.Percent(BarPercent * Mathf.Clamp01(value));
                topBar.style.height = height;
                bottomBar.style.height = height;
            }
        }

        /// <summary>Fundido a negro al omitir: 0 se ve todo, 1 negro.</summary>
        public float Shade { set => shade.style.opacity = Mathf.Clamp01(value); }

        public void ShowLine(string speaker, string text)
        {
            nameLabel.text = speaker ?? "";
            nameLabel.style.display = string.IsNullOrEmpty(speaker) ? DisplayStyle.None : DisplayStyle.Flex;
            textLabel.text = text ?? "";
            // Cada línea entra con su fundido, también si llega pegada a la anterior.
            lineOpacity = 0f;
            lineShown = true;
        }

        public void HideLine(bool immediately = false)
        {
            lineShown = false;
            if (!immediately) return;
            lineOpacity = 0f;
            lineBlock.style.opacity = 0f;
        }

        public void Tick(float deltaTime)
        {
            lineOpacity = Mathf.MoveTowards(lineOpacity, lineShown ? 1f : 0f, deltaTime / LineFadeSeconds);
            lineBlock.style.opacity = lineOpacity;
        }

        static VisualElement Bar()
        {
            var bar = new VisualElement { pickingMode = PickingMode.Ignore };
            bar.style.position = Position.Absolute;
            bar.style.left = bar.style.right = 0f;
            bar.style.backgroundColor = Color.black;
            return bar;
        }

        static Label Text(Font font, int size, Color color, float spacing, float outline)
        {
            var label = new Label { pickingMode = PickingMode.Ignore };
            if (font != null) label.style.unityFontDefinition = FontDefinition.FromFont(font);
            label.style.fontSize = size;
            label.style.unityFontStyleAndWeight = FontStyle.Normal;
            label.style.color = color;
            label.style.letterSpacing = spacing;
            label.style.unityTextAlign = TextAnchor.MiddleCenter;
            label.style.marginLeft = label.style.marginRight = label.style.marginTop = label.style.marginBottom = 0f;
            label.style.paddingLeft = label.style.paddingRight = label.style.paddingTop = label.style.paddingBottom = 0f;
            label.style.textShadow = Shadow;
            label.style.unityTextOutlineWidth = outline;
            label.style.unityTextOutlineColor = new Color(0.03f, 0.02f, 0.02f, 0.92f);
            return label;
        }

        /// <summary>Mancha blanca de bordes difusos (como el halo de los rótulos de la bienvenida), que se tiñe de oscuro.</summary>
        static Texture2D Glow()
        {
            if (glow != null) return glow;
            const int w = 128, h = 64;
            glow = new Texture2D(w, h, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
            var pixels = new Color32[w * h];
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    float dx = (x + 0.5f) / w * 2f - 1f, dy = (y + 0.5f) / h * 2f - 1f;
                    float k = Mathf.Clamp01((Mathf.Sqrt(dx * dx + dy * dy) - 0.5f) / 0.5f);
                    pixels[y * w + x] = new Color32(255, 255, 255, (byte)((1f - k * k * (3f - 2f * k)) * 255f));
                }
            glow.SetPixels32(pixels);
            glow.Apply();
            return glow;
        }
    }
}
