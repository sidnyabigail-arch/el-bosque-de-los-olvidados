using UnityEngine;

namespace ElBosque.Vfx
{
    /// <summary>Celdas del atlas de formas (4 × 4, la 0 arriba a la izquierda, como las cuenta Texture Sheet Animation).</summary>
    public enum VfxShape
    {
        /// <summary>Disco de campo lineal (contorno a la mitad del radio de la celda): con suavidad 1, un resplandor redondo; sin ella, un disco duro.</summary>
        Disco = 0,
        /// <summary>Voluta de polvo de cuatro lóbulos, luz arriba a la izquierda.</summary>
        Voluta = 1,
        /// <summary>Otra voluta, más tendida (cinco lóbulos).</summary>
        Voluta2 = 2,
        /// <summary>Estrella irregular de siete puntas: el destello del golpe. La erosión adelgaza las puntas y abre el centro (hueca).</summary>
        Estallido = 3,
        /// <summary>Destello de cuatro puntas.</summary>
        Chispa = 4,
        /// <summary>Pincelada a lo largo de u: cola fina (izquierda), cabeza gorda y redonda (derecha). Arcos y rayas.</summary>
        Trazo = 5,
        /// <summary>Aro.</summary>
        Anillo = 6,
        /// <summary>Astilla larga de madera, con veta.</summary>
        Astilla = 7,
        /// <summary>Placa de corteza angulosa.</summary>
        Placa = 8,
        /// <summary>Terrón o piedrecita.</summary>
        Terron = 9,
        /// <summary>Abanico de ±112° y radio 0,92 de la celda (el barrido de la Corteza): borde y rayado.</summary>
        Abanico = 10,
        /// <summary>Cuenta de luz: núcleo duro (campo 0,62–1, radio 0,34) con halo (contorno a r = 0,62; con suavidad se difumina). Erosión 0,25 = solo el núcleo.</summary>
        Brillo = 11,
        /// <summary>Esquirla triangular afilada.</summary>
        Esquirla = 12,
        /// <summary>Media luna.</summary>
        MediaLuna = 13,
        /// <summary>
        /// Franja redondeada de 0,9 × 1,6 m (el golpe de raíces) dibujada para estirarse a esa proporción: borde (campo 0,5–1)
        /// y rayado interior (campo 0,5–0,56). Erosión 0,15 = solo el borde.
        /// </summary>
        Franja = 14,
        /// <summary>Rizo de viento: una pincelada en espiral.</summary>
        Remolino = 15,
    }

    /// <summary>
    /// Genera por código el atlas de formas de los efectos (512 × 512, 16 celdas de 128, RGBA lineal, con mipmaps). Canales (ver
    /// VfxDibujo.shader): A = campo de la forma (0,5 en el contorno, 1 en lo más hondo, 0 fuera, con una caída corta para el
    /// antialias), R = luz (1) o sombra (0), G = pincelada (alrededor de 1). Cada forma es una distancia con signo (exacta para
    /// polígonos, cápsulas y aros), con el contorno movido por ruido para que no salga de compás, y con ruido de baja frecuencia en
    /// el interior: al erosionarse no encoge por igual sino que se rompe en trozos, como una mancha de pintura que se seca.
    /// Se genera al arrancar (unos milisegundos) en lugar de importarse: no depende de ajustes de importación (sRGB o compresión
    /// estropearían el campo) y cambia con el código.
    /// </summary>
    public static class VfxAtlas
    {
        public const int Cells = 4;
        public const int Cell = 128;
        public const int Size = Cells * Cell;

        /// <summary>Lo que se calcula en cada píxel de una celda.</summary>
        struct Sample
        {
            public float Sd;      // distancia con signo en unidades de celda (la celda va de -1 a 1): > 0 dentro
            public float Core;    // profundidad a la que el campo llega a 1 (la erosión total)
            public float Light;   // 1 luz, 0 sombra
            public float Grain;   // pincelada (~1)
            public float Field;   // campo dado directamente (formas de dos niveles), si Direct
            public bool Direct;
        }

        public static Texture2D Build()
        {
            var tex = new Texture2D(Size, Size, TextureFormat.RGBA32, true, true)
            {
                name = "Vfx Atlas",
                hideFlags = HideFlags.DontSave,
                wrapMode = TextureWrapMode.Clamp,
                filterMode = FilterMode.Bilinear,
                anisoLevel = 0,
            };
            var px = new Color32[Size * Size];
            for (int c = 0; c < Cells * Cells; c++) DrawCell((VfxShape)c, px);
            tex.SetPixels32(px);
            tex.Apply(true, false);
            // Las mipmaps de un atlas mezclan celdas vecinas; con 4 niveles (hasta 16 px por celda) el margen de cada forma basta.
            tex.mipMapBias = -0.5f;
            return tex;
        }

        static void DrawCell(VfxShape shape, Color32[] px)
        {
            int cx = (int)shape % Cells;
            int cy = Cells - 1 - (int)shape / Cells;
            float seed = (int)shape * 17.31f;
            for (int y = 0; y < Cell; y++)
            for (int x = 0; x < Cell; x++)
            {
                var p = new Vector2((x + 0.5f) / Cell * 2f - 1f, (y + 0.5f) / Cell * 2f - 1f);
                Sample s = Evaluate(shape, p, seed);
                float field;
                if (s.Direct) field = s.Field;
                else if (s.Sd >= 0f) field = 0.5f + 0.5f * Mathf.Clamp01(s.Sd / Mathf.Max(0.01f, s.Core));
                else field = Mathf.Max(0f, 0.5f + 0.5f * s.Sd / 0.06f);
                // Borde de la celda: nada (las mipmaps y el filtro no traen formas de la vecina).
                float edge = Mathf.Min(Mathf.Min(x, Cell - 1 - x), Mathf.Min(y, Cell - 1 - y));
                if (edge < 2f) field = 0f;
                px[(cy * Cell + y) * Size + cx * Cell + x] = new Color32(
                    (byte)(Mathf.Clamp01(s.Light) * 255f + 0.5f),
                    (byte)(Mathf.Clamp01(s.Grain) * 255f + 0.5f),
                    0,
                    (byte)(Mathf.Clamp01(field) * 255f + 0.5f));
            }
        }

        // --- Formas ---

        static Sample Evaluate(VfxShape shape, Vector2 p, float seed)
        {
            var s = new Sample { Light = 1f, Grain = 1f };
            switch (shape)
            {
                case VfxShape.Disco:
                {
                    // Campo lineal de 1 en el centro a 0 en el borde de la celda (contorno a r = 0,5): sin suavidad, un disco
                    // duro; con suavidad 1, un resplandor que cae hasta el borde sin escalón.
                    s.Field = Mathf.Clamp01(1f - p.magnitude);
                    s.Direct = true;
                    break;
                }
                case VfxShape.Voluta:
                case VfxShape.Voluta2:
                {
                    Vector2 q = p + Warp(p, seed, 3.2f, 0.045f);
                    s.Sd = shape == VfxShape.Voluta ? Puff1(q) : Puff2(q);
                    s.Core = 0.42f;
                    // Luz desde arriba a la izquierda: en luz lo que sigue dentro al mover la forma hacia la luz.
                    Vector2 d = new Vector2(-0.12f, 0.2f);
                    float lit = shape == VfxShape.Voluta ? Puff1(q - d) : Puff2(q - d);
                    s.Light = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.03f, 0.03f, lit));
                    s.Grain = Brush(p, seed, 0.12f);
                    s.Sd += Interior(p, seed, s.Sd, 0.22f);
                    break;
                }
                case VfxShape.Estallido:
                {
                    // Estrella hueca al erosionarse: por dentro el campo es el menor de dos (distancia al contorno y distancia al
                    // centro), así que la erosión adelgaza las puntas y a la vez abre un agujero en el centro que crece hasta romper
                    // la estrella en puntas sueltas. El punto del golpe se ve a través desde el segundo fotograma.
                    Vector2 q = p + Warp(p, seed, 2.5f, 0.02f);
                    float sd = Star(q, 7, 0.36f, 0.95f, 0.22f, seed);
                    s.Direct = true;
                    s.Field = sd >= 0f
                        ? 0.5f + 0.5f * Mathf.Min(Mathf.Clamp01(sd / 0.3f), Mathf.Clamp01(p.magnitude / 0.85f))
                        : Mathf.Max(0f, 0.5f + 0.5f * sd / 0.06f);
                    s.Light = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.06f, 0.1f, sd));
                    break;
                }
                case VfxShape.Chispa:
                {
                    s.Sd = Sparkle(p);
                    s.Core = 0.16f;
                    s.Light = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.04f, 0.08f, s.Sd));
                    break;
                }
                case VfxShape.Trazo:
                {
                    Vector2 q = p + Warp(p, seed, 2.8f, 0.018f);
                    s.Sd = -UnevenCapsule(q - new Vector2(-0.93f, 0f), 0.03f, 0.46f, 1.36f);
                    s.Core = 0.42f;
                    s.Light = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.1f, 0.15f, q.y + 0.1f));
                    s.Grain = 0.9f + 0.1f * Mathf.Sin(q.y * 40f + Mathf.PerlinNoise(q.x * 3f + seed, 0.5f) * 6f);
                    break;
                }
                case VfxShape.Anillo:
                {
                    float r = p.magnitude + (Mathf.PerlinNoise(Mathf.Atan2(p.y, p.x) * 2.2f + seed, 0.3f) - 0.5f) * 0.03f;
                    s.Sd = 0.11f - Mathf.Abs(r - 0.82f);
                    s.Core = 0.11f;
                    s.Light = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.79f, 0.85f, r));
                    s.Sd += Interior(p * 1.4f, seed, s.Sd, 0.05f);
                    break;
                }
                case VfxShape.Astilla:
                {
                    Vector2 q = p + Warp(p, seed, 4f, 0.015f);
                    s.Sd = Polygon(q, Splinter);
                    s.Core = 0.12f;
                    s.Light = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.06f, 0.02f, q.y - 0.02f * q.x));
                    s.Grain = 0.86f + 0.14f * Mathf.Abs(Mathf.Sin(q.y * 55f + Mathf.PerlinNoise(q.x * 2.5f + seed, 1.7f) * 5f));
                    break;
                }
                case VfxShape.Placa:
                {
                    Vector2 q = p + Warp(p, seed, 3f, 0.025f);
                    s.Sd = Polygon(q, Plate);
                    s.Core = 0.3f;
                    Vector2 d = new Vector2(-0.1f, 0.16f);
                    s.Light = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.03f, 0.03f, Polygon(q - d, Plate)));
                    s.Grain = 0.84f + 0.16f * Mathf.Abs(Mathf.Sin(q.x * 9f + q.y * 30f + Mathf.PerlinNoise(q.x * 3f, q.y * 3f + seed) * 4f));
                    s.Sd += Interior(p, seed, s.Sd, 0.12f);
                    break;
                }
                case VfxShape.Terron:
                {
                    Vector2 q = p + Warp(p, seed, 3.5f, 0.06f);
                    s.Sd = Polygon(q, Clod) + 0.08f;
                    s.Core = 0.4f;
                    Vector2 d = new Vector2(-0.12f, 0.2f);
                    s.Light = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.03f, 0.03f, Polygon(q - d, Clod) + 0.08f));
                    s.Grain = Brush(p, seed, 0.15f);
                    break;
                }
                case VfxShape.Abanico:
                {
                    // Sector de ±112° (sdPie de Íñigo Quílez), delante = +v: borde (campo 0,5–1) y rayado interior (0,5–0,56).
                    var c = new Vector2(Mathf.Sin(112f * Mathf.Deg2Rad), Mathf.Cos(112f * Mathf.Deg2Rad));
                    var q = new Vector2(Mathf.Abs(p.x), p.y);
                    float l = q.magnitude - 0.9f;
                    float m = (q - c * Mathf.Clamp(Vector2.Dot(q, c), 0f, 0.9f)).magnitude;
                    float pie = Mathf.Max(l, m * Mathf.Sign(c.y * q.x - c.x * q.y));
                    s.Field = Outline(pie, 0.035f, p, 0.09f);
                    s.Direct = true;
                    break;
                }
                case VfxShape.Brillo:
                {
                    float r = p.magnitude;
                    if (r < 0.34f) s.Field = 0.62f + 0.38f * (0.34f - r) / 0.34f;
                    // Halo: cruza el contorno (0,5) a r = 0,62 y sigue bajando hasta 0 en el borde: con suavidad, un halo que se apaga.
                    else s.Field = Mathf.Max(0f, 0.6f - (r - 0.34f) * (0.1f / 0.28f) - (r > 0.62f ? (r - 0.62f) * 0.9f : 0f));
                    s.Light = r < 0.34f ? 1f : 0f;
                    s.Direct = true;
                    break;
                }
                case VfxShape.Esquirla:
                {
                    Vector2 q = p + Warp(p, seed, 4f, 0.01f);
                    s.Sd = Polygon(q, Shard);
                    s.Core = 0.14f;
                    s.Light = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-0.02f, 0.02f, q.x * 0.6f + q.y));
                    break;
                }
                case VfxShape.MediaLuna:
                {
                    Vector2 q = p + Warp(p, seed, 2.5f, 0.015f);
                    float outer = 0.86f - q.magnitude;
                    float inner = 0.72f - (q - new Vector2(0f, -0.34f)).magnitude;
                    s.Sd = Mathf.Min(outer, -inner);
                    s.Core = 0.16f;
                    s.Light = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.3f, 0.5f, q.y));
                    break;
                }
                case VfxShape.Franja:
                {
                    // En metros: la celda (con un 12 % de margen) cubre 0,9 × 1,6 m, así el borde mide lo mismo en los cuatro lados al estirarla.
                    var w = new Vector2(p.x * 0.45f / 0.88f, p.y * 0.8f / 0.88f);
                    w += Warp(p, seed, 3f, 0.008f);
                    float box = RoundBox(w, new Vector2(0.45f, 0.8f), 0.14f);
                    s.Field = Outline(box, 0.03f, w * 2.2f, 0.06f);
                    s.Direct = true;
                    break;
                }
                case VfxShape.Remolino:
                {
                    Vector2 q = p + Warp(p, seed, 3f, 0.012f);
                    s.Sd = Spiral(q);
                    s.Core = 0.1f;
                    s.Light = 1f;
                    break;
                }
            }
            return s;
        }

        // Borde de una forma (distancia d, < 0 dentro, en las unidades de pRayado) con media anchura «half», y rayado diagonal
        // por dentro: el borde llega al campo 1, el rayado se queda en 0,5–0,56.
        static float Outline(float d, float half, Vector2 pHatch, float hatchSpacing)
        {
            float band = half - Mathf.Abs(d);
            if (band >= 0f) return 0.5f + 0.5f * Mathf.Clamp01(band / half);
            if (d > 0f) return Mathf.Max(0f, 0.5f + 0.5f * band / (half * 1.5f));
            // Dentro: rayas a 45° (el campo pasa de 0,5 solo en ellas).
            float t = (pHatch.x + pHatch.y) / hatchSpacing;
            float stripe = 1f - Mathf.Abs(t - Mathf.Floor(t) - 0.5f) * 4f;     // -1..1, 1 en el centro de la raya
            float hatch = 0.5f + 0.06f * Mathf.Clamp(stripe, -1f, 1f);
            return Mathf.Max(hatch, Mathf.Max(0f, 0.5f + 0.5f * band / (half * 1.5f)));
        }

        static Vector2 Warp(Vector2 p, float seed, float freq, float amp) => new Vector2(
            (Mathf.PerlinNoise(p.x * freq + seed, p.y * freq + 3.1f) - 0.5f) * 2f * amp,
            (Mathf.PerlinNoise(p.x * freq + 7.7f, p.y * freq + seed) - 0.5f) * 2f * amp);

        // Ruido de baja frecuencia solo por dentro: el contorno no se mueve, pero la erosión avanza a trozos.
        static float Interior(Vector2 p, float seed, float sd, float amp)
        {
            if (sd <= 0f) return 0f;
            float n = Mathf.PerlinNoise(p.x * 2.6f + seed * 0.37f, p.y * 2.6f + 11.3f) - 0.5f;
            return n * amp * Mathf.Clamp01(sd / 0.08f);
        }

        // Pinceladas suaves dentro de la forma.
        static float Brush(Vector2 p, float seed, float amount)
        {
            float n = Mathf.PerlinNoise(p.x * 1.5f + p.y * 6f + seed, p.y * 1.5f - p.x * 2f);
            return 1f - amount + amount * n * 1.4f;
        }

        static float SMin(float a, float b, float k)
        {
            float h = Mathf.Clamp01(0.5f + 0.5f * (b - a) / k);
            return Mathf.Lerp(b, a, h) - k * h * (1f - h);
        }

        static float Circle(Vector2 p, Vector2 c, float r) => r - (p - c).magnitude;

        // Unión suave de círculos (distancias positivas dentro: se usa el máximo «suave»).
        static float Puff1(Vector2 p) => -SMin(SMin(-Circle(p, new Vector2(0.02f, -0.12f), 0.5f), -Circle(p, new Vector2(-0.44f, -0.28f), 0.34f), 0.16f),
            SMin(-Circle(p, new Vector2(0.44f, -0.24f), 0.36f), -Circle(p, new Vector2(0.06f, 0.36f), 0.42f), 0.16f), 0.18f);

        static float Puff2(Vector2 p) => -SMin(SMin(SMin(-Circle(p, new Vector2(-0.52f, -0.3f), 0.3f), -Circle(p, new Vector2(-0.14f, -0.12f), 0.44f), 0.15f),
            -Circle(p, new Vector2(0.34f, -0.18f), 0.4f), 0.15f), SMin(-Circle(p, new Vector2(0.64f, -0.36f), 0.24f), -Circle(p, new Vector2(0.1f, 0.3f), 0.32f), 0.12f), 0.16f);

        // Estrella de n puntas con radios de punta desiguales (exacta: polígono).
        static Vector2[] starCache;
        static float Star(Vector2 p, int n, float inner, float outer, float jitter, float seed)
        {
            if (starCache == null)
            {
                starCache = new Vector2[n * 2];
                for (int i = 0; i < n * 2; i++)
                {
                    float a = (i / (float)(n * 2)) * Mathf.PI * 2f + Mathf.PerlinNoise(i * 0.9f, seed) * 0.35f;
                    float r = i % 2 == 0 ? outer * (1f - jitter * Mathf.PerlinNoise(i * 1.7f + seed, 2.1f) * 1.6f) : inner * (0.85f + 0.3f * Mathf.PerlinNoise(i * 2.3f, seed));
                    starCache[i] = new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r;
                }
            }
            return Polygon(p, starCache);
        }

        static readonly Vector2[] SparklePoly = BuildSparkle();
        static Vector2[] BuildSparkle()
        {
            var v = new Vector2[8];
            for (int i = 0; i < 8; i++)
            {
                float a = i * Mathf.PI / 4f + Mathf.PI / 2f;
                float r = i % 2 == 0 ? (i % 4 == 0 ? 0.96f : 0.7f) : 0.15f;
                v[i] = new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r;
            }
            return v;
        }
        static float Sparkle(Vector2 p) => Polygon(p, SparklePoly);

        static readonly Vector2[] Splinter =
        {
            new Vector2(-0.92f, -0.02f), new Vector2(-0.45f, -0.14f), new Vector2(0.1f, -0.16f), new Vector2(0.62f, -0.07f),
            new Vector2(0.94f, 0.05f), new Vector2(0.5f, 0.12f), new Vector2(-0.05f, 0.17f), new Vector2(-0.55f, 0.08f),
        };

        static readonly Vector2[] Plate =
        {
            new Vector2(-0.72f, -0.5f), new Vector2(0.1f, -0.66f), new Vector2(0.74f, -0.32f), new Vector2(0.62f, 0.38f),
            new Vector2(0.06f, 0.7f), new Vector2(-0.6f, 0.4f),
        };

        static readonly Vector2[] Clod =
        {
            new Vector2(-0.6f, -0.46f), new Vector2(0.18f, -0.62f), new Vector2(0.64f, -0.18f), new Vector2(0.5f, 0.42f),
            new Vector2(-0.08f, 0.62f), new Vector2(-0.62f, 0.2f),
        };

        static readonly Vector2[] Shard =
        {
            new Vector2(-0.3f, -0.9f), new Vector2(0.34f, -0.62f), new Vector2(0.08f, 0.94f),
        };

        /// <summary>Distancia con signo a un polígono simple (positiva dentro).</summary>
        static float Polygon(Vector2 p, Vector2[] v)
        {
            float d = (p - v[0]).sqrMagnitude;
            float s = 1f;
            for (int i = 0, j = v.Length - 1; i < v.Length; j = i, i++)
            {
                Vector2 e = v[j] - v[i];
                Vector2 w = p - v[i];
                Vector2 b = w - e * Mathf.Clamp01(Vector2.Dot(w, e) / Vector2.Dot(e, e));
                d = Mathf.Min(d, b.sqrMagnitude);
                bool c1 = p.y >= v[i].y, c2 = p.y < v[j].y, c3 = e.x * w.y > e.y * w.x;
                if ((c1 && c2 && c3) || (!c1 && !c2 && !c3)) s = -s;
            }
            return -s * Mathf.Sqrt(d);
        }

        /// <summary>Cápsula de radios distintos a lo largo de +x (de r1 en el origen a r2 a distancia h); negativa dentro.</summary>
        static float UnevenCapsule(Vector2 p, float r1, float r2, float h)
        {
            p.y = Mathf.Abs(p.y);
            float b = (r1 - r2) / h;
            float a = Mathf.Sqrt(Mathf.Max(0f, 1f - b * b));
            // Sistema con el eje de la cápsula en x.
            var q = new Vector2(p.y, p.x);
            float k = Vector2.Dot(q, new Vector2(-b, a));
            if (k < 0f) return q.magnitude - r1;
            if (k > a * h) return (q - new Vector2(0f, h)).magnitude - r2;
            return Vector2.Dot(q, new Vector2(a, b)) - r1;
        }

        static float RoundBox(Vector2 p, Vector2 half, float r)
        {
            Vector2 q = new Vector2(Mathf.Abs(p.x), Mathf.Abs(p.y)) - half + new Vector2(r, r);
            return Vector2.Max(q, Vector2.zero).magnitude + Mathf.Min(Mathf.Max(q.x, q.y), 0f) - r;
        }

        // Espiral de una vuelta y cuarto que engorda hacia fuera (positiva dentro de la pincelada).
        static float Spiral(Vector2 p)
        {
            float best = 10f, bestT = 0f;
            const int steps = 90;
            Vector2 prev = SpiralPoint(0f);
            for (int i = 1; i <= steps; i++)
            {
                float t = i / (float)steps;
                Vector2 cur = SpiralPoint(t);
                Vector2 e = cur - prev, w = p - prev;
                float h = Mathf.Clamp01(Vector2.Dot(w, e) / Vector2.Dot(e, e));
                float d = (w - e * h).magnitude;
                if (d < best) { best = d; bestT = t - (1f - h) / steps; }
                prev = cur;
            }
            float width = Mathf.Lerp(0.02f, 0.13f, Mathf.SmoothStep(0f, 1f, bestT)) * (bestT > 0.92f ? Mathf.Sqrt(Mathf.Max(0f, (1f - bestT) / 0.08f)) : 1f);
            return width - best;
        }

        static Vector2 SpiralPoint(float t)
        {
            float a = Mathf.Lerp(0.2f, 2.6f * Mathf.PI, t);
            float r = Mathf.Lerp(0.08f, 0.78f, t);
            return new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r;
        }
    }
}
