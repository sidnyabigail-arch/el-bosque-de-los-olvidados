using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// El arroyo del oeste del Corazón Blanco (§4.8, E45–E54 del plano), como en la pintura: una escalera de pozas anchas a
    /// las que se asoma la cámara, cinco cascadas encajonadas entre peñas, con su espuma, y orillas de peña con musgo; no una
    /// ranura de 1,6 m de ancho y 2,5 de hondo con paredes lisas, que es lo que había y desde la cámara de la pintura no
    /// dejaba ver el agua.
    ///
    /// Mallas generadas (REGION_TERRENO de corazon.env), cada una en su objeto y con el pivote en su centro:
    ///   Corazon_Arroyo_Poza&lt;n&gt;     el agua de cada poza, una cinta con la corriente del río de Valdara (Shaders/Agua.shader,
    ///                                contrato de SandboxBuilder.BuildWater): más ancha que el cauce de antes y con un medio ancho
    ///                                a cada lado, porque las pozas pintadas se abren hacia el bosque (2,2 a 3,1 m).
    ///   Corazon_Arroyo_Cascada&lt;n&gt;  la lámina de cada salto, con volumen: corona redonda sobre el labio, caída casi a plomo con
    ///                                tres lóbulos, cara de atrás y costados; la corriente corre deprisa y blanca (pendiente 1).
    ///   Corazon_Arroyo_Lecho         el lecho, sus paredes y la orilla hasta 1,8 m del agua, en una malla fina (0,2 m) que sigue
    ///                                el cauce: el terreno (0,6 m) no daba para paredes de peña y dejaba caras planas enormes.
    ///                                Bajo él el terreno se hunde (CArroyoTerreno) para no asomar.
    /// Piezas: Cascada_Labio_A/B y Espuma_A/B (kit «raíces») en cada salto; Roca_Musgo_A/B/C, Piedra_Pasadera_A/B y Nenufares
    /// (kit «vegetación») en las orillas y las pozas.
    ///
    /// La orilla que da a lo que se recorre (dentro del límite) sube hasta el suelo de fuera (−0,40) en pared de peña; la del
    /// bosque se queda 0,45 sobre el agua y luego sube despacio: así la cámara, que mira al norte y desde 20° de alto, ve el
    /// agua por encima de la orilla de delante.
    ///
    /// Se engancha en SandboxBuilder.CorazonSuelo.cs: CArroyoPrepara() al empezar el suelo, CGround con CArroyoSuperficie,
    /// el terreno con CArroyoTerreno y BuildCorazonArroyo() en vez de la cinta de antes; y en CorazonExterior.cs
    /// BuildCorazonArroyoOrillas() en vez de BuildCorazonStreamSide().
    /// </summary>
    public static partial class SandboxBuilder
    {
        // ---------- Datos del cauce ----------
        // Medio ancho del agua a la izquierda y a la derecha (mirando aguas abajo) en cada punto de CArroyo(): los tres de arriba,
        // los diecinueve pintados y los ocho de abajo. El último de cada poza es el labio de su cascada (la mitad de su muesca).
        // Las pozas pintadas (rejilla de 10 px): la 1 de 3,0 × 2,2 m, la 3 de 2,4 m de norte a sur, la 5 de 3,1 m. Se abren hacia
        // el bosque (a la derecha en las de abajo): a la izquierda está lo que se recorre.
        internal static readonly float[] CArroyoIzq =
        {
            0.40f, 0.40f, 0.50f, 0.60f, 0.40f,          // poza 0 (−0,40), bajo el bosque del noroeste (estrecha: asoma entre las copas); labio de la cascada 1
            0.60f, 1.00f, 0.40f,                        // poza 1 (−0,65), la de las tres peñas
            0.60f, 0.75f, 0.75f, 0.55f,                 // poza 2 (−0,90), tapada por los árboles; labio de la cascada 3 (la ancha)
            0.45f, 0.60f, 0.60f, 0.40f,                 // poza 3 (−1,15), al pie del campanario y bajo la ruina del arco
            0.50f, 0.70f, 0.40f,                        // poza 4 (−1,40)
            0.60f, 0.80f, 0.80f, 0.65f, 0.40f,          // poza 5 (−1,65), la de las pasaderas y los nenúfares
            0.60f, 0.40f,                               // poza 6 (−1,90), fuera de la pintura
            0.70f, 0.70f, 0.70f, 0.70f,                 // poza 7 (−2,15)
        };
        internal static readonly float[] CArroyoDer =
        {
            0.40f, 0.40f, 0.50f, 0.70f, 0.40f,
            0.80f, 1.25f, 0.40f,
            0.70f, 0.90f, 0.90f, 0.55f,
            1.00f, 1.25f, 1.00f, 0.40f,
            0.60f, 0.90f, 0.40f,
            0.80f, 1.25f, 1.20f, 1.00f, 0.40f,
            0.60f, 0.40f,
            0.70f, 0.70f, 0.70f, 0.70f,
        };
        // El tramo de abajo (poza 5 y lo que sigue), corrido al oeste: entre el agua y el camino de entrada tiene que caber la ladera
        // que baja del claro (−0,40) a la orilla del agua (0,45 sobre ella). Metros en x por punto de CArroyo(); los demás, 0.
        // Con los saltos de 0,25 la ladera solo baja 0,8–1,25 m y cabe con poco desvío.
        static float CArroyoDesvio(int i) => i == 19 ? -0.1f : i == 20 ? -0.2f : i == 21 ? -0.3f : i == 22 ? -0.3f : i == 23 ? -0.2f : 0f;
        // Lo que baja la ladera del claro por metro que se aleja del límite (61°): la cubre el lecho y la escalonan las peñas.
        const float CArroyoLadera = 1.8f;

        // Labio de cada cascada, de arriba abajo (muesca: A 1,1 m, B 0,8 m; las pintadas miden de 0,5 a 1,0 m).
        internal static readonly string[] CCascadaLabios =
        {
            "Cascada_Labio_B", "Cascada_Labio_B", "Cascada_Labio_A", "Cascada_Labio_B", "Cascada_Labio_B", "Cascada_Labio_B", "Cascada_Labio_B",
        };
        static float CCascadaMuesca(string labio) => labio.EndsWith("_A") ? 1.10f : 0.80f;

        // Lecho 0,35 bajo el agua; orilla del bosque 0,45 sobre ella; pared de W − 0,15 a W + 0,3; el lecho llega a W + 1,8 y bajo
        // él el terreno se hunde hasta W + 0,9 (W, el medio ancho del agua a ese lado).
        const float CArroyoHondo = 0.35f, CArroyoOrillaBaja = 0.45f, CArroyoParedDentro = 0.15f, CArroyoParedFuera = 0.30f;
        const float CArroyoZanja = 0.9f, CArroyoFaldon = 1.8f, CArroyoCelda = 0.2f, CArroyoPaso = 0.25f;

        struct CArroyoMuestra
        {
            public Vector3 P;           // punto del eje; y = cota del agua
            public Vector3 T;           // tangente en planta, aguas abajo
            public float Izq, Der;      // medio ancho del agua a cada lado
            public bool IzqPisa, DerPisa;   // si esa orilla da a lo que se recorre (dentro del límite)
            public int Poza;
            public float Metros;        // metros aguas abajo desde el principio de su poza
            public float Agua;          // cota del agua suavizada alrededor del punto consultado (la de la orilla, lejos del cauce)
        }

        static List<CArroyoMuestra> cArroyoMuestras;
        static List<(int desde, int hasta)> cArroyoPozas;
        static List<(Vector3 labio, Vector3 dir, float arriba, float abajo, string pieza)> cArroyoCascadas;
        static Rect cArroyoCaja;

        // ---------- Preparación: pozas, cascadas y muestras del eje ----------

        /// <summary>
        /// Parte el cauce (CArroyo(), con los anchos de arriba) en pozas a la misma cota, las suaviza (Catmull-Rom) y las muestrea
        /// cada 0,25 m. Cada salto es el último punto de una poza: su dirección es la media de la que trae el agua y la que lleva
        /// después, y la poza de abajo empieza 0,12 m delante de él, bajo la lámina.
        /// </summary>
        static void CArroyoPrepara()
        {
            var pts = new List<Vector3>(cArroyo ?? CArroyo());
            for (int i = 0; i < pts.Count; i++) pts[i] += new Vector3(CArroyoDesvio(i), 0f, 0f);
            cArroyoMuestras = new List<CArroyoMuestra>();
            cArroyoPozas = new List<(int, int)>();
            cArroyoCascadas = new List<(Vector3, Vector3, float, float, string)>();
            var grupos = new List<List<int>>();
            for (int i = 0; i < pts.Count; i++)
            {
                if (grupos.Count == 0 || Mathf.Abs(pts[grupos[grupos.Count - 1][0]].y - pts[i].y) > 0.01f) grupos.Add(new List<int>());
                grupos[grupos.Count - 1].Add(i);
            }
            float Ancho(float[] a, int i) => i < a.Length ? a[i] : 0.7f;
            for (int g = 0; g < grupos.Count; g++)
            {
                var puntos = new List<(Vector3 p, float izq, float der)>();
                foreach (int i in grupos[g]) puntos.Add((pts[i], Ancho(CArroyoIzq, i), Ancho(CArroyoDer, i)));
                float agua = puntos[0].p.y;
                if (g > 0)
                {
                    // El salto de la poza de arriba: su último punto.
                    var arriba = grupos[g - 1];
                    Vector3 labio = pts[arriba[arriba.Count - 1]];
                    Vector3 antes = arriba.Count > 1 ? pts[arriba[arriba.Count - 2]] : labio - Vector3.forward;
                    Vector3 pie = puntos[0].p, despues = puntos.Count > 1 ? puntos[1].p : pie + (pie - labio);
                    Vector3 dir = (CFlat(labio - antes) + CFlat(despues - pie)).normalized;
                    if (dir.sqrMagnitude < 1e-6f) dir = CFlat(pie - labio);
                    string pieza = CCascadaLabios[Mathf.Min(g - 1, CCascadaLabios.Length - 1)];
                    float medio = CCascadaMuesca(pieza) / 2f + 0.1f;
                    cArroyoCascadas.Add((labio, dir, labio.y, agua, pieza));
                    Vector3 inicio = new Vector3(labio.x, agua, labio.z) + dir * 0.12f;
                    if (new Vector2(pie.x - labio.x, pie.z - labio.z).magnitude < 0.45f) puntos.RemoveAt(0);
                    puntos.Insert(0, (inicio, medio, medio));
                }
                int desde = cArroyoMuestras.Count;
                CArroyoMuestrea(puntos, agua, g);
                cArroyoPozas.Add((desde, cArroyoMuestras.Count - 1));
            }
            // Qué orilla da a lo que se recorre, y la caja de todo (para descartar deprisa lo que queda lejos).
            float x0 = float.MaxValue, x1 = float.MinValue, z0 = float.MaxValue, z1 = float.MinValue;
            for (int i = 0; i < cArroyoMuestras.Count; i++)
            {
                CArroyoMuestra s = cArroyoMuestras[i];
                Vector3 right = new Vector3(s.T.z, 0f, -s.T.x);
                // Una orilla es del claro si algo de lo que hay detrás, hasta 2,4 m del agua, está dentro del límite: donde el límite
                // va en diagonal pegado al agua (junto a la poza 4, al sur junto al camino) un solo punto la daba por bosque y hundía
                // la orilla bajo lo que se recorre.
                s.IzqPisa = s.DerPisa = false;
                foreach (float extra in new[] { 0.6f, 1.0f, 1.6f, 2.4f })
                {
                    Vector3 l = s.P - right * (s.Izq + extra), r = s.P + right * (s.Der + extra);
                    s.IzqPisa |= CInsideLimit(l.x, l.z);
                    s.DerPisa |= CInsideLimit(r.x, r.z);
                }
                cArroyoMuestras[i] = s;
                x0 = Mathf.Min(x0, s.P.x); x1 = Mathf.Max(x1, s.P.x); z0 = Mathf.Min(z0, s.P.z); z1 = Mathf.Max(z1, s.P.z);
            }
            const float margen = 12f;
            cArroyoCaja = Rect.MinMaxRect(x0 - margen, z0 - margen, x1 + margen, z1 + margen);
        }

        static Vector3 CCatmull(Vector3 p0, Vector3 p1, Vector3 p2, Vector3 p3, float t) =>
            0.5f * (2f * p1 + (p2 - p0) * t + (2f * p0 - 5f * p1 + 4f * p2 - p3) * (t * t) + (-p0 + 3f * p1 - 3f * p2 + p3) * (t * t * t));

        static void CArroyoMuestrea(List<(Vector3 p, float izq, float der)> puntos, float agua, int poza)
        {
            int n = puntos.Count;
            var crudas = new List<(Vector3 p, float izq, float der)>();
            if (n == 1)
            {
                crudas.Add(puntos[0]);
            }
            for (int i = 0; i < n - 1; i++)
            {
                Vector3 p1 = puntos[i].p, p2 = puntos[i + 1].p;
                Vector3 p0 = i > 0 ? puntos[i - 1].p : p1 - (p2 - p1), p3 = i + 2 < n ? puntos[i + 2].p : p2 + (p2 - p1);
                int pasos = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(p1, p2) / CArroyoPaso));
                for (int k = 0; k < pasos; k++)
                {
                    float t = k / (float)pasos;
                    Vector3 q = CCatmull(p0, p1, p2, p3, t);
                    crudas.Add((new Vector3(q.x, agua, q.z), Mathf.Lerp(puntos[i].izq, puntos[i + 1].izq, t), Mathf.Lerp(puntos[i].der, puntos[i + 1].der, t)));
                }
            }
            if (n > 1) crudas.Add((new Vector3(puntos[n - 1].p.x, agua, puntos[n - 1].p.z), puntos[n - 1].izq, puntos[n - 1].der));
            float metros = 0f;
            for (int i = 0; i < crudas.Count; i++)
            {
                Vector3 a = crudas[Mathf.Max(i - 1, 0)].p, b = crudas[Mathf.Min(i + 1, crudas.Count - 1)].p;
                if (i > 0) metros += Vector3.Distance(crudas[i - 1].p, crudas[i].p);
                cArroyoMuestras.Add(new CArroyoMuestra
                {
                    P = crudas[i].p, T = crudas.Count > 1 ? CFlat(b - a) : Vector3.back, Izq = crudas[i].izq, Der = crudas[i].der, Poza = poza, Metros = metros,
                });
            }
        }

        // ---------- Alturas junto al cauce ----------

        /// <summary>La muestra del eje más cercana a (x, z), su distancia en planta y el lado (+1 derecha, −1 izquierda aguas abajo).</summary>
        static bool CArroyoCerca(float x, float z, out CArroyoMuestra s, out float d, out int lado)
        {
            s = default;
            d = float.MaxValue;
            lado = 0;
            if (cArroyoMuestras == null || cArroyoMuestras.Count == 0 || !cArroyoCaja.Contains(new Vector2(x, z))) return false;
            int best = 0;
            float bd = float.MaxValue;
            for (int i = 0; i < cArroyoMuestras.Count; i++)
            {
                Vector3 p = cArroyoMuestras[i].P;
                float dx = p.x - x, dz = p.z - z, q = dx * dx + dz * dz;
                if (q < bd) { bd = q; best = i; }
            }
            s = cArroyoMuestras[best];
            d = Mathf.Sqrt(bd);
            lado = (x - s.P.x) * s.T.z - (z - s.P.z) * s.T.x >= 0f ? 1 : -1;
            // La cota del agua que manda en la orilla, suavizada con las muestras de alrededor tanto más cuanto más lejos del cauce:
            // con la de la muestra más cercana, el corte entre dos pozas se alargaba por el bosque como un cortado recto.
            float sigma = Mathf.Max(0.6f, 0.9f * d), peso = 0f, suma = 0f;
            float limite = (3f * sigma + d) * (3f * sigma + d);
            for (int i = 0; i < cArroyoMuestras.Count; i++)
            {
                Vector3 p = cArroyoMuestras[i].P;
                float dx = p.x - x, dz = p.z - z, q = dx * dx + dz * dz;
                if (q > limite) continue;
                float w = Mathf.Exp(-(q - bd) / (2f * sigma * sigma));
                peso += w;
                suma += w * p.y;
            }
            s.Agua = peso > 0f ? suma / peso : s.P.y;
            return true;
        }

        static float CArroyoAncho(in CArroyoMuestra s, int lado) => lado > 0 ? s.Der : s.Izq;

        /// <summary>
        /// Cota de la orilla. Junto al agua, por los dos lados, una repisa 0,45 sobre ella (el arroyo pintado es somero: peñas de
        /// medio metro a un metro). Del lado del claro, la ladera baja del límite (el suelo de fuera, h) a la repisa, 1,8 por
        /// metro; del lado del bosque el suelo se queda bajo junto al agua y sube despacio (0,25 por metro) hacia el bosque. Nada
        /// que esté dentro del límite se rebaja.
        /// </summary>
        static float CArroyoOrilla(in CArroyoMuestra s, int lado, float d, float h, float x, float z)
        {
            float fuera = CLimitDistance(x, z);
            if (fuera <= 0f) return h;
            // Junto al agua, la de su poza; al alejarse, la suavizada (ver CArroyoCerca).
            float W = CArroyoAncho(s, lado);
            float agua = Mathf.Lerp(s.P.y, s.Agua, Mathf.Clamp01((d - W - 0.3f) / 1.5f));
            float repisa = agua + CArroyoOrillaBaja;
            float bosque = (lado > 0 ? s.DerPisa : s.IzqPisa) ? float.MinValue : repisa + 0.25f * Mathf.Max(0f, d - W - 1.2f);
            float orilla = Mathf.Max(repisa, Mathf.Min(h, Mathf.Max(h - CArroyoLadera * fuera, bosque)));
            // Lejos del agua manda el suelo (vuelta a pie, 2026-11-25): la orilla se calculaba en toda la caja del cauce (12 m de margen)
            // y a 15–20 m del agua levantaba el suelo a la repisa donde el terreno baja (la subida, junto al acceso del Subbosque:
            // una meseta a −1,65 con paredes de 1,9 m sobre el suelo a −3,5) o lo bajaba a ella donde el lado «del claro» caía fuera del
            // límite (detrás del árbol, al noreste: una cuña a −0,3 entre lomas de +1,8). De W + 4 a W + 11 se funde con h (la caja
            // llega a 12 m del cauce: más allá CArroyoCerca ya da h); con 4,5 m de fundido la ladera del bosque junto a las pozas 4 y 5
            // quedaba a 47°.
            float lejos = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(W + 4f, W + 11f, d));
            return Mathf.Lerp(orilla, h, lejos);
        }

        /// <summary>
        /// El campanario está sobre la orilla (§14): dentro de su zócalo (r 2,75) el suelo no baja, y fuera de él la orilla baja en
        /// talud de peña (1,4 por metro) hasta el agua, en vez de cortarse a plomo en el borde del círculo.
        /// </summary>
        static float CArroyoTaludCampanario(float x, float z) =>
            CFuera - 1.4f * Mathf.Max(0f, new Vector2(x - cCampanario.x, z - cCampanario.z).magnitude - 2.75f);

        static float CArroyoRuido(float x, float z) => Mathf.PerlinNoise(x * 1.7f + 11.3f, z * 1.7f + 4.1f) - 0.5f;

        /// <summary>Perfil del cauce a d del eje: lecho, pared de peña (con relieve) y orilla, 1,5 cm sobre el terreno.</summary>
        static float CArroyoPerfil(float d, float W, float agua, float orilla, float ruido)
        {
            float lecho = agua - CArroyoHondo + ruido * 0.05f;
            float a = W - CArroyoParedDentro, b = W + CArroyoParedFuera;
            if (d <= a) return lecho;
            if (d >= b) return orilla + 0.015f;
            float t = (d - a) / (b - a), u = t * t * (3f - 2f * t);
            // Las paredes altas, con más relieve: bloques que salen y entran (las pintadas son peñas apiladas, no un muro liso).
            float alto = orilla - lecho;
            return Mathf.Lerp(lecho, orilla + 0.015f, u) + ruido * (0.1f + 0.22f * Mathf.Clamp01(alto / 1.5f)) * (1f - Mathf.Abs(2f * t - 1f));
        }

        /// <summary>Lo que se ve y se pisa junto al arroyo (el lecho y su orilla); lejos de él, h.</summary>
        static float CArroyoSuperficie(float x, float z, float h)
        {
            if (!CArroyoCerca(x, z, out CArroyoMuestra s, out float d, out int lado)) return h;
            float W = CArroyoAncho(s, lado);
            float orilla = CArroyoOrilla(s, lado, d, h, x, z);
            float y = d > W + CArroyoFaldon ? orilla : CArroyoPerfil(d, W, s.P.y, orilla, CArroyoRuido(x, z));
            return Mathf.Max(y, CArroyoTaludCampanario(x, z) + 0.015f);
        }

        /// <summary>
        /// El terreno: bajo el lecho (hasta W + 0,9) se hunde para que la malla del lecho, más fina, lo tape sin asomar; y bajo la
        /// orilla del lecho (hasta W + 2,8) queda 0,3 m por debajo de ella, y vuelve a su altura en el borde del lecho (W + 3,6).
        /// Antes, de W + 0,9 en adelante iba a la misma altura que el lecho (o 1,5 cm por debajo): con su rejilla de 0,6 m, en los
        /// codos cóncavos de la ladera (donde la ladera del claro llega a la repisa) sus caras pasaban por encima del lecho y
        /// asomaban como placas pardas (tierra de orilla) y picos negros (hierba del bosque) junto a las pozas 3 a 5.
        /// No se hunde donde no hay lecho: junto al pretil y al pie del campanario.
        /// </summary>
        static float CArroyoTerreno(float x, float z, float h)
        {
            if (!CArroyoCerca(x, z, out CArroyoMuestra s, out float d, out int lado)) return h;
            float W = CArroyoAncho(s, lado);
            float y;
            if (d < W + CArroyoZanja) y = s.P.y - 0.9f;
            else
            {
                float borde = W + CArroyoFaldon + 1.8f;     // donde acaban los vértices del lecho (BuildCorazonLecho)
                float hondo = CArroyoBajoLecho * (1f - Mathf.Clamp01((d - (borde - 0.8f)) / 0.8f));
                float r = Mathf.Sqrt(x * x + z * z), rc = new Vector2(x - cCampanario.x, z - cCampanario.z).magnitude;
                hondo *= Mathf.Clamp01((r - (CAnilloFuera + 0.15f)) / 0.45f) * Mathf.Clamp01((rc - 3.0f) / 0.5f);
                y = CArroyoOrilla(s, lado, d, h, x, z) - hondo;
            }
            return Mathf.Max(y, CArroyoTaludCampanario(x, z) - 0.03f);
        }

        // Lo que queda el terreno por debajo de la orilla del lecho (la rejilla del terreno, de 0,6 m, se pasa hasta 0,27 m en los codos).
        const float CArroyoBajoLecho = 0.3f;

        /// <summary>Donde el lecho no va: dentro del anillo y bajo el campanario (su zócalo de peñas es la orilla).</summary>
        static bool CArroyoSinLecho(float x, float z) =>
            x * x + z * z < (CAnilloFuera + 0.05f) * (CAnilloFuera + 0.05f) || new Vector2(x - cCampanario.x, z - cCampanario.z).magnitude < 2.75f;

        // ---------- Mallas: agua, cascadas y lecho ----------

        static void BuildCorazonArroyo(Transform parent)
        {
            if (cArroyoMuestras == null) CArroyoPrepara();
            Transform stream = Group("Arroyo", parent);
            Material water = CorazonStreamMaterial();
            for (int k = 0; k < cArroyoPozas.Count; k++)
            {
                var (desde, hasta) = cArroyoPozas[k];
                if (hasta - desde < 1) continue;
                string name = $"Corazon_Arroyo_Poza{k}";
                CMeshObject(name, stream, CArroyoLamina(name, desde, hasta), new[] { water }, collider: false, shadows: false);
            }
            for (int k = 0; k < cArroyoCascadas.Count; k++)
            {
                var (labio, dir, arriba, abajo, pieza) = cArroyoCascadas[k];
                string name = $"Corazon_Arroyo_Cascada{k + 1}";
                CMeshObject(name, stream, CArroyoCascada(name, labio, dir, CCascadaMuesca(pieza) + 0.06f, arriba - abajo), new[] { water }, collider: false, shadows: false);
            }
            BuildCorazonLecho(stream);
        }

        /// <summary>
        /// Cinta de agua de una poza, a la cota del agua, con un medio ancho a cada lado (12 cm de más: se mete en la pared). En
        /// las curvas cerradas el lado de dentro no pasa de 0,8 veces el radio, para que la cinta no se doble sobre sí misma.
        /// Contrato del sombreador del río: UV0 = (orilla 0–1, metros aguas abajo, 1), UV1.x = metros de corriente, UV2 = (ancho,
        /// ancho visible, pendiente).
        /// </summary>
        static Mesh CArroyoLamina(string name, int desde, int hasta)
        {
            var vertices = new List<Vector3>();
            var uvs = new List<Vector3>();
            var flow = new List<Vector2>();
            var widths = new List<Vector3>();
            var triangles = new List<int>();
            for (int i = desde; i <= hasta; i++)
            {
                CArroyoMuestra s = cArroyoMuestras[i];
                float izq = s.Izq + 0.12f, der = s.Der + 0.12f;
                Vector3 ta = cArroyoMuestras[Mathf.Max(i - 1, desde)].T, tb = cArroyoMuestras[Mathf.Min(i + 1, hasta)].T;
                float giro = Vector3.SignedAngle(ta, tb, Vector3.up) * Mathf.Deg2Rad;
                float tramo = Vector3.Distance(cArroyoMuestras[Mathf.Max(i - 1, desde)].P, cArroyoMuestras[Mathf.Min(i + 1, hasta)].P);
                if (Mathf.Abs(giro) > 1e-3f)
                {
                    float radio = tramo / Mathf.Abs(giro);
                    // SignedAngle positivo con +y = giro a la derecha (visto desde arriba): el lado de dentro es la derecha.
                    if (giro > 0f) der = Mathf.Min(der, 0.8f * radio);
                    else izq = Mathf.Min(izq, 0.8f * radio);
                }
                Vector3 right = new Vector3(s.T.z, 0f, -s.T.x);
                vertices.Add(s.P - right * izq);
                vertices.Add(s.P + right * der);
                uvs.Add(new Vector3(0f, s.Metros, 1f));
                uvs.Add(new Vector3(1f, s.Metros, 1f));
                flow.Add(new Vector2(s.Metros, 0f));
                flow.Add(new Vector2(s.Metros, 0f));
                var width = new Vector3(izq + der, Mathf.Max(0.2f, izq + der - 0.24f), 0f);
                widths.Add(width);
                widths.Add(width);
                if (i == desde) continue;
                int k = (i - desde) * 2;
                triangles.AddRange(new[] { k - 2, k, k - 1, k - 1, k, k + 1 });
            }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(vertices);
            mesh.SetUVs(0, uvs);
            mesh.SetUVs(1, flow);
            mesh.SetUVs(2, widths);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }

        /// <summary>
        /// Lámina de un salto con volumen: corona redonda que sale del labio, caída casi a plomo algo combada hacia fuera y con
        /// tres lóbulos (los chorros que la pintura dibuja), cara de atrás 7 cm detrás, costados y tapa de arriba. Se hunde 4 cm
        /// en la poza de abajo. La corriente acelera en la caída (pendiente de 0 en la corona a 1 abajo).
        /// </summary>
        static Mesh CArroyoCascada(string name, Vector3 labio, Vector3 dir, float ancho, float salto)
        {
            Vector3 right = new Vector3(dir.z, 0f, -dir.x);
            // (adelante, alto, pendiente) de la cara de delante, desde el labio.
            var perfil = new (float f, float y, float steep)[]
            {
                (-0.02f, 0.004f, 0f), (0.06f, -0.012f, 0.25f), (0.11f, -0.1f * salto, 0.6f), (0.15f, -0.26f * salto, 0.9f), (0.17f, -0.56f * salto, 1f),
                (0.19f, -0.8f * salto, 1f), (0.2f, -salto - 0.04f, 1f),
            };
            const int columnas = 9;
            var vertices = new List<Vector3>();
            var uvs = new List<Vector3>();
            var flow = new List<Vector2>();
            var widths = new List<Vector3>();
            var triangles = new List<int>();
            int filas = perfil.Length;
            float speedUp = AguaMaterial.CascadeSpeedUp;
            // Metros a lo largo del perfil y metros de corriente (más despacio donde cae).
            var metros = new float[filas];
            var corriente = new float[filas];
            for (int k = 1; k < filas; k++)
            {
                float paso = new Vector2(perfil[k].f - perfil[k - 1].f, perfil[k].y - perfil[k - 1].y).magnitude;
                metros[k] = metros[k - 1] + paso;
                corriente[k] = corriente[k - 1] + paso / (1f + (speedUp - 1f) * perfil[k].steep);
            }
            Vector3 Punto(int c, int k, bool atras)
            {
                float u = c / (float)columnas;
                float lado = (u - 0.5f) * ancho;
                var (f, y, steep) = perfil[k];
                float lobulo = 0.03f * Mathf.Sin(u * Mathf.PI * 3f) * steep;          // tres chorros
                float borde = 1f - 0.5f * Mathf.Pow(Mathf.Abs(2f * u - 1f), 4f);       // los costados, algo más atrás
                float fondo = atras ? (0.07f * steep + 0.02f) : 0f;
                float ya = atras ? y - 0.02f * (1f - steep) : y;
                return labio + right * lado + dir * ((f + lobulo) * borde - fondo) + Vector3.up * ya;
            }
            int Cara(bool atras)
            {
                int inicio = vertices.Count;
                for (int k = 0; k < filas; k++)
                    for (int c = 0; c <= columnas; c++)
                    {
                        vertices.Add(Punto(c, k, atras));
                        uvs.Add(new Vector3(c / (float)columnas, metros[k], 1f));
                        flow.Add(new Vector2(corriente[k], 0f));
                        widths.Add(new Vector3(ancho, ancho - 0.1f, perfil[k].steep));
                    }
                return inicio;
            }
            int front = Cara(false), back = Cara(true);
            int V(int cara, int c, int k) => cara + k * (columnas + 1) + c;
            void Tri(int a, int b, int c, Vector3 fuera)
            {
                Vector3 n = Vector3.Cross(vertices[b] - vertices[a], vertices[c] - vertices[a]);
                if (Vector3.Dot(n, fuera) < 0f) triangles.AddRange(new[] { a, c, b });
                else triangles.AddRange(new[] { a, b, c });
            }
            void Quad(int a, int b, int c, int d, Vector3 fuera) { Tri(a, b, c, fuera); Tri(a, c, d, fuera); }
            for (int k = 0; k < filas - 1; k++)
            {
                Vector3 fuera = (dir * perfil[k].steep + Vector3.up * (1f - perfil[k].steep)).normalized;
                for (int c = 0; c < columnas; c++)
                {
                    Quad(V(front, c, k), V(front, c + 1, k), V(front, c + 1, k + 1), V(front, c, k + 1), fuera);
                    Quad(V(back, c, k), V(back, c + 1, k), V(back, c + 1, k + 1), V(back, c, k + 1), -dir);
                }
                // Costados.
                Quad(V(front, 0, k), V(front, 0, k + 1), V(back, 0, k + 1), V(back, 0, k), -right);
                Quad(V(front, columnas, k), V(front, columnas, k + 1), V(back, columnas, k + 1), V(back, columnas, k), right);
            }
            // Tapa de arriba (detrás de la corona) y de abajo (bajo el agua de abajo, cierra el volumen).
            for (int c = 0; c < columnas; c++)
            {
                Quad(V(front, c, 0), V(front, c + 1, 0), V(back, c + 1, 0), V(back, c, 0), -dir + Vector3.up * 0.2f);
                Quad(V(front, c, filas - 1), V(front, c + 1, filas - 1), V(back, c + 1, filas - 1), V(back, c, filas - 1), Vector3.down);
            }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(vertices);
            mesh.SetUVs(0, uvs);
            mesh.SetUVs(1, flow);
            mesh.SetUVs(2, widths);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }

        // Materiales del lecho, por orden de submalla: lecho, pared de peña, orilla del claro y orilla del bosque.
        static readonly string[] CLechoMaterials = { "LechoArroyo", "Roca", "HierbaCorazon", "HierbaBosque" };

        /// <summary>
        /// El lecho, sus paredes y la orilla hasta W + 1,8 en una malla de 0,2 m que sigue el cauce, con su colisión (la orilla
        /// del lado del claro se pisa). La orilla queda 1,5 cm sobre el terreno, que bajo ella se hunde; no entra en el anillo ni
        /// bajo el campanario.
        /// </summary>
        static void BuildCorazonLecho(Transform parent)
        {
            float maxW = 0f;
            float x0 = float.MaxValue, x1 = float.MinValue, z0 = float.MaxValue, z1 = float.MinValue;
            foreach (CArroyoMuestra s in cArroyoMuestras)
            {
                maxW = Mathf.Max(maxW, Mathf.Max(s.Izq, s.Der));
                x0 = Mathf.Min(x0, s.P.x); x1 = Mathf.Max(x1, s.P.x); z0 = Mathf.Min(z0, s.P.z); z1 = Mathf.Max(z1, s.P.z);
            }
            float m = maxW + CArroyoFaldon + 2.2f;
            x0 = Mathf.Floor((x0 - m) / CArroyoCelda) * CArroyoCelda;
            z0 = Mathf.Floor((z0 - m) / CArroyoCelda) * CArroyoCelda;
            int nx = Mathf.CeilToInt((x1 + m - x0) / CArroyoCelda), nz = Mathf.CeilToInt((z1 + m - z0) / CArroyoCelda);
            int count = (nx + 1) * (nz + 1);
            var dentro = new bool[count];
            var alto = new float[count];
            var agua = new float[count];     // d − W de cada vértice: < 0 en el agua
            for (int j = 0; j <= nz; j++)
                for (int i = 0; i <= nx; i++)
                {
                    int v = j * (nx + 1) + i;
                    float x = x0 + i * CArroyoCelda, z = z0 + j * CArroyoCelda;
                    if (!CArroyoCerca(x, z, out CArroyoMuestra s, out float d, out int lado)) continue;
                    float W = CArroyoAncho(s, lado);
                    if (d > W + CArroyoFaldon + 1.8f || CArroyoSinLecho(x, z)) continue;
                    dentro[v] = true;
                    alto[v] = CGround(x, z);
                    agua[v] = d - W;
                }
            var vertices = new List<Vector3>();
            var remap = new Dictionary<int, int>();
            int Vertex(int v)
            {
                if (remap.TryGetValue(v, out int k)) return k;
                int i = v % (nx + 1), j = v / (nx + 1);
                k = vertices.Count;
                vertices.Add(new Vector3(x0 + i * CArroyoCelda, alto[v], z0 + j * CArroyoCelda));
                remap[v] = k;
                return k;
            }
            var triangles = new List<int>[CLechoMaterials.Length];
            for (int t = 0; t < triangles.Length; t++) triangles[t] = new List<int>();
            void Triangle(int a, int b, int c)
            {
                Vector3 pa = new Vector3(0f, alto[a], 0f), pb, pc;
                int ia = a % (nx + 1), ja = a / (nx + 1), ib = b % (nx + 1), jb = b / (nx + 1), ic = c % (nx + 1), jc = c / (nx + 1);
                pa = new Vector3(ia * CArroyoCelda, alto[a], ja * CArroyoCelda);
                pb = new Vector3(ib * CArroyoCelda, alto[b], jb * CArroyoCelda);
                pc = new Vector3(ic * CArroyoCelda, alto[c], jc * CArroyoCelda);
                Vector3 n = Vector3.Cross(pb - pa, pc - pa).normalized;
                float centro = (agua[a] + agua[b] + agua[c]) / 3f;
                float cx = x0 + (ia + ib + ic) * CArroyoCelda / 3f, cz = z0 + (ja + jb + jc) * CArroyoCelda / 3f;
                // El lecho, solo lo llano bajo el agua: lo empinado es pared de peña aunque su centro caiga en el agua (si no, salían
                // dientes oscuros al pie de las paredes).
                // La ladera y la orilla, de hierba aunque sean empinadas (en la pintura, hierba, lavanda y peñas): la peña lisa se
                // quedaba como una pared gris.
                // La orilla inmediata (hasta 2,2 m del agua), con la hierba clara: la del bosque es casi negra y en la pintura la orilla
                // es verde de musgo hasta el agua.
                int material = centro < CArroyoParedFuera ? (n.y < 0.8f || centro >= 0f ? 1 : 0) : centro < 2.2f || CLimitDistance(cx, cz) <= 1.5f ? 2 : 3;
                triangles[material].Add(Vertex(a));
                triangles[material].Add(Vertex(b));
                triangles[material].Add(Vertex(c));
            }
            for (int j = 0; j < nz; j++)
                for (int i = 0; i < nx; i++)
                {
                    int a = j * (nx + 1) + i, b = a + 1, c = a + nx + 2, d = a + nx + 1;
                    if (!dentro[a] || !dentro[b] || !dentro[c] || !dentro[d]) continue;
                    // Vista desde arriba en sentido horario: a (abajo izquierda), d (arriba izquierda), c, b; por la diagonal que menos
                    // desnivel salva.
                    if (Mathf.Abs(alto[a] - alto[c]) <= Mathf.Abs(alto[b] - alto[d]))
                    {
                        Triangle(a, d, c);
                        Triangle(a, c, b);
                    }
                    else
                    {
                        Triangle(a, d, b);
                        Triangle(b, d, c);
                    }
                }
            var mesh = new Mesh { name = "Corazon_Arroyo_Lecho", indexFormat = IndexFormat.UInt32 };
            mesh.SetVertices(vertices);
            mesh.subMeshCount = triangles.Length;
            for (int t = 0; t < triangles.Length; t++) mesh.SetTriangles(triangles[t], t);
            mesh.RecalculateNormals();
            var materials = new Material[CLechoMaterials.Length];
            for (int t = 0; t < materials.Length; t++) materials[t] = CMat(CLechoMaterials[t]);
            CMeshObject("Corazon_Arroyo_Lecho", parent, mesh, materials, collider: true);
        }

        // ---------- Piezas de las orillas ----------

        // Lo que mide cada peña del kit «vegetación» (caja del FBX): medio largo a lo largo de la orilla, medio fondo y cima
        // sobre su origen (la base se hunde hasta −0,25).
        static readonly Dictionary<string, (float largo, float fondo, float cima)> CPenas = new Dictionary<string, (float, float, float)>
        {
            ["Roca_Musgo_A"] = (0.57f, 0.44f, 0.65f),
            ["Roca_Musgo_B"] = (0.90f, 0.77f, 1.11f),
            ["Roca_Musgo_C"] = (1.28f, 0.90f, 1.38f),
        };

        /// <summary>Giro con el que el −z de una pieza mira hacia <paramref name="dir"/> (el salto del labio cae hacia −z).</summary>
        static float CYawMenosZ(Vector3 dir) => Mathf.Atan2(-dir.x, -dir.z) * Mathf.Rad2Deg;

        /// <summary>
        /// Lo que acompaña al agua: el labio y la espuma de cada salto (y una nube de gotas), las peñas de las dos orillas (en
        /// la del claro, una pared que llega al suelo de fuera; en la del bosque, peñas bajas que dejan ver el agua), las
        /// pasaderas, una peña en medio de la poza del campanario y los nenúfares, por su píxel.
        /// </summary>
        static void BuildCorazonArroyoOrillas(Transform parent, System.Random random)
        {
            if (cArroyoMuestras == null) CArroyoPrepara();
            Transform banks = Group("Orillas del arroyo", parent);
            float R(float a, float b) => a + (float)random.NextDouble() * (b - a);
            bool Libre(Vector3 p, float r)
            {
                foreach (var (q, qr) in corazonFootprints)
                    if ((new Vector2(p.x, p.z) - q).magnitude < r + qr) return false;
                return true;
            }

            // 1. Los saltos: labio en el borde, espuma al pie y gotas.
            Transform falls = Group("Saltos", banks);
            for (int k = 0; k < cArroyoCascadas.Count; k++)
            {
                var (labio, dir, arriba, abajo, pieza) = cArroyoCascadas[k];
                if (labio.z < -26.5f) continue;   // los dos de fuera de la pintura, bajo el bosque del suroeste: solo el agua
                float yaw = CYawMenosZ(dir);
                Transform fall = Group($"Cascada {k + 1}", falls);
                fall.SetLocalPositionAndRotation(new Vector3(labio.x, arriba, labio.z), Quaternion.Euler(0f, yaw, 0f));
                CKit(pieza, fall, Vector3.zero);
                CKit(pieza.Replace("Cascada_Labio", "Espuma"), fall, new Vector3(0f, abajo - arriba, -0.16f), 0f, 1f, false);
                CArroyoGotas(fall, new Vector3(0f, abajo - arriba + 0.06f, -0.22f), CCascadaMuesca(pieza), (uint)(9100 + k));
                CFootprint(new Vector3(labio.x, 0f, labio.z), CCascadaMuesca(pieza) / 2f + 1.0f);
            }

            // 2. Pasaderas, la peña de la poza del campanario y nenúfares, por su píxel y a la cota de su poza.
            foreach (var (px, py, h, piece) in new[]
            {
                (553f, 952f, -1.65f, "Piedra_Pasadera_A"), (505f, 940f, -1.65f, "Piedra_Pasadera_B"), (602f, 978f, -1.65f, "Piedra_Pasadera_A"),
                (395f, 830f, -1.15f, "Piedra_Pasadera_B"), (352f, 857f, -1.15f, "Piedra_Pasadera_A"),
            })
            {
                Vector3 at = CPx(px, py, h) + Vector3.down * 0.05f;
                CKit(piece, banks, at, R(0f, 360f));
                CFootprint(at, 0.45f);
            }
            Vector3 rock = CPx(322f, 820f, -1.15f);
            CKit("Roca_Musgo_A", banks, new Vector3(rock.x, -1.15f - 0.25f, rock.z), R(0f, 360f)).name = "Roca_Musgo_A (en la poza del campanario)";
            CFootprint(rock, 0.6f);
            foreach (var (px, py, h) in new[] { (270f, 462f, -0.65f), (412f, 846f, -1.15f), (300f, 812f, -1.15f), (520f, 958f, -1.65f), (585f, 986f, -1.65f), (452f, 905f, -1.4f) })
                CKit("Nenufares", banks, CPx(px, py, h) + Vector3.up * 0.01f, R(0f, 360f), 1f, false);

            // 3. Peñas de las orillas, una tras otra, alineadas con la orilla (las pintadas forman un murete roto).
            Transform rocks = Group("Peñas", banks);
            // Primero las pintadas (COrillaPintada de CorazonPlano), por su píxel: el pie donde el rayo de la pintura toca la orilla,
            // fuera del agua (si cae en ella, se saca al borde de la poza por su lado), alineadas con el cauce y hundidas 5 cm, como
            // asoman en la pintura (de 0,6 a 1,1 m). Las procedurales de después rellenan entre ellas.
            int pintadas = 0;
            var sinSitio = new List<string>();
            foreach (var (px, py, painted) in COrillaPintada)
            {
                string piece = painted;
                Vector3 at = CPixelSuelo(px, py);
                if (!CArroyoCerca(at.x, at.z, out CArroyoMuestra s, out float d, out int lado))
                {
                    sinSitio.Add($"{piece} ({px:0}, {py:0}): lejos del arroyo");
                    continue;
                }
                var (largo, fondo, cima) = CPenas[piece];
                float W = CArroyoAncho(s, lado);
                Vector3 n = new Vector3(s.T.z, 0f, -s.T.x) * lado;
                if (d < W + fondo * 0.35f) at = new Vector3(s.P.x, 0f, s.P.z) + n * (W + fondo * 0.35f);
                // Ni dentro de lo que se recorre ni encima del labio de una cascada (sus dos peñas ya las trae el labio).
                bool labio = false;
                foreach (var cascada in cArroyoCascadas)
                    labio |= new Vector2(at.x - cascada.labio.x, at.z - cascada.labio.z).magnitude < CCascadaMuesca(cascada.pieza) / 2f + largo * 0.5f;
                if (CInsideLimit(at.x, at.z) || CArroyoSinLecho(at.x, at.z) || labio)
                {
                    sinSitio.Add($"{piece} ({px:0}, {py:0}): {(labio ? "labio" : CInsideLimit(at.x, at.z) ? "dentro del límite" : "sin lecho")}");
                    continue;
                }
                at.y = CGround(at.x, at.z) - 0.05f;
                // Que no tape el agua que la pintura enseña detrás: si la tapa, la peña menor y más hundida; si aún la tapa, nada.
                Vector2 top = CPixel(at + Vector3.up * cima);
                if (CArroyoTapado(top.x, top.y, at.z))
                {
                    piece = "Roca_Musgo_A";
                    (largo, fondo, cima) = CPenas[piece];
                    at.y -= 0.2f;
                    top = CPixel(at + Vector3.up * cima);
                    if (CArroyoTapado(top.x, top.y, at.z))
                    {
                        sinSitio.Add($"{painted} ({px:0}, {py:0}): taparía el agua");
                        continue;
                    }
                }
                GameObject go = CKit(piece, rocks, at, CYawX(s.T) + R(-15f, 15f));
                go.name = $"{piece} (pintada en {px:0}, {py:0})";
                CFootprint(at, largo * 0.8f);
                pintadas++;
            }
            Debug.Log($"[El Bosque] Corazón Blanco, orillas: {pintadas} de {COrillaPintada.Length} peñas pintadas en su sitio" +
                      (sinSitio.Count > 0 ? $"; sin sitio: {string.Join(", ", sinSitio)}" : ""));
            // Al pie del campanario, por el lado del agua: peñas grandes sobre su talud, con la cima al nivel de su suelo (en la pintura
            // el campanario asoma sobre un zócalo de peñas con musgo que baja a la poza de la cascada 3).
            {
                Vector2 c = new Vector2(cCampanario.x, cCampanario.z);
                int cerca = 0;
                float mejor = float.MaxValue;
                for (int i = 0; i < cArroyoMuestras.Count; i++)
                {
                    float dd = (new Vector2(cArroyoMuestras[i].P.x, cArroyoMuestras[i].P.z) - c).sqrMagnitude;
                    if (dd < mejor) { mejor = dd; cerca = i; }
                }
                Vector2 hacia = (new Vector2(cArroyoMuestras[cerca].P.x, cArroyoMuestras[cerca].P.z) - c).normalized;
                float a0 = Mathf.Atan2(hacia.y, hacia.x) * Mathf.Rad2Deg;
                int k = 0;
                for (float a = a0 - 80f; a <= a0 + 80f; a += 32f, k++)
                {
                    Vector2 dir = new Vector2(Mathf.Cos(a * Mathf.Deg2Rad), Mathf.Sin(a * Mathf.Deg2Rad));
                    Vector2 q = c + dir * R(2.95f, 3.2f);
                    if (!CArroyoCerca(q.x, q.y, out CArroyoMuestra sq, out float dq, out int lq) || dq > CArroyoAncho(sq, lq) + 1.4f) continue;
                    string piece = "Roca_Musgo_A";
                    var (largo, _, cima) = CPenas[piece];
                    // Bajas y hundidas en el talud: asoman 0,2–0,35 m (en la vuelta a pie las mayores salían como pilares).
                    q -= dir * 0.35f;
                    Vector3 at = new Vector3(q.x, CArroyoTaludCampanario(q.x, q.y) + R(0.2f, 0.35f) - cima, q.y);
                    GameObject go = CKit(piece, rocks, at, CYawX(new Vector3(-dir.y, 0f, dir.x)) + R(-12f, 12f));
                    go.name = $"{piece} (al pie del campanario)";
                    CFootprint(at, largo * 0.7f);
                }
            }
            for (int k = 0; k < cArroyoPozas.Count; k++)
            {
                var (desde, hasta) = cArroyoPozas[k];
                foreach (int lado in new[] { -1, 1 })
                {
                    float metros = R(0.2f, 0.8f);
                    for (int i = desde; i <= hasta; i++)
                    {
                        CArroyoMuestra s = cArroyoMuestras[i];
                        if (s.Metros < metros) continue;
                        if (s.P.z > 25f) continue;
                        if (s.P.z < -26.5f) break;
                        Vector3 right = new Vector3(s.T.z, 0f, -s.T.x), n = right * lado;
                        float W = lado > 0 ? s.Der : s.Izq;
                        bool pisa = lado > 0 ? s.DerPisa : s.IzqPisa;
                        float repisa = s.P.y + CArroyoOrillaBaja;
                        // En la repisa, por los dos lados: bloques bajos y redondeados, medio hundidos, con el musgo arriba y la cima entre
                        // 0,25 y 0,6 sobre el agua (las pintadas no son pilares: asoman de la orilla).
                        string piece = random.NextDouble() < 0.15 ? "Roca_Musgo_B" : "Roca_Musgo_A";
                        var (largo, fondo, cima) = CPenas[piece];
                        Vector3 at = s.P + n * (W + fondo * 0.55f);
                        // La cima entre 0,25 y 0,6 sobre el agua, y al menos 0,15 sobre el suelo que se ve en su sitio: donde la orilla
                        // sube deprisa quedaban 23 enterradas enteras (vuelta a pie del 2026-11-25).
                        at.y = Mathf.Max(s.P.y + R(0.25f, 0.6f), CGround(at.x, at.z) + 0.15f) - cima;
                        if (CArroyoSinLecho(at.x, at.z) || CInsideLimit(at.x, at.z) || !Libre(at, largo * 0.75f)) { metros = s.Metros + 0.4f; continue; }
                        GameObject go = CKit(piece, rocks, at, CYawX(s.T) + R(-18f, 18f));
                        go.name = $"{piece} (poza {k}, {(pisa ? "orilla del claro" : "orilla del bosque")})";
                        CFootprint(at, largo * 0.8f);
                        // En la ladera del claro, si sube bastante sobre la repisa: hiladas de peñas escalonadas, una por cada 0,8 m.
                        if (pisa)
                            for (float e = 0.9f; e <= 3.4f; e += 0.6f)
                            {
                                Vector3 q = s.P + n * (W + e) + s.T * R(-0.3f, 0.3f);
                                if (CInsideLimit(q.x, q.z)) break;
                                float y = CGround(q.x, q.z);
                                if (y < repisa + 0.35f || !Libre(q, 0.5f)) continue;
                                string escalon = random.NextDouble() < 0.25 ? "Roca_Musgo_B" : "Roca_Musgo_A";
                                q.y = y + R(0.2f, 0.4f) - CPenas[escalon].cima;
                                CKit(escalon, rocks, q, CYawX(s.T) + R(-20f, 20f)).name = $"{escalon} (poza {k}, ladera del claro)";
                                CFootprint(q, CPenas[escalon].largo * 0.75f);
                            }
                        metros = s.Metros + largo * 1.55f + R(0.0f, 0.4f);
                    }
                }
            }

            // 4. Matas, lavanda y margaritas en las orillas (en la pintura, entre peña y peña), fuera de lo que se recorre.
            Transform plants = Group("Plantas de las orillas", banks);
            string[] kinds = { "Lavanda_A", "Lavanda_B", "Margaritas_A", "Margaritas_B", "Mata_A", "Hierba_Flores_A", "Lavanda_B", "Margaritas_A" };
            for (int k = 0; k < cArroyoPozas.Count; k++)
            {
                var (desde, hasta) = cArroyoPozas[k];
                foreach (int lado in new[] { -1, 1 })
                {
                    float metros = R(0.3f, 1.2f);
                    for (int i = desde; i <= hasta; i++)
                    {
                        CArroyoMuestra s = cArroyoMuestras[i];
                        if (s.Metros < metros) continue;
                        if (s.P.z > 9f || s.P.z < -26.5f) break;
                        metros = s.Metros + R(1.1f, 2.0f);
                        Vector3 n = new Vector3(s.T.z, 0f, -s.T.x) * lado;
                        float W = lado > 0 ? s.Der : s.Izq;
                        Vector3 at = s.P + n * (W + R(0.55f, 1.3f)) + s.T * R(-0.4f, 0.4f);
                        if (CArroyoSinLecho(at.x, at.z) || CInsideLimit(at.x, at.z) || !Libre(at, 0.3f)) continue;
                        at.y = CGround(at.x, at.z) - 0.02f;
                        CKit(kinds[random.Next(kinds.Length)], plants, at, R(0f, 360f));
                        CFootprint(at, 0.3f);
                    }
                }
            }

            // 5. Sotobosque en la ladera del bosque junto al río (en la pintura, matas bajas hasta el agua), sin tapar el agua desde la
            // cámara de la pintura: se mira la cima de cada mata.
            string[] bajas = { "Mata_A", "Mata_A", "Hierba_Flores_A", "Hierba_Flores_B", "Mata_B", "Lavanda_A" };
            float[] altos = { 1.0f, 1.0f, 0.6f, 0.6f, 1.3f, 0.6f };
            for (int k = 0; k < cArroyoPozas.Count; k++)
            {
                var (desde, hasta) = cArroyoPozas[k];
                float metros = R(0.2f, 0.8f);
                for (int i = desde; i <= hasta; i++)
                {
                    CArroyoMuestra s = cArroyoMuestras[i];
                    if (s.Metros < metros) continue;
                    if (s.P.z > 6f || s.P.z < -26.5f) break;
                    // Junto a las pozas de abajo (de la 3 en adelante), el doble: en la pintura esa orilla está llena hasta el agua.
                    bool abajo = s.P.z < -12.4f;
                    metros = s.Metros + (abajo ? R(0.4f, 0.7f) : R(0.6f, 1.0f));
                    foreach (int lado in new[] { -1, 1 })
                    {
                        if (lado > 0 ? s.DerPisa : s.IzqPisa) continue;
                        Vector3 n = new Vector3(s.T.z, 0f, -s.T.x) * lado;
                        float W = lado > 0 ? s.Der : s.Izq;
                        for (int j = 0; j < (abajo ? 7 : 4); j++)
                        {
                            Vector3 at = s.P + n * (W + R(0.9f, 4.5f)) + s.T * R(-0.5f, 0.5f);
                            if (CArroyoSinLecho(at.x, at.z) || CLimitDistance(at.x, at.z) < 0.3f || !Libre(at, 0.4f)) continue;
                            int t = random.Next(bajas.Length);
                            at.y = CGround(at.x, at.z) - 0.03f;
                            Vector2 top = CPixel(at + Vector3.up * altos[t]);
                            // Las matas que taparían el agua, cambiadas por hierba con flores o lavanda (0,6 m); si aun así la tapan, nada.
                            if (CArroyoTapado(top.x, top.y, at.z) || CArroyoTapado(top.x - 12f, top.y + 6f, at.z) || CArroyoTapado(top.x + 12f, top.y + 6f, at.z))
                            {
                                t = random.Next(2) == 0 ? 2 : 5;
                                top = CPixel(at + Vector3.up * 0.35f);
                                if (CArroyoTapado(top.x, top.y, at.z)) continue;
                            }
                            CKit(bajas[t], plants, at, R(0f, 360f));
                            CFootprint(at, 0.45f);
                        }
                    }
                }
            }
        }

        /// <summary>
        /// ¿Tapa algo que está delante de él el agua que la pintura dibuja en el píxel (px, py)? Se mira el píxel a la cota de cada
        /// poza; si cae sobre su agua y por detrás de <paramref name="zDelante"/>, sí. Lo usa el bosque: en la pintura ninguna copa
        /// tapa el arroyo de abajo (filas 740–1024); en esa franja hay matas bajas, flores y dos vallas.
        /// </summary>
        static bool CArroyoTapado(float px, float py, float zDelante)
        {
            if (cArroyoMuestras == null) return false;
            foreach (float h in new[] { -0.4f, -0.65f, -0.9f, -1.15f, -1.4f, -1.65f })
            {
                Vector3 g = CPx(px, py, h);
                if (g.z <= zDelante + 0.5f || !CArroyoCerca(g.x, g.z, out CArroyoMuestra s, out float d, out int lado)) continue;
                // Solo lo que la pintura enseña: la poza 1 con sus dos saltos (z de 2,5 a 9) y de la cascada 3 hacia abajo (z < −12,4).
                // Lo de arriba y la poza 2 (filas 520–740) van bajo el bosque, también en la pintura.
                if (!(s.P.z < -12.4f || (s.P.z > 2.5f && s.P.z < 9f))) continue;
                if (Mathf.Abs(s.P.y - h) < 0.13f && d < CArroyoAncho(s, lado) + 0.4f) return true;
            }
            return false;
        }

        /// <summary>Gotas que saltan al pie de un salto: puntos claros que suben un poco y caen (sin colisión ni sombra).</summary>
        static void CArroyoGotas(Transform parent, Vector3 local, float ancho, uint seed)
        {
            ParticleSystem ps = JardinParticles(parent, "Gotas", local, seed);
            var main = ps.main;
            main.duration = 2f;
            main.loop = true;
            main.prewarm = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.45f, 0.9f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.5f, 1.1f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.05f, 0.11f);
            main.startColor = new Color(0.95f, 0.97f, 1f, 0.8f);
            main.gravityModifier = 0.9f;
            main.simulationSpace = ParticleSystemSimulationSpace.Local;
            main.maxParticles = 40;
            main.cullingMode = ParticleSystemCullingMode.Pause;
            var emission = ps.emission;
            emission.rateOverTime = 14f * ancho;
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Cone;
            shape.angle = 28f;
            shape.radius = ancho * 0.4f;
            shape.rotation = new Vector3(-70f, 0f, 0f);
            shape.scale = new Vector3(1f, 0.3f, 1f);
            var fade = ps.colorOverLifetime;
            fade.enabled = true;
            fade.color = new ParticleSystem.MinMaxGradient(FadeInOut(0.1f, 0.6f));
            var renderer = ps.GetComponent<ParticleSystemRenderer>();
            renderer.renderMode = ParticleSystemRenderMode.Billboard;
            renderer.sharedMaterial = JardinGlowMaterial();
        }
    }
}
