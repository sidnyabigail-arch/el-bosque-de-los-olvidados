using System;
using System.Collections.Generic;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Los puentes tienen huecos reales entre las tablas. La película conserva esas juntas
        // y el desnivel de las gradas usando las caras del modelo que ya dibuja la región.
        public static void PreparaSueloMojable(Scene escena)
        {
            if (Application.isPlaying || !escena.isLoaded) throw new InvalidOperationException("Hace falta el Pantano en edición.");
            var puntos = new List<Vector3>();
            var normales = new List<Vector3>();
            var vetas = new List<Vector2>();
            var indices = new List<int>();
            var porVertice = new Dictionary<(Vector3, Vector3, Vector2), int>();
            foreach (var raiz in escena.GetRootGameObjects())
            {
                if (raiz.name != "Mundo") continue;
                foreach (var filtro in raiz.GetComponentsInChildren<MeshFilter>())
                {
                    if (!filtro.sharedMesh || !filtro.TryGetComponent(out MeshRenderer dibujo) || !dibujo.enabled) continue;
                    var nombre = filtro.name;
                    bool tabla = nombre.StartsWith("Tabla_Ponton_", StringComparison.Ordinal);
                    bool terraza = nombre.StartsWith("Terrasse-", StringComparison.Ordinal);
                    bool piedra = nombre == "Coro_Ruina" || nombre == "Islote_Raices" ||
                        nombre.StartsWith("Estribo_Hendido_", StringComparison.Ordinal);
                    if (!tabla && !terraza && !piedra) continue;
                    using var lectura = MeshUtility.AcquireReadOnlyMeshData(filtro.sharedMesh);
                    var mesh = lectura[0];
                    using var vertices = new NativeArray<Vector3>(mesh.vertexCount, Allocator.Temp);
                    mesh.GetVertices(vertices);
                    var materiales = dibujo.sharedMaterials;
                    var matriz = filtro.transform.localToWorldMatrix;
                    for (int sub = 0; sub < mesh.subMeshCount && sub < materiales.Length; sub++)
                    {
                        if (!materiales[sub]) continue;
                        string material = materiales[sub].name;
                        bool madera = tabla && material.StartsWith("Madera", StringComparison.Ordinal);
                        bool mineral = terraza || (tabla || piedra) && material is
                            ("LosaCoro" or "SillarCoro" or "Piedra azul" or "Piedra con musgo" or "Tierra de isla" or "PiedraCalida");
                        if (!madera && !mineral) continue;
                        var submalla = mesh.GetSubMesh(sub);
                        if (submalla.topology != MeshTopology.Triangles) continue;
                        using var caras = new NativeArray<int>(submalla.indexCount, Allocator.Temp);
                        mesh.GetIndices(caras, sub);
                        for (int t = 0; t < caras.Length; t += 3)
                        {
                            Vector3 a = matriz.MultiplyPoint3x4(vertices[caras[t]]);
                            Vector3 b = matriz.MultiplyPoint3x4(vertices[caras[t+1]]);
                            Vector3 c = matriz.MultiplyPoint3x4(vertices[caras[t+2]]);
                            var n = Vector3.Cross(b - a, c - a).normalized;
                            if (n.y < .55f) continue;
                            // Restituir el orden real de las vetas en las tablas orientadas en abanico.
                            Vector3 eje = filtro.transform.right;
                            var veta = madera ? new Vector2(eje.x, eje.z).normalized : Vector2.zero;
                            Agrega(a,n,veta); Agrega(b,n,veta); Agrega(c,n,veta);
                        }
                    }
                }
            }

            if (indices.Count == 0) throw new InvalidOperationException("El Pantano no tiene caras de suelo para la lluvia.");
            const string ruta = "Assets/_Project/Scripts/Rendering/Resources/SueloMojablePantano.asset";
            Mesh pelicula = AssetDatabase.LoadAssetAtPath<Mesh>(ruta);
            bool nuevo = !pelicula;
            if (nuevo) pelicula = new Mesh { name = "Caras expuestas de las pasarelas y las islas" };
            pelicula.Clear();
            pelicula.indexFormat = puntos.Count > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16;
            pelicula.SetVertices(puntos);
            pelicula.SetNormals(normales);
            pelicula.SetUVs(0, vetas);
            pelicula.SetTriangles(indices, 0, true);
            if (nuevo) AssetDatabase.CreateAsset(pelicula, ruta);
            else EditorUtility.SetDirty(pelicula);
            AssetDatabase.SaveAssetIfDirty(pelicula);

            void Agrega(Vector3 p, Vector3 n, Vector2 veta)
            {
                var clave = (p,n,veta);
                if (!porVertice.TryGetValue(clave, out int indice))
                {
                    indice = puntos.Count; porVertice.Add(clave, indice);
                    puntos.Add(p); normales.Add(n); vetas.Add(veta);
                }
                indices.Add(indice);
            }
        }
    }
}
