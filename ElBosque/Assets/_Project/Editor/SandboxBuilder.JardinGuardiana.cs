using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using UnityEditor.Events;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Jardín/Aplicar el encuentro de la Guardiana")]
        public static void ApplyGardenGuardian()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.name != "JardinUltimo") throw new InvalidOperationException("Abre JardinUltimo.");
            PrepareGardenGuardian(GameObject.Find("Mundo").transform);
            EditorSceneManager.MarkSceneDirty(scene);
        }
        static void PrepareGardenGuardian(Transform world)
        {
            var terrace = world.Find("Terraza de la Guardiana");
            var stag = terrace.Find("Guardiana del Crepúsculo");
            var shrine = world.Find("Santuario de los cristales");
            const string name = "Las sujeciones del crepúsculo";
            Remove(world,name);
            var root = Group(name,world);
            var fight = root.gameObject.AddComponent<GardenGuardian>();
            var cat = Object.FindAnyObjectByType<CatMotor>();
            SetRef(fight,"cat",cat);
            SetRef(fight,"director",Object.FindAnyObjectByType<CameraDirector>());
            SetRef(fight,"saves",Object.FindAnyObjectByType<SaveSystem>());
            SetRef(fight,"stagBody",stag.Find("Cierva_Guardiana"));
            SetRef(fight,"antlers",stag.Find("Cierva_Astas"));
            Transform Point(string label,Vector3 position)
            {
                var t = Group(label,root);
                t.position = position;
                return t;
            }
            void Station(string label,string id,Vector3 pos)
            {
                var station = Point(label,pos).gameObject.AddComponent<GardenGuardianStation>();
                SetString(station,"persistentId",id);
                SetInt(station,"priority",7);
                SetRef(station,"guardian",fight);
            }
            Station("El aliento de la Guardiana",GardenGuardian.Stag,stag.position+new Vector3(-1.72f,.70f,-.52f));
            Vector3 inscription = shrine.position + new Vector3(0,.57f,-.83f);
            Station("Inscripción del principio de Cambio",GardenGuardian.Shrine,inscription);
            SetRef(fight,"shrine",Point("Base de la campanilla",inscription));
            SetRef(fight,"retreat",Point("Peldaño de regreso",new Vector3(1.8f,.04f,7.15f)));
            var oldRoot = terrace.Cast<Transform>().First(t=>t.name=="Estela (sujeción)").Find("Estela_Raices");
            var rootMaterial = oldRoot.GetComponent<MeshRenderer>().sharedMaterials[0];
            var golden = shrine.Find("Santuario_Cristales").GetComponent<MeshRenderer>().sharedMaterials[0];
            var bindings = terrace.Cast<Transform>().Where(t=>t.name=="Estela (sujeción)").OrderBy(t=>t.localPosition.x).ToArray();
            if (bindings.Length != 3) throw new InvalidOperationException("Se necesitan las tres estelas investigadas en C05.01.");
            string[] signs = {"corola","sol","gotas"};
            var knots = new GardenBinding[3];
            for (int i=0;i<bindings.Length;i++)
            {
                var t = Point("Nudo de la estela " + signs[i],bindings[i].TransformPoint(new Vector3(0,.48f,-.74f)));
                t.rotation = bindings[i].rotation;
                knots[i] = t.gameObject.AddComponent<GardenBinding>();
                SetRef(knots[i],"guardian",fight);
                SetString(knots[i],"sign","jardin.sujecion." + signs[i]);
                var rootKnot = Group("Raíces trenzadas",t);
                rootKnot.localScale = Vector3.one * .52f;
                rootKnot.localPosition = new Vector3(0,-.40f,0);
                var source = bindings[i].Find("Estela_Raices");
                rootKnot.gameObject.AddComponent<MeshFilter>().sharedMesh = source.GetComponent<MeshFilter>().sharedMesh;
                rootKnot.gameObject.AddComponent<MeshRenderer>().sharedMaterials = source.GetComponent<MeshRenderer>().sharedMaterials;
                var hit = rootKnot.gameObject.AddComponent<BoxCollider>();
                hit.center = new Vector3(0,.71f,0);
                hit.size = new Vector3(1.6f,1.35f,.75f);
                var relief = bindings[i].GetComponentInChildren<GardenRootSupport>(true).transform.Find("Relieve de " +
                    (i==0 ? "Corola" : i==1 ? "Atardecer" : "Gotas"));
                var open = Group("Sello abierto",t);
                open.localPosition = new Vector3(0,.18f,-.055f);
                open.gameObject.AddComponent<MeshFilter>().sharedMesh = relief.GetComponent<MeshFilter>().sharedMesh;
                open.gameObject.AddComponent<MeshRenderer>().sharedMaterial = golden;
                SetRef(knots[i],"knot",rootKnot);
                SetRef(knots[i],"rootCollider",hit);
                SetRef(knots[i],"openSign",open.gameObject);
                open.gameObject.SetActive(false);
                rootKnot.gameObject.SetActive(false);
            }
            SetRefs(fight,"bindings",knots);
            var lane = Point("Surco que dibuja la embestida",Vector3.zero).gameObject.AddComponent<LineRenderer>();
            lane.sharedMaterial = golden;
            lane.useWorldSpace = true;
            lane.alignment = LineAlignment.View;
            lane.positionCount = 2;
            lane.startWidth = .20f;
            lane.endWidth = .42f;
            lane.enabled = false;
            SetRef(fight,"lane",lane);
            var surge = Group("Extremo de la raíz en tensión",root);
            surge.gameObject.AddComponent<MeshFilter>().sharedMesh = oldRoot.GetComponent<MeshFilter>().sharedMesh;
            surge.gameObject.AddComponent<MeshRenderer>().sharedMaterial = rootMaterial;
            surge.localScale = new Vector3(.60f,.34f,.67f);
            SetRef(fight,"surge",surge);
            surge.gameObject.SetActive(false);
            var growth = Point("Brotes al pie del cristal",shrine.position + new Vector3(.85f,.12f,.73f));
            var sprout = world.GetComponentsInChildren<MeshFilter>(true).First(t=>t.name=="Planta_Maceta");
            growth.gameObject.AddComponent<MeshFilter>().sharedMesh = sprout.sharedMesh;
            growth.gameObject.AddComponent<MeshRenderer>().sharedMaterials = sprout.GetComponent<MeshRenderer>().sharedMaterials;
            growth.gameObject.SetActive(false);
            SetRef(fight,"newGrowth",growth.gameObject);
            var runner=Object.FindAnyObjectByType<DialogueRunner>();
            var fountain=Object.FindAnyObjectByType<GardenFountainLoop>();
            SetRef(fight,"dialogue",runner);SetRef(fight,"fountain",fountain);
            SetRef(fight,"request",SimpleDialogue("Guardiana_LaPeticion",
                Line("Guardiana","Pedí no olvidarla. No pedí quedarme aquí para siempre."),
                Line("Guardiana","Por favor, deja que termine.")));
            var portrait=AddCutscene(root,"La petición de la Guardiana","",new CutsceneScript(),runner,cat.transform,"",Array.Empty<string>(),null,0,0);
            Set(portrait,"skippable",field=>field.boolValue=false);SetRef(fight,"portrait",portrait);
            var film=new CutsceneScript();
            var echo=world.Find("Fuente/Cervatilla de la fuente");
            Vector3 aim=echo.position+Vector3.up*.59f;
            film.Shot(0,"Última vuelta de la cervatilla",CutsceneFrame.World,aim+new Vector3(1.55f,.85f,-2.55f),aim,44);
            film.Sound(1.72f,ElBosque.Audio.SoundKeys.DialWater,echo,.76f);
            var opens=film.Add(CutsceneStepKind.Event,2.12f,"El agua queda libre y se abre el brote");
            UnityEventTools.AddPersistentListener(opens.action,fight.OpenLastSprout);
            Vector3 bud=growth.position+Vector3.up*.16f;
            film.Shot(2.14f,"Dos hojas al pie del cristal",CutsceneFrame.World,bud+new Vector3(.86f,.57f,-1.31f),bud,38);
            film.Return(3.72f,.55f);
            var ending=AddCutscene(root,"El último recuerdo de la fuente","jardin.fin_del_recuerdo",film,
                runner,cat.transform,"",Array.Empty<string>(),null,0,0);
            UnityEventTools.AddPersistentListener(ending.Finished,fight.CompleteLastMemory);
            SetRef(fight,"lastMemory",ending);
            var leaves = new GameObject[3];
            for (int i=0;i<3;i++)
            {
                float angle = 35f + 53f*i;
                Vector3 offset = Quaternion.Euler(0,angle,0) * Vector3.left * .73f;
                leaves[i] = Part(PrimitiveType.Sphere,"Hoja de cristal "+(i+1),root,inscription+offset+Vector3.up*(.35f+i*.13f),
                    new Vector3(.15f,.27f,.083f),golden,Quaternion.Euler(14,angle,22));
                leaves[i].SetActive(false);
            }
            SetRefs(fight,"petals",leaves);
            var sun = Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude).First(l => l.type == LightType.Directional);
            var time = root.gameObject.AddComponent<TimeOfDay>();
            SetRef(time,"sun",sun);
            time.enabled = false;
            SetRef(fight,"exteriorLight",time);
            var testimony = Evidence("TestimonioDeCambio",GardenGuardian.Change,"Testimonio de Cambio",
                "La Guardiana pidió conservar el recuerdo de la familia. Su marca coincide con la inscripción original del santuario. Ella eligió cuándo terminar la proyección.",Provenance.ProtectedAnchor);
            var db = GardenDatabase();
            if (!db.Evidence.Contains(testimony)) { db.Evidence.Add(testimony); EditorUtility.SetDirty(db); }
            SetRef(fight,"testimony",testimony);
        }
    }
}
