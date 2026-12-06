using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string CarvingKit = ReadingModels + "/Interior/TallaLira.fbx";
        const string OculusShader = "ElBosque/Biblioteca/Polvo del óculo";
        const string OculusCookie = ReadingModels + "/Interior/RosaDeLira.png";

        static Transform LibraryChild(Transform parent, string name) => parent.Find(name) ?? Group(name,parent);

        static T LibraryComponent<T>(Transform owner) where T : Component =>
            owner.TryGetComponent<T>(out var component) ? component : owner.gameObject.AddComponent<T>();

        static GameObject ValidateLibraryCarving()
        {
            var kit = AssetDatabase.LoadAssetAtPath<GameObject>(CarvingKit);
            string[] pieces = {"ArqueriaViva","ArqueriaPoniente","ArqueriaLevante","CostillaViva","CoronaDelTronco","CantoIzquierdo1","CantoIzquierdo2",
                "CantoIzquierdo3","CantoDerecho1","CantoDerecho2","CantoDerecho3","BarandaDeLibros",
                "FarolDeUmbral","RamoDeUmbral","HerrajesTraseros","SaviaEnCorteza"};
            if (!kit || pieces.Any(key => !kit.transform.Find(key)))
                throw new InvalidOperationException("Faltan tallas de Lira en " + CarvingKit);
            if (!Shader.Find(OculusShader) || !AssetDatabase.LoadAssetAtPath<Texture2D>(OculusCookie))
                throw new InvalidOperationException("Falta la máscara o el shader de luz del óculo.");
            return kit;
        }

        static void ApplyReadingCarving(Transform room)
        {
            var kit = ValidateLibraryCarving();
            var mapped = new Dictionary<string,Material>();
            Material Resolve(Material source)
            {
                if (!mapped.TryGetValue(source.name, out var mat))
                    mapped[source.name] = mat = ReadingMaterial(source);
                return mat;
            }
            // Una sala instalada puede contener referencias a estas estaciones desde otros componentes.
            // Repintar las mismas mallas mantiene sus jerarquías, pivotes, bloqueos e inspecciones.
            foreach (var renderer in room.GetComponentsInChildren<MeshRenderer>(true))
            {
                foreach (var m in renderer.sharedMaterials)
                {
                    if (!m || !AssetDatabase.GetAssetPath(m).StartsWith(ReadingMaterials + "/",StringComparison.Ordinal)) continue;
                    if (m.shader.name == "Universal Render Pipeline/Lit" && !m.name.StartsWith("Savia ",StringComparison.Ordinal))
                        Resolve(m);
                }
            }
            Transform Carve(string key, string name, Vector3 pos, float yaw, Vector3? scale=null)
            {
                Transform source = kit.transform.Find(key);
                Transform part = LibraryChild(room,name);
                part.SetLocalPositionAndRotation(pos,Quaternion.Euler(0,yaw,0));
                part.localScale = scale ?? Vector3.one;
                if (!part.TryGetComponent<MeshFilter>(out var mesh)) mesh = part.gameObject.AddComponent<MeshFilter>();
                if (!part.TryGetComponent<MeshRenderer>(out var renderer)) renderer = part.gameObject.AddComponent<MeshRenderer>();
                mesh.sharedMesh = source.GetComponent<MeshFilter>().sharedMesh;
                renderer.sharedMaterials = source.GetComponent<MeshRenderer>().sharedMaterials.Select(Resolve).ToArray();
                return part;
            }

            const int panels = 28;
            for (int i=0;i<panels;i++)
            {
                Transform wall = room.Find("Corteza interior " + (i+1));
                Vector3 outward = wall.localRotation * Vector3.forward;
                float yaw = wall.localEulerAngles.y;
                Carve("CoronaDelTronco","Rama de la bóveda " + i,wall.localPosition + Vector3.up * 4.10f,
                    yaw,new Vector3(wall.localScale.x * 1.024f / 1.012f,1,1));
                if (i > 0 && i % 2 == 0)
                    Carve("CostillaViva","Pilar de madera viva " + i,wall.localPosition - outward * .10f,yaw);
                if (i % 4 == 2)
                {
                    Transform lantern = room.Find("Farol de lectura " + i);
                    LibraryLamp(lantern,"Mecha de lectura",new Vector3(0,.12f,-.19f),new Color(1,.71f,.37f),2.6f,2.9f);
                }
            }
            Carve("ArqueriaPoniente","Arquería de los registros antiguos",new Vector3(-3.98f,0,2.56f),-24);
            Carve("ArqueriaLevante","Arquería del archivo activo",new Vector3(3.85f,0,2.55f),23);
            Carve("ArqueriaViva","Arquería de la ventana",new Vector3(0,0,3.60f),0,new Vector3(1.22f,1.20f,.95f));
            Carve("HerrajesTraseros","Tiradores exteriores del umbral",new Vector3(0,.01f,-4.03f),180);
            var segments = new[] {(2.28587f,-4.20445f,166.01819f),(4.68105f,-3.16784f,145.91233f),
                (6.26121f,-1.45485f,116.90158f)};
            foreach (int side in new[]{-1,1})
            {
                string hand = side < 0 ? "Izquierdo" : "Derecho";
                for (int j=0;j<segments.Length;j++)
                {
                    var (x,z,yaw) = segments[j];
                    Carve("Canto" + hand + (j+1),"Canto del tronco " + hand + " " + (j+1),
                        new Vector3(side*x,0,z),side*yaw);
                }
                // La baranda nueva queda por fuera. El apoyo original conserva su matriz y su tamaño.
                var oldRail = room.Find("Librero bajo del umbral " + side);
                oldRail.GetComponent<MeshRenderer>().enabled = false;
                Carve("BarandaDeLibros","Lomos del umbral " + hand,new Vector3(side*1.70f,0,-3.85f),180+side*14f);
                Carve("RamoDeUmbral","Ramo del umbral " + side,new Vector3(side*1.15f,0,-4.48f),180);
                var post=Carve("FarolDeUmbral","Farol junto a la puerta " + hand,new Vector3(side*1.07f,0,-4.27f),0);
                LibraryLamp(post,"Mecha de la puerta",new Vector3(0,1.49f,-.18f),new Color(1,.73f,.39f),3.4f,3.1f);
            }

            var archive=room.Find("Archivo y caja de testigos");
            var roots=Carve("SaviaEnCorteza","Filamentos del archivo activo",
                room.InverseTransformPoint(archive.TransformPoint(new Vector3(0,2.10f,.13f))),22,new Vector3(1.45f,.89f,1));
            var core = LibrarySap("Savia del archivo",new Color(2.80f,1.13f,.13f));
            var rind = LibrarySap("Savia bajo la corteza",new Color(.83f,.29f,.036f));
            var rootRenderer=roots.GetComponent<MeshRenderer>();
            rootRenderer.sharedMaterials=rootRenderer.sharedMaterials
                .Select(m => m.name=="Vidrio" ? core : m.name=="VetaMiel" ? rind : m).ToArray();
            var bloom = AssetDatabase.LoadAssetAtPath<GameObject>(ReadingKit).transform.Find("Glicina");
            foreach (int side in new[]{-1,1})
            {
                void Flower(string suffix, Vector3 pos, float yaw, float size)
                {
                    var cluster=LibraryChild(room,"Racimo sobre el canto " + side + suffix);
                    cluster.SetLocalPositionAndRotation(pos,Quaternion.Euler(0,yaw,0));
                    cluster.localScale=Vector3.one*size;
                    if (!cluster.TryGetComponent<MeshFilter>(out var filter)) filter=cluster.gameObject.AddComponent<MeshFilter>();
                    filter.sharedMesh=bloom.GetComponent<MeshFilter>().sharedMesh;
                    if (!cluster.TryGetComponent<MeshRenderer>(out var renderer)) renderer=cluster.gameObject.AddComponent<MeshRenderer>();
                    renderer.sharedMaterials=bloom.GetComponent<MeshRenderer>().sharedMaterials.Select(Resolve).ToArray();
                }
                Flower(" bajo",new Vector3(side*5.10f,side < 0 ? .56f : .43f,-3.32f),180+side*39,1.25f);
                Flower(" alto",new Vector3(side*5.68f,side < 0 ? .77f : .69f,-2.83f),180+side*52,1.18f);
            }
            BuildReadingLights(room);
        }

        static Material LibrarySap(string name, Color emission)
        {
            string path = ReadingMaterials + "/" + name + ".mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat)
            {
                mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(mat,path);
            }
            mat.SetColor("_BaseColor", new Color(.68f,.36f,.092f));
            mat.SetColor("_EmissionColor",emission);
            mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
            mat.EnableKeyword("_EMISSION");
            EditorUtility.SetDirty(mat);
            AssetDatabase.SaveAssetIfDirty(mat);
            return mat;
        }

        static Light LibraryLamp(Transform parent,string name,Vector3 pos,Color tint,float intensity,float range)
        {
            var holder = LibraryChild(parent,name);
            holder.localPosition = pos;
            if (!holder.TryGetComponent<Light>(out var light)) light = holder.gameObject.AddComponent<Light>();
            light.type=LightType.Point;
            light.color=tint;
            light.intensity=intensity;
            light.range=range;
            return light;
        }

        static void MountLibraryPorchLights(Transform art)
        {
            foreach (var label in new[]{"Farol_Izquierdo","Farol_Derecho"})
                LibraryLamp(art.Find(label),"Mecha de Lira",Vector3.up*.23f,new Color(1,.74f,.38f),3.8f,3.3f);
        }

        static void FrameLibraryApproach(Transform art)
        {
            // El eje del umbral deja el farol de la calle delante del gato en ISO. Desde el camino,
            // esta zona mira hacia las jambas mientras el gato sube y termina al salir del descansillo.
            var zone = LibraryChild(art,"Encuadre desde el camino");
            zone.localPosition = new Vector3(0,1.25f,-6.10f);
            var volume = LibraryComponent<BoxCollider>(zone);
            volume.size = new Vector3(4.20f,3.25f,5.90f);
            volume.isTrigger = true;
            var heading = LibraryChild(zone,"Mirada al umbral");
            heading.localRotation = Quaternion.Euler(0,-12,0);
            var cameraZone = LibraryComponent<CameraZone>(zone);
            SetString(cameraZone,"zoneId","valdara.biblioteca.escalera");
            SetRef(cameraZone,"baseForward",heading);
            Set(cameraZone,"frameEntrance",p => p.boolValue=true);
            SetFloat(cameraZone,"entrancePitch",-8);
        }

        static void BuildReadingLights(Transform room)
        {
            LibraryLamp(room,"Luz de la mesa",new Vector3(-2.30f,3.55f,-.60f),new Color(1,.875f,.68f),11.8f,7.3f);
            LibraryLamp(room,"Luz del archivo",new Vector3(2.60f,3.40f,.65f),new Color(1,.855f,.675f),10.6f,7.2f);
            LibraryLamp(room,"Luz del umbral",new Vector3(.2f,2.4f,-2.6f),new Color(1,.82f,.61f),5.0f,5.6f);
            LibraryLamp(room,"Luz miel de la galería",new Vector3(0,2.83f,3.61f),new Color(1,.83f,.53f),4.1f,4.2f);
            var window = new Vector3(0,2.95f,3.80f);
            var footprint = new Vector3(-.10f,.012f,1.05f);
            Vector3 axis = footprint - window;
            var sun=LibraryLamp(room,"Haz cálido del óculo",window,new Color(1,.83f,.55f),66f,7);
            sun.type=LightType.Spot;
            sun.spotAngle=28;
            sun.innerSpotAngle=25;
            sun.transform.localRotation=Quaternion.LookRotation(axis);
            sun.cookie=AssetDatabase.LoadAssetAtPath<Texture2D>(OculusCookie);

            // La envolvente del haz usa el volumen cerrado del cristal del FBX. Sus dos tapas
            // definen el tramo ventana–tarima. El shader corta el polvo contra muebles y personaje.
            var beam = LibraryChild(room,"Polvo en la luz del óculo");
            var pane = room.Find("Hojas detrás del cristal").GetComponent<MeshFilter>().sharedMesh;
            Bounds bounds = pane.bounds;
            beam.localRotation = sun.transform.localRotation;
            beam.localScale = new Vector3(1.82f/bounds.size.x,1.82f/bounds.size.y,axis.magnitude/bounds.size.z);
            beam.localPosition = (window+footprint)*.5f - beam.localRotation*Vector3.Scale(bounds.center,beam.localScale);
            if (!beam.TryGetComponent<MeshFilter>(out var filter)) filter=beam.gameObject.AddComponent<MeshFilter>();
            filter.sharedMesh=pane;
            if (!beam.TryGetComponent<MeshRenderer>(out var renderer)) renderer=beam.gameObject.AddComponent<MeshRenderer>();
            string path=ReadingMaterials+"/Polvo en la luz.mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat)
            {
                mat=new Material(Shader.Find(OculusShader));
                AssetDatabase.CreateAsset(mat,path);
            }
            mat.SetVector("_BoundsCenter",bounds.center);
            mat.SetVector("_BoundsSize",bounds.size);
            mat.SetTexture("_Rose",sun.cookie);
            EditorUtility.SetDirty(mat);
            AssetDatabase.SaveAssetIfDirty(mat);
            renderer.sharedMaterial=mat;
            renderer.shadowCastingMode=ShadowCastingMode.Off;
            renderer.receiveShadows=false;
            renderer.lightProbeUsage=LightProbeUsage.Off;
        }
    }
}
