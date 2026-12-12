using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Jardín/Aplicar expedición en la escena abierta")]
        public static void ApplyExpedicionJardin()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.name == "Valdara")
            {
                ApplyLecturaValdara();
                return;
            }
            if (scene.name == "Inicio")
                ConfigureGardenTitle(Object.FindAnyObjectByType<GameStartView>());
            else if (scene.name == GardenPassage.Garden)
                PrepareGardenExpedition(GameObject.Find("Mundo").transform);
            else
                throw new System.InvalidOperationException("Abre Inicio, Valdara o Jardín Último antes de aplicar la expedición.");
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static GameDatabase GardenDatabase() => AssetDatabase.LoadAssetAtPath<GameDatabase>(DataFolder + "/GameDatabase.asset");

        static void ConfigureGardenTitle(GameStartView title) => SetRef(title, "database", GardenDatabase());

        static void PrepareGardenExpedition(Transform world)
        {
            PrepareGardenLoop(world);
            PrepareGardenSupports(world);
            PrepareGardenFawnInvestigation(world);
            PrepareGardenPassage(world, true);
            var systems = GameObject.Find("Sistemas");
            var saves = systems.GetComponent<SaveSystem>();
            if (!saves) saves = systems.AddComponent<SaveSystem>();
            var cat = Object.FindAnyObjectByType<CatMotor>();
            SetRef(saves, "database", GardenDatabase());
            SetRef(saves, "player", cat);
            SetRef(saves, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(saves, "director", Object.FindAnyObjectByType<CameraDirector>());
            SetString(saves, "fileName", "valdara_guardado.json");
            SetString(saves, "legacyScene", "Valdara");
            SetString(saves, "campaignFlag", GardenPassage.Started);
            SetString(saves, "standaloneFile", "jardin_guardado.json");
            SetString(saves, "layout", "jardin-fuente-v1");
            if (!systems.GetComponent<RouteProgress>()) systems.AddComponent<RouteProgress>();
            PrepareGardenGreenhouse(world);
            PrepareGardenGuardian(world);
        }

        static void PrepareGardenPassage(Transform world, bool inGarden)
        {
            var parent = inGarden ? world : world.Find("Aldea/Biblioteca de Lira/Sala de lectura");
            var name = inGarden ? "Poste de regreso a Valdara" : "Plano de la expedición al Jardín";
            Remove(parent, name);
            var marker = Group(name, parent);
            marker.localPosition = inGarden ? new Vector3(-.55f, 0, -15.2f) : new Vector3(1.50f, .70f, -3.70f);
            var wood = Mat("Nogal de los testigos", new Color(.36f, .18f, .104f));
            var size = inGarden ? new Vector3(.69f, .36f, .04f) : new Vector3(.69f, .42f, .026f);
            var center = inGarden ? new Vector3(0, .68f, 0) : new Vector3(0, .12f, 0);
            var tilt = inGarden ? Quaternion.Euler(6, 180, 0) : Quaternion.Euler(58, 170, 0);
            if (inGarden)
                Part(PrimitiveType.Cube, "Pie de nogal", marker, new Vector3(0, .34f, 0), new Vector3(.075f, .68f, .065f), wood);
            Part(PrimitiveType.Cube, inGarden ? "Tablilla" : "Tapas de la carta", marker, center, size, wood, tilt);
            var material = TestimonyPage(inGarden ? "CaminoBiblioteca" : "CaminoJardin");
            var pageSize = new Vector3(size.x * .95f, size.y * .94f, 1);
            var offset = Vector3.back * (size.z * .5f + .002f);
            Part(PrimitiveType.Quad, "Itinerario ilustrado", marker, center + tilt * offset, pageSize, material, tilt);
            if (inGarden)
            {
                var reverse = tilt * Quaternion.Euler(0, 180, 0);
                Part(PrimitiveType.Quad, "Itinerario hacia el arco", marker, center + reverse * offset, pageSize, material, reverse);
            }
            if (!inGarden)
            {
                // El plano de la sala es pieza de lectura (tapas + itinerario), sin acción: el viaje sale por el arco del claro.
                BuildGardenArch(world);
                return;
            }
            var handle = Group("Punto de lectura", marker);
            handle.localPosition = new Vector3(0, .56f, -.08f);
            var arrival = Group("Llegada del otro camino", marker);
            arrival.localPosition = new Vector3(-1.05f, .04f, .70f);
            var passage = marker.gameObject.AddComponent<GardenPassage>();
            SetString(passage, "persistentId", GardenPassage.Sign);
            Set(passage, "returnToLibrary", v => v.boolValue = true);
            SetInt(passage, "priority", 4);
            SetRef(passage, "arrival", arrival);
            SetRef(passage, "point", handle);
            SetRef(passage, "cat", Object.FindAnyObjectByType<CatMotor>());
            SetRef(passage, "director", Object.FindAnyObjectByType<CameraDirector>());
            SetRef(passage, "saves", Object.FindAnyObjectByType<SaveSystem>());
        }

        // ---------- Arco del Jardín (claro del árbol de Lira) ----------

        const string ArcoDelJardin = "Arco del Jardín";
        // Borde sureste del corro de losas, en el camino natural del puente B al claro: no tapa la puerta (salida-jardin.md §1).
        static readonly Vector3 ArcoDelJardinSitio = new Vector3(-43.8f, 0f, 33.4f);

        [MenuItem("El Bosque/Valdara/Montar arco del Jardín")]
        public static void ApplyArcoDelJardin()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición.");
            // Rehace también el plano de la sala, ya sin acción: así el id del viaje solo queda en el arco.
            PrepareGardenPassage(scene.GetRootGameObjects().Single(o => o.name == "Mundo").transform, false);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        // La malla del kit no es legible: en vez de recortarla, el hueco de «Raíz blanca» usa un material que no dibuja nada.
        static void OpenArch(GameObject piece)
        {
            var renderer = piece.GetComponent<MeshRenderer>();
            var materials = renderer.sharedMaterials;
            for (int i = 0; i < materials.Length; i++)
                if (materials[i] && materials[i].name.Contains("blanca")) materials[i] = InvisibleMaterial();
            renderer.sharedMaterials = materials;
        }

        static Material InvisibleMaterial()
        {
            string path = $"{MaterialFolder}/Sello retirado del arco.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!material)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                AssetDatabase.CreateAsset(material, path);
            }
            // Recorte con alfa 0: no queda ni color ni sombra.
            material.SetFloat("_AlphaClip", 1f);
            material.SetFloat("_Cutoff", .5f);
            material.EnableKeyword("_ALPHATEST_ON");
            material.SetColor("_BaseColor", new Color(0, 0, 0, 0));
            material.renderQueue = (int)UnityEngine.Rendering.RenderQueue.AlphaTest;
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>
        /// Arco de raíces (<c>Arco_Raices</c> a escala 0,5: 3,3 × 2,4 m) bajo el árbol de Lira. Lleva el viaje al Jardín (mismo id y
        /// mismos flags que el antiguo plano), una luz dorada tenue que se enciende con «nara_rutas_leidas» y la llegada y la vuelta
        /// bajo él, mirando a la puerta de la biblioteca. Idempotente: borra y rehace «Arco del Jardín».
        /// </summary>
        static void BuildGardenArch(Transform world)
        {
            // El poste de la vista previa ocupaba el claro de la campaña junto al arco.
            var previewSign = world.gameObject.scene.GetRootGameObjects()
                .FirstOrDefault(root => root.name == SandboxSign && root.GetComponent<SandboxPassage>());
            if (previewSign) Undo.DestroyObjectImmediate(previewSign);
            var village = world.Find("Aldea");
            Remove(village, ArcoDelJardin);
            var library = village.Find("Biblioteca de Lira");
            var doorMarker = library ? library.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Umbral de entrada") : null;
            Vector3 door = doorMarker ? village.InverseTransformPoint(doorMarker.position) : LibraryCenter;
            Vector3 foot = OnGround(ArcoDelJardinSitio);
            Vector3 toDoor = door - foot;
            toDoor.y = 0;
            var arch = Group(ArcoDelJardin, village);
            arch.SetLocalPositionAndRotation(foot, Quaternion.LookRotation(toDoor));
            // La pieza del kit es el «Acceso sellado»: sus raíces blancas cierran el hueco. Aquí el arco está abierto.
            OpenArch(Kit("Arco_Raices", arch, Vector3.zero, 0f, .5f));

            var glow = new GameObject("Luz dorada").AddComponent<Light>();
            glow.transform.SetParent(arch, false);
            glow.transform.localPosition = new Vector3(0, 1.25f, .3f);
            glow.type = LightType.Point;
            glow.color = new Color(1f, .78f, .36f);
            glow.range = 4.6f;
            glow.intensity = .85f;
            glow.shadows = LightShadows.None;

            var veil = Part(PrimitiveType.Quad, "Velo de luz", arch, new Vector3(0, 1.1f, 0), new Vector3(2.1f, 2.0f, 1f), JardinGlowMaterial());
            Object.DestroyImmediate(veil.GetComponent<Collider>());
            var veilRenderer = veil.GetComponent<MeshRenderer>();
            veilRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            veilRenderer.receiveShadows = false;

            var transit = arch.gameObject.AddComponent<GardenTransit>();
            SetRef(transit, "glow", glow);
            SetRef(transit, "veil", veilRenderer);

            var handle = Group("Punto de paso", arch);
            handle.localPosition = new Vector3(0, .55f, 0);
            var arrival = Group("Llegada bajo el arco", arch);
            arrival.localPosition = new Vector3(0, .04f, 0);   // mira a la puerta: el arco está orientado hacia ella
            var passage = arch.gameObject.AddComponent<GardenPassage>();
            SetString(passage, "persistentId", GardenPassage.Map);
            Set(passage, "returnToLibrary", v => v.boolValue = false);
            SetInt(passage, "priority", 4);
            SetRef(passage, "arrival", arrival);
            SetRef(passage, "point", handle);
            SetRef(passage, "cat", Object.FindAnyObjectByType<CatMotor>());
            SetRef(passage, "director", Object.FindAnyObjectByType<CameraDirector>());
            SetRef(passage, "saves", Object.FindAnyObjectByType<SaveSystem>());
        }
    }
}
