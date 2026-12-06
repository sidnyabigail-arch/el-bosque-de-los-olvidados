using System;
using System.Collections.Generic;
using ElBosque.Core;
using ElBosque.Lighting;
using Unity.Collections;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering;
using ElBosque.Rendering;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Luz viva/Aplicar luz de noche de Valdara")]
        public static void ApplyValdaraNoche()
        {
            var escena = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || escena.isDirty || escena.path != ValdaraPath)
                throw new InvalidOperationException("Abre Valdara guardada y fuera de Play.");
            var grupo = GameObject.Find("Sol y sombras");
            var dia = UnityEngine.Object.FindAnyObjectByType<TimeOfDay>();
            if (!grupo || !dia) throw new InvalidOperationException("Falta la luz regional o el ciclo de Valdara.");
            ConfiguraLucesLocales(escena, "Valdara", grupo.transform, dia);
            foreach (Volume v in grupo.GetComponentsInChildren<Volume>(true))
            {
                if (!v.sharedProfile || !v.sharedProfile.TryGet(out FocusBlur foco)) continue;
                foco.isoNearRadius.Override(RadioCercanoValdara);
                EditorUtility.SetDirty(foco);
                AssetDatabase.SaveAssetIfDirty(foco);
            }
            EditorUtility.SetDirty(grupo.GetComponent<LuzRegional>());
            EditorSceneManager.MarkSceneDirty(escena);
            if (!EditorSceneManager.SaveScene(escena)) throw new InvalidOperationException("No se pudo guardar Valdara.");
        }

        const float RadioCercanoValdara = .24f;

        static partial void ConfiguraLucesLocales(Scene escena, string region, Transform grupo, TimeOfDay dia)
        {
            var todas = new List<Light>();
            var mallas = new List<MeshRenderer>();
            foreach (var raiz in escena.GetRootGameObjects())
            {
                todas.AddRange(raiz.GetComponentsInChildren<Light>(true));
                mallas.AddRange(raiz.GetComponentsInChildren<MeshRenderer>(true));
            }
            if (!dia) { AjustarEmisoresRegionales(region, grupo, todas, mallas); return; }

            // Los dos focos son fijos y entran en el mismo cupo de 32 luces que las casas y los faroles.
            var acentos = new List<LuzRegional.Acento>();
            void FocoDeNoche(string nombre, Vector3 origen, Vector3 destino, Color color, float potencia, float alcance, float cono)
            {
                Light l = FuentePuntual(grupo, nombre, origen);
                l.type = LightType.Spot;
                l.transform.rotation = Quaternion.LookRotation(destino - origen);
                l.spotAngle = cono;
                l.innerSpotAngle = cono * .6f;
                l.color = color;
                l.range = alcance;
                l.intensity = potencia;
                l.enabled = false;
                if (!todas.Contains(l)) todas.Add(l);
                acentos.Add(new LuzRegional.Acento { luz = l, color = color, intensidad = potencia, alcance = alcance });
            }
            FocoDeNoche("Luz de luna en el claro", new Vector3(10f,11f,-49f), new Vector3(3f,0f,-48f),
                new Color(.6f,.76f,1f), 55f, 25f, 102f);
            FocoDeNoche("Ventana sobre el canal", WheelCenter + new Vector3(-1.4f,3.6f,.2f),
                WheelCenter + new Vector3(.1f,.6f,-1.9f), new Color(1f,.72f,.42f), 10f, 8f, 106f);
            grupo.GetComponent<LuzRegional>().ConfigurarAcentos(acentos.ToArray());
            var faroles = new List<Light>(dia.Faroles);
            var vidrio = new List<Renderer>();
            var indices = new List<int>();
            foreach (var emisor in mallas)
            {
                // Estos modelos físicos traen los fanales integrados. Otros objetos de misión
                // (cortezas, lotes, piezas del molino) también emplean Luz miel como señal.
                if (!(emisor.name is "Farol" or "Puente_Piedra" or "Puente_Biblioteca" or "Casita_A" or
                    "Molino_Fachada" or "Mesa_Mapas" or "Arco_Entrada" or "Biblioteca_Arbol_Tronco" or "Casa_Comunal")) continue;
                int sub = Array.FindIndex(emisor.sharedMaterials, m => m && m.name == "Luz miel");
                if (sub < 0) continue;
                vidrio.Add(emisor); indices.Add(sub);
                int numero = 0;
                foreach (Vector3 posicion in CentrosDeMechas(emisor, sub))
                {
                    Light luz = null;
                    float cerca = .8f * .8f;
                    foreach (var candidata in todas)
                    {
                        if (candidata.type != LightType.Point) continue;
                        float d = (candidata.transform.position - posicion).sqrMagnitude;
                        if (d < cerca) { cerca = d; luz = candidata; }
                    }
                    if (!luz)
                    {
                        luz = FuentePuntual(emisor.transform, "Mecha de " + emisor.name + " " + (++numero), posicion);
                        luz.enabled = false;
                        todas.Add(luz);
                    }
                    if (!faroles.Contains(luz)) faroles.Add(luz);
                }
            }
            var adicionales = faroles.GetRange(dia.Faroles.Count, faroles.Count - dia.Faroles.Count);
            var ajenas = new List<Light>();
            foreach (var fuente in todas)
            {
                if (fuente.type == LightType.Directional || faroles.Contains(fuente)) continue;
                if (fuente.transform.parent != grupo || !fuente.name.StartsWith("Ventana · ", StringComparison.Ordinal))
                {
                    ajenas.Add(fuente);
                    continue;
                }
            }
            grupo.GetComponent<LuzRegional>().ConfigurarVidrios(vidrio.ToArray(), indices.ToArray(), ajenas.ToArray(), adicionales.ToArray());
        }

        // La extensión del cristal sale de sus vértices importados, en metros. Las lámparas de
        // caja tienen seis caras y un radio menor de 30 cm; los discos grandes son ventanas.
        static List<Vector3> CentrosDeMechas(MeshRenderer emisor, int sub)
        {
            var centros = new List<Vector3>();
            if (!emisor.TryGetComponent(out MeshFilter filtro) || !filtro.sharedMesh) return centros;
            using var datos = MeshUtility.AcquireReadOnlyMeshData(filtro.sharedMesh);
            var m = datos[0];
            if (sub >= m.subMeshCount) return centros;
            using var vertices = new NativeArray<Vector3>(m.vertexCount, Allocator.Temp);
            using var indices = new NativeArray<int>(m.GetSubMesh(sub).indexCount, Allocator.Temp);
            m.GetVertices(vertices); m.GetIndices(indices, sub, true);
            // Las costuras de normales separan vértices de la misma caja en el FBX.
            // Unir triángulos por vértice cuantizado evita partir un disco ancho en varias mechas.
            var vecino = new Dictionary<Vector3Int, int>();
            var padres = new int[indices.Length / 3];
            int Raiz(int t) { while (padres[t] != t) { padres[t] = padres[padres[t]]; t = padres[t]; } return t; }
            for (int t = 0; t < padres.Length; t++)
            {
                padres[t] = t;
                for (int lado = 0; lado < 3; lado++)
                {
                    var clave = Vector3Int.RoundToInt(vertices[indices[t * 3 + lado]] * 10000f);
                    if (vecino.TryGetValue(clave, out int otro)) padres[Raiz(t)] = Raiz(otro);
                    else vecino[clave] = t;
                }
            }
            var islas = new Dictionary<int, Bounds>();
            for (int i = 0; i < indices.Length; i++)
            {
                var p = emisor.transform.TransformPoint(vertices[indices[i]]);
                int id = Raiz(i / 3);
                if (!islas.TryGetValue(id, out Bounds b)) b = new Bounds(p, Vector3.zero);
                b.Encapsulate(p); islas[id] = b;
            }
            foreach (Bounds b in islas.Values)
                if (b.size.y > .048f && b.size.y < .65f && b.size.x < .58f && b.size.z < .58f)
                    centros.Add(b.center);
            return centros;
        }

        static Light FuentePuntual(Transform padre, string nombre, Vector3 posicion)
        {
            Transform soporte = padre.Find(nombre);
            if (!soporte)
            {
                soporte = new GameObject(nombre).transform;
                soporte.SetParent(padre, false);
            }
            soporte.position = posicion;
            if (!soporte.TryGetComponent(out Light l)) l = soporte.gameObject.AddComponent<Light>();
            l.type = LightType.Point;
            l.shadows = LightShadows.None;
            return l;
        }

        static void AjustarEmisoresRegionales(string region, Transform grupo, List<Light> luces, List<MeshRenderer> mallas)
        {
            var acentos = new List<LuzRegional.Acento>();
            void Fijar(Light l, float intensidad, float alcance, Color color) => acentos.Add(new LuzRegional.Acento
                { luz = l, intensidad = intensidad, alcance = alcance, color = color });
            foreach (Light l in luces)
            {
                if (l.type != LightType.Point) continue;
                string n = l.name;
                switch (region)
                {
                    case "JardinUltimo" when n == "Luz" || n.Contains("puerta") || n.Contains("escalinata"):
                        Fijar(l, 3.4f, 5.8f, new Color(1f,.72f,.42f)); break;
                    case "JardinUltimo" when n.Contains("cristal"):
                        Fijar(l, 3.3f, 5.6f, new Color(1f,.74f,.54f)); break;
                    case "AldeaSumergida" when n.StartsWith("Farol", StringComparison.Ordinal):
                        Fijar(l, 3.2f, 5.0f, new Color(1f,.66f,.37f)); break;
                    case "PantanoOlvido" when n == "Luz de farol":
                        Fijar(l, 5.8f, 4.7f, new Color(1f,.59f,.27f)); break;
                    case "CumbresEco" when n.Contains("mecha") || n.Contains("sendero de entrada"):
                        Fijar(l, 3.2f, 4.2f, new Color(1f,.68f,.37f)); break;
                    case "Subbosque" when n == "Mecha":
                        bool vela = l.transform.parent.name.Contains("Candela");
                        Fijar(l, vela ? 2.6f : 4.5f, vela ? 2.5f : 3.8f, new Color(1f,.71f,.43f)); break;
                    case "CorazonBlanco" when n.StartsWith("Cristal", StringComparison.Ordinal):
                        Fijar(l, 2.2f, 4.5f, new Color(.97f,.91f,1f)); break;
                    case "CorazonBlanco" when n.StartsWith("Farol", StringComparison.Ordinal):
                        Fijar(l, Mathf.Clamp(l.intensity,2.6f,3.4f), Mathf.Clamp(l.range,3.8f,4.5f), new Color(1f,.76f,.55f)); break;
                }
            }
            if (region == "Subbosque")
            {
                // Cinco colonias muy separadas: 26 puntuales del nivel, 31 con las setas.
                var colonias = new List<Vector3>();
                foreach (var seta in mallas)
                {
                    if (!seta.name.StartsWith("SetaBioluminiscente", StringComparison.Ordinal)) continue;
                    Vector3 p = seta.bounds.center;
                    if (colonias.Exists(c => (c - p).sqrMagnitude < 5f * 5f)) continue;
                    colonias.Add(p);
                    var l = FuentePuntual(grupo, "Luz de las setas " + colonias.Count, p + Vector3.up * .13f);
                    l.enabled = false;
                    Fijar(l, 1.4f, 2.35f, new Color(.46f,.85f,.82f));
                    if (colonias.Count == 5) break;
                }
            }
            grupo.GetComponent<LuzRegional>().ConfigurarAcentos(acentos.ToArray());
        }
    }
}
