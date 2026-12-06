using System;
using System.Collections.Generic;
using ElBosque.Core;
using ElBosque.Lighting;
using ElBosque.Player;
using Unity.Collections;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string CartaLuz = "Assets/_Project/Shaders/Luz/CartaNubes.png";
        static LuzRegional.Perfil Cielo(float sombra, float umbral, float suavidad, float velocidad, float r, float g, float b)
            => new LuzRegional.Perfil(sombra, umbral, suavidad, velocidad, new Color(r, g, b));

        static LuzRegional.Perfil PerfilLuz(string region) => region switch
        {
            "Valdara" => Cielo(.50f, .55f, .08f, .38f, .45f, .59f, .67f),
            "JardinUltimo" => Cielo(.21f, .56f, .21f, .20f, 1.05f, .97f, 1.03f),
            "AldeaSumergida" => Cielo(.12f, .48f, .30f, .13f, .90f, 1.05f, 1.07f),
            "PantanoOlvido" => Cielo(.12f, .36f, .32f, .22f, .94f, 1.02f, .98f),
            "Subbosque" => Cielo(.15f, .47f, .25f, .12f, .93f, 1.01f, 1.06f),
            "CumbresEco" => Cielo(.22f, .64f, .16f, .73f, .39f, .57f, .84f),
            "CorazonBlanco" => Cielo(.06f, .67f, .25f, .10f, 1.03f, .98f, 1.07f),
            _ => throw new ArgumentException("Región sin perfil de luz: " + region)
        };

        [MenuItem("El Bosque/Luz viva/Aplicar sol y sombras en la región abierta")]
        public static void ApplyLuz()
        {
            Scene s = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || s.isDirty || s.path != $"Assets/_Project/Scenes/{s.name}.unity")
                throw new InvalidOperationException("Se necesita una escena regional guardada y fuera de Play.");
            if (MontaLuz(s, s.name) && !EditorSceneManager.SaveScene(s))
                throw new InvalidOperationException("No se pudo guardar " + s.path);
        }

        static partial void ConfiguraLucesLocales(Scene escena, string region, Transform grupo, TimeOfDay dia);

        public static void ApplyValdaraLuz() => ApplyLuz();

        /// <summary>Añade exclusivamente la raíz de iluminación. Los perfiles por fase se pueden afinar en el Inspector.</summary>
        public static bool MontaLuz(Scene escena, string region)
        {
            var vespertino = PerfilLuz(region);
            if (!escena.IsValid() || !escena.isLoaded) throw new InvalidOperationException("La región no está cargada.");
            GameObject[] raices = escena.GetRootGameObjects();
            GameObject grupo = null;
            foreach (var raiz in raices)
            {
                if (raiz.name != "Sol y sombras") continue;
                if (!raiz.TryGetComponent(out LuzRegional _)) throw new InvalidOperationException("La raíz Sol y sombras ya está ocupada.");
                grupo = raiz;
                break;
            }
            Texture2D carta = AssetDatabase.LoadAssetAtPath<Texture2D>(CartaLuz);
            if (!carta) throw new InvalidOperationException("Falta la carta de nubes " + CartaLuz);
            if (!grupo) grupo = new GameObject("Sol y sombras");
            if (grupo.scene != escena) SceneManager.MoveGameObjectToScene(grupo, escena);
            if (!grupo.TryGetComponent(out LuzRegional luz)) luz = grupo.AddComponent<LuzRegional>();
            TimeOfDay dia = null;
            CatMotor gato = null;
            var ventanas = new List<Light>();
            var fuentes = new List<Renderer>();
            var anteriores = new Dictionary<string, Queue<Light>>();
            foreach (Transform hijo in grupo.transform)
            {
                if (!hijo.name.StartsWith("Ventana · ", StringComparison.Ordinal) || !hijo.TryGetComponent(out Light fuente)) continue;
                if (!anteriores.TryGetValue(hijo.name, out var cola)) anteriores.Add(hijo.name, cola = new Queue<Light>());
                cola.Enqueue(fuente);
            }
            if (region == "Valdara")
            {
                foreach (GameObject raiz in raices)
                {
                    if (raiz == grupo) continue;
                    if (!dia) dia = raiz.GetComponentInChildren<TimeOfDay>(true);
                    if (!gato) gato = raiz.GetComponentInChildren<CatMotor>(true);
                    foreach (var fachada in raiz.GetComponentsInChildren<MeshRenderer>(true))
                        VentanasDeFachada(grupo.transform, fachada, ventanas, fuentes, anteriores);
                }
            }
            foreach (var cola in anteriores.Values)
                foreach (var sobrante in cola) sobrante.enabled = false;
            var nocturno = Cielo(.07f, .62f, .17f, .15f, .57f, .71f, .78f);
            var matutino = Cielo(.34f, .57f, .12f, .27f, .48f, .62f, .73f);
            var capas = new Volume[dia ? 3 : 1];
            string[] nombres = { "Tarde", "Noche", "Amanecer" };
            for (int i = 0; i < capas.Length; i++)
            {
                var hijo = grupo.transform.Find(nombres[i]);
                if (!hijo)
                {
                    hijo = new GameObject(nombres[i]).transform;
                    hijo.SetParent(grupo.transform, false);
                }
                if (!hijo.TryGetComponent(out Volume volumen)) volumen = hijo.gameObject.AddComponent<Volume>();
                VolumeProfile perfil = PerfilDeVolumenRegional(region, (TimeOfDay.Phase)i, nombres[i]);
                volumen.sharedProfile = perfil;
                if (i == 0) vespertino.volumen = perfil;
                else if (i == 1) nocturno.volumen = perfil;
                else matutino.volumen = perfil;
                volumen.isGlobal = true;
                volumen.priority = 10f + i;
                volumen.weight = 0;
                volumen.enabled = false;
                capas[i] = volumen;
            }
            Light fijo = null;
            if (!dia)
                foreach (GameObject raiz in raices)
                    foreach (Light candidato in raiz.GetComponentsInChildren<Light>(true))
                        if (candidato.type == LightType.Directional && candidato.isActiveAndEnabled &&
                            (!fijo || candidato.intensity > fijo.intensity)) fijo = candidato;
            if (region == "CumbresEco" && fijo && escena == SceneManager.GetActiveScene()) CuSolAlpino(fijo);
            // Conserva el azimut de cada pintura. Solo el Jardín necesita bajar el sol al horizonte.
            (Color filtro, float sombra, float elevacion, float intensidad, bool sombraDura) = region switch
            {
                "PantanoOlvido" => (new Color(.93f, 1f, .96f), .28f, -1f, .72f, false),
                "CumbresEco" => (Color.white, 1f, -1f, 1f, true),
                "Subbosque" => (new Color(.94f, .98f, 1f), .67f, -1f, .76f, false),
                "CorazonBlanco" => (new Color(1.17f, 1.08f, 1f), .47f, -1f, 1f, false),
                "AldeaSumergida" => (new Color(.83f, 1f, 1.05f), .58f, -1f, .93f, false),
                "JardinUltimo" => (new Color(1f, .985f, .95f), .87f, 15f, 1.06f, false),
                _ => (Color.white, 1f, -1f, 1f, false)
            };
            luz.Configurar(carta, dia, gato ? gato.transform : null, vespertino,
                nocturno, matutino, ventanas.ToArray(), fuentes.ToArray(), capas, fijo, filtro, sombra, dia ? 40f : 96f,
                elevacion, intensidad, sombraDura);
            ConfiguraLucesLocales(escena, region, grupo.transform, dia);
            ConfiguraSuperficiesDePaso(escena, region);
            EditorUtility.SetDirty(luz);
            EditorSceneManager.MarkSceneDirty(escena);
            return true;
        }

        struct Paño
        {
            public Vector3 centro, normal;
            public float area;
        }

        static void VentanasDeFachada(Transform grupo, MeshRenderer fachada, List<Light> luces, List<Renderer> fuentes, Dictionary<string, Queue<Light>> anteriores)
        {
            Material[] materiales = fachada.sharedMaterials;
            int sub = Array.FindIndex(materiales, m => m && m.name == "Ventana");
            if (sub < 0 || !fachada.TryGetComponent(out MeshFilter filtro) || !filtro.sharedMesh) return;
            Mesh malla = filtro.sharedMesh;
            if (sub >= malla.subMeshCount || malla.GetTopology(sub) != MeshTopology.Triangles) return;
            using var datos = MeshUtility.AcquireReadOnlyMeshData(malla);
            var mesh = datos[0];
            using var vertices = new NativeArray<Vector3>(mesh.vertexCount, Allocator.Temp);
            using var indices = new NativeArray<int>(mesh.GetSubMesh(sub).indexCount, Allocator.Temp);
            mesh.GetVertices(vertices);
            mesh.GetIndices(indices, sub, true);
            var paños = new List<Paño>();
            Transform tr = fachada.transform;
            for (int i = 0; i + 2 < indices.Length; i += 3)
            {
                Vector3 a = tr.TransformPoint(vertices[indices[i]]), b = tr.TransformPoint(vertices[indices[i + 1]]);
                Vector3 c = tr.TransformPoint(vertices[indices[i + 2]]);
                Vector3 cruz = Vector3.Cross(b - a, c - a);
                float area = cruz.magnitude;
                if (area < .0001f) continue;
                Vector3 normal = cruz / area;
                if (Mathf.Abs(normal.y) > .5f) continue;
                Vector3 centro = (a + b + c) / 3;
                if (Vector3.Dot(normal, centro - fachada.bounds.center) < 0) normal = -normal;
                int indice = paños.FindIndex(p => Vector3.Dot(p.normal.normalized, normal) > .8f &&
                    (p.centro / p.area - centro).sqrMagnitude < 2.25f);
                Paño paño = indice < 0 ? default : paños[indice];
                paño.centro += centro * area; paño.normal += normal * area; paño.area += area;
                if (indice < 0) paños.Add(paño); else paños[indice] = paño;
            }
            foreach (Paño paño in paños)
            {
                if (paño.area < .06f) continue;
                Vector3 fuera = paño.normal.normalized;
                string nombre = "Ventana · " + fachada.name;
                Light fuente;
                if (anteriores.TryGetValue(nombre, out var cola) && cola.Count > 0) fuente = cola.Dequeue();
                else
                {
                    var go = new GameObject(nombre);
                    go.transform.SetParent(grupo, false);
                    fuente = go.AddComponent<Light>();
                }
                fuente.transform.SetPositionAndRotation(paño.centro / paño.area + fuera * .13f,
                    Quaternion.LookRotation((fuera * .85f + Vector3.down).normalized));
                fuente.type = LightType.Spot;
                fuente.spotAngle = 97f;
                fuente.innerSpotAngle = 57f;
                fuente.range = 5.4f;
                fuente.color = new Color(1f, .70f, .39f);
                fuente.intensity = 2.4f;
                fuente.shadows = LightShadows.None;
                fuente.enabled = false;
                luces.Add(fuente); fuentes.Add(fachada);
            }
        }
    }
}
