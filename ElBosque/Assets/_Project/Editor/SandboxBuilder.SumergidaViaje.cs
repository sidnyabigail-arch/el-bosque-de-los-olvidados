using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object=UnityEngine.Object;
using Quest=ElBosque.Mission.FloodedVillage;
using Act=ElBosque.Mission.FloodedStation.Use;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Aldea Sumergida/Aplicar recorrido del lago")]
        public static void ApplyFloodedVillageJourney()
        {
            var active=SceneManager.GetActiveScene();
            if (Application.isPlaying || (active.name!="Valdara" && active.name!="AldeaSumergida"))
                throw new InvalidOperationException("Abre la Aldea Sumergida o Valdara en edición.");
            PrepareFloodedVillage(active.GetRootGameObjects().Single(o=>o.name=="Mundo").transform,active.name=="Valdara");
            EditorSceneManager.MarkSceneDirty(active);
        }

        static Transform LakeActor(Transform parent, string name)
        {
            string folder = "Assets/_Project/Art/Models/PersonajesDelLago/" + name;
            string path = folder + "/" + name + ".fbx";
            var importer = AssetImporter.GetAtPath(path) as ModelImporter;
            if (!importer) throw new InvalidOperationException("Falta el modelo animable de Tripo en " + path);
            bool IsAction(string imported, string action) => imported == action || imported.EndsWith("|"+action, StringComparison.Ordinal);
            var planned = importer.defaultClipAnimations.Where(c => IsAction(c.takeName,"Reposo") || IsAction(c.takeName,"Alivio")).ToArray();
            if (planned.Length==0) throw new InvalidOperationException("El modelo no contiene el reposo verificado: "+name);
            foreach (var c in planned)
            {
                c.name = IsAction(c.takeName,"Reposo") ? "Reposo" : "Alivio";
                c.loopTime = c.name=="Reposo";
            }
            if (!importer.importAnimation || importer.animationType!=ModelImporterAnimationType.Generic ||
                importer.optimizeGameObjects || !importer.clipAnimations.Select(c=>c.name+":"+c.loopTime).SequenceEqual(planned.Select(c=>c.name+":"+c.loopTime)))
            {
                importer.importAnimation=true;
                importer.animationType=ModelImporterAnimationType.Generic;
                importer.avatarSetup=ModelImporterAvatarSetup.CreateFromThisModel;
                importer.optimizeGameObjects=false;
                importer.importCameras=false; importer.importLights=false;
                importer.clipAnimations=planned;
                importer.SaveAndReimport();
            }
            string materialPath=folder+"/"+name+".mat";
            var material=AssetDatabase.LoadAssetAtPath<Material>(materialPath);
            if (!material)
            {
                material=new Material(Shader.Find("ElBosque/DibujoPersonaje"));
                AssetDatabase.CreateAsset(material,materialPath);
            }
            var atlas=AssetDatabase.LoadAssetAtPath<Texture2D>(folder+"/texturas/Color.png");
            if (!atlas) throw new InvalidOperationException("Falta el atlas UV de Tripo: "+name);
            material.SetTexture("_BaseMap",atlas);EditorUtility.SetDirty(material);
            string controllerPath=folder+"/"+name+".controller";
            var controller=AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>(controllerPath);
            if (!controller) controller=UnityEditor.Animations.AnimatorController.CreateAnimatorControllerAtPath(controllerPath);
            var states=controller.layers[0].stateMachine;
            foreach(var clip in AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().Where(c=>c.name=="Reposo" || c.name=="Alivio").OrderBy(c=>c.name=="Reposo" ? 0 : 1))
            {
                var state=states.states.Select(t=>t.state).FirstOrDefault(t=>t.name==clip.name);
                if(!state) state=states.AddState(clip.name);
                state.motion=clip;
                if (clip.name=="Reposo") states.defaultState=state;
            }
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(path);
            var actor=(GameObject)PrefabUtility.InstantiatePrefab(prefab,parent);
            actor.transform.localPosition=Vector3.zero;actor.transform.localRotation=Quaternion.identity;
            actor.transform.localScale=Vector3.one;
            foreach (var surface in actor.GetComponentsInChildren<Renderer>(true)) surface.sharedMaterial=material;
            var animator=actor.GetComponent<Animator>();
            if (!animator) animator=actor.AddComponent<Animator>();
            animator.applyRootMotion=false;animator.runtimeAnimatorController=controller;
            return actor.transform;
        }

        static void PrepareFloodedVillage(Transform world,bool village)
        {
            const string groupName="Recorrido del lago y casa del relojero";
            Remove(world,groupName); var g=Group(groupName,world);
            var wood=Mat("Nogal de los testigos",new Color(.36f,.18f,.104f));
            var bronze=Mat("Latón del reloj de evacuación",new Color(.57f,.43f,.22f));
            var chalk=Mat("Tiza seca de las boyas",new Color(.89f,.85f,.71f));
            const string expeditionArt="Assets/_Project/Art/Models/InstrumentosDelLago.fbx";
            var set=AssetDatabase.LoadAssetAtPath<GameObject>(expeditionArt);
            if(!set) throw new InvalidOperationException("Falta la utilería del relojero en "+expeditionArt);
            var models=set.GetComponentsInChildren<MeshFilter>().ToDictionary(f=>f.name);
            GameObject Carve(Transform parent,string model,Vector3 local=default)
            {
                if(!models.TryGetValue(model,out var source)) throw new InvalidOperationException("Falta la pieza "+model);
                var t=Group(model,parent);t.localPosition=local;
                t.gameObject.AddComponent<MeshFilter>().sharedMesh=source.sharedMesh;
                t.gameObject.AddComponent<MeshRenderer>().sharedMaterials=source.GetComponent<MeshRenderer>().sharedMaterials
                    .Select(m=>SMat(m.name)).ToArray();
                return t.gameObject;
            }
            // La colisión se mantiene como un volumen continuo; se ven las juntas de cada tablón por separado.
            GameObject Timber(Transform parent,string label,Vector3 at,Vector3 size,Quaternion rotation,int variant=0)
            {
                var plank=SKit(new[]{"Tablon_A","Tablon_B","Tablon_C"}[variant%3],parent,Vector3.zero);
                plank.name=label;
                var bounds=plank.GetComponent<MeshFilter>().sharedMesh.bounds;
                Vector3 scale=new Vector3(size.x/bounds.size.x,size.y/bounds.size.y,size.z/bounds.size.z);
                plank.transform.localScale=scale;
                plank.transform.localRotation=rotation;
                plank.transform.localPosition=at-rotation*Vector3.Scale(bounds.center,scale);
                return plank;
            }
            void Deck(string name,Transform parent,Vector3 at,Vector3 size)
            {
                var anchor=Group(name,parent);anchor.localPosition=at;
                anchor.gameObject.AddComponent<BoxCollider>().size=size;
                bool wall=size.y>size.x || size.y>size.z && size.y>.72f;
                if(wall)
                {
                    bool side=size.x<size.z;
                    float span=side ? size.z : size.x;
                    int count=Mathf.Max(1,Mathf.CeilToInt(size.y/.26f));
                    float row=size.y/count;
                    var turn=side ? Quaternion.Euler(0,90,0) : Quaternion.identity;
                    for(int i=0;i<count;i++)
                        Timber(anchor,"Duela de pared "+(i+1),Vector3.up*((i+.5f)*row-size.y*.5f),
                            new Vector3(span+.015f,row+.004f,side ? size.x : size.z),turn,i);
                    for(int j=-1;j<=1;j++)
                    {
                        var pos=(side?Vector3.forward:Vector3.right)*j*span*.45f;
                        var post=turn*Quaternion.Euler(0,0,90f);
                        Timber(anchor,"Montante de la pared",pos,new Vector3(size.y,.105f,(side?size.x:size.z)*1.2f),post);
                    }
                }
                else
                {
                    int count=Mathf.Max(1,Mathf.CeilToInt(size.z/.23f));
                    float row=size.z/count;
                    for(int i=0;i<count;i++)
                        Timber(anchor,"Tabla de paso "+(i+1),Vector3.forward*((i+.5f)*row-size.z*.5f),
                            new Vector3(size.x,size.y,row+.003f),Quaternion.identity,i);
                }
            }
            GameObject MarkShape(Transform parent,string name,Vector3 at,Vector3 scale,Quaternion rotation,Material color=null)
            {
                var shape=Carve(parent,"Cuna_De_Cal",at);
                shape.name=name;shape.transform.localRotation=rotation;shape.transform.localScale=scale;
                if(color) shape.GetComponent<MeshRenderer>().sharedMaterial=color;
                return shape;
            }
            if(village)
            {
                var room=world.Find("Aldea/Biblioteca de Lira/Sala de lectura");
                if(!room)throw new InvalidOperationException("Falta la sala de rutas de Lira.");
                var book=Point(g,"Carta de las boyas del lago",room.TransformPoint(new Vector3(-1.5f,.70f,-3.70f)),0);
                var page=book.gameObject.AddComponent<FloodedChart>();
                var handle=Point(book,"Borde del itinerario al lago",room.TransformPoint(new Vector3(-1.50f,.74f,-3.44f)),0);
                var reader=Point(book,"Lectura del mapa del lago",room.TransformPoint(new Vector3(-1.15f,.04f,-2.46f)),198);
                SetRef(page,"point",handle);SetRef(page,"subject",handle);SetRef(page,"actorPoint",reader);
                SetRef(page,"director",Object.FindAnyObjectByType<CameraDirector>());Set(page,"readFromReach",v=>v.boolValue=true);
                SetString(page,"persistentId",FloodedChart.Chart);SetInt(page,"priority",4);SetString(page,"label","la carta de las boyas");
                SetString(page,"title","Camino del lago");SetString(page,"body","Cambio y Memoria señalan el mismo embarcadero. Sal del árbol y baja hasta el puente del libro. Sin cruzarlo, sigue hacia la izquierda la orilla con tres boyas hasta el muelle.");
                var map=Carve(book,"Plano_Puntales",new Vector3(0,-.10f,0)).transform;
                map.localScale=Vector3.one*.78f;map.localRotation=Quaternion.Euler(42,190,0);
                var bank=Point(g,"Embarcadero de las tres boyas",new Vector3(-35f,0,24.9f),-104);
                PutRegionPassage(bank,Quest.DockInValdara,"Embarcar hacia la Aldea Sumergida","AldeaSumergida",Quest.FromValdara,
                    FloodedChart.Chart,"","","",new Vector3(-35.75f,.04f,25.0f));
                Deck("Tablones al borde del río",bank,new Vector3(0,.025f,.52f),new Vector3(1.35f,.05f,1.60f));
                var litBuoys=Group("Boyas encendidas del camino leído",g);
                var gate=Group("Registro de las boyas",g).gameObject.AddComponent<FlagGate>();
                SetRef(gate,"target",litBuoys.gameObject);SetString(gate,"shownFrom",FloodedChart.Chart);
                var library=room.parent;
                var approach=library.Find("Umbral de entrada");
                var sign=Point(g,"Señal de las boyas en el descansillo",approach.TransformPoint(new Vector3(1.06f,.05f,-1.00f)),approach.eulerAngles.y);
                Timber(sign,"Poste bajo",new Vector3(0,.33f,0),new Vector3(.66f,.09f,.08f),Quaternion.Euler(0,0,90));
                Timber(sign,"Madera grabada",new Vector3(0,.60f,0),new Vector3(.61f,.30f,.047f),Quaternion.identity);
                var engraving=Point(litBuoys,"Flecha hacia la orilla",sign.position,sign.eulerAngles.y);
                float direction=Mathf.Sign(sign.InverseTransformDirection(new Vector3(-33.8f,0,30.8f)-sign.position).x);
                MarkShape(engraving,"Flecha grabada",new Vector3(0,.54f,-.033f),new Vector3(2.0f,.79f,.5f),
                    Quaternion.Euler(0,direction<0 ? 180f : 0f,0),chalk);
                for(int i=0;i<3;i++)
                    Carve(engraving,"Boya_Encalada",new Vector3((i-1)*.10f,.65f,-.033f)).transform.localScale=Vector3.one*.20f;
                foreach(string side in new[]{"Izquierdo","Derecho"})
                {
                    var wick=library.Find("Tronco/Acceso de lectura/Farol_"+side+"/Mecha de Lira");
                    if(wick && wick.TryGetComponent<Light>(out var light)) light.intensity=2.3f;
                }
                for(int i=0;i<3;i++)
                {
                    var buoy=Point(g,"Boya de la ruta del lago "+(i+1),new Vector3(-30.9f-.78f*i,-.26f,28.7f-i*1.68f),0);
                    Carve(buoy,"Boya_Encalada",Vector3.up*.08f);
                    Carve(buoy,"Perno_De_Bronce",Vector3.up*.34f);
                    var lamp=Point(litBuoys,"Señal encalada "+(i+1),buoy.position+Vector3.up*.51f,0);
                    var eye=Carve(lamp,"Perno_De_Bronce");
                    eye.transform.localScale=new Vector3(1.6f,.7f,1.6f);
                    eye.GetComponent<MeshRenderer>().sharedMaterial=Mat("Mecha de las boyas del lago",new Color(.87f,.66f,.31f),true);
                    var glow=lamp.gameObject.AddComponent<Light>();glow.type=LightType.Point;glow.range=1.65f;glow.intensity=.54f;
                    glow.color=new Color(1f,.74f,.39f);glow.shadows=LightShadows.None;
                
                }
                return;
            }

            var q=g.gameObject.AddComponent<FloodedVillage>();
            var cat=Object.FindAnyObjectByType<CatMotor>();
            var director=Object.FindAnyObjectByType<CameraDirector>();
            var saves=GameObject.Find("Sistemas").GetComponent<SaveSystem>() ?? GameObject.Find("Sistemas").AddComponent<SaveSystem>();
            var db=GardenDatabase();
            SetRef(saves,"database",db);SetRef(saves,"player",cat);SetRef(saves,"director",director);
            SetRef(saves,"input",cat.GetComponent<PlayerInputReader>());SetString(saves,"fileName","valdara_guardado.json");
            SetString(saves,"legacyScene","Valdara");SetString(saves,"campaignFlag",Quest.Entered);
            SetString(saves,"standaloneFile","sumergida_guardado.json");SetString(saves,"layout","sumergida-muelles-v1");
            SetRef(q,"cat",cat);SetRef(q,"saves",saves);SetRef(q,"runner",Object.FindAnyObjectByType<DialogueRunner>());
            SetRef(q,"survivor",SimpleDialogue("RefugioDelManantial",Line("Habitante","El huerto y el manantial nos dieron meses. Vi la señal de la casa de Pip en otro refugio, más adentro.")));
            SetRef(q,"clockVoices",SimpleDialogue("RelojDeEvacuacion",Line("Habitante","Mi casa no puede acompañarme. Mis hijos sí."),
                Line("Conservador","Puedo conservarlos aquí."),Line("Habitante","No te he pedido que decidas por nosotros.")));
            SetRef(q, "ferryman", Dialogue("BarqueroDelLago",
                Node("destino", lines: new[] { Line("Barquero", "¿A dónde quieres ir?") },
                    choices: new[] { Choice("Quiero buscar el último camino.", "llave"),
                        Choice("Aún quiero volver al refugio.", "refugio") }),
                Node("refugio", lines: new[] { Line("Barquero", "Entonces ve. Te esperaré en este muelle.") }),
                Node("llave", setFlag: Quest.Key, giveItem: Item("LlaveDelUltimoCamino", Quest.Key, "llave del último camino", "llaves del último camino"), lines: new[] {
                    Line("Barquero", "Lleva esta llave. En su placa está la última ruta. Con el agarre del embarcadero podrás verla."),
                    Line("Barquero", "Para salir del archivo aún hará falta la firma de Despedida.") })));
            var retention=Evidence("EvacuacionDelLago",Quest.Proof,"Tres fechas de la evacuación","El registro del refugio y el reloj documentan que el Conservador retuvo contra su voluntad a quienes habían pedido salir.",Provenance.ProtectedAnchor);
            var route=Evidence("PlacaDelUltimoCamino",Quest.ToMountains,"Placa del último camino","La nota sellada de Nara denuncia el bloqueo del pacto. Su firma coincide con la carta y la placa grabada de la llave.",Provenance.ProtectedAnchor);
            foreach(var e in new[]{retention,route}) if(!db.Evidence.Contains(e)) db.Evidence.Add(e);
            SetRef(q,"retention",retention); SetRef(q,"routeEvidence",route); EditorUtility.SetDirty(db);

            Transform At(string name,float x,float y,float z)=>Point(g,name,new Vector3(x,y,z),0);
            FloodedStation Use(Transform prop,Act use,string id,string text,string need="",string second="",string why="",string done="")
            {
                var s=prop.gameObject.AddComponent<FloodedStation>();SetRef(s,"village",q);SetRef(s,"director",director);
                Set(s,"action",p=>p.enumValueIndex=(int)use);SetString(s,"caption",text);SetString(s,"persistentId",id);
                SetString(s,"required",need);SetString(s,"secondRequired",second);SetString(s,"blocked",why);SetString(s,"completed",done);
                var handle=Group("Asidero de "+text,prop);handle.localPosition=Vector3.up*.35f;SetRef(s,"point",handle);
                SetInt(s,"priority",3);return s;
            }
            Transform Marker(string n,float x,float y,float z,int cuts=1)
            {
                var t=At(n,x,y,z);
                string model=n switch {
                    "Plano anterior a la inundación" or "Casas de la calle anegada" => "Plano_Dos_Calles",
                    "Plano de las pasarelas actuales" or "Tabla con el puntal de hoy" => "Plano_Puntales",
                    "Bomba junto al huerto de hongos" => "Bomba_Con_Embolo",
                    "Pieza de ancla al fondo" => "Pieza_De_Ancla",
                    _ => ""
                };
                if(model.Length!=0)
                {
                    var carving=Carve(t,model);
                    if(model.StartsWith("Plano_",StringComparison.Ordinal)) carving.transform.localScale=Vector3.one*1.24f;
                }
                else
                {
                    Timber(t,"Tabla a la vista",Vector3.up*.28f,new Vector3(.42f,.52f,.08f),Quaternion.identity);
                    for(int c=0;c<cuts;c++) MarkShape(t,"Incisión "+(c+1),new Vector3((c-(cuts-1)*.5f)*.083f,.32f,-.05f),
                        new Vector3(.73f,.35f,.65f),Quaternion.Euler(0,0,76),chalk);
                }
                return t;
            }
            InspectionPoint Read(Transform prop,string id,string title,string body,string required)
            {
                var page=prop.gameObject.AddComponent<InspectionPoint>();
                var grip=Group("Frente del pliego",prop);grip.localPosition=new Vector3(0,.46f,-.09f);
                var feet=Group("Lectura desde el rellano",prop);feet.localPosition=new Vector3(0,.02f,-.68f);
                SetString(page,"persistentId",id);SetString(page,"title",title);SetString(page,"label",title.ToLowerInvariant()); SetString(page,"body",body);
                SetRef(page,"director",director);SetRef(page,"point",grip);SetRef(page,"subject",grip);SetRef(page,"actorPoint",feet);
                Set(page,"readFromReach",p=>p.boolValue=true);SetString(page,"requiredFlag",required);SetFloat(page,"readSeconds",.78f);
                return page;
            }
            void Step(Transform root,string label,Vector3 edge,Vector3 land)
            {
                var t=Point(root,label,edge,0);t.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane(edge-land,Vector3.up).normalized);
                var a=t.gameObject.AddComponent<ContextualStep>();SetString(a,"prompt",label);SetRef(a,"edge",t);
                SetRef(a,"landing",Point(root,label+" · llegada",land,0));SetInt(a,"priority",4);
            }
            var landing=At("Regreso a la biblioteca desde el embarcadero",-1.6f,.78f,-14.85f);
            PutRegionPassage(landing,Quest.FromValdara,"Regresar a la biblioteca de Lira","Valdara",Quest.DockInValdara,
                Quest.Entered,"","",Quest.Entered,new Vector3(-2.2f,.82f,-14.22f));
            Read(Marker("Plano anterior a la inundación",-3.3f,.78f,-15.34f),Quest.MapOld,"Dos hileras de casas","Plano anterior. Dibuja dos hileras de tejados atravesadas por una calle sin puntales. Hoy la calle queda sumergida.","");
            Read(Marker("Plano de las pasarelas actuales",-4.55f,.78f,-14.9f,2),Quest.MapNow,"Pasarela con puntales","Plano actual. Los pilotes y la escalera de mano sostienen una pasarela de madera sobre las casas antiguas.","");
            Use(Marker("Casas de la calle anegada",-3.3f,.78f,-13.33f),Act.OldMap,"sumergida.marca_calle","Marcar las casas del primer plano",Quest.MapOld,Quest.MapNow,"Lee ambos planos.",Quest.MapMatched);
            Use(Marker("Tabla con el puntal de hoy",-5.2f,.78f,-13.40f,2),Act.ActualMap,"sumergida.marca_pasarela","Marcar la pasarela con puntales",Quest.MapOld,Quest.MapNow,"Lee ambos planos.",Quest.MapMatched);

            Use(At("Centro de los dos planos del embarcadero",-4.25f,.78f,-13.38f),Act.MapTable,Quest.MapTable,"");
            var wheel=At("Rueda de la esclusa local",8.0f,1.05f,-4.6f);
            Carve(wheel,"Torno_De_La_Esclusa");
            Use(wheel,Act.Wheel,"sumergida.manivela","Regular el agua del recinto",Quest.MapOld,Quest.MapNow,"Lee los dos planos del embarcadero antes de comprobar los niveles.");
            var basin=At("Cajón estanco de la bomba",6.04f,.62f,-5.02f);
            var water=Carve(basin,"Agua_Del_Recinto",new Vector3(0,.63f,0));
            water.transform.localScale=new Vector3(1.3f,1,2.12f);
            water.GetComponent<MeshRenderer>().sharedMaterial=SMat("Agua");
            SetRef(q,"basinWater",water.transform);
            Deck("Suelo seco del recinto",basin,new Vector3(0,-.095f,0),new Vector3(1.44f,.15f,2.18f));
            Deck("Pared de la escala",basin,new Vector3(-.70f,.22f,0),new Vector3(.09f,.93f,2.20f));
            for(int i=0;i<4;i++) MarkShape(basin,"Marca fija de cal "+i,new Vector3(-.642f,.03f+i*.17f,-.3f),
                new Vector3(1.52f,.46f,.8f),Quaternion.Euler(0,90,0),chalk);
            for(int i=0;i<4;i++) Timber(basin,"Peldaño de retorno "+i,new Vector3(.6f,.04f+i*.13f,.33f),
                new Vector3(.42f,.035f,.18f),Quaternion.Euler(0,90,0),i);
            Step(g,"Volver al rellano de la compuerta",new Vector3(6.65f,.72f,-4.66f),new Vector3(7.16f,1.10f,-4.69f));
            var spare=Marker("Pieza de ancla al fondo",6.00f,.61f,-5.63f,2);
            Use(spare,Act.Piece,"sumergida.pieza","Recoger la pieza de ancla",Quest.Low,Quest.MapMatched,"Con el agua baja, comprueba las marcas del muro y señala en el muelle el plano que coincide.",Quest.Part);SetRef(q,"pumpPart",spare.gameObject);

            var pump=Marker("Bomba junto al huerto de hongos",-8.73f,1.75f,8.76f,2);
            Use(pump,Act.Pump,"sumergida.bomba","Reparar la bomba del manantial",Quest.Part,"","Recupera la pieza que ha quedado en la compuerta.",Quest.Pump);
            var guest=At("Habitante del refugio",-10.10f,2.3f,10.77f);
            LakeActor(guest, "HabitanteDelManantial");
            Use(guest,Act.Refuge,"sumergida.habitante","Entregar la pieza al habitante",Quest.Pump,Quest.Part,"El refugio necesita su bomba en marcha y una pieza de ancla.",Quest.Refuge);
            Use(Marker("Banco bajo el manantial",-11.66f,2.3f,11.02f),Act.Rest,"sumergida.descanso","Descansar junto al manantial",Quest.Refuge,"","Primero estabiliza el refugio.");
            Read(Marker("Registro de evacuación del manantial",-9.44f,2.3f,11.78f,3),Quest.Register,"Registro de evacuación","Víspera · una muesca, solicitud de salida. Primer día · dos muescas, la orden de conservarlos. Segundo día · tres muescas, la familia reclama decidir.",Quest.Refuge);
            Read(Marker("Carta de Nara bajo el sello",-8.32f,2.3f,12.55f,2),Quest.Letter,"Carta y nota posterior de Nara","La firma al pie del registro coincide con la carta de Nara. Después de la evacuación dejó anotado que se había bloqueado el pacto.",Quest.Key);
            Use(Marker("Carpeta de la placa y la carta",-9.81f,2.3f,13.10f),Act.CompareRoute,"sumergida.cotejo_ruta","Cotejar la placa con la carta de Nara",Quest.Letter,Quest.Plaque,"Lee la nota sellada y la placa de la llave.",Quest.ToMountains);

            // El modelo de la casa es una pieza cerrada de la pintura. Ambas puertas conducen a una sala física,
            // fuera de la vista de la cámara de revisión, con suelo, rellano y escalones independientes.
            var interior=At("Interior de la casa del relojero",65,8,3);
            Vector3 In(float x,float y,float z)=>interior.TransformPoint(new Vector3(x,y,z));
            Deck("Tarima inferior de la casa",interior,new Vector3(0,-.12f,0),new Vector3(5,.24f,4));
            Deck("Muro del fondo",interior,new Vector3(0,1.40f,1.98f),new Vector3(5,2.8f,.12f));
            foreach(int side in new[]{-1,1}) Deck("Costado del relojero "+side,interior,new Vector3(side*2.46f,1.37f,0),new Vector3(.12f,2.74f,4));
            Deck("Umbral interior",interior,new Vector3(0,.83f,-2.03f),new Vector3(5,1.68f,.12f));
            Deck("Rellano sobre el taller",interior,new Vector3(0,.55f,1.23f),new Vector3(4.7f,.16f,1.3f));
            for(int i=0;i<4;i++) Deck("Escalón del taller "+(i+1),interior,new Vector3(-1.53f,.078f*(i+1),-.46f+i*.27f),new Vector3(.87f,.156f*(i+1),.37f));
            var zone=Group("Cámara del taller",interior); var volume=zone.gameObject.AddComponent<BoxCollider>();
            volume.isTrigger=true;volume.center=new Vector3(0,1.1f,0);volume.size=new Vector3(5.12f,3.1f,4.12f);
            SetString(zone.gameObject.AddComponent<CameraZone>(),"zoneId","sumergida.casa_relojero");
            Transform front=Marker("Acceso de la terraza del relojero",7.73f,2,7.13f),sideDoor=Marker("Acceso del costado del relojero",9.07f,2,9.82f,2);
            var frontStation=Use(front,Act.Front,"sumergida.puerta_frontal","Entrar por la terraza del relojero",Quest.Register,"","El registro del refugio documenta estas fechas.");
            var sideStation=Use(sideDoor,Act.Side,"sumergida.puerta_costado","Abrir la puerta lateral del relojero",Quest.Register,"","Lleva el registro de evacuación.");
            var firstInside=Point(interior,"Dentro del umbral frontal",In(-.7f,.03f,-1.03f),0);
            var sideInside=Point(interior,"Dentro de la puerta lateral",In(1.55f,.03f,-.45f),270);
            SetRef(frontStation,"landing",firstInside);SetRef(sideStation,"landing",sideInside);
            SetRef(q,"frontLeaf",front.Find("Tabla a la vista").gameObject);SetRef(q,"sideLeaf",sideDoor.Find("Tabla a la vista").gameObject);
            var fromFront=Point(interior,"Salida a la terraza",In(-1.45f,0,-1.36f),0);
            var fromSide=Point(interior,"Salida lateral",In(1.67f,0,-.48f),0);
            SetRef(Use(fromFront,Act.ExitClock,"sumergida.salida_terraza","Volver a la terraza"),"landing",Point(g,"Exterior terraza",new Vector3(7.5f,2.05f,6.95f),180));
            SetRef(Use(fromSide,Act.ExitClock,"sumergida.salida_costado","Volver a la pasarela lateral"),"landing",Point(g,"Exterior lateral",new Vector3(9f,2.05f,9.08f),180));
            var dial=Point(interior,"Reloj de los tres registros",In(.06f,.64f,1.48f),0);
            Carve(dial,"Reloj_De_Evacuacion");
            var hand=Group("Manecilla de las fechas",dial);hand.localPosition=new Vector3(0,.55f,-.111f);
            Carve(hand,"Aguja_De_Evacuacion");
            SetRef(q,"dialHand",hand);
            Use(dial,Act.Dial,"sumergida.selector","Girar el selector de la habitación",Quest.Front,Quest.Side,"Abre ambos accesos desde la terraza y el costado.");
            string[] datesText={"Una solicitud espera en la mesa. La familia de la víspera anota quién desea salir.","La sala del primer día muestra la respuesta del Conservador y la orden que detuvo la evacuación.",
                "Segundo día. Una familia exige decidir su destino y deja constancia del bloqueo."};
            var table=Point(interior,"Escritorio de la familia",In(1.0f,.64f,1.61f),0);
            Carve(table,"Mesa_Del_Relojero");
            var dates=new GameObject[3];
            for(int i=0;i<3;i++)
            {
                var obj=Point(interior,"Registro · "+Quest.Dates[i],In(1.26f,.64f,1.56f),0);dates[i]=obj.gameObject;
                var pageArt=Carve(obj,new[]{"Vispera_De_Salida","Orden_De_Conservacion","Protesta_De_La_Familia"}[i]);
                // Aumenta sólo la presentación; los pies y el punto de interacción siguen en el rellano.
                pageArt.transform.localScale=Vector3.one*1.16f;
                pageArt.transform.localPosition=new Vector3(.018f,-.040f,0);
                Read(obj,Quest.Date(i),Quest.Dates[i],datesText[i],Quest.Side);
            }
            SetRefs(q,"records",dates);
            var compare=Point(interior,"Banco de cotejo del relojero",In(-1.53f,.64f,1.49f),0);
            Use(compare,Act.CompareClock,"sumergida.cotejo_reloj","Reproducir y cotejar las tres fechas",Quest.Front,Quest.Side,"Abre ambos accesos.",Quest.Proof);
            var pierVoice=At("Proa desde la que se escucha al Barquero",2.24f,.6f,-13.37f);
            var boat=world.Find("Edificios/Barca");
            if (!boat) throw new InvalidOperationException("Falta la barca del muelle bajo Edificios.");
            Remove(boat,"Barquero sin Nombre");
            var ferryman=Group("Barquero sin Nombre",boat);
            ferryman.localPosition=new Vector3(-.52f,.42f,-.06f);
            ferryman.localRotation=Quaternion.Euler(0,-112,0);
            SetRef(q,"ferrymanVisual",ferryman.gameObject);
            var heron=LakeActor(ferryman,"BarqueroDelLago");
            Transform Joint(string label) => heron.GetComponentsInChildren<Transform>(true).Single(t=>t.name==label);
            SetRef(q,"heronAnimator",heron.GetComponentInChildren<Animator>());
            SetRef(q,"heronSkin",heron.GetComponentInChildren<SkinnedMeshRenderer>());
            Use(pierVoice,Act.Meet,"sumergida.encuentro_barquero","Hablar con el Barquero",Quest.Proof,"","Conserva la prueba de retención del relojero.",Quest.BeforeBoat);
            Use(pierVoice,Act.Key,"sumergida.aceptar_llave","Elegir destino con el Barquero",Quest.Freed,"","Suelta las tres órdenes del muelle.",Quest.Key);
            var sockets=new Transform[3];
            var ropeLines=new LineRenderer[3];
            Vector3[] deckCenters={new Vector3(-3.8f,.80f,-16.12f),new Vector3(-1.85f,.80f,-16.28f),new Vector3(.12f,.80f,-16.18f)};
            var wraps=new GameObject[3];
            for(int i=0;i<3;i++)
            {
                var joint=Joint("Amarre"+(i+1));
                var hitch=Group(new[]{"Pasador del hombro","Pasador de la cintura","Pasador del tobillo"}[i],joint);
                hitch.position=joint.position;
                hitch.rotation=Quaternion.identity;
                hitch.localScale=Vector3.one;
                wraps[i]=hitch.gameObject;
                sockets[i]=hitch;
                Carve(hitch,"Nudo_De_Orden").transform.localScale=Vector3.one*.45f;
                var lineRoot=Group("Cuerda de la orden "+(i+1),g);
                ropeLines[i]=lineRoot.gameObject.AddComponent<LineRenderer>();
                ropeLines[i].positionCount=5;ropeLines[i].useWorldSpace=true;
                ropeLines[i].numCornerVertices=2;ropeLines[i].numCapVertices=2;ropeLines[i].generateLightingData=true;
                ropeLines[i].sharedMaterial=chalk;
            }
            SetRefs(q,"bodyWraps",wraps);SetRefs(q,"shoulderWaistAnkle",sockets);SetRefs(q,"orderRopes",ropeLines);
            var decks=new Transform[3];var cues=new GameObject[3];var ties=new GameObject[3];
            var line=Mat("Cuerda relajada del Barquero",new Color(.34f,.29f,.21f));
            var taut=Mat("Cal de la orden tensa",new Color(.86f,.76f,.46f),true);
            SetRef(q,"taut",taut);SetRef(q,"relaxed",line);
            var edges=new Transform[3];
            for(int i=0;i<3;i++)
            {
                var deck=Point(g,"Plataforma del Barquero "+(i+1),deckCenters[i],0);decks[i]=deck;
                Deck("Tablones de la plataforma",deck,Vector3.down*.07f,new Vector3(1.83f,.14f,1.70f));
                Deck("Peldaño sobre los tablones",deck,new Vector3(0,.195f,-.54f),new Vector3(1.08f,.39f,.52f));
                Step(g,"Trepar al peldaño "+(i+1),deck.position+new Vector3(0,.16f,-.25f),deck.position+new Vector3(0,.43f,-.55f));
                var knot=Group("Orden número "+(i+1),deck);knot.localPosition=new Vector3(.15f,.46f,-.65f);
                Carve(knot,"Nudo_De_Orden",Vector3.up*.17f);
                ties[i]=knot.gameObject;
                var use=Use(knot,Act.Knot,"sumergida.nudo_"+i,"Soltar la orden con el pulso");SetInt(use,"index",i);
                var cue=Group("Cuña de aviso del tirón "+(i+1),deck);cue.localPosition=Vector3.up*.04f;
                for(int mark=0;mark<=i;mark++) MarkShape(cue,"Cuña "+mark,new Vector3((mark-i*.5f)*.18f,0,.19f),new Vector3(2.25f,1.1f,.9f),Quaternion.Euler(90,0,90f),taut);
                cues[i]=cue.gameObject;
                var edge=Point(g,"Borde seco "+(i+1),new Vector3(-4f+i*.9f,.83f,-14.48f),180);edges[i]=edge;
                var sensor=edge.gameObject.AddComponent<BoxCollider>();sensor.isTrigger=true;sensor.center=Vector3.up*.4f;sensor.size=new Vector3(.84f,.9f,.95f);
                var dry=edge.gameObject.AddComponent<FloodedDryEdge>();SetRef(dry,"village",q);SetInt(dry,"index",i);
            }
            SetRefs(q,"platforms",decks);SetRefs(q,"bonds",ties);SetRefs(q,"warningShapes",cues);SetRefs(q,"safeEdges",edges);
            var grip=Marker("Primer agarre junto a la barca",.08f,.78f,-14.95f,3);
            Deck("Piso del primer ascenso",g,new Vector3(.50f,1.94f,-15.80f),new Vector3(1.26f,.14f,1.09f));
            var summit=At("Pies al terminar el agarre",.45f,2.06f,-15.72f);
            var climb=Use(grip,Act.Climb,"sumergida.agarre","Mantener el agarre para ascender",Quest.Key,"","Escucha primero el destino que ofrece el Barquero.");
            SetRef(climb,"landing",summit);SetRef(climb,"landingReturn",edges[2]);
            Read(Marker("Placa sobre el embarcadero",.64f,2.03f,-16.04f,2),Quest.Plaque,"Placa de la llave","El dibujo del risco lleva a las Cumbres del Eco. El último tramo hacia el exterior aún exige la firma de Despedida.",Quest.Ascended);
            var trail=At("Última señal antes de las Cumbres",15.89f,8.57f,7.92f);
            PutRegionPassage(trail,Quest.ToSummit,"Seguir el camino de las Cumbres","CumbresEco",Quest.FromVillage,Quest.ToMountains,
                "","",Quest.Entered,new Vector3(15.38f,8.30f,7.45f));
        }
    }
}
