using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Interaction;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string ReadingModels = Root + "/Art/Models/Biblioteca";
        const string ReadingKit = ReadingModels + "/Interior/TroncoHueco.fbx";
        const string ReadingMaterials = ReadingModels + "/Interior/Materiales";

        static Material ReadingMaterial(Material source)
        {
            if (source == null) throw new InvalidOperationException("El FBX de la biblioteca contiene una ranura sin material.");
            string key = source.name;
            if (!AssetDatabase.IsValidFolder(ReadingMaterials)) AssetDatabase.CreateFolder(ReadingModels + "/Interior","Materiales");
            string path = ReadingMaterials + "/" + key + ".mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat)
            {
                mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(mat,path);
            }
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(ReadingModels + "/Interior/" + key + ".png");
            if (!tex) tex = AssetDatabase.LoadAssetAtPath<Texture2D>(ReadingModels + "/Mobiliario/" + key + ".png");
            mat.SetTexture("_BaseMap",tex);
            mat.SetColor("_BaseColor",tex ? Color.white : source.color);
            mat.SetFloat("_Smoothness", key == "Laton" ? .42f : .15f);
            mat.SetFloat("_Metallic", key == "Laton" ? .32f : 0);
            mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
            mat.EnableKeyword("_EMISSION");
            mat.SetTexture("_EmissionMap",tex);
            // El rebote conserva la veta aun debajo del terreno. Sólo los vidrios emiten luz propia.
            Color bounce = key switch
            {
                "VidrieraDeHojas" => new Color(2.65f, 2.08f, 1.40f),
                "Vidrio" => new Color(3.4f, 2.22f, 1.05f),
                "VetaMiel" or "AlburaLira" => new Color(.83f, .72f, .58f),
                "VetaNogal" or "CortezaLira" or "CortezaTallada" => new Color(.69f, .59f, .48f),
                _ => new Color(.52f, .47f, .40f)
            };
            mat.SetColor("_EmissionColor",bounce);
            EditorUtility.SetDirty(mat);
            AssetDatabase.SaveAssetIfDirty(mat);
            return mat;
        }

        static void BuildLibraryInterior(Transform library, Transform threshold)
        {
            var kit = AssetDatabase.LoadAssetAtPath<GameObject>(ReadingKit);
            var trim = AssetDatabase.LoadAssetAtPath<GameObject>(ReadingModels + "/Interior/Ornamentos.fbx");
            if (!kit || !trim) throw new InvalidOperationException("Falta el kit del interior de la biblioteca.");
            var director = Object.FindAnyObjectByType<CameraDirector>();
            const string roomName = "Sala de lectura";
            Remove(library,roomName);
            Transform room = Group(roomName,library);
            room.SetPositionAndRotation(new Vector3(library.position.x, -24, library.position.z), Quaternion.identity);
            var materials = new Dictionary<Material,Material>();
            Material Resolve(Material source)
            {
                if (!materials.TryGetValue(source,out var value)) materials[source]=value=ReadingMaterial(source);
                return value;
            }
            Transform Piece(string mesh, string label, Vector3 pos, float yaw=0f, Vector3? scale=null)
            {
                Transform original = kit.transform.Find(mesh) ?? trim.transform.Find(mesh);
                if (!original) throw new InvalidOperationException("Falta la pieza " + mesh);
                Transform t=Group(label,room);
                t.SetLocalPositionAndRotation(pos,Quaternion.Euler(0,yaw,0));
                t.localScale=scale ?? Vector3.one;
                t.gameObject.AddComponent<MeshFilter>().sharedMesh=original.GetComponent<MeshFilter>().sharedMesh;
                t.gameObject.AddComponent<MeshRenderer>().sharedMaterials=original.GetComponent<MeshRenderer>().sharedMaterials.Select(Resolve).ToArray();
                return t;
            }
            Transform Furniture(string model,string label,Vector3 pos,float yaw)
            {
                var asset=AssetDatabase.LoadAssetAtPath<GameObject>(ReadingModels + "/Mobiliario/" + model + ".fbx");
                if (!asset) throw new InvalidOperationException("Falta el mueble " + model);
                var t=((GameObject)PrefabUtility.InstantiatePrefab(asset,room)).transform;
                t.name=label;
                t.SetLocalPositionAndRotation(pos,Quaternion.Euler(0,yaw,0));
                foreach(var renderer in t.GetComponentsInChildren<MeshRenderer>(true))
                    renderer.sharedMaterials=renderer.sharedMaterials.Select(Resolve).ToArray();
                return t;
            }

            var floor=Piece("TarimaOval","Tarima de roble",Vector3.zero);
            Blocker("Apoyo de la tarima",floor,new Vector3(0,-.115f,0),new Vector3(13.2f,.22f,9));
            // Cada paño es tangente a la planta. Su cara tallada y el frente de los muebles miran al pasillo.
            Vector3 Rim(float angle) => new Vector3(6.4f*Mathf.Sin(angle),0,4.3f*Mathf.Cos(angle));
            const int panels=28;
            for(int i=0;i<panels;i++)
            {
                float a=(i-.5f)*2*Mathf.PI/panels, b=(i+.5f)*2*Mathf.PI/panels;
                Vector3 p=Rim(a), q=Rim(b), center=(p+q)*.5f;
                Vector3 tangent=(q-p).normalized;
                float yaw=Quaternion.LookRotation(Vector3.Cross(tangent,Vector3.up)).eulerAngles.y;
                var wall=Piece("PanoTronco","Corteza interior "+(i+1),center,yaw,new Vector3(Vector3.Distance(p,q)*1.012f,1,1));
                Blocker("Pared",wall,new Vector3(0,1.93f,.12f),new Vector3(1,3.86f,.28f));
                if (i%2!=0 || i==0) continue;
                var outward=Quaternion.Euler(0,yaw,0)*Vector3.forward;
                Piece("Nervadura","Pilar de madera viva "+i,center-outward*.17f,yaw);
                Piece("ArcoTecho","Rama de la bóveda "+i,center-outward*.16f+Vector3.up*2.8f,yaw+180f);
                if (i%4==2)
                {
                    Piece("Glicina","Glicinas sobre el arco "+i,center-outward*.31f+Vector3.up*3.30f,yaw);
                    Piece("FarolLectura","Farol de lectura "+i,center-outward*.32f+Vector3.up*1.96f,yaw);
                }
            }
            var roof=Piece("TarimaOval","Bóveda de madera",Vector3.up*4.52f,0,new Vector3(1.03f,1,1.03f));
            roof.localRotation=Quaternion.Euler(180,0,0);
            for(int i=-2;i<=2;i++)
            {
                float a=i*.251f;
                Vector3 pos=Rim(a)*.91f;
                var shelf=Piece("EstanteriaLibros","Estantería del fondo "+(i+3),pos,Mathf.Atan2(pos.x*.45f,pos.z)*Mathf.Rad2Deg, new Vector3(.93f,1,1));
                Blocker("Estantes",shelf,new Vector3(0,1,.04f),new Vector3(1.59f,2,.39f));
            }
            Piece("Oculo","Óculo de ocho radios",new Vector3(0,2.95f,3.92f));
            Piece("CristalDeHojas","Hojas detrás del cristal",new Vector3(0,2.95f,3.91f));
            Piece("LienzoCotejo","Alfombra de la mesa de cotejo",new Vector3(-3.61f,.002f,-1.49f),-17);
            Piece("PorticoVivo","Arquería de los registros antiguos",new Vector3(-3.98f,0,2.56f),-24);
            Piece("PorticoVivo","Arquería del archivo activo",new Vector3(3.85f,0,2.55f),23);
            Piece("PorticoVivo","Arquería de la ventana",new Vector3(0,0,3.60f),0,new Vector3(1.22f,1.20f,.95f));
            var lug=Furniture("Armario","Armario aislado",new Vector3(-3.92f,.012f,1.70f),-18);
            var table=Furniture("MesaCotejo","Mesa de cotejo",new Vector3(-3.60f,.012f,-1.40f),-17);
            var boxes=Furniture("Archivo","Archivo y caja de testigos",new Vector3(3.62f,.012f,1.85f),22);
            foreach (var station in new[] {lug,table,boxes})
            {
                Vector3 dimensions=station==lug?new Vector3(1.91f,2.12f,.84f):station==table?new Vector3(1.72f,.72f,.89f):new Vector3(2.62f,2.20f,.78f);
                Blocker("Mueble",station,Vector3.up*dimensions.y*.5f,dimensions);
            }
            // Los ramos y la hiedra reutilizan la misma cerámica y las mismas hojas modeladas del acceso.
            Transform garden=library.Find("Tronco/Acceso de lectura");
            void Garden(string mesh, string label, Vector3 position, float size, float angle=0)
            {
                var source=garden.Find(mesh);
                var sprig=Group(label,room);
                sprig.SetLocalPositionAndRotation(position,Quaternion.Euler(0,angle,0));
                sprig.localScale=Vector3.one*size;
                sprig.gameObject.AddComponent<MeshFilter>().sharedMesh=source.GetComponent<MeshFilter>().sharedMesh;
                sprig.gameObject.AddComponent<MeshRenderer>().sharedMaterials=source.GetComponent<MeshRenderer>().sharedMaterials;
            }
            Garden("Maceta_Derecha","Ramo del cotejo",room.InverseTransformPoint(table.TransformPoint(new Vector3(-1.10f,.016f,.05f))),.88f);
            Garden("Maceta_Izquierda","Margaritas del archivo",room.InverseTransformPoint(boxes.TransformPoint(new Vector3(-1.04f,.84f,-.14f))),.62f);
            Garden("Maceta_Derecha","Malvas del armario",new Vector3(-4.75f,.14f,1.12f),.9f);
            Garden("Maceta_Izquierda","Flores entre los libros",new Vector3(-.72f,1.99f,3.65f),.68f);
            foreach (int side in new[]{-1,1})
            {
                var rail=Piece("EstanteriaLibros","Librero bajo del umbral "+side,new Vector3(side*1.60f,0,-3.84f),side*14f,new Vector3(.76f,.34f,.63f));
                Blocker("Librero",rail,new Vector3(0,1,0),new Vector3(1.56f,2,.4f));
                Garden(side<0 ? "Maceta_Izquierda" : "Maceta_Derecha","Ramo del umbral "+side,new Vector3(side*2.06f,.68f,-3.63f),.61f);
            }
            Garden("Hiedra_1","Hiedra de los volúmenes",new Vector3(-2.38f,2.22f,3.25f),.65f,-15);
            Garden("Hiedra_2","Hiedra junto al archivo",new Vector3(2.52f,2.55f,3.12f),.72f,18);
            Piece("RaicesArchivo","Filamentos del archivo activo",
                room.InverseTransformPoint(boxes.TransformPoint(new Vector3(0,2.10f,.13f))),22,new Vector3(1.45f,.89f,1));
            Piece("TaraceaCircular","Taracea de ceremonia",new Vector3(3.28f,0,-1.32f));
            var lectern=Piece("AtrilRegistro","Atril del registro",new Vector3(3.28f,.014f,-1.32f),14);
            Blocker("Pedestal",lectern,new Vector3(0,.29f,0),new Vector3(.83f,.58f,.56f));
            void ReadingSteps(Transform station, float z)
            {
                var foot = Furniture("Escabel","Escabel de " + station.name,Vector3.zero,0);
                foot.SetPositionAndRotation(station.TransformPoint(new Vector3(0,0,z)),station.rotation);
                // Seis huellas bajas llevan hasta el libro desde la altura real de los ojos.
                for (int i=0;i<6;i++)
                {
                    float depth=i==5?.60f:.145f;
                    float towards=-.70f+i*.102f+(depth-.145f)*.5f;
                    float height=.085f*(i+1);
                    Blocker("Huella " + (i+1),foot,new Vector3(0,height*.5f,towards),new Vector3(.50f+i*.025f,height,depth));
                }
            }
            ReadingSteps(table,-1.04f);
            ReadingSteps(lectern,-.94f);
            Group("Puesto de Lira",room).localPosition=new Vector3(-1.78f,0,.42f);
            var innerDoor=Piece("PuertaInterior","Puerta al claro",new Vector3(0,.01f,-4.03f),180);
            Blocker("Hojas y arco",innerDoor,new Vector3(0,1,-.14f),new Vector3(1.68f,2.15f,.36f));
            var inside=Group("Llegada desde el árbol",room);
            inside.localPosition=new Vector3(0,.04f,-1.68f);
            var outside=Group("Regreso al descansillo",room);
            outside.SetPositionAndRotation(threshold.position-threshold.forward*.86f+Vector3.up*.035f,Quaternion.Euler(0,threshold.eulerAngles.y+180,0));
            var enter=threshold.GetComponent<LibraryPassage>();
            if (!enter) enter=threshold.gameObject.AddComponent<LibraryPassage>();
            var handle=threshold.Find("Tirador de entrada");
            if (!handle) handle=Group("Tirador de entrada",threshold);
            handle.localPosition=new Vector3(0,.56f,-.27f);
            SetRef(enter,"point",handle); SetRef(enter,"arrival",inside); SetRef(enter,"director",director);
            SetString(enter,"persistentId","valdara.biblioteca.entrada");
            SetRef(enter,"leftLeaf",threshold.Find("Puerta izquierda")); SetRef(enter,"rightLeaf",threshold.Find("Puerta derecha"));
            var exit=innerDoor.gameObject.AddComponent<LibraryPassage>();
            var knob=Group("Tirador de salida",innerDoor);knob.localPosition=new Vector3(0,.55f,-.19f);
            SetRef(exit,"point",knob);SetRef(exit,"arrival",outside);SetRef(exit,"director",director);Set(exit,"exit",v=>v.boolValue=true);
            SetString(exit,"persistentId","valdara.biblioteca.salida");
            var zone=Group("Zona TER del archivo",room);
            var volume=zone.gameObject.AddComponent<BoxCollider>();volume.center=Vector3.up*1.5f;volume.size=new Vector3(13.4f,4.2f,9.2f);volume.isTrigger=true;
            var readingZone=zone.gameObject.AddComponent<CameraZone>();
            SetString(readingZone,"zoneId","valdara.biblioteca.archivo");
            Set(readingZone,"frameEntrance",v=>v.boolValue=true);
            SetFloat(readingZone,"entrancePitch",3f);
            void Inspect(Transform owner,string id,string label,string title,string body,Vector3 at,Vector3 stand)
            {
                var spot=Group(title,owner);spot.localPosition=at;
                var feet=Group("Lugar de lectura",owner);feet.localPosition=stand;
                feet.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane(spot.position-feet.position,Vector3.up));
                var read=spot.gameObject.AddComponent<InspectionPoint>();SetString(read,"persistentId","valdara.biblioteca."+id);
                SetString(read,"label",label);SetString(read,"title",title);SetString(read,"body",body);
                SetRef(read,"director",director);SetRef(read,"subject",spot);SetRef(read,"actorPoint",feet);var reach=Group("Punto al alcance del gato",spot);
                // El texto se lee al centro del libro, pero se ofrece desde su borde cercano.
                if (id=="copias") reach.localPosition=new Vector3(0,0,-.24f);
                if (id=="archivo") reach.localPosition=new Vector3(0,0,-.48f);
                SetRef(read,"point",reach);SetFloat(read,"lean",.08f);SetFloat(read,"fieldOfView",54);
            }
            Inspect(lug,"armario","el armario","Armario aislado","Cuatro apoyos de cerámica separan este armario de las raíces. Aquí se guardan las copias anteriores.",new Vector3(.12f,1.06f,-.47f),new Vector3(.15f,0,-1.10f));
            Inspect(table,"copias","las dos copias","Mesa de cotejo","Dos ejemplares y una carta esperan sobre la mesa. Hay sitio para comparar los renglones uno al lado del otro.",new Vector3(0,.80f,.02f),new Vector3(.02f,.522f,-1.04f));
            Inspect(boxes,"archivo","las fichas","Archivo de fichas","Las etiquetas marfil distinguen los cajones que siguen conectados a la raíz activa.",new Vector3(-.60f,1.075f,.018f),new Vector3(-.60f,0,-1.09f));
            Inspect(boxes,"caja","la caja de testigos","Caja de testigos","Una cinta violeta rodea el cofre. Su interior protege la procedencia de una ficha.",new Vector3(.73f,.84f,-.43f),new Vector3(.73f,0,-1.07f));
            Inspect(lectern,"atril","el cuaderno y la campanilla","Atril del registro","La campanilla descansa junto a un cuaderno abierto. La taracea deja lugar alrededor para los testigos.",new Vector3(0,.65f,-.01f),new Vector3(0,.522f,-.94f));
            ApplyReadingCarving(room);
            PrepareLibraryReading(room);
        }
    }
}
