using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Dialogue;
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
        // C04.03: cada testigo cuenta su parte frente al objeto que conoce (Mora, el encargo en su mapa; Brumo, la lima del
        // cierre; Lira, el paquete que anotó). Solo Mora pide extender la cinta y volver a la mesa; solo Lira cita en la
        // biblioteca; la frase ritual del oficio («El recuerdo de alguien puede fallar…», C02.02) la dice solo Brumo.
        // Por testigo: inicio, objeto (también recordatorio del Talker en la escena), espera, gracias, despues, despedida.
        static readonly string[][] TestimoniosDelSolar = {
            new[]{
                "Cuando salí con el primer carro, vi un farol encendido al este. Allí pasé los sacos al carro del refugio. El barro de las ruedas sigue en mi mapa. La casa, no.",
                "Yo llegué hasta el relevo. Señala en mi mapa dónde hice la entrega; el recibo cuenta adónde llegó el otro carro.",
                "Extiende la cinta y el recibo en el paño violeta. Así podremos comparar lo que trajo cada uno.",
                "Mi trazo llega hasta el relevo; lo demás lo cuenta el recibo. Cuando estén las tres marcas, volvamos a la mesa de la cinta.",
                "Mi mapa dice hoy lo mismo que ayer. Con eso me basta.",
                "La he visto. Esta noche la vuelvo a dibujar en mi mapa, por si acaso." },
            new[]{
                "Ajusté estas dos hojas a la ventana de esa casa. Lo saben mis manos, aunque no recuerdo para quién. Pasé la lima de una a otra por detrás: al cerrarlas, las dos rayas hacen una sola.",
                "Te presto el herraje. Gíralo y enséñame en qué cara se juntan las dos rayas.",
                "Mora trae su mapa y yo mi herraje. Lo que falta lo traes tú.",
                "Dos rayas, una sola. Esa ventana la cerré yo.",
                "El recuerdo de alguien puede fallar. Por eso guardamos también una prueba.",
                "Tenía la ventana que yo recordaba en las manos. Algo es algo." },
            new[]{
                "Vi el cordón violeta cuando entró el paquete de víveres. Guardé el registro en mi armario; todavía se ven las dos puntadas al lado del sello.",
                "Abre el registro y señala el asiento que coincide con el recibo de harina y sal que le enseñaste a Mora.",
                "Prefiero no decir nada hasta ver la cinta sobre la mesa. Si hablo antes, podría equivocarme.",
                "La puntada es la misma. El nombre, no.",
                "Lo he anotado dos veces, en dos libros distintos. Por si uno cambia.",
                "La casa no se abre todavía: lo que la sostiene está dentro del archivo. Reunámonos en la biblioteca del árbol, con Brumo." },
        };

        static DialogueAsset TestigoDialogue(int i)
        {
            string[] t = TestimoniosDelSolar[i];
            return Dialogue(PlazaTestigos.Speakers[i],
                Node("inicio", next: "objeto", lines: new[] { Line("", t[0]) }),
                Node("objeto", setFlag: PlazaTestigos.Voices[i], lines: new[] { Line("", t[1]) }),
                Node("espera", lines: new[] { Line("", t[2]) }),
                Node("gracias", lines: new[] { Line("", t[3]) }),
                Node("despues", lines: new[] { Line("", t[4]) }),
                Node("despedida", lines: new[] { Line("", t[5]) }));
        }

        static void PreparePlazaTestigos(Transform world)
        {
            const string name = "Testigos en el solar de Pip";
            Remove(world, name);
            var root = Group(name, world);
            var square = root.gameObject.AddComponent<PlazaTestigos>();
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            var director = Object.FindAnyObjectByType<CameraDirector>();
            var input = Object.FindAnyObjectByType<PlayerInputReader>();
            var all = world.GetComponentsInChildren<Talker>(true);
            Transform Original(string id) => all.Single(t => t.Conversation && t.Conversation.name == id).transform;
            var brumo = Original("Brumo");
            var lira = Original("Lira_DosCopias");
            var patio = Original("Mora_Placa");
            var gate = lira.parent.GetComponentsInChildren<FlagGate>(true).Single(g =>
                new SerializedObject(g).FindProperty("target").objectReferenceValue == lira.gameObject);
            var patioGate = patio.parent.parent.GetComponentsInChildren<FlagGate>(true).Single(g =>
                new SerializedObject(g).FindProperty("target").objectReferenceValue == patio.parent.gameObject);
            SetString(patioGate,"hiddenFrom","plaza_mora_llego");
            var furniture = Group("Mesa y objetos del encuentro",root);
            furniture.position = new Vector3(27.6f,.02f,-.24f);
            var visitors = Group("Testigos invitados",root);
            var wood = Mat("Nogal de los testigos",new Color(.36f,.18f,.104f));
            var edge = Mat("Cantos de la mesa de testigos",new Color(.54f,.32f,.15f));
            var paper = Mat("Cartulina del archivo",new Color(.84f,.69f,.46f));
            var brass = Mat("Latón gastado del cierre",new Color(.58f,.39f,.17f));
            var metal = Mat("Hierro del cierre de Brumo",new Color(.23f,.26f,.29f));
            var thread = Mat("Hilo testigo violeta",new Color(.46f,.18f,.49f));
            var groove = UnlitMat("Fondo de la marca de lima",new Color(.074f,.038f,.028f));
            var silver = Mat("Canto de la marca de lima",new Color(.56f,.48f,.31f));
            Transform P(Transform parent,string label,Vector3 at,Vector3 size,Material material,PrimitiveType shape=PrimitiveType.Cube)
                => Part(shape,label,parent,at,size,material).transform;
            Transform Top(string label,Vector3 position,float width,float depth)
            {
                var group=Group(label,furniture);group.position=position;
                var frame=group.gameObject.AddComponent<BoxCollider>();
                frame.center=new Vector3(0,.221f,0); frame.size=new Vector3(width-.035f,.442f,depth-.045f);
                P(group,"Bandeja de madera",new Vector3(0,.44f,0),new Vector3(width,.066f,depth),wood);
                P(group,"Borde tallado",new Vector3(0,.403f,-.012f),new Vector3(width-.04f,.032f,depth-.025f),edge);
                foreach (int x in new[]{-1,1}) foreach(int z in new[]{-1,1})
                    P(group,"Pata",new Vector3(x*(width*.5f-.10f),.20f,z*(depth*.5f-.08f)),new Vector3(.07f,.40f,.07f),wood);
                return group;
            }
            var matTable=Top("Mesa de la cinta",new Vector3(28.10f,.02f,.65f),1.24f,.72f);
            P(matTable,"Paño tejido",new Vector3(0,.479f,0),new Vector3(.92f,.014f,.56f),thread);
            var props=Group("Cinta violeta y recibo del este",matTable);
            P(props,"Recibo",new Vector3(.12f,.495f,0),new Vector3(.32f,.019f,.26f),paper);
            P(props,"Dos puntadas en el lacre",new Vector3(.17f,.509f,.033f),new Vector3(.060f,.006f,.059f),brass,PrimitiveType.Cylinder);
            for(int i=0;i<3;i++) P(props,"Tinta",new Vector3(.07f,.506f,-.028f-i*.021f),new Vector3(.14f-i*.011f,.003f,.005f),wood);
            var band=P(props,"Cinta",new Vector3(-.17f,.51f,-.017f),new Vector3(.40f,.018f,.088f),thread);
            band.localRotation=Quaternion.Euler(0,19,0);
            var mount=Group("Extender los objetos",matTable);mount.localPosition=new Vector3(0,.42f,-.40f);
            var table=mount.gameObject.AddComponent<WitnessTable>();
            SetString(table,"persistentId",PlazaTestigos.Table); SetRef(table,"gathering",square); SetInt(table,"priority",4);

            var owners=new[]{"Mora","Brumo","Lira"};
            var titles=new[]{"Mapa del encargo","Cierre de dos hojas","Registro de paquetes"};
            var positions = new[]{new Vector3(24.75f,0,.60f),new Vector3(25.15f,0,-2.65f),new Vector3(30.55f,0,-1.65f)};
            var actors = new[]{new Vector3(23.52f,0,.68f),new Vector3(23.93f,0,-2.60f),new Vector3(31.84f,0,-1.69f)};
            var mapMat=TestimonyPage("PliegoTestigoMapa");
            var packetMat=TestimonyPage("PliegoTestigoPaquete");
            for(int i=0;i<3;i++)
            {
                var actor=Group(owners[i]+" del solar",i==0?root:visitors);
                actor.SetPositionAndRotation(actors[i],Quaternion.Euler(0,i==2?-100:102,0));
                NpcModel(actor,owners[i]);
                var conversation=TestigoDialogue(i);
                AddTalker(actor,owners[i],conversation,runner);AnimateNpc(actor,owners[i],runner);
                var talk=actor.GetComponent<Talker>();
                SetString(talk,"branchFlag",PlazaTestigos.Ribbon);SetString(talk,"branchNode","espera");
                SetString(talk,"reminder",TestimoniosDelSolar[i][1]);
                ShippingDialogue(talk,("protagonista_registrado","despues",true),(PlazaTestigos.Complete,"despedida",true),(PlazaTestigos.Proofs[i],"gracias",true));
                if(i==0)
                {
                    SetRef(square,"mora",actor.gameObject);
                    WalkMoraToWitnesses(patio,input,runner,actors[0]);
                }
                var station=Top(titles[i],positions[i],1.09f,.63f);
                var board=Group("Facistol",station); board.localPosition=new Vector3(0,.68f,0);
                board.localRotation=Quaternion.Euler(29,0,0);
                P(board,"Tabla inclinada",Vector3.zero,new Vector3(1.00f,.61f,.030f),wood);
                var subject=Group("Centro de la pieza",board);subject.localPosition=new Vector3(0,0,-.021f);
                var feet=Group("Lugar del lector",station);feet.localPosition=new Vector3(0,0,-.94f);
                P(feet,"Paño violeta del lector",new Vector3(0,.036f,0),new Vector3(.51f,.008f,.33f),thread);
                foreach(int end in new[]{-1,1})
                    P(feet,"Dobladillo del paño",new Vector3(0,.042f,end*.14f),new Vector3(.49f,.004f,.014f),paper);
                var reach=Group("Borde cercano",station);reach.localPosition=new Vector3(0,.50f,-.32f);
                Transform pointer=null, clasp=null;
                if(i!=1)
                {
                    P(board,i==0?"Carta del camino":"Libro abierto",new Vector3(0,0,-.018f),
                               new Vector3(.95f,.566f,1f),i==0?mapMat:packetMat,PrimitiveType.Quad);
                    if(i==2) P(board,"Canto de las hojas",new Vector3(0,0,-.006f),new Vector3(.968f,.583f,.018f),paper);
                    pointer=Group("Señalador de cobre",board);
                    pointer.localPosition=new Vector3(-.278f,i==0?-.223f:.141f,-.024f);
                    foreach(int hand in new[]{-1,1})
                    {
                        var nib=P(pointer,"Ala de la flecha",new Vector3(hand*.015f,0,0),new Vector3(.037f,.009f,.006f),wood);
                        nib.localRotation=Quaternion.Euler(0,0,hand*29);
                    }
                }
                else
                {
                    P(board,"Paño del carpintero",new Vector3(0,0,-.023f),new Vector3(.92f,.535f,.019f),thread);
                    clasp=Group("Cierre giratorio",board);clasp.localPosition=new Vector3(0,0,-.118f);
                    for(int side=-1;side<=1;side+=2)
                    {
                        P(clasp,"Hoja del cierre",new Vector3(side*.151f,0,0),new Vector3(.286f,.21f,.032f),metal);
                        P(clasp,"Fleje de refuerzo",new Vector3(side*.148f,-.049f,-.021f),new Vector3(.21f,.022f,.015f),metal);
                        foreach(float face in new[]{-.020f,.020f})
                            foreach(float dy in new[]{-.066f,.066f})
                            {
                                var rivet=P(clasp,"Cabeza de latón",new Vector3(side*.237f,dy,face),new Vector3(.026f,.026f,.009f),brass,PrimitiveType.Sphere);
                                P(rivet,"Ranura",new Vector3(0,0,Mathf.Sign(face)*.44f),new Vector3(.65f,.13f,.16f),groove);
                            }
                        var scratch=P(clasp,"Surco de la lima",new Vector3(side*.150f,side*.022f,.017f),new Vector3(.286f,.008f,.002f),groove);
                        scratch.localRotation=Quaternion.Euler(0,0,8.3f);
                        var rim=P(clasp,"Arista del surco",new Vector3(side*.150f,side*.022f+.0045f,.017f),new Vector3(.286f,.002f,.002f),silver);
                        rim.localRotation=scratch.localRotation;
                    }
                    P(clasp,"Eje de la bisagra",Vector3.zero,new Vector3(.031f,.125f,.031f),brass,PrimitiveType.Cylinder);
                    foreach(int knuckle in new[]{-1,0,1})
                        P(clasp,"Nudillo",new Vector3(0,knuckle*.074f,0),new Vector3(.047f,.032f,.047f),metal,PrimitiveType.Cylinder);
                }
                var check=station.gameObject.AddComponent<WitnessInspection>();
                SetInt(check,"witness",i);SetString(check,"persistentId",PlazaTestigos.Objects[i]);
                SetString(check,"label",titles[i].ToLowerInvariant());SetString(check,"title",titles[i]);
                SetString(check,"requiredFlag",PlazaTestigos.Voices[i]);SetString(check,"hiddenFrom",PlazaTestigos.Proofs[i]);
                SetRef(check,"director",director);SetRef(check,"view",director);SetRef(check,"input",input);
                SetRef(check,"actorPoint",feet);SetRef(check,"subject",subject);SetRef(check,"point",reach);
                SetFloat(check,"lean",.06f);SetFloat(check,"fieldOfView",50f);SetInt(check,"priority",4);
                SetFloat(check,"yawLimit",3f);Set(check,"pitchLimits",p=>p.vector2Value=new Vector2(-3,3));
                SetRef(check,"pointer",pointer);SetRef(check,"clasp",clasp);
            }
            var silhouette=BuildPlazaOutline(root,world.Find("Sector de Pip"));
            SetRef(square,"outline",silhouette.gameObject); SetRefs(square,"outlines",silhouette.GetComponentsInChildren<LineRenderer>(true));
            SetRef(square,"furniture",furniture.gameObject);SetRef(square,"ribbon",props.gameObject);
            SetRef(square,"witnesses",visitors.gameObject);SetRef(square,"originalBrumo",brumo.gameObject);
            SetRef(square,"originalLira",lira.gameObject);SetRef(square,"liraGate",gate);
            SetRef(square,"player",input.transform);
            SetRef(square,"moraDelPatio",patio.parent.gameObject);
            // El editor muestra el estado inicial. La reunión se restituye a partir de las marcas al cargar.
            root.Find("Mora del solar").gameObject.SetActive(false);
            silhouette.gameObject.SetActive(false); furniture.gameObject.SetActive(false);visitors.gameObject.SetActive(false);
        }

        // En la plaza la placa conserva las rutas y el tejado. La leyenda manuscrita no forma parte del grabado.
        // Hornear en edición la segunda cara, tomando la franja de papel contigua. Así ambos estados comparten
        // el mismo encuadre y no se necesita una textura legible ni un segundo material superpuesto en partida.
        static void PrepareMoraMapLabel()
        {
            const string folder = Root + "/Art/Lectura/";
            const string path = folder + "PlanoDeMoraSinNombres.png";
            if (AssetDatabase.LoadAssetAtPath<Texture2D>(path)) return;
            var sheet = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            try
            {
                if (!sheet.LoadImage(System.IO.File.ReadAllBytes(folder + "PlanoTempranoDeMora.png"))
                    || sheet.width != 1000 || sheet.height != 740)
                    throw new InvalidOperationException("Revisar la posición de la leyenda de la casa en el plano de Mora.");
                const int x = 754, y = 211, width = 125, height = 32;
                sheet.SetPixels(x, y, width, height, sheet.GetPixels(x, y - height, width, height));
                System.IO.File.WriteAllBytes(path, sheet.EncodeToPNG());
            }
            finally { Object.DestroyImmediate(sheet); }
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            var src = (TextureImporter)AssetImporter.GetAtPath(folder + "PlanoTempranoDeMora.png");
            var dst = (TextureImporter)AssetImporter.GetAtPath(path);
            var settings = new TextureImporterSettings();
            src.ReadTextureSettings(settings);
            dst.SetTextureSettings(settings);
            dst.textureCompression = src.textureCompression;
            dst.SaveAndReimport();
        }

        static Material TestimonyPage(string asset)
        {
            var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(Root+"/Art/Lectura/"+asset+".png");
            if (!tex) throw new InvalidOperationException("Falta el original del testimonio "+asset);
            string path=MaterialFolder+"/"+asset+".mat";
            var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat)
            {
                mat=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                AssetDatabase.CreateAsset(mat,path);
            }
            mat.SetTexture("_BaseMap",tex);mat.SetColor("_BaseColor",Color.white);EditorUtility.SetDirty(mat);
            return mat;
        }

        static void WalkMoraToWitnesses(Transform patio,PlayerInputReader input,DialogueRunner runner,Vector3 at)
        {
            var walk=patio.GetComponent<ScriptedWalk>();
            if(!walk) walk=patio.gameObject.AddComponent<ScriptedWalk>();
            var path=new[]{
                new Vector3(-16,0,49),new Vector3(-14,0,52.4f),new Vector3(-10,0,53.8f),new Vector3(-4,0,54.2f),
                new Vector3(3,0,53.6f),new Vector3(9,0,50.5f),new Vector3(14.3f,0,45.6f),
                new Vector3(18.2f,.55f,45.6f),new Vector3(22.2f,0,45.6f),new Vector3(23.6f,0,44.2f),
                new Vector3(24.6f,0,41),new Vector3(24.8f,0,36),new Vector3(24.2f,0,30),new Vector3(21.5f,0,24.6f),
                new Vector3(16.8f,0,22),new Vector3(13.4f,0,16.8f),new Vector3(10,0,11),new Vector3(6.3f,0,6.6f),
                new Vector3(8.1f,0,3.1f),new Vector3(9,0,-.8f),new Vector3(14,0,-2.2f),new Vector3(18.5f,0,-3.2f),
                new Vector3(22.3f,0,-3.3f),new Vector3(23.15f,0,-1.1f),at};
            SetRef(walk,"runner",runner);SetRef(walk,"input",input);SetRef(walk,"animator",patio.GetComponent<NpcAnimator>());
            SetFloat(walk,"hop",.008f);
            Set(walk,"legs",a=>{
                a.arraySize=1;var leg=a.GetArrayElementAtIndex(0);var when=leg.FindPropertyRelative("when");when.arraySize=1;
                when.GetArrayElementAtIndex(0).stringValue=ArchiveDrawer.Delivered;
                leg.FindPropertyRelative("waitForControl").boolValue=true;leg.FindPropertyRelative("speed").floatValue=3.8f;
                leg.FindPropertyRelative("endYaw").floatValue=102;leg.FindPropertyRelative("dropAt").intValue=-1;
                leg.FindPropertyRelative("arrivedFlag").stringValue="plaza_mora_llego";
                var points=leg.FindPropertyRelative("points");points.arraySize=path.Length;
                for(int i=0;i<path.Length;i++)points.GetArrayElementAtIndex(i).vector3Value=path[i];
            });
        }

        static Transform BuildPlazaOutline(Transform parent,Transform sector)
        {
            var house=Group("Contorno de la casa de Pip",parent);
            house.SetPositionAndRotation(sector.position+Vector3.up*.04f, sector.rotation);
            var silk=UnlitMat("Halo de la casa de Pip",new Color(.74f,.48f,.89f)*1.35f);
            var gold=UnlitMat("Luz del umbral recordado",new Color(1f,.63f,.22f)*1.54f);
            var shadow=UnlitMat("Trazo lejano de la casa",new Color(.40f,.29f,.49f));
            void Trace(string name,Material mat,float width,params Vector3[] points)
            {
                var line=Group(name,house).gameObject.AddComponent<LineRenderer>();
                line.useWorldSpace=false;line.positionCount=points.Length;line.SetPositions(points);
                line.widthCurve=new AnimationCurve(new Keyframe(0,.35f*width),new Keyframe(.13f,width),
                    new Keyframe(.82f,width),new Keyframe(1,.35f*width));
                line.widthMultiplier=.038f;line.sharedMaterial=mat;line.numCornerVertices=3;line.numCapVertices=3;
                line.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;line.receiveShadows=false;
            }
            // La casa de tablas de Pip tiene cumbrera en X, dos jardineras al sur y la chimenea a la derecha.
            const float x=1.6f,z=1.4f,eaves=1.8f,peak=3.10f;
            foreach (float end in new[]{-x,x})
            {
                var side=end<0?silk:shadow;
                Trace("Hastial de madera",side,.83f,new(end,0,-z),new(end,eaves,-z),new(end,peak,0),new(end,eaves,z),new(end,0,z));
                Trace("Alero del hastial",side,.56f,new(end,eaves,-z),new(end,eaves,z));
            }
            Trace("Cumbrera",silk,1f,new(-x-.16f,peak,0),new(x+.16f,peak,0));
            Trace("Alero sobre la puerta",silk,.93f,new(-x-.15f,eaves-.06f,-z-.13f),new(x+.15f,eaves-.06f,-z-.13f));
            Trace("Chimenea de Pip",silk,.80f,new(.64f,2.58f,.38f),new(.64f,3.36f,.38f),new(1.04f,3.36f,.38f),
                new(1.04f,3.36f,.77f),new(.64f,3.36f,.77f),new(.64f,3.36f,.38f));
            Trace("Aristas de la chimenea",silk,.76f,new(.64f,2.40f,.77f),new(.64f,3.36f,.77f));
            Trace("Borde de piedra de la chimenea",silk,.65f,new(.64f,3.24f,.77f),new(.64f,3.24f,.38f),new(1.04f,3.24f,.38f),new(1.04f,2.62f,.38f));
            Trace("Puerta cerrada",gold,1.03f,new(-.40f,.025f,-z),new(-.40f,1.25f,-z),new(.40f,1.25f,-z),new(.40f,.025f,-z),new(-.40f,.025f,-z));
            Trace("Ventanita de la puerta",gold,.55f,new(-.14f,.44f,-z),new(-.14f,.68f,-z),new(.14f,.68f,-z),new(.14f,.44f,-z),new(-.14f,.44f,-z));
            foreach(float c in new[]{-1f,1f})
            {
                Trace("Marco de la ventana",gold,.65f,new(c-.28f,.70f,-z),new(c-.28f,1.28f,-z),new(c+.28f,1.28f,-z),new(c+.28f,.70f,-z),new(c-.28f,.70f,-z));
                Trace("Parteluz",gold,.45f,new(c,.70f,-z),new(c,1.28f,-z));
                Trace("Jardinera de Pip",silk,.74f,new(c-.35f,.66f,-z-.12f),new(c-.30f,.54f,-z-.12f),new(c+.30f,.54f,-z-.12f),new(c+.35f,.66f,-z-.12f),new(c-.35f,.66f,-z-.12f));
            }
            return house;
        }
    }
}
