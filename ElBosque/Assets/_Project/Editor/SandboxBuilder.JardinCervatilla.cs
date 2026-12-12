using System;
using System.Linq;
using System.Collections.Generic;
using ElBosque.Dialogue;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        public static void PrepareGardenFawnReport(Talker lira)
        {
            const string first = "eco_fuente_familia", found = "eco_fuente_conducto", again = "eco_fuente_regreso";
            var dialogue = lira.Conversation;
            dialogue.Nodes.RemoveAll(node => node.id == first || node.id == again || node.id == found);
            dialogue.Nodes.Add(Node(first, setFlag: GardenFawnInvestigation.ToldLira, lines: new[]{
                Line("Tú","Ni mi pregunta ni el guijarro cambiaron su espera. El cilindro repitió hasta el momento en que alzó la cara."),
                Line("Tú","Su familia dejó escrito que la habían perdido antes de que apareciera la figura."),
                Line("Lira","Entonces podemos detener esa espera. Busca la estela del mismo sello que el cilindro: las tres gotas.") }));
            dialogue.Nodes.Add(Node(found,setFlag:GardenFawnInvestigation.ToldLira,lines:new[]{
                Line("Tú","Dejé un guijarro en la concha. La figura siguió esperando y el cilindro repitió su gesto. Su familia la había perdido antes."),
                Line("Tú","Seguí las raíces de la estela que lleva el sello del cilindro. Entran en el invernadero."),
                Line("Lira","Entonces ya sabes adónde lleva el conducto de las tres gotas. Anota dónde termina, junto al testimonio de su familia.") }));
            dialogue.Nodes.Add(Node(again, lines:new[]{Line("Lira","Vuelve al Jardín por el arco de raíces bajo este árbol. Llévate lo que averiguaste sobre la niña y las tres gotas.")}));
            EditorUtility.SetDirty(dialogue);
            var entries = new List<(string flag,string node,bool quiet)> {
                (GardenFawnInvestigation.ToldLira,again,true), (GardenFawnInvestigation.Conduit,found,false), (GardenFawnInvestigation.Classified,first,false) };
            var rows = new SerializedObject(lira).FindProperty("laterEntries");
            for(int i=0;i<rows.arraySize;i++)
            {
                var row = rows.GetArrayElementAtIndex(i);
                string node = row.FindPropertyRelative("node").stringValue;
                if(node != first && node != again && node != found)
                    entries.Add((row.FindPropertyRelative("flag").stringValue,node,row.FindPropertyRelative("reminderOnly").boolValue));
            }
            ShippingDialogue(lira,entries.ToArray());
        }

        public static void PrepareGardenFawnInvestigation(Transform world)
        {
            var basin = world.Find("Fuente");
            var figure = basin.Find("Cervatilla de la fuente/Cervatilla");
            var loop = basin.GetComponentInChildren<GardenFountainLoop>(true);
            if (!figure || !loop) throw new InvalidOperationException("Construye primero la fuente, su cervatilla y el ciclo de la tiza.");
            const string name = "La niña de la fuente";
            Remove(basin, name);
            var root = Group(name, basin);
            var encounter = root.gameObject.AddComponent<GardenFawnInvestigation>();
            SetRef(encounter, "figure", figure);
            SetRef(encounter, "fountain", loop);
            SetRef(encounter, "player", Object.FindAnyObjectByType<PlayerInputReader>());
            SetRef(encounter, "view", Camera.main);
            // La respiración anterior se conserva hasta que el gato haya examinado las estelas.
            SetRef(encounter,"ambientBreathing",figure.GetComponent<Hover>());
            SetRef(encounter,"figureLight",figure.parent.GetComponentInChildren<Light>(true));

            const string modelFolder = Root + "/Art/Models/ExpedicionJardin/";
            var meshes = AssetDatabase.LoadAllAssetsAtPath(modelFolder + "EcoDeLaFuente.fbx").OfType<Mesh>()
                .ToDictionary(m => m.name);
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(modelFolder + "PigmentosDelCilindro.png");
            if (!texture) throw new InvalidOperationException("Falta el atlas de pigmentos de la fuente.");
            const string surfacePath = modelFolder + "Pigmentos del cilindro.mat";
            var surface = AssetDatabase.LoadAssetAtPath<Material>(surfacePath);
            if (!surface)
            {
                surface = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(surface,surfacePath);
            }
            surface.SetTexture("_BaseMap",texture);
            surface.SetColor("_BaseColor",Color.white);
            surface.SetFloat("_Smoothness",.30f);
            EditorUtility.SetDirty(surface);

            Transform Piece(string mesh, string label, Transform parent, Vector3 at, float scale = 1f)
            {
                var part = Group(label,parent);
                part.localPosition = at;
                part.localScale = Vector3.one*scale;
                part.gameObject.AddComponent<MeshFilter>().sharedMesh = meshes[mesh];
                part.gameObject.AddComponent<MeshRenderer>().sharedMaterial = surface;
                return part;
            }

            Transform At(Transform parent, string label, Vector3 pos)
            {
                var marker = Group(label, parent);
                marker.localPosition = pos;
                return marker;
            }
            void Station(Transform site, string id, GardenFawnStation.Kind kind)
            {
                var station = site.gameObject.AddComponent<GardenFawnStation>();
                SetString(station, "persistentId", id);
                SetInt(station, "priority", 5);
                SetInt(station, "kind", (int)kind);
                SetRef(station, "encounter", encounter);
            }
            Transform Furnish(string key, string label, Vector3 feet, float scale, float yaw)
            {
                var asset = AssetDatabase.LoadAssetAtPath<GameObject>(ReadingModels + "/Mobiliario/" + key + ".fbx");
                if (!asset) throw new InvalidOperationException("Falta el mueble " + key);
                var furnishing = ((GameObject)PrefabUtility.InstantiatePrefab(asset, root)).transform;
                furnishing.name = label;
                furnishing.SetLocalPositionAndRotation(feet, Quaternion.Euler(0, yaw, 0));
                furnishing.localScale = Vector3.one * scale;
                foreach (var mesh in furnishing.GetComponentsInChildren<MeshRenderer>(true))
                    mesh.sharedMaterials = mesh.sharedMaterials.Select(ReadingMaterial).ToArray();
                return furnishing;
            }
            // Se repite la misma talla de cerámica en el paseo, hasta la concha que admite el guijarro.
            foreach (var place in new[]{ new Vector3(-1.26f,1.005f,1.86f), new Vector3(-2.56f,1.005f,.38f) })
                Piece("Concha","Concha del paseo",root,place,.72f);
            var rim = Piece("Concha","Concha de la espera",root,new Vector3(-1.48f,.76f,-2.08f),1.27f);
            var watch = At(rim,"A la altura del brocal",new Vector3(0,.18f,-.32f));
            Station(watch,GardenFawnInvestigation.Fawn,GardenFawnStation.Kind.Rim);
            SetRef(encounter,"watchPoint",watch);
            var stoneOnRim = Piece("Guijarro","Guijarro dejado por el gato",rim,new Vector3(0,.087f,-.025f));
            SetRef(encounter,"placedStone",stoneOnRim.gameObject);
            stoneOnRim.gameObject.SetActive(false);

            var bench = world.Cast<Transform>().First(t => t.name == "Banco" && Vector3.Distance(t.localPosition,new Vector3(-3f,0,-2.9f)) < .3f);
            var stone = Piece("Guijarro","Guijarro azul sobre el banco",root,
                root.InverseTransformPoint(bench.TransformPoint(new Vector3(-.46f,.57f,0))));
            var stoneReach = At(root,"Coger la piedra",root.InverseTransformPoint(bench.TransformPoint(new Vector3(-.46f,.68f,-.37f))));
            Station(stoneReach,GardenFawnInvestigation.Pebble,GardenFawnStation.Kind.Stone);
            SetRef(encounter,"looseStone",stone.gameObject);

            var desk = Furnish("Escabel","Lector de cilindros de la fuente",new Vector3(1.53f,0,-3.20f),.90f,-12);
            Blocker("Pie del lector",desk,new Vector3(0,.19f,0),new Vector3(.50f,.38f,.33f));
            var cylinder = Piece("Cilindro","Cilindro de las tres gotas",desk,new Vector3(0,.53f,0));
            var reader = At(cylinder,"Activar la manivela",new Vector3(0,.10f,-.19f));
            Station(reader,GardenFawnInvestigation.Cylinder,GardenFawnStation.Kind.Recorder);
            SetRef(encounter,"cylinderPoint",reader);
            var copy = At(cylinder,"Proyección de la vuelta grabada",new Vector3(0,.22f,0));
            copy.gameObject.AddComponent<MeshFilter>().sharedMesh = figure.GetComponent<MeshFilter>().sharedMesh;
            copy.gameObject.AddComponent<MeshRenderer>().sharedMaterials = figure.GetComponent<MeshRenderer>().sharedMaterials;
            copy.localScale = Vector3.one*.72f;
            // La copia apunta al mismo arco que el original.
            copy.rotation = figure.rotation;
            SetRef(encounter,"projection",copy);
            copy.gameObject.SetActive(false);

            var cabinet = Furnish("Armario","Armario familiar en el camino a la alcoba oeste",new Vector3(-5.10f,0,-5.10f),.70f,-30);
            Blocker("Costados del armario",cabinet,new Vector3(0,1.03f,0),new Vector3(1.88f,2.06f,.76f));
            var tray = Piece("Bandeja","Bandeja con asa de latón",cabinet,new Vector3(.28f,.76f,-.44f));
            SetRef(encounter,"tray",tray);
            var grip = At(cabinet,"Tirar de la bandeja",new Vector3(.28f,.86f,-.74f));
            Station(grip,GardenFawnInvestigation.Cabinet,GardenFawnStation.Kind.Cupboard);

            var paper = Piece("Legajo","Legajo de la familia",tray,new Vector3(0,.048f,0));
            SetRef(encounter,"folio",paper.gameObject);
            var bookPoint = At(tray,"Registro recogido de la bandeja",new Vector3(0,.18f,-.13f));
            var readerFeet = At(cabinet,"Lectura desde el camino",new Vector3(.25f,0,-1.66f));
            var inspect = bookPoint.gameObject.AddComponent<InspectionPoint>();
            SetString(inspect,"persistentId",GardenFawnInvestigation.FamilyRecord);
            SetString(inspect,"requiredFlag",GardenFawnInvestigation.Drawer);
            SetString(inspect,"label","el registro familiar");
            SetString(inspect,"title","El registro del accidente");
            SetRef(inspect,"actorPoint",readerFeet);
            SetRef(inspect,"subject",paper.transform);
            SetRef(inspect,"director",Object.FindAnyObjectByType<CameraDirector>());
            Set(inspect,"readFromReach",p=>p.boolValue=true);
            SetInt(inspect,"priority",5);
            SetFloat(inspect,"readSeconds",.30f);
            ConfigureBook(inspect,"FamiliaFuente",2);
            SetRef(bookPoint.GetComponent<BookReading>(),"foliosEnMesa",paper.gameObject);
            var family = Evidence("FamiliaDeLaFuente","jardin_registro_familia","El registro de la familia",
                "Dos pliegos bajo el sello de las tres gotas documentan la muerte en el accidente y la primera proyección al atardecer siguiente.",Provenance.ProtectedAnchor);
            var result = Evidence("EcoDeLaFuente","jardin_prueba_eco","La niña de la fuente",
                "La grabación coincide con la espera. La figura no incorporó la pregunta ni el guijarro nuevo. El registro familiar sitúa el accidente antes de la primera proyección.",Provenance.ProtectedAnchor);
            var database = GardenDatabase();
            if (!database) throw new InvalidOperationException("Falta GameDatabase.asset para guardar las pruebas del Jardín.");
            foreach (var card in new[]{family,result})
                if (!database.Evidence.Contains(card)) { database.Evidence.Add(card); EditorUtility.SetDirty(database); }
            SetRef(inspect,"evidence",family);
            SetString(inspect,"evidenceWhere","Registro familiar en el armario sobre porcelana · Jardín del Último Atardecer");
            SetRef(encounter,"conclusion",result);
        }
    }
}
