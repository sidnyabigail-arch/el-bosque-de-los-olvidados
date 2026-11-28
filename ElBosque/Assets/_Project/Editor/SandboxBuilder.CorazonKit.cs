using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Piezas y materiales del Corazón Blanco. Las piezas salen de los kits de Blender de
    /// Art/scripts/corazon_*.py, exportados a Art/CorazonBlanco/region/fbx/Corazon_*.fbx y copiados por
    /// tools/region/integra.sh a Art/Models/Corazon; se buscan por nombre. Mientras una pieza no exista en
    /// ningún FBX, <see cref="CKit"/> pone en su sitio una PIEZA DE PRUEBA con el mismo nombre, las medidas del
    /// catálogo (§8 de Art/CorazonBlanco/region/PLANO-CORAZON-BLANCO.md) y el color de su material: así la
    /// escena se construye entera desde el primer día y cada pieza se sustituye sola cuando llega su FBX, en el
    /// mismo objeto, con la misma posición, el mismo giro y escala 1.
    ///
    /// Cada clave de material de Blender (corazon_base.INFO_MATERIAL) se traduce a un material del juego
    /// (Dibujo.shader) en Materials/Corazon, con el color medido en la pintura dividido por la luz de la escena
    /// (<see cref="CSeen"/>).
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string CorazonModelFolder = Root + "/Art/Models/Corazon";
        const string CorazonMaterialFolder = Root + "/Materials/Corazon";
        const string CorazonTextureFolder = Root + "/Art/Textures/Corazon";

        // ---------- Luz de la escena, en lineal (la de BuildCorazonLighting; si cambia allí, cambia aquí) ----------
        // Medida en la pintura (fase 6, 2026-11-25; cifras en el §1 del plano): anochecer azul, sin sol. Lo lejano del árbol
        // está a oscuras y frío (hierba del borde (65, 86, 80), copas del bosque (44, 53, 64) con luces de arriba (61, 85, 93));
        // la arena y sus orillas, cálidas (adoquín (153, 124, 120), hierba junto al pretil (126, 115, 83)). Con una piedra gris
        // lila, la misma en los dos sitios, la luz de la arena sale cálida (≈ 1, 0,67, 0,56) y la del borde, fría y cuatro veces
        // más débil. Por eso:
        //   · la luz direccional es el cielo del anochecer: fría, tenue, del norte y de arriba (alumbra las caras de arriba y
        //     deja en penumbra las que miran a la cámara de la pintura);
        //   · el calor lo ponen las luces puntuales: el resplandor del árbol sobre la arena (CArenaPool, SandboxBuilder.
        //     CorazonEfectos.cs), las del árbol y los charcos ámbar de los faroles.
        const float CLuzR = 0.63f, CLuzG = 0.73f, CLuzB = 1f, CLuzIntensidad = 0.5f, CLuzElevacion = 65f;
        // Ambiente del anochecer (lineal): bajo, para que las caras de arriba del bosque se separen de sus sombras (en la
        // pintura, cuatro veces más claras).
        const float CCieloR = 0.05f, CCieloG = 0.07f, CCieloB = 0.13f;
        const float CHorizonteR = 0.04f, CHorizonteG = 0.05f, CHorizonteB = 0.09f;
        const float CSueloR = 0.02f, CSueloG = 0.02f, CSueloB = 0.035f;
        // Tono de las caras en sombra (sRGB): azul lila del anochecer.
        static Color CorazonShade => new Color(0.6f, 0.6f, 0.8f);
        // Lo que pone el resplandor del árbol (más los faroles cercanos) en el suelo de la arena, en lineal: lo que falta para
        // que el adoquín gris lila salga rosado. Las caras que miran a la cámara dentro del anillo reciben una parte (pool 0,4).
        static readonly Vector3 CArenaLight = new Vector3(0.87f, 0.5f, 0.22f);

        static Vector3 CMainLinear => new Vector3(Mathf.GammaToLinearSpace(CLuzR), Mathf.GammaToLinearSpace(CLuzG), Mathf.GammaToLinearSpace(CLuzB)) * CLuzIntensidad;

        /// <summary>Lo que recibe una cara de arriba lejos del árbol (el cielo de lleno, con el realce de 0,1, más el ambiente).</summary>
        static Vector3 CorazonTopLight => CMainLinear * 1.09f + new Vector3(CCieloR, CCieloG, CCieloB) * 0.45f;

        /// <summary>Lo que recibe una cara que mira a la cámara de la pintura: tono de sombra por la luz, más el ambiente de lado.</summary>
        static Vector3 CorazonShadeLight
        {
            get
            {
                Color s = CorazonShade.linear;
                Vector3 main = CMainLinear;
                Vector3 side = new Vector3(CCieloR, CCieloG, CCieloB) * 0.6f + new Vector3(CHorizonteR, CHorizonteG, CHorizonteB) * 0.4f;
                return new Vector3(s.r * main.x, s.g * main.y, s.b * main.z) + side * 0.45f;
            }
        }

        /// <summary>
        /// Color de material con el que una cara en penumbra (o de arriba) se ve del color dado (0–255, medido en la pintura).
        /// <paramref name="pool"/>: qué parte del resplandor de la arena (<see cref="CArenaLight"/>) recibe: 1 el suelo de la arena,
        /// 0,4 las caras del anillo que miran a la cámara, 0 lo lejano del árbol.
        /// </summary>
        static Color CSeen(float r, float g, float b, bool top = false, float pool = 0f)
        {
            Vector3 light = (top ? CorazonTopLight : CorazonShadeLight) + CArenaLight * pool;
            Color target = new Color(r / 255f, g / 255f, b / 255f).linear;
            return new Color(Mathf.Min(target.r / light.x, 1f), Mathf.Min(target.g / light.y, 1f), Mathf.Min(target.b / light.z, 1f)).gamma;
        }

        /// <summary>
        /// Como <see cref="CSeen"/> para lo que además brilla un poco (la copa del árbol, que es la lámpara de la escena): el
        /// sombreador suma la emisión, que es el mismo color por <paramref name="emission"/>; al pasar a lineal vale e^2,2, y
        /// cuenta como una luz blanca más. Así la copa sale del color pintado aunque el cielo del anochecer sea frío.
        /// </summary>
        static Color CSeenGlow(float r, float g, float b, float emission, bool top = false, float pool = 0f)
        {
            float e = Mathf.Pow(emission, 2.2f);
            Vector3 light = (top ? CorazonTopLight : CorazonShadeLight) + CArenaLight * pool + new Vector3(e, e, e);
            Color target = new Color(r / 255f, g / 255f, b / 255f).linear;
            return new Color(Mathf.Min(target.r / light.x, 1f), Mathf.Min(target.g / light.y, 1f), Mathf.Min(target.b / light.z, 1f)).gamma;
        }

        static Color CHojaSombra => new Color(0.95f, 0.8f, 0.7f);

        /// <summary>
        /// Como <see cref="CSeen"/> para una cara de arriba lejos del árbol, pero sin recortar a 1: el cielo del anochecer casi no
        /// tiene rojo, y el verde amarillento de las hojas altas del bosque (142, 152, 122) pide un rojo de material de 1,25.
        /// </summary>
        static Color CSeenLeaf(float r, float g, float b)
        {
            Vector3 light = CorazonTopLight;
            Color target = new Color(r / 255f, g / 255f, b / 255f).linear;
            return new Color(Mathf.LinearToGammaSpace(target.r / light.x), Mathf.LinearToGammaSpace(target.g / light.y), Mathf.LinearToGammaSpace(target.b / light.z));
        }

        static JardinMaterial CShaded(JardinMaterial m, Color shade)
        {
            m.Shade = shade;
            return m;
        }

        static JardinMaterial CM(string name, Color color) => new JardinMaterial { Name = "Corazon " + name, Color = color };

        static JardinMaterial CTile(string name, Color color, string tile, float meters) =>
            new JardinMaterial { Name = "Corazon " + name, Color = color, Tile = tile, Meters = meters };

        static JardinMaterial CSheet(string name, Color color, JardinWind wind = JardinWind.None) =>
            new JardinMaterial { Name = "Corazon " + name, Color = color, TwoSided = true, Wind = wind, ShadeThreshold = 0.25f, LightWrap = 0.35f };

        /// <summary>Material que brilla: color sRGB (0–255) de la pintura y cuánto brilla (cerca de 1 para que no se queme a blanco).</summary>
        static JardinMaterial CGlow(string name, float r, float g, float b, float emission = 1f, bool twoSided = false) =>
            new JardinMaterial { Name = "Corazon " + name, Color = new Color(r / 255f, g / 255f, b / 255f), Emission = emission, TwoSided = twoSided };

        // Clave de Blender → material del juego. Los colores son «lo que se ve en la pintura» (§5 y §11 del plano):
        // suelos, discos y copas, como caras de arriba; muros, pilares, nichos, arcos y troncos, como caras que miran
        // a la cámara. Sin texturas todavía (fase 6: Art/scripts/texturas_corazon.py): si existe la de la tabla, se usa.
        static Dictionary<string, JardinMaterial> corazonMaterials;

        static Dictionary<string, JardinMaterial> CorazonMaterials => corazonMaterials ??= new Dictionary<string, JardinMaterial>
        {
            // Piedra gris lila (no crema): la cara del pretil que mira a la cámara mide (123, 105, 98) en la pintura, sus juntas
            // (71, 73, 72) y la albardilla al resplandor (214, 179, 164). Las caras del anillo que miran a la cámara reciben
            // parte del resplandor de la arena y de los faroles de los pilares (pool 0,4).
            ["PiedraAnillo"] = CTile("piedra del anillo", CSeen(82, 72, 74, pool: 0.4f), "Sillar anillo", 2f),
            ["SillarClaro"] = CTile("sillar claro", CSeen(118, 102, 108, pool: 0.4f), "Sillar anillo", 2f),
            ["SillarMedio"] = CTile("sillar medio", CSeen(104, 92, 94, pool: 0.4f), "Sillar anillo", 2f),
            ["PiedraOscura"] = CM("piedra oscura", CSeen(66, 58, 66, pool: 0.4f)),
            // Adoquín de la arena (151, 122, 121): rosado porque el resplandor del árbol es cálido; la piedra es gris lila.
            ["AdoquinArena"] = CTile("adoquín de la arena", CSeen(153, 124, 120, top: true, pool: 1f), "Adoquin arena", 3f),
            ["LosaClara"] = CM("losa clara", CSeen(196, 170, 165, top: true, pool: 1f)),
            // Losas del camino: (146, 122, 136) y (158, 131, 132) entre juntas de hierba; fuera del anillo, a medio resplandor.
            ["LosaCamino"] = CTile("losa del camino", CSeen(150, 125, 130, top: true, pool: 0.35f), "Losa camino", 3f),
            // Tronco: (180, 141, 136) y (136, 103, 101) con luces (225, 186, 177) cerca de la grieta; lo baña el árbol. El arco de la
            // entrada, (160, 132, 122) y (123, 99, 96): lila gris, no rosado; las raíces del suelo de la arena reciben más luz.
            ["CortezaBlanca"] = CTile("corteza blanca", CSeen(148, 122, 122, pool: 0.45f), "Corteza blanca", 2f),
            // Árbol v4, ronda 5 (2026-11-25): el lomo de los cordones del árbol tiene su propia clave (CorazonPieceKeys: Corazon_Arbol_*),
            // para no cambiar los conductos y el anillo, que también usan CortezaBlanca. La media luz del tronco salía lavanda y clara:
            // las caras que miran a la cámara las alumbra el cielo frío y su tono de sombra era el azul general. Con sombra parda la
            // media luz es parda, como en la pintura. El color final lo fija CorazonBaseScale, medido en los 10 puntos.
            ["CortezaBlancaArbol"] = CShaded(CTile("corteza blanca del árbol", CSeen(148, 122, 122, pool: 0.45f), "Corteza blanca", 2f), new Color(0.5f, 0.42f, 0.45f)),
            ["RaizOscura"] = CTile("raíz oscura", CSeen(70, 52, 62, pool: 0.3f), "Raiz oscura", 1f),
            // Fondo de los surcos entre los fustes del tronco, su núcleo y el hueco del Conservador (kit «árbol», ronda 2).
            ["CortezaSombra"] = CM("corteza en sombra", CSeen(56, 40, 52, pool: 0.2f)),
            ["ConductoMorado"] = CM("conducto morado", CSeen(99, 75, 108, top: true, pool: 0.5f)),
            ["ConductoLuz"] = CGlow("veta del conducto", 170, 110, 230, 1.1f),
            // Emisivos, sin tonemapper (la emisión no se pasa a lineal): con 1,1–1,15 se quemaban a blanco. Ámbar como en la pintura.
            ["CristalLuz"] = CGlow("cristal del soporte", 245, 190, 110, 0.95f),
            ["CristalNucleo"] = CGlow("núcleo del cristal", 255, 240, 205, 1.1f),
            ["CristalApagado"] = CM("cristal apagado", CSeen(150, 125, 105, pool: 0.4f)),
            ["GlifoLuz"] = CGlow("glifo", 250, 205, 125, 0.92f),
            // El árbol es la lámpara de la escena: la copa es blanca rosada por fuera (sus caras en sombra, rosa lila, no azules),
            // dorada por dentro y por abajo, con bolsas de luz entre los racimos y la grieta encendida del tronco.
            // Sin tonemapper, con 1,3–1,4 se quemaban a blanco puro (254, 254, 254): las bolsas de luz pintadas son doradas
            // (247, 200, 147) con el centro crema (253, 248, 218), y la grieta, crema (251, 240, 202).
            ["SaviaLuz"] = CGlow("savia", 250, 212, 140, 0.95f),
            // ArbolLuz (los volúmenes de Corazon_Arbol_Luz) no es de Dibujo: es resplandor (CorazonTreeGlowMaterial, más abajo). El
            // núcleo de la grieta, que usa la misma clave en Blender, sigue opaco con su brillo (CorazonPieceKeys → ArbolLuzGrieta).
            ["ArbolLuz"] = CGlow("luz del árbol", 255, 200, 120, 0.85f),
            ["ArbolLuzGrieta"] = CGlow("luz de la grieta", 255, 200, 120, 0.85f),
            // Medido en la zona del árbol (770x450+385+10): copa (214, 186, 186) arriba y lila (157, 137, 157) por los bordes;
            // debajo, dorada (157, 130, 116). Las flores blancas van algo rosadas para que la luz cálida no las vuelva amarillas.
            // Árbol v4, ronda de contraste: la copa salía lavada (centro gris 213, desviación 13, frente a 184 y 50 en la pintura).
            // Ahora apenas brilla (0,12) y la alumbra desde arriba una luz de alcance corto (SandboxBuilder.CorazonEfectos.cs):
            // cada piso tiene su cara de arriba clara y su sombra lila oscura debajo (Shade), y los bordes quedan fuera de la luz.
            // Árbol v4 (fase 6): la copa brilla un poco y la bañan las tres luces del árbol, mucho más de lo que supone el modelo
            // de luz (salía blanca neutra (217, 218, 217), con el albedo recortado a 1): los colores de FlorBlanca, FlorLila y
            // FlorCalida están corregidos por el cociente medido en la zona del árbol (770x450+385+10) contra la pintura. Blanca rosada arriba (214, 186, 186), lila en los bordes en sombra
            // (157, 137, 157), dorada debajo (FlorDorada, (248, 214, 150)). FlorBlanca y FlorCalida las usan también el arco y los
            // nichos.
            // Pulido de color (2026-11-25, sin tonemapper): la copa pintada es blanca rosada arriba (243, 214, 210) con luces casi blancas
            // (254, 250, 234), lila en los bordes (216, 184, 203) y (205, 185, 235) y dorada por dentro (248, 215, 176). Las almohadillas
            // de fuera no las alcanza la luz alta y con el cielo frío salían gris azulado (152, 160, 195): llevan una emisión lila propia
            // (CorazonEmissionColors), que en el centro casi no se nota. FlorLila era rosa saturado (237, 165, 197): ahora lila pálido.
            // Árbol v4, ronda 5 (2026-11-25), medido en 10 puntos de la zona del árbol contra la pintura (tabla en el plano, filas
            // Corazon_Arbol_Copa_*): la cima es blanca lila (233, 199, 211), el centro crema (248, 216, 194) y el borde lila (193, 166,
            // 202). El centro y la cima los forma el color base (ahí llega mucha luz) y el borde, la emisión (no le llega casi ninguna):
            // por eso FlorBlanca lleva el color base cálido y la emisión lila. FlorCalida, más cálida, da el crema del centro.
            // Árbol v4, ronda 6 (2026-11-25): la copa son matas de «manos» de flor (corazon_flor.mata_flor) y el tono va por mata según
            // su distancia a la luz del tronco, así que cada clave tiene otro papel: FlorBlanca, las manos de delante de las matas
            // templadas (lo alto del centro, blanco rosado); FlorLila, las de las matas frías (los lados de la copa); FlorCalida, las
            // de las matas cálidas (crema: ya no es el amarillo de las motas); FlorDorada, el faldón y la panza de las cálidas;
            // FlorSombra, el tambor de cada mata (la sombra entre manos, con las normales hacia abajo) y las manos de detrás de todas.
            // Medido en Unity en seis construcciones, con los 10 puntos (arbol/color10.py) y las clases de tono por zona
            // (arbol/clases_copa.py); tabla y lo que sigue distinto de la pintura, en el §14 del plano.
            ["FlorBlanca"] = new JardinMaterial { Name = "Corazon flor blanca", Color = new Color(160 / 255f, 149 / 255f, 128 / 255f), TwoSided = true, Wind = JardinWind.Tree, ShadeThreshold = 0.25f, LightWrap = 0.25f, Shade = new Color(0.4f, 0.31f, 0.54f) },
            ["FlorLila"] = new JardinMaterial { Name = "Corazon flor lila", Color = new Color(70 / 255f, 66 / 255f, 76 / 255f), TwoSided = true, Wind = JardinWind.Tree, ShadeThreshold = 0.25f, LightWrap = 0.25f, Shade = new Color(0.62f, 0.56f, 0.78f) },
            ["FlorCalida"] = new JardinMaterial { Name = "Corazon flor cálida", Color = new Color(110 / 255f, 98 / 255f, 82 / 255f), Emission = 0.35f, TwoSided = true, Wind = JardinWind.Tree, ShadeThreshold = 0.25f, LightWrap = 0.45f, Shade = new Color(1f, 0.86f, 0.62f) },
            // Claves del árbol v4 (corazon_arbol.py, ronda 3): la cara de abajo de las almohadillas, dorada y encendida (es el
            // resplandor cálido que baja a la arena); la corteza de los brazos que mira a la luz (no brilla: la alumbran las luces
            // del árbol); el núcleo del tronco y los hombros de las raíces. FlorDorada, corregida por el cociente medido: salía amarilla
            // verdosa (222, 212, 187) frente al ámbar pintado (231, 181, 149).
            // Sin tonemapper, FlorDorada (255, 176, 118) con emisión 0,55 salía amarillo limón y luego naranja: ámbar suave, como el
            // pintado (245, 205, 177) y (247, 200, 147).
            ["FlorDorada"] = new JardinMaterial { Name = "Corazon flor dorada", Color = new Color(60 / 255f, 54 / 255f, 42 / 255f), Emission = 0.35f, TwoSided = true, Wind = JardinWind.Tree, ShadeThreshold = 0.25f, LightWrap = 0.45f, Shade = new Color(1f, 0.86f, 0.62f) },
            // El faldón en sombra de cada almohadilla (árbol v4, ronda 4; lo alumbran por debajo las luces del árbol: la sombra va en el
            // color). Pulido: malva más oscuro, para que entre racimos quede la separación de la pintura (165, 147, 191) y (150, 110, 105).
            // Ronda 5: menos magenta (en la pintura la sombra de la copa es lila gris (158, 134, 164); salía (148, 116, 149)).
            ["FlorSombra"] = new JardinMaterial { Name = "Corazon flor en sombra", Color = new Color(148 / 255f, 130 / 255f, 121 / 255f), TwoSided = true, Wind = JardinWind.Tree, ShadeThreshold = 0.25f, LightWrap = 0.25f, Shade = new Color(0.7f, 0.62f, 0.78f) },
            ["CortezaLuz"] = CTile("corteza encendida", CSeen(150, 112, 106, pool: 1f), "Corteza blanca", 2f),
            ["CortezaMedia"] = CShaded(CTile("corteza media", CSeen(150, 112, 114, pool: 0.45f), "Corteza blanca", 2f), new Color(0.5f, 0.45f, 0.5f)),
            ["FlorCentro"] = CM("centro de flor", CSeen(225, 140, 55, top: true, pool: 0.4f)),
            ["Bronce"] = CM("bronce", CSeen(150, 105, 50, pool: 0.4f)),
            ["HierroOscuro"] = CM("hierro oscuro", CSeen(55, 45, 45, pool: 0.4f)),
            ["VidrioFarol"] = CGlow("vidrio del farol", 240, 160, 75, 0.95f),
            // Musgo de las rocas y las juntas: (101, 107, 93) y (129, 133, 101), oliva gris, no verde vivo.
            ["Musgo"] = new JardinMaterial { Name = "Corazon musgo", Color = CSeen(108, 116, 90, top: true, pool: 0.3f), Tile = "Musgo", Meters = 2f, TwoSided = true, ShadeThreshold = 0.25f, LightWrap = 0.35f },
            // El bosque pintado es azul verdoso muy oscuro: masas (44, 53, 64) y (26, 33, 42), copas a media luz (61, 85, 93) y
            // algún acento claro arriba (105, 122, 113); verde gris, nunca amarillo.
            // Pulido: la cara en sombra de las copas salía azul saturado (19, 39, 66) donde la pintura pone (42, 49, 59): sombra neutra.
            ["HojaBosque"] = CShaded(CSheet("hoja del bosque", CSeen(40, 50, 64, top: true), JardinWind.Tree), CHojaSombra),
            ["HojaBosqueClara"] = CShaded(CSheet("hoja clara del bosque", CSeen(100, 118, 104, top: true), JardinWind.Tree), CHojaSombra),
            // Kit «vegetación» (corazon_vegetacion.py, NUEVOS): las copas en tres tonos (clara arriba, media en los lados, oscura
            // abajo) sobre un núcleo cerrado de una cara que se ve entre los racimos; plantas, flores y nenúfares de dos caras.
            ["HojaBosqueMedia"] = CShaded(CSheet("hoja media del bosque", CSeen(52, 72, 86, top: true), JardinWind.Tree), CHojaSombra),
            ["HojaBosqueSombra"] = new JardinMaterial { Name = "Corazon núcleo de las copas", Color = CSeen(24, 31, 40), Wind = JardinWind.Tree, ShadeThreshold = 0.25f, LightWrap = 0.35f },
            // Matas del claro: (72, 84, 85) y (66, 81, 76), verde azulado; las de junto al anillo, algo de resplandor.
            ["HojaPlanta"] = CSheet("hoja de planta", CSeen(74, 92, 84, top: true, pool: 0.2f), JardinWind.Plant),
            ["LavandaClara"] = CSheet("lavanda clara", CSeen(196, 168, 228, top: true, pool: 0.3f), JardinWind.Plant),
            ["FlorAmarilla"] = CSheet("flor amarilla", CSeen(236, 202, 92, top: true, pool: 0.3f), JardinWind.Plant),
            ["Nenufar"] = CSheet("nenúfar", CSeen(110, 128, 92, top: true)),
            // Troncos del bosque: pardo violáceo en sombra.
            ["CortezaParda"] = CTile("corteza parda", CSeen(66, 50, 54), "Corteza parda", 2f),
            ["Lavanda"] = CSheet("lavanda", CSeen(140, 100, 190, top: true, pool: 0.3f), JardinWind.Plant),
            ["Tela"] = CSheet("tela", CSeen(180, 70, 50, top: true, pool: 0.4f)),
            ["Barro"] = CM("barro", CSeen(150, 85, 55, pool: 0.4f)),
            ["Madera"] = CM("madera", CSeen(110, 80, 55, pool: 0.3f)),
            // Kit «refugios» (corazon_refugios.py): el interior encalado del campanario, las telas del jergón y las mantas, la
            // madera vieja de las cajas, la tinaja y su planta, la campana grande y el óxido del bastidor. Los alumbra su farol.
            ["Encalado"] = CM("encalado", CSeen(200, 172, 145, pool: 0.5f)),
            ["TelaCrema"] = CSheet("tela crema", CSeen(222, 204, 170, top: true, pool: 0.5f)),
            ["TelaNaranja"] = CSheet("tela naranja", CSeen(214, 122, 62, top: true, pool: 0.5f)),
            ["TelaGranate"] = CSheet("tela granate", CSeen(122, 42, 48, top: true, pool: 0.5f)),
            ["MaderaGastada"] = CM("madera gastada", CSeen(150, 122, 92, pool: 0.4f)),
            ["Tierra"] = CM("tierra", CSeen(70, 50, 40, top: true, pool: 0.3f)),
            ["HojaSeca"] = CSheet("hoja seca", CSeen(160, 128, 78, top: true, pool: 0.3f), JardinWind.Plant),
            ["BronceClaro"] = CM("bronce claro", CSeen(196, 150, 72, pool: 0.5f)),
            ["Oxido"] = CM("óxido", CSeen(125, 72, 48, pool: 0.4f)),

            // Terreno (mallas generadas de SandboxBuilder.CorazonSuelo.cs): hierba con manchas, como la del jardín. Junto al anillo
            // la pintura la da cálida (126, 115, 83) y a 15 m del centro, fría y oscura (65, 86, 80): es la misma hierba con más o
            // menos resplandor. Se calibra con el de media distancia (pool 0,2).
            ["HierbaCorazon"] = new JardinMaterial { Name = "Corazon hierba", Color = CSeen(106, 108, 90, top: true, pool: 0.2f), Tile = "Hierba claro", Meters = 4f, Patches = true },
            ["HierbaBosque"] = new JardinMaterial { Name = "Corazon hierba del bosque", Color = CSeen(42, 54, 60, top: true), Tile = "Hierba claro", Meters = 4f, Patches = true },
            ["TierraOrilla"] = CTile("tierra de la orilla", CSeen(84, 72, 78), "Roca", 3f),
            ["LechoArroyo"] = CM("lecho del arroyo", CSeen(52, 60, 72, top: true)),
            // Peñas y ruinas: gris lila en sombra (110, 96, 104) y (68, 66, 78), con su cara de arriba (156, 135, 145).
            ["Roca"] = CTile("roca", CSeen(96, 86, 98), "Roca", 3f),
            ["RocaGris"] = CTile("roca gris", CSeen(116, 106, 116), "Roca", 3f),
            // Fuera del anillo (CorazonPieceKeys): ruinas y bloques sueltos, gris lila claro en la pintura, mitad (110, 100, 102), luces
            // (199, 175, 187) y (187, 165, 170). Con la piedra del pretil salían (55, 62, 92) y casi negros (26, 31, 51): aquí no llega
            // el resplandor de la arena y la luz que queda, el cielo frío, varía cinco veces de un sitio a otro. Color con poco azul
            // (el cielo lo pone) y una emisión de relleno (CorazonEmissionColors), que es lo que la pintura enseña: la piedra igual de
            // clara en todo el claro.
            ["PiedraRuina"] = CTile("piedra de las ruinas", new Color(185 / 255f, 162 / 255f, 125 / 255f), "Sillar anillo", 2f),
            ["SillarClaroRuina"] = CTile("sillar claro de las ruinas", new Color(205 / 255f, 182 / 255f, 145 / 255f), "Sillar anillo", 2f),
            ["SillarMedioRuina"] = CTile("sillar medio de las ruinas", new Color(192 / 255f, 169 / 255f, 134 / 255f), "Sillar anillo", 2f),
            ["PiedraOscuraRuina"] = CM("piedra oscura de las ruinas", new Color(140 / 255f, 118 / 255f, 95 / 255f)),
            // Matas del claro: verde azulado (66, 91, 100) y (41, 63, 77) con toques amarillos (114, 114, 90). Con la hoja del bosque
            // salían oliva (83, 100, 87): les llega la luz cálida de los caminos (pool 0,15).
            ["HojaMata"] = CSheet("hoja de las matas", CSeen(46, 70, 84, top: true, pool: 0.15f), JardinWind.Tree),
            ["HojaMataMedia"] = CSheet("hoja media de las matas", CSeen(66, 94, 102, top: true, pool: 0.15f), JardinWind.Tree),
            ["HojaMataClara"] = CSheet("hoja clara de las matas", CSeen(128, 140, 96, top: true, pool: 0.15f), JardinWind.Tree),
            // Árboles del bosque (ronda 3 del kit «vegetación», 2026-11-25): copas de hojas palmeadas en seis tintas, las tres claves
            // de hoja a la luz y en sombra. El kit decide la tinta de cada cara por su altura dentro de la masa: las «a la luz»
            // llevan las normales de la cúpula y las «en sombra», normales hacia abajo (el sombreador las deja siempre en su tono
            // de sombra, mire adonde mire el árbol). Por eso aquí cada clave lleva sus DOS tonos medidos en la pintura (k-medias
            // de las copas de los dos árboles grandes): clara (142, 152, 122) y (96, 116, 108); media (80, 100, 98) y (56, 78, 86);
            // oscura (46, 66, 76) y (32, 46, 58); y los huecos entre masas, (22, 30, 39). El color es el tono a la luz y el tono de
            // sombra sale del cociente de los dos. Claves propias de los árboles (CorazonPieceKeys): `HojaBosque*` la usan también
            // la lavanda, las margaritas, el musgo, la hiedra del campanario y la tinaja, que no cambian.
            ["HojaArbolClara"] = CShaded(CSheet("hoja clara de los árboles", CSeenLeaf(142, 152, 122), JardinWind.Tree), new Color(0.665f, 0.766f, 0.913f)),
            ["HojaArbolMedia"] = CShaded(CSheet("hoja media de los árboles", CSeenLeaf(80, 100, 98), JardinWind.Tree), new Color(0.716f, 0.797f, 0.908f)),
            ["HojaArbol"] = CShaded(CSheet("hoja oscura de los árboles", CSeenLeaf(46, 66, 76), JardinWind.Tree), new Color(0.746f, 0.725f, 0.79f)),
            ["HojaArbolSombra"] = new JardinMaterial { Name = "Corazon huecos de los árboles", Color = CSeen(22, 30, 39), Wind = JardinWind.Tree, ShadeThreshold = 0.25f, LightWrap = 0.35f },
            // Arco de la entrada: lila gris (160, 132, 122) y (123, 99, 96), no blanco; con la corteza del tronco (que el árbol alumbra
            // de lleno) salía casi blanco.
            ["CortezaArco"] = CTile("corteza del arco", CSeen(126, 108, 112, pool: 0.45f), "Corteza blanca", 2f),
            // Flores del arco, crema (241, 215, 179), y margaritas del claro, blancas: sin la emisión lila de la copa, que las volvía
            // rosa salmón (253, 195, 165).
            ["FlorArco"] = new JardinMaterial { Name = "Corazon flor del arco", Color = new Color(245 / 255f, 228 / 255f, 192 / 255f), Emission = 0.08f, TwoSided = true, Wind = JardinWind.Plant, ShadeThreshold = 0.25f, LightWrap = 0.35f, Shade = new Color(0.62f, 0.52f, 0.62f) },
            ["FlorMargarita"] = new JardinMaterial { Name = "Corazon flor de las margaritas", Color = new Color(236 / 255f, 234 / 255f, 230 / 255f), Emission = 0.08f, TwoSided = true, Wind = JardinWind.Plant, ShadeThreshold = 0.25f, LightWrap = 0.35f, Shade = new Color(0.62f, 0.56f, 0.7f) },
            // La margarita pequeña encima del fardo de mantas del refugio del este (2026-11-25b): tomaba el blanco de la copa del árbol
            // (`FlorBlanca`), que se recalibra con el árbol. En la pintura es crema cálida, (246, 207, 168) y (250, 236, 208) lo más
            // claro, a la luz del farol; el kit la describe como «la de los nichos», que aquí usan `FlorArco`: su mismo crema, sin viento.
            ["FlorFardo"] = new JardinMaterial { Name = "Corazon flor del fardo", Color = new Color(245 / 255f, 228 / 255f, 192 / 255f), Emission = 0.08f, TwoSided = true, ShadeThreshold = 0.25f, LightWrap = 0.35f, Shade = new Color(0.62f, 0.52f, 0.62f) },
            // Raíces claras del suelo de la arena y de las gradas: (168, 134, 127) con luces (222, 179, 166). Con la corteza del tronco
            // (más clara desde el pulido) se quemaban a (253, 230, 194).
            ["CortezaRaiz"] = CTile("corteza de las raíces del suelo", CSeen(148, 122, 122, pool: 0.45f), "Corteza blanca", 2f),
            // Espuma de las cascadas del arroyo (kit «raíces», Espuma_A/B): blanco azulado algo encendido, para que destaque al anochecer.
            ["Espuma"] = CGlow("espuma del arroyo", 228, 236, 248, 0.5f),
        };

        // Emisión con su propio color (sRGB, como _EmissionColor), para lo que tiene que brillar de otro tono que su color: las
        // almohadillas de la copa, que fuera del alcance de la luz alta del árbol se ven lila claro en la pintura y no gris azulado.
        // Manda sobre la emisión de la tabla (Emission × color).
        static readonly Dictionary<string, Color> CorazonEmissionColors = new Dictionary<string, Color>
        {
            // Árbol v4, ronda 5 (valores tal cual de _EmissionColor, medidos en los 10 puntos): la emisión lila es lo que pinta el
            // borde de la copa; FlorCalida y FlorDorada, con su propio ámbar (con Emission × color, su azul ensuciaba el centro).
            // Árbol v4, ronda 6: con las matas de manos casi todo el color de cada clave va en la emisión (la flor es su propia luz) y
            // el color base, bajo, solo añade lo que ponen las luces del árbol: a los lados de la copa apenas llega luz y con el color
            // en la base las flores salían grises.
            ["FlorBlanca"] = new Color(0.620f, 0.480f, 0.440f),
            ["FlorLila"] = new Color(0.680f, 0.500f, 0.700f),
            ["FlorSombra"] = new Color(0.270f, 0.190f, 0.205f),
            ["FlorCalida"] = new Color(0.760f, 0.610f, 0.330f),
            ["FlorDorada"] = new Color(0.800f, 0.740f, 0.560f),
            // Relleno de la piedra de fuera del anillo (lineal: _EmissionColor no se pasa a lineal, se mide).
            ["PiedraRuina"] = new Color(0.11f, 0.095f, 0.105f),
            ["SillarClaroRuina"] = new Color(0.135f, 0.115f, 0.128f),
            ["SillarMedioRuina"] = new Color(0.12f, 0.103f, 0.115f),
            ["PiedraOscuraRuina"] = new Color(0.058f, 0.05f, 0.056f),
        };

        // Multiplicador del color final (sRGB) de las claves con textura, medido por cociente en la zona del árbol (pulido de color,
        // 2026-11-25): el tronco salía un 20 % oscuro y rosado, (175, 142, 141) frente a (214, 172, 162).
        static readonly Dictionary<string, Vector3> CorazonBaseScale = new Dictionary<string, Vector3>
        {
            ["CortezaBlanca"] = new Vector3(1.19f, 1.19f, 1.1f),
            // Árbol v4, ronda 5 (con el hombro de cada cordón en CortezaMedia, corazon_arbol.py): el tronco pintado es (228, 187, 183)
            // en luz, (158, 119, 111) en media luz y (83, 63, 66) en sombra; salía (203, 166, 153), (182, 148, 142) y (83, 53, 57).
            ["CortezaBlancaArbol"] = new Vector3(1.38f, 1.357f, 1.54f),
            ["CortezaMedia"] = new Vector3(0.848f, 0.919f, 0.99f),
            ["CortezaSombra"] = new Vector3(1f, 1.22f, 1.18f),
            ["CortezaLuz"] = new Vector3(1.12f, 1.05f, 0.92f),
            // Peñas de las orillas: lila (96, 93, 103) con la cara de arriba (164, 150, 173); salían gris verdoso (90, 95, 88) y
            // (146, 141, 134): CSeen recortaba el rojo a 1 con la luz fría y el tono se iba al verde.
            ["Roca"] = new Vector3(1.086f, 1.022f, 1.2f),
            // Peñas grises del este: (121, 111, 122) y (146, 133, 147); salían casi blancas, (161, 155, 158) y (201, 202, 192).
            ["RocaGris"] = new Vector3(0.88f, 0.82f, 0.88f),
            ["CortezaRaiz"] = new Vector3(0.87f, 0.85f, 0.9f),
            // Matas: la hoja clara salía amarilla (195, 187, 100) donde la pintura pone toques (128, 136, 105) y la media (87, 106, 97)
            // frente a (70, 91, 91).
            ["HojaMataClara"] = new Vector3(0.73f, 0.79f, 1.04f),
            ["HojaMataMedia"] = new Vector3(0.86f, 0.9f, 0.97f),
            // Bosque: la hoja media salía gris verdosa (77, 99, 91) y la pintada es verde azulada (51, 76, 86)…(76, 101, 102); faltaban
            // los racimos claros de arriba (122, 135, 114) y (105, 122, 110), que dan el relieve.
            // (Con la sombra neutra, las franjas de bosque de los lados salían un 10 % claras: gris 73 frente a 66.)
            ["HojaBosqueMedia"] = new Vector3(0.74f, 0.88f, 1.07f),
            ["HojaBosqueClara"] = new Vector3(1.16f, 1.13f, 1.15f),
            ["HojaBosque"] = new Vector3(0.97f, 0.9f, 0.86f),
            // Suelo de la arena: sin tonemapper salía un 8 % claro y cálido, (153, 122, 117) frente a (140, 113, 109).
            ["AdoquinArena"] = new Vector3(0.94f, 0.95f, 0.955f),
            // Lavanda: violeta azulado oscuro (89, 62, 168) donde la pintura pone lila (166, 132, 208) y (124, 96, 161).
            ["Lavanda"] = new Vector3(1.22f, 1.25f, 1.08f),
            ["LavandaClara"] = new Vector3(1.1f, 1.08f, 1f),
            // Campanario: el interior encalado (156, 120, 95) con luces doradas (217, 170, 115) salía rosado (204, 153, 132) y
            // (253, 205, 152); las campanas, naranja liso (229, 139, 46) frente al bronce pintado (153, 109, 74)…(202, 143, 86).
            ["Encalado"] = new Vector3(0.79f, 0.8f, 0.73f),
            ["Bronce"] = new Vector3(0.89f, 1.02f, 1.37f),
            ["BronceClaro"] = new Vector3(0.92f, 1f, 1.25f),
            // Pretil, nichos, campanario y refugio, sin tonemapper: la cara del pretil (93, 90, 90) y (136, 125, 111), gris, salía
            // (77, 68, 76), malva y oscura; la albardilla (173, 153, 138) salía (182, 141, 134), rosada.
            ["PiedraAnillo"] = new Vector3(1.165f, 1.255f, 1.165f),
            ["SillarMedio"] = new Vector3(1.065f, 1.165f, 1.086f),
            ["SillarClaro"] = new Vector3(0.953f, 1.066f, 1.022f),
            // Losas de los caminos: (172, 142, 139) y (211, 168, 153); salían más magenta, (179, 132, 137) y (220, 156, 151).
            ["LosaCamino"] = new Vector3(0.977f, 1.074f, 1f),
        };

        // Piezas del kit en Unity: nombre → malla y materiales de Blender.
        static Dictionary<string, (Mesh mesh, Material[] materials)> corazonPieces;
        static readonly Dictionary<string, Material> corazonMaterialCache = new Dictionary<string, Material>();
        // Para el informe del constructor: qué vino de un FBX, qué es todavía pieza de prueba y qué no tiene ni lo uno ni lo otro.
        static readonly SortedSet<string> corazonFromFbx = new SortedSet<string>();
        static readonly SortedSet<string> corazonTestPieces = new SortedSet<string>();
        static readonly SortedSet<string> corazonMissing = new SortedSet<string>();
        // Mallas generadas por el constructor (terreno, sectores, caminos, agua, fondo y las piezas de prueba): se guardan en un solo recurso.
        static readonly List<Mesh> corazonMeshes = new List<Mesh>();
        static readonly Dictionary<string, (Mesh mesh, CPrueba spec)> corazonTestMeshes = new Dictionary<string, (Mesh, CPrueba)>();

        static void LoadCorazonPieces()
        {
            corazonPieces = new Dictionary<string, (Mesh, Material[])>();
            corazonMaterialCache.Clear();
            corazonTextureMeans.Clear();
            corazonFromFbx.Clear();
            corazonTestPieces.Clear();
            corazonMissing.Clear();
            corazonTestMeshes.Clear();
            corazonMaterials = null;
            if (!AssetDatabase.IsValidFolder(CorazonModelFolder)) return;
            foreach (string guid in AssetDatabase.FindAssets("t:Model", new[] { CorazonModelFolder }))
            {
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
                if (model == null) continue;
                foreach (MeshFilter filter in model.GetComponentsInChildren<MeshFilter>(true))
                {
                    // Solo LOD0 (decisión 5 del §13): los LOD1, LOD2 y el árbol lejano quedan para cuando hagan falta.
                    if (filter.sharedMesh == null || filter.name.EndsWith("_LOD1") || filter.name.EndsWith("_LOD2")) continue;
                    if (!corazonPieces.ContainsKey(filter.name))
                        corazonPieces[filter.name] = (filter.sharedMesh, filter.GetComponent<MeshRenderer>().sharedMaterials);
                }
            }
        }

        static bool HasCorazonPiece(string piece)
        {
            if (corazonPieces == null) LoadCorazonPieces();
            return corazonPieces.ContainsKey(piece);
        }

        /// <summary>
        /// Coloca una pieza del kit bajo <paramref name="parent"/>, en su sitio y con su giro (el del plano), a escala 1.
        /// Si la pieza ya está en un FBX, pone su malla; si no, la pieza de prueba del catálogo, con el mismo nombre.
        /// La colisión, si la pieza la lleva, va en el mismo objeto: caja, malla o una caja por parte sólida.
        /// </summary>
        static GameObject CKit(string piece, Transform parent, Vector3 position, float yaw = 0f, float scale = 1f, bool shadows = true)
        {
            if (corazonPieces == null) LoadCorazonPieces();
            var go = new GameObject(piece);
            go.transform.SetParent(parent, false);
            go.transform.SetLocalPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            go.transform.localScale = Vector3.one * scale;
            CPrueba spec = CorazonCatalog.TryGetValue(piece, out CPrueba s) ? s : null;
            Mesh mesh;
            if (corazonPieces.TryGetValue(piece, out var found))
            {
                mesh = found.mesh;
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                var renderer = go.AddComponent<MeshRenderer>();
                renderer.sharedMaterials = found.materials.Select(m => CMat(CPieceKey(piece, CorazonMaterialKey(m)))).ToArray();
                if (!shadows || (spec != null && !spec.Shadows)) renderer.shadowCastingMode = ShadowCastingMode.Off;
                corazonFromFbx.Add(piece);
                if (spec != null) CAddCollider(go, mesh, spec, fromFbx: true);
                return go;
            }
            if (spec == null)
            {
                corazonMissing.Add(piece);
                return go;
            }
            mesh = CTestMesh(piece, spec);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var testRenderer = go.AddComponent<MeshRenderer>();
            testRenderer.sharedMaterials = spec.Materials.Select(CMat).ToArray();
            if (!shadows || !spec.Shadows) testRenderer.shadowCastingMode = ShadowCastingMode.Off;
            corazonTestPieces.Add(piece);
            CAddCollider(go, mesh, spec, fromFbx: false);
            return go;
        }

        // Piezas que comparten clave de Blender con otras pero no su luz (pulido de color, 2026-11-25): los bloques sueltos y las
        // ruinas son de la piedra del pretil, que se calibra con el resplandor de la arena, y fuera del anillo salían casi negros y
        // azul pizarra; las matas, de la hoja del bosque, que se calibra a oscuras; el arco, de la corteza del tronco, que el árbol
        // alumbra de lleno. Cada una toma aquí su propia clave (prefijo de la pieza → clave de Blender → clave del juego).
        // (CRuinaKeys va antes: los inicializadores estáticos corren en el orden del archivo.)
        static readonly Dictionary<string, string> CRuinaKeys = new Dictionary<string, string>
        {
            ["PiedraAnillo"] = "PiedraRuina", ["SillarClaro"] = "SillarClaroRuina", ["SillarMedio"] = "SillarMedioRuina", ["PiedraOscura"] = "PiedraOscuraRuina",
        };

        static readonly (string prefix, Dictionary<string, string> keys)[] CorazonPieceKeys =
        {
            ("Bloques_", CRuinaKeys), ("Ruina_Arco_", CRuinaKeys),
            ("Mata_", new Dictionary<string, string> { ["HojaBosque"] = "HojaMata", ["HojaBosqueMedia"] = "HojaMataMedia", ["HojaBosqueClara"] = "HojaMataClara" }),
            ("Arbol_", new Dictionary<string, string> { ["HojaBosque"] = "HojaArbol", ["HojaBosqueMedia"] = "HojaArbolMedia", ["HojaBosqueClara"] = "HojaArbolClara", ["HojaBosqueSombra"] = "HojaArbolSombra" }),
            ("Arco_Raices", new Dictionary<string, string> { ["CortezaBlanca"] = "CortezaArco", ["FlorBlanca"] = "FlorArco", ["FlorCalida"] = "FlorArco" }),
            ("Nicho_Soporte_", new Dictionary<string, string> { ["FlorBlanca"] = "FlorArco", ["FlorCalida"] = "FlorArco" }),
            ("Fardo_Mantas", new Dictionary<string, string> { ["FlorBlanca"] = "FlorFardo" }),
            ("Margaritas_", new Dictionary<string, string> { ["FlorBlanca"] = "FlorMargarita" }),
            ("Hierba_Flores_", new Dictionary<string, string> { ["FlorBlanca"] = "FlorMargarita" }),
            ("Nenufares", new Dictionary<string, string> { ["FlorBlanca"] = "FlorMargarita" }),
            ("Raiz_", new Dictionary<string, string> { ["CortezaBlanca"] = "CortezaRaiz" }),
            ("Corazon_Arbol_Grieta", new Dictionary<string, string> { ["ArbolLuz"] = "ArbolLuzGrieta" }),
            ("Corazon_Arbol_", new Dictionary<string, string> { ["CortezaBlanca"] = "CortezaBlancaArbol" }),
        };

        static string CPieceKey(string piece, string key)
        {
            foreach (var (prefix, keys) in CorazonPieceKeys)
                if (piece.StartsWith(prefix) && keys.TryGetValue(key, out string own)) return own;
            return key;
        }

        /// <summary>Clave de material de un material importado de Blender (sin el «.001» que añade Blender a las copias).</summary>
        static string CorazonMaterialKey(Material m)
        {
            if (m == null) return "PiedraAnillo";
            string name = m.name;
            int dot = name.IndexOf('.');
            return dot > 0 ? name.Substring(0, dot) : name;
        }

        static void CAddCollider(GameObject go, Mesh mesh, CPrueba spec, bool fromFbx)
        {
            switch (spec.Col)
            {
                case CCol.Caja:
                {
                    var box = go.AddComponent<BoxCollider>();
                    box.center = mesh.bounds.center;
                    box.size = mesh.bounds.size;
                    break;
                }
                case CCol.Malla:
                    go.AddComponent<MeshCollider>().sharedMesh = mesh;
                    break;
                case CCol.Partes:
                    // La pieza de prueba lleva una caja por parte sólida (jambas, dintel, fondo, peldaños); la del FBX,
                    // su malla (un arco o un nicho no se tapan con una caja entera).
                    if (fromFbx) go.AddComponent<MeshCollider>().sharedMesh = mesh;
                    else
                        foreach (Bounds b in spec.Solids)
                        {
                            var part = go.AddComponent<BoxCollider>();
                            part.center = b.center;
                            part.size = b.size;
                        }
                    break;
                case CCol.Tronco:
                {
                    // Solo el tronco estorba: la copa queda por encima de la cabeza del gato.
                    var trunk = go.AddComponent<BoxCollider>();
                    trunk.center = new Vector3(0f, spec.TrunkHeight / 2f, 0f);
                    trunk.size = new Vector3(spec.TrunkRadius * 2f, spec.TrunkHeight, spec.TrunkRadius * 2f);
                    break;
                }
                case CCol.Capsula:
                {
                    var capsule = go.AddComponent<CapsuleCollider>();
                    capsule.center = new Vector3(0f, spec.TrunkHeight / 2f, 0f);
                    capsule.radius = spec.TrunkRadius;
                    capsule.height = spec.TrunkHeight;
                    break;
                }
            }
        }

        /// <summary>Caja de una pieza en sus propias coordenadas (la del FBX si existe; si no, la de su pieza de prueba).</summary>
        static Bounds CorazonBounds(string piece)
        {
            if (corazonPieces == null) LoadCorazonPieces();
            if (corazonPieces.TryGetValue(piece, out var found)) return found.mesh.bounds;
            if (CorazonCatalog.TryGetValue(piece, out CPrueba spec)) return CTestMesh(piece, spec).bounds;
            return new Bounds(Vector3.up * 0.5f, Vector3.one);
        }

        // Hojas de la copa del árbol (dos caras): Shaders/FlorCorazon.shader, que es Dibujo con un pase de normales que escribe la
        // profundidad y una normal nula. Con Dibujo, vistas desde el norte o desde debajo de la copa, la oclusión ambiental de
        // pantalla (SSAO de PC_Renderer, después de lo opaco) tomaba las dos capas de hojas por rincones y dejaba las almohadillas
        // casi negras; con la normal nula su oclusión es cero. El contorno, el color y la luz son los de Dibujo.
        static readonly HashSet<string> CorazonFlowerKeys = new HashSet<string> { "FlorBlanca", "FlorLila", "FlorCalida", "FlorDorada", "FlorSombra" };

        // Hojas de los árboles del bosque (2026-11-25): vistas desde abajo y a pie, sus capas de hojas sueltas salían casi negras por la
        // SSAO de PC_Renderer, como las flores del árbol grande. Shaders/HojaCorazon.shader es Dibujo tal cual (color, sombras,
        // profundidad, el viento de JardinWind.Tree y las dos caras de _Cull) con la normal anulada en el pase de normales solo cuando la
        // copa se ve desde abajo o a pie (menos de 5° de picado; entera con 15° o más). Con la normal nula siempre (FlorCorazon) las
        // copas perdían, con la cámara de juego, los huecos oscuros entre racimos que les da la SSAO: las flores siguen con FlorCorazon.
        static readonly HashSet<string> CorazonNoSsaoKeys = new HashSet<string> { "HojaArbol", "HojaArbolMedia", "HojaArbolClara", "HojaArbolSombra" };

        /// <summary>
        /// La luz de dentro del árbol (Corazon_Arbol_Luz, árbol v4): se veía como placas de caras planas y borde duro entre las ramas
        /// (sombreado de tinta, contorno de pantalla y manchas de la oclusión ambiental). Ahora es resplandor (Shaders/LuzCorazon.shader):
        /// transparente, sin profundidad, pleno donde el volumen mira a quien lo ve y nada en la silueta, fundido con las ramas que
        /// atraviesa y algo translúcido. Colores de la pintura: oro (247, 200, 147) alrededor y crema (253, 248, 218) en el centro.
        /// </summary>
        static Material CorazonTreeGlowMaterial() => CorazonSpecialMaterial("Corazon luz del árbol", "ElBosque/Corazon/Luz", m =>
        {
            m.SetColor("_Color", new Color(250 / 255f, 205 / 255f, 125 / 255f));
            m.SetColor("_CoreColor", new Color(255 / 255f, 246 / 255f, 200 / 255f));
            m.SetFloat("_Intensity", 1f);
            m.SetFloat("_Falloff", 1.6f);
            m.SetFloat("_Cover", 0.45f);
            m.SetFloat("_Soft", 0.5f);
            m.SetFloat("_Core", 0.5f);
        });

        /// <summary>Material del juego para una clave de Blender. Lo crea o lo actualiza.</summary>
        static Material CMat(string key)
        {
            if (corazonMaterialCache.TryGetValue(key, out Material cached) && cached != null) return cached;
            if (key == "ArbolLuz" && Shader.Find("ElBosque/Corazon/Luz") != null)
                return corazonMaterialCache[key] = CorazonTreeGlowMaterial();
            if (!CorazonMaterials.TryGetValue(key, out JardinMaterial spec))
            {
                // Claves genéricas de kit_base (piezas o detalles que un kit tome de ahí): su material del jardín.
                if (JardinMaterials.ContainsKey(key) || key == "Agua" || key == "Vidrio") return corazonMaterialCache[key] = JMat(key);
                Debug.LogWarning($"[El Bosque] Corazón Blanco: material de Blender sin traducir: «{key}»");
                spec = CM(key, Color.magenta);
            }
            if (!AssetDatabase.IsValidFolder(CorazonMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Corazon");
            string path = $"{CorazonMaterialFolder}/{spec.Name}.mat";
            Shader shader = (CorazonFlowerKeys.Contains(key) ? Shader.Find("ElBosque/Corazon/Flor") : CorazonNoSsaoKeys.Contains(key) ? Shader.Find("ElBosque/Corazon/Hoja") : null)
                            ?? Shader.Find("ElBosque/Dibujo");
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

            Texture2D tile = spec.Tile != null ? CorazonTexture(spec.Tile) : null;
            material.SetTexture("_BaseMap", tile);
            // Con textura, el tinte lleva su color medio al color del material: la textura pone el dibujo y la tabla, el color.
            Color tint = spec.Tint;
            if (tile != null && spec.Tint == Color.white)
            {
                Color mean = CorazonTextureMean(spec.Tile), target = spec.Color.linear;
                tint = new Color(Mathf.Clamp(target.r / Mathf.Max(mean.r, 0.02f), 0.05f, 3f), Mathf.Clamp(target.g / Mathf.Max(mean.g, 0.02f), 0.05f, 3f),
                    Mathf.Clamp(target.b / Mathf.Max(mean.b, 0.02f), 0.05f, 3f));
            }
            // Lo que solo brilla (emisión de 0,9 o más: vidrios, cristales, glifos, luz) lleva el color en la emisión y la base
            // oscura; lo que además se ilumina (las flores cálidas de la copa) conserva su color.
            Color baseColor = tile != null ? tint.gamma : spec.Emission >= 0.9f ? spec.Color * 0.2f : spec.Color;
            if (CorazonBaseScale.TryGetValue(key, out Vector3 scaleBase))
                baseColor = new Color(baseColor.r * scaleBase.x, baseColor.g * scaleBase.y, baseColor.b * scaleBase.z, baseColor.a);
            material.SetColor("_BaseColor", baseColor);
            material.SetFloat("_MapScale", 1f / spec.Meters);
            material.SetFloat("_MapObjectSpace", spec.ObjectSpace ? 1f : 0f);
            material.SetFloat("_TileShuffle", spec.Shuffle && tile != null ? 1f : 0f);
            material.SetColor("_ShadeColor", spec.Shade ?? CorazonShade);
            material.SetFloat("_HighlightBoost", 0.1f);
            material.SetFloat("_ShadeThreshold", spec.ShadeThreshold);
            material.SetFloat("_LightWrap", spec.LightWrap);
            material.SetFloat("_PatchStrength", spec.Patches ? 0.8f : 0f);
            material.SetColor("_PatchDark", new Color(0.72f, 0.82f, 0.86f));
            material.SetColor("_PatchLight", new Color(1.12f, 1.08f, 0.9f));
            material.SetColor("_EmissionColor", CorazonEmissionColors.TryGetValue(key, out Color glow) ? glow
                : spec.Emission > 0f ? spec.Color * spec.Emission : Color.black);
            material.SetFloat("_Cull", spec.TwoSided ? (float)CullMode.Off : (float)CullMode.Back);
            float strength = 0f, start = 0f, full = 1f, ceiling = 1000f, radius = 1000f;
            if (spec.Wind == JardinWind.Tree) { strength = 0.04f; start = 1f; full = 4.5f; }
            else if (spec.Wind == JardinWind.Plant) { strength = 0.03f; start = 0f; full = 0.7f; }
            material.SetFloat("_WindStrength", strength);
            material.SetFloat("_WindStart", start);
            material.SetFloat("_WindHeight", full);
            material.SetFloat("_WindCeiling", ceiling);
            material.SetFloat("_WindRadius", radius);
            EditorUtility.SetDirty(material);
            corazonMaterialCache[key] = material;
            return material;
        }

        /// <summary>Material con otro sombreador (agua, halos), en Materials/Corazon.</summary>
        static Material CorazonSpecialMaterial(string name, string shaderName, System.Action<Material> setup)
        {
            if (!AssetDatabase.IsValidFolder(CorazonMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Corazon");
            string path = $"{CorazonMaterialFolder}/{name}.mat";
            Shader shader = Shader.Find(shaderName);
            if (shader == null)
            {
                Debug.LogError($"[El Bosque] Corazón Blanco: no se encontró el shader {shaderName}");
                return null;
            }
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
            setup(material);
            EditorUtility.SetDirty(material);
            return material;
        }

        static readonly Dictionary<string, Color> corazonTextureMeans = new Dictionary<string, Color>();

        /// <summary>Color medio de una textura de la región, en lineal (leído del PNG).</summary>
        static Color CorazonTextureMean(string file)
        {
            if (corazonTextureMeans.TryGetValue(file, out Color known)) return known;
            var image = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            Color mean = Color.gray;
            if (image.LoadImage(File.ReadAllBytes($"{CorazonTextureFolder}/{file}.png")))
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
            return corazonTextureMeans[file] = mean;
        }

        /// <summary>Textura pintada de Art/Textures/Corazon (trilineal, con mipmaps), o null si todavía no existe.</summary>
        static Texture2D CorazonTexture(string file)
        {
            string path = $"{CorazonTextureFolder}/{file}.png";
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

        /// <summary>Malla de prueba de una pieza (una por pieza, compartida por todas sus copias, como la de un FBX).</summary>
        static Mesh CTestMesh(string piece, CPrueba spec)
        {
            if (corazonTestMeshes.TryGetValue(piece, out var known)) return known.mesh;
            var m = new CMalla(spec.Materials.Length);
            spec.Build(m);
            spec.Solids = m.Solids;
            Mesh mesh = m.ToMesh("Prueba_" + piece);
            corazonMeshes.Add(mesh);
            corazonTestMeshes[piece] = (mesh, spec);
            return mesh;
        }
    }
}
