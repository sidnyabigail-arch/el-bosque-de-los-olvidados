using System;
using ElBosque.Core;
using ElBosque.Interaction;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void ShippingDialogue(ElBosque.Dialogue.Talker npc, params (string flag, string node, bool quiet)[] entries)
        {
            Set(npc, "laterEntries", array =>
            {
                array.arraySize = entries.Length;
                for (int i = 0; i < entries.Length; i++)
                {
                    var entry = array.GetArrayElementAtIndex(i);
                    entry.FindPropertyRelative("flag").stringValue = entries[i].flag;
                    entry.FindPropertyRelative("node").stringValue = entries[i].node;
                    entry.FindPropertyRelative("reminderOnly").boolValue = entries[i].quiet;
                }
            });
        }

        static void PrepareShippingArchive(Transform room, InspectionPoint table)
        {
            foreach (var info in room.GetComponentsInChildren<InspectionPoint>(true))
                if (info.PersistentId == "valdara.biblioteca.archivo" || info.PersistentId == "valdara.biblioteca.caja")
                    SetString(info, "hiddenFrom", ArchiveDrawer.Mission);
            var faces = new Texture2D[6];
            for (int i = 0; i < faces.Length; i++)
            {
                string path = Root + "/Art/Lectura/Envio0" + (i / 2 + 1) + (i % 2 == 0 ? "a" : "b") + ".png";
                faces[i] = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                if (!faces[i]) throw new InvalidOperationException("Falta " + path);
            }
            SetRefs(table.GetComponent<BookReading>(), "shippingFolios", faces);

            var cabinet = room.Find("Archivo y caja de testigos");
            var rail = LibraryChild(cabinet, "Corredera de los envíos");
            var tray = LibraryChild(table.transform.parent, "Fichas separadas");
            var paper = Mat("Cartulina del archivo", new Color(.84f,.69f,.46f));
            var walnut = Mat("Nogal de los sellos", new Color(.19f,.094f,.065f));
            var brass = Mat("Latón del envío", new Color(.61f,.36f,.13f));
            var violet = Mat("Hilo testigo violeta", new Color(.46f,.18f,.49f));
            var amber = Mat("Pulso de la corredera", new Color(1f,.61f,.16f), true);
            var font = AssetDatabase.LoadAssetAtPath<Font>(Root + "/UI/Fonts/Alegreya/Alegreya-Regular.ttf");
            var evidence = Evidence("EnvioRefugio", "envio_refugio", "Registro de refugios",
                "El envío II lleva el sello de casa y el cierre doble de la cinta de Pip. Consta la entrega de harina y sal al refugio de mantenimiento del este.", Provenance.WitnessBox);
            var catalog = AssetDatabase.LoadAssetAtPath<GameDatabase>(DataFolder + "/GameDatabase.asset");
            if (catalog && !catalog.Evidence.Contains(evidence)) { catalog.Evidence.Add(evidence); EditorUtility.SetDirty(catalog); }
            else if (!catalog) Database();

            Transform Shape(Transform parent,string name,Vector3 pos,Vector3 scale,Material mat,PrimitiveType shape = PrimitiveType.Cube)
            {
                var t = parent.Find(name);
                if (!t) t = Part(shape,name,parent,pos,scale,mat).transform;
                t.localPosition = pos;
                t.localScale = scale;
                return t;
            }
            TextMesh Letter(Transform parent,string name,Vector3 pos,string value,Color ink,float size)
            {
                var t = LibraryChild(parent,name);
                t.localPosition = pos;
                t.localScale = Vector3.one * .012f;
                var txt = t.GetComponent<TextMesh>();
                if (!txt) txt = t.gameObject.AddComponent<TextMesh>();
                txt.font = font; txt.fontSize = 64; txt.characterSize = size;
                txt.alignment = TextAlignment.Center; txt.anchor = TextAnchor.MiddleCenter;
                txt.color = ink; txt.text = value;
                t.GetComponent<MeshRenderer>().sharedMaterial = font.material;
                return txt;
            }
            var labels = new TextMesh[3];
            var cards = new Transform[3];
            var stations = new[] { -.98f, -.19f, .59f };
            Shape(rail,"Regla de nogal",new Vector3(0,1.20f,-.37f),new Vector3(2.62f,.30f,.13f),walnut);
            var oldTrim = rail.Find("Raíz de latón");
            if (oldTrim) UnityEngine.Object.DestroyImmediate(oldTrim.gameObject);
            LineRenderer RootLine(string name, Material material, int samples, float width)
            {
                var owner = LibraryChild(rail,name);
                var line = owner.GetComponent<LineRenderer>();
                if (!line) line = owner.gameObject.AddComponent<LineRenderer>();
                line.useWorldSpace = false;
                line.sharedMaterial = material;
                line.positionCount = samples;
                line.widthMultiplier = width;
                line.numCapVertices = 2;
                line.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                line.receiveShadows = false;
                return line;
            }
            var bark = RootLine("Veta del archivo",walnut,58,.036f);
            for (int i = 0; i < bark.positionCount; i++)
                bark.SetPosition(i,ArchivePulse.RootPoint(Mathf.Lerp(-1.32f,1.30f,(float)i/(bark.positionCount-1))));
            var lit = RootLine("Savia bajo la veta",amber,12,.020f);
            lit.widthCurve = AnimationCurve.Linear(0,.05f,1,1);
            lit.enabled = false;
            for (int i = 0; i < 3; i++)
            {
                var holder = LibraryChild(rail,"Estante " + (i+1));
                holder.localPosition = Vector3.right * stations[i];
                Shape(holder,"Portaetiqueta",new Vector3(0,1.20f,-.441f),new Vector3(.66f,.235f,.016f),brass);
                Shape(holder,"Marfil",new Vector3(0,1.20f,-.453f),new Vector3(.625f,.209f,.012f),paper);
                Letter(holder,"Signatura",new Vector3(0,1.246f,-.462f),ArchiveDrawer.Stamps[i],new Color(.29f,.13f,.08f),.94f);
                labels[i] = Letter(holder,"Destino",new Vector3(0,1.154f,-.462f),new[]{"Aceite","Víveres","Bronce"}[i],new Color(.13f,.09f,.075f),1.1f);
                var pull = LibraryChild(holder,"Alcance del tirador");
                pull.localPosition = new Vector3(0,.39f,-.51f);
                var drawer = holder.GetComponent<ArchiveDrawer>();
                if (!drawer) drawer = holder.gameObject.AddComponent<ArchiveDrawer>();
                SetInt(drawer,"slot",i); SetRef(drawer,"point",pull);
                SetString(drawer,"persistentId",ArchiveDrawer.Card(i)); SetInt(drawer,"priority",5);
                var card = LibraryChild(tray,"Ficha " + (i+1));
                card.localPosition = new Vector3(-.42f+i*.20f,.839f,-.24f);
                card.localRotation = Quaternion.Euler(0,-9+i*10,0);
                Shape(card,"Papel",Vector3.zero,new Vector3(.18f,.009f,.21f),paper);
                Shape(card,"Sello",new Vector3(.035f,.007f,-.054f),new Vector3(.042f,.004f,.042f),violet,PrimitiveType.Cylinder);
                cards[i] = card;
            }
            var ribbon = LibraryChild(tray,"Cinta de Pip");
            ribbon.localPosition = new Vector3(.20f,.85f,-.22f);
            ribbon.localRotation = Quaternion.Euler(0,14,0);
            Shape(ribbon,"Tramo doblado",Vector3.zero,new Vector3(.28f,.009f,.073f),violet);
            var tail = Shape(ribbon,"Cabo suelto",new Vector3(.161f,-.003f,.009f),new Vector3(.119f,.009f,.069f),violet);
            tail.localRotation = Quaternion.Euler(0,-20,-2);
            Shape(ribbon,"Medallón",new Vector3(-.027f,.007f,0),new Vector3(.073f,.005f,.073f),brass,PrimitiveType.Cylinder);
            for (int stitch=0; stitch<2; stitch++)
            {
                var loop = Shape(ribbon,"Puntada " + (stitch+1),new Vector3(.036f+stitch*.017f,.008f,0),new Vector3(.007f,.004f,.061f),paper);
                loop.localRotation = Quaternion.Euler(0,12,0);
            }
            ribbon.gameObject.SetActive(false);
            var seal = LibraryChild(cabinet,"Fijación del envío");
            seal.localPosition = new Vector3(.89f,.46f,-.54f);
            var box = seal.GetComponent<ArchiveDrawer>();
            if (!box) box = seal.gameObject.AddComponent<ArchiveDrawer>();
            Set(box,"witnessBox",v=>v.boolValue=true);
            SetInt(box,"priority",6); SetString(box,"persistentId","valdara.biblioteca.fijar"); SetRef(box,"evidence",evidence);
            var marker = Shape(rail,"Lazo del estante II",new Vector3(-.54f,1.13f,-.458f),new Vector3(.038f,.25f,.036f),violet);
            marker.localRotation = Quaternion.Euler(0,0,-12);
            var glow = Shape(rail,"Nudo de luz",new Vector3(-1.32f,1.06f,-.441f),Vector3.one*.08f,amber,PrimitiveType.Sphere);
            marker.gameObject.SetActive(false); glow.gameObject.SetActive(false);
            foreach (var card in cards) card.gameObject.SetActive(false);
            var pulse = rail.GetComponent<ArchivePulse>();
            if (!pulse) pulse = rail.gameObject.AddComponent<ArchivePulse>();
            SetRefs(pulse,"labels",labels); SetRefs(pulse,"cardsOnTable",cards);
            SetRef(pulse,"ribbon",ribbon); SetRef(pulse,"litRoot",lit); SetRef(pulse,"glow",glow); SetRef(pulse,"marker",marker);
        }
    }
}
