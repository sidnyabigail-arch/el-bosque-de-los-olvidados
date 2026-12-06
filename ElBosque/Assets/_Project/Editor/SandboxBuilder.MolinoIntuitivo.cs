using System.Linq;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Interaction;
using ElBosque.Resonance;
using ElBosque.Player;
using UnityEngine;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void PrepareMolinoIntuitivo(Transform world)
        {
            var mill = world.Find("Molino");
            var room = mill.Find("Cuarto de mantenimiento");
            var knock = room.Find("Golpe en la puerta").GetComponent<StoryBeat>();
            SetString(knock, "message", "");
            SetFloat(knock, "shake", 0f);
            // El evento original conserva el sello de primera lectura incluso al cargar una partida antigua.
            var restoration = room.Find("Restauración").GetComponent<StoryBeat>();
            SetRef(restoration, "dialogue", null);
            SetString(restoration, "message", "");

            var door = mill.Find("Puerta").GetComponent<Door>();
            SetString(door, "requiredFlag", "brumo_mapa");
            SetString(door, "lockedReason", "En el solar de Pip, compara la marca del suelo con el mapa de Mora.");
            SetString(door, "interiorProgress", "valdara.molino.palanca");
            Set(door, "openingConditions", p =>
            {
                p.arraySize = 2;
                var defense = p.GetArrayElementAtIndex(0);
                defense.FindPropertyRelative("milestone").stringValue = "valdara.molino.defensa";
                defense.FindPropertyRelative("reason").stringValue = "La Corteza del canal aún protege la puerta.";
                var root = p.GetArrayElementAtIndex(1);
                root.FindPropertyRelative("milestone").stringValue = "valdara.molino.raiz_del_canal";
                root.FindPropertyRelative("reason").stringValue = "Haz sonar la campanilla sobre la raíz blanca del patio.";
            });
            var connection = mill.Find("Patio/Conexión bajo la puerta").GetComponent<ResonantConnection>();
            SetString(connection, "discoveredFlag", "valdara.molino.raiz_del_canal");
            const string name = "El molino recuerda";
            Remove(world, name);
            var stage = Group(name, world);
            MarkMillRail(mill);
            PrepararEstriboDelMolino(mill, Object.FindAnyObjectByType<RouteProgress>());
            var cat = Object.FindAnyObjectByType<CatMotor>();
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            var director = Object.FindAnyObjectByType<CameraDirector>();
            var roof = mill.Find("Tejados").GetComponent<IsoOccluder>();
            SetFloat(roof, "hiddenOpacity", 0f);
            SetFloat(roof, "hiddenBodyOpacity", 0f);
            var section = stage.gameObject.AddComponent<MillRoofSection>();
            SetRef(section, "mill", mill);
            SetRef(section, "player", cat);
            SetRef(section, "director", director);
            SetRef(section, "roof", roof);
            foreach (var item in room.GetComponentsInChildren<Pickup>(true))
            {
                // Los objetos de la sala conservan sus posiciones al borde del estante o el suelo.
                // El rayo acaba por encima de la tabla y ya no choca contra el suelo del molino.
                if (item.PersistentId != "valdara.molino.pieza" && item.PersistentId != "valdara.molino.copia_placa"
                    && item.PersistentId != "valdara.molino.placa") continue;
                var target = item.transform.Find("Borde de recogida");
                if (!target) target = Group("Borde de recogida", item.transform);
                target.position = item.transform.position + Vector3.up * .21f;
                SetRef(item, "point", target);
                if (item.PersistentId == "valdara.molino.pieza") continue;
                Remove(item.transform, "Marca del sector este");
                var etching = Group("Marca del sector este", item.transform);
                var ink = Mat("Grabado de la placa del este", new Color(.20f,.12f,.06f));
                // En ambas placas horizontales, las dos incisiones dibujan la misma marca que en el mapa.
                foreach (float side in new[]{-1f,1f})
                    Part(PrimitiveType.Cube,"Surco de cobre oscuro",etching,new Vector3(side*.096f,.525f,-.025f),
                         new Vector3(.067f,.05f,.48f),ink,Quaternion.Euler(0,side*-32f,0));
            }
            BuildMillApproach(stage, mill, cat, director);
            BuildMillApparition(stage, mill, runner, cat.transform);
            BuildMillRecollection(stage, room, runner, cat.transform);
            BuildMillMapShot(stage, mill, runner, cat.transform);
        }

        static void MarkMillRail(Transform mill)
        {
            const string label = "Luz del torno y huellas";
            Remove(mill, label);
            var signs = Group(label, mill);
            var bronze = Mat("Metal pulido del torno", new Color(.82f,.58f,.26f));
            var chalk = Mat("Tiza gastada del carril", new Color(.82f,.73f,.53f));
            var amber = Mat("Mecha del torno", new Color(1f,.64f,.25f), true);
            var dark = Mat("Hierro del candil del torno", new Color(.21f,.16f,.12f));
            foreach (float z in new[] {6.77f, 7.23f})
            {
                Part(PrimitiveType.Cube, "Borde gastado de rodadura", signs, new Vector3(.11f,.061f,z),
                     new Vector3(2.67f,.012f,.055f),bronze);
                for (int n = 0; n < 4; n++)
                    Part(PrimitiveType.Cube,"Rozadura en las tablas", signs, new Vector3(-.54f+n*.45f,.048f,z-.12f),
                         new Vector3(.24f,.008f,.045f),chalk,Quaternion.Euler(0,3f*n-4f,0));
            }
            foreach (float y in new[] {.15f,.28f})
                Part(PrimitiveType.Cube,"Banda del tope", signs, new Vector3(1.55f,y,6.642f),new Vector3(.15f,.045f,.018f),bronze);
            var crate = mill.Find("Caja con asas");
            Remove(crate, "Asidero de cuerda clara");
            var grip = Group("Asidero de cuerda clara", crate);
            grip.localPosition = new Vector3(-.32f,.35f,-.02f);
            Part(PrimitiveType.Cube,"Barra de agarre",grip,new Vector3(-.025f,0,0),new Vector3(.055f,.07f,.33f),bronze);
            foreach (float z in new[]{-.14f,.14f})
                Part(PrimitiveType.Cube,"Abrazadera",grip,new Vector3(-.005f,0,z),new Vector3(.075f,.09f,.037f),chalk);
            var lantern = Group("Candil que ilumina la palanca",signs);
            lantern.localPosition = new Vector3(1.68f,1.78f,7.26f);
            foreach (float y in new[]{-.13f,.13f})
                Part(PrimitiveType.Cylinder,"Tapa del candil",lantern,new Vector3(0,y,0),new Vector3(.27f,.024f,.23f),dark);
            Part(PrimitiveType.Sphere,"Llama tras el cristal",lantern,Vector3.zero,new Vector3(.14f,.24f,.12f),amber);
            foreach(float x in new[]{-.086f,.086f})
                Part(PrimitiveType.Cube,"Varilla del candil",lantern,new Vector3(x,0,-.04f),new Vector3(.018f,.28f,.018f),dark);
            var light = lantern.gameObject.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = new Color(1f,.75f,.47f);
            light.range = 4.5f;
            light.intensity = 2.2f;
            light.shadows = LightShadows.None;
        }

        public static void ApplyEstriboDelMolino()
        {
            var escena = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (escena.path != ValdaraPath || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición para aplicar el estribo.");
            var raices = escena.GetRootGameObjects();
            var molino = raices.Single(r => r.name == "Mundo").transform.Find("Molino");
            var recorrido = raices.Single(r => r.name == "Sistemas").GetComponent<RouteProgress>();
            if (PrepararEstriboDelMolino(molino, recorrido))
                UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(escena);
        }

        static bool PrepararEstriboDelMolino(Transform molino, RouteProgress recorrido)
        {
            var caja = molino.Find("Caja con asas").GetComponent<RailPushable>();
            var arista = caja.transform.Find("Peldaño/Arista");
            const string nombre = "Estribo de latón";
            var estribo = arista.Find(nombre);
            var datos = new UnityEditor.SerializedObject(recorrido);
            var cajaGuiada = datos.FindProperty("cajaDelMolino");
            var estriboGuiado = datos.FindProperty("estriboDelPasillo");
            var cuerpoGuiado = datos.FindProperty("cuerpoDeLaCaja");
            var cuerpo = caja.transform.Find("Cuerpo").GetComponent<BoxCollider>();
            if (estribo && cajaGuiada.objectReferenceValue == caja && estriboGuiado.objectReferenceValue == estribo
                && cuerpoGuiado.objectReferenceValue == cuerpo)
                return false;

            if (!estribo)
            {
                // Z local de la arista mira al pasillo. El asa de arrastre está en la cara perpendicular.
                var laton = caja.transform.Find("Asidero de cuerda clara/Barra de agarre").GetComponent<Renderer>().sharedMaterial;
                var hierro = caja.transform.Find("Asa").GetComponent<Renderer>().sharedMaterial;
                estribo = Group(nombre, arista);
                Part(PrimitiveType.Cube, "Pisadera baja", estribo, new Vector3(0, -.26f, .064f),
                    new Vector3(.52f, .050f, .118f), laton);
                foreach (float x in new[] {-.20f, .20f})
                {
                    Part(PrimitiveType.Cube, "Pletina", estribo, new Vector3(x, -.19f, .016f),
                        new Vector3(.045f, .29f, .032f), hierro);
                    Part(PrimitiveType.Cube, "Cartela", estribo, new Vector3(x, -.31f, .050f),
                        new Vector3(.040f, .034f, .12f), hierro, Quaternion.Euler(-34f, 0, 0));
                }
                // Una cantonera doblada sobre la tapa deja ver el mismo borde desde el extremo del carril.
                Part(PrimitiveType.Cube, "Canto de latón", estribo, new Vector3(0, -.018f, .012f),
                    new Vector3(.55f, .062f, .024f), laton);
                Part(PrimitiveType.Cube, "Vuelta sobre la tapa", estribo, new Vector3(0, .007f, -.029f),
                    new Vector3(.55f, .012f, .076f), laton);
            }
            cajaGuiada.objectReferenceValue = caja;
            estriboGuiado.objectReferenceValue = estribo;
            cuerpoGuiado.objectReferenceValue = cuerpo;
            datos.ApplyModifiedPropertiesWithoutUndo();
            return true;
        }

        static void BuildMillApproach(Transform stage, Transform mill, CatMotor cat, CameraDirector director)
        {
            var arena = Group("Defensa del canal", stage);
            var at = mill.TransformPoint(new Vector3(-2.1f, .02f, -6.2f));
            var enemy = BuildCorteza(arena, director, at, mill.eulerAngles.y + 155f, "valdara.molino.sin_botin");
            enemy.name = "Corteza del canal";
            SetRef(enemy, "dropOnDisarm", null);
            Object.DestroyImmediate(enemy.transform.Find("Fragmento de soporte").gameObject);
            Set(enemy, "emerges", p => p.boolValue = true);
            var checkpoint = Group("Losa de la entrada del patio", arena);
            checkpoint.position = mill.TransformPoint(new Vector3(-4.4f, .08f, -8.4f));
            checkpoint.LookAt(at);
            var zone = Group("Encuentro del canal", arena);
            zone.SetPositionAndRotation(at, mill.rotation);
            var box = zone.gameObject.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.center = new Vector3(.5f, .65f, 1.5f);
            box.size = new Vector3(10f, 2.1f, 9f);
            var encounter = zone.gameObject.AddComponent<EncounterController>();
            SetString(encounter, "persistentId", "valdara.molino.defensa");
            SetString(encounter, "requiredFlag", "brumo_mapa");
            SetRefs(encounter, "enemies", enemy);
            SetRef(encounter, "director", director);
            SetRef(encounter, "input", cat.GetComponent<PlayerInputReader>());
            SetRef(encounter, "player", cat);
            SetRef(encounter, "playerHealth", cat.GetComponent<Health>());
            SetRef(encounter, "playerCombat", cat.GetComponent<CatCombat>());
            SetRef(encounter, "checkpoint", checkpoint);
            // El pulso ya revela aquí la conexión real que pasa por debajo de la puerta.
            Gate(stage, arena.gameObject, "brumo_mapa", "valdara.molino.palanca");
            VincularOclusionCanal(encounter, enemy.transform);
        }

        static void VincularOclusionCanal(EncounterController encounter, Transform opponent)
        {
            var fader = Object.FindAnyObjectByType<OcclusionFader>();
            SetRef(fader, "encounter", encounter);
            SetRef(fader, "opponent", opponent);
        }

        public static void ApplyOclusionCanal()
        {
            var arena = GameObject.Find("El molino recuerda").transform.Find("Defensa del canal");
            VincularOclusionCanal(arena.Find("Encuentro del canal").GetComponent<EncounterController>(),
                                 arena.Find("Corteza del canal"));
        }

        static Transform MemoryActor(Transform parent, string label, string model, Vector3 localPosition,
                                     float yaw, DialogueRunner runner)
        {
            var actor = Group(label, parent);
            actor.SetLocalPositionAndRotation(localPosition, Quaternion.Euler(0, yaw, 0));
            NpcModel(actor, model);
            AnimateNpc(actor, model, runner);
            return actor;
        }

        static void BuildMillApparition(Transform stage, Transform mill, DialogueRunner runner, Transform player)
        {
            var echo = MemoryActor(stage, "Figura en la abertura", "Pip", Vector3.zero, 0, runner);
            var start = mill.TransformPoint(new Vector3(-.45f, .05f, 8.18f));
            var end = mill.TransformPoint(new Vector3(.57f, .05f, 7.76f));
            echo.position = start;
            echo.localScale = Vector3.one * .85f;
            var silver = Mat("Contraluz de la figura infantil", new Color(.40f, .52f, .57f));
            foreach (var skin in echo.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                skin.sharedMaterials = skin.sharedMaterials.Select(_ => silver).ToArray();
            echo.gameObject.SetActive(false);
            var s = new CutsceneScript { VillageSky = false };
            var camera = mill.TransformPoint(new Vector3(1.05f, .73f, 11.8f));
            var look = start + Vector3.up * .37f;
            s.Shot(0f, "El golpe procede de la abertura del vestíbulo", CutsceneFrame.World, camera, look, 36);
            var lintel = Group("Dintel de donde viene el golpe", stage);
            lintel.position = mill.TransformPoint(new Vector3(.25f, 1.92f, 7.65f));
            s.Sound(.35f, SoundKeys.Knock, lintel);
            s.Piece(1.3f, "Algo corta la luz", echo, CutscenePieceAction.Show);
            s.Animate(1.45f, "La figura alza la cabeza", echo, "Reposo");
            s.Move(2.8f, "Se desliza hacia la abertura", echo, .48f, .85f, start, end);
            s.Piece(4.75f, "Queda el marco vacío", echo, CutscenePieceAction.Hide);
            s.Sound(4.8f, SoundKeys.StepWood, echo, .55f);
            s.Shot(5.5f, "La mesa y el soporte comparten el cuarto", CutsceneFrame.World,
                   mill.TransformPoint(new Vector3(.15f, 1.25f, 9.5f)),
                   mill.TransformPoint(new Vector3(-1.3f, .54f, 11.65f)), 47);
            s.Return(7.75f, .8f);
            AddCutscene(stage, "Una figura al cerrar el diario", "valdara.corto.figura_molino", s, runner,
                        player, "valdara.molino.golpe", new[] { "molino_restaurado" }, mill.Find("Cuarto de mantenimiento/Mesa"), 6, .12f);
        }

        static void BuildMillRecollection(Transform stage, Transform room, DialogueRunner runner, Transform player)
        {
            // Réplica óptica del ala de la casa, separada de la casa del mundo que ya desapareció.
            var memory = Group("Ventana al refugio", stage);
            memory.position = room.position + Vector3.up * 65f;
            Kit("CasaPip_Ala", memory, new Vector3(0, 0, 1.85f));
            var wood = Mat("MaderaCalida", new Color(.55f,.36f,.22f));
            Part(PrimitiveType.Cube, "Suelo del refugio", memory, new Vector3(0,-.07f,0), new Vector3(7,.13f,6), wood);
            var lamp = Group("Farol del refugio", memory);
            lamp.localPosition = new Vector3(-.95f, .10f, -.03f);
            Kit("Farol", lamp, Vector3.zero);
            var lighting = lamp.gameObject.AddComponent<Light>();
            lighting.type = LightType.Point;
            lighting.color = new Color(1,.70f,.36f);
            lighting.range = 4.5f;
            lighting.intensity = 1.5f;
            var sign = Group("Señal de refugio oriental", memory);
            sign.localPosition = new Vector3(.91f,.75f,.26f);
            var copper = Mat("Cobre de la copia del molino", new Color(.64f,.43f,.18f));
            Part(PrimitiveType.Cube,"Tablilla del refugio",sign,Vector3.zero,new Vector3(.54f,.36f,.04f),wood);
            Part(PrimitiveType.Cube,"Camino al este",sign,new Vector3(0,0,-.027f),new Vector3(.31f,.033f,.012f),copper);
            foreach (float angle in new[] { -37f,37f })
                Part(PrimitiveType.Cube,"Punta de la señal",sign,new Vector3(.111f,angle/1130f,-.028f),
                     new Vector3(.145f,.034f,.012f),copper,Quaternion.Euler(0,0,-angle));
            var pip = MemoryActor(memory, "Pip en la ventana", "Pip", new Vector3(.63f,0,-.40f), 267, runner);
            var elio = MemoryActor(memory, "Elio en la ventana", "Elio", new Vector3(-.55f,0,-.24f), 117, runner);
            memory.gameObject.SetActive(false);
            var plate = room.Find("Copia de la placa");
            var s = new CutsceneScript { VillageSky = false };
            var hub = WheelCenter + Vector3.up * MillWheelLocal.y;
            var water = s.Shot(0, "El agua cae sobre las paletas", CutsceneFrame.World,
                               hub + new Vector3(-4,2.25f,-6.5f), hub + Vector3.up * .6f, 41);
            CutsceneScript.Slide(water,3.4f, hub + new Vector3(-2,.8f,-5.3f), hub, 43);
            s.Sound(.2f, SoundKeys.BellAnswer, room);
            s.Line(.2f, null, "Voz de la molinera", "Circuito del este: activo.", 1.7f);
            s.Line(1.95f, null, "Mora, desde el patio", "¡El agua llega a la rueda!", 1.6f);
            s.Piece(3.6f, "La casa reaparece un instante", memory, CutscenePieceAction.Show);
            s.Shot(3.6f, "El ala de la casa y el farol del refugio", CutsceneFrame.World,
                   memory.TransformPoint(new Vector3(.2f,1.1f,-3.3f)), memory.TransformPoint(new Vector3(0,.58f,.10f)), 43);
            s.Move(4.1f, "Pip se acerca al farol de Elio", pip, .45f, .20f, pip.position, memory.TransformPoint(new Vector3(.03f,0,-.36f)));
            s.Animate(5.9f, "Elio le señala la luz", elio, "Senalar|Hablar");
            s.Line(6.05f, elio, "Elio", "Pip, quédate junto a la luz. Alguien vendrá.", 3f);
            s.Piece(9.3f, "Se cierra la ventana", memory, CutscenePieceAction.Hide);
            s.Shot(9.3f, "El original sigue colocado y la copia queda al alcance", CutsceneFrame.World,
                   room.TransformPoint(new Vector3(.22f,.72f,9.65f)), plate.position + Vector3.up * .11f, 44);
            s.Sound(9.5f, SoundKeys.DialHouse, plate, .70f);
            s.Line(9.75f, null, "Tú", "Están vivos. Llevaré la copia a Mora.", 2.55f);
            s.Return(12.45f, 1f);
            AddCutscene(stage, "Agua, casa y placa", "valdara.corto.ventana_refugio", s, runner, player,
                        "molino_restaurado", new[] { "valdara.molino.copia_placa", "lira_espera" }, plate, 7.8f, .08f);
        }

        static void BuildMillMapShot(Transform stage, Transform mill, DialogueRunner runner, Transform player)
        {
            var mora = mill.Find("Patio/Mora (patio)/Mora");
            var map = Group("Mapa abierto de Mora", stage);
            map.SetPositionAndRotation(mora.TransformPoint(new Vector3(.25f,.53f,.35f)), mora.rotation * Quaternion.Euler(68,0,0));
            Part(PrimitiveType.Quad, "Mapa dibujado del este", map, Vector3.zero,
                 new Vector3(.52f,.34f,1), TestimonyPage("PliegoTestigoMapa"));
            var mark = new Vector3(.089f,.018f,-.014f);
            var copy = Group("Calco de la placa", map);
            copy.localPosition = mark + Vector3.right * .12f;
            var brass = Mat("Cobre de la copia del molino", new Color(.64f,.43f,.18f));
            Part(PrimitiveType.Cube,"Borde del calco",copy,Vector3.zero,new Vector3(.085f,.058f,.006f),brass);
            var ink = Mat("Grabado de la placa del este", new Color(.20f,.12f,.06f));
            foreach (float tilt in new[] { -38f,38f })
                Part(PrimitiveType.Cube,"Surco de la marca",copy,new Vector3(tilt/4400f,.002f,-.004f),
                     new Vector3(.005f,.034f,.003f),ink,Quaternion.Euler(0,0,tilt));
            map.gameObject.SetActive(false);
            var s = new CutsceneScript { VillageSky = false };
            var loc = mora.position;
            s.Piece(0f, "Mora despliega el pliego", map, CutscenePieceAction.Show);
            s.Shot(0f, "Mora orienta su placa hacia el puente del árbol", CutsceneFrame.World,
                   loc + new Vector3(1.4f,1f,-1.15f), loc + Vector3.up * .62f, 40);
            s.Sound(.4f, SoundKeys.NotebookPage, mora, .75f);
            s.Shot(1.05f, "El calco cae sobre la marca del mapa", CutsceneFrame.World,
                   map.TransformPoint(new Vector3(.012f,.015f,-.54f)), map.TransformPoint(mark), 40);
            s.Move(1.35f, "El borde queda sobre el trazo del este", copy, .11f, .09f,
                   copy.position, map.TransformPoint(mark)).faceMovement = false;
            s.Animate(3.75f, "Mora indica la biblioteca", mora, "Senalar");
            s.Line(1.65f, mora, "Mora", "La marca coincide. Lira tiene el otro registro.", 2.7f);
            var stairs = stage.parent.Find("Aldea/Biblioteca de Lira/Umbral de entrada");
            s.Piece(4.5f, "Mora recoge el mapa", map, CutscenePieceAction.Hide);
            s.Shot(4.5f, "El otro extremo del puente lleva a la biblioteca", CutsceneFrame.World,
                   stairs.TransformPoint(new Vector3(1.55f,2.2f,-7f)), stairs.TransformPoint(new Vector3(0,.48f,0)), 44);
            s.Return(7.7f, 1f);
            AddCutscene(stage, "De la placa al árbol", "valdara.corto.salida_molino", s, runner, player,
                        "lira_espera", new[] { "lira_placa", "biblioteca_cotejada" }, mora, 3.8f, .18f);
        }
    }
}
