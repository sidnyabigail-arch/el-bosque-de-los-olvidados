using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Regions.Archive
{
    /// <summary>Abre las dos hojas de la fachada horneada. El arco y el resto de la casa
    /// conservan sus vértices, normales y materiales. El hueco tiene la profundidad de un zaguán.</summary>
    public sealed class ArchiveShelterFacade : MonoBehaviour
    {
        Transform left, right;
        readonly List<Mesh> owned = new();
        public bool IsOpen => right && Quaternion.Angle(Quaternion.identity,right.localRotation) > 80f;
        public Vector3 Socket { get; private set; }
        public Vector3 Threshold { get; private set; }

        struct Corner
        {
            public Vector3 p, n;
            public Corner(Vector3 p, Vector3 n) { this.p = p; this.n = n; }
            public static Corner Between(Corner a, Corner b, float t) =>
                new(Vector3.Lerp(a.p, b.p, t), Vector3.Lerp(a.n, b.n, t).normalized);
        }

        sealed class Surface
        {
            public readonly List<Vector3> points = new(), normals = new();
            public readonly List<int>[] groups;
            public Surface(int count)
            {
                groups = new List<int>[count];
                for (int i = 0; i < count; i++) groups[i] = new List<int>();
            }
            public void Add(List<Corner> polygon, int group)
            {
                if (polygon.Count < 3) return;
                int start = points.Count;
                foreach (var v in polygon) { points.Add(v.p); normals.Add(v.n); }
                for (int i = 1; i + 1 < polygon.Count; i++)
                { groups[group].Add(start); groups[group].Add(start + i); groups[group].Add(start + i + 1); }
            }
            public Mesh Build(string name, Vector3 origin)
            {
                var mesh = new Mesh { name = name, indexFormat = IndexFormat.UInt32 };
                for (int i = 0; i < points.Count; i++) points[i] -= origin;
                mesh.SetVertices(points); mesh.SetNormals(normals);
                mesh.subMeshCount = groups.Length;
                for (int i = 0; i < groups.Length; i++) mesh.SetTriangles(groups[i], i, false);
                mesh.RecalculateBounds();
                return mesh;
            }
        }

        // Separa cada triángulo que cruza una jamba en dos polígonos. Ambas mitades
        // comparten la costura y las normales interpoladas de la fachada original.
        static void Split(List<Corner> input, Plane plane, List<Corner> inside, List<Corner> outside)
        {
            if (input.Count == 0) return;
            var a = input[input.Count - 1];
            float da = plane.GetDistanceToPoint(a.p);
            foreach (var b in input)
            {
                float db = plane.GetDistanceToPoint(b.p);
                if ((da >= 0) != (db >= 0))
                {
                    var join = Corner.Between(a, b, da / (da - db));
                    inside.Add(join); outside.Add(join);
                }
                (db >= 0 ? inside : outside).Add(b);
                a = b; da = db;
            }
        }

        public void Prepare()
        {
            var filter = GetComponent<MeshFilter>();
            var model = filter.sharedMesh;
            var materials = GetComponent<MeshRenderer>().sharedMaterials;
            // Esta madera solo existe en las tablas de la puerta: localiza el frente
            // también cuando el importador invierte el eje del modelo.
            int wood = System.Array.FindIndex(materials, m => m && m.name.Contains("MaderaAvellana"));
            var v = model.vertices;
            var n = model.normals;
            var boards = model.GetTriangles(wood);
            Bounds box = new(v[boards[0]], Vector3.zero);
            foreach (int index in boards) box.Encapsulate(v[index]);
            float sign = Mathf.Sign(box.center.z);
            // Hay ocho tablas de igual anchura. Avellana ocupa la tercera y sexta.
            float middle = box.center.x, width = box.size.x + .73f;
            float edge = width * .5f, front = box.center.z;
            Threshold = transform.TransformPoint(middle, .04f, front + sign * .30f);
            Socket = transform.TransformPoint(middle - edge - .09f, .12f, front + sign * .12f);
            var mask = new[] { new Plane(Vector3.right, -(middle-edge)), new Plane(Vector3.left, middle+edge),
                               new Plane(Vector3.down, 1.635f), new Plane(Vector3.forward * sign, .72f-sign*front) };
            var wall = new Surface(materials.Length);
            var a = new Surface(materials.Length); var b = new Surface(materials.Length);
            var hingePlane = new Plane(Vector3.right, -middle);
            var poly = new List<Corner>(8); var cut = new List<Corner>(8); var rest = new List<Corner>(8);
            for (int group = 0; group < model.subMeshCount; group++)
            {
                var tri = model.GetTriangles(group);
                for (int j = 0; j < tri.Length; j += 3)
                {
                    poly.Clear();
                    for (int k = 0; k < 3; k++) poly.Add(new Corner(v[tri[j+k]], n[tri[j+k]]));
                    foreach (var plane in mask)
                    {
                        cut.Clear(); rest.Clear(); Split(poly, plane, cut, rest);
                        wall.Add(rest, group);
                        (poly, cut) = (cut, poly);
                        if (poly.Count == 0) break;
                    }
                    if (poly.Count == 0) continue;
                    // Solo la carpintería y los herrajes exteriores giran. Las hiladas de detrás
                    // se retiran del pequeño vano para que permita entrar de verdad.
                    float depth = 0;
                    foreach (var p in poly) depth += sign * (p.p.z - front);
                    if (depth / poly.Count < -.045f) continue;
                    cut.Clear(); rest.Clear(); Split(poly, hingePlane, cut, rest);
                    a.Add(rest, group); b.Add(cut, group);
                }
            }
            Mesh Make(Surface surface, string name, Vector3 origin)
            { var mesh = surface.Build(name, origin); owned.Add(mesh); return mesh; }
            filter.sharedMesh = Make(wall, "Refugio con vano", Vector3.zero);
            GetComponent<MeshCollider>().sharedMesh = filter.sharedMesh;
            Transform Leaf(Surface surface, float x)
            {
                var hinge = new Vector3(x, 0, front);
                var leaf = new GameObject("Hoja del refugio").transform;
                leaf.SetParent(transform, false); leaf.localPosition = hinge;
                leaf.gameObject.AddComponent<MeshFilter>().sharedMesh = Make(surface, "Tablas y herrajes", hinge);
                leaf.gameObject.AddComponent<MeshRenderer>().sharedMaterials = materials;
                var collider = leaf.gameObject.AddComponent<MeshCollider>();
                collider.sharedMesh = leaf.GetComponent<MeshFilter>().sharedMesh;
                return leaf;
            }
            left = Leaf(a, middle-edge); right = Leaf(b, middle+edge);
            inward = -sign;
            // Fondo y piso encajados tras el umbral, con la madera oscura de la misma casa.
            void Lining(string name, Vector3 center, Vector3 size)
            {
                var block = GameObject.CreatePrimitive(PrimitiveType.Cube);
                block.name = name; block.transform.SetParent(transform, false);
                block.transform.localPosition = center; block.transform.localScale = size;
                block.GetComponent<Renderer>().sharedMaterial = materials[4];
            }
            Lining("Tabique del zaguán", new Vector3(middle,.81f,front - sign*.70f),new Vector3(width,1.64f,.055f));
            Lining("Piso del zaguán", new Vector3(middle,-.018f,front - sign*.33f),new Vector3(width,.04f,.80f));
            ArchiveShelterFurnishings.Build(transform, middle, width, front, sign, materials);
        }
        float inward;
        public void Pose(float travel)
        {
            float angle = Mathf.SmoothStep(0, 85f, travel) * inward;
            left.localRotation = Quaternion.Euler(0, -angle, 0);
            right.localRotation = Quaternion.Euler(0, angle, 0);
        }
        void OnDestroy() { foreach (var mesh in owned) if (mesh) Destroy(mesh); }
    }
}
