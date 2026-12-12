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
            BuildMillCortos(stage, mill, runner, cat.transform);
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

        // Los tres cortos del molino (R2): se rehacen juntos con «El Bosque/Cortos/Montar los cortos del molino».
        const string FigureName = "Figura en la abertura";
        const string KnockSoundName = "Golpe en la viga alta (sonido)";
        const string DustName = "Polvo de la viga";
        const string WallGlowName = "Resplandor del farol sobre el muro";
        const string RefugeName = "Ventana al refugio";
        const string MoraMapName = "Mapa abierto de Mora";
        const string FigureCortoName = "Una figura al cerrar el diario";
        const string WindowCortoName = "Agua, casa y placa";
        const string MapCortoName = "De la placa al árbol";

        static void BuildMillCortos(Transform stage, Transform mill, DialogueRunner runner, Transform player)
        {
            foreach (string old in new[] { FigureName, KnockSoundName, DustName, WallGlowName, "Dintel de donde viene el golpe", RefugeName,
                         MoraMapName, FallSoundName, FigureCortoName, WindowCortoName, MapCortoName })
                Remove(stage, old);
            BuildMillApparition(stage, mill, runner, player);
            BuildMillRecollection(stage, mill.Find("Cuarto de mantenimiento"), runner, player);
            BuildMillMapShot(stage, mill, runner, player);
        }

        [UnityEditor.MenuItem("El Bosque/Cortos/Montar los cortos del molino (R2)")]
        public static void ApplyCortosDelMolino()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode)
                throw new System.InvalidOperationException("Abre Valdara en edición para montar los cortos del molino.");
            var world = scene.GetRootGameObjects().Single(r => r.name == "Mundo").transform;
            var mill = world.Find("Molino");
            ConvertirAguaEnTramos(mill, world.Find("Acueducto del molino"));
            BuildMillCortos(world.Find("El molino recuerda"), mill, Object.FindAnyObjectByType<DialogueRunner>(),
                            Object.FindAnyObjectByType<CatMotor>().transform);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
        }

        /// <summary>
        /// C03.03. El golpe se oye mientras se ve la viga; después, ya en el cuarto, una silueta infantil cruza el muro que
        /// alumbra el farol y se pierde por la puerta abierta. Sin cara ni voz, y una sola vez.
        /// </summary>
        static void BuildMillApparition(Transform stage, Transform mill, DialogueRunner runner, Transform player)
        {
            Vector3 At(float x, float y, float z) => mill.TransformPoint(new Vector3(x, y, z));
            // El vano del cuarto va de x −2,7 a −1,3 en z 7,6 (coordenadas del molino): la figura lo cruza y el muro la tapa.
            var path = new[] { At(1.55f, .05f, 8.45f), At(-1.15f, .05f, 8.3f), At(-2f, .05f, 7.95f), At(-2f, .05f, 7.05f), At(-1.2f, .05f, 6.5f) };
            var echo = MemoryActor(stage, FigureName, "Pip", Vector3.zero, 0, runner);
            echo.SetPositionAndRotation(path[0], Quaternion.LookRotation(path[1] - path[0]));
            var shade = UnlitMat("Contraluz de la figura infantil", new Color(.075f, .085f, .12f));
            foreach (var skin in echo.GetComponentsInChildren<Renderer>(true))
                skin.sharedMaterials = skin.sharedMaterials.Select(_ => shade).ToArray();
            echo.gameObject.SetActive(false);

            var dust = Group(DustName, stage);
            var grain = UnlitMat("Polvo de madera vieja", new Color(.5f, .41f, .3f));
            // Un puñado que se suelta justo donde ha sonado, cada mota a su aire: no una fila de puntos.
            float Scatter(int i, float step) => i * step - Mathf.Floor(i * step);
            var motes = new Transform[18];
            for (int i = 0; i < motes.Length; i++)
            {
                var mote = Part(PrimitiveType.Sphere, "Mota", dust, Vector3.zero, Vector3.one * (.011f + .014f * Scatter(i, .73f)), grain);
                mote.transform.position = At(-.38f + .8f * Scatter(i, .618f), 2.47f + .09f * Scatter(i, .37f), 6.72f - .09f * Scatter(i, .29f));
                motes[i] = mote.transform;
            }
            dust.gameObject.SetActive(false);
            // El muro por el que cruza se alumbra mientras se mira: la silueta se recorta contra él.
            var glow = Group(WallGlowName, stage).gameObject.AddComponent<Light>();
            glow.transform.position = At(-.55f, 1.35f, 8.85f);
            glow.type = LightType.Point;
            glow.color = new Color(1f, .76f, .48f);
            glow.range = 3.4f;
            glow.intensity = 2.4f;
            glow.shadows = LightShadows.None;
            glow.gameObject.SetActive(false);
            var knock = Group(KnockSoundName, stage);
            knock.position = At(0f, 2.67f, 6.9f);

            var s = new CutsceneScript { VillageSky = false };
            var beam = s.Shot(0f, "Un golpe en la viga alta", CutsceneFrame.World, At(.75f, 1.25f, 4.25f), At(-.45f, 2.45f, 6.9f), 44f);
            CutsceneScript.Slide(beam, 1.45f, At(.55f, 1.4f, 4.65f), At(-.45f, 2.47f, 6.9f), 41f);
            beam.stillWhenReduced = true;
            s.Sound(.35f, SoundKeys.MillBeamKnock, knock);
            s.Piece(.38f, "Cae polvo de la viga", dust.transform, CutscenePieceAction.Show);
            for (int i = 0; i < motes.Length; i++)
                s.Move(.38f + .35f * Scatter(i, .77f), "Una mota cae", motes[i], .15f, 1.3f, motes[i].position,
                       motes[i].position + Vector3.down * (.4f + .55f * Scatter(i, .53f))).faceMovement = false;
            s.Piece(1.45f, "El polvo se posa", dust.transform, CutscenePieceAction.Hide);

            // Por delante del farol del escritorio (que taparía el plano) y a la altura de un gato sentado.
            s.Shot(1.45f, "El muro del fondo, desde la mesa del diario", CutsceneFrame.World, At(-2.6f, 1.15f, 11.7f), At(-1.15f, .5f, 7.7f), 40f);
            s.Turn(1.5f, "El gato se vuelve hacia el ruido", player, echo, .5f);
            s.Piece(1.45f, "El farol alumbra el muro", glow.transform, CutscenePieceAction.Show);
            s.Piece(1.6f, "Algo cruza la luz", echo, CutscenePieceAction.Show);
            s.Move(1.65f, "La figura va hacia la puerta", echo, 1.2f, 1.45f, path);
            float gone = 1.65f + CutsceneScript.Seconds(1.2f, 1.45f, path);
            s.Sound(gone - .8f, SoundKeys.StepWood, echo, .5f);
            s.Piece(gone + .02f, "Queda el vano vacío", echo, CutscenePieceAction.Hide);
            s.Return(gone + .7f, .9f);
            s.Piece(gone + 1.2f, "El muro vuelve a su penumbra", glow.transform, CutscenePieceAction.Hide);
            AddCutscene(stage, FigureCortoName, "valdara.corto.figura_molino", s, runner, player, "valdara.molino.golpe",
                        new[] { "molino_restaurado" }, mill.Find("Cuarto de mantenimiento/Mesa"), 6, .12f);
        }

        /// <summary>
        /// C03.04. El agua baja de la toma a las palas y, en una ventana de memoria (no una premonición), Elio acerca el farol a
        /// Pip junto a la señal del sector este: la casa con puerta del diagrama del diario.
        /// </summary>
        static void BuildMillRecollection(Transform stage, Transform room, DialogueRunner runner, Transform player)
        {
            // Réplica óptica del ala de la casa, separada de la casa del mundo que ya desapareció.
            var memory = Group(RefugeName, stage);
            memory.position = room.position + Vector3.up * 65f;
            Vector3 M(float x, float y, float z) => memory.TransformPoint(new Vector3(x, y, z));
            Kit("CasaPip_Ala", memory, new Vector3(0, 0, 1.85f));
            var wood = Mat("MaderaCalida", new Color(.55f, .36f, .22f));
            Part(PrimitiveType.Cube, "Suelo del refugio", memory, new Vector3(0, -.07f, 0), new Vector3(7, .13f, 6), wood);
            DibujarSenalDelEste(memory, new Vector3(.91f, .75f, .26f), wood);
            var pip = MemoryActor(memory, "Pip en la ventana", "Pip", new Vector3(.52f, 0, -.40f), 268, runner);
            var elio = MemoryActor(memory, "Elio en la ventana", "Elio", new Vector3(-1.3f, 0, -.32f), 92, runner);
            // Un farol de mano que va con Elio: lo lleva delante, a la altura de la cara de Pip.
            var lamp = Group("Farol del refugio", elio);
            lamp.localPosition = new Vector3(.04f, .52f, .37f);
            var iron = Mat("Hierro del farol de Elio", new Color(.2f, .15f, .11f));
            Part(PrimitiveType.Cylinder, "Tapa", lamp, new Vector3(0, .11f, 0), new Vector3(.2f, .02f, .2f), iron);
            Part(PrimitiveType.Cylinder, "Base", lamp, new Vector3(0, -.11f, 0), new Vector3(.18f, .022f, .18f), iron);
            Part(PrimitiveType.Sphere, "Llama tras el cristal", lamp, Vector3.zero, new Vector3(.12f, .17f, .12f),
                 Mat("Llama del farol de Elio", new Color(1f, .74f, .36f), true));
            foreach (float x in new[] { -.075f, .075f })
            {
                foreach (float z in new[] { -.075f, .075f })
                    Part(PrimitiveType.Cube, "Varilla", lamp, new Vector3(x, 0, z), new Vector3(.015f, .21f, .015f), iron);
                Part(PrimitiveType.Cube, "Asa", lamp, new Vector3(x * .7f, .165f, 0), new Vector3(.016f, .09f, .016f), iron);
            }
            Part(PrimitiveType.Cube, "Asa", lamp, new Vector3(0, .21f, 0), new Vector3(.122f, .018f, .018f), iron);
            var lighting = lamp.gameObject.AddComponent<Light>();
            lighting.type = LightType.Point;
            lighting.color = new Color(1, .70f, .36f);
            lighting.range = 4.5f;
            lighting.intensity = 2.1f;
            memory.gameObject.SetActive(false);

            var plate = room.Find("Copia de la placa");
            var s = new CutsceneScript { VillageSky = false };
            float t = AddWaterRun(s, stage, stage.parent.Find("Acueducto del molino"));
            s.Line(.2f, null, "Voz de la molinera", "Esta rueda llevaba agua al sector del este.", 2.8f);
            s.Line(3.15f, null, "Mora, desde el patio", "Desde aquí todavía veo por dónde pasaba el canal.", 3.1f);

            s.Piece(t, "La casa reaparece un instante", memory, CutscenePieceAction.Show);
            var home = s.Shot(t, "El refugio: Elio llega a Pip con la luz", CutsceneFrame.World, M(.05f, 1.05f, -3.25f), M(.0f, .6f, .05f), 42f);
            CutsceneScript.Slide(home, 3.2f, M(.1f, .95f, -2.75f), M(.08f, .6f, .05f), 41f);
            home.stillWhenReduced = true;
            s.Move(t + .1f, "Elio acerca el farol a Pip", elio, .85f, .35f, elio.position, M(-.05f, 0, -.37f));
            s.Turn(t + .7f, "Pip mira la luz", pip, elio, .6f);
            s.Animate(t + 2.3f, "Elio habla junto a la luz", elio, "Hablar");
            s.Line(t + 2.3f, elio, "Elio", "Pip, quédate junto a la luz.", 2.5f);
            s.Shot(t + 3.4f, "La señal del sector este, la misma del diagrama", CutsceneFrame.World, M(.84f, .8f, -.9f), M(.91f, .74f, .26f), 34f);
            s.Piece(t + 4.9f, "Se cierra la ventana", memory, CutscenePieceAction.Hide);

            s.Shot(t + 4.9f, "La copia queda al alcance", CutsceneFrame.World,
                   room.TransformPoint(new Vector3(.9f, 1.45f, 8.6f)), room.TransformPoint(new Vector3(-.75f, .3f, 11f)), 46f);
            s.Sound(t + 5.05f, SoundKeys.DialHouse, plate, .70f);
            // La línea del gato, entera y en dos rótulos para que no se amontone en tres renglones.
            s.Line(t + 5.15f, null, "Tú", "Oí a [Elio]. Le decía a [Pip] que se quedara junto a la luz.", 2.9f);
            s.Line(t + 8.1f, null, "Tú", "Vi la marca del este. Le enseñaré la copia a Mora. Quizá sepa dónde están.", 3.45f);
            s.Return(t + 11.6f, .9f);
            AddCutscene(stage, WindowCortoName, "valdara.corto.ventana_refugio", s, runner, player, "molino_restaurado",
                        new[] { "valdara.molino.copia_placa", "lira_espera" }, plate, 7.8f, .08f);
        }

        /// <summary>Una tablilla en el marco con la casa de puerta del diario («La marca del este»), trazo a trazo.</summary>
        static void DibujarSenalDelEste(Transform memory, Vector3 at, Material wood)
        {
            var sign = Group("Señal de refugio oriental", memory);
            sign.localPosition = at;
            var paper = Mat("Papel de la señal del este", new Color(.92f, .83f, .62f));
            var ink = Mat("Tinta de la señal del este", new Color(.15f, .22f, .17f));
            Part(PrimitiveType.Cube, "Marco de la tablilla", sign, new Vector3(0, 0, .012f), new Vector3(.56f, .45f, .03f), wood);
            Part(PrimitiveType.Cube, "Papel", sign, new Vector3(0, 0, -.008f), new Vector3(.49f, .38f, .016f), paper);
            void Stroke(float x0, float y0, float x1, float y1)
            {
                Vector2 d = new Vector2(x1 - x0, y1 - y0);
                Part(PrimitiveType.Cube, "Trazo", sign, new Vector3((x0 + x1) / 2f, (y0 + y1) / 2f, -.022f),
                     new Vector3(d.magnitude + .016f, .024f, .01f), ink, Quaternion.Euler(0, 0, Mathf.Atan2(d.y, d.x) * Mathf.Rad2Deg));
            }
            Stroke(-.17f, .025f, 0f, .15f); Stroke(0f, .15f, .17f, .025f);
            Stroke(-.125f, .03f, -.125f, -.13f); Stroke(.125f, .03f, .125f, -.13f); Stroke(-.125f, -.13f, .125f, -.13f);
            Stroke(-.036f, -.13f, -.036f, -.035f); Stroke(.036f, -.13f, .036f, -.035f); Stroke(-.036f, -.035f, .036f, -.035f);
        }

        /// <summary>
        /// C03.05. Mora superpone la copia a su croquis y traza sobre él el camino hasta el paso del farol del este: la prueba se
        /// ve dibujarse. Después señala hacia la biblioteca.
        /// </summary>
        static void BuildMillMapShot(Transform stage, Transform mill, DialogueRunner runner, Transform player)
        {
            var mora = mill.Find("Patio/Mora (patio)/Mora");
            var map = Group(MoraMapName, stage);
            map.SetPositionAndRotation(mora.TransformPoint(new Vector3(.25f, .53f, .35f)), mora.rotation * Quaternion.Euler(68, 0, 0));
            Part(PrimitiveType.Quad, "Mapa dibujado del este", map, Vector3.zero, new Vector3(.52f, .34f, 1), TestimonyPage("PliegoTestigoMapa"));
            // Píxeles del croquis (1100 × 680) a metros sobre el pliego.
            Vector3 OnMap(float px, float py, float z = -.003f) => new Vector3((px / 1100f - .5f) * .52f, (.5f - py / 680f) * .34f, z);

            var strokes = Group("Trazo de Mora", map);
            var red = UnlitMat("Tinta roja de Mora", new Color(.62f, .11f, .07f));
            var dabs = new System.Collections.Generic.List<Transform>();
            void Dab(Vector2 from, Vector2 to)
            {
                Vector3 a = OnMap(from.x, from.y), b = OnMap(to.x, to.y), d = b - a;
                var dab = Part(PrimitiveType.Cube, "Pincelada", strokes, (a + b) / 2f, new Vector3(d.magnitude + .004f, .0075f, .002f), red,
                               Quaternion.Euler(0, 0, Mathf.Atan2(d.y, d.x) * Mathf.Rad2Deg));
                dab.SetActive(false);
                dabs.Add(dab.transform);
            }
            // Del molino, por el camino del reparto, hasta el paso del farol; y un cerco alrededor.
            Vector2[] road = { new Vector2(268, 337), new Vector2(318, 347), new Vector2(410, 327), new Vector2(495, 339), new Vector2(507, 344) };
            for (int i = 1; i < road.Length; i++)
            {
                int n = Mathf.Max(1, Mathf.RoundToInt(Vector2.Distance(road[i - 1], road[i]) / 17f));
                for (int k = 0; k < n; k++) Dab(Vector2.Lerp(road[i - 1], road[i], (float)k / n), Vector2.Lerp(road[i - 1], road[i], (k + 1f) / n));
            }
            int roadDabs = dabs.Count;
            Vector2 Ring(float a) => new Vector2(550 + 62 * Mathf.Cos(a), 365 + 62 * Mathf.Sin(a));
            for (int i = 0; i < 20; i++) Dab(Ring(Mathf.PI + i * Mathf.PI / 10f), Ring(Mathf.PI + (i + 1) * Mathf.PI / 10f));

            var mark = OnMap(668, 258, -.008f);
            var copy = Group("Calco de la placa", map);
            copy.localPosition = mark + Vector3.right * .13f;
            var brass = Mat("Cobre de la copia del molino", new Color(.64f, .43f, .18f));
            Part(PrimitiveType.Cube, "Borde del calco", copy, Vector3.zero, new Vector3(.085f, .062f, .006f), brass);
            var ink = Mat("Grabado de la placa del este", new Color(.20f, .12f, .06f));
            foreach (float tilt in new[] { -38f, 38f })
                Part(PrimitiveType.Cube, "Surco de la marca", copy, new Vector3(tilt / 4400f, .002f, -.004f),
                     new Vector3(.006f, .036f, .003f), ink, Quaternion.Euler(0, 0, tilt));
            map.gameObject.SetActive(false);

            var stairs = stage.parent.Find("Aldea/Biblioteca de Lira/Umbral de entrada");
            var s = new CutsceneScript { VillageSky = false };
            s.Piece(0f, "Mora despliega el pliego", map, CutscenePieceAction.Show);
            var open = s.Shot(0f, "Mora recibe la copia; al fondo, la rueda", CutsceneFrame.World,
                              mill.TransformPoint(new Vector3(10.5f, 2.4f, -6.5f)), mill.TransformPoint(new Vector3(1f, 1.2f, 3.5f)), 46f);
            CutsceneScript.Slide(open, 1.7f, mill.TransformPoint(new Vector3(9.9f, 2.25f, -6f)), mill.TransformPoint(new Vector3(.9f, 1.15f, 3.4f)), 44f);
            open.stillWhenReduced = true;
            s.Sound(.35f, SoundKeys.NotebookPage, mora, .75f);

            var over = s.Shot(1.7f, "El croquis visto de frente", CutsceneFrame.World,
                              map.TransformPoint(new Vector3(0, .004f, -.6f)), map.TransformPoint(Vector3.zero), 38f);
            CutsceneScript.Slide(over, 4f, map.TransformPoint(new Vector3(-.008f, 0, -.37f)), map.TransformPoint(new Vector3(-.008f, 0, 0)), 36f);
            over.stillWhenReduced = true;
            s.Move(1.95f, "El calco se superpone al mapa", copy, .15f, .09f, copy.position, map.TransformPoint(mark)).faceMovement = false;
            s.Sound(3.15f, SoundKeys.NotebookPage, mora, .45f);
            for (int i = 0; i < dabs.Count; i++)
            {
                float at = i < roadDabs ? 3.15f + .95f * i / roadDabs : 4.2f + .85f * (i - roadDabs) / (dabs.Count - roadDabs);
                s.Piece(at, "El trazo avanza", dabs[i], CutscenePieceAction.Show);
            }

            s.Piece(5.85f, "Mora baja el pliego", map, CutscenePieceAction.Hide);
            // Por encima del hombro del gato: desde el otro lado Mora quedaría de espaldas al hablarle.
            s.Shot(5.85f, "Mora responde", CutsceneFrame.Pair, new Vector3(.8f, 1.02f, 1.8f), new Vector3(0, .6f, .15f), 40f, mora, player)
             .nearSide = true;
            s.Turn(5.9f, "Mora mira hacia la biblioteca", mora, stairs, .45f);
            s.Animate(6.35f, "Mora señala el árbol de Lira", mora, "Senalar");
            s.Turn(7.65f, "Mora vuelve a mirar al gato", mora, player, .45f);
            s.Line(8.1f, mora, "Mora", "No me has pedido que crea una historia. Me has mostrado cómo comprobarla.", 4.6f);
            s.Shot(12.75f, "El otro extremo del puente lleva a la biblioteca", CutsceneFrame.World,
                   stairs.TransformPoint(new Vector3(1.55f, 2.2f, -7f)), stairs.TransformPoint(new Vector3(0, .48f, 0)), 44f);
            s.Return(14.9f, 1f);
            AddCutscene(stage, MapCortoName, "valdara.corto.salida_molino", s, runner, player,
                        "lira_espera", new[] { "lira_placa", "biblioteca_cotejada" }, mora, 3.8f, .18f);
        }
    }
}
