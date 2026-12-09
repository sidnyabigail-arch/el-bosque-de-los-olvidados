using System;
using System.Linq;
using System.Collections.Generic;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Regiones.Cumbres;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Cumbres del Eco/Aplicar el interior de Nara y su corredor")]
        public static void ApplyNaraTower()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.name!="CumbresEco" || Application.isPlaying) throw new InvalidOperationException("Abre CumbresEco en edición.");
            var world=scene.GetRootGameObjects().Single(o=>o.name=="Mundo").transform;
            PrepareNaraTower(world);
            EditorSceneManager.MarkSceneDirty(scene);
        }
        static AnimationClip NaraSetTableClip(Transform nara)
        {
            const string path=Root+"/Art/Animations/Nara/PrepararLasTazas.anim";
            var clip=AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
            if(!clip) { clip=new AnimationClip { name="PrepararLasTazas",frameRate=30 }; AssetDatabase.CreateAsset(clip,path); }
            void Bend(string boneName,Vector3 restOffset,Vector3 reach,Vector3 release)
            {
                var bone=nara.GetComponentsInChildren<Transform>(true).First(t=>t.name==boneName);
                string relative=AnimationUtility.CalculateTransformPath(bone,nara);
                Quaternion rest=bone.localRotation;
                Quaternion[] pose={rest,rest*Quaternion.Euler(restOffset),rest*Quaternion.Euler(reach),rest*Quaternion.Euler(release),rest};
                float[] times={0,.26f,.68f,1.16f,1.76f};
                string[] components={"x","y","z","w"};
                for(int k=0;k<4;k++)
                {
                    var frames=new Keyframe[times.Length];
                    for(int i=0;i<times.Length;i++)frames[i]=new Keyframe(times[i],pose[i][k]);
                    var binding=EditorCurveBinding.FloatCurve(relative,typeof(Transform),"m_LocalRotation."+components[k]);
                    AnimationUtility.SetEditorCurve(clip,binding,new AnimationCurve(frames));
                }
            }
            // El bastón queda en la mano derecha. La izquierda se adelanta para arrimar la taza y se recoge.
            Bend("LeftArm",new Vector3(-3,1,4),new Vector3(16,12,-27),new Vector3(11,7,-19));
            Bend("LeftForeArm",new Vector3(0,1,-4),new Vector3(4,0,29),new Vector3(1,0,18));
            Bend("LeftHand",Vector3.zero,new Vector3(5,-5,3),new Vector3(-4,3,-3));
            Bend("Neck",Vector3.zero,new Vector3(5,-6,0),new Vector3(3,-4,0));
            clip.EnsureQuaternionContinuity();
            EditorUtility.SetDirty(clip);
            return clip;
        }
        static void PrepareNaraTower(Transform world)
        {
            const string kitPath=Root+"/Art/Models/EstanciaDeNara.fbx";
            var kit=AssetDatabase.LoadAssetAtPath<GameObject>(kitPath);
            if(!kit) throw new InvalidOperationException("Falta el kit de la estancia de Nara.");
            var meshes=kit.GetComponentsInChildren<MeshFilter>(true).ToDictionary(f=>f.sharedMesh.name);
            const string roomName="Estancia de la campanera y umbral exterior";
            Remove(world,roomName);
            var room=Group(roomName,world);
            room.localPosition=new Vector3(110f,3.98f,30f);
            var tower=room.gameObject.AddComponent<NaraTower>();
            var cat=Object.FindAnyObjectByType<CatMotor>();
            var director=Object.FindAnyObjectByType<CameraDirector>();
            var saves=Object.FindAnyObjectByType<SaveSystem>();
            SetRef(tower,"cat",cat);SetRef(tower,"director",director);SetRef(tower,"saves",saves);
            var database=GardenDatabase();SetRef(tower,"database",database);
            var record=Evidence("TestimonioDeDespedida",NaraTower.Farewell,"Testimonio de Despedida",
                "La campanera de la torre entregó su placa sellada. Las firmas de los testigos del bosque y de la campanilla coinciden con las de la placa.",Provenance.ProtectedAnchor);
            if(!database.Evidence.Contains(record)){database.Evidence.Add(record); EditorUtility.SetDirty(database);}
            SetRef(tower,"farewell",record);
            var materials=new Dictionary<Material,Material>();
            Material Paint(Material src)
            {
                if (materials.TryGetValue(src,out var cached))return cached;
                bool lit=src.name.Contains("miel");
                var mat=Mat("Torre de Nara "+src.name,src.color,lit);
                materials.Add(src,mat);return mat;
            }
            Transform Point(string name,Vector3 local)
            {
                var t=Group(name,room);t.localPosition=local;return t;
            }
            Transform Model(string key,Vector3 local,float yaw=0)
            {
                var f=meshes[key];var t=Point(key,local);t.localRotation=Quaternion.Euler(0,yaw,0);
                t.gameObject.AddComponent<MeshFilter>().sharedMesh=f.sharedMesh;
                t.gameObject.AddComponent<MeshRenderer>().sharedMaterials=f.GetComponent<MeshRenderer>().sharedMaterials.Select(Paint).ToArray();return t;
            }
            void Use(TowerAction action,Vector3 pos,string label,int index=0)
            {
                var s=Point(label,pos).gameObject.AddComponent<TowerStation>();
                SetRef(s,"tower",tower);SetInt(s,"index",index);SetInt(s,"priority",7);SetString(s,"persistentId","cumbres.torre."+action+"."+index);
                Set(s,"action",p=>p.enumValueIndex=(int)action);
            }
            Transform Ground(string key,float x,float z) => Model(key,new Vector3(x,0,z));
            void Floor(float x,float z)
            {
                Ground("LosasDelTaller",x,z);
                Blocker("Apoyo de las losas",room,new Vector3(x,-.105f,z),new Vector3(2,.20f,2));
            }
            void Wall(float x,float z,float yaw)
            {
                var wall=Model("MuroDeCanteria",new Vector3(x,0,z),yaw);
                Blocker("Espesor de la cantería",wall,new Vector3(0,1.49f,0),new Vector3(2,2.98f,.28f));
            }
            for(int x=-3;x<=3;x+=2)for(int z=-2;z<=2;z+=2)Floor(x,z);
            for(int z=-2;z<=2;z+=2)
            {
                Wall(-4,z,90);
                if(z!=0)Wall(4,z,90);
            }
            for(int x=-3;x<=3;x+=2) { Wall(x,3,0); if(Mathf.Abs(x)>1)Wall(x,-3,0); }
            Ground("ArcoDelUmbral",0,-3);
            Blocker("Umbral de regreso",room,new Vector3(0,1,-3.2f),new Vector3(4,2,.20f));
            var region=CumbresLeerPlano();var frame=region.estaciones.Single(p=>p.id=="quicio_torre").mundo;
            var trailhead=region.estaciones.Single(p=>p.id=="inicio").mundo;
            var routeHome=Point("Señal junto al camino de la Aldea Sumergida",room.InverseTransformPoint(trailhead+new Vector3(-.50f,0,.10f)));
            PutRegionPassage(routeHome,"cumbres.desde_aldea","Regresar al risco de la Aldea Sumergida","AldeaSumergida",
                             "sumergida.ruta_cumbres","cumbres_llegada","sumergida_ruta_cotejada",
                             "La placa del Barquero muestra el paso del risco.","cumbres_llegada",trailhead+Vector3.up*.04f);
            var valleyPost=Point("Sendero de regreso a Valdara",new Vector3(2.65f,0,-2.40f));
            PutRegionPassage(valleyPost,"cumbres.paso_a_valdara","Seguir el sendero sur hasta Valdara",
                             "Valdara","valdara.regreso_desde_mirador",NaraTower.Returned,"","",
                             "cumbres_llegada",room.TransformPoint(new Vector3(2.25f,.04f,-1.72f)));
            SetString(saves,"fileName","valdara_guardado.json");
            SetString(saves,"standaloneFile","cumbres_eco.json");
            SetString(saves,"campaignFlag","cumbres_llegada");
            SetString(saves,"legacyScene","Valdara");
            var outside=Point("De vuelta en el pórtico",room.InverseTransformPoint(frame+new Vector3(-.2f,.055f,-.62f)));
            outside.rotation=Quaternion.Euler(0,190,0);
            SetRef(tower,"threshold",outside);
            Use(TowerAction.Enter,room.InverseTransformPoint(frame+new Vector3(0,.55f,-.05f)),"Picaporte interior de la torre");
            var landing=Point("Umbral interior",new Vector3(0,.04f,-2.40f));
            SetRef(tower,"indoorLanding",landing);Use(TowerAction.Exit,new Vector3(0,.65f,-3.03f),"Tirador del pórtico");
            void Zone(string name,Vector3 point,Vector3 size,float yaw)
            {
                var t=Point(name,point);var b=t.gameObject.AddComponent<BoxCollider>();b.isTrigger=true;b.size=size;
                var c=t.gameObject.AddComponent<CameraZone>();SetString(c,"zoneId","cumbres."+name);
                Set(c,"frameEntrance",p=>p.boolValue=true);SetFloat(c,"entrancePitch",8f);t.localRotation=Quaternion.Euler(0,yaw,0);
            }
            Zone("Vestíbulo",new Vector3(0,1.6f,0),new Vector3(8.35f,4,6.35f),0);
            void Lantern(Vector3 point)
            {
                var light=Point("Luz de ventana",point).gameObject.AddComponent<Light>();
                light.type=LightType.Point;light.color=new Color(1,.72f,.35f);light.range=4.7f;light.intensity=1.45f;light.shadows=LightShadows.None;
            }
            foreach(float x in new[]{-2.9f,2.1f})
            {
                Model("VentanalDeNara",new Vector3(x,1.04f,2.82f));
                Lantern(new Vector3(x,1.68f,2.15f));
            }
            Model("VentanalDeNara",new Vector3(-3.80f,1.1f,.35f),90);
            var table=Ground("MesaDeLasDosTazas",-1.42f,.70f);
            Blocker("Mesa de Nara",table,new Vector3(0,.38f,0),new Vector3(1.59f,.76f,.8f));
            Ground("SillaDeNara",-1.42f,1.55f);
            Model("SillaDeNara",new Vector3(-1.42f,0,-.08f),180);
            var cup = Model("TazaDelTaller",new Vector3(-2.00f,.812f,.69f));
            SetRef(tower,"cup",cup);
            Model("TazaDelTaller",new Vector3(-1.02f,.812f,.69f));
            var chair=Point("Lugar de Nara en la mesa",new Vector3(-2.38f,0,.95f));SetRef(tower,"chair",chair);
            var nara=Point("Nara",chair.localPosition);nara.localRotation=Quaternion.Euler(0,116,0);
            NpcModel(nara,"Nara"); AnimateNpc(nara,"Nara",Object.FindAnyObjectByType<DialogueRunner>());
            SetRef(tower,"nara",nara);
            var runner=Object.FindAnyObjectByType<DialogueRunner>();
            var framing=AddCutscene(room,"Conversaciones de la campanera","",new CutsceneScript(),
                                    runner,cat.transform,"",Array.Empty<string>(),null,0,0);
            Set(framing,"skippable",field=>field.boolValue=false);
            SetRef(tower,"framing",framing);SetRef(tower,"dialogue",runner);
            var stage=nara.gameObject.AddComponent<DialogueStage>();
            SetRef(stage,"puestoIzquierdo",Point("Vista sobre el banco",new Vector3(.35f,1.22f,-1.30f)));
            SetRef(stage,"puestoDerecho",Point("Vista al pie de la mesa",new Vector3(-2.46f,1.25f,-1.38f)));
            SetRef(tower,"greeting",SimpleDialogue("Nara_ElSaludo",
                Line("Nara","Alma, te he dicho que no vuelvas con las patas llenas de barro."),
                Line("Protagonista","No soy Alma. Soy su hijo."),
                Line("Nara","Esa campanilla… ¿qué más llevas ahí?")));
            SetRef(tower,"reunion",SimpleDialogue("Nara_LasDosTazas",
                Line("Nara","Es su letra en el reverso de la foto. Mi hija todavía…"),
                Line("Protagonista","Está viva. He venido a buscarte."),
                Line("Nara","Entonces encontró un lugar donde vivir.")));
            SetRef(tower,"supporting",SimpleDialogue("Nara_ElApoyo",
                Line("Nara","Creí que podría arreglarlo antes de que Alma creciera. Después seguí diciéndome que solo faltaba un poco más."),
                Line("Nara","Sujeta la abrazadera. Ahí. Ahora puedo acompañarte dentro del bosque.")));
            SetRef(tower,"galleryStory",SimpleDialogue("Nara_ElEscondite",
                Line("Nara","Tu madre escondía una taza para retrasar la hora de dormir."),
                Line("Protagonista","En casa también tarda mucho en juntarlas."),
                Line("Nara","Así que todavía lo hace.")));
            SetRef(tower,"crossingStory",SimpleDialogue("Nara_ElSendero",
                Line("Protagonista","He visto el otro cielo. Desde allí también se puede volver."),
                Line("Nara","El camino funciona. Lo que aún no hemos arreglado es lo que depende de mí.")));
            SetRef(tower,"galleryCorner",Point("Descanso en la galería",new Vector3(4.65f,0,.12f)));
            SetRef(tower,"setTable",NaraSetTableClip(nara));
            Transform Bone(string name) => nara.GetComponentsInChildren<Transform>(true).Single(t=>t.name==name);
            SetRef(tower,"upperArm",Bone("LeftArm"));
            SetRef(tower,"forearm",Bone("LeftForeArm"));
            SetRef(tower,"hand",Bone("LeftHand"));
            Use(TowerAction.Table,new Vector3(-.55f,.72f,.64f),"Conversación de las dos tazas");
            var photo=Model("MarcoDelRetrato",new Vector3(-3.77f,1.15f,-1.23f),90);
            var portrait=Mat("Fotografía de Alma y Nara en la torre",Color.white);
            var image=AssetDatabase.LoadAssetAtPath<Texture2D>(Root+"/Art/Comic/Apertura/p3_6.png");
            if(!image) throw new InvalidOperationException("Falta la fotografía que venía en la carta.");
            portrait.SetTexture("_BaseMap",image);EditorUtility.SetDirty(portrait);
            var letterPhoto=database.FindEvidence("foto_alma_nara");
            if(!letterPhoto) throw new InvalidOperationException("Falta la prueba de la carta en el catálogo.");
            SetRef(letterPhoto,"illustration",image);EditorUtility.SetDirty(letterPhoto);
            var picture=Part(PrimitiveType.Quad,"La torre de la carta",photo,Vector3.back*.045f,new Vector3(.64f,.45f,1),portrait);
            Use(TowerAction.FamilyPhoto,photo.localPosition+Vector3.right*.14f,"El retrato de Alma en la torre");
            Model("Conservas",new Vector3(-3.27f,.81f,.30f),75);
            Model("MesaDeLasDosTazas",new Vector3(-3.35f,0,.27f),90);
            Use(TowerAction.Pantry,new Vector3(-3.05f,.77f,.23f),"Registro de suministros");
            var ext=world.GetComponentsInChildren<MeshFilter>(true)
                .Where(f=>f.sharedMesh && !f.transform.IsChildOf(room))
                .GroupBy(f=>f.sharedMesh.name)
                .ToDictionary(g=>g.Key,g=>new CuModelo {mesh=g.First().sharedMesh,
                    materiales=g.First().GetComponent<MeshRenderer>().sharedMaterials});
            void LocalPiece(string id,Vector3 point,float scale)
            {
                var prop=ext[id].Colocar(room,id,room.TransformPoint(point),0);
                prop.transform.localScale=Vector3.one*scale;
            }
            LocalPiece("Maceta_De_Altura",new Vector3(-3.36f,0,1.73f),.7f);
            LocalPiece("Cojin_De_Flores",new Vector3(-3.36f,.45f,1.73f),.32f);
            for(int i=0;i<2;i++)
            {
                var bench=Ground("MesaDeLasDosTazas",1.11f+1.59f*i,1.9f);
                Blocker("Banco de trabajo",bench,new Vector3(0,.38f,0),new Vector3(1.55f,.76f,.78f));
            }
            var tabletModels=new Transform[3];var marks=new Transform[3];string[] names={"TablaOndas","TablaEspiral","TablaArcos"};
            for(int i=0;i<3;i++)
            {
                float x=.73f+i*1.0f;
                tabletModels[i]=Model(names[i],new Vector3(x,.82f,1.70f));
                Use(TowerAction.Plaque,new Vector3(x,.96f,1.41f),"Tablilla en el banco "+i,i);
                float targetX=-1.5f+i*.95f;
                marks[i]=Point("Engaste del mapa "+i,new Vector3(targetX,1.02f,2.80f));
                var frameModel=Model("MarcoDelRetrato",marks[i].localPosition+Vector3.up*.22f);
                frameModel.localScale=new Vector3(.66f,.8f,.8f);
                Use(TowerAction.Slot,new Vector3(targetX,1.12f,2.58f),"Inscripción del mapa "+i,i);
            }
            SetRefs(tower,"tablets",tabletModels);SetRefs(tower,"footprints",marks);
            var showPhoto=Model("MarcoDelRetrato",new Vector3(-1.43f,.96f,.68f));showPhoto.localScale=Vector3.one*.46f;
            Part(PrimitiveType.Quad,"Fotografía de la carta",showPhoto,Vector3.back*.045f,new Vector3(.64f,.45f,1),picture.GetComponent<Renderer>().sharedMaterial);
            SetRef(tower,"photoOnTable",showPhoto.gameObject);
            var mini=ext["Campana_De_La_Torre"].Colocar(room,"Campanilla del viaje",room.TransformPoint(new Vector3(-1.1f,.94f,.7f)),0);
            mini.transform.localScale=Vector3.one*.105f;SetRef(tower,"bellOnTable",mini);
            Model("SoportePortatil",new Vector3(2.69f,.81f,1.91f));
            Use(TowerAction.Lantern,new Vector3(2.98f,.78f,1.54f),"El soporte de la campanera");
            SetRef(tower,"workbench",Point("Puesto ante las tablillas",new Vector3(.48f,0,.20f)));
            // Una única plataforma continua: taller, galería y mirador. La puerta ocupa todo el paso útil.
            Model("ArcoDelUmbral",new Vector3(3.95f,0,0),90);
            for(int x=5;x<=17;x+=2)Floor(x,0);
            for(int x=5;x<=11;x+=2)foreach(int side in new[]{-1,1})Wall(x,side*1f,0);
            for(int x=13;x<=17;x+=2)foreach(int side in new[]{-1,1})
            {
                var parapet=Model("MuroDeCanteria",new Vector3(x,0,side*1f));parapet.localScale=new Vector3(1,.22f,1);
                Blocker("Pretil exterior",parapet,new Vector3(0,1.4f,0),new Vector3(2,2.8f,.29f));
            }
            Blocker("Borde del mirador",room,new Vector3(18,1,0),new Vector3(.18f,2,2));
            SetRef(tower,"innerSide",Point("Mecanismo del pacto",new Vector3(9.58f,.3f,0)));
            SetRef(tower,"outside",Point("Mirador al otro lado",new Vector3(15.82f,0,0)));
            SetRef(tower,"companionShelter",Point("Lugar seguro de Nara",new Vector3(7.5f,0,.62f)));
            Use(TowerAction.Gallery,new Vector3(6.3f,.57f,.55f),"Nara y el sendero");
            var key=Model("SoportePortatil",new Vector3(8.64f,.55f,.72f));SetRef(tower,"installedKey",key.gameObject);
            Use(TowerAction.Key,new Vector3(8.34f,.60f,.71f),"Cerradura del Barquero");
            var sockets=new GameObject[3];
            for(int i=0;i<3;i++)
            {
                float x=8.8f+.68f*i;
                sockets[i]=Model(names[i],new Vector3(x,.58f,-.72f),180).gameObject;
                var socket=Model("MarcoDelRetrato",new Vector3(x,.80f,-.81f),180);socket.localScale=Vector3.one*.65f;
                Use(TowerAction.Socket,new Vector3(x,.7f,-.59f),"Receptáculo exterior "+i,i);
            }
            SetRefs(tower,"socketMarks",sockets);
            Use(TowerAction.Bell,new Vector3(10.9f,.55f,.63f),"Llamador de la galería");
            var door=Model("MuroDeCanteria",new Vector3(12,0,0),90);
            Blocker("Cierre del corredor",door,new Vector3(0,1.2f,0),new Vector3(2.04f,2.4f,.28f));
            SetRef(tower,"gate",door);
            Use(TowerAction.Lookout,new Vector3(16.72f,.68f,.60f),"Hito del lado exterior");
            Use(TowerAction.Return,new Vector3(7.34f,.70f,.52f),"El poste del lado interior");
            for (int i=0;i<2;i++)
            {
                var trigger=Point(i==0 ? "Paso interior del umbral" : "Paso exterior del umbral",new Vector3(i==0?11.4f:12.7f,1,0));
                var volume=trigger.gameObject.AddComponent<BoxCollider>();volume.size=new Vector3(.42f,2.3f,2);volume.isTrigger=true;
                var boundary=trigger.gameObject.AddComponent<TowerBoundary>();SetRef(boundary,"saves",saves);
                Set(boundary,"exterior",p=>p.boolValue=i==1);
            }
            Zone("Mirador",new Vector3(15,1.37f,0),new Vector3(2.1f,3.2f,6.0f),90);
            for(int i=0;i<7;i++) LocalPiece(i%2==0?"Pino_De_Risco":"Pino_Joven",new Vector3(14+i%3*2.18f,-1.6f,(i%2==0?1:-1)*(3.1f+.32f*i)),.76f);
        }
    }
}
