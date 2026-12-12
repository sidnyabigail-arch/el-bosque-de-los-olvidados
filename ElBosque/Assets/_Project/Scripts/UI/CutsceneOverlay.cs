using System.Runtime.CompilerServices;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    internal static class DialoguePortraits
    {
        internal static string Key(string name)
        {
            switch (name)
            {
                case "Tú": case "Gato": case "Protagonista": return "gato";
                case "Mora": return "mora";
                case "Pip": return "pip";
                case "Elio": return "elio";
                case "Brumo": return "brumo";
                case "Lira": return "lira";
                default: return null;
            }
        }

        internal static Texture2D Load(string name, bool mini = false)
        {
            string key = Key(name);
            return key == null ? null : Resources.Load<Texture2D>("DialogPortraits/" + key + (mini ? "_mini" : ""));
        }

        internal static VisualElement Header(Label label, float size)
        {
            var row = new VisualElement { pickingMode = PickingMode.Ignore };
            row.style.flexDirection = FlexDirection.Row;
            row.style.alignItems = Align.Center;
            var parent = label.parent;
            int index = parent.IndexOf(label);
            label.RemoveFromHierarchy();
            parent.Insert(index, row);
            var portrait = new VisualElement { name = "speakerPortrait", pickingMode = PickingMode.Ignore };
            portrait.style.width = portrait.style.height = size;
            portrait.style.marginRight = 10;
            portrait.style.backgroundSize = new BackgroundSize(BackgroundSizeType.Contain);
            row.Add(portrait);
            row.Add(label);
            return row;
        }

        internal static void SetHeader(VisualElement header, Label label, string name, string portraitName = null)
        {
            label.text = name ?? "";
            var portrait = header.Q("speakerPortrait");
            var image = Load(portraitName ?? name);
            portrait.style.display = image != null ? DisplayStyle.Flex : DisplayStyle.None;
            portrait.style.backgroundImage = image != null ? new StyleBackground(image) : StyleKeyword.None;
            header.style.display = string.IsNullOrEmpty(name) ? DisplayStyle.None : DisplayStyle.Flex;
        }

        // Solo los marcadores explícitos se interpretan; los demás corchetes son texto normal.
        internal static void SetText(Label label, VisualElement flow, string text, bool centered)
        {
            text = text ?? "";
            flow.Clear();
            bool hasMentions = text.Contains("[Elio]") || text.Contains("[Pip]");
            label.text = hasMentions ? "" : text;
            label.style.display = hasMentions || text.Length == 0 ? DisplayStyle.None : DisplayStyle.Flex;
            flow.style.display = hasMentions ? DisplayStyle.Flex : DisplayStyle.None;
            if (!hasMentions) return;
            foreach (Match match in Regex.Matches(text, @"\[(?:Elio|Pip)\][.,;:!?…]*|[^\s\[]+|\[(?!Elio\]|Pip\])|\s+"))
            {
                string part = match.Value;
                bool mention = part.StartsWith("[Elio]") || part.StartsWith("[Pip]");
                if (mention)
                {
                    int end = part.IndexOf(']');
                    string name = part.Substring(1, end - 1);
                    var chip = new VisualElement { pickingMode = PickingMode.Ignore };
                    chip.style.flexDirection = FlexDirection.Row;
                    chip.style.alignItems = Align.Center;
                    var icon = Load(name, true);
                    if (icon != null && !ElBosque.Vfx.Vfx.ReducedMotion)
                    {
                        var image = new VisualElement { pickingMode = PickingMode.Ignore };
                        image.style.width = image.style.height = centered ? 50f : 44f;
                        image.style.marginRight = 3f;
                        image.style.backgroundImage = new StyleBackground(icon);
                        image.style.backgroundSize = new BackgroundSize(BackgroundSizeType.Contain);
                        chip.Add(image);
                    }
                    chip.Add(TextPart(label, name + part.Substring(end + 1), centered));
                    flow.Add(chip);
                }
                else if (part.Contains("\n"))
                {
                    var breakLine = new VisualElement { pickingMode = PickingMode.Ignore };
                    breakLine.style.width = Length.Percent(100);
                    flow.Add(breakLine);
                }
                else flow.Add(TextPart(label, part.Replace(' ', '\u00a0'), centered));
            }
        }

        internal static VisualElement TextFlow(Label label, bool centered)
        {
            var flow = new VisualElement { pickingMode = PickingMode.Ignore };
            flow.style.flexDirection = FlexDirection.Row;
            flow.style.flexWrap = Wrap.Wrap;
            flow.style.justifyContent = centered ? Justify.Center : Justify.FlexStart;
            flow.style.width = Length.Percent(100);
            label.parent.Insert(label.parent.IndexOf(label) + 1, flow);
            return flow;
        }

        static Label TextPart(Label source, string text, bool centered)
        {
            var part = new Label(text) { pickingMode = PickingMode.Ignore };
            foreach (string cls in source.GetClasses()) part.AddToClassList(cls);
            if (centered)
            {
                part.style.unityFontDefinition = source.style.unityFontDefinition;
                part.style.fontSize = source.style.fontSize;
                part.style.color = source.style.color;
                part.style.letterSpacing = source.style.letterSpacing;
                part.style.textShadow = source.style.textShadow;
                part.style.unityTextOutlineWidth = source.style.unityTextOutlineWidth;
                part.style.unityTextOutlineColor = source.style.unityTextOutlineColor;
            }
            part.style.whiteSpace = WhiteSpace.NoWrap;
            part.style.marginLeft = part.style.marginRight = part.style.marginTop = part.style.marginBottom = 0;
            part.style.paddingLeft = part.style.paddingRight = part.style.paddingTop = part.style.paddingBottom = 0;
            return part;
        }
    }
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
        readonly VisualElement nameHeader;
        readonly Label textLabel;
        readonly VisualElement textFlow;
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
            nameHeader = DialoguePortraits.Header(nameLabel, 48f);
            textLabel = Text(textFont, 44, Cream, 0.8f, 1.2f);
            textLabel.style.whiteSpace = WhiteSpace.Normal;
            lineBlock.Add(textLabel);
            textFlow = DialoguePortraits.TextFlow(textLabel, true);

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
            DialoguePortraits.SetHeader(nameHeader, nameLabel, speaker);
            DialoguePortraits.SetText(textLabel, textFlow, text, true);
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
