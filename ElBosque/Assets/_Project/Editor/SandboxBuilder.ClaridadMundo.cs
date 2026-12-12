using System;
using System.Linq;
using System.Collections.Generic;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string RecogidaDelMojon = "valdara.fragmento_corteza";
        const string MiradaDeMoraAlFragmento = "Mora mira la pieza en la pata del gato";
        const string GrupoClaridad = "Relatos de Valdara";
        const string FraseCintaDePip = "Esta tira de mi carrete la llevo en la muñeca. Toma, así reconocerás tu farol.";

        [MenuItem("El Bosque/Valdara/Aplicar claridad del sendero y la plaza")]
        public static void ApplyClaridadValdara()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            PrepararClaridadMundo(scene.GetRootGameObjects().Single(r => r.name == "Mundo").transform);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void PrepararClaridadMundo(Transform world)
        {
            var cat = Object.FindAnyObjectByType<CatMotor>().transform;
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            var pickups = world.GetComponentsInChildren<Pickup>(true);
            var fragment = pickups.Single(p => p.PersistentId == RecogidaDelMojon);
            var lot = pickups.Single(p => p.PersistentId == "valdara.lote_deposito");
            var sites = world.GetComponentsInChildren<AnchorSite>(true);
            var bridge = sites.Single(s => s.PersistentId == "valdara.ancla_atajo");
            var depot = sites.Single(s => s.PersistentId == "valdara.ancla_deposito");
            var variant = world.Find("Arraigo/Pasarela (variantes)").GetComponent<SectorVariant>();
            Remove(world, GrupoClaridad);
            Transform stage = Group(GrupoClaridad, world);
            var rope = Item("CuerdaConGancho", "cuerda_gancho", "cuerda con gancho", "cuerdas con gancho");
            var legacy = Item("Soporte", "soporte", "soporte portátil", "soportes portátiles");
            var migration = stage.gameObject.AddComponent<ObjetosDeValdara>();
            SetRef(migration, "fragmento", fragment.Item);
            SetRef(migration, "soporteAntiguo", legacy);
            SetRef(migration, "cuerda", rope);
            SetRef(lot, "companionItem", rope);
            SetString(lot,"bundleLabel","provisiones y cuerda con gancho");
            var inert=Item("AstillaDelSello", "astilla_sello", "astilla sin resonancia", "astillas sin resonancia");
            SetRef(migration,"astilla",inert);
            var bark=Mat("Madera apagada del sello",new Color(.33f,.23f,.16f));
            foreach (var drop in pickups.Where(x=>x.PersistentId=="valdara.fragmento_noche_1" || x.PersistentId=="valdara.fragmento_noche_2"))
            {
                SetRef(drop,"item",inert);
                SetString(drop,"requiredFlag","valdara.encuentro_noche");
                drop.GetComponent<Renderer>().sharedMaterial=bark;
            }
            SetString(variant, "clearedBy", RecuperarPasarela.Hito);
            var shard = MallaDelFragmento();
            fragment.GetComponent<MeshFilter>().sharedMesh = shard;
            foreach (var site in new[] { bridge, depot })
            {
                SetRef(site, "support", fragment.Item);
                SetString(site, "supportPickup", RecogidaDelMojon);

            }
            var farol = world.GetComponentsInChildren<Cutscene>(true).Single(c => c.PersistentId == "valdara.corto_farol");
            var tira = farol.Steps.Single(step => step.kind == CutsceneStepKind.Line && step.speaker == "Pip" &&
                (step.text.StartsWith("Y mi cinta violeta") || step.text == FraseCintaDePip));
            tira.text=FraseCintaDePip;
            EditorUtility.SetDirty(farol);
            MoraPlazaDialogue();
            BrumoDialogue();
            var route = Object.FindAnyObjectByType<RouteProgress>();
            Set(route, "steps", steps =>
            {
                for (int i=0;i<steps.arraySize;i++)
                {
                    var step=steps.GetArrayElementAtIndex(i);
                    string key=step.FindPropertyRelative("key").stringValue;
                    if (key == "brumo_conocido")
                        step.FindPropertyRelative("objective").stringValue="Espera a Pip en el porche y colgad el farol en el gancho junto a la puerta.";
                    if (key == "valdara.encuentro_corteza")
                        step.FindPropertyRelative("objective").stringValue="Recoge el fragmento que dejó la Corteza y lleva las dos tablas al puente.";
                    if (key == "mora_vinculo")
                        step.FindPropertyRelative("objective").stringValue=GuiaSoporte;
                }
            });
            var witness = world.GetComponentsInChildren<WitnessBox>(true).Single(b => b.PersistentId == "valdara.caja_testigos.cinta");
            SetString(witness,"objectiveAfter",GuiaSoporte);
            SetString(depot, "benefit", "conservas dos provisiones y una cuerda con gancho para despejar la pasarela al volver del molino.");
            SetString(depot, "dawnNoteProtected", "El depósito resistió. Hay provisiones y una cuerda con gancho junto al puente de piedra.");
            var inspection=world.GetComponentsInChildren<InspectionPoint>(true);
            var slate=inspection.Single(i=>i.PersistentId=="valdara.ficha_deposito");
            SetString(slate,"body","«Depósito del puente de piedra. Dos provisiones para las expediciones y una cuerda con gancho para tirar de las raíces»."); 
            PrepararGancho(variant, stage, rope, lot.transform,slate.transform);
            var all = world.GetComponentsInChildren<Transform>(true);
            var mora = all.Single(t => t.name == "Mora (entrada)").Find("Mora");
            var encounter = world.GetComponentsInChildren<EncounterController>(true).Single(e => e.PersistentId == "valdara.encuentro_corteza");
            var door = world.Find("Aldea/Biblioteca de Lira/Umbral de entrada");
            foreach (var passage in world.GetComponentsInChildren<LibraryPassage>(true))
                SetString(passage, "requiredFlag", "");
            Vecino(stage, "Lira", LugarDeLiraEnElDescanso(door), door.eulerAngles.y+165f, "lira_espera");
            AplicarPelajeDeSala(stage.Find("Lira en su casa"));
            Vecino(stage, "Timo", LugarDeTimoEnElTaller(), PvTimoGiro, "");
            var map = PlanoDeMora(stage, world);
            MantenerCambioDelSendero(world);
            AlinearSalidaDelMojon(world);
            CortoMojon(stage, runner, cat, encounter, fragment, mora);
            PrepararSoportePlaza(world);
            var cartografa=world.Find("Plaza/Mora (plaza)/Mora");
            CortoFragmentoTardio(stage,runner,cat,cartografa);
            CortoPlano(stage, runner, cat, map,cartografa,inspection.Single(i=>i.PersistentId=="valdara.marca_explanada").transform);
        }

        // Dos muescas en la misma pieza, visible en el claro, en la mano y ya colocada en el poste.
        static Mesh MallaDelFragmento()
        {
            const string path=Root+"/Art/Models/FragmentoDelMojon.asset";
            var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh) return mesh;
            mesh=new Mesh{name="Fragmento con dos muescas"};
            var vertices=new List<Vector3>();
            var faces=new List<int>();
            void Quad(Vector3 a,Vector3 b,Vector3 c,Vector3 d)
            {
                int n=vertices.Count;
                vertices.AddRange(new[]{a,b,c,d});
                faces.AddRange(new[]{n,n+1,n+2,n,n+2,n+3});
            }
            float[] x={-.5f,-.39f,-.24f,-.07f,.08f,.26f,.43f,.5f};
            float[] front={-.16f,-.34f,-.48f,-.5f,-.44f,-.39f,-.26f,-.13f};
            float[] back={.22f,.48f,.02f,.46f,.03f,.5f,.31f,.10f};
            Vector3 P(int i,float y,float z)=>new Vector3(x[i],y,z);
            for(int i=0;i<x.Length-1;i++)
            {
                int j=i+1;
                Quad(P(i,.47f,front[i]),P(i,.47f,back[i]),P(j,.47f,back[j]),P(j,.47f,front[j]));
                Quad(P(i,-.47f,front[i]),P(j,-.47f,front[j]),P(j,-.47f,back[j]),P(i,-.47f,back[i]));
                Quad(P(i,.47f,front[i]),P(j,.47f,front[j]),P(j,-.47f,front[j]),P(i,-.47f,front[i]));
                Quad(P(i,.47f,back[i]),P(i,-.47f,back[i]),P(j,-.47f,back[j]),P(j,.47f,back[j]));
            }
            int end=x.Length-1;
            Quad(P(0,.47f,front[0]),P(0,-.47f,front[0]),P(0,-.47f,back[0]),P(0,.47f,back[0]));
            Quad(P(end,.47f,front[end]),P(end,.47f,back[end]),P(end,-.47f,back[end]),P(end,-.47f,front[end]));
            mesh.SetVertices(vertices);mesh.SetTriangles(faces,0);mesh.RecalculateNormals();mesh.RecalculateBounds();
            AssetDatabase.CreateAsset(mesh,path);
            return mesh;
        }

        const float GiroDeTimoEnElTaller = 72f;

        // Delante del extremo del banco, en la franja entre el toldo y el camino al depósito.
        static Vector3 LugarDeTimoEnElTaller() => OnGround(TinkererCenter + new Vector3(.96f,0f,-3.61f));

        [MenuItem("El Bosque/Valdara/Situar a Timo junto al alambique")]
        public static void ApplyTimoEnElTaller()
        {
            var scene=SceneManager.GetActiveScene();
            if (scene.path!=ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var mundo=scene.GetRootGameObjects().Single(g=>g.name=="Mundo").transform;
            var timo=mundo.Find(GrupoClaridad+"/Timo en su casa");
            if (!timo) throw new InvalidOperationException("Falta el vecino de S03 en el taller.");
            timo.SetPositionAndRotation(LugarDeTimoEnElTaller(),Quaternion.Euler(0,GiroDeTimoEnElTaller,0));
            EditorUtility.SetDirty(timo);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void Vecino(Transform stage, string name, Vector3 position, float yaw, string hiddenFrom)
        {
            var actor = Group(name + " en su casa", stage);
            actor.SetPositionAndRotation(position,Quaternion.Euler(0,yaw,0));
            NpcModel(actor, name);
            Gate(stage,actor.gameObject,"llegada_plaza",hiddenFrom);
        }

        static void Hebra(Transform parent,string name,Vector3[] points,float width,Material material)
        {
            var line = Group(name,parent).gameObject.AddComponent<LineRenderer>();
            line.useWorldSpace = false;
            line.widthMultiplier = width;
            line.numCapVertices = 3;
            line.numCornerVertices = 3;
            line.sharedMaterial = material;
            line.positionCount = points.Length;
            line.SetPositions(points);
            line.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        static void PrepararGancho(SectorVariant variant,Transform stage,ItemDefinition rope,Transform lot,Transform slate)
        {
            var fiber = Mat("Cáñamo del depósito",new Color(.55f,.35f,.17f));
            var metal = Mat("Acero del gancho",new Color(.31f,.40f,.39f));
            const string visual = "Cuerda y gancho del lote";
            Remove(lot,visual);
            var bundle = Group(visual,lot);
            // El paquete del depósito puede tener una escala propia; la cuerda mide 28 cm en el mundo.
            bundle.position = lot.position + Vector3.up*.22f;
            var scale = lot.lossyScale;
            bundle.localScale = new Vector3(1f/scale.x,1f/scale.y,1f/scale.z);
            Vector3[] coil = new Vector3[52];
            for(int i=0;i<coil.Length;i++)
            {
                float a=i*.39f;
                coil[i]=new Vector3(Mathf.Cos(a)*.14f,i*.00065f,Mathf.Sin(a)*.106f);
            }
            Hebra(bundle,"Cabo enrollado",coil,.019f,fiber);
            Hebra(bundle,"Gancho curvo",new[]{new Vector3(.10f,.025f,0),new Vector3(.22f,.025f,-.05f),
                new Vector3(.255f,.035f,-.02f),new Vector3(.23f,.045f,.018f)},.021f,metal);
            var sample=Object.Instantiate(bundle,stage);
            sample.name="Muestra de la cuerda junto a la ficha del depósito";
            sample.SetPositionAndRotation(slate.TransformPoint(new Vector3(.40f,.44f,0)),slate.rotation*Quaternion.Euler(-72f,0,0));
            sample.localScale=Vector3.one;
            Part(PrimitiveType.Cube,"Clavija para el gancho de muestra",stage,sample.position+Vector3.down*.21f,
                new Vector3(.10f,.49f,.09f),Mat("MaderaCalida",new Color(.55f,.36f,.22f)));
            foreach (int side in new[]{-1,1})
            {
                string name = "Enganche "+(side<0?"sur":"norte");
                var affected = variant.transform.Find("Raíces sobre la pasarela");
                Remove(affected,name);
                var post=Group(side<0?"Tirar desde la orilla de la plaza":"Tirar desde la orilla del molino",stage);
                post.position=Footbridge + new Vector3(.43f,0,side*3.2f);
                var recovery=post.gameObject.AddComponent<RecuperarPasarela>();
                SetRef(recovery,"pasarela",variant);SetRef(recovery,"cuerda",rope);
                var reach=Group("Punto donde prender el gancho",post);
                reach.localPosition=Vector3.up*.19f;
                SetRef(recovery,"point",reach);
                SetInt(recovery,"priority",2);
                var loop = Group("Raíz para el gancho",post);
                var bark=Mat("Raíz blanca",new Color(.92f,.92f,.88f),emissive:true);
                Hebra(loop,"Raíz en bucle",new[]{new Vector3(-.16f,.025f,-.08f),new Vector3(-.12f,.17f,0),
                    new Vector3(0,.25f,.055f),new Vector3(.13f,.13f,.05f),new Vector3(.22f,.02f,-.08f)},.06f,bark);
                
                // El bucle solo se ve en la variante cubierta de raíces.
                loop.SetParent(affected,true);
                // Los dos puntos pertenecen a la escena rehecha por Apply.
                loop.name=name;
            }
        }

        static Transform PlanoDeMora(Transform stage,Transform world)
        {
            var paper=GameObject.CreatePrimitive(PrimitiveType.Quad);
            paper.name="Mapa abierto de Mora";paper.transform.SetParent(stage,false);
            Object.DestroyImmediate(paper.GetComponent<Collider>());
            paper.GetComponent<Renderer>().sharedMaterial=TestimonyPage("PlanoTempranoDeMora");
            var feet=Group("Lugar para leer el mapa",stage);
            var point=Group("Borde del mapa",stage);
            var inspection=paper.AddComponent<InspectionPoint>();
            SetString(inspection,"persistentId",MoraMapReading.Id);
            SetString(inspection,"label","mapa de Mora");SetString(inspection,"title","Mapa de Mora");
            ConfigurarMapaDeMora(world,inspection,feet,point);
            return paper.transform;
        }

        [MenuItem("El Bosque/Valdara/Quitar el corto del arco inicial")]
        public static void ApplySenderoSinCorto()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var world = scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform;
            MantenerCambioDelSendero(world);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void MantenerCambioDelSendero(Transform world)
        {
            var trigger = world.Find("Sendero/Camino de fuera (deja de verse)").GetComponent<FlagTrigger>();
            SetString(trigger, "flag", LostRoadFlag);
            var cut = world.GetComponentsInChildren<Cutscene>(true)
                .SingleOrDefault(c => c.PersistentId == "valdara.corto_camino_borrado");
            if (cut) Undo.DestroyObjectImmediate(cut.gameObject);
        }

        [MenuItem("El Bosque/Valdara/Alinear salida de la Corteza con el mojón")]
        public static void ApplySalidaCortezaMojon()
        {
            var scene=SceneManager.GetActiveScene();
            if (scene.path!=ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var world=scene.GetRootGameObjects().Single(g=>g.name=="Mundo").transform;
            var cut=world.GetComponentsInChildren<Cutscene>(true).Single(c=>c.PersistentId=="valdara.corto_fragmento");
            var prior=cut.Steps.Single(s=>s.kind==CutsceneStepKind.Shot && Mathf.Approximately(s.start,2.6f));
            var mora=cut.Steps.Single(s=>s.kind==CutsceneStepKind.Line && s.speaker=="Mora" && Mathf.Approximately(s.start,2.8f)).target;
            var cat=cut.Steps.Single(s=>s.kind==CutsceneStepKind.Shot && Mathf.Approximately(s.start,0)).target;
            var plano=new CutsceneScript();
            ContraplanoDelFragmento(plano,mora,cat);
            cut.Steps[cut.Steps.IndexOf(prior)]=plano.Steps[0];
            cut.Steps.RemoveAll(s=>s.kind==CutsceneStepKind.Turn && s.note==MiradaDeMoraAlFragmento);
            cut.Steps.Add(plano.Steps[1]);
            EditorUtility.SetDirty(cut);

            var mapa=world.GetComponentsInChildren<InspectionPoint>(true).Single(p=>p.PersistentId=="valdara.mapa_de_la_plaza").transform;
            var cortoMapa=world.GetComponentsInChildren<Cutscene>(true).Single(c=>c.PersistentId=="valdara.corto_mapa_de_mora");
            var planosMapa=new CutsceneScript();
            EncuadrarElMapa(planosMapa,mapa);
            foreach (var nuevo in planosMapa.Steps)
            {
                int indice=cortoMapa.Steps.FindIndex(s=>s.kind==CutsceneStepKind.Shot && Mathf.Approximately(s.start,nuevo.start));
                if (indice<0) throw new InvalidOperationException("Falta un plano de la mesa de Mora.");
                cortoMapa.Steps[indice]=nuevo;
            }
            EditorUtility.SetDirty(cortoMapa);
            AlinearSalidaDelMojon(world);
            foreach (var drop in world.GetComponentsInChildren<Pickup>(true))
                if (drop.PersistentId=="valdara.fragmento_noche_1" || drop.PersistentId=="valdara.fragmento_noche_2")
                    SetString(drop,"requiredFlag","valdara.encuentro_noche");
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void AlinearSalidaDelMojon(Transform world)
        {
            var defense=world.Find("Claro del mojón (Corteza)/Corteza");
            var marker=world.Find("Sendero/Hitos/Mojón roto");
            Vector3 haciaElClaro=Vector3.ProjectOnPlane(defense.position-marker.position,Vector3.up).normalized;
            // Los dos sillares bajos del FBX sobresalen unos 20–27 cm del eje de la estela.
            Vector3 borde=marker.position+.22f*haciaElClaro;
            Vector3 local=defense.InverseTransformPoint(borde);
            Set(defense.GetComponent<Corteza>(),"origenDeSalida",p=>p.vector2Value=new Vector2(local.x,local.z));
        }

        static void ContraplanoDelFragmento(CutsceneScript s,Transform mora,Transform cat)
        {
            // El gato puede recoger el fragmento desde distintos lados del claro.
            s.Shot(2.6f,"Las dos muescas entre Mora y el gato",CutsceneFrame.Pair,
                new Vector3(1.65f,.84f,.72f),new Vector3(0,.48f,.52f),44,mora,cat);
            s.Turn(2.72f,MiradaDeMoraAlFragmento,mora,cat,.38f);
        }

        static void CortoMojon(Transform stage,DialogueRunner runner,Transform cat,EncounterController encounter,Pickup fragment,Transform mora)
        {
            var enemy=fragment.GetComponentInParent<Corteza>(true).transform;
            Vector3 stone=enemy.position;
            Vector3 eyes=stone+new Vector3(0,.58f,0);
            var s=new CutsceneScript{VillageSky=false};
            s.Shot(0,"La marca del mojón vibra",CutsceneFrame.World,stone+new Vector3(-1.7f,.9f,2.4f),eyes,37);
            s.Sound(.55f,SoundKeys.BellNoAnswer,enemy,.48f);
            const string cue="valdara.corteza_sale_del_mojon";
            s.Milestone(2.0f,cue);
            s.Shot(1.85f,"La corteza se desencaja del mismo mojón",CutsceneFrame.World,stone+new Vector3(-2.5f,1.18f,3.15f),eyes,44);
            s.Sound(2f,SoundKeys.CortezaEmerge,enemy,.8f);
            s.Shot(5.35f,"El claro y la distancia que separa al gato",CutsceneFrame.World,stone+new Vector3(-3.5f,3.2f,-4.8f),eyes,56);
            s.Return(7.2f,1.15f);
            var intro=AddCutscene(stage,"El sello del mojón","valdara.corto_sale_corteza",s,runner,cat,"",
                Array.Empty<string>(),null,0,0);
            SetRef(encounter,"introduction",intro);SetString(encounter,"emergenceCue",cue);

            var found=new CutsceneScript{VillageSky=false};
            var animator=cat.GetComponentsInChildren<Animator>(true).FirstOrDefault(a=>a.isHuman);
            var hand=animator ? animator.GetBoneTransform(HumanBodyBones.RightHand) : null;
            bool hasHand=hand;
            if (!hand) hand=cat;
            const string partName="Fragmento del mojón en la pata";
            Remove(hand,partName);
            var held=Part(PrimitiveType.Cube,partName,hand,hasHand?Vector3.zero:new Vector3(.15f,.4f,.12f),
                Vector3.one,fragment.GetComponent<Renderer>().sharedMaterial,Quaternion.Euler(0,24,18)).transform;
            held.GetComponent<MeshFilter>().sharedMesh=fragment.GetComponent<MeshFilter>().sharedMesh;
            var handScale=hand.lossyScale;
            held.localScale=new Vector3(.115f/handScale.x,.036f/handScale.y,.074f/handScale.z);
            held.gameObject.SetActive(false);
            found.Piece(0,"El gato recoge la pieza marcada",held,CutscenePieceAction.Show);
            Vector3 end=OnGround(stone+new Vector3(-1.1f,0,-.32f));
            Vector3 verge=OnGround(stone+new Vector3(-3.4f,0,1.1f));
            Vector3 home=mora.position;
            found.Shot(0,"El trozo del sello en la pata del gato",CutsceneFrame.Facing,new Vector3(1.2f,.78f,1.4f),Vector3.up*.46f,39,cat);
            found.Sound(.15f,SoundKeys.Place,cat,.5f);
            found.Move(.5f,"Mora llega por la curva del claro",mora,1.75f,.75f,verge,end);
            ContraplanoDelFragmento(found,mora,cat);
            found.Animate(2.65f,"Reconoce la muesca",mora,"Senalar|Hablar");
            found.Line(2.8f,mora,"Mora","Es un trozo de un ancla antigua. Guárdalo.",3f);
            found.Line(5.8f,mora,"Mora","Lleva las tablas al puente. Te espero allí.",2.7f);
            found.Shot(7.2f,"El sendero de regreso",CutsceneFrame.World,stone+new Vector3(-1,2.15f,-3.5f),verge+Vector3.up*.65f,54);
            var leave=found.Move(7.3f,"Vuelve al puente",mora,2f,2f,end,verge);leave.setYaw=true;leave.yaw=mora.eulerAngles.y;
            found.Piece(7.4f,"Guarda el fragmento",held,CutscenePieceAction.Hide);
            found.Return(9.1f,1.35f);
            var reset=found.Move(9.95f,"Mora espera junto al puente",mora,0,-1,home);
            reset.setYaw=true;reset.yaw=mora.eulerAngles.y;
            AddCutscene(stage,"Mora reconoce el fragmento","valdara.corto_fragmento",found,runner,cat,RecogidaDelMojon,
                new[]{"llegada_plaza","ancla/activada"},enemy,8,.15f);
        }

        // Si la segunda tabla se recogió antes que el fragmento, el puente sigue siendo reparable.
        // Mora ya vive en la plaza cuando el gato vuelve del claro con la pieza.
        static void CortoFragmentoTardio(Transform stage,DialogueRunner runner,Transform cat,Transform mora)
        {
            var s=new CutsceneScript();
            s.Shot(0,"La pieza también llega si se recogió más tarde",CutsceneFrame.Pair,
                new Vector3(1.3f,.92f,-.5f),new Vector3(0,.55f,.47f),46,mora,cat);
            s.Animate(.55f,"Mora reconoce las dos muescas",mora,"Senalar|Hablar");
            s.Sound(.65f,SoundKeys.Place,mora,.6f);
            s.Line(1.0f,mora,"Mora","Es un trozo de un ancla antigua. Guárdalo. Esas dos muescas encajan en los soportes.",4.4f);
            s.Return(7.0f,1.25f);
            AddCutscene(stage,"El fragmento vuelve a la plaza","valdara.corto_fragmento_tardio",s,runner,cat,
                RecogidaDelMojon,new[]{"valdara.corto_fragmento","ancla/activada"},mora,4,.2f);
        }

        static void CortoArraigo(Transform stage,DialogueRunner runner,Transform cat,AnchorSite chosen,AnchorSite other,bool storage)
        {
            var s=new CutsceneScript();
            var post=stage;
            Vector3 vistaSoporte = post.position + new Vector3(-1.0f, 1.08f, -1.18f);
            Vector3 fragmento = post.position + Vector3.up * .85f;
            s.Shot(0,"El fragmento entre los aros de bronce",CutsceneFrame.World,vistaSoporte,fragmento,42);
            s.Sound(.25f,SoundKeys.Place,post,.75f);
            s.Sound(.88f,SoundKeys.BellAnswer,post,.72f);

            // El depósito se mira desde la puerta y desde algo arriba: lo que guarda, delante; los muros, de fondo.
            Vector3 eyeShed=DepositCenter+new Vector3(-3.55f,1.82f,-.3f);
            Vector3 insideShed=DepositCenter+new Vector3(.1f,.18f,.03f);
            Vector3 eyeBridge=Footbridge+new Vector3(0,2.95f,-5.7f);
            Vector3 deck=Footbridge+Vector3.up*.40f;
            s.Shot(1.6f,"La entrada del depósito o el tablero real de la pasarela",CutsceneFrame.World,
                storage?eyeShed:eyeBridge,storage?insideShed:deck,storage?44:49);
            var stores=ProvisionesDelDeposito(stage,chosen.Label);
            if (storage)
            {
                // Qué se protege (provisiones y cuerda) y cómo: las raíces ceden y un cerco de luz se cierra alrededor.
                s.Piece(1.6f,"Las provisiones y la cuerda con gancho",stores,CutscenePieceAction.Show);
                var ring=stores.Find("Cerco del arraigo");
                for (int i=0;i<ring.childCount;i++)
                    s.Piece(2.55f+.055f*i,"El arraigo cierra su cerco",ring.GetChild(i),CutscenePieceAction.Show);
                s.Piece(5.55f,"Termina la mirada al depósito",stores,CutscenePieceAction.Hide);
            }
            else
            {
                s.Piece(5.64f,"En la visión se ve lo que quedaría sin ancla",stores,CutscenePieceAction.Show);
                s.Piece(7.96f,"La visión se cierra",stores,CutscenePieceAction.Hide);
            }
            var opening=Group("Raíces que se apartan de "+chosen.Label,stage);
            opening.position=storage ? DepositCenter+new Vector3(-1.65f,0,0) : Footbridge;
            RaicesDelPresagio(opening,!storage);
            opening.gameObject.SetActive(false);
            s.Piece(1.6f,"Las raíces cruzan el paso elegido",opening,CutscenePieceAction.Show);
            Vector3 edge=storage ? Vector3.forward*1.06f : Vector3.right*1.14f;
            s.Move(2.3f,"Las raíces retroceden hacia la orilla",opening,.60f,.85f,
                opening.position,opening.position+edge,opening.position+edge*1.2f-Vector3.up*.20f);
            s.Add(CutsceneStepKind.Scale,2.3f,"Las ramas se recogen bajo el borde",opening,1.95f).scale=.065f;
            s.Piece(4.4f,"El paso ha quedado despejado",opening,CutscenePieceAction.Hide);
            // Se nombra el destino elegido mientras está en pantalla, antes de enseñar el otro.
            s.Line(2.65f, cat, "Tú", storage ? "El depósito estará a salvo esta noche." : "La pasarela estará a salvo esta noche.", 2.7f);
            var vision=Group("Visión del sitio sin fragmento: "+other.Label,stage);
            vision.position=storage ? Footbridge : DepositCenter+new Vector3(-1.65f,0,0);
            RaicesDelPresagio(vision,storage);
            vision.localScale=Vector3.one*.01f;
            vision.gameObject.SetActive(false);
            s.Shot(5.55f,"El lugar sin ancla, por un instante",CutsceneFrame.World,
                storage?eyeBridge:eyeShed,storage?deck:insideShed,storage?50:44);
            s.Sound(5.8f,SoundKeys.BellNoAnswer,other.transform,.45f);
            s.Piece(5.65f,"Asoma la consecuencia del otro lugar",vision,CutscenePieceAction.Show);
            s.Add(CutsceneStepKind.Scale,5.67f,"Las raíces cierran el lugar de la visión",vision,1.1f).scale=1;
            s.Piece(7.96f,"La visión termina; el cambio real ocurre al amanecer",vision,CutscenePieceAction.Hide);
            // La visión corta de vuelta a la plaza antes de devolver el mando. El trayecto
            // desde el interior del depósito hasta el gato atravesaba el muro y la copa de un árbol.
            s.Shot(7.96f,"La visión devuelve la mirada al fragmento",CutsceneFrame.World,vistaSoporte,fragmento,42);
            s.Return(8.35f,1.25f);
            AddCutscene(stage,"El lugar protegido: "+chosen.Label,chosen.PersistentId+".corto",s,runner,cat,
                "ancla/eleccion/"+chosen.PersistentId,new[]{"amanecer"},post,5,.25f);
        }

        // Antes del amanecer el depósito solo enseña una caja sellada: mientras el corto lo mira, lo que guarda está a la vista
        // (dos sacos de provisiones y la cuerda con gancho) con el cerco de luz del arraigo, trazo a trazo y apagado.
        static Transform ProvisionesDelDeposito(Transform stage,string choice)
        {
            string nombre="Lo que guarda el depósito: "+choice;
            Remove(stage,nombre);
            var stores=Group(nombre,stage);
            stores.position=DepositCenter;
            var sack=Mat("Arpillera de las provisiones",new Color(.50f,.40f,.26f));
            var tie=Mat("Atadura del saco",new Color(.22f,.11f,.07f));
            var wood=Mat("MaderaCalida",new Color(.55f,.36f,.22f));
            foreach (var at in new[]{new Vector3(.02f,0,-.64f),new Vector3(.1f,0,.62f)})
            {
                // Saco lleno: cuerpo ancho y recto, cuello atado y dos orejas de tela.
                var bag=Group("Saco de provisiones",stores);
                bag.localPosition=at;
                Part(PrimitiveType.Capsule,"Cuerpo",bag,new Vector3(0,.21f,0),new Vector3(.42f,.23f,.36f),sack);
                Part(PrimitiveType.Cylinder,"Fondo asentado",bag,new Vector3(0,.07f,0),new Vector3(.40f,.07f,.34f),sack);
                Part(PrimitiveType.Cylinder,"Cuello",bag,new Vector3(0,.46f,0),new Vector3(.13f,.05f,.12f),sack);
                Part(PrimitiveType.Cylinder,"Atadura",bag,new Vector3(0,.47f,0),new Vector3(.16f,.018f,.15f),tie);
                foreach (float side in new[]{-1f,1f})
                    Part(PrimitiveType.Cube,"Oreja de tela",bag,new Vector3(0,.55f,side*.055f),new Vector3(.05f,.12f,.07f),sack,
                        Quaternion.Euler(side*34f,0,0));
                Part(PrimitiveType.Cube,"Marca cosida",bag,new Vector3(-.205f,.23f,0),new Vector3(.012f,.025f,.17f),tie);
                Part(PrimitiveType.Cube,"Marca cosida",bag,new Vector3(-.205f,.23f,0),new Vector3(.012f,.17f,.025f),tie);
            }
            Part(PrimitiveType.Cube,"Caja baja",stores,new Vector3(-.4f,.1f,.02f),new Vector3(.44f,.2f,.56f),wood);
            var rope=Group("Cuerda enrollada con su gancho",stores);
            rope.localPosition=new Vector3(-.4f,.2f,.02f);
            var fiber=Mat("Cáñamo claro de la cuerda",new Color(.80f,.62f,.34f));
            var metal=Mat("Hierro claro del gancho",new Color(.66f,.72f,.74f));
            var coil=new Vector3[52];
            for (int i=0;i<coil.Length;i++)
            {
                float a=i*.39f;
                coil[i]=new Vector3(Mathf.Cos(a)*.17f,.02f+i*.0013f,Mathf.Sin(a)*.21f);
            }
            Hebra(rope,"Cabo enrollado",coil,.04f,fiber);
            // El gancho, de pie sobre el rollo y de frente a la mirada: se reconoce por su forma.
            Hebra(rope,"Cabo hasta el gancho",new[]{coil[coil.Length-1],new Vector3(0,.14f,.02f),new Vector3(0,.2f,.02f)},.032f,fiber);
            Hebra(rope,"Gancho curvo",new[]{new Vector3(0,.2f,.02f),new Vector3(0,.36f,.02f),new Vector3(0,.42f,.06f),
                new Vector3(0,.43f,.13f),new Vector3(0,.39f,.19f),new Vector3(0,.31f,.2f),new Vector3(0,.28f,.16f)},.045f,metal);
            var lamp=Group("Luz sobre las provisiones",stores).gameObject.AddComponent<Light>();
            lamp.transform.localPosition=new Vector3(-.9f,1.2f,0);
            lamp.type=LightType.Point;
            lamp.color=new Color(1f,.9f,.74f);
            lamp.range=3.2f;
            lamp.intensity=1.0f;
            lamp.shadows=LightShadows.None;
            var glow=Mat("Luz del arraigo",new Color(1f,.72f,.28f),true);
            var ring=Group("Cerco del arraigo",stores);
            for (int i=0;i<28;i++)
            {
                float a=Mathf.PI+i*Mathf.PI*2f/28f;
                Part(PrimitiveType.Cube,"Tramo del cerco",ring,new Vector3(.02f+Mathf.Cos(a)*.98f,.03f,Mathf.Sin(a)*1.05f),
                    new Vector3(.06f,.03f,.18f),glow,Quaternion.Euler(0,-a*Mathf.Rad2Deg,0)).SetActive(false);
            }
            stores.gameObject.SetActive(false);
            return stores;
        }

        /// <summary>Rehace solo los dos cortos de la elección del arraigo en la escena abierta (R2).</summary>
        [MenuItem("El Bosque/Cortos/Rehacer los cortos del arraigo (R2)")]
        public static void ApplyCortosDelArraigo()
        {
            var scene=SceneManager.GetActiveScene();
            if (scene.path!=ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var world=scene.GetRootGameObjects().Single(g=>g.name=="Mundo").transform;
            var post=world.Find(GrupoClaridad+"/Derivación junto al pozo");
            var sites=world.GetComponentsInChildren<AnchorSite>(true);
            var bridge=sites.Single(site=>site.PersistentId=="valdara.ancla_atajo");
            var depot=sites.Single(site=>site.PersistentId=="valdara.ancla_deposito");
            var runner=Object.FindAnyObjectByType<DialogueRunner>();
            var cat=Object.FindAnyObjectByType<CatMotor>().transform;
            foreach (var site in new[]{bridge,depot})
            {
                Remove(post,"El lugar protegido: "+site.Label);
                Remove(post,"Raíces que se apartan de "+site.Label);
                Remove(post,"Visión del sitio sin fragmento: "+site.Label);
                Remove(post,"Lo que guarda el depósito: "+site.Label);
            }
            CortoArraigo(post,runner,cat,bridge,depot,false);
            CortoArraigo(post,runner,cat,depot,bridge,true);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        [MenuItem("El Bosque/Valdara/Actualizar las raíces de los dos presagios")]
        public static void ApplyRaicesDeLosPresagios()
        {
            var scene=SceneManager.GetActiveScene();
            if (scene.path!=ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var cortos=scene.GetRootGameObjects().Single(g=>g.name=="Mundo").GetComponentsInChildren<Cutscene>(true);
            foreach (bool puente in new[]{true,false})
            {
                string id=puente?"valdara.ancla_deposito.corto":"valdara.ancla_atajo.corto";
                var corto=cortos.Single(c=>c.PersistentId==id);
                var vista=corto.Steps.Single(step=>step.kind==CutsceneStepKind.Piece &&
                    step.pieceAction==CutscenePieceAction.Show && Mathf.Approximately(step.start,5.65f)).target;
                RaicesDelPresagio(vista,puente);
            }
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void RaicesDelPresagio(Transform vista,bool puente)
        {
            // Se conservan la pieza que anima el corto y su escala inicial, a ambos lados de la elección.
            const string grupo="Raíces trabadas";
            Remove(vista,grupo);
            while (vista.Find("Raíz de la otra orilla")) Remove(vista,"Raíz de la otra orilla");
            var conjunto=Group(grupo,vista);
            conjunto.localRotation=Quaternion.Euler(0,puente?0:90,0);
            conjunto.gameObject.AddComponent<MeshFilter>().sharedMesh=MallaDeRaicesDelPresagio();
            conjunto.gameObject.AddComponent<MeshRenderer>().sharedMaterials=new[]{
                AssetDatabase.LoadAssetAtPath<Material>(Root+"/Materials/Sendero/Sendero corteza.mat"),
                AssetDatabase.LoadAssetAtPath<Material>(Root+"/Materials/Corazon/Corazon corteza parda.mat")};
        }

        // Tres guías leñosas de 8–14 cm en los nacimientos; las puntas y las horquillas se afinan
        // a ambos lados del paso. Las alturas pertenecen al eje de la rama, no al grosor del tubo.
        static Mesh MallaDeRaicesDelPresagio()
        {
            const string ruta=Root+"/Art/Models/EnredoDeLaPasarela.asset";
            var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(ruta);
            if (mesh) return mesh;
            mesh=new Mesh{ name="Raíces del arraigo sobre el paso" };
            var vertices=new List<Vector3>();
            var uv=new List<Vector2>();
            var indices=new[]{new List<int>(),new List<int>()};

            void Raiz(int tono,float radio,float punta,params Vector3[] centros)
            {
                const int lados=9, muestrasPorTramo=5;
                int primero=vertices.Count,total=(centros.Length-1)*muestrasPorTramo;
                Vector3 previo=centros[0],horizontal=Vector3.forward;
                float largo=0;
                for (int n=0;n<=total;n++)
                {
                    int tramo=Mathf.Min(n/muestrasPorTramo,centros.Length-2);
                    float t=(float)(n-tramo*muestrasPorTramo)/muestrasPorTramo;
                    Vector3 a=centros[Mathf.Max(tramo-1,0)],b=centros[tramo],c=centros[tramo+1],d=centros[Mathf.Min(tramo+2,centros.Length-1)];
                    Vector3 centro=CCatmull(a,b,c,d,t);
                    Vector3 tangente=(CCatmull(a,b,c,d,t+.005f)-CCatmull(a,b,c,d,t-.005f)).normalized;
                    horizontal=Vector3.ProjectOnPlane(horizontal,tangente).normalized;
                    Vector3 vertical=Vector3.Cross(tangente,horizontal);
                    largo+=Vector3.Distance(previo,centro);
                    previo=centro;
                    float radioLocal=Mathf.Lerp(radio,punta,Mathf.Pow((float)n/total,1.5f));
                    for(int k=0;k<=lados;k++)
                    {
                        float ang=2*Mathf.PI*k/lados;
                        float fibra=1f+.065f*Mathf.Cos(3*ang+n*.10f);
                        vertices.Add(centro+radioLocal*fibra*(Mathf.Cos(ang)*horizontal+.9f*Mathf.Sin(ang)*vertical));
                        uv.Add(new Vector2((float)k/lados,largo/.45f));
                        if(n==0 || k==lados) continue;
                        int v=primero+(n-1)*(lados+1)+k,w=v+lados+1;
                        indices[tono].Add(v);indices[tono].Add(v+1);indices[tono].Add(w);
                        indices[tono].Add(w);indices[tono].Add(v+1);indices[tono].Add(w+1);
                    }
                }
            }
            Vector3 P(float x,float y,float z)=>new Vector3(x,y,z);
            // Desde la esquina izquierda, el primer brote se engancha al borde opuesto.
            Raiz(0,.070f,.012f,P(-.85f,-.035f,-.44f),P(-.68f,.18f,-.39f),P(-.44f,.34f,-.31f),P(-.02f,.28f,-.21f),P(.35f,.17f,-.33f),P(.65f,.125f,-.27f),P(.81f,-.025f,-.13f));
            Raiz(1,.032f,.004f,P(-.44f,.34f,-.31f),P(-.27f,.28f,-.46f),P(-.19f,.10f,-.59f),P(-.01f,.011f,-.69f));
            Raiz(0,.021f,.003f,P(.33f,.18f,-.32f),P(.43f,.13f,-.14f),P(.56f,.04f,-.04f),P(.68f,.008f,.015f));
            // La segunda entra por la derecha y pasa por debajo de la primera en el centro.
            Raiz(1,.061f,.010f,P(.84f,-.032f,.39f),P(.64f,.15f,.35f),P(.51f,.26f,.12f),P(.22f,.31f,.035f),P(-.09f,.16f,-.19f),P(-.46f,.092f,-.07f),P(-.79f,-.02f,-.11f));
            Raiz(1,.030f,.004f,P(.49f,.265f,.115f),P(.41f,.20f,.30f),P(.19f,.086f,.45f),P(.13f,.012f,.64f));
            Raiz(0,.020f,.003f,P(.19f,.084f,.45f),P(-.02f,.067f,.47f),P(-.095f,.008f,.55f));
            // El último arco es más bajo, con una horquilla a ras de las tablas.
            Raiz(0,.047f,.007f,P(-.81f,-.024f,.35f),P(-.60f,.095f,.39f),P(-.40f,.23f,.31f),P(-.13f,.22f,.41f),P(.24f,.09f,.27f),P(.61f,.024f,.42f),P(.77f,-.02f,.48f));
            Raiz(1,.024f,.003f,P(-.40f,.23f,.31f),P(-.31f,.18f,.12f),P(-.42f,.075f,.04f),P(-.63f,.010f,.03f));
            mesh.SetVertices(vertices);mesh.SetUVs(0,uv);mesh.subMeshCount=indices.Length;
            for (int i=0;i<indices.Length;i++) mesh.SetTriangles(indices[i],i);
            mesh.RecalculateNormals();mesh.RecalculateBounds();
            AssetDatabase.CreateAsset(mesh,ruta);
            return mesh;
        }

        static void EncuadrarElMapa(CutsceneScript s,Transform map)
        {
            Vector3 centro=map.position;
            Vector3 marca=map.TransformPoint(new Vector3(.30f,-.085f,0));
            // El eje Y del papel apunta al rótulo VALDARA; se lee desde su borde inferior.
            Vector3 general=centro-map.up*.55f+Vector3.up*.88f;
            s.Shot(1.75f,"Mapa abierto en la mesa",CutsceneFrame.World,general,centro,49);
            var detalle=s.Shot(3.1f,"Acercarse a la casa dibujada",CutsceneFrame.World,general,centro,49);
            CutsceneScript.Slide(detalle,1.15f,marca-map.up*.24f+Vector3.up*.41f,marca,39);
        }

        static void CortoPlano(Transform stage,DialogueRunner runner,Transform cat,Transform map,Transform mora,Transform solar)
        {
            var s=new CutsceneScript();
            Vector3 at=map.position;
            s.Shot(0,"Mora se gira hacia la mesa",CutsceneFrame.World,at+new Vector3(1.7f,1.35f,-1.7f),
                Vector3.Lerp(at,mora.position+Vector3.up*.5f,.36f),48);
            s.Turn(.2f,"Mira el plano",mora,map,.35f);
            s.Animate(.6f,"Mora señala su marca",mora,"Senalar|Hablar");
            s.Sound(.8f,SoundKeys.Place,map,.38f);
            EncuadrarElMapa(s,map);
            s.Shot(4.9f,"La marca cae en el centro del mismo plano sobre el solar vacío",CutsceneFrame.World,
                solar.position+new Vector3(5.5f,4.1f,.4f),solar.position+Vector3.up*.10f,49);
            s.Line(5.05f,mora,"Mora","En el papel hay una casa. Desde aquí deberíamos ver su tejado.",3.7f);
            var back=s.Turn(7.9f,"Mora vuelve a la plaza",mora,null,.4f);
            back.setYaw=true;back.yaw=mora.eulerAngles.y;
            s.Return(8.9f,1.2f);
            AddCutscene(stage,"La marca y el terreno","valdara.corto_mapa_de_mora",s,runner,cat,"mora_explanada",
                new[]{"molino_restaurado"},map,6f,.15f);
        }
    }
}
