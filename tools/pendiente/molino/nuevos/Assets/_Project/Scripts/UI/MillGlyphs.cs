using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>
    /// Símbolos del soporte del molino dibujados a trazo (C03.03–C03.04): cada uno se reconoce por su forma, sin color
    /// (§13.2, accesibilidad). Los del mundo, con las mismas siluetas, los hace el constructor con piezas sueltas.
    /// </summary>
    public static class MillGlyphs
    {
        /// <summary>Dibuja <paramref name="glyph"/> centrado en <paramref name="c"/>; <paramref name="r"/> es medio alto. Y crece hacia abajo.</summary>
        public static void Draw(Painter2D painter, string glyph, Vector2 c, float r, Color ink)
        {
            painter.strokeColor = ink;
            painter.fillColor = ink;
            painter.lineWidth = Mathf.Max(1.5f, r * 0.11f);
            painter.lineJoin = LineJoin.Round;
            painter.lineCap = LineCap.Round;
            Vector2 P(float x, float y) => c + new Vector2(x, y) * r;
            switch (glyph)
            {
                case "rueda":
                    Circle(painter, c, r * 0.82f, false);
                    for (int i = 0; i < 4; i++)
                    {
                        float a = i * Mathf.PI / 4f;
                        Line(painter, c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * (r * 0.82f), c - new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * (r * 0.82f));
                    }
                    Circle(painter, c, r * 0.16f, true);
                    // Palas.
                    for (int i = 0; i < 8; i++)
                    {
                        float a = i * Mathf.PI / 4f;
                        var d = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
                        Line(painter, c + d * (r * 0.82f), c + d * r);
                    }
                    break;
                case "gota":
                    painter.BeginPath();
                    painter.MoveTo(P(0f, -0.95f));
                    painter.BezierCurveTo(P(0.18f, -0.5f), P(0.62f, -0.1f), P(0.62f, 0.32f));
                    painter.BezierCurveTo(P(0.62f, 0.7f), P(0.34f, 0.92f), P(0f, 0.92f));
                    painter.BezierCurveTo(P(-0.34f, 0.92f), P(-0.62f, 0.7f), P(-0.62f, 0.32f));
                    painter.BezierCurveTo(P(-0.62f, -0.1f), P(-0.18f, -0.5f), P(0f, -0.95f));
                    painter.ClosePath();
                    painter.Stroke();
                    // Brillo.
                    painter.BeginPath();
                    painter.MoveTo(P(-0.3f, 0.35f));
                    painter.BezierCurveTo(P(-0.3f, 0.55f), P(-0.18f, 0.66f), P(-0.02f, 0.66f));
                    painter.Stroke();
                    break;
                case "casa":
                    painter.BeginPath();
                    painter.MoveTo(P(-0.9f, -0.02f));
                    painter.LineTo(P(0f, -0.88f));
                    painter.LineTo(P(0.9f, -0.02f));
                    painter.Stroke();
                    painter.BeginPath();
                    painter.MoveTo(P(-0.64f, -0.2f));
                    painter.LineTo(P(-0.64f, 0.85f));
                    painter.LineTo(P(0.64f, 0.85f));
                    painter.LineTo(P(0.64f, -0.2f));
                    painter.Stroke();
                    painter.BeginPath();
                    painter.MoveTo(P(-0.18f, 0.85f));
                    painter.LineTo(P(-0.18f, 0.3f));
                    painter.LineTo(P(0.18f, 0.3f));
                    painter.LineTo(P(0.18f, 0.85f));
                    painter.Stroke();
                    break;
                case "lazo":
                    foreach (float side in new[] { -1f, 1f })
                    {
                        painter.BeginPath();
                        painter.MoveTo(P(0f, -0.1f));
                        painter.BezierCurveTo(P(side * 0.35f, -0.85f), P(side * 1.05f, -0.75f), P(side * 0.92f, -0.1f));
                        painter.BezierCurveTo(P(side * 0.85f, 0.35f), P(side * 0.35f, 0.25f), P(0f, -0.1f));
                        painter.Stroke();
                        painter.BeginPath();
                        painter.MoveTo(P(side * 0.04f, 0f));
                        painter.BezierCurveTo(P(side * 0.12f, 0.4f), P(side * 0.3f, 0.65f), P(side * 0.52f, 0.9f));
                        painter.Stroke();
                    }
                    Circle(painter, P(0f, -0.06f), r * 0.17f, true);
                    break;
                case "campana":
                    painter.BeginPath();
                    painter.MoveTo(P(-0.72f, 0.5f));
                    painter.BezierCurveTo(P(-0.42f, 0.2f), P(-0.55f, -0.62f), P(0f, -0.66f));
                    painter.BezierCurveTo(P(0.55f, -0.62f), P(0.42f, 0.2f), P(0.72f, 0.5f));
                    painter.ClosePath();
                    painter.Stroke();
                    Circle(painter, P(0f, 0.72f), r * 0.14f, true);
                    Circle(painter, P(0f, -0.8f), r * 0.12f, false);
                    break;
            }
        }

        static void Line(Painter2D painter, Vector2 a, Vector2 b)
        {
            painter.BeginPath();
            painter.MoveTo(a);
            painter.LineTo(b);
            painter.Stroke();
        }

        static void Circle(Painter2D painter, Vector2 c, float radius, bool fill)
        {
            painter.BeginPath();
            painter.Arc(c, radius, 0f, 360f);
            painter.ClosePath();
            if (fill) painter.Fill();
            else painter.Stroke();
        }
    }

    /// <summary>
    /// Diagrama de una hoja: los símbolos en fila, numerados, unidos por un trazo y con su rótulo debajo. Es la versión
    /// ampliada y legible de lo que se ve en el papel (C03.03: «ampliar la información sin exigir precisión milimétrica»).
    /// </summary>
    public class GlyphDiagram : VisualElement
    {
        static readonly Color Ink = new Color32(0xF3, 0xEA, 0xD7, 0xFF);
        static readonly Color Honey = new Color32(0xF2, 0xB8, 0x4B, 0xFF);
        static readonly Color Plate = new Color(1f, 1f, 1f, 0.06f);
        const float CellHeight = 128f;

        readonly List<string> glyphs = new List<string>();
        readonly VisualElement drawing;
        readonly VisualElement captions;

        public GlyphDiagram()
        {
            pickingMode = PickingMode.Ignore;
            style.marginTop = 18f;
            drawing = new VisualElement { pickingMode = PickingMode.Ignore };
            drawing.style.height = CellHeight;
            drawing.generateVisualContent += Draw;
            Add(drawing);
            captions = new VisualElement { pickingMode = PickingMode.Ignore };
            captions.style.flexDirection = FlexDirection.Row;
            captions.style.marginTop = 6f;
            Add(captions);
            style.display = DisplayStyle.None;
        }

        /// <summary>Los símbolos y sus rótulos; sin símbolos, el diagrama no ocupa sitio.</summary>
        public void Show(IReadOnlyList<string> symbols, IReadOnlyList<string> labels)
        {
            glyphs.Clear();
            glyphs.AddRange(symbols);
            captions.Clear();
            for (int i = 0; i < glyphs.Count; i++)
            {
                var caption = new Label(i < labels.Count ? labels[i] : "") { pickingMode = PickingMode.Ignore };
                caption.style.flexGrow = 1f;
                caption.style.flexBasis = 0f;
                caption.style.fontSize = 24f;
                caption.style.whiteSpace = WhiteSpace.Normal;
                caption.style.unityTextAlign = TextAnchor.UpperCenter;
                caption.style.color = Ink;
                captions.Add(caption);
            }
            style.display = glyphs.Count > 0 ? DisplayStyle.Flex : DisplayStyle.None;
            drawing.MarkDirtyRepaint();
        }

        void Draw(MeshGenerationContext context)
        {
            float w = drawing.contentRect.width, h = drawing.contentRect.height;
            if (glyphs.Count == 0 || float.IsNaN(w) || w < 1f || h < 1f) return;
            Painter2D painter = context.painter2D;
            float cell = w / glyphs.Count;
            float radius = Mathf.Min(h, cell) * 0.46f;

            painter.strokeColor = new Color(Honey.r, Honey.g, Honey.b, 0.7f);
            painter.lineWidth = 3f;
            for (int i = 1; i < glyphs.Count; i++)
            {
                painter.BeginPath();
                painter.MoveTo(new Vector2((i - 0.5f) * cell + radius, h * 0.5f));
                painter.LineTo(new Vector2((i + 0.5f) * cell - radius, h * 0.5f));
                painter.Stroke();
            }
            for (int i = 0; i < glyphs.Count; i++)
            {
                var center = new Vector2((i + 0.5f) * cell, h * 0.5f);
                painter.fillColor = Plate;
                painter.strokeColor = Honey;
                painter.lineWidth = 2.5f;
                painter.BeginPath();
                painter.Arc(center, radius, 0f, 360f);
                painter.ClosePath();
                painter.Fill();
                painter.Stroke();
                MillGlyphs.Draw(painter, glyphs[i], center, radius * 0.58f, Ink);
            }
        }
    }
}
