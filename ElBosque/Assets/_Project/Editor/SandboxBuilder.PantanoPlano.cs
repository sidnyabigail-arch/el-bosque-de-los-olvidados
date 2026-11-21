using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using ElBosque.Cameras;
using ElBosque.Interaction;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [Serializable] class PFoot { public int x, y; public float h; public Vector3 World => PantanoLocalPx(x, y, h); }
        [Serializable] class PAnchor : PFoot { public string id; public float giro; }
        [Serializable] class PRuta { public string id; public float ancho; public PFoot[] puntos; }
        [Serializable] class PIsla { public string id; public float cota; public PFoot[] contorno; }
        [Serializable] class PPlano
        {
            public PRuta[] rutas;
            public PIsla[] islas;
            public PFoot[] faroles, cipreses, nenufares, juncos, rocas, rodillas;
            public PAnchor[] sitios, bajios;
        }

        public static Vector3 PantanoPx(float x, float y, float h = 0f) =>
            PantanoLocalPx(x, y, h) * PantanoMetersPerUnit;

        static Vector3 PantanoLocalPx(float x, float y, float h = 0f)
        {
            Vector3 camera = PantanoCameraLocal;
            float d = (camera.y - h) * 4461f / (y + 877f);
            return new Vector3(camera.x + (x - 768f) * d / 4461f, h, camera.z + d);
        }

        const string PantanoSurfaceFolder = PantanoModelFolder + "/Relieve";
        const float PWaterHeight = -.34f;
        static void BuildPantanoMeasured(Transform world)
        {
            string source = Path.Combine(Application.dataPath, "../../Art/PantanoOlvido/referencia/trazado.json");
            PPlano plan = JsonUtility.FromJson<PPlano>(File.ReadAllText(source));
            if (plan.rutas.Length == 0 || plan.islas.Length == 0) throw new InvalidDataException(source);
            if (!AssetDatabase.IsValidFolder(PantanoSurfaceFolder)) AssetDatabase.CreateFolder(PantanoModelFolder, "Relieve");
            // SCovered, SRailRun y SInside forman el mismo contrato geométrico de las dos regiones.
            sWalks.Clear();
            sAreas.Clear();
            try
            {
                MakePantanoWater(world);
                MakePantanoMist(world);
                foreach (PRuta ruta in plan.rutas) PAddWalk(ruta.id, ruta.ancho, ruta.puntos.Select(pt => pt.World).ToArray());
                foreach (PIsla isla in plan.islas) PAddArea(isla.id, isla.cota, isla.contorno.Select(pt => pt.World).ToArray());

                Transform deck = Group("Pisable", world);
                Transform rails = Group("Barandas (colisión)", world);
                foreach (var island in sAreas) PBuildIsland(island, deck, rails);
                foreach (var walk in sWalks) PBuildWalk(walk, deck, rails);
                PPoblar(world, plan);
            }
            finally
            {
                sAreas.Clear();
                sWalks.Clear();
            }
        }

        static void MakePantanoWater(Transform world)
        {
            var water = Primitive(PrimitiveType.Plane, "Agua principal", world, Vector3.up * PWaterHeight,
                new Vector3(32, 1, 32), PantanoWaterMaterial());
            Object.DestroyImmediate(water.GetComponent<Collider>());
            water.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var mud = Primitive(PrimitiveType.Plane, "Limo sumergido", world, Vector3.down * 1.7f,
                new Vector3(32, 1, 32), PMat("FangoPantano"));
            Object.DestroyImmediate(mud.GetComponent<Collider>());
        }

        static void MakePantanoMist(Transform world)
        {
            string path = Root + "/Shaders/BrumaPantano.shader";
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            Material mist = PantanoSpecial("Bruma a ras del agua", "ElBosque/Pantano/BrumaBaja");
            mist.SetColor("_FogColor", new Color(.17f,.25f,.25f));
            var vapor = AssetDatabase.LoadAssetAtPath<Texture3D>(PantanoTextureFolder + "/Vapor.png");
            if (!vapor) throw new InvalidDataException("Falta el volumen de vapor del Pantano");
            mist.SetTexture("_Vapor", vapor);
            mist.SetColor("_MistLight", new Color(.55f,.64f,.64f));
            mist.SetFloat("_Crosswind", .84f);
            mist.SetFloat("_Drift", .18f);
            mist.SetFloat("_Density", .27f);
            // Volumen de integración. Su caja no es visible ni forma parte del suelo.
            var fog = Primitive(PrimitiveType.Cube, "Bruma entre las raíces", world,
                new Vector3(0, .02f, 3), new Vector3(63, .98f, 67), mist);
            Object.DestroyImmediate(fog.GetComponent<Collider>());
            var renderer = fog.GetComponent<Renderer>();
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = false;
        }

        static void PAddWalk(string name, float width, Vector3[] points)
        {
            var path = new SumergidaWalk { Name = name, Width = width, Points = points, Kind = "madera" };
            // Distancias acumuladas conservan la separación de las tablas al cruzar un punto de control.
            float remainder = 0f;
            for (int i = 1; i < points.Length; i++)
            {
                Vector3 a = points[i - 1], b = points[i];
                float length = Vector3.Distance(a, b);
                if (length < .001f) continue;
                for (; remainder < length; remainder += .163f)
                    path.Samples.Add(Vector3.Lerp(a, b, remainder / length));
                remainder -= length;
            }
            if ((path.Samples[path.Samples.Count - 1] - points.Last()).magnitude < .045f)
                path.Samples.RemoveAt(path.Samples.Count - 1);
            path.Samples.Add(points.Last());
            sWalks.Add(path);
        }

        static void PAddArea(string id, float height, Vector3[] corners)
        {
            float area = 0;
            for (int i = 0; i < corners.Length; i++)
            {
                var a = corners[i]; var b = corners[(i + 1) % corners.Length];
                area += a.x*b.z - b.x*a.z;
            }
            if (area > 0) Array.Reverse(corners);
            sAreas.Add(new SumergidaArea { Name = id, Height = height, Corners = corners, Kind = "piedra" });
        }

        // Mantener GUID estables al regenerar: también funcionan después de cerrar el editor.
        static GameObject PMesh(Transform parent, string id, Mesh mesh, Material material, bool solid)
        {
            string file = PantanoSurfaceFolder + "/" + id + ".asset";
            mesh.name = id;
            Mesh saved = AssetDatabase.LoadAssetAtPath<Mesh>(file);
            if (saved == null) { saved = mesh; AssetDatabase.CreateAsset(saved, file); }
            else { EditorUtility.CopySerialized(mesh, saved); EditorUtility.SetDirty(saved); Object.DestroyImmediate(mesh); }
            var go = new GameObject(id);
            go.transform.SetParent(parent, false);
            if (material)
            {
                go.AddComponent<MeshFilter>().sharedMesh = saved;
                go.AddComponent<MeshRenderer>().sharedMaterial = material;
            }
            if (solid) go.AddComponent<MeshCollider>().sharedMesh = saved;
            return go;
        }

        static void PRail(Transform parent, List<Vector3> edge, List<Vector3> normals, object source)
        {
            var run = new List<Vector3>();
            for (int i = 0; i < edge.Count; i++)
            {
                Vector3 p = edge[i];
                if (!SCovered(p + normals[i] * .10f, p.y, source)) run.Add(p);
                else { SRailRun(parent, run); run.Clear(); }
            }
            SRailRun(parent, run);
        }

        static void PRailStraight(Transform parent, Vector3 a, Vector3 b, Vector3 outward, object source)
        {
            int steps = Mathf.Max(2, Mathf.CeilToInt(Vector3.Distance(a, b) / .085f));
            var points = new List<Vector3>(); var normals = new List<Vector3>();
            for (int k = 0; k <= steps; k++) { points.Add(Vector3.Lerp(a, b, k / (float)steps)); normals.Add(outward); }
            PRail(parent, points, normals, source);
        }

        static void PBuildIsland(SumergidaArea island, Transform deck, Transform rails)
        {
            var rock = new MeshBuilder(); var moss = new MeshBuilder(); var top = new MeshBuilder();
            var c = island.Corners;
            Vector3 center = c.Aggregate(Vector3.zero, (a, b) => a + b) / c.Length;
            bool reachable = island.Name == "coro" || island.Name == "laboratorio";
            // La base del tocón está ya esculpida con roca, musgo y raíz en el kit de ribera.
            if (!reachable && island.Name == "tocon" && pantanoPieces.ContainsKey("Islote_Raices")) return;
            for (int i = 0; i < c.Length; i++)
            {
                Vector3 a = c[i], b = c[(i + 1) % c.Length];
                Vector3 tangent = (b - a).normalized, outward = new Vector3(-tangent.z, 0, tangent.x);
                top.Face(center, a, b, center);
                if (reachable) PRailStraight(rails, a, b, outward, island);
                int n = Mathf.Max(1,Mathf.CeilToInt((b-a).magnitude/.42f));
                for (int j = 0; j < n; j++)
                {
                    Vector3 v = Vector3.Lerp(a,b,j/(float)n), w = Vector3.Lerp(a,b,(j+1f)/n);
                    float tooth = .024f + .055f * Mathf.Abs(Mathf.Sin((17*i+23*j)*1.67f));
                    Vector3 lipA = v + outward*.035f, lipB = w + outward*.035f;
                    Vector3 cutA = v + outward*tooth - Vector3.up*(.09f+tooth);
                    Vector3 cutB = w + outward*tooth - Vector3.up*(.11f+tooth);
                    moss.Face(lipB, lipA, cutA, cutB);
                    rock.Face(cutB, cutA, new Vector3(v.x,PWaterHeight-.18f,v.z), new Vector3(w.x,PWaterHeight-.18f,w.z));
                }
            }
            // La ruina proporciona su pavimento; la superficie superior generada solo aporta colisión.
            Material finish = island.Name == "coro" ? null : PMat("TierraIsla");
            PMesh(deck, "Terrasse-"+island.Name,top.ToMesh(island.Name),finish,reachable);
            PMesh(deck, "Orilla-"+island.Name,rock.ToMesh("Cantil"),PMat("PiedraPantano"),false);
            PMesh(deck, "Cornisa-"+island.Name,moss.ToMesh("Musgo"),PMat("MusgoPantano"),false);
        }

        static void PSpan(string piece, Transform parent, Vector3 a, Vector3 b)
        {
            GameObject beam = PantanoKit(piece, parent, a);
            Vector3 d = b - a;
            beam.transform.rotation = Quaternion.FromToRotation(Vector3.right, d.normalized);
            beam.transform.localScale = new Vector3(d.magnitude,1,1);
        }

        // Dos cintas que continúan la misma pasarela comparten la sección del codo.
        // Una bifurcación conserva el recorte de barandas contra todas las superficies.
        static bool PContinuation(SumergidaWalk current, Vector3 joint, out Vector3 intoNext, out float width)
        {
            intoNext = Vector3.zero;
            width = current.Width;
            int matches = 0;
            foreach (var other in sWalks)
            {
                if (other == current) continue;
                for (int k = 0; k < other.Points.Length; k++)
                {
                    if ((other.Points[k] - joint).sqrMagnitude > 0.000001f) continue;
                    if (k != 0 && k != other.Points.Length - 1) return false;
                    if (++matches > 1) return false;
                    int neighbor = k == 0 ? 1 : k - 1;
                    intoNext = SFlat(other.Points[neighbor] - joint);
                    width = Mathf.Min(current.Width, other.Width);
                }
            }
            return matches == 1;
        }

        static void PBuildWalk(SumergidaWalk walk, Transform deck, Transform rails)
        {
            var s = walk.Samples;
            int end = s.Count - 1;
            bool joinedStart = PContinuation(walk, s[0], out var startNeighbor, out float startWidth);
            bool joinedEnd = PContinuation(walk, s[end], out var endNeighbor, out float endWidth);
            Transform wood = Group(walk.Name, deck);
            var mesh = new MeshBuilder();
            var left = new List<Vector3>(); var right = new List<Vector3>(); var normals = new List<Vector3>();
            var posts = new Dictionary<int,Vector3>();
            for (int i = 0; i < s.Count; i++)
            {
                var before = SFlat(s[i]-s[Mathf.Max(0,i-1)]);
                var after = SFlat(s[Mathf.Min(s.Count-1,i+1)]-s[i]);
                float sectionWidth = walk.Width;
                if (i == 0)
                {
                    before = joinedStart ? -startNeighbor : after;
                    if (joinedStart) sectionWidth = startWidth;
                }
                if (i == end)
                {
                    after = joinedEnd ? endNeighbor : before;
                    if (joinedEnd) sectionWidth = endWidth;
                }
                Vector3 t = (before+after).normalized, n = new Vector3(-t.z,0,t.x);
                float miter = sectionWidth*.5f / Mathf.Max(.65f, Vector3.Dot(t,before));
                left.Add(s[i]+n*miter); right.Add(s[i]-n*miter); normals.Add(n);
                if (i>0) mesh.Face(left[i-1],left[i],right[i],right[i-1]);
                bool stone = walk.Name == "coro-centro" || (walk.Name=="escalera-laboratorio" && s[i].y>.42f);
                bool onCoro = sAreas.Any(area => area.Name=="coro" && SInside(area,s[i]) && Mathf.Abs(area.Height-s[i].y)<.08f);
                if (onCoro || walk.Name == "rellano-oeste-laboratorio") continue;
                if (stone && i<end)
                {
                    var slab=PantanoKit("Tabla_Ponton_A",wood,s[i]);
                    slab.transform.localRotation=Quaternion.LookRotation(s[i+1]-s[i],Vector3.up);
                    slab.transform.localScale=new Vector3(miter*2f+.035f,1,.69f);
                    var renderer=slab.GetComponent<MeshRenderer>();
                    renderer.sharedMaterials=renderer.sharedMaterials.Select(_=>PMat("SillarCoro")).ToArray();
                    continue;
                }
                if (i%8 != 1) continue;
                foreach (int side in new[]{-1,1})
                {
                    Vector3 p = s[i]+side*n*(miter+.035f);
                    if (SCovered(p+side*n*.11f,p.y,walk)) { posts.Remove(side); continue; }
                    PantanoKit("Pilote_Atado",wood,p,SYawX(t));
                    if (posts.TryGetValue(side,out var previous))
                    {
                        PSpan("Cordon_De_Canamo",wood,previous+Vector3.up*.20f,p+Vector3.up*.20f);
                        PSpan("Durmiente",wood,previous-Vector3.up*.10f,p-Vector3.up*.10f);
                        int wet = Mathf.Abs(Mathf.RoundToInt(previous.x * 6 + p.z * 5)) % 7;
                        // En el canto mojado de la entrada se midieron tres manchas entre postes.
                        // La más ancha queda entre los píxeles (509,864) y (631,820).
                        bool painted = walk.Name == "entrada" && side == -1 && (i == 25 || i == 33 || i == 41);
                        if (painted || wet < 4)
                        {
                            float along = painted ? i switch { 25 => .25f, 33 => .53f, _ => .21f } : .33f + wet*.11f;
                            bool small = painted ? i != 33 : wet == 1;
                            Vector3 outer = side * n;
                            Vector3 foot = Vector3.Lerp(previous, p, along) - Vector3.up * (painted ? .029f : .037f)
                                           + outer * (painted ? .067f : .051f);
                            var moss = PantanoKit(small ? "Musgo_De_Amarre" : "Verdin_De_Travesano", wood, foot);
                            moss.transform.rotation = Quaternion.LookRotation(-outer, Vector3.up);
                        }
                    }
                    posts[side]=p;
                }
            }
            // La cinta de colisión queda independiente del paso de las tablas. Las dos
            // testas siguen sus respectivos bordes cuando la curva se abre en abanico.
            var surface = PMesh(deck,"Cinta-"+walk.Name,mesh.ToMesh(walk.Name),null,true);
            if (walk.Name != "rellano-oeste-laboratorio" && walk.Name != "coro-centro")
            {
                var arc = new float[s.Count];
                for (int i = 1; i < s.Count; i++) arc[i] = arc[i-1] + Vector3.Distance(s[i-1], s[i]);
                float length = arc[end];
                int count = Mathf.Max(1, Mathf.RoundToInt(length/.235f));
                int seed = 4711;
                foreach (char c in walk.Name) seed = unchecked(seed*31+c);
                var rng = new System.Random(seed);
                var widths = new float[count];
                float sum = 0;
                for (int i=0;i<count;i++)
                {
                    widths[i] = .91f + .18f * (float)rng.NextDouble();
                    sum += widths[i];
                }
                (Vector3 left, Vector3 right) Section(float distance)
                {
                    int found = Array.BinarySearch(arc, distance);
                    if (found >= 0) return (left[found],right[found]);
                    int b = Mathf.Clamp(~found,1,end), a = b-1;
                    float k = Mathf.InverseLerp(arc[a],arc[b],distance);
                    return (Vector3.Lerp(left[a],left[b],k),Vector3.Lerp(right[a],right[b],k));
                }
                string assetPath = AssetDatabase.GetAssetPath(surface.GetComponent<MeshCollider>().sharedMesh);
                var savedBends = AssetDatabase.LoadAllAssetsAtPath(assetPath).OfType<Mesh>()
                    .Where(m=>m.name.StartsWith("Tabla-")).ToDictionary(m=>m.name);
                var templates = new Dictionary<Mesh,(Vector3[] vertices, int[][] triangles)>();
                var jointBed = new MeshBuilder();
                float travel = 0;
                bool hasTimber = false;
                for (int i=0;i<count;i++)
                {
                    float next = i==count-1 ? length : travel+widths[i]*length/sum;
                    var a = Section(travel);
                    var b = Section(next);
                    travel = next;
                    Vector3 midA=(a.left+a.right)*.5f, midB=(b.left+b.right)*.5f;
                    Vector3 center=(midA+midB)*.5f;
                    if (walk.Name=="escalera-laboratorio" && center.y>.42f) continue;
                    if (sAreas.Any(area=>area.Name=="coro" && SInside(area,center) && Mathf.Abs(area.Height-center.y)<.08f)) continue;
                    hasTimber = true;
                    // La junta se ve contra el durmiente unos centímetros más abajo.
                    // Sólo asoma bajo el interior; las puntas y el borde siguen calados sobre el agua.
                    Vector3 below=Vector3.down*.031f;
                    jointBed.Face(Vector3.Lerp(midA,a.left,.94f)+below,Vector3.Lerp(midB,b.left,.94f)+below,
                                  Vector3.Lerp(midB,b.right,.94f)+below,Vector3.Lerp(midA,a.right,.94f)+below);
                    int type=rng.Next(10);
                    string variant=type<5?"Tabla_Ponton_A":type<7?"Tabla_Ponton_B":"Tabla_Ponton_C";
                    float overhang=.020f+.030f*(float)rng.NextDouble();
                    float shift=.018f*((float)rng.NextDouble()-.5f);
                    Quaternion frame=Quaternion.LookRotation(midB-midA,Vector3.up);
                    var plank=PantanoKit(variant,wood,center + frame*Vector3.right*shift);
                    plank.transform.localRotation=frame;
                    Vector3 acrossA=a.right-a.left, acrossB=b.right-b.left;
                    float w=(acrossA.magnitude+acrossB.magnitude)*.5f+overhang;
                    // El grueso (236 mm) y los biseles son de la plantilla del FBX.
                    // El ancho libre de la junta es 4 mm, aparte de los cantos gastados.
                    bool bend=Vector3.Angle(acrossA,acrossB)>2f || Mathf.Abs(acrossA.magnitude-acrossB.magnitude)>.025f;
                    if (!bend)
                    {
                        plank.transform.localScale=new Vector3(w,1,Mathf.Max(.016f,Vector3.Distance(midA,midB)-.004f)/.236f);
                        continue;
                    }
                    var filter=plank.GetComponent<MeshFilter>();
                    Mesh original=filter.sharedMesh;
                    if (!templates.TryGetValue(original,out var template))
                    {
                        using (var read=MeshUtility.AcquireReadOnlyMeshData(original))
                        {
                            var data=read[0];
                            using var v=new Unity.Collections.NativeArray<Vector3>(data.vertexCount,Unity.Collections.Allocator.Temp);
                            data.GetVertices(v);
                            var triangles=new int[data.subMeshCount][];
                            for (int k=0;k<data.subMeshCount;k++)
                            {
                                using var indices=new Unity.Collections.NativeArray<int>(data.GetSubMesh(k).indexCount,Unity.Collections.Allocator.Temp);
                                data.GetIndices(indices,k);
                                triangles[k]=indices.ToArray();
                            }
                            template=(v.ToArray(),triangles);
                        }
                        templates.Add(original,template);
                    }
                    Quaternion inverse=Quaternion.Inverse(frame);
                    var verts=new Vector3[template.vertices.Length];
                    float opening=.002f/Mathf.Max(.02f,Vector3.Distance(midA,midB));
                    for(int v=0;v<verts.Length;v++)
                    {
                        Vector3 q=template.vertices[v];
                        float t=Mathf.Lerp(opening,1-opening,.5f+q.z/.236f);
                        Vector3 across=Vector3.Lerp(acrossA,acrossB,t);
                        Vector3 point=Vector3.Lerp(midA,midB,t)+(across+across.normalized*overhang)*q.x;
                        verts[v]=inverse*(point-center) + Vector3.up*q.y;
                    }
                    string key="Tabla-"+i.ToString("D3");
                    if(!savedBends.Remove(key,out var bent))
                    {
                        bent=new Mesh{name=key};
                        AssetDatabase.AddObjectToAsset(bent,assetPath);
                    }
                    bent.Clear();
                    bent.vertices=verts;
                    bent.subMeshCount=template.triangles.Length;
                    for(int k=0;k<template.triangles.Length;k++) bent.SetTriangles(template.triangles[k],k);
                    bent.RecalculateNormals();
                    bent.RecalculateBounds();
                    EditorUtility.SetDirty(bent);
                    filter.sharedMesh=bent;
                }
                if (hasTimber)
                    PMesh(wood,"Bajo-juntas-"+walk.Name,jointBed.ToMesh("Madera resguardada"),PMat("MaderaHumeda"),false);
                foreach (var old in savedBends.Values) Object.DestroyImmediate(old,true);
            }
            PRail(rails,left,normals,walk);
            PRail(rails,right,normals.Select(n=>-n).ToList(),walk);
            if (!joinedStart) PRailStraight(rails,left[0],right[0],SFlat(s[0]-s[1]),walk);
            if (!joinedEnd) PRailStraight(rails,right[end],left[end],SFlat(s[end]-s[end-1]),walk);
        }

        static void PCanopy(GameObject tree)
        {
            var filter = tree.GetComponent<MeshFilter>();
            if (!filter) return;
            Bounds b=filter.sharedMesh.bounds;
            float bottom = Mathf.Max(1.45f, b.center.y);
            if (b.max.y<=bottom) return;
            tree.AddComponent<IsoOccluder>();
            var box=new GameObject("Ocultación").AddComponent<BoxCollider>();
            box.transform.SetParent(tree.transform,false);
            box.center=new Vector3(b.center.x,(bottom+b.max.y)/2,b.center.z);
            box.size=new Vector3(b.size.x*.65f,b.max.y-bottom,b.size.z*.65f);
        }

        static void PInspect(Transform parent, string label, Vector3 point, string id, string observation, string note)
        {
            var cue = Group(label,parent);
            cue.localPosition=point;
            var trigger=cue.gameObject.AddComponent<SphereCollider>();
            trigger.radius=.17f;
            trigger.isTrigger=true;
            var inspect=cue.gameObject.AddComponent<Examinable>();
            SetString(inspect,"persistentId",Id(id));
            SetString(inspect,"label",label);
            SetString(inspect,"observation",observation);
            SetString(inspect,"placeName","Pantano del Olvido");
            SetString(inspect,"note",note);
        }

        static void PPoblar(Transform world, PPlano plan)
        {
            var hitos=Group("Hitos y construcciones",world);
            foreach (var sitio in plan.sitios)
            {
                var obj=PantanoKit(sitio.id,hitos,sitio.World,sitio.giro);
                if (sitio.id == "Timo_Explorador") obj.transform.localScale = Vector3.one / PantanoMetersPerUnit;
                if (sitio.id.StartsWith("Laboratorio_") || sitio.id=="Sauce_Del_Islote") PCanopy(obj);
            }
            PInspect(hitos,"bobina",PantanoLocalPx(1208,268,.94f)+Vector3.up*.23f,"laboratorio.bobina",
                "La bobina devuelve una voz con fecha posterior al archivo de Mora.","La grabación de la bobina contradice el registro del laboratorio.");
            // La manija se examina desde la orilla interior de la caseta, antes de la baranda.
            PInspect(hitos,"lámpara",PantanoLocalPx(473,552)+Vector3.up*.40f,"refugio.lampara",
                "La luz revela raíces blancas bajo las tablas y separa la voz presente de la repetición.","La lámpara revela las raíces que transportan sonido.");
            foreach (var pt in plan.faroles)
            {
                if (pt.x==212 || pt.x==510 || pt.x==1393) continue; // candiles que ya pertenecen a los pabellones
                PantanoKit("Candil_De_Orilla",hitos,pt.World);
                PantanoLamp(hitos,pt.World+new Vector3(.24f,.56f,.12f));
            }
            PantanoLamp(hitos,PantanoLocalPx(170,918)+new Vector3(.32f,.96f,.12f));

            var vegetation=Group("Orillas plantadas",world);
            void Plant(PFoot[] list,string family)
            {
                for(int i=0;i<list.Length;i++)
                    PantanoKit(family+(i%2==0?"_A":"_B"),vegetation,list[i].World,i*137.5f);
            }
            Plant(plan.juncos,"Enea");
            string lotera = Path.Combine(Application.dataPath, "../../Art/PantanoOlvido/referencia/lotera-medida.csv");
            var cultura = System.Globalization.CultureInfo.InvariantCulture;
            foreach (string line in File.ReadLines(lotera).Skip(1))
            {
                if (string.IsNullOrWhiteSpace(line)) continue;
                string[] fields = line.Split(',');
                int u = int.Parse(fields[2], cultura), v = int.Parse(fields[3], cultura);
                PantanoKit(fields[1], vegetation, PantanoLocalPx(u, v, PWaterHeight), float.Parse(fields[4], cultura));
            }
            // Fuera del cuadro la distribución se expresa directamente en metros de autoría.
            var margins = Group("Orillas exteriores", world);
            string boundary = Path.Combine(Application.dataPath, "../../Art/PantanoOlvido/referencia/orillas-exteriores.csv");
            foreach (string line in File.ReadLines(boundary).Skip(1))
            {
                if (string.IsNullOrWhiteSpace(line)) continue;
                string[] fields = line.Split(',');
                var spot = new Vector3(float.Parse(fields[1], cultura), PWaterHeight, float.Parse(fields[2], cultura));
                GameObject detail = PantanoKit(fields[0], margins, spot, float.Parse(fields[3], cultura));
                if (fields[0].StartsWith("Cipres_")) PCanopy(detail);
            }
            Plant(plan.rocas,"Pena"); Plant(plan.rodillas,"Neumatoforo");
            foreach (var pt in plan.bajios)
                PantanoKit(pt.id, vegetation, pt.World, pt.giro, shadows: pt.id != "Espuma_De_Cantil");
            var woods=Group("Cipresal",world);
            string[] trees={"Cipres_Ribera_Alta","Cipres_Ribera_Bifurcada","Cipres_Ribera_Inclinada"};
            int k=0;
            foreach (var tree in plan.cipreses)
            {
                if (tree.x==826) continue; // la copa central pertenece al tocón
                int variant = tree.x == 108 ? 0 : tree.x == 63 ? 1 : tree.x == 1492 ? 2 : k % 3;
                bool measured = tree.x == 108 || tree.x == 63 || tree.x == 1492;
                PCanopy(PantanoKit(trees[variant], woods, tree.World, measured ? 0 : 17*k));
                k++;
            }
            // Troncos a la vista entre los dos hitos y en los extremos del claro.
            string[] back = { "Cipres_Lejano_A", "Cipres_Lejano_B" };
            // Dos filas más allá de la orilla trasera cierran el horizonte de la pintura.
            var rng=new System.Random(5359);
            for(int row=0;row<2;row++)
                for(int x=-300;x<=1900;x+=113+rng.Next(36))
                {
                    int y=111-row*66+rng.Next(-21,21);
                    PantanoKit(back[k++%2],woods,PantanoLocalPx(x,y,PWaterHeight),rng.Next(360));
                }
            // Al fondo, pequeños islotes cubiertos de musgo sostienen a los cipreses.
            // Las lomas de la orilla cortan las franjas de agua que quedaban detrás de los troncos.
            for (int x=-110; x<1750; x+=75+rng.Next(58))
            {
                int y=99+rng.Next(-20,25);
                PantanoKit(k++%3==0 ? "Risco_De_Entrada" : "Banco_De_Pizarras",vegetation,
                    PantanoLocalPx(x,y,PWaterHeight),rng.Next(360));
            }
            // Bordes de roca escalonada en la referencia; los bloques siguen la orilla y el agua queda libre.
            foreach (var island in plan.islas)
            {
                if (island.id == "tocon") continue;
                int order = 0;
                foreach (var pt in island.contorno)
                {
                    if ((island.id == "laboratorio" && pt.x > 1090 && pt.x < 1220) ||
                        (island.id == "coro" && pt.x > 420 && pt.x < 690 && pt.y > 199)) continue;
                    var rock = PantanoKit((order++ % 2 == 0) ? "Pena_A" : "Pena_B", vegetation,
                        pt.World - Vector3.up * .38f, order * 47f);
                }
            }
            int bank = 0;
            foreach (var pt in plan.juncos)
            {
                // Las matas pintadas forman orillas discontinuas. Dejar libres los nenúfares y las curvas pisables.
                float angle = (++bank * 2.39f);
                for (int j = 0; j < 2; j++)
                {
                    var offset = new Vector3(Mathf.Cos(angle+j*2.6f)*.46f,0,Mathf.Sin(angle+j*2.6f)*.42f);
                    var loc=pt.World+offset;
                    if (SWalkHeight(loc).HasValue || SAreaAt(loc)!=null) continue;
                    PantanoKit(j==0?"Enea_B":"Enea_A",vegetation,loc,bank*47+j*90);
                }
            }
            foreach (var pt in new[] { (1149,432), (942,413), (641,367), (101,669), (454,682), (1062,706), (556,961) })
                PantanoKit("Iris_De_Agua",vegetation,PantanoLocalPx(pt.Item1,pt.Item2,PWaterHeight),pt.Item2%121);
            PantanoKit("Umbral_De_Cauce",hitos,PantanoLocalPx(1424,863,PWaterHeight));
        }
    }
}
