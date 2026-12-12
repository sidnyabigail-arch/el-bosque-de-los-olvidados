using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Interaction;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Letreros de orientación de Valdara (2026-12-09). Sustituyen a las losas guía del suelo («libro» y «rueda» con su
    /// flecha, retiradas en SenalesDeLaOrilla). Repiten el poste de roble de los hitos del Sendero (anillos de cal, brazo
    /// y tabla pintada), pero la tabla lleva el nombre del destino: «Molino» y «Biblioteca». Van donde el lector perdió
    /// el hilo (Art/Valdara/jugabilidad/ritmo/orientacion/visibilidad-en-los-puentes.txt): en el desvío, en la entrada de
    /// cada puente y en las salidas de la plaza. Los que dependen de la pasarela viven dentro de la variante «Pasarela»
    /// y desaparecen con el aspa «Paso cerrado»: el aviso de que está cerrada ya lo da el mundo.
    /// Idempotente: «Aplicar letreros» borra y rehace «Letreros de orientación».
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string LetrerosGrupo = "Letreros de orientación";

        // La cámara de Valdara es fija (ortográfica, rumbo 45°). Todas las tablas dan la cara a ella, y la flecha pintada
        // se calcula sobre ese plano: «arriba» en la tabla es «alejándose de la cámara».
        static readonly Vector3 LetreroMira = new Vector3(.7071f, 0, .7071f);   // adónde mira la cámara
        static readonly Vector3 LetreroDerecha = new Vector3(.7071f, 0, -.7071f);

        struct Letrero
        {
            public string Nombre, Destino, Variante;   // Variante: vacío = siempre; «pasarela» = solo con la pasarela abierta
            public Vector3 Pie, Hacia;                 // Hacia: dirección horizontal del camino que indica la flecha
            public float Altura;
        }

        // Rumbo de la flecha en pasos de 45° (0 = derecha, 90 = arriba) para el archivo tabla-<destino>-aXXX.png.
        static int RumboDeLaFlecha(Vector3 hacia)
        {
            float derecha = Vector3.Dot(hacia, LetreroDerecha), arriba = Vector3.Dot(hacia, LetreroMira);
            int grados = Mathf.RoundToInt(Mathf.Atan2(arriba, derecha) * Mathf.Rad2Deg / 45f) * 45;
            return (grados % 360 + 360) % 360;
        }

        // Revisión del orquestador (2026-12-09): sin la «Biblioteca» suelta del puente B (repetía la del desvío, a 4 m); la de la
        // plaza se aparta de la señal vieja del mobiliario («Senal») y la de la pasarela sale de la sombra de la copa.
        static readonly Letrero[] Letreros =
        {
            // Plaza: salida noroeste (hacia el desvío) y salida noreste (camino del puente de piedra, el acceso permanente).
            new Letrero { Nombre="Plaza · Biblioteca", Destino="Biblioteca", Pie=new Vector3(-10.4f,0,10.0f), Hacia=new Vector3(-.75f,0,.66f) },
            new Letrero { Nombre="Plaza · Molino",     Destino="Molino",     Pie=new Vector3(6.4f,0,7.4f),    Hacia=new Vector3(.8f,0,.6f) },
            // Desvío: un solo poste con las dos tablas, en la cuña entre los dos ramales.
            new Letrero { Nombre="Desvío",   Destino="Biblioteca", Pie=new Vector3(-19.8f,0,29.3f), Hacia=new Vector3(-1f,0,0) },
            new Letrero { Nombre="Desvío",   Destino="Molino",     Pie=new Vector3(-19.8f,0,29.3f), Hacia=new Vector3(-.1f,0,1f), Altura=.46f, Variante="pasarela" },
            // Entrada de la pasarela: la boca sur queda al oeste del poste.
            new Letrero { Nombre="Pasarela", Destino="Molino",     Pie=new Vector3(-14.1f,0,35.6f), Hacia=new Vector3(-.55f,0,.83f), Variante="pasarela" },
        };

        [MenuItem("El Bosque/Valdara/Aplicar letreros de orientación")]
        public static void ApplyLetrerosDeOrientacion()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var world = scene.GetRootGameObjects().Single(o => o.name == "Mundo").transform;
            SenalesDeLaOrilla(world);        // retira las losas guía y deja solo el aspa «Paso cerrado»
            MontarLetreros(world);
            MontarPlacaDelCanal(world);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        // C02.06 y C03.01: una placa de mantenimiento dice adónde va el agua. Es prueba, no flecha: se examina y se lee.
        const string PlacaDelCanal = "Placa del canal";
        const string TextoDelCanal = "El agua del molino se reparte entre los soportes de Valdara. Este canal lleva al sector del este";
        static readonly Vector3 PlacaDelCanalSitio = new Vector3(-14.2f, 0f, 45.9f);

        static void MontarPlacaDelCanal(Transform world)
        {
            var caminos = world.Find("Caminos");
            Remove(caminos, PlacaDelCanal);
            var area = Group(PlacaDelCanal, caminos);
            area.SetPositionAndRotation(OnGround(PlacaDelCanalSitio), Quaternion.Euler(0f, 45f, 0f));   // la cara mira a la cámara
            GameObject plate = PiedraConPlaca(area);
            Transform actor = Group("Punto del gato", area);
            actor.localPosition = new Vector3(0f, 0f, -.65f);
            var inspection = area.gameObject.AddComponent<InspectionPoint>();
            SetString(inspection, "persistentId", "valdara.molino.placa_canal");
            SetString(inspection, "label", "placa de mantenimiento");
            SetString(inspection, "title", "Placa de mantenimiento");
            SetString(inspection, "body", "«" + TextoDelCanal + "»");
            SetRef(inspection, "director", UnityEngine.Object.FindAnyObjectByType<CameraDirector>());
            SetRef(inspection, "actorPoint", actor);
            SetRef(inspection, "subject", plate.transform);
            SetRef(inspection, "point", plate.transform);
            SetFloat(inspection, "lean", .15f);
        }

        // Más grande que la piedra testigo de los soportes (en ISO aquella apenas se distinguía) y con el texto grabado en la cara.
        static GameObject PiedraConPlaca(Transform parent)
        {
            Quaternion tilt = Quaternion.Euler(40f, 0f, 0f);
            Vector3 center = new Vector3(0f, .19f, 0f);
            Primitive(PrimitiveType.Cube, "Piedra", parent, center, new Vector3(.56f, .46f, .12f), Mat("Piedra", new Color(.55f, .55f, .58f)), tilt);
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>($"{Root}/Art/Letreros/placa-canal.png");
            if (!tex) throw new InvalidOperationException("Falta la placa del canal: python3 -I Art/Letreros/generar_tablas.py");
            string path = $"{MaterialFolder}/Placa del canal.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat)
            {
                mat = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.SetTexture("_BaseMap", tex);
            mat.SetColor("_BaseColor", new Color(.82f, .8f, .76f, 1f));
            EditorUtility.SetDirty(mat);
            GameObject face = Part(PrimitiveType.Quad, "Placa", parent, center + tilt * new Vector3(0f, .005f, -.064f), new Vector3(.46f, .33f, 1f), mat);
            face.transform.localRotation = tilt;
            return face;
        }

        static void MontarLetreros(Transform world)
        {
            var caminos = world.Find("Caminos");
            var abierta = world.Find("Arraigo/Pasarela (variantes)").Find("Pasarela");
            Remove(caminos, LetrerosGrupo);
            Remove(abierta, LetrerosGrupo);
            var siempre = Group(LetrerosGrupo, caminos);
            var conPasarela = Group(LetrerosGrupo, abierta);
            var madera = Mat("MaderaCalida", new Color(.55f, .36f, .22f));
            var cal = Mat("Cal de los hitos del sendero", new Color(.91f, .84f, .66f));
            Transform poste = null;
            Vector3 anterior = Vector3.one * 1e9f;
            foreach (var l in Letreros)
            {
                var padre = l.Variante == "pasarela" ? conPasarela : siempre;
                // Las tablas que comparten poste (mismo pie y mismo grupo) se apilan en él. Si la segunda vive en otro grupo
                // (solo con la pasarela abierta), lleva su propio remate de poste encima del que siempre está.
                bool nuevo = poste == null || (l.Pie - anterior).sqrMagnitude > .01f || poste.parent != padre;
                if (nuevo)
                {
                    bool encima = l.Altura > 0f;   // segunda tabla de un poste que ya existe
                    poste = Group("Letrero · " + l.Nombre, padre);
                    poste.SetPositionAndRotation(OnGround(l.Pie), Quaternion.LookRotation(LetreroMira));
                    float alto = 1.44f + l.Altura, base_ = encima ? 1.30f : 0f;
                    Part(PrimitiveType.Cube, "Poste de roble", poste, new Vector3(0, (alto + base_) * .5f, 0), new Vector3(.12f, alto - base_, .12f), madera);
                    if (!encima)
                        foreach (float altura in new[] { .63f, .72f })
                            Part(PrimitiveType.Cube, "Anillo de cal", poste, new Vector3(0, altura, 0), new Vector3(.126f, .033f, .126f), cal);
                    Part(PrimitiveType.Cube, "Remate", poste, new Vector3(0, alto + .03f, 0), new Vector3(.15f, .05f, .15f), madera);
                }
                anterior = l.Pie;
                var tabla = Group("Tabla · " + l.Destino, poste);
                tabla.localPosition = new Vector3(0, 1.10f + l.Altura, -.075f);
                Part(PrimitiveType.Cube, "Tabla de roble", tabla, Vector3.zero, new Vector3(1.12f, .42f, .07f), madera);
                // La cara pintada va sobre la tabla, mirando a quien llega.
                Part(PrimitiveType.Quad, "Texto pintado", tabla, new Vector3(0, 0, -.037f), new Vector3(1.075f, .40f, 1f),
                     LetreroMaterial(l.Destino, RumboDeLaFlecha(l.Hacia)));
            }
        }

        static Material LetreroMaterial(string destino, int rumbo)
        {
            string asset = $"tabla-{destino.ToLowerInvariant()}-a{rumbo:000}";
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>($"{Root}/Art/Letreros/{asset}.png");
            if (!tex) throw new InvalidOperationException("Falta la tabla " + asset + ": python3 -I Art/Letreros/generar_tablas.py");
            string path = $"{MaterialFolder}/Letrero {asset}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat)
            {
                mat = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.SetTexture("_BaseMap", tex);
            // Un punto más oscura que el original: la tinta de cal no debe brillar de noche.
            mat.SetColor("_BaseColor", new Color(.82f, .8f, .78f, 1f));
            EditorUtility.SetDirty(mat);
            return mat;
        }
    }
}
