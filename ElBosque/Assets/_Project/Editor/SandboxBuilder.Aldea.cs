using System.Collections.Generic;
using ElBosque.Cameras;
using ElBosque.Mission;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// La aldea de Valdara (rediseño v4): densidad intermedia, con parcelas, patios y huertos propios y
    /// verde entre los grupos. Oeste: carpintería, cabaña con su huerto, la casita reservada para Nara y
    /// el solar para ampliar el refugio. Norte: casa comunal con su terraza y, entre ella y el río, el
    /// frutal. Noreste: taller de Timo, dos viviendas con jardín y el depósito junto al puente de piedra.
    /// Noroeste, en la otra orilla: la biblioteca en su árbol. Al norte del molino, el acceso sellado.
    /// Las piezas del kit van sobre cajas de colisión invisibles y se ocultan si tapan al gato. Las
    /// fachadas miran a su camino, no todas a la cámara.
    /// </summary>
    public static partial class SandboxBuilder
    {
        /// <summary>La puerta mira al suroeste, a la cámara ISO: el árbol se ve siempre de frente.</summary>
        static readonly Vector3 LibraryCenter = new Vector3(-38.5f, 0f, 41.5f);
        const float LibraryYaw = 45f;
        /// <summary>Corro de losas en el eje de la puerta: se llega al árbol de frente.</summary>
        static readonly Vector3 ReadingCircle = new Vector3(-43.6f, 0f, 36.4f);
        static readonly Vector3 HallCenter = new Vector3(0f, 0f, 21f);
        static readonly Vector3 CarpentryCenter = new Vector3(-17.5f, 0f, 9f);
        static readonly Vector3 TinkererCenter = new Vector3(17.5f, 0f, 28.5f);
        static readonly Vector3 NaraHouse = new Vector3(-19.5f, 0f, 19.5f);
        static readonly Vector3 NorthEastHouse = new Vector3(31.5f, 0f, 19.5f);
        static readonly Vector3 MillRoadHouse = new Vector3(31.8f, 0f, 34f);
        static readonly Vector3 CabinGarden = new Vector3(-31.6f, 0f, -6.6f);
        static readonly Vector3 RefugePlot = new Vector3(-31f, 0f, 15f);
        static readonly Vector3 SealedArch = new Vector3(4.5f, 0f, 58.4f);

        static void BuildVillage(Transform world)
        {
            Transform village = Group("Aldea", world);
            Material cobble = Mat("Losas", new Color(0.62f, 0.6f, 0.55f));
            Transform lanes = Group("Callejas", village);

            BuildLibrary(village, lanes);

            // ---- Casa comunal, al norte de la plaza, sobre su terraza, con su parcela vallada.
            Transform hall = Group("Casa comunal", village);
            hall.localPosition = HallCenter;
            hall.localScale = Vector3.one * 1.2f;
            hall.gameObject.AddComponent<IsoOccluder>();
            Solid(Box("Terraza y muros", hall, new Vector3(0f, 1.675f, -1.05f), new Vector3(10.9f, 3.35f, 8.8f), null));
            GableColliders(hall, new Vector3(0f, 5.55f, 0f), 8.6f, 2.5f, 2.2f, alongX: true);
            Kit("Casa_Comunal", hall, Vector3.zero);
            Smoke(hall, new Vector3(-3.2f, 6.1f, 0.9f));
            Smoke(hall, new Vector3(3.2f, 6.1f, 0.9f), 0.4f);
            Lane(lanes, cobble, 2.4f, new Vector3(0f, 0f, 9.4f), new Vector3(0f, 0f, 14.1f));
            foreach (float x in new[] { -2.2f, 2.2f })
                Pole(village, "Estandarte", new Vector3(x, 0f, 14.1f), 0f);
            Transform hallPlot = Group("Parcela de la casa comunal", village);
            FenceLine(hallPlot, new Vector3(-8.2f, 0f, 13.6f), new Vector3(-8.2f, 0f, 26.8f));
            FenceLine(hallPlot, new Vector3(-8.2f, 0f, 26.8f), new Vector3(8.2f, 0f, 26.8f));
            FenceLine(hallPlot, new Vector3(8.2f, 0f, 26.8f), new Vector3(8.2f, 0f, 13.6f));
            FenceLine(hallPlot, new Vector3(-8.2f, 0f, 13.6f), new Vector3(-2f, 0f, 13.6f));
            FenceLine(hallPlot, new Vector3(2f, 0f, 13.6f), new Vector3(8.2f, 0f, 13.6f));
            foreach (Vector3 p in new[] { new Vector3(-6.9f, 0f, 14.6f), new Vector3(6.9f, 0f, 14.6f), new Vector3(-7.2f, 0f, 19f), new Vector3(7.2f, 0f, 19f), new Vector3(-6.5f, 0f, 25.6f), new Vector3(6.5f, 0f, 25.6f) })
                Kit(p.x < 0 ? "Flores_Violetas" : "Flores_Blancas", hallPlot, p, p.z * 31f, 1.3f, shadows: false);
            Kit("Arbusto", hallPlot, new Vector3(-7.3f, 0f, 22.5f), 30f, 1.2f);
            Kit("Arbusto", hallPlot, new Vector3(7.3f, 0f, 23f), 80f, 1.1f);

            // ---- Oeste: la carpintería de Brumo con su patio, que se une al de la cabaña.
            Transform carpentry = Building(village, "Carpintería", "Carpinteria", CarpentryCenter, 0f, new Vector3(4.5f, 2.1f, 3.6f), 1.5f, new Vector3(-1.6f, 0f, 0f), 1.2f);
            Blocker("Cobertizo (bloqueo)", carpentry, new Vector3(2.25f, 0.85f, -0.25f), new Vector3(3.4f, 1.7f, 3.5f));
            Smoke(carpentry, new Vector3(-2.8f, 4.15f, 0.6f), 0.6f);
            Prop(village, "Lena", new Vector3(-12.6f, 0f, 6.4f), 100f, new Vector3(0.9f, 0.6f, 1f));
            Prop(village, "Tocon", new Vector3(-15f, 0f, 5.4f), 30f, new Vector3(0.6f, 0.5f, 0.6f));
            Prop(village, "Banco", new Vector3(-19.5f, 0f, 5.6f), 10f, new Vector3(1.1f, 0.42f, 0.32f), default, 1.3f);
            Prop(village, "Carro", new Vector3(-23.4f, 0f, 6.1f), 200f, new Vector3(1.9f, 0.7f, 0.9f), new Vector3(-0.3f, 0f, 0f));
            Prop(village, "Cajas", new Vector3(-22.3f, 0f, 9.4f), 80f, new Vector3(1.4f, 0.8f, 0.8f), new Vector3(0f, 0f, 0.05f));

            // ---- La casita reservada para Nara (epílogo), con su jardín hacia el camino del noroeste.
            Transform nara = Building(village, "Casita del noroeste (Nara)", "Casita_A", NaraHouse, -90f, new Vector3(4.3f, 2f, 3.4f), 1.5f, default, 1.3f);
            Smoke(nara, new Vector3(1.25f, 4.05f, 0.6f), 0.3f);
            Transform naraGarden = Group("Jardín de la casita", village);
            FenceLine(naraGarden, new Vector3(-17f, 0f, 16f), new Vector3(-14.9f, 0f, 16.4f));
            FenceLine(naraGarden, new Vector3(-17f, 0f, 23f), new Vector3(-15.6f, 0f, 23f));
            FenceLine(naraGarden, new Vector3(-14.9f, 0f, 16.4f), new Vector3(-14.9f, 0f, 18.6f));
            FenceLine(naraGarden, new Vector3(-14.9f, 0f, 20.4f), new Vector3(-15.6f, 0f, 23f));
            Kit("Cancela", naraGarden, new Vector3(-14.9f, 0f, 19.5f), 90f);
            Lane(lanes, cobble, 1.2f, new Vector3(-17.1f, 0f, 19.5f), new Vector3(-13.6f, 0f, 19.5f));
            Kit("Flores_Violetas", naraGarden, new Vector3(-16.2f, 0f, 17.4f), 0f, 1.3f, shadows: false);
            Kit("Flores_Blancas", naraGarden, new Vector3(-16.1f, 0f, 21.8f), 50f, 1.3f, shadows: false);
            Kit("Maceta", naraGarden, new Vector3(-17.3f, 0f, 18.4f), 0f, 1.4f);

            // ---- Solar junto a la cabaña: espacio para ampliar el refugio de Brumo (M-BRUMO).
            Transform plot = Group("Solar del refugio", village);
            plot.localPosition = RefugePlot;
            foreach (Vector3 corner in new[] { new Vector3(-3f, 0f, -2.2f), new Vector3(3f, 0f, -2.2f), new Vector3(-3f, 0f, 2.2f), new Vector3(3f, 0f, 2.2f) })
                Pole(plot, "Hito", corner, corner.x * 20f);
            Prop(plot, "Lena", new Vector3(-1f, 0f, 0.4f), 90f, new Vector3(0.9f, 0.6f, 1f));
            Prop(plot, "Cajas", new Vector3(1.4f, 0f, -0.6f), 20f, new Vector3(1.4f, 0.8f, 0.8f), new Vector3(0f, 0f, 0.05f));
            Material newWood = Mat("Madera nueva", new Color(0.72f, 0.52f, 0.32f));
            for (int i = 0; i < 4; i++)
                Part(PrimitiveType.Cube, "Tablón", plot, new Vector3(0.6f, 0.05f + i * 0.06f, 1.2f), new Vector3(2.4f, 0.05f, 0.24f), newWood, Quaternion.Euler(0f, 8f * i, 0f));

            BuildCabinGarden(village);

            // ---- Noreste: el taller de Timo con su caldera de cobre y su patio.
            Transform tinkerer = Building(village, "Taller de Timo", "Taller_Mecanismos", TinkererCenter, 0f, new Vector3(4.7f, 2.2f, 3.7f), 1.5f, default, 1.2f);
            Solid(Primitive(PrimitiveType.Cylinder, "Caldera (bloqueo)", tinkerer, new Vector3(-3f, 0.9f, 0.2f), new Vector3(1.45f, 0.9f, 1.45f), null));
            Blocker("Banco de trabajo (bloqueo)", tinkerer, new Vector3(-1.25f, 0.45f, -2.3f), new Vector3(3.4f, 0.9f, 1f));
            Smoke(tinkerer, new Vector3(-1.3f, 4.7f, 0.5f), 0.1f);
            Transform yard = Group("Patio del taller", village);
            FenceLine(yard, new Vector3(12.4f, 0f, 24.6f), new Vector3(12.4f, 0f, 32.8f));
            FenceLine(yard, new Vector3(12.4f, 0f, 32.8f), new Vector3(22.4f, 0f, 32.8f));
            FenceLine(yard, new Vector3(22.4f, 0f, 32.8f), new Vector3(22.4f, 0f, 27.6f));
            Prop(yard, "Cajas", new Vector3(21f, 0f, 30.9f), 15f, new Vector3(1.4f, 0.8f, 0.8f), new Vector3(0f, 0f, 0.05f));
            Prop(yard, "Barril", new Vector3(21.3f, 0f, 29.2f), 0f, new Vector3(0.55f, 0.7f, 0.55f));
            Prop(yard, "Carro", new Vector3(13.8f, 0f, 31.3f), 120f, new Vector3(1.9f, 0.7f, 0.9f), new Vector3(-0.3f, 0f, 0f));

            // ---- Noreste: vivienda con huerto y tendedero, y otra pequeña junto al camino del depósito.
            Transform northEast = Building(village, "Vivienda del noreste", "Casita_B", NorthEastHouse, 90f, new Vector3(5f, 2.1f, 3.5f), 1.6f, default, 1.3f);
            Smoke(northEast, new Vector3(-1.5f, 4.25f, 0.7f), 0.5f);
            Transform nePlot = Group("Huerto del noreste", village);
            FenceLine(nePlot, new Vector3(25.2f, 0f, 15.4f), new Vector3(29.4f, 0f, 15.4f));
            FenceLine(nePlot, new Vector3(25.2f, 0f, 15.4f), new Vector3(25.2f, 0f, 18.5f));
            FenceLine(nePlot, new Vector3(25.2f, 0f, 20.5f), new Vector3(25.2f, 0f, 23.4f));
            FenceLine(nePlot, new Vector3(25.2f, 0f, 23.4f), new Vector3(29.4f, 0f, 23.4f));
            Kit("Cancela", nePlot, new Vector3(25.2f, 0f, 19.5f), 90f);
            Kit("Bancal", nePlot, new Vector3(27.3f, 0f, 17f), 90f);
            Kit("Bancal", nePlot, new Vector3(27.3f, 0f, 22f), 90f);
            Prop(nePlot, "Tendedero", new Vector3(36.6f, 0f, 23.6f), 70f, new Vector3(2.8f, 1.4f, 0.4f));
            Prop(nePlot, "Barril", new Vector3(34.4f, 0f, 16.4f), 0f, new Vector3(0.55f, 0.7f, 0.55f));
            Transform millRoad = Building(village, "Vivienda del camino del depósito", "Casita_C", MillRoadHouse, 90f, new Vector3(3.6f, 1.85f, 3.1f), 1.35f, default, 1.3f);
            Smoke(millRoad, new Vector3(-0.9f, 3.75f, 0.5f), 0.7f);
            Transform roadPlot = Group("Jardín del camino del depósito", village);
            FenceLine(roadPlot, new Vector3(28.6f, 0f, 30.6f), new Vector3(28.6f, 0f, 33.1f));
            FenceLine(roadPlot, new Vector3(28.6f, 0f, 34.9f), new Vector3(28.6f, 0f, 37.4f));
            Kit("Flores_Violetas", roadPlot, new Vector3(29.4f, 0f, 31.6f), 0f, 1.3f, shadows: false);
            Kit("Flores_Blancas", roadPlot, new Vector3(29.4f, 0f, 36.4f), 0f, 1.3f, shadows: false);

            // ---- Ribera del molino: un cobertizo de piedra al fondo del patio.
            Transform shed = Building(village, "Cobertizo del molino", "Casita_C", new Vector3(-19.8f, 0f, 55.6f), 0f, new Vector3(3.6f, 1.85f, 3.1f), 1.35f);
            Smoke(shed, new Vector3(-0.9f, 3.75f, 0.5f), 0.2f);

            BuildPipYard(village);
            BuildOrchard(village);
            BuildVillageTrees(village);
            BuildPlazaProps(village);
            BuildSealedArch(village, lanes);
            BuildWaysideProps(village);
        }

        // ---------- Biblioteca ----------

        /// <summary>
        /// El árbol biblioteca en la otra orilla (v4): un árbol enorme de unos 19 m, con la puerta en arco sobre
        /// escalones de piedra mirando al puente B, y su claro de lectura. Tronco, raíces y escalones son
        /// colisión; el tronco y la copa se ocultan por separado si tapan al gato.
        /// </summary>
        static void BuildLibrary(Transform village, Transform lanes)
        {
            Transform library = Group("Biblioteca de Lira", village);
            library.SetLocalPositionAndRotation(LibraryCenter, Quaternion.Euler(0f, LibraryYaw, 0f));
            Transform trunk = Occluder("Tronco", library);
            // El cilindro de Unity choca como una cápsula: se hunde para que a ras de suelo tenga todo su radio.
            Solid(Primitive(PrimitiveType.Cylinder, "Tronco (bloqueo)", trunk, Vector3.zero, new Vector3(6.2f, 6f, 6.2f), null));
            for (int i = 0; i < 11; i++)
            {
                // Los mismos contrafuertes de la pieza, del tronco hacia fuera.
                float angle = (-56f + i * 29f) * Mathf.Deg2Rad;
                var direction = new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle));
                var root = new GameObject("Raíz (bloqueo)");
                root.transform.SetParent(trunk, false);
                root.transform.localPosition = direction * 4.1f + Vector3.up * 0.6f;
                root.transform.localRotation = Quaternion.LookRotation(direction);
                root.AddComponent<BoxCollider>().size = new Vector3(1.1f, 1.2f, 3.2f);
            }
            Blocker("Escalones (bloqueo)", trunk, new Vector3(0f, 0.3f, -3.65f), new Vector3(3.3f, 0.6f, 1.7f));
            Blocker("Estantería (bloqueo)", trunk, new Vector3(-2.35f, 0.8f, -2.3f), new Vector3(1.6f, 1.6f, 0.6f));
            Kit("Biblioteca_Arbol_Tronco", trunk, Vector3.zero);
            Transform crown = Occluder("Copa", library);
            var crownCollider = new GameObject("Copa (ocultación)").AddComponent<SphereCollider>();
            crownCollider.transform.SetParent(crown, false);
            crownCollider.transform.localPosition = new Vector3(0f, 14f, 0f);
            crownCollider.radius = 8.5f;
            Kit("Biblioteca_Arbol_Copa", crown, Vector3.zero);
            foreach (Vector3 p in new[] { new Vector3(0f, 2.2f, -4f), new Vector3(0f, 4.4f, -3.4f) })
            {
                var libraryLight = new GameObject("Luz de la biblioteca").AddComponent<Light>();
                libraryLight.transform.SetParent(library, false);
                libraryLight.transform.localPosition = p;
                libraryLight.type = LightType.Point;
                libraryLight.color = new Color(1f, 0.74f, 0.45f);
                libraryLight.range = 6f;
                libraryLight.intensity = 1.8f;
            }

            // Claro de lectura en el eje de la puerta: el camino del puente B desemboca en un corro de losas
            // y desde ahí se ve el árbol de frente. Bancos a los lados, mesa, piedra del pacto y flores.
            Transform clearing = Group("Claro de lectura", village);
            Material slabs = Mat("Losas", new Color(0.62f, 0.6f, 0.55f));
            Part(PrimitiveType.Cylinder, "Corro de losas", clearing, ReadingCircle + Vector3.up * 0.008f, new Vector3(5.4f, 0.006f, 5.4f), slabs);
            Strip("Camino", clearing, ReadingCircle, LibraryCenter + Quaternion.Euler(0f, LibraryYaw, 0f) * new Vector3(0f, 0f, -4.4f), 2.2f, slabs, 0.0085f);
            var across = new Vector3(0.707f, 0f, -0.707f);
            foreach (float side in new[] { -1f, 1f })
                Prop(clearing, "Banco", ReadingCircle + across * side * 3.1f, -45f, new Vector3(1.1f, 0.42f, 0.32f));
            Prop(clearing, "Mesa_Mapas", new Vector3(-46.4f, 0f, 34.2f), 45f, new Vector3(1.3f, 0.55f, 0.8f));
            Prop(clearing, "Piedra_Runa", new Vector3(-47f, 0f, 38.6f), 60f, new Vector3(0.9f, 1.3f, 0.5f));
            foreach (Vector3 p in new[] { new Vector3(-39.6f, 0f, 36.4f), new Vector3(-44.2f, 0f, 41f), new Vector3(-41.2f, 0f, 32f), new Vector3(-46.2f, 0f, 36.8f) })
                Kit(p.x > -42f ? "Flores_Violetas" : "Flores_Blancas", clearing, p, p.z * 23f, 1.4f, shadows: false);
            Kit("Setas", clearing, new Vector3(-36.6f, 0f, 36.4f), 20f, 1.2f, shadows: false);
            // Losas sueltas junto al sendero, como en la referencia.
            Material stepping = Mat("PiedraBlanca", new Color(0.86f, 0.85f, 0.8f));
            for (int i = 0; i < 7; i++)
            {
                Vector3 p = Vector3.Lerp(new Vector3(-34.2f, 0f, 31.9f), new Vector3(-41.2f, 0f, 34.6f), i / 6f) + new Vector3(0f, 0.012f, 0.9f * (i % 2 == 0 ? 1f : 0.7f));
                Part(PrimitiveType.Cube, "Losa", clearing, p, new Vector3(0.55f, 0.02f, 0.42f), stepping, Quaternion.Euler(0f, i * 23f, 0f));
            }
        }

        // ---------- Utilidades de edificios ----------

        /// <summary>
        /// Edificio cerrado del kit: una pieza, su huella como colisión y las dos aguas del tejado para la
        /// ocultación de ISO. La cumbrera va en X local y la fachada en −Z; <paramref name="yaw"/> lo orienta
        /// y <paramref name="scale"/> lo agranda entero (colisiones incluidas).
        /// </summary>
        static Transform Building(Transform parent, string name, string piece, Vector3 position, float yaw, Vector3 size, float rise, Vector3 offset = default, float scale = 1f)
        {
            Transform building = Group(name, parent);
            building.SetLocalPositionAndRotation(position, Quaternion.Euler(0f, yaw, 0f));
            building.localScale = Vector3.one * scale;
            building.gameObject.AddComponent<IsoOccluder>();
            Solid(Box("Muros", building, offset + new Vector3(0f, size.y / 2f, 0f), size, null));
            GableColliders(building, offset + new Vector3(0f, size.y + rise, 0f), size.x, size.z / 2f, rise, alongX: true);
            Kit(piece, building, Vector3.zero);

            // Verde al pie de los muros: matorrales en las esquinas de atrás y flores a los lados.
            var random = new System.Random(Mathf.RoundToInt(position.x * 13f + position.z * 7f));
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            foreach (int side in new[] { -1, 1 })
            {
                float x = side * (size.x / 2f + 0.4f);
                Kit("Arbusto", building, offset + new Vector3(x, 0f, size.z / 2f - Range(0f, 0.5f)), Range(0f, 360f), Range(0.85f, 1.2f));
                Kit(random.NextDouble() < 0.5 ? "Flores_Violetas" : "Flores_Blancas", building, offset + new Vector3(x + side * 0.1f, 0f, Range(-0.9f, 0.2f)), Range(0f, 360f), Range(1f, 1.3f), shadows: false);
                Kit("Mata", building, offset + new Vector3(x, 0f, Range(-1.5f, -1f)), Range(0f, 360f), Range(1f, 1.4f), shadows: false);
            }
            return building;
        }

        /// <summary>Pieza suelta del kit con una caja de colisión de <paramref name="size"/> apoyada en el suelo.</summary>
        static GameObject Prop(Transform parent, string piece, Vector3 position, float yaw, Vector3 size, Vector3 center = default, float scale = 1f)
        {
            GameObject prop = Kit(piece, parent, position, yaw, scale);
            var box = prop.AddComponent<BoxCollider>();
            box.center = center + Vector3.up * (size.y / 2f);
            box.size = size;
            return prop;
        }

        static void Pole(Transform parent, string piece, Vector3 position, float yaw)
        {
            GameObject pole = Kit(piece, parent, position, yaw);
            var capsule = pole.AddComponent<CapsuleCollider>();
            capsule.center = new Vector3(0f, 0.8f, 0f);
            capsule.radius = 0.1f;
            capsule.height = 1.6f;
        }

        /// <summary>Calleja empedrada: por encima de los caminos de tierra y por debajo de las losas de la plaza.</summary>
        static void Lane(Transform parent, Material material, float width, params Vector3[] points)
        {
            for (int i = 1; i < points.Length; i++) Strip("Camino", parent, points[i - 1], points[i], width, material, 0.0075f);
        }

        /// <summary>Valla de tramos del kit de <paramref name="a"/> a <paramref name="b"/>, estirados para cerrar justo.</summary>
        static void FenceLine(Transform parent, Vector3 a, Vector3 b)
        {
            float length = Vector3.Distance(a, b);
            int count = Mathf.Max(1, Mathf.RoundToInt(length / 2f));
            float yaw = Mathf.Atan2(b.x - a.x, b.z - a.z) * Mathf.Rad2Deg - 90f;
            for (int i = 0; i < count; i++)
            {
                GameObject fence = Kit("Valla", parent, Vector3.Lerp(a, b, (i + 0.5f) / count), yaw);
                fence.transform.localScale = new Vector3(length / count / 2f, 1f, 1f);
                var box = fence.AddComponent<BoxCollider>();
                box.center = new Vector3(0f, 0.4f, -0.04f);
                box.size = new Vector3(2.1f, 0.8f, 0.16f);
            }
        }

        /// <summary>Bocanadas de humo sobre una chimenea (posición local de su boca).</summary>
        static void Smoke(Transform building, Vector3 top, float phase = 0f)
        {
            Transform smoke = Group("Humo", building);
            smoke.localPosition = top;
            Material material = Mat("Humo", new Color(0.9f, 0.89f, 0.85f));
            var puffs = new Object[4];
            for (int i = 0; i < puffs.Length; i++)
            {
                GameObject puff = Part(PrimitiveType.Sphere, "Bocanada", smoke, Vector3.zero, Vector3.zero, material);
                puff.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
                puffs[i] = puff.transform;
            }
            var chimney = smoke.gameObject.AddComponent<ChimneySmoke>();
            SetRefs(chimney, "puffs", puffs);
            SetFloat(chimney, "seconds", 4.5f + phase);
        }

        // ---------- Plaza ----------

        static void BuildPlazaProps(Transform village)
        {
            Transform plaza = Group("Plaza (mobiliario)", village);

            // La caseta de frutas en el borde oeste, de cara al pozo; deja libre el paso del oeste.
            Prop(plaza, "Puesto", new Vector3(-8.3f, 0f, 3.6f), -66f, new Vector3(2.3f, 1.1f, 1f), new Vector3(0.1f, 0f, 0f));
            Prop(plaza, "Cajas", new Vector3(-7.6f, 0f, 6.1f), -40f, new Vector3(1.4f, 0.8f, 0.8f), new Vector3(0f, 0f, 0.05f));
            Prop(plaza, "Barril", new Vector3(-9.6f, 0f, 1.9f), 0f, new Vector3(0.55f, 0.7f, 0.55f));

            // Tres bases de soporte de emergencia (C10.04): al oeste, al noreste y al sureste. No dan capacidad.
            foreach (float angle in new[] { 210f, 65f, 320f })
            {
                float radians = angle * Mathf.Deg2Rad;
                var position = new Vector3(Mathf.Cos(radians), 0f, Mathf.Sin(radians)) * 8f;
                Prop(plaza, "Base_Soporte", position, -angle + 90f, new Vector3(0.96f, 0.62f, 0.96f));
            }

            foreach (var (position, yaw) in new[] { (new Vector3(-3.9f, 0f, -7.3f), 15f), (new Vector3(3.9f, 0f, -7.3f), -15f) })
                Prop(plaza, "Banco", position, yaw, new Vector3(1.1f, 0.42f, 0.32f));

            // Parterres en el borde, entre las entradas.
            int n = 0;
            foreach (float angle in new[] { 245f, 295f, 20f, 152f })
            {
                float radians = angle * Mathf.Deg2Rad;
                var position = new Vector3(Mathf.Cos(radians), 0f, Mathf.Sin(radians)) * 10.3f;
                Prop(plaza, n++ % 2 == 0 ? "Parterre_Violeta" : "Parterre_Rosa", position, -angle + 90f, new Vector3(2f, 0.45f, 0.8f));
            }

            // Estandartes del pacto en la entrada sur y señal en el cruce.
            foreach (Vector3 p in new[] { new Vector3(-2.2f, 0f, -10.4f), new Vector3(2.2f, 0f, -10.4f) })
                Pole(plaza, "Estandarte", p, p.x * 9f);
            Pole(plaza, "Senal", new Vector3(-7.6f, 0f, 8.7f), 140f);
            Kit("Maceta", plaza, new Vector3(-5.2f, 0f, -6.2f), 0f, 1.4f);
            Kit("Maceta", plaza, new Vector3(5.3f, 0f, -6.6f), 60f, 1.4f);
        }

        // ---------- Huertos, patio de Pip y frutal ----------

        /// <summary>Huerto vallado al suroeste de la cabaña, con su cancela hacia el patio.</summary>
        static void BuildCabinGarden(Transform village)
        {
            Transform garden = Group("Huerto de Brumo", village);
            garden.localPosition = CabinGarden;
            FenceLine(garden, new Vector3(-4.5f, 0f, -3f), new Vector3(4.5f, 0f, -3f));
            FenceLine(garden, new Vector3(-4.5f, 0f, -3f), new Vector3(-4.5f, 0f, 3f));
            FenceLine(garden, new Vector3(-4.5f, 0f, 3f), new Vector3(4.5f, 0f, 3f));
            FenceLine(garden, new Vector3(4.5f, 0f, -3f), new Vector3(4.5f, 0f, 1.1f));
            GameObject arch = Kit("Arco_Rosas", garden, new Vector3(4.5f, 0f, 2.1f), 90f);
            foreach (float z in new[] { -0.72f, 0.72f })
            {
                var post = arch.AddComponent<CapsuleCollider>();
                post.center = new Vector3(z, 0.7f, 0.15f);
                post.radius = 0.12f;
                post.height = 1.4f;
            }
            Kit("Bancal", garden, new Vector3(-2.3f, 0f, -1.4f));
            Kit("Bancal", garden, new Vector3(-2.3f, 0f, 1.2f), 180f);
            Kit("Bancal", garden, new Vector3(1.4f, 0f, -1.4f), 180f);
            Kit("Bancal", garden, new Vector3(1.4f, 0f, 1.2f));
            Kit("Flores_Blancas", garden, new Vector3(3.4f, 0f, -0.2f), 0f, 1.2f);
            Prop(garden, "Barril", new Vector3(-3.8f, 0f, 3.8f), 0f, new Vector3(0.55f, 0.7f, 0.55f));
            Kit("Arbusto", garden, new Vector3(-5.2f, 0f, 2.6f), 30f, 1.1f);
            Kit("Arbusto", garden, new Vector3(-5.1f, 0f, -2.2f), 120f, 1f);
            // Carretilla con cántaros junto al camino del claro, como en la referencia.
            Prop(village, "Carro", new Vector3(-16.4f, 0f, -12.4f), 160f, new Vector3(1.9f, 0.7f, 0.9f), new Vector3(-0.3f, 0f, 0f));
            Prop(village, "Barril", new Vector3(-17.8f, 0f, -11.3f), 0f, new Vector3(0.55f, 0.7f, 0.55f));
            Kit("Maceta", village, new Vector3(-15.3f, 0f, -13.4f), 0f, 1.5f);
        }

        /// <summary>
        /// Patio de la casa de Pip y Elio: vallado, amplio y despejado delante del porche (el combate de la
        /// noche), con el arco de cintas en la entrada desde la plaza y la salida al sendero del este.
        /// </summary>
        static void BuildPipYard(Transform village)
        {
            Transform yard = Group("Patio de Pip y Elio", village);
            float west = 19.6f, east = 38.4f, south = -10.6f, north = 8.6f;
            FenceLine(yard, new Vector3(west, 0f, south), new Vector3(east, 0f, south));
            FenceLine(yard, new Vector3(west, 0f, south), new Vector3(west, 0f, -4.8f));
            FenceLine(yard, new Vector3(west, 0f, -2.2f), new Vector3(west, 0f, north));
            FenceLine(yard, new Vector3(west, 0f, north), new Vector3(east, 0f, north));
            FenceLine(yard, new Vector3(east, 0f, north), new Vector3(east, 0f, -4.4f));
            FenceLine(yard, new Vector3(east, 0f, -6.6f), new Vector3(east, 0f, south));
            GameObject arch = Kit("Arco_Cintas", yard, new Vector3(west, 0f, -3.5f), 90f);
            foreach (float z in new[] { -0.75f, 0.75f })
            {
                var post = arch.AddComponent<CapsuleCollider>();
                post.center = new Vector3(z, 0.7f, 0f);
                post.radius = 0.1f;
                post.height = 1.4f;
            }
            Kit("Cancela", yard, new Vector3(east, 0f, -5.5f), 90f);
            // Flores a lo largo de la valla, lejos del porche.
            int i = 0;
            foreach (Vector3 p in new[]
            {
                new Vector3(21.6f, 0f, -9.6f), new Vector3(25.2f, 0f, -9.6f), new Vector3(32f, 0f, -9.6f), new Vector3(35.6f, 0f, -9.6f),
                new Vector3(20.6f, 0f, 3.2f), new Vector3(37.4f, 0f, 0.6f), new Vector3(23f, 0f, 7.6f), new Vector3(35.4f, 0f, 7.6f),
            })
                Prop(yard, i++ % 2 == 0 ? "Parterre_Violeta" : "Parterre_Rosa", p, Mathf.Abs(p.z) > 7f ? 0f : 90f, new Vector3(2f, 0.45f, 0.8f));
            Kit("Flores_Violetas", yard, new Vector3(24.4f, 0f, 5.6f), 0f, 1.4f, shadows: false);
            Kit("Flores_Blancas", yard, new Vector3(36.6f, 0f, 4.8f), 0f, 1.4f, shadows: false);
            Prop(yard, "Barril", new Vector3(36.9f, 0f, -8.9f), 0f, new Vector3(0.55f, 0.7f, 0.55f));
            Kit("Arbusto", yard, new Vector3(21f, 0f, 7.2f), 0f, 1.2f);
            Kit("Arbusto", yard, new Vector3(37.2f, 0f, 7.4f), 0f, 1.1f);
        }

        /// <summary>El frutal entre la casa comunal y el río: árboles bajos y terreno abierto.</summary>
        static void BuildOrchard(Transform village)
        {
            Transform orchard = Group("Frutal", village);
            foreach (Vector3 p in new[]
            {
                new Vector3(-9f, 0f, 31f), new Vector3(-5.2f, 0f, 34.6f), new Vector3(-1.2f, 0f, 30.6f), new Vector3(2.6f, 0f, 35f),
                new Vector3(6.4f, 0f, 31.2f), new Vector3(10.2f, 0f, 35.4f), new Vector3(-12.2f, 0f, 35.2f), new Vector3(13.6f, 0f, 31.6f),
                new Vector3(-6.4f, 0f, 28.4f), new Vector3(5.2f, 0f, 28.2f),
            })
            {
                GameObject tree = Kit("Frutal", orchard, p, p.x * 47f, 1f + Mathf.Abs(Mathf.Sin(p.x + p.z)) * 0.25f);
                var trunk = tree.AddComponent<CapsuleCollider>();
                trunk.center = new Vector3(0f, 0.8f, 0f);
                trunk.radius = 0.2f;
                trunk.height = 1.6f;
            }
            Prop(orchard, "Cajas", new Vector3(0.8f, 0f, 32.9f), 10f, new Vector3(1.4f, 0.8f, 0.8f), new Vector3(0f, 0f, 0.05f));
            Prop(orchard, "Carro", new Vector3(8.4f, 0f, 33.4f), 250f, new Vector3(1.9f, 0.7f, 0.9f), new Vector3(-0.3f, 0f, 0f));
        }

        /// <summary>Árboles entre las casas: sombra y verde dentro de la aldea, sin cortar caminos.</summary>
        static void BuildVillageTrees(Transform village)
        {
            Transform trees = Group("Árboles de la aldea", village);
            foreach (Vector3 p in new[]
            {
                new Vector3(-25.2f, 0f, 12.6f), new Vector3(-35.6f, 0f, 9.4f), new Vector3(-36.4f, 0f, -9.6f), new Vector3(-22.6f, 0f, -9.4f),
                new Vector3(-14.4f, 0f, -11.4f), new Vector3(-11.6f, 0f, 24.8f), new Vector3(-22.4f, 0f, 31.6f), new Vector3(-8.6f, 0f, -14.2f),
                new Vector3(9.2f, 0f, -14.6f), new Vector3(15.6f, 0f, -12.4f), new Vector3(24.6f, 0f, -18.6f), new Vector3(36.4f, 0f, -16.8f),
                new Vector3(13.6f, 0f, 7.2f), new Vector3(20.2f, 0f, 11.8f), new Vector3(38.6f, 0f, 11.2f), new Vector3(38.2f, 0f, 29.8f),
                new Vector3(14.6f, 0f, 38.6f), new Vector3(-31.8f, 0f, 21.6f), new Vector3(8.6f, 0f, 19.6f), new Vector3(-12.4f, 0f, 41f),
                new Vector3(-29.4f, 0f, -17.6f), new Vector3(-19f, 0f, -22.6f), new Vector3(12.6f, 0f, -24.4f), new Vector3(19.4f, 0f, -29f),
                new Vector3(30.4f, 0f, -26.6f), new Vector3(8.2f, 0f, -18.4f), new Vector3(-38.4f, 0f, 2.4f),
                new Vector3(-24.6f, 0f, -14.6f), new Vector3(-34.2f, 0f, -16.6f), new Vector3(-13.2f, 0f, -21.4f), new Vector3(14.8f, 0f, -19.2f),
                new Vector3(22.6f, 0f, -14.2f), new Vector3(33.6f, 0f, -21f), new Vector3(39.2f, 0f, -24.4f), new Vector3(-37.6f, 0f, 16.4f),
                new Vector3(-24.4f, 0f, 19.8f), new Vector3(11.6f, 0f, 24.8f), new Vector3(35.4f, 0f, 37.8f), new Vector3(18.6f, 0f, 35.4f),
            })
                PlaceTree(trees, p, 0.95f + Mathf.Abs(Mathf.Sin(p.x * 1.3f + p.z)) * 0.45f);
        }

        /// <summary>
        /// El Corazón Blanco, lejos al noreste, por encima del bosque (C01.04): otro árbol, no la biblioteca.
        /// Fuera de la zona de juego; se ve desde la vista de revisión y en las vistas en perspectiva.
        /// </summary>
        static void BuildWhiteHeart(Transform world)
        {
            Transform heart = Group("Corazón Blanco (lejano)", world);
            heart.localPosition = OnGround(new Vector3(84f, 0f, 208f));
            Kit("Corazon_Blanco", heart, Vector3.zero, 20f, 5.6f, shadows: false);
            // Bosque lejano entre la aldea y el árbol: copas grandes, sin colisión ni sombras.
            var random = new System.Random(5);
            for (float x = -90f; x < 130f; x += 11f)
                for (float z = 92f; z < 205f; z += 11f)
                {
                    var p = new Vector3(x + (float)random.NextDouble() * 6f, 0f, z + (float)random.NextDouble() * 6f);
                    if ((p - heart.localPosition).sqrMagnitude < 26f * 26f) continue;
                    Kit(TreeVariants[random.Next(TreeVariants.Length)], heart.parent, OnGround(p), (float)random.NextDouble() * 360f, 2.2f + (float)random.NextDouble() * 1.4f, shadows: false);
                }
        }

        // ---------- Acceso sellado ----------

        /// <summary>
        /// Arco de raíces al norte del molino, al final de un sendero: un acceso sellado hacia el resto del
        /// bosque (rutas de capítulos posteriores), con su piedra del pacto. No se puede cruzar.
        /// </summary>
        static void BuildSealedArch(Transform village, Transform lanes)
        {
            Transform arch = Group("Acceso sellado", village);
            arch.localPosition = SealedArch;
            Blocker("Arco (bloqueo)", arch, new Vector3(0f, 1.5f, 0f), new Vector3(5.6f, 3f, 1.6f));
            Kit("Arco_Raices", arch, Vector3.zero);
            var glow = new GameObject("Luz de las raíces").AddComponent<Light>();
            glow.transform.SetParent(arch, false);
            glow.transform.localPosition = new Vector3(0f, 1.6f, -1.2f);
            glow.type = LightType.Point;
            glow.color = new Color(0.9f, 0.92f, 1f);
            glow.range = 5f;
            glow.intensity = 1.2f;
            Prop(village, "Piedra_Runa", SealedArch + new Vector3(3.6f, 0f, -1.8f), 60f, new Vector3(0.9f, 1.3f, 0.5f));
            Kit("Hito", village, SealedArch + new Vector3(-3.4f, 0f, -1.5f), 0f, 1.2f);
        }

        // ---------- Caminos, río y detalles ----------

        static void BuildWaysideProps(Transform village)
        {
            Transform wayside = Group("Caminos y río", village);

            // La piedra del pacto en el claro de la Corteza; hitos de piedras blancas en el camino de llegada.
            Prop(wayside, "Piedra_Runa", new Vector3(1.4f, 0f, -20.6f), -20f, new Vector3(0.9f, 1.3f, 0.5f));
            Kit("Roca_A", wayside, new Vector3(2.4f, 0f, -24.6f), 40f, 1.1f);
            Kit("Tocon", wayside, new Vector3(-8.6f, 0f, -14.2f), 0f, 1.1f);
            int cairns = 0;
            for (int i = 1; i < EntranceRoad.Length; i++)
            {
                Vector3 d = EntranceRoad[i] - EntranceRoad[i - 1];
                Vector3 side = Vector3.Cross(Vector3.up, d.normalized);
                for (float t = 5f; t < d.magnitude; t += 11f, cairns++)
                    Kit("Hito", wayside, EntranceRoad[i - 1] + d.normalized * t + side * (cairns % 2 == 0 ? 2.5f : -2.5f), cairns * 47f, 1.1f);
            }
            foreach (Vector3 p in new[] { new Vector3(-24f, 0f, 24.6f), new Vector3(-20.2f, 0f, 37.4f), new Vector3(23.4f, 0f, 42f), new Vector3(-8f, 0f, 52.8f) })
                Kit("Hito", wayside, p, p.x * 31f, 1.1f);
            Pole(wayside, "Senal", new Vector3(-13.2f, 0f, 22.4f), 60f);
            Pole(wayside, "Senal", new Vector3(19.6f, 0f, 22.6f), 200f);
            Pole(wayside, "Senal", new Vector3(38.6f, 0f, -3.4f), 260f);
            Prop(wayside, "Piedra_Runa", new Vector3(-26.2f, 0f, 24.2f), 70f, new Vector3(0.9f, 1.3f, 0.5f));
            // El sendero del este se pierde en el bosque: un tronco caído lo cierra por ahora.
            Prop(wayside, "Lena", new Vector3(41.2f, 0f, -6.6f), 10f, new Vector3(0.9f, 0.6f, 1f), default, 1.4f);

            // Patio del molino: cajas, barril y leña contra el linde.
            Transform mill = GameObject.Find("Mundo/Molino").transform;
            Prop(wayside, "Cajas", mill.TransformPoint(new Vector3(-6.6f, 0f, -2.4f)), 100f, new Vector3(1.4f, 0.8f, 0.8f), new Vector3(0f, 0f, 0.05f));
            Prop(wayside, "Barril", mill.TransformPoint(new Vector3(-7f, 0f, -1.1f)), 0f, new Vector3(0.55f, 0.7f, 0.55f));
            Prop(wayside, "Lena", mill.TransformPoint(new Vector3(-7.2f, 0f, -9.4f)), 0f, new Vector3(0.9f, 0.6f, 1f));
            Prop(wayside, "Carro", mill.TransformPoint(new Vector3(-6.4f, 0f, -6.6f)), 180f, new Vector3(1.9f, 0.7f, 0.9f), new Vector3(-0.3f, 0f, 0f));

            // Juncos en las orillas y nenúfares en el agua, lejos de los puentes y de la rueda.
            var random = new System.Random(31);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            Vector3[] keepClear = { BridgeA, BridgeB, Footbridge, BridgeD, WheelCenter };
            for (int i = 1; i < River.Length; i++)
            {
                Vector3 a = River[i - 1], b = River[i];
                float length = Vector3.Distance(a, b);
                Vector3 side = Vector3.Cross(Vector3.up, (b - a).normalized);
                for (float t = Range(0f, 3f); t < length; t += Range(2.2f, 5f))
                {
                    Vector3 axis = Vector3.Lerp(a, b, t / length);
                    if (!InsidePlayArea(axis) || BaseHeight(axis) > 0.05f) continue;
                    bool clear = true;
                    foreach (Vector3 c in keepClear)
                        if (new Vector2(axis.x - c.x, axis.z - c.z).magnitude < 4f) clear = false;
                    if (!clear) continue;
                    float roll = Range(0f, 1f);
                    if (roll < 0.62f)
                    {
                        Vector3 p = axis + side * (random.NextDouble() < 0.5 ? -1f : 1f) * Range(1.2f, 1.45f);
                        p.y = Mathf.Max(GroundHeight(p), WaterLevel - 0.06f);
                        Kit("Juncos", wayside, p, Range(0f, 360f), Range(0.9f, 1.3f), shadows: false);
                    }
                    else if (roll < 0.85f)
                    {
                        Vector3 p = axis + side * Range(-0.55f, 0.55f);
                        p.y = WaterLevel + 0.006f;
                        Kit("Nenufares", wayside, p, Range(0f, 360f), Range(0.9f, 1.3f), shadows: false);
                    }
                }
            }

            // Cascada junto al puente de piedra: espuma al pie y en los saltos, como en la referencia.
            Material foam = Mat("Espuma", new Color(0.86f, 0.9f, 0.92f));
            // Láminas planas a ras del agua: sin relieve, el contorno no las convierte en discos.
            for (int i = 0; i < 14; i++)
            {
                Vector3 p = new Channel { Line = River }.At(36f + i * 0.55f) + new Vector3(Mathf.Sin(i * 2.1f) * 0.6f, 0f, Mathf.Cos(i * 1.7f) * 0.3f);
                Vector3 q = p + Vector3.up * (BaseHeight(p) + WaterLevel + 0.012f);
                GameObject streak = Part(PrimitiveType.Cube, "Espuma", wayside, q, new Vector3(0.5f + (i % 3) * 0.2f, 0.01f, 0.22f), foam, Quaternion.Euler(0f, i * 37f, 0f));
                streak.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            }

            // Rápidos del arroyo de la loma: piedras en el cauce donde baja.
            for (float meters = 6f; meters < 40f; meters += Range(1.6f, 2.6f))
            {
                Vector3 axis = new Channel { Line = River }.At(meters);
                Vector3 p = axis + new Vector3(Range(-0.8f, 0.8f), 0f, Range(-0.8f, 0.8f));
                p.y = GroundHeight(p) + 0.05f;
                Kit(random.NextDouble() < 0.4 ? "Roca_A" : "Roca_B", wayside, p, Range(0f, 360f), Range(0.7f, 1.1f));
            }
        }
    }
}
