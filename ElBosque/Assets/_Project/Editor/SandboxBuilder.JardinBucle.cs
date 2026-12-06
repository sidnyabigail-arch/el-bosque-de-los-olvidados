using System;
using System.Collections.Generic;
using ElBosque.Mission;
using ElBosque.Player;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        /// <summary>Añade el recuerdo a la fuente existente. Se puede aplicar sobre la escena terminada.</summary>
        static void PrepareGardenLoop(Transform world)
        {
            var fountain = world.Find("Fuente");
            if (!fountain)
                throw new InvalidOperationException("Falta la fuente del Jardín en Mundo.");
            const string name = "La luz que repite";
            Remove(fountain, name);
            var root = Group(name, fountain);
            var station = Group("Losa del brocal sur", root);
            station.localPosition = new Vector3(0, .25f, -3.75f);
            var loop = station.gameObject.AddComponent<GardenFountainLoop>();
            SetString(loop, "persistentId", GardenFountainLoop.StationId);
            SetInt(loop, "priority", 4);
            var player = Object.FindAnyObjectByType<PlayerInputReader>();
            SetRef(loop, "player", player);
            SetRef(loop, "view", Camera.main);

            // El color de cada cara y el nervio claro central distinguen los pétalos de las hojas en contraluz.
            const string paintPath = JardinMaterialFolder + "/Pigmentos del bucle.mat";
            var paint = AssetDatabase.LoadAssetAtPath<Material>(paintPath);
            if (!paint)
            {
                paint = new Material(Shader.Find("Universal Render Pipeline/Particles/Unlit"));
                AssetDatabase.CreateAsset(paint, paintPath);
            }
            paint.SetColor("_BaseColor", Color.white);
            paint.SetFloat("_Cull", 0f);
            EditorUtility.SetDirty(paint);
            var bouquet = GardenLoopMesh(BouquetOfEchoes());
            Transform FlowerBed(string label, Vector3 at, float yaw, float scale)
            {
                var t = Group(label, root);
                t.localPosition = at;
                t.localRotation = Quaternion.Euler(0, yaw, 0);
                t.localScale = Vector3.one * scale;
                var skin = t.gameObject.AddComponent<SkinnedMeshRenderer>();
                skin.sharedMesh = bouquet;
                skin.sharedMaterial = paint;
                skin.localBounds = new Bounds(new Vector3(0, .47f, 0), new Vector3(2.08f, 1.55f, 2.08f));
                skin.shadowCastingMode = ShadowCastingMode.Off;
                skin.receiveShadows = false;
                return t;
            }
            var first = FlowerBed("Corolas del arco", new Vector3(-3.30f, .015f, -9.37f), 22, 1f);
            var second = FlowerBed("Corolas del paseo", new Vector3(1.95f, .015f, -6.55f), -17, .85f);
            var third = FlowerBed("Corolas del brocal", new Vector3(1.50f, .015f, -3.82f), 64, .92f);
            SetRefs(loop, "flowers", first.GetComponent<SkinnedMeshRenderer>(), second.GetComponent<SkinnedMeshRenderer>(),
                    third.GetComponent<SkinnedMeshRenderer>());

            Transform Shape(Transform parent, string label, Mesh shape, Vector3 pos)
            {
                var t = Group(label, parent);
                t.localPosition = pos;
                t.gameObject.AddComponent<MeshFilter>().sharedMesh = shape;
                var renderer = t.gameObject.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = paint;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                return t;
            }
            var chalk = Shape(root, "Marca de tiza del gato", GardenLoopMesh(ChalkPaw()), new Vector3(.16f, .044f, -3.70f));
            chalk.localRotation = Quaternion.Euler(0, 13, 0);
            chalk.gameObject.SetActive(false);
            SetRef(loop, "chalk", chalk.gameObject);
            // El vertedero anterior derecho del modelo de la fuente rompe a esta altura sobre la lámina baja.
            var spill = Group("Salpicadura del vertedero", root);
            spill.localPosition = new Vector3(1.04f, .406f, -.934f);
            SetRef(loop, "spill", spill);
            PrepareQuietSpouts(fountain);
            var dropShape = GardenLoopMesh(WaterBead());
            var ring = GardenLoopMesh(WaterRipple());
            var bead = Shape(spill, "Gota del labio", dropShape, Vector3.zero);
            var crown = Shape(spill, "Corona de agua", GardenLoopMesh(WaterCrown()), Vector3.zero);
            var firstRing = Shape(spill, "Onda exterior", ring, Vector3.zero);
            var secondRing = Shape(spill, "Onda interior", ring, Vector3.zero);
            SetRef(loop, "bead", bead);
            SetRef(loop, "crown", crown);
            SetRef(loop, "frontRipple", firstRing);
            SetRef(loop, "backRipple", secondRing);
            var drops = new Transform[3];
            for (int i = 0; i < drops.Length; i++)
                drops[i] = Shape(spill, "Gota lateral " + (i + 1), dropShape, Vector3.zero);
            SetRefs(loop, "drops", drops);
            foreach (Transform t in spill)
                t.gameObject.SetActive(false);
            var sound = spill.gameObject.AddComponent<AudioSource>();
            sound.playOnAwake = false;
            sound.loop = false;
            sound.spatialBlend = 1f;
            sound.rolloffMode = AudioRolloffMode.Linear;
            sound.minDistance = 3f;
            sound.maxDistance = 14f;
            sound.dopplerLevel = 0;
            sound.clip = AssetDatabase.LoadAssetAtPath<AudioClip>(Root + "/Audio/AmbienteJardin/GotaDelBucle.wav");
            if (!sound.clip)
                throw new InvalidOperationException("Falta el sonido de la gota del Jardín.");
            SetRef(loop, "landing", sound);
        }

        /// <summary>El vertedero SE sólo suelta agua durante la prueba. Los tres restantes conservan la geometría del FBX.</summary>
        static void PrepareQuietSpouts(Transform fountain)
        {
            const string name = "Fuente_Chorros_Agua";
            if (jardinPieces == null)
                LoadJardinPieces();
            var original = jardinPieces[name].mesh;
            var spouts = fountain.Find(name);
            using var read = MeshUtility.AcquireReadOnlyMeshData(original);
            var source = read[0];
            using var points = new NativeArray<Vector3>(source.vertexCount, Allocator.Temp);
            using var normals = new NativeArray<Vector3>(source.vertexCount, Allocator.Temp);
            source.GetVertices(points);
            source.GetNormals(normals);
            var triangles = new List<int>();
            // Cinta del vertedero a -42° y sus dos anillos en el estanque (jardin_monumentos.py).
            // La onda alrededor del pedestal es plana y concéntrica. Se conserva también en este cuadrante.
            float Radius(Vector3 p) => new Vector2(p.x, p.z).magnitude;
            bool AroundPedestal(Vector3 a, Vector3 b, Vector3 c)
            {
                bool OnEdge(Vector3 p) => p.y < .41f && Radius(p) >= 1.04f && Radius(p) <= 1.09f;
                return OnEdge(a) && OnEdge(b) && OnEdge(c);
            }
            for (int sub = 0; sub < source.subMeshCount; sub++)
            {
                using var indices = new NativeArray<int>(source.GetSubMesh(sub).indexCount, Allocator.Temp);
                source.GetIndices(indices, sub, true);
                for (int i = 0; i < indices.Length; i += 3)
                {
                    var a = points[indices[i]];
                    var b = points[indices[i + 1]];
                    var c = points[indices[i + 2]];
                    var middle = (a + b + c) / 3;
                    float angle = Mathf.Atan2(middle.z, middle.x) * Mathf.Rad2Deg;
                    if (angle > -66f && angle < -24f && !AroundPedestal(a, b, c))
                        continue;
                    triangles.Add(indices[i]);
                    triangles.Add(indices[i + 1]);
                    triangles.Add(indices[i + 2]);
                }
            }
            var mesh = new Mesh { name = "Tres vertederos de la fuente", indexFormat = original.indexFormat };
            mesh.SetVertices(points);
            mesh.SetNormals(normals);
            mesh.SetTriangles(triangles, 0);
            spouts.GetComponent<MeshFilter>().sharedMesh = GardenLoopMesh(mesh);
            spouts.GetComponent<MeshRenderer>().sharedMaterial =
                JardinSpecialMaterial("Agua de los tres vertederos", "ElBosque/Estanque",
                                      m =>
                                      {
                                          m.SetColor("_RippleColor", new Color(.38f, .55f, .55f));
                                          m.SetColor("_FoamColor", new Color(.65f, .72f, .69f));
                                          m.SetColor("_ShadeColor", new Color(.68f, .63f, .72f));
                                          m.SetFloat("_Fall", 1f);
                                          m.SetFloat("_Speed", .7f);
                                          m.SetFloat("_LightAmount", .46f);
                                      });
        }

        static Mesh GardenLoopMesh(Mesh mesh)
        {
            string path = JardinModelFolder + "/" + mesh.name + ".asset";
            var existing = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (!existing)
            {
                AssetDatabase.CreateAsset(mesh, path);
                return mesh;
            }
            EditorUtility.CopySerialized(mesh, existing);
            Object.DestroyImmediate(mesh);
            EditorUtility.SetDirty(existing);
            return existing;
        }

        sealed class GardenInkMesh
        {
            readonly List<Vector3> vertices = new(), opened = new();
            readonly List<Color32> colors = new();
            readonly List<int> indices = new();

            public int Vertex(Vector3 p, Color32 ink, Vector3? open = null)
            {
                vertices.Add(p);
                opened.Add((open ?? p) - p);
                colors.Add(ink);
                return vertices.Count - 1;
            }
            public void Triangle(int a, int b, int c)
            {
                indices.Add(a);
                indices.Add(b);
                indices.Add(c);
            }
            public void Quad(int a, int b, int c, int d)
            {
                Triangle(a, b, c);
                Triangle(a, c, d);
            }
            public Mesh Finish(string label, bool bloom = false)
            {
                var mesh = new Mesh { name = label };
                mesh.SetVertices(vertices);
                mesh.SetColors(colors);
                mesh.SetTriangles(indices, 0);
                mesh.RecalculateNormals();
                mesh.RecalculateBounds();
                if (bloom)
                    mesh.AddBlendShapeFrame("Corola abierta", 100f, opened.ToArray(), null, null);
                return mesh;
            }
        }

        static Vector3 GardenRadial(float degrees)
        {
            float rad = degrees * Mathf.Deg2Rad;
            return new Vector3(Mathf.Cos(rad), 0, Mathf.Sin(rad));
        }

        static Mesh BouquetOfEchoes()
        {
            var ink = new GardenInkMesh();
            Color32 leafBase = new(62, 89, 75, 255), leafTip = new(139, 167, 122, 255), stem = new(90, 111, 79, 255);
            Color32 throat = new(206, 122, 124, 255), flank = new(196, 170, 217, 255), light = new(250, 230, 219, 255),
                    tip = new(238, 221, 246, 255), gold = new(253, 192, 79, 255);
            void Flower(Vector3 foot, float height, float spread, float yaw)
            {
                var bend = GardenRadial(yaw) * .075f;
                var heart = foot + Vector3.up * height + bend;
                // Tallo de sección triangular y cuatro hojas lanceoladas, con envés y nervadura.
                var bottom = new int[3];
                var top = new int[3];
                for (int i = 0; i < 3; i++)
                {
                    var r = GardenRadial(i * 120) * .027f;
                    bottom[i] = ink.Vertex(foot + r, leafBase);
                    top[i] = ink.Vertex(heart + r * .7f, stem);
                }
                for (int i = 0; i < 3; i++)
                    ink.Quad(bottom[i], bottom[(i + 1) % 3], top[(i + 1) % 3], top[i]);
                for (int i = 0; i < 4; i++)
                {
                    Vector3 d = GardenRadial(yaw + i * 131), side = Vector3.Cross(d, Vector3.up);
                    var root = foot + Vector3.up * (height * (.14f + .12f * i));
                    var mid = root + d * (.19f * spread) + Vector3.up * .058f;
                    int a = ink.Vertex(root, leafBase), b = ink.Vertex(mid + side * .052f, leafBase),
                        c = ink.Vertex(mid + Vector3.up * .027f, leafTip), f = ink.Vertex(mid - side * .052f, leafBase),
                        end = ink.Vertex(root + d * (.39f * spread) + Vector3.up * .13f, leafTip);
                    ink.Quad(a, b, end, c);
                    ink.Quad(a, c, end, f);
                }
                // Dos verticilos de pétalos en copa. La misma malla animada pasa de capullo a lis abierta.
                for (int i = 0; i < 8; i++)
                {
                    bool inner = i >= 5;
                    float factor = (inner ? .69f : 1f) * spread;
                    var d = GardenRadial(yaw + (inner ? (i - 5) * 120 + 25 : i * 72));
                    var side = Vector3.Cross(d, Vector3.up);
                    int V(float along, float across, float lift, Color32 color)
                    {
                        var closed = heart + (d * (.038f + .049f * Mathf.Sin(Mathf.PI * along) + .018f * along) +
                                              side * across * .37f + Vector3.up * (along * .29f + lift * .25f)) *
                                                 factor;
                        var open = heart + (d * (.037f + along * .34f) + side * across +
                                            Vector3.up * (lift + .095f * Mathf.Sin(Mathf.PI * along) + .036f * along)) *
                                               factor;
                        return ink.Vertex(closed, color, open);
                    }
                    int baseV = V(0, 0, 0, throat), l = V(.42f, -.079f, .005f, flank), r = V(.42f, .079f, .005f, flank),
                        mid = V(.49f, 0, .047f, light), lo = V(.77f, -.081f, .028f, tip), ro = V(.77f, .081f, .028f, tip),
                        end = V(1, 0, .015f, tip);
                    ink.Triangle(baseV, l, mid);
                    ink.Triangle(baseV, mid, r);
                    ink.Quad(l, lo, end, mid);
                    ink.Quad(mid, end, ro, r);
                }
                int pollen = ink.Vertex(heart + Vector3.up * .085f, gold);
                var stamens = new int[7];
                for (int i = 0; i < 7; i++)
                    stamens[i] = ink.Vertex(heart + GardenRadial(i * 360f / 7) * .067f + Vector3.up * .022f, throat);
                for (int i = 0; i < 7; i++)
                    ink.Triangle(stamens[i], pollen, stamens[(i + 1) % 7]);
            }
            Flower(new Vector3(-.34f, 0, .09f), .49f, .91f, 31);
            Flower(new Vector3(.26f, 0, .15f), .72f, 1.07f, 118);
            Flower(new Vector3(.07f, 0, -.21f), .40f, .73f, 251);
            return ink.Finish("Corolas del último atardecer", true);
        }

        static Mesh ChalkPaw()
        {
            var ink = new GardenInkMesh();
            Color32 dust = new(110, 82, 99, 255), chalk = new(248, 228, 183, 255), tip = new(255, 247, 215, 255);
            void Contour(float x, float z, float w, float h, float twist, bool pad)
            {
                const int count = 27;
                int lastOuter = 0, lastInner = 0, firstOuter = 0, firstInner = 0;
                for (int i = 0; i < count; i++)
                {
                    float phase = 2 * Mathf.PI * i / count;
                    float radius = 1f + (pad ? .14f * Mathf.Cos(3 * phase + .7f) : .028f * Mathf.Sin(3 * phase));
                    var center = new Vector3(x, 0, z);
                    var polar = new Vector3(w * Mathf.Cos(phase), 0, h * Mathf.Sin(phase));
                    var axis = Quaternion.Euler(0, twist, 0) * polar;
                    var p = center + axis * radius;
                    float line = .013f + .006f * (1f + Mathf.Sin(phase * 3));
                    int outer = ink.Vertex(p + axis.normalized * line, i % 4 == 0 ? chalk : tip);
                    int inner = ink.Vertex(p - axis.normalized * line, i % 3 == 0 ? dust : chalk);
                    if (i == 0)
                    {
                        firstOuter = outer;
                        firstInner = inner;
                    }
                    else
                        ink.Quad(lastOuter, lastInner, inner, outer);
                    lastOuter = outer;
                    lastInner = inner;
                }
                ink.Quad(lastOuter, lastInner, firstInner, firstOuter);
            }
            Contour(0, -.11f, .205f, .141f, -6, true);
            Contour(-.205f, .105f, .072f, .09f, 22, false);
            Contour(-.028f, .195f, .072f, .108f, 8, false);
            Contour(.15f, .15f, .07f, .098f, -19, false);
            return ink.Finish("Huella de tiza en la losa");
        }

        static Mesh WaterBead()
        {
            var ink = new GardenInkMesh();
            Color32 sea = new(67, 155, 168, 255), refract = new(146, 223, 220, 255), white = new(247, 242, 213, 255);
            int top = ink.Vertex(Vector3.up * .65f, white), baseV = ink.Vertex(Vector3.down * .48f, sea);
            var mid = new int[7];
            var shoulder = new int[7];
            for (int i = 0; i < 7; i++)
            {
                var ray = GardenRadial(i * 360f / 7);
                mid[i] = ink.Vertex(ray * .48f + Vector3.down * .09f, i < 3 ? sea : refract);
                shoulder[i] = ink.Vertex(ray * .31f + Vector3.up * .27f, i > 3 ? white : refract);
            }
            for (int i = 0; i < 7; i++)
            {
                int j = (i + 1) % 7;
                ink.Triangle(baseV, mid[j], mid[i]);
                ink.Quad(mid[i], mid[j], shoulder[j], shoulder[i]);
                ink.Triangle(shoulder[i], shoulder[j], top);
            }
            return ink.Finish("Gota refractada del bucle");
        }

        static Mesh WaterCrown()
        {
            var ink = new GardenInkMesh();
            Color32 foot = new(67, 154, 170, 255), edge = new(227, 247, 224, 255);
            const int count = 28;
            var baseV = new int[count];
            var tips = new int[count];
            for (int i = 0; i < count; i++)
            {
                float a = 360f * i / count;
                var dir = GardenRadial(a);
                float cusp = i % 4 == 1 ? .92f + .19f * Mathf.Sin(a * Mathf.Deg2Rad * 2) : .17f + .12f * (i % 2);
                baseV[i] = ink.Vertex(dir * .26f, foot);
                tips[i] = ink.Vertex(dir * (.46f + .20f * cusp) + Vector3.up * cusp, edge);
            }
            for (int i = 0; i < count; i++)
                ink.Quad(baseV[i], baseV[(i + 1) % count], tips[(i + 1) % count], tips[i]);
            return ink.Finish("Corona de tres gotas");
        }

        static Mesh WaterRipple()
        {
            var ink = new GardenInkMesh();
            Color32 blue = new(132, 198, 203, 255), foam = new(240, 234, 209, 255);
            const int count = 32;
            for (int i = 0; i < count; i++)
            {
                if (i == 9 || i == 10 || i == 24)
                    continue;
                var a = GardenRadial(360f * i / count);
                var b = GardenRadial(360f * (i + 1) / count);
                int start = ink.Vertex(a * .90f, blue);
                int edge = ink.Vertex(a, i < 16 ? foam : blue);
                int next = ink.Vertex(b, i < 16 ? foam : blue);
                int inner = ink.Vertex(b * .90f, blue);
                ink.Quad(start, edge, next, inner);
            }
            return ink.Finish("Onda rota en el brocal");
        }
    }
}
