using System;
using System.Collections.Generic;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Mission;
using ElBosque.Regions.Archive;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;
using U = ElBosque.Regions.Archive.ArchiveExpedition;
using A = ElBosque.Regions.Archive.ArchiveAction;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string ArchiveSet = "Los testimonios de la ciudad archivada";
        [MenuItem("El Bosque/Subbosque/Instalar los testimonios en la escena abierta")]
        public static void ApplyArchiveJourney()
        {
            var scene = SceneManager.GetActiveScene();
            Transform world = GameObject.Find("Mundo")?.transform;
            if (!world || scene.name != "Valdara" && scene.name != "Subbosque")
                throw new InvalidOperationException("Abre Subbosque o Valdara.");
            PrepareArchiveJourney(world, scene.name == "Valdara");
            EditorSceneManager.MarkSceneDirty(scene);
        }
        static void PrepareArchiveJourney(Transform world, bool village)
        {
            Remove(world, ArchiveSet);
            var group = Group(ArchiveSet, world);
            var u = group.gameObject.AddComponent<U>();
            var stage = Group("Recorrido de campaña", group);
            SetRef(u, "stage", stage.gameObject);
            var db = GardenDatabase();
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            var director = Object.FindAnyObjectByType<CameraDirector>();
            var cat = Object.FindAnyObjectByType<CatMotor>();
            SetRef(u, "dialogue", runner);
            SetRef(u, "cameraDirector", director);
            SetRef(u, "cat", cat);
            if (village)
            {
                var cabin = world.Find("Cabaña de Brumo");
                if (!cabin)
                    throw new InvalidOperationException("Falta el refugio para viajeros de Brumo.");
                var room = Group("Alojamiento provisional de Pip y Elio", stage);
                SetRef(u, "villageHome", room.gameObject);
                var loft = Group("Altillo de huéspedes", room);
                loft.position = new Vector3(-140, -8, 0);
                var sourceFloor = cabin.Find("Suelo interior");
                Transform CopyFloor(string label, Vector3 position, Vector3 size)
                {
                    var source = UnityEngine.Object.Instantiate(sourceFloor.gameObject, loft).transform;
                    source.name = label;
                    source.localPosition = position;
                    source.localScale = size;
                    if (label != "Piso de tablones") source.GetComponent<Renderer>().enabled=false;
                    return source;
                }
                CopyFloor("Piso de tablones", Vector3.zero, new Vector3(4.1f,.08f,3.4f));
                CopyFloor("Pared del fondo", new Vector3(0,1.04f,1.7f), new Vector3(4.12f,2.08f,.12f));
                CopyFloor("Pared occidental", new Vector3(-2.05f,1.04f,0), new Vector3(.12f,2.08f,3.4f));
                CopyFloor("Pared oriental", new Vector3(2.05f,1.04f,0), new Vector3(.12f,2.08f,3.4f));
                CopyFloor("Pared de entrada", new Vector3(0,1.04f,-1.71f), new Vector3(4.12f,2.08f,.12f));
                foreach (string shell in new[] { "Casa_Trasera", "Casa_Fachada" })
                {
                    var panels = Group(shell+" del altillo",loft);
                    panels.gameObject.AddComponent<IsoOccluder>();
                    var woodwork=Kit(shell,panels,Vector3.zero);
                    woodwork.transform.localScale=new Vector3(4.1f/4.5f,1,3.4f/3.5f);
                }
                var furnishings = cabin.Find(GuestRoomName);
                if (!furnishings) throw new InvalidOperationException("Falta el ajuar existente del refugio.");
                var guestBed = furnishings.Find("Lecho");
                var blanket = furnishings.Find("Manta");
                for (int i=0;i<2;i++)
                    foreach (var asset in new[]{guestBed,blanket})
                    {
                        var prop=UnityEngine.Object.Instantiate(asset.gameObject,loft).transform;
                        prop.localPosition=new Vector3(-1.39f + i*.96f,.04f,.89f);
                        prop.name=asset.name+(i==0?" de Pip":" de Elio");
                    }
                var foodKit=AssetDatabase.LoadAssetAtPath<GameObject>(Root+"/Art/Models/EstanciaDeNara.fbx");
                void Provision(string key,Vector3 pos)
                {
                    var src=foodKit.GetComponentsInChildren<MeshFilter>(true).Single(f=>f.sharedMesh.name==key);
                    var prop=Group(key,loft);prop.localPosition=pos;
                    prop.gameObject.AddComponent<MeshFilter>().sharedMesh=src.sharedMesh;
                    prop.gameObject.AddComponent<MeshRenderer>().sharedMaterials=src.GetComponent<MeshRenderer>().sharedMaterials
                        .Select(m=>AssetDatabase.LoadAssetAtPath<Material>(Root+"/Materials/Greybox/Torre de Nara "+m.name+".mat")).ToArray();
                }
                Provision("MesaDeLasDosTazas",new Vector3(.91f,.04f,1.10f));
                Provision("Conservas",new Vector3(.65f,.851f,1.08f));
                Provision("TazaDelTaller",new Vector3(1.43f,.851f,1.04f));
                var light=Group("Luz del tragaluz",loft).gameObject.AddComponent<Light>();
                light.transform.localPosition=new Vector3(.1f,1.8f,.15f);
                light.type=LightType.Point;light.color=new Color(1,.78f,.58f);light.range=6;light.intensity=1.6f;
                var sensor=Group("Altillo de Brumo",loft);sensor.localPosition=Vector3.up*1.45f;
                var bounds=sensor.gameObject.AddComponent<BoxCollider>();bounds.isTrigger=true; bounds.size=new Vector3(4.1f,3,3.42f);
                var framing=sensor.gameObject.AddComponent<CameraZone>();SetString(framing,"zoneId","valdara.cabana.altillo");
                Transform stair=Group("Escalera al altillo",room);stair.position=cabin.TransformPoint(new Vector3(1.70f,.04f,1.27f));
                Transform down=Group("Escalera del dormitorio",loft);down.localPosition=new Vector3(.0f,.04f,-1.43f);
                Material wood=sourceFloor.GetComponent<Renderer>().sharedMaterial;
                foreach(var handrail in new[]{stair,down})
                {
                    var rails = new[]{-.18f,.18f};
                    foreach(float x in rails) Hebra(handrail,"Larguero",new[]{new Vector3(x,0,-.14f),new Vector3(x,1.22f,.09f)},.043f,wood);
                    for (int k=0;k<4;k++)
                    {
                        float t=.17f+k*.25f,z=Mathf.Lerp(-.14f,.09f,t/1.22f);
                        Hebra(handrail,"Peldaño",new[]{new Vector3(-.18f,t,z),new Vector3(.18f,t,z)},.047f,wood);
                    }
                }
                Transform landing=Group("Suelo del altillo",loft);landing.localPosition=new Vector3(0,.07f,-.87f);SetRef(u,"loftLanding",landing);
                var ground=Group("Regreso al cuarto del gato",room);ground.position=cabin.TransformPoint(new Vector3(1.67f,.07f,.19f));ground.rotation=cabin.rotation*Quaternion.Euler(0,190,0);
                SetRef(u,"cabinLanding",ground);
                ArchiveActionAt(stair,u,A.Loft,"subbosque.subir_altillo","Subir al cuarto de Pip y Elio");
                ArchiveActionAt(down,u,A.Cabin,"subbosque.bajar_altillo","Bajar a la cabaña de Brumo");
                var pip = Npc("Pip", loft, loft.TransformPoint(new Vector3(-1.31f,.04f,.10f)), runner);
                var wrist=NpcPart(pip,"Cinta_Violeta");
                if(wrist) SetRef(u,"townWrist",wrist.transform);
                var elio = Npc("Elio", loft, loft.TransformPoint(new Vector3(-.34f,.04f,.14f)), runner);
                ArchiveActionAt(elio, u, A.AtHome, "subbosque.familia_en_valdara", "Hablar con Elio y Pip en su rincón");
                SetRef(u, "temporaryHome",
                       Dialogue("Archivo_Alojamiento",
                                Node("inicio", next: "anotado",
                                     lines: new[] { Line("Elio", "Brumo nos ha dejado este lado del refugio. Es " +
                                                                 "provisional, hasta que podamos reparar nuestra casa."),
                                                    Line("Pip", "Dejamos sitio para quien llegue con la lluvia.") }), Node("anotado", setFlag: "subbosque.familia_alojada")));
                void Witness(Transform person, A action, string id, string label)
                {
                    if (!person) throw new InvalidOperationException("Falta el testigo de la aldea: " + label);
                    var marker = Group(label, room);
                    marker.SetPositionAndRotation(person.position, person.rotation);
                    SetRef(ArchiveActionAt(marker, u, action, id, label), "witness", person);
                }
                Witness(world.Find("Brumo"), A.RememberBrumo, "subbosque.testigo_brumo", "Preguntar a Brumo por la cinta");
                var neighbours = world.Find("Las despedidas y la defensa de Valdara/Puestos de la comunidad");
                Witness(neighbours ? neighbours.Find("Mora") : null, A.RememberMora, "subbosque.testigo_mora", "Preguntar a Mora por el solar");
                SetRef(u, "brumoMemory", Dialogue("Archivo_Recuerdo_de_Brumo",
                    Node("inicio", next: "recordado", lines: new[] {Line("Brumo", "Ahora recuerdo esa cinta violeta en las patas de Pip. Me cuesta todavía ponerle cara a su padre.")}),
                    Node("recordado",setFlag:U.BrumoRecall)));
                SetRef(u, "moraMemory", Dialogue("Archivo_Recuerdo_de_Mora",
                    Node("inicio", next: "recordado", lines: new[] {Line("Mora", "Primero reconocí a Pip por la cinta. Ahora, al verlos juntos, recuerdo a Elio en la puerta. En el mapa aún queda el solar vacío.")}),
                    Node("recordado",setFlag:U.MoraRecall)));
                return;
            }
            var systems = GameObject.Find("Sistemas");
            var save = systems.GetComponent<SaveSystem>() ?? systems.AddComponent<SaveSystem>();
            SetRef(save, "database", db);
            SetRef(save, "player", cat);
            SetRef(save, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(save, "director", director);
            SetString(save, "fileName", "valdara_guardado.json");
            SetString(save, "campaignFlag", U.Started);
            SetString(save, "standaloneFile", "subbosque_guardado.json");
            SetString(save, "legacyScene", "Valdara");
            SetString(save, "layout", "subbosque-terrazas-v1");
            SetRef(
                u, "reunion",
                Dialogue(
                    "Archivo_Pip_y_Elio",
                    Node("inicio", next: "anotado",
                         lines: new[] { Line("Pip", "Pensé que si tú también te olvidabas, ya no habría nadie buscándonos."),
                                        Line("Tú", "Guardamos tu cinta. Y después aprendimos a guardar más que eso."),
                                        Line("Elio", "Quienes llegaron antes dejaban agua y escribían las entregas. Pip y " +
                                                     "yo hemos seguido anotándolas.") }), Node("anotado", setFlag: U.NewWitness)));
            SetRef(u, "protectedRecord",
                   Dialogue("Archivo_Nara_protegida",
                            Node("inicio", next: "anotado",
                                 lines: new[] { Line("Nara · registro",
                                                     "No puedes llamar protección a impedir que alguien se marche."),
                                                Line("Conservador · registro", "Si salen, volveré a perderlos."),
                                                Line("Nara · registro", "No te pertenecen."),
                                                Line("Nara · nota firmada en la herramienta",
                                                     "La evacuación la conozco por los registros que heredé. La barrera la vi yo. Allí le pedí que abriera el paso."),
                                                Line("Registro protegido",
                                                     "Nara llegó a la barrera. Los soportes de la aldea habrían caído con " +
                                                     "el núcleo; la red comunitaria los sostiene ahora.") }), Node("anotado", setFlag: U.Nara)));
            void Proof(string field, string asset, string id, string label, string body)
            {
                var item = Evidence(asset, id, label, body, Provenance.ProtectedAnchor);
                if (!db.Evidence.Contains(item))
                    db.Evidence.Add(item);
                SetRef(u, field, item);
            }
            Proof("familyRecord", "PipElioRescatados", U.Rescued, "Pip y Elio en el refugio",
                  "La cinta de la primera noche los vincula a Valdara. Las entregas fechadas y el relato de ambos prueban " +
                  "que vivieron allí después de desaparecer.");
            Proof("photoRecord", "FotografiaDelArchivo", U.Photo, "Las capas de la fotografía",
                  "La emulsión conectada se actualizó después de la ceremonia. La copia exterior de Alma y Nara mantiene " +
                  "su imagen.");
            Proof("operations", "OrdenDelArchivo", U.Order, "El cambio de las órdenes",
                  "Tres placas muestran evacuación, reparación y una salida permitida. El sello posterior exige retener y " +
                  "corregir.");
            Proof("confrontation", "RegistroDeLaHerramienta", U.Nara, "La herramienta de Nara",
                  "El canal protegido guarda su confrontación. Desconectar antes la barrera habría dejado caer los " +
                  "soportes del pueblo.");
            Proof("mandate", "LectorDelArchivo", U.Authority, "La orden y el filtro",
                  "Los tres principios verifican la orden original. El filtro retenía los testimonios; el acceso requiere " +
                  "la decisión de las comunidades.");
            EditorUtility.SetDirty(db);
            var gallery = world.Find("Edificios, memorias y soportes");
            if (!gallery)
                throw new InvalidOperationException("Faltan los diez indicios originales del Subbosque.");
            SetRefs(u, "gallery", gallery.GetComponentsInChildren<Examinable>(true));
            Transform At(string name, int x, int y, float h = 0)
            {
                var t = Group(name, stage);
                t.position = SubPixel(x, y, h);
                return t;
            }
            var well = At("El umbral de vuelta al pozo", 397, 919);
            PutRegionPassage(well, U.Well, "Subir a la plaza de Valdara", "Valdara", U.HomeGate, U.Started, "", "",
                             U.Started, SubPixel(388, 941, 0) + Vector3.up * .035f);
            ArchiveActionAt(At("Placa que repite el signo de Valdara", 411, 899), u, A.ReturnMark, "subbosque.fijar_regreso",
                            "Fijar el regreso y consultar el mapa del mercado");
            var market = At("Umbral iluminado del mercado", 559, 821);
            ArchiveActionAt(market, u, A.ShortcutLatch, "subbosque.abrir_atajo",
                            "Abrir el paso marcado hacia la calle media");
            ArchiveActionAt(market, u, A.MarketMouth, "subbosque.atajo_mercado", "Cruzar el umbral hasta la calle media");
            var terrace = At("Umbral de la calle media", 938, 429, 1.4f);
            ArchiveActionAt(terrace, u, A.TerraceMouth, "subbosque.atajo_terraza",
                            "Volver por el umbral de la luz del mercado");
            SetRef(u, "market", At("Salida segura al mercado", 548, 825));
            SetRef(u, "terrace", At("Salida segura a la calle media", 928, 429, 1.4f));
            var latch = At("Cerrojo de la puerta oriental", 1004, 324, 1.4f);
            ArchiveActionAt(latch, u, A.ShelterDoor, "subbosque.reparar_entrada",
                            "Reparar la conexión exterior del refugio");
            var leaf = At("Hoja móvil del refugio", 1011, 325, 1.4f);
            Instrument(leaf, "Resguardo_Interior", scale: 3.2f);
            var door = leaf.gameObject.AddComponent<BoxCollider>();
            door.size = new Vector3(.86f, 1.12f, .09f);
            door.center = new Vector3(0, .54f, -.54f);
            SetRef(u, "doorLeaf", leaf);
            GameObject Ribbon(Transform target, Vector3 local)
            {
                var model=AssetDatabase.LoadAssetAtPath<GameObject>(Root+"/Art/CabanaHuesped/CintaDePip.fbx").GetComponentInChildren<MeshFilter>(true);
                var strip=Group("Nudo violeta de la primera noche",target);
                strip.localPosition=local;strip.localScale=Vector3.one*1.4f;
                strip.gameObject.AddComponent<MeshFilter>().sharedMesh=model.sharedMesh;
                strip.gameObject.AddComponent<MeshRenderer>().sharedMaterials=model.GetComponent<MeshRenderer>().sharedMaterials.Select(m=>
                    AssetDatabase.LoadAssetAtPath<Material>(Root+"/Materials/Greybox/"+(m.name=="NudoVioleta"?"Nudo ciruela de Pip":m.name=="BordeDeLavanda"?"Orillo violeta de Pip":"Seda ciruela de Pip")+".mat")).ToArray();
                strip.gameObject.SetActive(false);
                return strip.gameObject;
            }
            SetRef(u,"ribbonAtLatch",Ribbon(latch,new Vector3(0,.65f,0)).transform);
            var familyPost=At("Poste de las familias junto al pozo",420,886);
            Instrument(familyPost,"Poste_Rumbos",scale:.80f);
            SetRef(u,"ribbonAtWell",Ribbon(familyPost,new Vector3(0,.58f,0)).transform);
            var familyStart = SubPixel(1020, 337, 1.4f);
            var kid = Npc("Pip", stage, familyStart + Vector3.left * .24f, runner);
            NpcPart(kid,"Cinta_Violeta")?.SetActive(false);
            var adult = Npc("Elio", stage, familyStart + Vector3.right * .24f, runner);
            SetRef(u, "pip", kid);
            SetRef(u, "elio", adult);
            SetRef(u, "pipRig", kid.GetComponent<NpcAnimator>());
            SetRef(u, "elioRig", adult.GetComponent<NpcAnimator>());
            ArchiveActionAt(kid, u, A.Family, "subbosque.vivencia_pip_elio", "Escuchar lo que recuerdan Pip y Elio");
            ArchiveActionAt(adult, u, A.Escort, "subbosque.esperar_familia", "Esperar o continuar con Elio");
            ArchiveActionAt(latch, u, A.RibbonMount, "subbosque.cinta_salida",
                            "Poner la cinta de Pip en el soporte de salida");
            ReadArchive(At("Entregas firmadas del refugio", 933, 320, 1.4f), u, A.Records, "subbosque.leer_entregas",
                        "las entregas del refugio", "Las últimas entregas",
                        "Hay aceite, agua y envoltorios abiertos. La fecha y las firmas son posteriores a la primera " +
                        "noche. ¿Qué han vivido desde entonces las personas que escribieron esto?");
            var neighbour = At("Vano del cuarto contiguo", 1007, 330, 1.4f);
            ArchiveActionAt(neighbour,u,A.Neighbour,"subbosque.voz_cuarto_contiguo","Escuchar a quien ordena las entregas detrás del vano");
            var voice = neighbour.gameObject.AddComponent<AudioSource>();
            voice.playOnAwake=false; voice.spatialBlend=1; voice.dopplerLevel=0;
            voice.minDistance=.85f; voice.maxDistance=7f; voice.rolloffMode=AudioRolloffMode.Linear;
            voice.clip=AssetDatabase.LoadAssetAtPath<AudioClip>(Root+"/Audio/Juego/VozCuartoDeRefugio.wav");
            if (!voice.clip) throw new InvalidOperationException("Falta el motivo vocal del cuarto contiguo.");
            SetRef(u,"residentVoice",voice);
            SetRef(u,"adjacentRoom",Dialogue("Archivo_Desde_el_cuarto_contiguo",
                 Node("inicio",lines:new[]{Line("Voz del cuarto contiguo","Elio, ya anoté el agua de hoy. Os dejo una jarra para el camino.")})));
            Vector3[] path = {
                familyStart,           SubPixel(989, 388, 1.4f), SubPixel(944, 421, 1.4f), SubPixel(938, 429, 1.4f),
                SubPixel(559, 821, 0), SubPixel(510, 838, 0),    SubPixel(461, 857, 0),    SubPixel(411, 899, 0)
            };
            var steps = new Transform[path.Length];
            for (int i = 0; i < path.Length; i++)
            {
                steps[i] = Group("Apoyo seguro " + (i + 1), stage);
                steps[i].position = path[i] + Vector3.up * .025f;
                int j = i + 1 < path.Length && i != 3 ? i + 1 : i - 1;
                Vector3 along = Vector3.ProjectOnPlane(path[j] - path[i], Vector3.up);
                if (along.sqrMagnitude > .001f)
                    steps[i].rotation = Quaternion.LookRotation(along);
            }
            SetRefs(u, "escort", steps);
            SetInt(u, "marketStep", 4);
            ArchiveActionAt(kid, u, A.Give, "subbosque.devolver_cinta", "Devolver la cinta a Pip");
            ArchiveActionAt(familyPost, u, A.Tie, "subbosque.anudar_cinta",
                            "Anudar la cinta aquí con Pip");
            BuildArchiveRecords(u, stage, At);
        }
        static Transform Npc(string name, Transform parent, Vector3 at, DialogueRunner runner)
        {
            var actor = Group(name + " · archivo", parent);
            actor.position = at;
            actor.rotation = Quaternion.Euler(0, 180, 0);
            NpcModel(actor, name);
            AnimateNpc(actor, name, runner);
            return actor;
        }
        static ArchiveStation ArchiveActionAt(Transform prop, U u, A action, string id, string label, int index = 0)
        {
            var k = prop.gameObject.AddComponent<ArchiveStation>();
            SetString(k, "persistentId", id);
            SetString(k, "caption", label);
            SetInt(k, "priority", action == A.Finalize ? 5 : 3);
            Set(k, "action", p => p.enumValueIndex = (int)action);
            SetInt(k, "index", index);
            SetRef(k, "expedition", u);
            var point = Group("Alcance " + action, prop);
            point.localPosition = Vector3.up * .44f;
            SetRef(k, "point", point);
            return k;
        }
        static ArchiveReading ReadArchive(Transform prop, U u, A action, string id, string label, string title, string body)
        {
            var read = prop.gameObject.AddComponent<ArchiveReading>();
            SetString(read, "persistentId", id);
            SetString(read, "label", label);
            SetString(read, "title", title);
            SetString(read, "body", body);
            SetRef(read, "expedition", u);
            Set(read, "action", p => p.enumValueIndex = (int)action);
            SetInt(read, "priority", 4);
            SetRef(read, "director", Object.FindAnyObjectByType<CameraDirector>());
            var subject = Group("Relieve y letras", prop);
            subject.localPosition = Vector3.up * .53f;
            var feet = Group("Lado de lectura", prop);
            feet.localPosition = Vector3.back * .68f;
            SetRef(read, "point", subject);
            SetRef(read, "subject", subject);
            SetRef(read, "actorPoint", feet);
            Set(read, "readFromReach", p => p.boolValue = true);
            SetFloat(read, "readSeconds", 1.1f);
            UnityEventTools.AddPersistentListener(read.FirstReadClosed, read.FinishReading);
            return read;
        }
        static void BuildArchiveRecords(U u, Transform stage, Func<string, int, int, float, Transform> at)
        {
            var photo = at("Las capas de la fotografía", 322, 388, 1.4f);
            var furniture=stage.parent.parent.Find("Edificios, memorias y soportes/Mesa_De_La_Emulsion");
            if (!furniture) throw new InvalidOperationException("La casa del archivo perdió la mesa de la emulsión.");
            photo.SetPositionAndRotation(furniture.position,furniture.rotation);
            // La pintura del archivo está en la bandeja. A su espalda, el FBX conserva la copia exterior.
            var ray = Group("Alimentación que cambia la emulsión", photo);
            ray.localPosition=new Vector3(-.43f,.75f,-.15f);
            Hebra(ray, "Raíz en el papel", new[] { Vector3.zero,new Vector3(.04f,.045f,.02f),
                        new Vector3(.13f,.06f,.12f),new Vector3(.23f,.06f,.10f)},.009f,PMat("MascaraLuz"));
            SetRef(u,"repeatLayer",ray);
            var layers=Group("Borde móvil de la emulsión reciente",photo);
            SetRef(u,"photoLayers",layers);
            Material pigment=AssetDatabase.LoadAssetAtPath<Material>(Root+"/Materials/Subbosque/Arquitectura PapelArchivo.mat");
            if (!pigment) throw new InvalidOperationException("Falta el papel de las placas del Subbosque.");
            Hebra(layers,"Perfil del papel sobre la placa",new[]{new Vector3(-.36f,.805f,-.22f),new Vector3(-.36f,.806f,.054f),
                  new Vector3(.01f,.806f,.054f),new Vector3(.01f,.805f,-.22f),new Vector3(-.36f,.805f,-.22f)},.006f,pigment);
            Hebra(layers,"Muesca del revelado posterior",new[]{new Vector3(-.26f,.809f,-.22f),new Vector3(-.25f,.809f,-.199f),
                 new Vector3(-.237f,.809f,-.22f)},.006f,pigment);
            void PhotoRead(A action,string id,string label,string title,string body)
            {
                var read=ReadArchive(photo,u,action,id,label,title,body);
                var targets=new SerializedObject(read);
                ((Transform)targets.FindProperty("subject").objectReferenceValue).localPosition=new Vector3(-.13f,.81f,-.09f);
                ((Transform)targets.FindProperty("actorPoint").objectReferenceValue).localPosition=new Vector3(-.12f,0,-.90f);
            }
            PhotoRead(A.Emulsion,U.Emulsion,"la emulsión","La fotografía que se actualiza",
                "La figura del gato aparece en la capa nueva. El borde antiguo de la emulsión sigue debajo. La luz de la raíz corre por el papel.");
            var breaker=Group("Acople de la fotografía",photo);breaker.localPosition=new Vector3(.44f,0,-.27f);
            ArchiveActionAt(breaker,u,A.PowerCut,"subbosque.cortar_foto","Separar de la raíz la alimentación de esta copia");
            PhotoRead(A.Photo,U.Photo,"la copia y la fotografía exterior","Dos fotografías y una fecha",
                "La copia del archivo tiene dos capas. Su actualización siguió al registro de la ceremonia. En la fotografía exterior de Alma y Nara no ha aparecido el protagonista.");
            int[] xs = { 549, 636, 673 }, ys = { 251, 243, 235 };
            var reliefs = new Transform[3];
            var figures = new Transform[3];
            var gates = new Transform[3];
            string[] titles = { "La evacuación", "La reparación", "La despedida" };
            string[] texts = {
                "En el relieve, el guardián abre el camino para que las familias de la Noche Sin Cielo alcancen el refugio.",
                "Los vecinos reconstruyen un arco. El guardián sostiene el vano mientras trabajan y el registro conserva " +
                "sus nombres.",
                "Una familia sale del asentamiento. La placa conserva la autorización antigua para marcharse."
            };
            for (int i = 0; i < 3; i++)
            {
                var tablet = at(titles[i], xs[i], ys[i], 2.7f);
                var scene = Group("Lectura de figuras grabadas", tablet);
                scene.localPosition = new Vector3(0, .59f, .05f);
                reliefs[i] = scene;
                var witness = Group("Figura del relieve", scene);
                figures[i] = witness;
                var shape = PMat("MascaraLuz");
                Hebra(witness, "Perfil de cabeza y cuerpo",
                      new[] { new Vector3(-.07f, .02f, 0), new Vector3(-.04f, .07f, 0), new Vector3(-.057f, .132f, 0),
                              new Vector3(-.035f, .16f, 0), new Vector3(.003f, .141f, 0), new Vector3(.008f, .102f, 0),
                              new Vector3(-.017f, .077f, 0), new Vector3(.033f, .022f, 0) },
                      .012f, shape);
                var gate = Group(i == 1 ? "Bloque que se sostiene" : "Umbral que se abre", scene);
                gate.localPosition = Vector3.right * .068f;
                gates[i] = gate;
                Hebra(gate, "Marco tallado",
                      new[] { new Vector3(0, 0, 0), new Vector3(0, .18f, 0), new Vector3(.052f, .204f, 0),
                              new Vector3(.095f, .168f, 0), new Vector3(.095f, 0, 0) },
                      .014f, shape);
                var action = new[] { A.OldEvacuation, A.OldRepair, A.OldFarewell }[i];
                ReadArchive(tablet, u, action, new[] { U.Evacuation, U.Repair, U.Goodbye }[i], "el relieve y su inscripción",
                            titles[i], texts[i]);
            }
            SetRefs(u, "reliefs", reliefs);
            SetRefs(u, "figures", figures);
            SetRefs(u, "leaves", gates);
            var order = ReadArchive(at("La corrección más reciente", 719, 221, 2.7f), u, A.Order, U.Order, "la orden reciente",
                        "Retención y corrección",
                        "El sello más reciente sustituye la evacuación y la salida permitida. Ordena retener y corregir a " +
                        "quien cruza. Su fecha es posterior a los tres relieves. En el margen figura la firma de Nara: «De la evacuación doy cuenta por los registros que heredé. Yo vi cerrarse la barrera».");
            // La cara escrita mira al sur. El pilar queda delante del tablero en el eje central.
            order.transform.Find("Relieve y letras").localPosition = Vector3.up * .68f;
            order.transform.Find("Lado de lectura").localPosition = new Vector3(-.70f, 0, -.45f);
            var tool = at("La mordaza y el registro de Nara", 726, 175, 3.6f);
            var jaw=Instrument(tool,"Lengueta_Contacto",new Vector3(.22f,.69f,-.11f),.64f);
            SetRef(u,"toolJaw",jaw.transform);
            ArchiveActionAt(tool, u, A.RepairTool, "subbosque.reparar_mordaza", "Encajar la segunda mitad de la mordaza");
            ArchiveActionAt(tool, u, A.ProtectedRecord, "subbosque.oir_registro",
                            "Reproducir el registro protegido de Nara");
            string[] principles = { "Memoria", "Cambio", "Despedida" };
            var reader = at("Lector antiguo y tres ranuras", 1339, 555, 2.4f);
            var insertedPieces=new Transform[3];
            string[] plaques={"TablaOndas","TablaEspiral","TablaArcos"};
            var kit=AssetDatabase.LoadAssetAtPath<GameObject>(Root+"/Art/Models/EstanciaDeNara.fbx");
            var models=kit.GetComponentsInChildren<MeshFilter>(true);
            var town=stage.parent.parent.Find("Edificios, memorias y soportes");
            for (int i = 0; i < 3; i++)
            {
                // Cada testimonio se deposita en uno de los atriles modelados junto al lector.
                var surface=town.Find("Pedestal_De_Lectura_"+(char)('A'+i));
                if(!surface)throw new InvalidOperationException("Falta el atril del lector "+i);
                var slot=Group("Ranura de "+principles[i],stage);
                var top=surface.GetComponent<MeshRenderer>().bounds;
                slot.position=new Vector3(top.center.x,top.min.y+.05f,top.center.z-top.extents.z);
                ArchiveActionAt(slot,u,A.Slide,"subbosque.colocar_"+U.Testimonies[i],"Colocar el testimonio de "+principles[i],i);
                var deposited=Group("Testimonio de "+principles[i]+" colocado",slot);
                deposited.position=new Vector3(top.center.x,top.max.y+.012f,top.center.z);
                deposited.localRotation=Quaternion.Euler(75,0,0);
                deposited.localScale=Vector3.one*.64f;
                var src=models.Single(k=>k.sharedMesh.name==plaques[i]);
                deposited.gameObject.AddComponent<MeshFilter>().sharedMesh=src.sharedMesh;
                deposited.gameObject.AddComponent<MeshRenderer>().sharedMaterials=src.GetComponent<MeshRenderer>().sharedMaterials
                    .Select(m=>AssetDatabase.LoadAssetAtPath<Material>(Root+"/Materials/Greybox/Torre de Nara "+m.name+".mat")).ToArray();
                insertedPieces[i]=deposited;
                deposited.gameObject.SetActive(false);
            }
            SetRefs(u,"piecesInReader",insertedPieces);
            ReadArchive(reader, u, A.Filter, U.Read, "el mandato original y su filtro", "Dos textos sobre el mismo lector",
                        "La orden original conserva las decisiones de la comunidad. Una orden de emergencia quedó " +
                        "permanente: corregía recuerdos e impedía que llegaran al árbol testimonios discrepantes.");
            ArchiveActionAt(at("La copia para la asamblea", 1370, 564, 2.4f), u, A.Finalize, "subbosque.copia_asamblea",
                            "Preparar la copia para las comunidades de Valdara");
        }
    }
}
