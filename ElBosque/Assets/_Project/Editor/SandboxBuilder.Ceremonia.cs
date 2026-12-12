using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using UnityEditor;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void PrepareCeremoniaLira(Transform world)
        {
            var room = world.Find("Aldea/Biblioteca de Lira/Sala de lectura");
            var lira = room.Find("Puesto de Lira/Lira").GetComponent<Talker>();
            var runner = UnityEngine.Object.FindAnyObjectByType<DialogueRunner>();
            CeremonyInvitation(lira);
            var lectern = room.Find("Atril del registro");
            var cabinet = room.Find("Archivo y caja de testigos");
            var ritual = LibraryChild(room, "Registro del protagonista");
            var binding = ritual.GetComponent<CeremonyBinding>();
            if (!binding) binding = ritual.gameObject.AddComponent<CeremonyBinding>();
            var brumo = LibraryChild(ritual, "Brumo junto al atril");
            brumo.localPosition = new Vector3(1.86f, 0, .22f);
            brumo.localRotation = Quaternion.Euler(0,136,0);
            var body = brumo.GetComponent<CapsuleCollider>();
            if (!body) body = brumo.gameObject.AddComponent<CapsuleCollider>();
            body.center = Vector3.up * .52f;
            body.height = 1.04f;
            body.radius = .30f;
            if (!brumo.GetComponentInChildren<Animator>(true))
            {
                NpcModel(brumo, "Brumo");
                AnimateNpc(brumo, "Brumo", runner);
            }

            var noteTalk = Dialogue("Registro_NotaPropia",
                Node("elegir", lines:new[]{ Line("Tú","¿Qué quiero dejar escrito de mi propia mano?") }, choices:new[]{
                    Choice(CeremonyBinding.HouseLine,"nota_casa"), Choice(CeremonyBinding.RibbonLine,"nota_cinta"),
                    Choice("Guardar el lápiz por ahora.","") }),
                Node("nota_casa",setFlag:CeremonyStation.HouseNote,next:"lapiz",lines:new[]{
                    Line("Tú","«Vi la puerta de la casa de Pip dibujarse en el aire».") }),
                Node("nota_cinta",setFlag:CeremonyStation.RibbonNote,next:"lapiz",lines:new[]{
                    Line("Tú","«Conté dos puntadas en la cinta de Pip».") }),
                Node("lapiz",lines:new[]{ Line("Tú","Al margen escribo dónde dejo el lápiz: junto a la campanilla."),
                    Line("Lira","Ya tiene tu letra. Acerca la pata al soporte de cera bajo la caja de testigos. Aún podrás pensarlo.") }));
            var bellTalk = ConsentimientoDeLaCeremonia();

            CeremonyStation Station(Transform furniture,string name,string id,Vector3 local,CeremonyStation.Step step,DialogueAsset talk)
            {
                var t = LibraryChild(furniture,name);
                t.localPosition = local;
                var station = t.GetComponent<CeremonyStation>();
                if (!station) station = t.gameObject.AddComponent<CeremonyStation>();
                SetInt(station,"priority",6); SetString(station,"persistentId",id);
                Set(station,"step",p=>p.enumValueIndex=(int)step);
                SetRef(station,"runner",runner); SetRef(station,"dialogue",talk); SetRef(station,"binding",binding);
                return station;
            }
            Station(lectern,"Anotar junto al tintero",CeremonyStation.NoteId,new Vector3(-.15f,.65f,-.29f),CeremonyStation.Step.Note,noteTalk);
            var support = Station(cabinet,"Soporte de la huella",CeremonyStation.SupportId,new Vector3(.79f,.63f,-.435f),CeremonyStation.Step.Support,null);
            var bell = Station(lectern,"Toque ante los testigos",CeremonyStation.BellId,new Vector3(.31f,.65f,-.29f),CeremonyStation.Step.Bell,bellTalk);

            var card = Evidence("CuadernoEnlazado","cuaderno_enlazado","Mi cuaderno enlazado",
                "Dejé una anotación propia en el atril y confirmé mi firma ante Lira y Brumo. La caja y la campanilla conservan la hoja.",Provenance.WitnessBox);
            var catalog = AssetDatabase.LoadAssetAtPath<GameDatabase>(DataFolder+"/GameDatabase.asset");
            if (!catalog) catalog=Database();
            if (!catalog.Evidence.Contains(card)) { catalog.Evidence.Add(card); EditorUtility.SetDirty(catalog); }
            SetRef(binding,"record",card);
            SetRef(binding,"brumo",brumo.gameObject); SetRef(binding,"bell",bell.transform); SetRef(binding,"support",support.transform);
            SetRef(binding,"cat",UnityEngine.Object.FindAnyObjectByType<CatMotor>());
            SetRef(binding,"thread",CeremonyThread(ritual,lectern,cabinet));
            CeremonyProps(binding,ritual,lectern,cabinet);
            CeremonyFolios(lectern);
            brumo.gameObject.SetActive(false);
        }

        /// <summary>
        /// C04.04 con el glosario del informe (§6): «el archivo» es el lugar; lo que aprende la firma es la caja (el cuaderno
        /// queda enlazado con la caja y la campanilla); ninguna voz amiga dice «corregir». El canon (precio, testigos) no cambia.
        /// </summary>
        static DialogueNode[] NodosDeLaCeremonia() => new[]{
            Node("registro_propuesta",next:"registro_preguntas",lines:new[]{
                Line("Lira","Viste la casa porque tres personas sostuvieron el mismo recuerdo. Podemos dejarte unido a esa red."),
                Line("Lira","Hasta hoy el archivo no podía tocar tus recuerdos. Si te registras, podrá cambiarlos como los de todos. Lo que fijemos en tu cuaderno quedará a salvo.") }),
            Node("registro_preguntas",choices:new[]{ Choice("¿Podré dejar de recordar?","registro_precio"),
                Choice("¿Qué conserva la caja?","registro_testigos"), Choice("Quiero preparar mi anotación.","registro_preparar"),
                Choice("Necesito pensarlo. Volveré.","") }),
            Node("registro_precio",next:"registro_preguntas",lines:new[]{ Line("Tú","¿Podré dejar de recordar?"),
                Line("Lira","Sí. Por eso no vamos a confiar solo en tu memoria."), Line("Brumo","Esta vez habrá más de un testigo.") }),
            Node("registro_testigos",next:"registro_preguntas",lines:new[]{
                Line("Lira","Guardará lo que anotes. Si mañana cambia una palabra en un libro del archivo, podremos compararla con la tuya."),
                Line("Brumo","Y yo estaré aquí para dar fe de que la escribiste tú.") }),
            Node("registro_preparar",setFlag:CeremonyStation.Prepared,lines:new[]{
                Line("Lira","El atril está junto a Brumo, frente a la caja. Toma el lápiz y escribe algo que tú mismo hayas visto."),
                Line("Lira","La última palabra la tendrás cuando toques la campanilla. Puedes marcharte y volver.") }),
            Node("registro_anotado",lines:new[]{ Line("Lira","Ahora toca el soporte de cera en el frente de la caja. Aún puedes dejarlo aquí y volver más tarde.") }),
            Node("registro_listo",lines:new[]{ Line("Lira","Vuelve a la campanilla del atril cuando estés listo. La decisión es tuya.") }),
            Node("registro_hecho",lines:new[]{ Line("Lira","Tu letra permanece en el atril. La caja responde cuando la tocas. Ya podemos sostener un arraigo entre varios.") })
        };

        static DialogueAsset ConsentimientoDeLaCeremonia()
        {
            var bellTalk = Dialogue("Registro_Consentimiento",
                Node("confirmar",lines:new[]{ Line("Lira","Tu hoja y tu huella están listas. Si haces sonar la campanilla, la caja aprenderá tu firma. ¿Quieres enlazar tu cuaderno?") },
                     choices:new[]{ Choice("Quiero pensarlo un poco más.","registro_aplazar"),
                                    Choice("Sí. Quiero registrarme.","registro_firmar"), Choice("Apartar la pata.","") }),
                Node("registro_aplazar",lines:new[]{ Line("Lira","La hoja se queda aquí. Vuelve cuando tú decidas.") }),
                Node("registro_firmar",setFlag:CeremonyStation.Registered,lines:new[]{
                    Line("Brumo","Oigo dos notas. Una aquí, en el atril; la otra viene de la caja."),
                    Line("Tú","Un momento… ¿Dónde dejé el lápiz? Acabo de tenerlo entre las patas."),
                    Line("Lira","Mira el margen. Esa letra es tuya."),
                    Line("Tú","«Dejé el lápiz junto a la campanilla, en el atril». Aquí está."),
                    Line("Brumo","Y la hoja sigue aquí. Cuando quieras probar el vínculo, toca el soporte de cera de la caja. Escucha qué le contesta.") }));
            bellTalk.Find("confirmar").focusFirstChoice = true;
            EditorUtility.SetDirty(bellTalk);
            return bellTalk;
        }

        /// <summary>Sustituye los nodos registro_* de Lira en su sitio (idempotente; no toca las entradas de la escena).</summary>
        static void AplicarNodosDeLaCeremonia(DialogueAsset dialogue)
        {
            int at = dialogue.Nodes.FindIndex(n => n.id.StartsWith("registro_",StringComparison.Ordinal));
            dialogue.Nodes.RemoveAll(n => n.id.StartsWith("registro_",StringComparison.Ordinal));
            dialogue.Nodes.InsertRange(at < 0 ? dialogue.Nodes.Count : Mathf.Min(at, dialogue.Nodes.Count), NodosDeLaCeremonia());
            EditorUtility.SetDirty(dialogue);
        }

        static void CeremonyInvitation(Talker lira)
        {
            var dialogue = lira.Conversation;
            dialogue.Nodes.RemoveAll(n => n.id.StartsWith("registro_",StringComparison.Ordinal));
            dialogue.Nodes.AddRange(NodosDeLaCeremonia());
            EditorUtility.SetDirty(dialogue);
            var saved = new List<(string flag,string node,bool quiet)>();
            var props = new SerializedObject(lira).FindProperty("laterEntries");
            for (int i=0;i<props.arraySize;i++)
            {
                var p=props.GetArrayElementAtIndex(i);
                string node=p.FindPropertyRelative("node").stringValue;
                if (!node.StartsWith("registro_",StringComparison.Ordinal))
                    saved.Add((p.FindPropertyRelative("flag").stringValue,node,p.FindPropertyRelative("reminderOnly").boolValue));
            }
            saved.InsertRange(0,new (string,string,bool)[]{
                (CeremonyStation.Registered,"registro_hecho",true), (CeremonyStation.Touched,"registro_listo",true),
                (CeremonyStation.HouseNote,"registro_anotado",true), (CeremonyStation.RibbonNote,"registro_anotado",true),
                (CeremonyStation.Prepared,"registro_preparar",true), (CeremonyStation.Invited,"registro_propuesta",false) });
            ShippingDialogue(lira,saved.ToArray());
        }

        static LineRenderer CeremonyThread(Transform root,Transform lectern,Transform cabinet)
        {
            var threadRoot = LibraryChild(root,"Hilo entre campanilla y caja");
            var line = threadRoot.GetComponent<LineRenderer>();
            if (!line) line=threadRoot.gameObject.AddComponent<LineRenderer>();
            Vector3 From(Transform prop,float x,float y,float z) => root.InverseTransformPoint(prop.TransformPoint(new Vector3(x,y,z)));
            var path = new List<Vector3>{
                From(lectern,.319f,.59f,-.09f),From(lectern,.391f,.565f,-.15f),
                From(lectern,.409f,.50f,-.15f),From(lectern,.34f,.44f,-.15f),
                From(lectern,.345f,.10f,-.15f),From(lectern,.46f,.018f,-.16f)};
            var center = root.InverseTransformPoint(lectern.position);
            for (int i=0;i<=25;i++)
            {
                float angle = Mathf.Lerp(-.54f,1.32f,i/25f);
                path.Add(new Vector3(center.x + 1.02f*Mathf.Cos(angle), .036f,
                                     center.z + 1.02f*Mathf.Sin(angle)));
            }
            path.Add(From(cabinet,.50f,.03f,-1.24f));
            path.Add(From(cabinet,.79f,.035f,-.47f));
            path.Add(From(cabinet,.79f,.635f,-.451f));
            line.useWorldSpace=false;
            line.positionCount=path.Count;
            line.SetPositions(path.ToArray());
            line.widthMultiplier=.019f;
            line.numCapVertices=3; line.numCornerVertices=3;
            line.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            line.receiveShadows=false;
            line.sharedMaterial=Mat("Savia del cuaderno",new Color(.76f,.40f,.10f),true);
            line.enabled=false;
            return line;
        }

        static void CeremonyProps(CeremonyBinding binding,Transform root,Transform lectern,Transform cabinet)
        {
            var paper=Mat("Cartulina del archivo",new Color(.84f,.69f,.46f));
            var brass=Mat("Latón del envío",new Color(.61f,.36f,.13f));
            var ink=Mat("Lacre de la huella",new Color(.35f,.11f,.14f));
            var graphite=Mat("Grafito de Valdara",new Color(.17f,.12f,.11f));
            var wood=Mat("Lápiz de Lira",new Color(.72f,.37f,.13f));
            Transform Shape(Transform parent,string name,PrimitiveType shape,Vector3 at,Vector3 size,Material material)
            {
                var t=parent.Find(name);
                if (!t) t=Part(shape,name,parent,at,size,material).transform;
                t.localPosition=at; t.localScale=size;
                return t;
            }
            var honey=Mat("Pulso de la corredera",new Color(1f,.61f,.16f),true);
            var seed=Shape(root,"Respuesta de la caja",PrimitiveType.Sphere,Vector3.zero,Vector3.one*.065f,honey);
            seed.gameObject.SetActive(false);
            SetRef(binding,"lightSeed",seed);
            var note=LibraryChild(lectern,"La anotación depositada");
            note.localPosition=new Vector3(-.13f,.654f,-.040f);
            note.localRotation=Quaternion.Euler(0,11,0);
            Shape(note,"Cuartilla doblada",PrimitiveType.Cube,Vector3.zero,new Vector3(.227f,.006f,.191f),paper);
            for (int i=0;i<4;i++)
                Shape(note,"Renglón "+(i+1),PrimitiveType.Cube,new Vector3(-.021f,.004f,.049f-i*.022f),
                      new Vector3(i==3?.082f:.146f,.002f,.003f),graphite);
            var pencil=LibraryChild(note,"Lápiz junto a la campanilla");
            pencil.localPosition=new Vector3(.226f,.006f,-.12f);
            pencil.localRotation=Quaternion.Euler(0,19,90);
            Shape(pencil,"Caña",PrimitiveType.Cylinder,Vector3.zero,new Vector3(.014f,.079f,.014f),wood);
            Shape(pencil,"Mina",PrimitiveType.Sphere,new Vector3(0,.083f,0),new Vector3(.010f,.019f,.010f),graphite);
            note.gameObject.SetActive(false);
            SetRef(binding,"note",note.gameObject);

            var brassBase=Shape(cabinet,"Medallón de cera",PrimitiveType.Cylinder,new Vector3(.79f,.63f,-.405f),
                                new Vector3(.19f,.015f,.19f),brass);
            brassBase.localRotation=Quaternion.Euler(90,0,0);
            var mark=LibraryChild(cabinet,"Huella en el soporte");
            mark.localPosition=new Vector3(.79f,.63f,-.425f);
            Shape(mark,"Almohadilla",PrimitiveType.Sphere,new Vector3(0,-.016f,-.005f),new Vector3(.077f,.060f,.016f),ink);
            for(int i=0;i<4;i++)
            {
                float angle=(24f+44f*i)*Mathf.Deg2Rad;
                Shape(mark,"Dedo "+(i+1),PrimitiveType.Sphere,new Vector3(.055f*Mathf.Cos(angle),.048f*Mathf.Sin(angle),-.005f),
                      new Vector3(.022f,.031f,.014f),ink);
            }
            mark.gameObject.SetActive(false);
            SetRef(binding,"imprint",mark.gameObject);
        }

        static void CeremonyFolios(Transform lectern)
        {
            var original=lectern.GetComponentsInChildren<InspectionPoint>(true).Single(x=>x.PersistentId=="valdara.biblioteca.atril");
            SetString(original,"hiddenFrom",CeremonyStation.Registered);
            Set(original,"readFromReach",p=>p.boolValue=true);
            var old=new SerializedObject(original);
            var verso=AssetDatabase.LoadAssetAtPath<Texture2D>(Root+"/Art/Lectura/MemoriaTestigos.png");
            foreach (var sheet in new[]{("Casa",CeremonyStation.HouseNote),("Cinta",CeremonyStation.RibbonNote)})
            {
                var name="Hoja enlazada de "+sheet.Item1;
                var t=lectern.Find(name);
                bool create=!t;
                if (!t) t=Group(name,lectern);
                t.SetLocalPositionAndRotation(original.transform.localPosition,original.transform.localRotation);
                var inspect=t.GetComponent<InspectionPoint>();
                if (!inspect) inspect=t.gameObject.AddComponent<InspectionPoint>();
                foreach (string field in new[]{"actorPoint","subject","point","director"})
                    SetRef(inspect,field,old.FindProperty(field).objectReferenceValue);
                Set(inspect,"readFromReach",p=>p.boolValue=true);
                SetInt(inspect,"priority",4); SetFloat(inspect,"lean",.08f); SetFloat(inspect,"fieldOfView",54f);
                SetString(inspect,"label","mi anotación enlazada"); SetString(inspect,"title","Mi cuaderno enlazado");
                SetString(inspect,"requiredFlag",CeremonyStation.Registered);
                SetString(inspect,"persistentId","valdara.registro.cuaderno_"+sheet.Item1.ToLowerInvariant());
                var book=t.GetComponent<BookReading>();
                if (!book) book=t.gameObject.AddComponent<BookReading>();
                SetRef(book,"desk",t);
                SetRef(book,"paperShader",AssetDatabase.LoadAssetAtPath<Shader>(Root+"/Shaders/FolioDeLectura.shader"));
                var face=AssetDatabase.LoadAssetAtPath<Texture2D>(Root+"/Art/Lectura/Memoria"+sheet.Item1+".png");
                if (!face || !verso) throw new InvalidOperationException("Faltan las páginas de la ceremonia.");
                SetRefs(book,"folios",face,verso);
                if (create) Gate(lectern,t.gameObject,sheet.Item2);
            }
        }
    }
}
