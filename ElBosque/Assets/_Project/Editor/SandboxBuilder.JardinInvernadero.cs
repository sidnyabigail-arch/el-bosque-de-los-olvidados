using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Jardín/Aplicar solo el invernadero C05.03")]
        public static void ApplyGardenGreenhouse()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.name != GardenPassage.Garden) throw new InvalidOperationException("Abre JardinUltimo antes de aplicar el invernadero.");
            PrepareGardenGreenhouse(GameObject.Find("Mundo").transform,reuseMaterials:true);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void PrepareGardenGreenhouse(Transform world,bool reuseMaterials = false)
        {
            const string folder=Root+"/Art/Models/ExpedicionJardin/";
            var meshes=AssetDatabase.LoadAllAssetsAtPath(folder+"InstrumentosDeLuz.fbx")
                .Concat(AssetDatabase.LoadAllAssetsAtPath(folder+"GaleriaTallada.fbx")).OfType<Mesh>().ToDictionary(m=>m.name);
            foreach(var key in new[]{"Peana","Marco","Azogue","Copo","Flor","Hoja","RejaDeLaHoja","PretilMoldurado",
                "BancoDeTopes","AtrilDelArchivo","SoleraDeLosas","IndiceDeLaton","SurcosDelOtono"})
                if(!meshes.ContainsKey(key)) throw new InvalidOperationException("Falta la malla del instrumento: "+key);
            Transform house=world.Find("Invernadero");
            var cat=Object.FindAnyObjectByType<CatMotor>();
            var director=Object.FindAnyObjectByType<CameraDirector>();
            var saves=Object.FindAnyObjectByType<SaveSystem>();
            var database=GardenDatabase();
            if (!house || !cat || !director || !saves || !database)
                throw new InvalidOperationException("El invernadero necesita la expedición instalada en JardinUltimo.");
            const string roomName="Galería de los espejos", doorName="Picaporte del invernadero";
            Remove(world,roomName);
            Remove(house,doorName);
            var room=Group(roomName,world);
            room.localPosition=new Vector3(94f,0,0);
            var circuit=room.gameObject.AddComponent<GardenGreenhouse>();
            SetRef(circuit,"room",room);
            SetRef(circuit,"director",director); SetRef(circuit,"saves",saves); SetRef(circuit,"cat",cat);
            Material Surface(string key) => JMat(key,reuseMaterials);
            GameObject Kit(string name,Transform parent,Vector3 position,float yaw=0,float scale=1,bool shadows=true) =>
                JKit(name,parent,position,yaw,scale,shadows,reuseMaterials);
            Material bronze=Surface("Laton"), wood=Surface("MarcoInvernadero"), iron=Surface("Hierro");
            Material light=Surface("CristalLuz"), stone=Surface("LosaJardin");
            Material silver = reuseMaterials ? AssetDatabase.LoadAssetAtPath<Material>(MaterialFolder+"/Azogue del Jardín.mat") : null;
            if (!silver) silver = Mat("Azogue del Jardín",new Color(.52f,.78f,.79f),false);
            Transform At(Transform parent,string name,Vector3 point)
            {
                var child=Group(name,parent); child.localPosition=point; return child;
            }
            Transform Model(string key,Transform parent,Vector3 point,Material material)
            {
                var model=At(parent,key,point);
                model.gameObject.AddComponent<MeshFilter>().sharedMesh=meshes[key];
                model.gameObject.AddComponent<MeshRenderer>().sharedMaterial=material;
                return model;
            }
            void Furniture(string key,Vector3 basePoint,Vector3 boxSize,Material material,float middleHeight)
            {
                var work=Model(key,room,basePoint,material);
                var collider=work.gameObject.AddComponent<BoxCollider>();
                collider.size=boxSize;
                collider.center=Vector3.up*middleHeight;
            }
            void Station(Transform parent,string name,string id,Vector3 point)
            {
                var station=At(parent,name,point).gameObject.AddComponent<GardenGlassStation>();
                SetString(station,"persistentId",id);SetInt(station,"priority",5);SetRef(station,"circuit",circuit);
            }

            // El exterior usa la fachada original. El descansillo queda por delante de su collider macizo.
            var handle=At(house,doorName,new Vector3(0,.97f,-.18f));
            Station(handle,"Umbral de cristal",GardenGreenhouse.Entrance,Vector3.zero);
            var outside=At(handle,"Al pie de la escalera",new Vector3(0,-.93f,-1.46f));
            outside.localRotation=Quaternion.Euler(0,180,0);
            var landing=At(room,"Llegada al vestíbulo",new Vector3(0,.04f,-2.90f));
            SetRef(circuit,"entryLanding",landing);SetRef(circuit,"exitLanding",outside);

            // El mismo armazón y el mismo vidrio del exterior enmarcan la sala interior.
            var shell=At(room,"Nave de trabajo",new Vector3(0,-.77f,-4.62f));
            shell.localScale=new Vector3(2f,1.25f,1.38f);
            Kit("Invernadero",shell,Vector3.zero);
            var glass=Kit("Invernadero_Cristal",shell,Vector3.zero,shadows:false);
            glass.GetComponent<MeshRenderer>().sharedMaterial=Surface("Vidrio");
            Furniture("SoleraDeLosas",Vector3.zero,new Vector3(7.8f,.18f,9.2f),stone,-.09f);
            foreach (int s in new[]{-1,1})
            {
                Blocker("Pared del costado",room,new Vector3(s*3.8f,1.7f,0),new Vector3(.14f,4.2f,9.2f));
                Blocker("Testero",room,new Vector3(0,1.7f,s*4.50f),new Vector3(7.7f,4.2f,.14f));
                foreach (float z in new[]{-2.8f,.75f,3.68f})
                {
                    var pos=new Vector3(s*3.24f,0,z);
                    Kit("Maceta",room,pos,scale:1.1f);
                    Kit("Planta_Maceta",room,pos+Vector3.up*.47f,scale:1.1f,shadows:false);
                }
            }
            Station(room,"Tirador hacia el sendero",GardenGreenhouse.Exit,new Vector3(0,.69f,-4.24f));
            var zone=At(room,"Antesala y galería TER",Vector3.zero);
            var volume=zone.gameObject.AddComponent<BoxCollider>();
            volume.center=new Vector3(0,1.8f,0);volume.size=new Vector3(8.5f,4.8f,9.9f);volume.isTrigger=true;
            var ter=zone.gameObject.AddComponent<CameraZone>();
            SetString(ter,"zoneId",GardenGreenhouse.Zone);Set(ter,"frameEntrance",p=>p.boolValue=true);SetFloat(ter,"entrancePitch",7);
            JardinLight(room,"Reflejo del rosetón",new Vector3(0,2.7f,-1.8f),new Color(1,.82f,.60f),3.5f,8);
            JardinLight(room,"Luz del archivo",new Vector3(0,2.7f,2.8f),new Color(.69f,.85f,1),2.7f,6);
            void Mirror(string name,string id,string field,float x)
            {
                var foot=new Vector3(x,0,-1.28f);
                Model("Peana",room,foot,bronze);
                var pivot=At(room,name,foot+Vector3.up*1.02f);
                Model("Marco",pivot,Vector3.zero,bronze);
                Model("Azogue",pivot,Vector3.zero,silver);
                SetRef(circuit,field,pivot);
                Blocker(name+" (pie)",room,foot+Vector3.up*.23f,new Vector3(.48f,.46f,.48f));
                Station(room,"Manivela de "+name,id,foot+new Vector3(0,.66f,-.29f));
            }
            Mirror("Espejo del rosetón",GardenGreenhouse.West,"westMirror",-1.52f);
            Mirror("Espejo del cilindro",GardenGreenhouse.East,"eastMirror",1.52f);
            var emitter=new Vector3(-1.52f,1.02f,-3.83f);
            Kit("Farol_Pared",room,emitter+Vector3.up*.38f,180);
            Part(PrimitiveType.Sphere,"Lente del rosetón",room,emitter,Vector3.one*.20f,light);
            foreach (string field in new[]{"incoming","reflectedWest","reflectedEast"})
            {
                var beam=At(room,"Conducto iluminado "+field,Vector3.zero).gameObject.AddComponent<LineRenderer>();
                beam.useWorldSpace=false;beam.positionCount=2;beam.widthMultiplier=.038f;beam.numCapVertices=4;
                beam.receiveShadows=false;beam.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
                beam.sharedMaterial=light;
                SetRef(circuit,field,beam);
            }
            var receiver=new Vector3(1.52f,1.02f,1.95f);
            Model("Peana",room,new Vector3(receiver.x,0,receiver.z),bronze);
            var lens=Part(PrimitiveType.Sphere,"Lente encendida",room,receiver,new Vector3(.22f,.22f,.22f),light);
            var ring=Model("Marco",room,receiver,iron);
            ring.localScale=Vector3.one*.68f;
            SetRef(circuit,"receiverLight",lens);

            Furniture("BancoDeTopes",new Vector3(.07f,0,1.40f),new Vector3(1.35f,.54f,.69f),wood,.27f);
            var pivotSelector=At(room,"Índice del selector",new Vector3(-.20f,.57f,1.29f));
            Model("IndiceDeLaton",pivotSelector,Vector3.zero,bronze);
            SetRef(circuit,"pointer",pivotSelector);
            for (int i=0;i<3;i++)
            {
                float yaw=-65+i*65;
                var pos=pivotSelector.localPosition+Quaternion.Euler(0,yaw,0)*Vector3.forward*.252f;
                var sign=Model(new[]{"Flor","Hoja","Copo"}[i],room,pos,Surface(i==1 ? "Oro" : "Laton"));
                sign.localScale=Vector3.one*.53f;
            }
            Station(room,"Manecilla estacional",GardenGreenhouse.Selector,new Vector3(-.42f,.64f,1.07f));
            Model("SurcosDelOtono",room,new Vector3(.40f,.551f,1.39f),Surface("Oro"));

            // Encuadre INS por inspección (R6): primera persona desde los ojos del gato, pero cada pieza fija cuánto se inclina
            // (lean), su campo de visión, cuánto se puede girar la mirada y hacia qué punto mira (frame). Con frame algo a un
            // lado del objeto, este queda en la mitad izquierda de la imagen, libre del cuadro de texto de la derecha.
            InspectionPoint Read(string name,string id,string flag,string title,string body,Vector3 where,Vector3 feet,
                float lean=0,float fov=45,float yaw=25,Vector2? pitch=null,Vector3? frame=null)
            {
                var point=At(room,name,where);
                var stand=At(room,"Lugar para "+name,feet);
                var look=frame.HasValue ? At(point,"Encuadre INS",frame.Value-where) : point;
                stand.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane(look.position-stand.position,Vector3.up));
                var inspect=point.gameObject.AddComponent<InspectionPoint>();
                SetString(inspect,"persistentId",id);SetString(inspect,"label",name);SetString(inspect,"title",title);SetString(inspect,"body",body);
                SetString(inspect,"requiredFlag",flag);SetInt(inspect,"priority",5);
                SetRef(inspect,"director",director);SetRef(inspect,"actorPoint",stand);SetRef(inspect,"subject",look);
                SetFloat(inspect,"readSeconds",.45f);
                SetFloat(inspect,"lean",lean);SetFloat(inspect,"fieldOfView",fov);SetFloat(inspect,"yawLimit",yaw);
                Set(inspect,"pitchLimits",p=>p.vector2Value=pitch ?? new Vector2(-15,20));
                return inspect;
            }
            // El desgaste se ve: placa del tope en el canto del banco, inclinada hacia el gato. Flor y copo con pátina; la hoja
            // pulida con los tres arañazos. En primera persona se lee de frente (la superficie de la mesa quedaba a ras de ojo).
            var plate=At(room,"Placa del tope",new Vector3(.34f,.48f,1.02f));
            plate.localRotation=Quaternion.Euler(30,0,0);
            Part(PrimitiveType.Cube,"Chapa de latón",plate,Vector3.zero,new Vector3(.332f,.119f,.012f),bronze);
            var wearPatch=Part(PrimitiveType.Quad,"Grabado de las estaciones",plate,new Vector3(0,0,-.0066f),
                new Vector3(.32f,.107f,1f),WearPatchMaterial());
            Read("el tope pulido",GardenGreenhouse.Wear,GardenFawnInvestigation.Conduit,"Una estación gastada",
                "La flor y el copo conservan toda su pátina. Tres arañazos de la manecilla llegan a la hoja caída; el latón brilla en esa única posición.",
                new Vector3(.47f,.61f,1.30f),new Vector3(.52f,.01f,.70f),lean:.05f,fov:63,yaw:16,pitch:new Vector2(-12,14),
                frame:new Vector3(.36f,.503f,1.02f));
            var playerMesh=AssetDatabase.LoadAllAssetsAtPath(folder+"EcoDeLaFuente.fbx").OfType<Mesh>().First(m=>m.name=="Cilindro");
            var disk=At(room,"Cilindro del pedido original",new Vector3(-2.14f,.73f,1.69f));
            disk.gameObject.AddComponent<MeshFilter>().sharedMesh=playerMesh;
            disk.gameObject.AddComponent<MeshRenderer>().sharedMaterial=AssetDatabase.LoadAssetAtPath<Material>(folder+"Pigmentos del cilindro.mat");
            Furniture("AtrilDelArchivo",new Vector3(-2.14f,0,1.69f),new Vector3(.83f,.56f,.65f),wood,.28f);
            var lampFoot=Model("Peana",room,new Vector3(-2.46f,.56f,1.82f),iron);
            lampFoot.localScale=Vector3.one*.52f;
            var hood=Model("Marco",room,new Vector3(-2.46f,.95f,1.82f),bronze);
            hood.localScale=Vector3.one*.36f;
            var lamp=At(room,"Piloto del cilindro",new Vector3(-2.46f,.95f,1.79f));
            Part(PrimitiveType.Sphere,"Ópalo iluminado",lamp,Vector3.zero,new Vector3(.19f,.19f,.12f),light);
            JardinLight(lamp,"Luz sobre el registro",Vector3.down*.04f,new Color(1,.79f,.39f),1.9f,1.5f);
            lamp.gameObject.SetActive(false);
            SetRef(circuit,"archiveLamp",lamp.gameObject);
            var record=Read("el cilindro de la Guardiana",GardenGreenhouse.Record,GardenGreenhouse.Lit,"Dos voces bajo el mismo sello",
                "Guardiana: «Quiero guardar esta tarde para que su familia pueda recordarla». Campanero: «Una vuelta, cuando ellos lo pidan». Otra mano añadió al surco: «Repetir sin interrupción».",
                new Vector3(-2.14f,.77f,1.51f),new Vector3(-2.14f,.01f,.91f),fov:62,yaw:18,pitch:new Vector2(-12,16),
                frame:new Vector3(-2.045f,.745f,1.51f));
            var evidence=Evidence("PeticionDelInvernadero","jardin_peticion_guardiana","La petición de la Guardiana",
                "El cilindro de la familia conserva la petición original y la orden posterior de repetir el recuerdo para siempre.",Provenance.ProtectedAnchor);
            if (!database.Evidence.Contains(evidence)) {database.Evidence.Add(evidence);EditorUtility.SetDirty(database);}
            SetRef(record,"evidence",evidence);SetString(record,"evidenceWhere","Cilindro sellado del invernadero");
            UnityEventTools.AddPersistentListener(record.FirstReadClosed,circuit.ReadRecord);

            var gate=At(room,"Reja del altar",new Vector3(0,0,3));
            SetRef(circuit,"gate",gate);
            Model("RejaDeLaHoja",gate,Vector3.zero,GateMetal(bronze));
            Blocker("Paso cerrado",gate,new Vector3(0,.84f,0),new Vector3(2.21f,1.68f,.12f));
            foreach(int s in new[]{-1,1})
                Furniture("PretilMoldurado",new Vector3(s*2.44f,0,3),new Vector3(2.74f,.80f,.20f),stone,.4f);
            Model("Peana",room,new Vector3(0,0,3.93f),bronze);
            Kit("Invernadero_Cristal_Grande",room,new Vector3(0,.78f,3.93f),scale:.28f,shadows:false);
            var altar=Read("el sello del altar",GardenGreenhouse.Altar,GardenGreenhouse.Record,"Las sujeciones de la terraza",
                "Tres nervaduras parten del engaste y vuelven hacia la terraza. La Guardiana sigue atada a la orden que escuchaste en el cilindro.",
                new Vector3(0,.75f,3.83f),new Vector3(0,.01f,3.37f),fov:50,yaw:18,pitch:new Vector2(-8,18),
                frame:new Vector3(.10f,.80f,3.83f));
            UnityEventTools.AddPersistentListener(altar.FirstReadClosed,circuit.ReadAltar);

            // Respuesta al inspeccionar: el cilindro da su vuelta con sonido y el parche pulido destella (movimiento reducido: no).
            var feedback=room.gameObject.AddComponent<GardenGlassFeedback>();
            SetRef(feedback,"director",director);SetRef(feedback,"cylinder",disk);SetRef(feedback,"wearPatch",wearPatch.GetComponent<MeshRenderer>());
        }

        const string GlassFolder=Root+"/Art/Models/ExpedicionJardin";

        /// <summary>Grabado de la placa del tope (Art/JardinUltimo/expedicion/generar_desgaste_tope.py).</summary>
        static Material WearPatchMaterial()
        {
            const string texturePath=GlassFolder+"/DesgasteDelTope.png", path=JardinMaterialFolder+"/Desgaste del tope.mat";
            AssetDatabase.ImportAsset(texturePath);
            var texture=AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath);
            if (!texture) throw new InvalidOperationException("Falta "+texturePath+": python3 -I Art/JardinUltimo/expedicion/generar_desgaste_tope.py");
            if (AssetImporter.GetAtPath(texturePath) is TextureImporter importer && importer.wrapMode!=TextureWrapMode.Clamp)
            {
                importer.wrapMode=TextureWrapMode.Clamp; importer.mipmapEnabled=true;
                importer.SaveAndReimport();
                texture=AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath);
            }
            var material=AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!material)
            {
                material=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                AssetDatabase.CreateAsset(material,path);
            }
            material.SetTexture("_BaseMap",texture);
            material.SetColor("_BaseColor",new Color(.86f,.82f,.78f,1f));
            // Opaco (una versión anterior del mismo material era una calcomanía transparente).
            material.SetFloat("_Surface",0f);
            material.SetFloat("_SrcBlend",(float)UnityEngine.Rendering.BlendMode.One);
            material.SetFloat("_DstBlend",(float)UnityEngine.Rendering.BlendMode.Zero);
            material.SetFloat("_ZWrite",1f);
            material.DisableKeyword("_SURFACE_TYPE_TRANSPARENT");
            material.renderQueue=-1;
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>Bronce envejecido de la reja: el latón del resto, más oscuro, para que se recorte sobre el cristal anaranjado.</summary>
        static Material GateMetal(Material brass)
        {
            const string path=JardinMaterialFolder+"/Reja del invernadero.mat";
            var material=AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!material)
            {
                material=new Material(brass);
                AssetDatabase.CreateAsset(material,path);
            }
            else material.CopyPropertiesFromMaterial(brass);
            Color tone=brass.GetColor("_BaseColor");
            material.SetColor("_BaseColor",new Color(tone.r*.52f,tone.g*.46f,tone.b*.5f,1f));
            EditorUtility.SetDirty(material);
            return material;
        }
    }
}
