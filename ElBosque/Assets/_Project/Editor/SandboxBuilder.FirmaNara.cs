using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Interaction;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void PrepareFirmaNara(Transform world)
        {
            var room = world.Find("Aldea/Biblioteca de Lira/Sala de lectura");
            var lira = room.Find("Puesto de Lira/Lira").GetComponent<Talker>();
            var table = room.Find("Mesa de cotejo");
            var oldBook = table.GetComponentsInChildren<InspectionPoint>(true)
                .Single(point => point.PersistentId == "valdara.biblioteca.copias");
            var source = new SerializedObject(oldBook);

            // La carpeta ocupa la esquina derecha del mueble, delante de los dos volúmenes antiguos.
            const string dossierName = "Carta de Alma y nota aislada";
            var dossier = table.Find(dossierName);
            if (!dossier)
            {
                dossier = Group(dossierName,table);
                Gate(table,dossier.gameObject,"nara_nota_ofrecida");
            }
            dossier.SetLocalPositionAndRotation(new Vector3(.52f,.78f,-.34f), Quaternion.identity);
            var board = LibraryChild(dossier,"Carpeta desatada");
            board.localRotation = Quaternion.Euler(-9f,-4f,0f);
            if (!board.Find("Carpeta índigo"))
            {
                Part(PrimitiveType.Cube,"Carpeta índigo",board,Vector3.zero,new Vector3(.62f,.035f,.43f),
                    Mat("Carpeta de la última campanera",new Color(.25f,.17f,.25f)));
                for (int side=0; side<2; side++)
                {
                    var paper=Part(PrimitiveType.Quad,side==0?"Carta exterior":"Nota del archivo",board,
                        new Vector3(side==0?-.141f:.141f,.021f,0),new Vector3(.267f,.366f,1),
                        TestimonyPage(side==0?"Nara01a":"Nara01b"),Quaternion.Euler(90,0,0)).transform;
                    var corner=Part(PrimitiveType.Cube,"Peso de latón",board,
                        new Vector3(paper.localPosition.x+(side==0?-.108f:.108f),.03f,.16f),
                        new Vector3(.043f,.012f,.034f),Mat("Latón del envío",new Color(.61f,.36f,.13f)));
                    corner.transform.localRotation=Quaternion.Euler(0,side==0?-18:18,0);
                }
            }

            var reach = LibraryChild(dossier,"Borde de la carpeta");
            reach.localPosition = new Vector3(.04f,.024f,-.178f);
            var reader = LibraryChild(dossier,"Lugar de lectura de la firma");
            reader.localPosition = new Vector3(0,-.78f,-.75f);
            var inspect=dossier.GetComponent<InspectionPoint>();
            if (!inspect) inspect=dossier.gameObject.AddComponent<InspectionPoint>();
            SetString(inspect,"persistentId","valdara.biblioteca.firma_nara");
            SetString(inspect,"requiredFlag","nara_nota_ofrecida");
            SetString(inspect,"label","la carta y la nota de Lira");
            SetString(inspect,"title","La letra de la campanera");
            SetRef(inspect,"director",source.FindProperty("director").objectReferenceValue);
            SetRef(inspect,"subject",board); SetRef(inspect,"actorPoint",reader); SetRef(inspect,"point",reach);
            Set(inspect,"readFromReach",p=>p.boolValue=true);
            SetInt(inspect,"priority",3); SetFloat(inspect,"lean",.06f); SetFloat(inspect,"fieldOfView",54);

            ConfigureBook(inspect,"Nara",2);
            var book=dossier.GetComponent<BookReading>();
            Set(book,"differingRows",p=>{
                p.arraySize=2; p.GetArrayElementAtIndex(0).intValue=1; p.GetArrayElementAtIndex(1).intValue=0;
            });
            Set(book,"discoveries",p=>{
                p.arraySize=2;
                p.GetArrayElementAtIndex(0).stringValue="La o de «camino» queda abierta con el mismo trazo";
                p.GetArrayElementAtIndex(1).stringValue="El badajo lleva las mismas dos muescas";
            });
            SetString(book,"completeFlag","firma_nara_cotejada");
            var evidence=Evidence("FirmaCampanera","firma_campanera_nara","La firma de Nara",
                "La o abierta en «camino» y la rúbrica de campana con dos muescas unen la carta traída de casa con la nota del armario. Nara dejó un testimonio de Cambio en el Jardín y uno de Memoria en el Pantano.",
                Provenance.Exterior);
            var catalogue=AssetDatabase.LoadAssetAtPath<GameDatabase>(DataFolder+"/GameDatabase.asset");
            if (!catalogue) catalogue=Database();
            if (!catalogue.Evidence.Contains(evidence))
            {
                catalogue.Evidence.Add(evidence);
                EditorUtility.SetDirty(catalogue);
            }
            SetRef(book,"matchingEvidence",evidence);
            PrepareDialogoFirma(lira,dossier.position);
        }

        static void PrepareDialogoFirma(Talker lira,Vector3 papers)
        {
            var pointToTable=Line("Lira","Pon la carta que trajiste de casa junto a esta nota del armario. Te las dejo en la carpeta de la mesa de cotejo, junto al ramo.");
            pointToTable.gesture="Senalar"; pointToTable.aimGesture=true; pointToTable.gestureTarget=papers;
            var dialogue=lira.Conversation;
            dialogue.Nodes.RemoveAll(node=>node.id.StartsWith("nara_",StringComparison.Ordinal));
            dialogue.Nodes.AddRange(new[]{
                Node("nara_presenta",setFlag:"nara_nota_ofrecida",lines:new[]{
                    Line("Lira","Encontré esta nota entre los turnos de la fuente. Llevaba años guardada en el armario aislado."),
                    pointToTable,
                    Line("Tú","Mi abuela casi nunca cerraba la o. ¿Y esa señal debajo de la despedida?"),
                    Line("Lira","Míralas juntas. En el primer pliego está la letra. En el segundo, las marcas que dejaba quien firmaba.") }),
                Node("nara_mesa",lines:new[]{Line("Lira","La carpeta está en la mesa de cotejo, junto al ramo. Compara cómo acaba «camino» y luego mira el badajo al pie de cada hoja.")}),
                Node("nara_rutas",setFlag:"nara_rutas_leidas",lines:new[]{
                    Line("Tú","La misma o abierta. Y esas dos muescas bajo el badajo… La nota es de Nara."),
                    Line("Lira","Tu abuela no dejó una respuesta. Dejó una forma de comprobarla."),
                    Line("Tú","Un testimonio de Cambio en el Jardín y otro de Memoria en el Pantano. Quiero ver esa fuente."),
                    Line("Lira","En el librero bajo, junto a la puerta, hay un mapa con una flor dorada. Desde ahí parte el camino al Jardín.") }),
                Node("nara_mapa",lines:new[]{Line("Lira","El mapa con la flor dorada está en el librero bajo de la puerta. Tu cuaderno conserva las dos pistas.")}),
                Node("nara_soportes", next:"nara_soportes_anotados", setFlag:"jardin_fuente_compartida", lines:new[]{
                    Line("Tú","La tiza sigue en la fuente. En la terraza encontré la flor, las gotas y el sol tallados en tres piedras."),
                    Line("Lira","Ya sabemos qué sostiene el atardecer. ¿Qué repite la figura sobre el agua? Vuelve por el mapa y obsérvala desde el brocal.") }),
                Node("nara_soportes_anotados", setFlag:GardenRootSupport.Reported),
                Node("nara_soportes_recuerdo", lines:new[]{Line("Lira","Tus dibujos están en el cuaderno. El mapa de la flor dorada te lleva de vuelta a la fuente.")}),
                Node("nara_fuente",next:"nara_fuente_cierre",lines:new[]{
                    Line("Tú","Dibujé mi huella con tiza junto a la fuente. Vi caer las mismas tres gotas otra vez, cada una en su sitio."),
                    Line("Lira","¿Y tu huella?"),
                    Line("Tú","Seguía en la losa. Las flores volvieron a abrirse, pero la tiza seguía allí."),
                    Line("Lira","Entonces alguien puede dejar algo nuevo en ese jardín. Guarda ese dibujo. Queda por averiguar qué hace volver al agua.") }),
                Node("nara_fuente_cierre",setFlag:"jardin_fuente_compartida"),
                Node("nara_fuente_recordada",lines:new[]{Line("Lira","Al volver a tu marca, mira qué flores se abren después de las del brocal. Te mostrarán por dónde seguir.")})
            });
            EditorUtility.SetDirty(dialogue);
            var entries = new List<(string flag,string node,bool quiet)>{
                (GardenRootSupport.Reported,"nara_soportes_recuerdo",true), (GardenRootSupport.Complete,"nara_soportes",false),
                ("jardin_fuente_compartida","nara_fuente_recordada",true), ("jardin_marca_persistente","nara_fuente",false),
                ("nara_rutas_leidas","nara_mapa",true), ("firma_nara_cotejada","nara_rutas",false),
                ("nara_nota_ofrecida","nara_mesa",true), (CeremonyStation.Registered,"nara_presenta",false)
            };
            var old=new SerializedObject(lira).FindProperty("laterEntries");
            for (int i=0;i<old.arraySize;i++)
            {
                var e=old.GetArrayElementAtIndex(i);
                string node=e.FindPropertyRelative("node").stringValue;
                if (!node.StartsWith("nara_",StringComparison.Ordinal))
                    entries.Add((e.FindPropertyRelative("flag").stringValue,node,e.FindPropertyRelative("reminderOnly").boolValue));
            }
            ShippingDialogue(lira,entries.ToArray());
            PrepareGardenFawnReport(lira);
        }
    }
}
