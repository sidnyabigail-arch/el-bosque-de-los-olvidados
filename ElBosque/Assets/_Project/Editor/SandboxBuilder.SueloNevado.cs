using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Las coberturas se hornean sobre las mallas visibles. Los prismas usados para poder caminar
        // por las escaleras pasan por encima de los peldaños y no reproducirían dónde se posa la nieve.
        [MenuItem("El Bosque/Luz viva/Clima/Hornear suelo de nieve de Cumbres")]
        static void HornearMantoAbierto()
        {
            var escena = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || !escena.path.EndsWith("/CumbresEco.unity"))
                throw new InvalidOperationException("Abre CumbresEco fuera de Play.");
            HorneaSueloNevado(escena);
        }

        static void HorneaSueloNevado(Scene escena)
        {
            var vertices = new List<Vector3>();
            var indicePorSitio = new Dictionary<Vector3, int>();
            var indices = new List<int>();
            int Indice(Vector3 p)
            {
                if (indicePorSitio.TryGetValue(p, out int k)) return k;
                k = vertices.Count;
                vertices.Add(p);
                indicePorSitio.Add(p,k);
                return k;
            }
            foreach (var raiz in escena.GetRootGameObjects())
            {
                if (raiz.name != "Mundo") continue;
                foreach (var filtro in raiz.GetComponentsInChildren<MeshFilter>())
                {
                    if (!ElBosque.Weather.ClimaRegional.RecibeManto(filtro.name) || !filtro.sharedMesh ||
                        !filtro.TryGetComponent<MeshRenderer>(out var cara) || !cara.enabled) continue;
                    using var datos = MeshUtility.AcquireReadOnlyMeshData(filtro.sharedMesh);
                    var malla = datos[0];
                    using var puntos = new NativeArray<Vector3>(malla.vertexCount, Allocator.Temp);
                    malla.GetVertices(puntos);
                    var matriz = filtro.transform.localToWorldMatrix;
                    var mundo = puntos.ToArray();
                    for (int i = 0; i < mundo.Length; i++) mundo[i] = matriz.MultiplyPoint3x4(mundo[i]);
                    for (int s = 0; s < malla.subMeshCount; s++)
                    {
                        var parte = malla.GetSubMesh(s);
                        if (parte.topology != MeshTopology.Triangles) continue;
                        using var tris = new NativeArray<int>(parte.indexCount, Allocator.Temp);
                        malla.GetIndices(tris,s);
                        for (int t = 0; t < tris.Length; t += 3)
                        {
                            var a = mundo[tris[t]]; var b = mundo[tris[t+1]]; var c = mundo[tris[t+2]];
                            Vector3 n = Vector3.Cross(b-a,c-a);
                            if (n.y <= .35f * n.magnitude) continue;
                            indices.Add(Indice(a)); indices.Add(Indice(b)); indices.Add(Indice(c));
                        }
                    }
                }
            }
            if (indices.Count == 0) throw new InvalidOperationException("Cumbres todavía no tiene superficies para el manto.");
            EscribeCasquetes(vertices, indices);
            HorneaDesgasteDeSenda();
        }

        // R guarda la banda recorrida del plano, G la cota de la senda. Los peñascos que
        // sobresalen dentro de esa banda conservan un casquete sin comprimir.
        static void HorneaDesgasteDeSenda()
        {
            const int n = 512;
            var datos = new Color32[n * n];
            var rect = ElBosque.Weather.ClimaRegional.RectanguloCarta(true);
            foreach (var ruta in CumbresLeerPlano().rutas)
            for (int i = 1; i < ruta.puntos.Length; i++)
            {
                Vector3 a = ruta.puntos[i - 1].mundo, b = ruta.puntos[i].mundo;
                var v = new Vector2(b.x-a.x,b.z-a.z);
                float radio = ruta.ancho * .57f + .22f;
                int xmin = Mathf.Max(0,Mathf.FloorToInt((Mathf.Min(a.x,b.x)-radio-rect.x)*rect.z*n));
                int xmax = Mathf.Min(n-1,Mathf.CeilToInt((Mathf.Max(a.x,b.x)+radio-rect.x)*rect.z*n));
                int zmin = Mathf.Max(0,Mathf.FloorToInt((Mathf.Min(a.z,b.z)-radio-rect.y)*rect.w*n));
                int zmax = Mathf.Min(n-1,Mathf.CeilToInt((Mathf.Max(a.z,b.z)+radio-rect.y)*rect.w*n));
                for (int z=zmin; z<=zmax; z++)
                for (int x=xmin; x<=xmax; x++)
                {
                    var p = new Vector2(rect.x+(x+.5f)/(n*rect.z)-a.x,rect.y+(z+.5f)/(n*rect.w)-a.z);
                    float t = Mathf.Clamp01(Vector2.Dot(p,v)/Mathf.Max(.0001f,v.sqrMagnitude));
                    float peso = 1f-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.18f,1f,(p-t*v).magnitude/radio));
                    int k = z*n+x;
                    byte grado = (byte)Mathf.RoundToInt(255f*peso);
                    if (grado <= datos[k].r) continue;
                    byte altura = (byte)Mathf.RoundToInt(Mathf.Clamp01((Mathf.Lerp(a.y,b.y,t)+8f)/32f)*255f);
                    datos[k] = new Color32(grado,altura,0,255);
                }
            }
            var mapa = new Texture2D(n,n,TextureFormat.RGBA32,false,true);
            mapa.SetPixels32(datos); mapa.Apply();
            string destino = Root+"/Scripts/Weather/Resources/Clima/TramosDeCumbres.bytes";
            File.WriteAllBytes(destino,mapa.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(mapa);
            AssetDatabase.ImportAsset(destino);
        }

        static void EscribeCasquetes(List<Vector3> vertices, List<int> caras)
        {
            int cuenta = vertices.Count;
            var normales = new List<Vector3>(new Vector3[cuenta]);
            var salientes = new List<Vector2>(new Vector2[cuenta]);
            var pigmentos = new List<Color32>(cuenta);
            var aristas = new Dictionary<(int, int), (int a, int b, int usos)>();
            void Arista(int a, int b)
            {
                var clave = a < b ? (a, b) : (b, a);
                aristas[clave] = aristas.TryGetValue(clave, out var v) ? (v.a, v.b, v.usos + 1) : (a, b, 1);
            }
            for (int i = 0; i < caras.Count; i += 3)
            {
                int a = caras[i], b = caras[i+1], c = caras[i+2];
                Vector3 n = Vector3.Cross(vertices[b] - vertices[a], vertices[c] - vertices[a]);
                normales[a] += n; normales[b] += n; normales[c] += n;
                Arista(a, b); Arista(b, c); Arista(c, a);
            }
            var contorno = new List<(int a, int b)>();
            foreach (var e in aristas.Values)
            {
                if (e.usos != 1) continue;
                contorno.Add((e.a, e.b));
                Vector3 d = vertices[e.b] - vertices[e.a];
                Vector2 exterior = new Vector2(-d.z, d.x).normalized;
                salientes[e.a] += exterior; salientes[e.b] += exterior;
            }
            for (int i = 0; i < cuenta; i++)
            {
                Vector3 n = normales[i].normalized, p = vertices[i];
                normales[i] = n; salientes[i] = salientes[i].normalized;
                float viento = (.5f + .5f*Mathf.Sin(.81f*p.x+.46f*p.z+.84f*Mathf.Sin(1.23f*p.z)))*.56f
                    + (.5f+.5f*Mathf.Sin(1.63f*p.z-.71f*p.x+1.9f))*.30f + (.5f+.5f*Mathf.Sin(3.08f*p.x+1.85f*p.z))*.14f;
                float pendiente = Mathf.SmoothStep(0,1,Mathf.InverseLerp(.35f,.90f,n.y));
                byte capacidad = (byte)Mathf.RoundToInt(255f*(.38f+.62f*viento)*pendiente);
                pigmentos.Add(new Color32(capacidad,255,0,0));
            }
            // Tres anillos cierran el borde: hombro convexo, costado abombado y pie pegado a la piedra.
            var anterior = new Dictionary<int,int>();
            foreach (var e in contorno) { anterior[e.a] = e.a; anterior[e.b] = e.b; }
            void Anillo(byte alto, byte vuelo, byte lateral)
            {
                var actual = new Dictionary<int,int>(anterior.Count);
                foreach (var par in anterior)
                {
                    int i = par.Key;
                    actual[i] = vertices.Count; vertices.Add(vertices[i]);
                    normales.Add(normales[i]); salientes.Add(salientes[i]);
                    pigmentos.Add(new Color32(pigmentos[i].r,alto,vuelo,lateral));
                }
                foreach (var e in contorno)
                {
                    int a = anterior[e.a], b = anterior[e.b], k = actual[e.a], l = actual[e.b];
                    caras.Add(a); caras.Add(k); caras.Add(b); caras.Add(b); caras.Add(k); caras.Add(l);
                }
                anterior = actual;
            }
            Anillo(217,165,100); Anillo(94,245,236); Anillo(0,28,255);
            string ruta = Root + "/Scripts/Weather/Resources/Clima/SuperficiesCumbres.bytes";
            using (var salida = File.Create(ruta))
            using (var zip = new GZipStream(salida, System.IO.Compression.CompressionLevel.Optimal))
            using (var w = new BinaryWriter(zip))
            {
                w.Write(0x3245494E); w.Write(vertices.Count); w.Write(caras.Count);
                foreach (var p in vertices) { w.Write(p.x); w.Write(p.y); w.Write(p.z); }
                foreach (var n in normales) { w.Write(n.x); w.Write(n.y); w.Write(n.z); }
                foreach (var d in salientes) { w.Write(d.x); w.Write(d.y); }
                foreach (var c in pigmentos) { w.Write(c.r); w.Write(c.g); w.Write(c.b); w.Write(c.a); }
                foreach (int i in caras) w.Write(i);
            }
            AssetDatabase.ImportAsset(ruta);
        }
    }
}
