using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using UnityEditor;
using UnityEditor.Events;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Escenas del capítulo 1 que faltaban, montadas con las piezas que ya había:
    /// C01.01 «mirar atrás»: al empezar, por el arco de dos árboles se ve el camino de fuera; cuando el gato se ha
    /// adentrado unos 12–15 m y no lo está mirando (FlagTrigger con puntos que no deben verse), ese camino se cambia por
    /// bosque cerrado. La marca de tiza del tronco del arco se puede examinar: de vuelta, deja una nota en el cuaderno.
    /// C01.01 «una pared baja como primer paso contextual»: el borde contextual de P01 (ContextualStep) en el muro bajo
    /// del sendero, por los dos lados, con su ayuda en pantalla. La ruta principal no pasa por él.
    /// C01.03 el sello: tras vencer a la Corteza, al volver junto a Mora, ella dice su frase (StoryBeat con playWhen).
    /// C01.04 Pip y el carrete: al acabar la bienvenida Pip cruza el camino delante del gato y se le cae el carrete, y al
    /// devolvérselo da las gracias (dos cortos: SandboxBuilder.Cortos.cs); se recoge como una tabla.
    /// C02.02 la cinta: Pip corre a la cabaña de Brumo cuando el gato habla con él, ayuda a sujetar el farol y entonces
    /// regala la cinta violeta, antes de la caja de testigos.
    /// </summary>
    public static partial class SandboxBuilder
    {
        /// <summary>Hito: el gato se ha adentrado en el sendero sin mirar atrás y el camino de fuera ya no existe.</summary>
        const string LostRoadFlag = "sendero_camino_perdido";
        /// <summary>Desde esta z hacia el norte el gato ya se ha adentrado: 11,5 m del arco en línea recta, 15 m por el camino.</summary>
        const float LostRoadFromZ = -132.5f;
        /// <summary>Cara lisa del tronco de Arbol_Arco_Este pensada para la marca (en el espacio de la pieza).</summary>
        static readonly Vector3 ChalkCenter = new Vector3(-0.301f, 1.30f, -0.321f);
        static readonly Vector3 ChalkNormal = new Vector3(-0.55f, 0f, -0.835f);
        const string ChalkTexturePath = Root + "/Art/Textures/Sendero/Marca_Tiza.png";

        // Pip espera bajo el árbol del oeste y cruza el camino delante del gato (que acaba la bienvenida en WelcomeLanding,
        // mirando a la plaza) en el corto «El carrete», que tiene sus sitios (SandboxBuilder.Cortos.cs). Va de oeste a este
        // porque en la isométrica la copa de ese árbol tapa todo lo que queda al oeste del camino: al revés, Pip se volvía y
        // recibía el carrete escondido bajo ella.
        static readonly Vector3 PipCrossFrom = new Vector3(-5.2f, 0f, -12.5f);
        /// <summary>Su sitio en la plaza por la tarde (era donde estaba siempre).</summary>
        static readonly Vector3 PipPlazaSpot = new Vector3(-2.8f, 0f, -3.8f);
        /// <summary>Junto al gancho del farol, al lado contrario de Brumo.</summary>
        static Vector3 PipCabinSpot => CabinCenter + new Vector3(1.3f, 0f, -3.2f);

        // ---------- C01.01: el camino de fuera y la marca de tiza ----------

        /// <summary>
        /// Lo que cambia detrás del arco de dos árboles. Antes: la cinta de tierra y sus losas siguen hacia el sur
        /// (BuildSenderoPath, «Camino de fuera»). Después: troncos, raíces y matorral donde estaba el camino, solo en su
        /// franja (el resto ya era bosque). El cambio lo marca un FlagTrigger que cubre el sendero desde z −132,5 hacia el
        /// norte y espera a que la cámara no vea el camino de fuera.
        /// </summary>
        static void BuildSenderoLostRoad(Transform root)
        {
            Vector3 G(float x, float z) => new Vector3(x, GroundHeight(new Vector3(x, 0f, z)), z);
            Transform outside = root.Find("Camino de fuera");
            Gate(root, outside.gameObject, hiddenFrom: LostRoadFlag);

            Transform closed = Group("Bosque cerrado tras el arco", root);
            var trunks = new List<Vector3>();
            // Árboles plantados sobre el camino: el primero, viejo y ancho, justo donde se veía alejarse la tierra.
            foreach (var (piece, x, z, yaw, scale) in new[]
            {
                ("Arbol_Viejo_A", 23.1f, -149.4f, 35f, 1.35f), ("Arce_Bajo_Rojo", 25.2f, -152.6f, 250f, 1.35f),
                ("Arbol_Frondoso_B", 21.6f, -153.6f, 140f, 1.3f), ("Arce_Bajo_Naranja", 26.9f, -156.8f, 80f, 1.3f),
            })
            {
                var p = new Vector3(x, 0f, z);
                if (senderoTrunks.Any(t => (t - p).sqrMagnitude < 2.4f * 2.4f)) continue;
                SenderoTree(closed, piece, x, z, yaw, scale, occluder: false, trunk: 0.5f);
                trunks.Add(p);
            }
            // Raíces que cruzan donde pasaba la tierra y una roca a un lado.
            NKit("Raiz_A", closed, G(22.3f, -146.7f), 95f, 1.35f);
            NKit("Raiz_B", closed, G(23.7f, -147.3f), 210f, 1.25f);
            NKit("Roca_Orilla_B", closed, G(20.9f, -147.4f), 60f, 1.2f);
            // Matorral, helechos y hierba en la franja del camino. En los primeros metros tras el arco solo plantas bajas:
            // ahí queda la cámara de tercera persona cuando el gato está en el vano. Las matas altas, más allá y con
            // colisión, para que la cámara se acerque al gato en vez de meterse dentro de ellas.
            var random = new System.Random(83);
            float Range(float a, float b) => a + (float)random.NextDouble() * (b - a);
            int bushes = 0;
            for (float x = 15f; x < 32f; x += 0.95f)
            {
                for (float z = -162f; z < -145f; z += 0.95f)
                {
                    var p = new Vector3(x + Range(-0.4f, 0.4f), 0f, z + Range(-0.4f, 0.4f));
                    float roll = Range(0f, 1f), yaw = Range(0f, 360f), size = Range(0f, 1f);
                    if (p.z > SenderoArch.z - 1.7f || SenderoDirt(p.x, p.z) > 0.5f || ChannelClearance(p) < 1f) continue;
                    if (trunks.Any(t => (t - p).sqrMagnitude < 0.8f)) continue;
                    p.y = GroundHeight(p);
                    bool low = p.z > SenderoArch.z - 5.3f;
                    if (!low && roll < 0.55f) Hard(NKit(roll < 0.27f ? "Arbusto_Verde_A" : "Arbusto_Verde_B", closed, p, yaw, 1.3f + size * 0.6f, shadows: false));
                    else if (roll < 0.8f) NKit(roll < 0.62f ? "Helecho_A" : "Helecho_B", closed, p, yaw, (low ? 0.9f : 1.1f) + size * 0.4f, shadows: false);
                    else if (roll < 0.88f) NKit(roll < 0.84f ? "Lupino_A" : "Lupino_B", closed, p, yaw, 1f + size * 0.3f, shadows: false);
                    else NKit(roll < 0.94f ? "Hierba_A" : "Hierba_C", closed, p, yaw, 1.2f + size * 0.3f, shadows: false);
                    bushes++;
                }
            }
            Gate(root, closed.gameObject, shownFrom: LostRoadFlag);
            closed.gameObject.SetActive(false);

            // El cambio: el gato está en el sendero, a 12 m o más del arco, y la cámara no ve el camino de fuera.
            Transform watch = Group("Camino de fuera (deja de verse)", root);
            watch.localPosition = new Vector3(5f, 1.5f, (LostRoadFromZ - 30f) / 2f);
            var volume = watch.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger = true;
            volume.size = new Vector3(100f, 4f, -30f - LostRoadFromZ);
            var trigger = watch.gameObject.AddComponent<FlagTrigger>();
            SetRef(trigger, "player", Object.FindAnyObjectByType<CatMotor>().transform);
            SetString(trigger, "flag", LostRoadFlag);
            Transform nearPoint = Group("Punto que no debe verse (vano)", watch);
            nearPoint.position = G(22.5f, -146.2f) + Vector3.up * 0.8f;
            Transform farPoint = Group("Punto que no debe verse (fondo)", watch);
            farPoint.position = G(25f, -151.6f) + Vector3.up * 0.8f;
            SetRefs(trigger, "unseen", nearPoint, farPoint);

            BuildChalkMark(root.Find("Hitos"));
            Debug.Log($"[El Bosque] Sendero: camino de fuera con {trunks.Count} árboles y {bushes} matas para cuando desaparece");
        }

        /// <summary>
        /// Marca de tiza en la cara lisa del tronco del árbol este del arco (mira al sur, a lo que era el camino de fuera)
        /// y dos «Examinar»: al llegar, el protagonista la reconoce como suya; de vuelta, tras el cambio, confirma que es
        /// el mismo arco y lo anota en el cuaderno. No hace falta para avanzar.
        /// </summary>
        static void BuildChalkMark(Transform marks)
        {
            Transform tree = marks.Find("Arbol_Arco_Este");
            Transform piece = tree.Find("Arbol_Arco_Este");
            Vector3 normal = ChalkNormal.normalized;
            Material chalk = ChalkMaterial();
            if (chalk != null)
            {
                GameObject mark = Part(PrimitiveType.Quad, "Marca de tiza", piece, ChalkCenter + normal * 0.008f, new Vector3(0.32f, 0.32f, 1f), chalk,
                    Quaternion.LookRotation(-normal, Vector3.up));
                mark.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            }

            // Se examina desde el vano. El punto queda fuera de la colisión del tronco (más gruesa que la corteza) y bajo:
            // el indicador flota 0,35 m por encima de su punto y así no tapa la marca.
            Vector3 onBark = piece.TransformPoint(ChalkCenter), outward = piece.TransformDirection(normal);
            Vector3 at = onBark;
            for (int i = 0; i < 20 && new Vector2(at.x - tree.position.x, at.z - tree.position.z).magnitude < 0.9f; i++) at += outward * 0.05f;
            at.y = GroundHeight(onBark) + 0.45f;

            Examinable Look(string name, string id, string observation)
            {
                Transform holder = Group(name, marks);
                Transform point = Group("Punto de interacción", holder);
                point.position = at;
                var examinable = holder.gameObject.AddComponent<Examinable>();
                SetString(examinable, "persistentId", Id(id));
                SetString(examinable, "label", "la marca de tiza");
                SetString(examinable, "observation", observation);
                SetRef(examinable, "point", point);
                return examinable;
            }

            Examinable arriving = Look("Marca de tiza (al llegar)", "tiza_arco", "Mi marca de tiza, en el árbol del arco. Si vuelvo por aquí, sabré que es el mismo.");
            SetString(arriving, "hiddenFrom", LostRoadFlag);
            Examinable back = Look("Marca de tiza (de vuelta)", "tiza_arco_vuelta", "El arco es el mismo: mi marca de tiza sigue ahí. El camino por el que vine, no.");
            SetString(back, "placeName", "Arco del sendero");
            SetString(back, "note", "Es el arco por el que entré: mi marca de tiza sigue en el tronco. Pero detrás ya no está el camino de fuera; solo bosque cerrado.");
            Gate(marks, back.gameObject, shownFrom: LostRoadFlag);
            back.gameObject.SetActive(false);
        }

        /// <summary>Trazo de tiza (Art/scripts/sendero_tiza.py) con luz de la escena y transparencia: de noche no brilla.</summary>
        static Material ChalkMaterial()
        {
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(ChalkTexturePath);
            if (texture == null)
            {
                Debug.LogError($"[El Bosque] Falta {ChalkTexturePath}: genera la marca con Art/scripts/sendero_tiza.py");
                return null;
            }
            var importer = (TextureImporter)AssetImporter.GetAtPath(ChalkTexturePath);
            if (importer != null && (!importer.alphaIsTransparency || importer.wrapMode != TextureWrapMode.Clamp))
            {
                importer.alphaIsTransparency = true;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.SaveAndReimport();
            }
            if (!AssetDatabase.IsValidFolder(SenderoMaterialFolder)) AssetDatabase.CreateFolder(Root + "/Materials", "Sendero");
            string path = SenderoMaterialFolder + "/Sendero marca de tiza.mat";
            Shader shader = Shader.Find("Universal Render Pipeline/Simple Lit");
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader) material.shader = shader;
            material.SetTexture("_BaseMap", texture);
            material.SetColor("_BaseColor", new Color(1f, 1f, 0.97f, 0.95f));
            material.SetColor("_SpecColor", Color.black);
            material.SetFloat("_Smoothness", 0f);
            material.SetFloat("_Surface", 1f);
            material.SetFloat("_Blend", 0f);
            // Alfa normal. Con «conservar especular» (lo de fábrica) URP la cambia a premultiplicada y lo transparente de la
            // textura se suma al tronco como un cuadro claro.
            material.SetFloat("_BlendModePreserveSpecular", 0f);
            material.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            material.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            material.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
            material.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
            material.SetFloat("_ZWrite", 0f);
            material.SetFloat("_Cull", (float)CullMode.Back);
            material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            material.DisableKeyword("_SPECULAR_COLOR");
            material.DisableKeyword("_ALPHAPREMULTIPLY_ON");
            material.renderQueue = (int)RenderQueue.Transparent;
            EditorUtility.SetDirty(material);
            return material;
        }

        // ---------- C01.01: el muro bajo como primer paso contextual ----------

        /// <summary>
        /// El borde contextual de P01 (ContextualStep: se sube con Interactuar, sin salto libre) en el tramo norte del muro
        /// bajo, por el lado del sendero y por el del claro. Arriba se camina por la coronación y se baja andando. La ayuda
        /// sale delante del muro hasta que el gato sube una vez. Una losa blanca, como las del camino, marca dónde subir.
        /// </summary>
        static void BuildSenderoWallStep(Transform root)
        {
            Transform wall = root.Find("Hitos/Muro_Bajo_A");
            Bounds b = SenderoBounds("Muro_Bajo_A");
            float top = b.max.y;
            foreach (int side in new[] { -1, 1 })
            {
                // La cara vista del muro mira a −z local, al sendero.
                Transform step = Group(side < 0 ? "Paso del muro (sendero)" : "Paso del muro (claro)", wall);
                float face = side < 0 ? b.min.z : b.max.z;
                Transform edge = Group("Arista", step);
                // Un poco fuera de la caja del muro: la línea de visión del Interactor no choca con ella.
                edge.localPosition = new Vector3(b.center.x, top - 0.05f, face + side * 0.12f);
                edge.localRotation = Quaternion.LookRotation(new Vector3(0f, 0f, side));
                Transform landing = Group("Llegada", step);
                landing.localPosition = new Vector3(b.center.x, top, b.center.z);
                var contextual = step.gameObject.AddComponent<ContextualStep>();
                SetString(contextual, "prompt", "Subir al muro");
                SetRef(contextual, "edge", edge);
                SetRef(contextual, "landing", landing);
            }
            NKit("Losa_C", wall, new Vector3(b.center.x, 0.016f, b.min.z - 0.5f), 30f, 0.9f, shadows: false).name = "Losa del paso";

            Transform hint = Hint(root, "Ayuda: subir al muro", TutorialHint.Action.Interact, "Sube al muro",
                wall.TransformPoint(new Vector3(b.center.x, 0.6f, b.min.z - 1.2f)), new Vector3(b.size.x + 0.4f, 1.2f, 2.4f));
            hint.rotation = wall.rotation;
            // La ayuda se va cuando el gato ha subido una vez.
            Transform onTop = Group("Sobre el muro", wall);
            onTop.localPosition = new Vector3(b.center.x, top + 0.45f, b.center.z);
            var box = onTop.gameObject.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.size = new Vector3(b.size.x, 0.5f, b.size.z + 0.2f);
            var climbed = onTop.gameObject.AddComponent<FlagTrigger>();
            SetRef(climbed, "player", Object.FindAnyObjectByType<CatMotor>().transform);
            SetString(climbed, "flag", "sendero_muro");
            Gate(root, hint.gameObject, hiddenFrom: "sendero_muro");
        }

        // ---------- C01.04: Pip y el carrete ----------

        /// <summary>
        /// Pip por la tarde: espera bajo el árbol del oeste con su carrete de cinta violeta y, al acabar la bienvenida, un
        /// corto lo trae corriendo por delante del gato: tropieza, el carrete rueda hacia un charco y él se queda recogiendo
        /// sus flores (BuildPipCutscenes). El carrete se recoge como una tabla y se le devuelve (Devolver el carrete): otro
        /// corto, que se avanza con A, con su frase del guion, dónde vive y por qué va a la cabaña; queda «pip_conocido» y
        /// corre delante, por la plaza, hasta la cabaña de Brumo, a sujetar el farol (BuildLanternHook). Si el gato pasa de
        /// largo y entra en la plaza, Pip va a su sitio y el carrete se queda en la orilla. Charlar con él es opcional.
        /// </summary>
        static void BuildPipEvening(Transform plaza, DialogueRunner runner, Transform player)
        {
            ItemDefinition reelItem = Item("Carrete", "carrete", "carrete", "carretes");

            // El modelo de Blender (Art/Personajes/pip, SandboxBuilder.Personajes.cs): el carrete va en su mano derecha
            // («Carrete», del hueso RightHand) y la cinta en la muñeca izquierda («Cinta_Violeta»).
            Transform pip = Group("Pip (tarde)", plaza);
            pip.SetLocalPositionAndRotation(OnGround(PipCrossFrom), Quaternion.Euler(0f, 90f, 0f));
            NpcModel(pip, "Pip");
            GameObject carried = NpcPart(pip, "Carrete");

            // El carrete del suelo: el mismo carrete suelto (Carrete.fbx, origen en su base). Aparece cuando se cae y se
            // recoge como las tablas del puente; el punto de interacción, a la altura del de antes. BuildPipCutscenes lo
            // tumba para que ruede y lo pone al principio de su camino.
            Transform ground = Group("Carrete (suelo)", plaza);
            ReelModel(ground);
            var reelBox = ground.gameObject.AddComponent<BoxCollider>();
            reelBox.isTrigger = true;
            reelBox.center = new Vector3(0f, 0.062f, 0f);
            reelBox.size = new Vector3(0.3f, 0.3f, 0.3f);
            Transform reelPoint = Group("Punto de interacción", ground);
            reelPoint.localPosition = new Vector3(0f, 0.062f, 0f);
            var pickup = ground.gameObject.AddComponent<Pickup>();
            SetString(pickup, "persistentId", Id("carrete"));
            SetRef(pickup, "item", reelItem);
            SetRef(pickup, "point", reelPoint);
            Gate(plaza, ground.gameObject, shownFrom: "pip_carrete_caido", hiddenFrom: Id("carrete"));
            ground.gameObject.SetActive(false);

            // Charlar con él ya no es obligatorio: lo que contaba lo dice el corto de las gracias (BuildPipChats).

            // Devolverle el carrete: solo mientras el gato lo lleva. La esfera es para la línea de visión del Interactor:
            // con ella la encuentra antes que la cápsula de Pip.
            Transform give = Group("Devolver el carrete", pip);
            var sphere = give.gameObject.AddComponent<SphereCollider>();
            sphere.center = new Vector3(0f, 0.5f, 0f);
            sphere.radius = 0.24f;
            Transform givePoint = Group("Punto de interacción", give);
            givePoint.localPosition = new Vector3(0f, 0.5f, 0f);
            var handOver = give.gameObject.AddComponent<RepairSpot>();
            SetString(handOver, "persistentId", Id("carrete_devuelto"));
            SetString(handOver, "verb", "Devolver");
            SetString(handOver, "label", "el carrete");
            SetRef(handOver, "requiredItem", reelItem);
            SetInt(handOver, "requiredAmount", 1);
            SetFloat(handOver, "holdSeconds", 0f);
            SetRef(handOver, "point", givePoint);
            Gate(plaza, give.gameObject, shownFrom: Id("carrete"), hiddenFrom: Id("carrete_devuelto"));
            give.gameObject.SetActive(false);

            var input = player.GetComponent<PlayerInputReader>();

            // Pasar de largo: al entrar en la plaza, Pip deja de buscar y va a su sitio.
            Transform inside = Group("Dentro de la plaza", plaza);
            inside.localPosition = new Vector3(0f, 1f, 1f);
            var insideBox = inside.gameObject.AddComponent<BoxCollider>();
            insideBox.isTrigger = true;
            insideBox.size = new Vector3(24f, 2f, 10f);
            var entered = inside.gameObject.AddComponent<FlagTrigger>();
            SetRef(entered, "player", player);
            SetString(entered, "flag", "plaza_cruzada");

            var walk = pip.gameObject.AddComponent<ScriptedWalk>();
            SetRef(walk, "input", input);
            SetRef(walk, "runner", runner);
            SetRef(walk, "carried", carried);
            SetString(walk, "droppedFlag", "pip_carrete_caido");
            SetString(walk, "returnedKey", Id("carrete_devuelto"));
            Vector3 entry = new Vector3(-1.1f, 0f, -9.6f);
            var legs = new (string[] when, bool waitForControl, Vector3[] points, float speed, float endYaw, int dropAt, string arrivedFlag)[]
            {
                // Donde lo deja el corto «El carrete», ya sin el carrete: después del corto no camina; al cargar, aparece ahí.
                (PipFirstLegWhen, true, new[] { PipGather }, 1.4f, PipGatherYaw, 0, ""),
                // Hacia la plaza, corriendo: con el carrete devuelto es el principio del camino a la cabaña (sigue sin parar al
                // tramo siguiente); si el gato pasa de largo o habla con Brumo, a su sitio entre los estandartes.
                (new[] { "pip_conocido", "plaza_cruzada", "brumo_conocido" }, false, new[] { entry, PipPlazaSpot }, PipToPlazaSpeed, 160f, -1, ""),
                // A la cabaña de Brumo, corriendo por el camino del oeste, para sujetar el farol: lo anuncia en el corto de las
                // gracias (PipGuideFlag) y va delante; o, si el gato llegó antes, cuando habla con Brumo.
                (PipCabinLegWhen, false, new[]
                {
                    new Vector3(-6f, 0f, -0.9f), new Vector3(-9.6f, 0f, 0.6f), new Vector3(-13.5f, 0f, 2.4f), new Vector3(-17.5f, 0f, 3f),
                    new Vector3(-22.5f, 0f, 2.4f), new Vector3(-25f, 0f, 1.3f), CabinCenter + new Vector3(2.2f, 0f, -4.1f), PipCabinSpot,
                }, PipGuideSpeed, 50f, -1, "pip_en_cabana"),
                // A casa, con su padre: lo deja allí el corto del farol (SandboxBuilder.Cabana.cs), así que no vuelve a caminar.
                (new[] { Id("pip_farol") }, false, new[] { OnGround(PipHome) }, 3.4f, PipHomeYaw, -1, "pip_en_casa"),
            };
            Set(walk, "legs", p =>
            {
                p.arraySize = legs.Length;
                for (int i = 0; i < legs.Length; i++)
                {
                    SerializedProperty leg = p.GetArrayElementAtIndex(i);
                    SerializedProperty when = leg.FindPropertyRelative("when");
                    when.arraySize = legs[i].when.Length;
                    for (int k = 0; k < legs[i].when.Length; k++) when.GetArrayElementAtIndex(k).stringValue = legs[i].when[k];
                    leg.FindPropertyRelative("waitForControl").boolValue = legs[i].waitForControl;
                    SerializedProperty points = leg.FindPropertyRelative("points");
                    points.arraySize = legs[i].points.Length;
                    for (int k = 0; k < legs[i].points.Length; k++) points.GetArrayElementAtIndex(k).vector3Value = OnGround(legs[i].points[k]);
                    leg.FindPropertyRelative("speed").floatValue = legs[i].speed;
                    leg.FindPropertyRelative("endYaw").floatValue = legs[i].endYaw;
                    leg.FindPropertyRelative("dropAt").intValue = legs[i].dropAt;
                    leg.FindPropertyRelative("arrivedFlag").stringValue = legs[i].arrivedFlag;
                }
            });
            // Los saltitos eran del conejo de primitivas: ahora camina con su animación (Caminar, o Llevar con el carrete).
            SetFloat(walk, "hop", 0f);
            NpcAnimator animation = AnimateNpc(pip, "Pip", runner);
            if (animation != null)
            {
                SetRef(walk, "animator", animation);
                // Regala la cinta al sujetar el farol (BuildLanternHook): se le quita de la muñeca al acabar esa charla.
                SetString(animation, "givenAwayKey", Id("pip_farol"));
            }
            BuildPipCutscenes(plaza, runner, player);
            Gate(plaza, pip.gameObject, hiddenFrom: "noche");
        }

        /// <summary>Momento único con diálogo (StoryBeat): espera a la cámara y al control, y se registra.</summary>
        static StoryBeat Beat(Transform parent, string name, string id, string setFlag, CameraDirector director, PlayerInputReader input, DialogueRunner runner, DialogueAsset dialogue,
            string speaker = "Pip")
        {
            var beat = Group(name, parent).gameObject.AddComponent<StoryBeat>();
            SetString(beat, "persistentId", id);
            SetRef(beat, "director", director);
            SetRef(beat, "input", input);
            SetString(beat, "setFlag", setFlag);
            SetRef(beat, "runner", runner);
            SetRef(beat, "dialogue", dialogue);
            SetString(beat, "speaker", speaker);
            return beat;
        }

        // ---------- C01.03: Mora y el sello del mojón ----------

        /// <summary>
        /// Tras vencer a la Corteza del claro del mojón, la primera vez que el gato vuelve junto a Mora (tiene que volver:
        /// el puente que espera las tablas está a su lado), le cuenta lo del sello y ella dice su frase del guion. Es un
        /// momento (StoryBeat) que se dispara solo, no una opción de su menú: así no se pierde.
        /// </summary>
        static void AjustarEncuentroDelPuente(BoxCollider zona, Vector3 moraAt)
        {
            // El plano de la conversación entra al alcanzar a Mora o el extremo del puente.
            // Si se dispara desde el borde del bosque, una hoja ocupa el primer término entre los actores.
            zona.transform.localPosition = moraAt + new Vector3(-.90f, 1f, -.15f);
            zona.size = new Vector3(3.4f, 3f, 2.8f);
        }

        static void BuildMoraSeal(Transform entrance, Vector3 moraAt, DialogueRunner runner)
        {
            Transform near = Group("Junto a Mora tras la Corteza", entrance);
            var box = near.gameObject.AddComponent<BoxCollider>();
            box.isTrigger = true;
            AjustarEncuentroDelPuente(box, moraAt);
            var back = near.gameObject.AddComponent<FlagTrigger>();
            SetRef(back, "player", Object.FindAnyObjectByType<CatMotor>().transform);
            SetString(back, "flag", "mora_tras_corteza");
            SetString(back, "requiredFlag", Id("encuentro_corteza"));

            GameObject cat = Object.FindAnyObjectByType<CatMotor>().gameObject;
            StoryBeat seal = Beat(entrance, "Mora: el sello del mojón", Id("mora_sello"), "", Object.FindAnyObjectByType<CameraDirector>(),
                cat.GetComponent<PlayerInputReader>(), runner,
                Dialogue("Mora_Sello", Node("inicio", lines: new[]
                {
                    Line("Tú", "Del mojón roto salió una Corteza. Tenía una marca blanca, como un sello."),
                    Line("", "Esto protegía el camino. Alguien le está dando órdenes equivocadas."),
                })), speaker: "Mora");
            SetString(seal, "playWhen", "mora_tras_corteza");
        }

        // ---------- C02.02: el farol y la cinta ----------

        /// <summary>
        /// Gancho del farol junto a la puerta de la cabaña (C02.01–C02.02): se cuelga cuando Pip ha llegado a sujetarlo
        /// («pip_en_cabana», ScriptedWalk) y entonces Pip regala la cinta violeta. Así la cinta llega antes de la caja de
        /// testigos, que la necesita. El poste está fuera de la interacción para seguir viéndose; el punto, delante del
        /// poste, para que su colisión no tape la línea de visión.
        /// </summary>
        static void BuildLanternHook(Transform hook, GameObject empty, GameObject lit, DialogueRunner runner)
        {
            Transform hang = Group("Colgar el farol", hook);
            Transform point = Group("Punto de interacción", hang);
            point.localPosition = new Vector3(0.05f, 0.6f, -0.2f);
            var spot = hang.gameObject.AddComponent<RepairSpot>();
            SetString(spot, "persistentId", Id("gancho_farol"));
            SetString(spot, "verb", "Colgar");
            SetString(spot, "label", "farol");
            SetRef(spot, "requiredItem", Item("Farol", "farol", "farol", "faroles"));
            SetFloat(spot, "holdSeconds", 0.3f);
            SetRef(spot, "brokenVisual", empty);
            SetRef(spot, "repairedVisual", lit);
            SetRef(spot, "point", point);
            // Hasta que el RepairSpot aplique su estado, el gancho se ve vacío.
            lit.SetActive(false);
            Gate(hook, hang.gameObject, shownFrom: "pip_en_cabana");
            hang.gameObject.SetActive(false);

            // Al colgarlo, el corto «El farol y la cinta» (C02.02, SandboxBuilder.Cabana.cs): Pip lo sujeta y le ata su cinta.
            EditorUtility.SetDirty(spot);
        }
    }
}
