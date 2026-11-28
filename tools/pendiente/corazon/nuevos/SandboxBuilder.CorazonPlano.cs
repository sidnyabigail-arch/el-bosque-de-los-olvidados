using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Plano del Corazón Blanco en el código: las cifras de Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md, que
    /// salen de plano_corazon.py. Todo lo que la pintura dibuja va en píxeles (px, py) con su altura y se pasa al
    /// mundo con <see cref="CPx"/>; lo que el plano decide en metros (anillo, sello, cotas) va en metros.
    /// Si un número cambia aquí, cambia en el plano el mismo día.
    ///
    /// Convenio: x = derecha de la pantalla, y = arriba, z = fondo. y = 0 es el suelo de la arena; el origen, el
    /// centro del anillo. Rumbo: 0 = norte (+z), 90 = este (+x), 180 = sur (la cámara).
    /// </summary>
    public static partial class SandboxBuilder
    {
        // ---------- Cotas comunes (las de Art/scripts/corazon_base.py, tal cual) ----------
        internal const float CArena = 0f, CFuera = -0.40f, CCimiento = -0.60f, CPretil = 0.35f, CContrahuella = 0.12f;
        // Cara de arriba del pilar del muro, del poste exento y de la peana de los faroles (PILAR_ALTO y POSTE_EXENTO_ALTO de
        // plano_corazon.py, medidos con la pieza sobre la pintura; la peana, del kit «sello»).
        internal const float CPilarAlto = 0.40f, CPosteExentoAlto = 0.83f, CPeanaAlto = 0.14f;
        // Anilla de los hilos dorados en las coordenadas del pilar, en su cara de fuera (dato de encaje del kit «anillo»).
        internal static readonly Vector3 CPilarAnilla = new Vector3(0f, 0.23f, -0.374f);
        internal const float CZonaAlto = 0.12f, CConductoAlto = 0.20f;
        // Tramo alto del sendero del este: sube desde −0,40 por la escalera de cuatro peldaños de 0,12.
        internal const float CSenderoAlto = CFuera + 4 * CContrahuella;

        // ---------- El anillo (§4.1) ----------
        internal const float CAnilloFuera = 10.05f, CAnilloGrueso = 0.55f, CAnilloDentro = CAnilloFuera - CAnilloGrueso;
        internal const float CAnilloEje = CAnilloFuera - CAnilloGrueso / 2f;

        /// <summary>
        /// Pilares con farol del muro: rumbo de cada uno. TABLA ÚNICA (PILARES de plano_corazon.py, medidos con la pieza sobre
        /// la pintura el 2026-11-24): de ella salen los arcos de muro (<see cref="CorazonWallArcs"/>) y la abertura de la
        /// entrada (entre <see cref="CEntradaDesde"/> y <see cref="CEntradaHasta"/>). No repetir estos rumbos en otro sitio.
        /// Todos en el eje del muro, con el giro «rumbo − 180» y Farol_Grande encima.
        /// </summary>
        internal static readonly (string name, float rumbo)[] CPilares =
        {
            ("P01", 40f), ("P03", 97f), ("P04", 132f), ("P05", 170f), ("P06", 196f), ("P07", 218f), ("P08", 263f), ("P10", 322f), ("P11", 332f),
        };
        /// <summary>
        /// Postes con farol exentos, dentro del anillo (POSTES_EXENTOS de plano_corazon.py): píxel del pie del poste en el suelo
        /// de la arena y rumbo; Poste_Farol_Bajo con Farol_Grande a 0,83, giro «rumbo − 180».
        /// </summary>
        internal static readonly (string name, float px, float py, float rumbo)[] CPostesExentos = { ("P02", 1147f, 505f, 90f), ("P09", 400f, 506f, 269f) };
        internal const string CEntradaDesde = "P05", CEntradaHasta = "P06";
        // El muro acaba contra las raíces del árbol en estos rumbos (el árbol sustituye al muro entre ellos).
        internal const float CMuroFinEste = 26f, CMuroFinOeste = 336f;
        // Huecos del muro en los tres nichos. Los NO y NE van girados y cruzan la línea del pretil en diagonal: el hueco va justo
        // donde el nicho la ocupa (NE: su dorso la cruza a r 9,5 en 68,8° y su costado en 75,3°; NO: 286,0° y 289,2°), para que los
        // remates topen con él. Con 65°–79° y 281°–295° quedaban a cada lado del nicho casi un metro de pretil sin muro por el que se
        // veía la arena desde fuera (y la esquina del NE llegaba sola a la cara de fuera, r 10,02).
        internal static readonly (string name, float desde, float hasta)[] CNichoRumbos = { ("NE", 68.5f, 75.5f), ("S", 146f, 162f), ("NO", 285.5f, 289.7f) };

        internal enum CEnd { Pilar, Raices, Nicho }

        internal static float CPilarRumbo(string name)
        {
            foreach (var (n, r) in CPilares)
                if (n == name) return r;
            return float.NaN;
        }

        /// <summary>Arcos de muro entre pilares, nichos, entrada y árbol, con lo que hay en cada punta.</summary>
        internal static List<(float a, float b, CEnd ea, CEnd eb)> CorazonWallArcs()
        {
            var cuts = new List<(float r, CEnd e)> { (CMuroFinEste, CEnd.Raices), (CMuroFinOeste, CEnd.Raices) };
            foreach (var (_, r) in CPilares) cuts.Add((r, CEnd.Pilar));
            foreach (var (_, a, b) in CNichoRumbos) { cuts.Add((a, CEnd.Nicho)); cuts.Add((b, CEnd.Nicho)); }
            cuts.Sort((p, q) => p.r.CompareTo(q.r));
            float e0 = CPilarRumbo(CEntradaDesde), e1 = CPilarRumbo(CEntradaHasta);
            var arcs = new List<(float, float, CEnd, CEnd)>();
            for (int i = 0; i < cuts.Count - 1; i++)
            {
                var (a, ea) = cuts[i];
                var (b, eb) = cuts[i + 1];
                float mid = (a + b) / 2f;
                if (b - a < 0.01f || b <= CMuroFinEste || a >= CMuroFinOeste || (mid >= e0 && mid <= e1)) continue;
                bool inNiche = false;
                foreach (var (_, n0, n1) in CNichoRumbos) inNiche |= mid >= n0 && mid <= n1;
                if (!inNiche) arcs.Add((a, b, ea, eb));
            }
            return arcs;
        }

        /// <summary>Punto a <paramref name="r"/> metros de <paramref name="center"/> en el rumbo dado, a la altura y.</summary>
        internal static Vector3 CPolar(float rumbo, float r, float y = 0f, float cx = 0f, float cz = 0f) =>
            new Vector3(cx + r * Mathf.Sin(rumbo * Mathf.Deg2Rad), y, cz + r * Mathf.Cos(rumbo * Mathf.Deg2Rad));

        internal static float CRumbo(float x, float z) => (Mathf.Atan2(x, z) * Mathf.Rad2Deg + 360f) % 360f;

        /// <summary>Giro (yaw) con el que el eje +x de una pieza queda a lo largo de <paramref name="direction"/>.</summary>
        static float CYawX(Vector3 direction) => Mathf.Atan2(-direction.z, direction.x) * Mathf.Rad2Deg;

        // ---------- El sello (§4.3): gradas concéntricas que retroceden hacia el árbol ----------
        internal static readonly (string name, string piece, float cx, float cz, float r, float top)[] CSello =
        {
            ("Grada 1", "Sello_Grada_1", 0.00f, 0.60f, 3.30f, 0.20f),
            ("Grada 2", "Sello_Grada_2", 0.05f, 1.00f, 2.75f, 0.40f),
            ("Grada 3", "Sello_Grada_3", 0.10f, 1.40f, 2.20f, 0.60f),
            ("Disco del sello", "Sello_Disco", 0.15f, 1.73f, 1.58f, 0.80f),
        };

        /// <summary>Altura de lo pisable de la arena en un punto: la grada más alta que lo cubre, o el adoquín.</summary>
        internal static float CArenaFloor(float x, float z)
        {
            float h = CArena;
            foreach (var (_, _, cx, cz, r, top) in CSello)
                if ((x - cx) * (x - cx) + (z - cz) * (z - cz) < r * r) h = Mathf.Max(h, top);
            return h;
        }

        // ---------- Zonas seguras (§4.4): píxel del centro, a la altura de su cara de arriba ----------
        internal static readonly (string name, float px, float py)[] CZonas = { ("NO", 605f, 410f), ("NE", 968f, 412f), ("SO", 490f, 554f), ("SE", 1062f, 554f) };
        internal const float CZonaFarol = 0.72f;

        internal static Vector3 CZonaCentro(int i)
        {
            Vector3 p = CPx(CZonas[i].px, CZonas[i].py, CZonaAlto);
            return new Vector3(p.x, CArena, p.z);
        }

        // ---------- Nichos de los soportes (§4.5): píxel del pie de la escalera, giro de la pintura y origen ----------
        // Origen: centro de la planta del cuerpo (2,2 × 2,0), a la cota de su pie. El del nicho B lo corrigió el kit «sello» al
        // superponerlo a la pintura (x 8,10 en vez de 8,30). Boca del conducto en coordenadas del nicho, y hacia dónde mira.
        internal static readonly (string name, string piece, float px, float py, float h, float giro, bool through, Vector2 origin, Vector3 mouth)[] CNichos =
        {
            ("Nicho NO (soporte 1)", "Nicho_Soporte_A", 485f, 487f, CArena, -27f, false, new Vector2(-7.87f, 2.56f), new Vector3(1.10f, 0.22f, -0.68f)),
            ("Nicho NE (soporte 2)", "Nicho_Soporte_B", 1082f, 485f, CArena, 27f, false, new Vector2(8.10f, 2.70f), new Vector3(-1.10f, 0.22f, -0.68f)),
            ("Nicho S (soporte 3)", "Nicho_Soporte_C", 952f, 672f, CFuera, 0f, true, new Vector2(4.03f, -7.75f), new Vector3(-0.80f, 0.60f, 1.00f)),
        };
        // Las raíces de los nichos se abren por el suelo hasta 1,4 m fuera del cuerpo: ahí no se pone nada más.
        internal const float CNichoRaices = 1.4f;

        internal static Vector3 CNichoOrigen(int i) => new Vector3(CNichos[i].origin.x, CNichos[i].h, CNichos[i].origin.y);

        /// <summary>Punto del mundo de algo dado en las coordenadas de un nicho.</summary>
        internal static Vector3 CNichoPunto(int i, Vector3 local) => CNichoOrigen(i) + Quaternion.Euler(0f, CNichos[i].giro, 0f) * local;

        /// <summary>¿Cae el punto dentro del cuerpo de algún nicho o de sus raíces (1,4 m alrededor)?</summary>
        internal static bool CNearNiche(Vector3 p, float margin = CNichoRaices)
        {
            for (int i = 0; i < CNichos.Length; i++)
            {
                Vector3 l = Quaternion.Euler(0f, -CNichos[i].giro, 0f) * (p - CNichoOrigen(i));
                if (Mathf.Abs(l.x) < 1.1f + margin && l.z > -1.6f - margin && l.z < 1.0f + margin) return true;
            }
            return false;
        }

        /// <summary>Sitio del cristal en las coordenadas del nicho (encaje del kit «sello»); en el pasante, en el centro.</summary>
        internal static Vector3 CNichoCristal(int i) => CNichos[i].through ? new Vector3(0f, 3 * CContrahuella, 0f) : new Vector3(0f, 0.56f, -0.84f);

        // ---------- Conductos (§4.6): píxeles del eje, a 0,20 ----------
        internal static readonly (string name, float[] pixels)[] CConductos =
        {
            ("Conducto NO", new float[] { 700, 428, 655, 445, 610, 458, 565, 470, 528, 472 }),
            ("Conducto NE", new float[] { 870, 432, 925, 448, 985, 462, 1040, 468, 1062, 470 }),
            ("Conducto S", new float[] { 855, 438, 890, 470, 908, 498, 900, 532, 885, 556, 868, 570, 884, 590 }),
        };

        // ---------- El árbol (§4.7) ----------
        internal static readonly Vector3 CArbolPie = new Vector3(0f, 0f, 7.2f);
        internal const float CTroncoRadio = 2.2f;

        // ---------- Juntas de raíz entre los sectores (§4.2) ----------
        // Rumbo de cada junta y hacia qué lado se curva su S (la central, J3, es una Y que nace del sello a ±8°).
        internal static readonly (string name, float rumbo, float s)[] CJuntas =
        {
            ("J1", 285f, 0.45f), ("J2", 215f, -0.45f), ("J3", 180f, 0f), ("J4", 145f, 0.45f), ("J5", 75f, -0.45f), ("J6", 345f, 0.35f), ("J7", 15f, -0.35f),
        };
        // Sectores del suelo de la arena: de la junta «desde» a la junta «hasta» (rumbos crecientes).
        internal static readonly (string name, int desde, int hasta)[] CSectores =
        {
            ("Corazon_Sector_0", 5, 6), ("Corazon_Sector_1", 1, 0), ("Corazon_Sector_2", 2, 1), ("Corazon_Sector_3", 3, 2),
            ("Corazon_Sector_4", 4, 3), ("Corazon_Sector_5", 6, 4), ("Corazon_Sector_6", 0, 5),
        };
        // Radio de fuera de los sectores: 0,2 m por debajo del muro.
        internal const float CSectorFuera = CAnilloDentro + 0.2f;

        /// <summary>Radio del borde de la grada 1 (círculo de r 3,3 alrededor de (0, 0,6)) en el rumbo dado, visto desde el origen.</summary>
        internal static float CSectorDentro(float rumbo)
        {
            var (_, _, cx, cz, r, _) = CSello[0];
            float sx = Mathf.Sin(rumbo * Mathf.Deg2Rad), sz = Mathf.Cos(rumbo * Mathf.Deg2Rad);
            float cu = cx * sx + cz * sz, c2 = cx * cx + cz * cz;
            return cu + Mathf.Sqrt(Mathf.Max(0f, cu * cu - c2 + r * r));
        }

        /// <summary>Punto de una junta a la fracción t de su largo (0 en la grada 1, 1 bajo el muro): un radio con una S suave.</summary>
        internal static Vector3 CJuntaPoint(int junta, float t)
        {
            var (_, rumbo, s) = CJuntas[junta];
            float r = Mathf.Lerp(CSectorDentro(rumbo), CSectorFuera, t);
            Vector3 p = CPolar(rumbo, r);
            Vector3 side = CPolar(rumbo + 90f, 1f);
            return p + side * (s * Mathf.Sin(2f * Mathf.PI * t) * Mathf.Sin(Mathf.PI * Mathf.Clamp01(t * 1.15f)));
        }

        // ---------- Caminos (§4.8): píxeles a su altura ----------
        // Camino de entrada: del borde de abajo de la pintura al pie de la escalinata (z −10,25), 2,0 m (2,4 en la plaza).
        internal static readonly float[] CCaminoEntrada = { 790, 1024, 772, 950, 760, 880, 757, 800, 755, 720 };
        // Sendero del este (2026-11-25, medido otra vez en la pintura con rejilla de 10 px, por los dos bordes en cada fila): sale del
        // pretil al noreste y baja en S —a la derecha hasta x 1247 en la fila 540, a la izquierda hasta 1187 en la 640 y otra vez a
        // la derecha hasta la escalera—, con 40 a 60 px de ancho (1,0 a 1,4 m). Antes, ocho puntos que la cinta unía con rectas y
        // las dos curvas de abajo 15–25 px más a la izquierda. La curva se suaviza (Catmull-Rom, CSuavizaLinea) y de ella salen la
        // cinta, el bancal, las losas, las vallas y lo que no se planta.
        internal static readonly float[] CSenderoEsteAlto =
        {
            1204, 467, 1213, 480, 1228, 500, 1240, 520, 1247, 540, 1246, 560, 1239, 575, 1224, 590, 1209, 605, 1194, 620, 1187, 640,
            1189, 660, 1201, 680, 1215, 700, 1230, 720, 1248, 740, 1262, 756,
        };
        // Al pie de la escalera gira al oeste (filas 838–915) y va a juntarse con el camino de entrada junto al arco.
        internal static readonly float[] CSenderoEsteBajo = { 1240, 838, 1205, 853, 1160, 866, 1100, 880, 1020, 895, 930, 908, 850, 915 };
        internal const float CCaminoAncho = 2.0f, CCaminoAnchoPlaza = 2.4f, CSenderoAncho = 1.3f;
        // Escalera del sendero: origen al pie, 0,20 por detrás de la tabica de abajo (encaje del kit «anillo»); sube hacia +z hasta
        // la meseta de arriba (+0,48 local, de z 0,70 a 1,20). La tabica de abajo pintada está en (1262, 818) a −0,40 y la meseta en
        // (1268, 765) a +0,08: origen (10,49, −17,07) y giro 9°. (Antes 10,3, −17,3 y 20°, y el bancal la tapaba entera.)
        internal static readonly Vector3 CEscaleraSendero = new Vector3(10.49f, CFuera, -17.07f);
        internal const float CEscaleraSenderoGiro = 9f, CEscaleraSenderoCabeza = 1.2f;
        // Vallas del sendero: píxel del pie de los dos postes de cada tramo pintado. El constructor las pone donde el rayo de la cámara
        // de la pintura toca el suelo (CPixelSuelo: en el bancal, +0,08, no a −0,40), giradas a lo largo de los dos postes, con el
        // travesaño hacia el sendero y apartadas de la cinta si la pisan. Valla_A mide 1,40 entre postes y Valla_B, 1,46.
        internal static readonly (string name, string piece, float px0, float py0, float px1, float py1)[] CVallasSendero =
        {
            ("Valla 1 (izquierda, arriba)", "Valla_A", 1163, 662, 1182, 697),
            ("Valla 2 (derecha)", "Valla_B", 1237, 715, 1291, 741),
            ("Valla 5 (derecha, sobre la escalera)", "Valla_A", 1291, 741, 1304, 763),
            ("Valla 3 (izquierda de la escalera)", "Valla_B", 1177, 802, 1227, 787),
            ("Valla 4 (fuera de la curva de abajo)", "Valla_A", 1175, 882, 1210, 873),
        };
        // Escalinata de la entrada del anillo: centro de su planta abajo, giro 0 (sube hacia la arena).
        internal static readonly Vector3 CEscalinata = new Vector3(-0.7f, CFuera, -9.6f);

        // La subida de C12.03 (§2.1, propuesta; fuera de la pintura): del borde de abajo al acceso del Subbosque. Solo
        // terreno y cinta (decisión 4 del §13): los claros, los refugios B y C y los encuentros se visten después.
        internal static readonly Vector3[] CSubida =
        {
            new Vector3(0.3f, CFuera, -27f), new Vector3(-0.8f, -0.75f, -32f), new Vector3(-3f, -1.4f, -40f), new Vector3(0.2f, -2.0f, -47.5f),
            new Vector3(4f, -2.6f, -55f), new Vector3(2.6f, -3.3f, -62.5f), new Vector3(0f, -4.0f, -70f),
        };
        internal static readonly (string name, float x, float z, float r, float h)[] CClaros = { ("Claro A", -3f, -40f, 6f, -1.4f), ("Claro B", 4f, -55f, 5f, -2.6f) };

        // ---------- El arroyo del oeste (§4.8): píxeles del cauce con la cota del agua, y lo que sigue fuera de la pintura ----------
        // Saltos de 0,25 m (decisión del coordinador, 2026-11-25): la pintura enseña saltos cortos y orillas bajas; los 0,5 m de la
        // primera versión eran una estimación (la pintura no da cotas). El agua va de −0,40 a −1,65 en las cinco cascadas pintadas.
        // El píxel manda: con la cota nueva cada punto cae 0,7–2,8 m más al sur que antes, sobre el agua pintada.
        internal static readonly float[] CArroyoPintado =
        {
            205, 402, -0.40f, 220, 418, -0.40f, 222, 440, -0.65f, 262, 468, -0.65f, 310, 478, -0.65f, 318, 500, -0.90f, 300, 560, -0.90f,
            232, 700, -0.90f, 210, 750, -0.90f, 222, 785, -1.15f, 300, 824, -1.15f, 410, 845, -1.15f, 405, 862, -1.15f, 408, 885, -1.40f,
            440, 905, -1.40f, 465, 915, -1.40f, 468, 940, -1.65f, 530, 962, -1.65f, 610, 1000, -1.65f,
        };
        // Aguas arriba (bajo el bosque del noroeste) y aguas abajo (al suroeste, lejos de la subida), en metros.
        internal static readonly Vector3[] CArroyoArriba = { new Vector3(-17.5f, -0.40f, 24f), new Vector3(-16.3f, -0.40f, 16f), new Vector3(-15.3f, -0.40f, 11.5f) };
        // El último punto pintado (650, 1024) está en el mismo borde de abajo y llevaba el cauce hacia el camino de entrada:
        // fuera del encuadre el arroyo gira al suroeste desde (−3,4, −23,2) y baja dos saltos más, hasta −2,15, lejos de la subida.
        internal static readonly Vector3[] CArroyoAbajo =
        {
            new Vector3(-4.2f, -1.65f, -25.0f), new Vector3(-4.55f, -1.65f, -25.7f), new Vector3(-4.7f, -1.90f, -26.0f), new Vector3(-7.5f, -1.90f, -30f),
            new Vector3(-7.8f, -2.15f, -30.4f), new Vector3(-12f, -2.15f, -36f), new Vector3(-16.5f, -2.15f, -44f), new Vector3(-20f, -2.15f, -52f),
        };

        /// <summary>El cauce entero, de arriba abajo: x, cota del agua, z.</summary>
        internal static List<Vector3> CArroyo()
        {
            var points = new List<Vector3>(CArroyoArriba);
            for (int i = 0; i < CArroyoPintado.Length; i += 3)
                points.Add(CPx(CArroyoPintado[i], CArroyoPintado[i + 1], CArroyoPintado[i + 2]));
            points.AddRange(CArroyoAbajo);
            return points;
        }

        // ---------- Sitios de piezas sueltas (§4.8): píxel, altura y giro ----------
        internal static readonly (string name, string piece, float px, float py, float h, float giro)[] CSitios =
        {
            ("Poste del arco (izquierdo)", "Poste_Farol_Arco", 680, 848, CFuera, 0f), ("Poste del arco (derecho)", "Poste_Farol_Arco", 833, 850, CFuera, 0f),
            // Las vallas del sendero del este van aparte, por los dos postes (CVallasSendero). Los bloques 4, que estaban en el píxel de un
            // poste de valla y caían en medio del sendero, van al montón de sillares pintado a la izquierda (1152, 728).
            ("Bloques 1", "Bloques_A", 615, 855, CFuera, 10f), ("Bloques 2", "Bloques_B", 895, 862, CFuera, -15f),
            ("Bloques 3", "Bloques_A", 905, 940, CFuera, 15f), ("Bloques 4", "Bloques_C", 1152, 728, CFuera, 30f),
            ("Bloques 5", "Bloques_B", 1092, 760, CFuera, 0f),
            ("Barandilla del arroyo 1", "Valla_A", 215, 470, CFuera, 30f), ("Barandilla del arroyo 2", "Valla_B", 395, 905, -0.95f, -15f),
            ("Roca gris 1", "Roca_Gris_A", 1265, 660, CFuera, 0f), ("Roca gris 2", "Roca_Gris_B", 1240, 600, CArena, 30f),
            ("Roca gris 3", "Roca_Gris_A", 1130, 935, CFuera, -20f), ("Roca gris 4", "Roca_Gris_B", 1420, 820, CFuera, 10f),
            // El del oeste es Arbol_Bosque_A y el del este, Arbol_Bosque_B: el kit los midió en estos píxeles (corazon_vegetacion.py).
            // El del este va girado 90° (su copa, de 5,7 × 4,9, da el lado estrecho al sendero): así no tapa nada con la cámara de juego.
            ("Árbol grande del oeste", "Arbol_Bosque_A", 132, 690, CFuera, 0f), ("Árbol grande del este", "Arbol_Bosque_B", 1429, 881, CFuera, 90f),
            ("Árbol del noroeste", "Arbol_Bosque_C", 250, 330, CArena, 0f), ("Árbol del noreste", "Arbol_Bosque_C", 1300, 420, CArena, 40f),
            ("Lavanda 1", "Lavanda_B", 565, 845, CFuera, 0f), ("Lavanda 2", "Lavanda_A", 930, 850, CFuera, 0f),
            ("Lavanda 3", "Lavanda_B", 960, 932, CFuera, 0f), ("Lavanda 4", "Lavanda_A", 1335, 760, CFuera, 0f),
            ("Lavanda 5", "Lavanda_B", 250, 530, CFuera, 0f), ("Lavanda 6", "Lavanda_A", 1240, 625, CArena, 0f),
        };

        // ---------- El suelo pintado (E43, E55, E56, E60, §4.9): matas, flores, bloques y losas sueltas, una a una ----------
        // Contadas en la pintura por zonas (2026-11-25, recortes con rejilla de 20 px): píxel del pie de cada pieza. Se ponen donde
        // el rayo de la cámara de la pintura toca el suelo (CPixelSuelo), con un giro de semilla; si caen en un camino se apartan a
        // su borde. Las seis lavandas y los cinco grupos de bloques de CSitios no se repiten aquí.
        internal static readonly (float px, float py, string piece)[] CSueloPintado =
        {
            // Plaza del arco (al sur del arco, a los dos lados del camino): 15 corros de margaritas, 3 lavandas, 4 bloques, 5 matas, 4 hierbas.
            (577, 836, "Margaritas_A"), (668, 858, "Margaritas_B"), (655, 882, "Margaritas_A"), (728, 918, "Margaritas_B"), (665, 936, "Margaritas_A"),
            (735, 956, "Margaritas_B"), (672, 991, "Margaritas_A"), (815, 850, "Margaritas_B"), (850, 860, "Margaritas_A"), (856, 885, "Margaritas_B"),
            (870, 910, "Margaritas_A"), (866, 926, "Margaritas_B"), (880, 952, "Margaritas_A"), (890, 991, "Margaritas_A"), (912, 996, "Margaritas_B"),
            (568, 872, "Lavanda_B"), (590, 874, "Lavanda_A"), (612, 880, "Lavanda_A"),
            (690, 900, "Bloques_B"), (697, 960, "Bloques_C"), (972, 1012, "Bloques_B"), (625, 872, "Bloques_B"),
            (955, 910, "Mata_B"), (935, 990, "Mata_A"), (968, 1006, "Mata_B"), (592, 1016, "Mata_A"), (640, 1018, "Mata_B"),
            (640, 862, "Hierba_Flores_A"), (845, 968, "Hierba_Flores_B"), (700, 1002, "Hierba_Flores_A"), (622, 902, "Hierba_Flores_B"),
            // Antepatio, al oeste del camino (entre el campanario, el pretil y las raíces del arco): 10 margaritas, 5 lavandas, 13 matas, 2 hierbas.
            (475, 655, "Margaritas_B"), (498, 720, "Margaritas_A"), (520, 714, "Margaritas_B"), (580, 726, "Margaritas_A"), (535, 730, "Margaritas_B"),
            (555, 756, "Margaritas_B"), (605, 768, "Margaritas_A"), (515, 798, "Margaritas_A"), (700, 826, "Margaritas_B"), (707, 771, "Margaritas_B"),
            (525, 700, "Lavanda_A"), (485, 682, "Lavanda_A"), (440, 768, "Lavanda_B"), (463, 764, "Lavanda_B"), (482, 772, "Lavanda_A"),
            (470, 705, "Mata_B"), (560, 702, "Mata_A"), (600, 710, "Mata_B"), (545, 780, "Mata_A"), (578, 790, "Mata_B"), (480, 812, "Mata_A"),
            (522, 838, "Mata_B"), (640, 790, "Hierba_Flores_A"), (615, 745, "Hierba_Flores_B"),
            // ...y las matas de hoja que llenan los huecos entre las raíces del arco (segunda pasada, con lo puesto superpuesto a la pintura).
            (500, 690, "Mata_A"), (590, 830, "Mata_A"), (635, 832, "Mata_B"), (712, 786, "Mata_A"), (650, 748, "Mata_A"), (565, 760, "Mata_B"),
            // Antepatio, al este del camino, y delante del refugio: 11 margaritas, 9 lavandas, 11 matas, una losa suelta, 2 hierbas.
            (905, 746, "Lavanda_B"), (925, 750, "Lavanda_A"), (955, 720, "Lavanda_A"), (985, 725, "Lavanda_A"), (1000, 745, "Lavanda_A"),
            (1100, 818, "Lavanda_B"), (1125, 815, "Lavanda_B"), (1150, 820, "Lavanda_A"), (995, 848, "Lavanda_A"),
            (950, 736, "Margaritas_A"), (966, 742, "Margaritas_B"), (1075, 747, "Margaritas_A"), (1100, 747, "Margaritas_A"), (1113, 752, "Margaritas_B"),
            (880, 772, "Margaritas_B"), (1045, 782, "Margaritas_A"), (800, 795, "Margaritas_B"), (810, 826, "Margaritas_B"), (1015, 855, "Margaritas_B"),
            (1078, 860, "Margaritas_B"),
            (930, 772, "Mata_B"), (970, 778, "Mata_A"), (1010, 772, "Mata_B"), (980, 832, "Mata_A"), (1020, 828, "Mata_B"), (1060, 842, "Mata_A"),
            (1130, 702, "Mata_A"), (1165, 712, "Mata_B"), (900, 836, "Mata_A"), (940, 838, "Mata_B"), (870, 815, "Mata_A"),
            (1013, 866, "Losa_A"), (900, 800, "Hierba_Flores_A"), (1040, 805, "Hierba_Flores_B"),
            // Sendero del este y contorno este del anillo: 13 margaritas, 7 lavandas, 3 rocas grises, 18 matas, 2 hierbas.
            (1205, 456, "Margaritas_B"), (1320, 524, "Margaritas_A"), (1200, 573, "Margaritas_B"), (1155, 610, "Margaritas_A"), (1128, 633, "Margaritas_B"),
            (1220, 635, "Margaritas_B"), (1255, 696, "Margaritas_B"), (1335, 696, "Margaritas_A"), (1317, 738, "Margaritas_B"), (1268, 854, "Margaritas_B"),
            (1140, 902, "Margaritas_A"), (1160, 906, "Margaritas_B"), (1273, 917, "Margaritas_B"),
            (1275, 522, "Lavanda_A"), (1350, 572, "Lavanda_A"), (1355, 770, "Lavanda_B"), (1368, 772, "Lavanda_A"), (1287, 850, "Lavanda_A"),
            (985, 938, "Lavanda_A"), (1005, 942, "Lavanda_B"),
            (1310, 594, "Roca_Gris_A"), (1320, 844, "Roca_Gris_A"), (1225, 920, "Roca_Gris_B"),
            (1215, 508, "Mata_A"), (1290, 503, "Mata_B"), (1285, 648, "Mata_A"), (1200, 428, "Mata_A"), (1235, 418, "Mata_B"), (1110, 606, "Mata_A"),
            (1135, 668, "Mata_B"), (1250, 868, "Mata_A"), (1300, 872, "Mata_B"),
            // ...y la franja de matas entre el tramo bajo del sendero y el bosque del sur (la pintura la tiene llena hasta las losas).
            (1000, 930, "Mata_A"), (1045, 950, "Mata_B"), (1090, 962, "Mata_A"), (1170, 950, "Mata_B"), (1258, 938, "Mata_A"), (1300, 915, "Mata_B"),
            (1060, 992, "Mata_A"), (1140, 988, "Mata_B"), (1210, 982, "Mata_A"),
            (1190, 540, "Hierba_Flores_A"), (1180, 640, "Hierba_Flores_B"),
            // Contorno oeste del anillo, el campanario y el bosque del arroyo: 6 margaritas, 6 lavandas, 5 matas y una peña.
            (275, 548, "Lavanda_B"), (295, 543, "Lavanda_A"), (253, 556, "Lavanda_A"), (180, 612, "Lavanda_B"), (213, 588, "Lavanda_A"), (270, 862, "Lavanda_B"),
            (350, 418, "Margaritas_B"), (193, 652, "Margaritas_B"), (182, 762, "Margaritas_A"), (202, 762, "Margaritas_B"), (255, 912, "Margaritas_A"),
            (285, 907, "Margaritas_B"),
            (310, 560, "Mata_A"), (345, 573, "Mata_B"), (380, 565, "Mata_A"), (330, 590, "Mata_A"), (350, 520, "Mata_B"), (215, 582, "Roca_Musgo_A"),
        };

        // Peñas con musgo de las orillas del arroyo (E52), por su píxel (el pie, donde tocan el agua o la orilla). La pintura pone una
        // hilera casi continua de peñas lila de 0,8–1,2 m: en la orilla del claro de las pozas 4 y 5 forman la pared que sube al suelo de
        // fuera; en la del bosque y alrededor de las cascadas 1 a 3, sueltas. Las procedurales de CorazonArroyo rellenan entre ellas.
        internal static readonly (float px, float py, string piece)[] COrillaPintada =
        {
            // Poza 1 y cascadas 1 y 2 (la de las tres peñas).
            (255, 450, "Roca_Musgo_A"), (290, 442, "Roca_Musgo_B"), (330, 452, "Roca_Musgo_A"), (352, 470, "Roca_Musgo_A"), (265, 517, "Roca_Musgo_B"),
            (300, 509, "Roca_Musgo_A"),
            // Cascada 3 y poza 3, por las dos orillas (bajo el campanario, las dos grandes).
            (150, 715, "Roca_Musgo_B"), (205, 747, "Roca_Musgo_B"), (227, 768, "Roca_Musgo_A"), (246, 772, "Roca_Musgo_A"), (206, 792, "Roca_Musgo_A"),
            (310, 802, "Roca_Musgo_B"), (345, 796, "Roca_Musgo_B"),
            // Cascada 4 y pozas 4 y 5: la orilla del bosque, sueltas; la del claro, la pared de peñas.
            (226, 892, "Roca_Musgo_B"), (340, 872, "Roca_Musgo_A"), (375, 877, "Roca_Musgo_A"), (430, 874, "Roca_Musgo_A"), (440, 947, "Roca_Musgo_A"),
            (480, 906, "Roca_Musgo_B"), (515, 890, "Roca_Musgo_A"), (505, 933, "Roca_Musgo_A"), (550, 943, "Roca_Musgo_B"), (577, 958, "Roca_Musgo_A"),
            (615, 970, "Roca_Musgo_B"),
        };

        // Píxel de apoyo de lo que va con su sitio propio en la pintura (§3).
        internal static readonly Vector2 CArcoPixel = new Vector2(757f, 815f), CCampanarioPixel = new Vector2(335f, 700f), CRefugioFrentePixel = new Vector2(1075f, 700f);
        internal static readonly Vector2 CAlfombraPixel = new Vector2(1060f, 707f), CRuinaEstePixel = new Vector2(1110f, 815f), CRuinaOestePixel = new Vector2(410f, 845f);
        // El campanario va con giro 0 (el arco pintado es simétrico; con −30° la concha no casaba al superponer el kit).
        internal const float CCampanarioGiro = 0f, CRefugioGiro = -10f, CRuinasGiro = 10f;

        // ---------- Encajes del kit «refugios» ([encaje] de corazon_refugios.py), en las coordenadas de su pieza ----------
        // Campanario: concha de 5,30 × 2,80 con el arco en z = 0 y el dorso hasta z = 2,60; murete de delante en media elipse de
        // 2,65 × 1,55 (eje del muro 2,50 × 1,40) con la entrada de 42° a 86° desde −z hacia +x (1,1 m de paso libre). Bastidor,
        // pedestal (girado +35°) con la campana grande, farol de la clave y las cinco campanas (B, A, B, A, B; asa en su gancho).
        internal static readonly Vector3 CBastidorLocal = new Vector3(0f, 0f, 0.92f), CPedestalLocal = new Vector3(1.10f, 0f, -0.95f);
        internal const float CPedestalGiro = 35f;
        // Anilla de los hilos dorados del pedestal, en sus coordenadas (cara +x de la cornisa; [encaje] del kit «refugios»).
        internal static readonly Vector3 CPedestalAnilla = new Vector3(0.37f, 0.995f, 0f);
        internal static readonly Vector3 CCampanaGrandeLocal = new Vector3(1.10f, 1.08f, -0.95f), CCampanarioFarol = new Vector3(0f, 2.36f, 0.08f);
        internal static readonly (string piece, Vector3 at)[] CCampanas =
        {
            ("Campana_B", new Vector3(-1.447f, 1.220f, 0.851f)), ("Campana_A", new Vector3(-0.797f, 1.220f, 1.345f)), ("Campana_B", new Vector3(0f, 1.220f, 1.520f)),
            ("Campana_A", new Vector3(0.797f, 1.220f, 1.345f)), ("Campana_B", new Vector3(1.447f, 1.220f, 0.851f)),
        };
        internal const float CCampanarioMuroA = 2.65f, CCampanarioMuroB = 1.55f, CCampanarioGrueso = 0.30f;
        // Refugio del este: fondo de 1,80; el frente pintado está 0,90 delante del origen (origen en (+6,64, −0,40, −10,01)).
        internal const float CRefugioFrente = 0.90f;
        internal static readonly Vector3 CRefugioFarol = new Vector3(-0.125f, 1.296f, -0.700f);
        internal static readonly (string piece, Vector3 at, float giro)[] CRefugioMuebles =
        {
            ("Alfombra", new Vector3(-0.42f, 0f, -1.27f), 50f), ("Jergon", new Vector3(0.02f, 0f, -0.26f), -90f), ("Fardo_Mantas", new Vector3(-0.58f, 0f, -0.60f), 0f),
            ("Tinaja_Planta", new Vector3(0.32f, 0f, -0.95f), 0f), ("Caja_Madera", new Vector3(-0.55f, 0f, 0.22f), 8f),
        };
        // Arco de raíces: sus dos postes con farol respecto a su origen (encaje del kit «raíces»).
        internal static readonly Vector3[] CArcoPostes = { new Vector3(-1.60f, 0f, -1.70f), new Vector3(1.60f, 0f, -1.80f) };

        // ---------- Árboles del kit «vegetación» ([encaje] de corazon_vegetacion.py) ----------
        // Radio del tronco y alto de su colisión, y caja de la copa en las coordenadas del árbol: con ella se decide la ocultación
        // y que ninguna copa tape lo pisable. Miden lo que la pintura: copas de 5,2 a 6,6 m (las de fondo, de 8,9 y 10) y de 5,7 a
        // 7,9 m de alto, no los 9 a 12 m del primer catálogo.
        internal static readonly Dictionary<string, (float trunk, float trunkHeight, Bounds crown)> CArboles = new Dictionary<string, (float, float, Bounds)>
        {
            ["Arbol_Bosque_A"] = (0.55f, 2.7f, CCaja(-2.60f, 2.60f, 3.23f, 5.66f, -2.26f, 2.67f)),
            ["Arbol_Bosque_B"] = (0.55f, 3.8f, CCaja(-2.92f, 2.78f, 4.35f, 6.82f, -2.27f, 2.63f)),
            ["Arbol_Bosque_C"] = (0.55f, 3.2f, CCaja(-3.30f, 3.30f, 4.17f, 7.71f, -2.90f, 3.16f)),
            ["Arbol_Fondo_A"] = (0.44f, 2.5f, CCaja(-4.33f, 4.59f, 2.54f, 7.04f, -3.48f, 2.57f)),
            ["Arbol_Fondo_B"] = (0.42f, 2.5f, CCaja(-5.12f, 4.91f, 2.79f, 7.15f, -2.01f, 2.46f)),
        };

        internal static Bounds CCaja(float x0, float x1, float y0, float y1, float z0, float z1)
        {
            var b = new Bounds();
            b.SetMinMax(new Vector3(x0, y0, z0), new Vector3(x1, y1, z1));
            return b;
        }

        // ---------- Raíces tendidas (§7: «al pie del arco, del árbol y de los nichos») ----------
        // Cada una: extremo grueso (el −x de la pieza, que empalma con la pata del arco, la raíz del árbol o el nicho) y la punta
        // que se hunde en la tierra. El constructor la pone a lo largo de esa recta y la inclina con el suelo.
        //   Arco: una clara a cada lado (la oscura larga de la izquierda, pintada de la pata a (495, 775), va en el aire y es del arco).
        //   Árbol: tres que siguen por el montículo las raíces del fondo que pasan sobre el pretil (puntas del encaje del árbol).
        //   Nichos: en el NO y el NE, la que cierra el rincón entre el dorso del nicho y el pretil (sale de detrás del dorso y sigue
        //   la cara de dentro del pretil a r ≈ 8,9, sin llegar a los faroles de las zonas). El S no lleva: a un lado tiene la
        //   escalinata y el camino y al otro el refugio, pegado a sus peldaños.
        // La «punta» da solo la dirección: la pieza mide lo que mide (A 4,5, B 3,5, C 3,0).
        internal static readonly (string name, string piece, Vector2 thick, Vector2 tip)[] CRaicesTendidas =
        {
            // La raíz oscura larga de la izquierda del arco ya no es una tendida: va en el aire, de la pata a 1,85 m hasta hundirse a 4 m
            // (es parte de Arco_Raices desde la ronda 2 del kit «raíces»).
            // Hacia el noroeste: hacia el oeste llegaba a la orilla del arroyo (vuelta a pie de la ronda 2 del río).
            ("Arco, raíz clara de la izquierda", "Raiz_Tendida_C", new Vector2(-2.40f, -17.30f), new Vector2(-5.10f, -16.20f)),
            ("Arco, raíz clara de la derecha", "Raiz_Tendida_A", new Vector2(1.70f, -17.00f), new Vector2(5.88f, -18.67f)),
            ("Árbol, raíz del fondo 343°", "Raiz_Tendida_C", new Vector2(-5.15f, 10.43f), new Vector2(-7.70f, 12.02f)),
            ("Árbol, raíz del fondo 2°", "Raiz_Tendida_A", new Vector2(0.75f, 12.21f), new Vector2(1.42f, 16.66f)),
            ("Árbol, raíz del fondo 21°", "Raiz_Tendida_C", new Vector2(5.85f, 10.00f), new Vector2(8.56f, 11.30f)),
            ("Nicho NO, rincón del pretil", "Raiz_Tendida_B", new Vector2(-7.95f, 3.72f), new Vector2(-6.00f, 6.58f)),
            ("Nicho NE, rincón del pretil", "Raiz_Tendida_C", new Vector2(8.05f, 3.95f), new Vector2(6.25f, 6.30f)),
        };

        // ---------- Límite de lo que se recorre (§2): por dentro de la primera fila del bosque y por la orilla este del arroyo ----------
        // En el sentido de las agujas del reloj visto desde arriba, empezando detrás del árbol. Cada lado es un muro invisible.
        // Al norte del árbol no se llega: detrás de sus raíces el límite va pegado al pretil (r 10,25) de 28° a 332°.
        internal static readonly Vector2[] CLimite =
        {
            new Vector2(0f, 10.25f), new Vector2(4.84f, 9.09f), new Vector2(8.5f, 8.6f), new Vector2(12.4f, 4.5f), new Vector2(12.6f, 1.5f),
            // Por el este del sendero, de z −6 a −19,5, el límite va a x 11,5 (1,1 m o más por fuera del borde del sendero): más allá,
            // la copa del árbol grande del este taparía la franja con la cámara de juego.
            new Vector2(12.8f, -2f), new Vector2(12.4f, -6f), new Vector2(11.5f, -9f), new Vector2(11.5f, -14f), new Vector2(11.5f, -17f),
            new Vector2(11.2f, -19.5f), new Vector2(10f, -22f), new Vector2(7.5f, -23.8f), new Vector2(4f, -24.2f), new Vector2(3f, -26.5f),
            new Vector2(3.2f, -31.5f), new Vector2(4.6f, -36f), new Vector2(4.6f, -45.5f), new Vector2(4.5f, -49f), new Vector2(8.8f, -50f),
            new Vector2(10.6f, -55f), new Vector2(9.6f, -59.5f), new Vector2(5.5f, -65f), new Vector2(3.5f, -71f), new Vector2(-3.5f, -71f),
            new Vector2(-3.2f, -66f), new Vector2(-1.6f, -61.5f), new Vector2(-2.6f, -55f), new Vector2(-2.2f, -51f), new Vector2(-4.6f, -48f),
            new Vector2(-9.2f, -45f), new Vector2(-10.6f, -40f), new Vector2(-9f, -34.5f), new Vector2(-3.8f, -31f), new Vector2(-2.2f, -26.5f),
            // Orilla este del arroyo: por lo alto de la orilla (su ancho crece con lo honda que va el agua).
            // Junto al camino de entrada el límite va 0,3 m más al este que antes: entre él y el agua cabe la ladera que baja del claro
            // a la orilla (SandboxBuilder.CorazonArroyo.cs).
            new Vector2(-2.0f, -22.7f), new Vector2(-1.7f, -19.9f), new Vector2(-4.1f, -17.4f), new Vector2(-5.6f, -16.3f), new Vector2(-7.0f, -13.9f),
            // El campanario (centro (−9,9, −10,9), giro 0) está sobre la orilla: el límite pasa 0,10 por dentro de la cara de dentro
            // de su muro, desde la jamba sur de la entrada (42° desde −z) por la media elipse del murete (2,25 × 1,15) y la concha
            // (r 2,25) hasta la espalda (rumbo 330). Un círculo de r 2,45 dejaba fuera el interior de delante.
            new Vector2(-8.39f, -11.75f), new Vector2(-9.13f, -11.98f), new Vector2(-9.90f, -12.05f), new Vector2(-10.85f, -11.94f),
            new Vector2(-11.62f, -11.64f), new Vector2(-12.07f, -11.20f), new Vector2(-12.15f, -10.90f), new Vector2(-11.85f, -9.78f),
            new Vector2(-11.03f, -8.95f),
            new Vector2(-10.28f, 0f), new Vector2(-10.3f, 3.6f), new Vector2(-10f, 5.6f), new Vector2(-8.5f, 9.6f), new Vector2(-4.84f, 9.09f),
        };

        internal static bool CInsideLimit(float x, float z)
        {
            bool inside = false;
            for (int i = 0, j = CLimite.Length - 1; i < CLimite.Length; j = i++)
            {
                Vector2 a = CLimite[i], b = CLimite[j];
                if ((a.y > z) != (b.y > z) && x < (b.x - a.x) * (z - a.y) / (b.y - a.y) + a.x) inside = !inside;
            }
            return inside;
        }

        /// <summary>Distancia al límite: negativa dentro de lo que se recorre, positiva fuera.</summary>
        internal static float CLimitDistance(float x, float z)
        {
            float best = float.MaxValue;
            var p = new Vector2(x, z);
            for (int i = 0, j = CLimite.Length - 1; i < CLimite.Length; j = i++)
            {
                Vector2 a = CLimite[j], b = CLimite[i], ab = b - a;
                float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-6f));
                best = Mathf.Min(best, Vector2.Distance(p, a + ab * t));
            }
            return CInsideLimit(x, z) ? -best : best;
        }

        /// <summary>Distancia en planta a una polilínea y la altura (y) del punto más cercano.</summary>
        internal static float CPolylineDistance(IList<Vector3> line, float x, float z, out float height, out float along)
        {
            float best = float.MaxValue, run = 0f;
            height = line[0].y;
            along = 0f;
            for (int i = 0; i < line.Count - 1; i++)
            {
                Vector3 a = line[i], b = line[i + 1];
                float dx = b.x - a.x, dz = b.z - a.z, length2 = dx * dx + dz * dz, length = Mathf.Sqrt(length2);
                float t = Mathf.Clamp01(((x - a.x) * dx + (z - a.z) * dz) / Mathf.Max(length2, 1e-8f));
                float px = a.x + dx * t - x, pz = a.z + dz * t - z, d = px * px + pz * pz;
                if (d < best)
                {
                    best = d;
                    height = Mathf.Lerp(a.y, b.y, t);
                    along = run + length * t;
                }
                run += length;
            }
            return Mathf.Sqrt(best);
        }

        /// <summary>
        /// Polilínea de un conducto (§4.6): sus píxeles a 0,20 y, al final, la boca de su nicho (kit «sello»). Los últimos
        /// puntos pintados que pasan de largo la boca se quitan, para que no haga un quiebro.
        /// </summary>
        internal static List<Vector3> CConductoLine(int c)
        {
            List<Vector3> line = CPixelLine(CConductos[c].pixels, CConductoAlto);
            Vector3 mouth = CNichoPunto(c, CNichos[c].mouth);
            float D(Vector3 p) => new Vector2(p.x - mouth.x, p.z - mouth.z).magnitude;
            while (line.Count >= 2 && D(line[line.Count - 1]) > D(line[line.Count - 2])) line.RemoveAt(line.Count - 1);
            line.Add(new Vector3(mouth.x, CConductoAlto, mouth.z));
            return line;
        }

        /// <summary>Polilínea del mundo a partir de pares de píxeles a una altura.</summary>
        internal static List<Vector3> CPixelLine(float[] pixels, float h)
        {
            var line = new List<Vector3>();
            for (int i = 0; i + 1 < pixels.Length; i += 2) line.Add(CPx(pixels[i], pixels[i + 1], h));
            return line;
        }

        // Caminos ya en el mundo (los mismos puntos sirven para la cinta, el terreno, las losas y el límite de lo plantado).
        internal static List<Vector3> CEntradaLine()
        {
            List<Vector3> line = CPixelLine(CCaminoEntrada, CFuera);
            line.Add(new Vector3(CEscalinata.x + 0.05f, CFuera, CEscalinata.z - 0.65f));
            return line;
        }

        internal static List<Vector3> CEsteAltoLine()
        {
            List<Vector3> line = CPixelLine(CSenderoEsteAlto, CSenderoAlto);
            // Acaba en el borde de arriba de la meseta de la escalera (z 1,22 local): metida en la meseta, su borde quedaba sobre la
            // rampa del bancal junto a los dados y asomaba 0,13 m.
            line.Add(CEscaleraSendero + Quaternion.Euler(0f, CEscaleraSenderoGiro, 0f) * new Vector3(0f, 0f, CEscaleraSenderoCabeza + 0.02f) + Vector3.up * (CSenderoAlto - CFuera));
            return CSuavizaLinea(line);
        }

        internal static List<Vector3> CEsteBajoLine()
        {
            // Empieza delante de la tabica de abajo (en z −0,2 local): por encima del primer peldaño quedaría la cinta bajo él.
            var line = new List<Vector3> { CEscaleraSendero + Quaternion.Euler(0f, CEscaleraSenderoGiro, 0f) * new Vector3(0f, 0f, -0.3f) };
            line.AddRange(CPixelLine(CSenderoEsteBajo, CFuera));
            return CSuavizaLinea(line);
        }

        /// <summary>
        /// La polilínea como curva (Catmull-Rom centrípeta por sus puntos, una muestra cada <paramref name="step"/> m): pasa por todos
        /// los puntos medidos y no hace codos entre ellos.
        /// </summary>
        internal static List<Vector3> CSuavizaLinea(List<Vector3> pts, float step = 0.25f)
        {
            if (pts.Count < 3) return pts;
            var dense = new List<Vector3>();
            for (int i = 0; i < pts.Count - 1; i++)
            {
                Vector3 p1 = pts[i], p2 = pts[i + 1];
                Vector3 p0 = i > 0 ? pts[i - 1] : p1 + (p1 - p2), p3 = i + 2 < pts.Count ? pts[i + 2] : p2 + (p2 - p1);
                float t0 = 0f, t1 = t0 + Mathf.Sqrt(Vector3.Distance(p0, p1)), t2 = t1 + Mathf.Sqrt(Vector3.Distance(p1, p2)), t3 = t2 + Mathf.Sqrt(Vector3.Distance(p2, p3));
                int n = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(p1, p2) / step));
                for (int k = 0; k < n; k++)
                {
                    float t = Mathf.Lerp(t1, t2, k / (float)n);
                    Vector3 a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1, a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2;
                    Vector3 a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3;
                    Vector3 b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2, b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3;
                    dense.Add((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2);
                }
            }
            dense.Add(pts[pts.Count - 1]);
            return dense;
        }
    }
}
