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
            var handle = Group("Punto de lectura", marker);
            handle.localPosition = inGarden ? new Vector3(0, .56f, -.08f) : new Vector3(0, .04f, .26f);
            var arrival = Group("Llegada del otro camino", marker);
            arrival.localPosition = inGarden ? new Vector3(-1.05f, .04f, .70f) : new Vector3(-.35f, -.66f, 1.25f);
            arrival.localRotation = Quaternion.Euler(0, inGarden ? 0 : -12, 0);
            var passage = marker.gameObject.AddComponent<GardenPassage>();
            SetString(passage, "persistentId", inGarden ? GardenPassage.Sign : GardenPassage.Map);
            Set(passage, "returnToLibrary", v => v.boolValue = inGarden);
            SetInt(passage, "priority", 4);
            SetRef(passage, "arrival", arrival);
            SetRef(passage, "point", handle);
            SetRef(passage, "cat", Object.FindAnyObjectByType<CatMotor>());
            SetRef(passage, "director", Object.FindAnyObjectByType<CameraDirector>());
        }
    }
}
