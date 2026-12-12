using System;
using System.Linq;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    /// <summary>
    /// Pueblo vivo, interacción 1: Lira leyendo en su mesa. Menú incremental e idempotente («El Bosque/Valdara/Pueblo vivo/Lira»):
    /// quita lo suyo y lo vuelve a crear sobre la escena abierta, y la guarda en el mismo turno.
    /// Pone en la Sala de lectura una Lira lectora (visible hasta lira_espera, con Talker propio), su mesa de fichas y su
    /// escabel, modelados en Blender (Art/Valdara/pueblo-vivo/lira) y el gesto de gato «dar un manotazo a la ficha»
    /// (Scripts/Interaction/PuebloVivoLiraLectura.cs). Mientras la lectora exista, la vecina Lira del descanso exterior no se ve.
    /// No toca el Puesto de Lira ni nada de C04.01.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string PvLiraGrupo = "Pueblo vivo - Lira lectora";
        const string PvLiraModelos = Root + "/Art/Models/PuebloVivoLira";
        const string PvLiraFbx = Root + "/Art/Models/PuebloVivoLira.fbx";

        // Mesa en coordenadas de la Sala de lectura: entre el armario y la mesa de cotejo, fuera del Puesto de Lira (−1,78; 0,42),
        // con el frente hacia la puerta. Lira, detrás, la mira de frente.
        static readonly Vector3 PvLiraMesa = new Vector3(-2.55f, .012f, -.30f);
        const float PvLiraGiro = -20f;

        // Las medidas de modelar.py (x, altura, fondo): Unity recibe (x, z, y) de Blender.
        static readonly Vector3 PvFichaEnLaMesa = new Vector3(-.24f, .668f, -.22f); // delante a la izquierda: el gato no la tapa
        static readonly Vector3 PvFichaEnElPlatillo = new Vector3(.385f, .681f, -.165f);
        // El escabel de Lira, detrás del tablero (modelar.py: ESCABEL). Sin él solo asoman las antenas: sus hombros quedan a 0,31 m.
        const float PvEscabel = .34f;
        static readonly Vector3 PvSitioDeLira = new Vector3(.22f, PvEscabel, .42f);

        [MenuItem("El Bosque/Valdara/Pueblo vivo/Lira")]
        public static void ApplyPuebloVivoLira()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var world = scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform;
            BuildPuebloVivoLira(world);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
        }

        // ---------- Diálogos (Lira_Ambiente.asset): sin jerga, precisa, cautelosa y se corrige ----------

        static DialogueAsset PvLiraDialogo() => Dialogue("Lira_Ambiente",
            // Primera conversación con la Lira lectora (la que sigue en su mesa hasta C04.01).
            Node("charla_antes", lines: new[]
            {
                Line("", "Pasa, pasa. Solo te pido una cosa: no cierres ningún libro con la cola, que luego pierdo la página."),
                Line("", "Si buscas algo, pregunta. No: primero mira. Luego pregunta. Se aprende más así."),
            }),
            // Después del pliegue (pip_desplazado): distraída, sin explicar nada.
            Node("charla_despues", lines: new[]
            {
                Line("", "Ah, eres tú. Perdona: hoy no consigo concentrarme."),
                Line("", "Si ves algo fuera de su sitio, dímelo. No estoy segura de haberlo movido yo."),
            }),
            // El manotazo a la ficha. Antes del pliegue, una costumbre: corrige y habla de alguien del pueblo.
            Node("antes", lines: new[]
            {
                Line("", "¡Mi ficha! Es la de Elio: pidió el libro de injertos en primavera y lo devolvió en verano… no, en otoño."),
                Line("", "Lo apunto todo. Así sé quién guarda qué, aunque tarde en devolverlo."),
                Line("", "Gracias por traérmela. Bueno, por tirarla. Es casi lo mismo."),
            }),
            Node("antes_otra", lines: new[]
            {
                Line("", "Elio, otra vez: libro de injertos, devuelto tarde. Ya te lo he contado… ¿no? Perdona, me repito."),
            }),
            // Después del pliegue, la misma costumbre pero con duda: la mira de más y la deja aparte.
            Node("despues", lines: new[]
            {
                Line("", "Esta ficha la escribí yo… ¿verdad? La letra es mía. Creo."),
                Line("", "La dejo aparte. Mañana la miro con más calma."),
            }),
            Node("despues_otra", lines: new[]
            {
                Line("", "La misma ficha otra vez. Aparte, de nuevo. No te lo tomes a mal."),
            }));

        // ---------- Material del FBX (mismo rebote cálido que el resto de la sala) ----------

        static Material PvLiraMaterial()
        {
            string path = PvLiraModelos + "/PuebloVivoLira.mat";
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(PvLiraModelos + "/PuebloVivoLira.png");
            if (!texture) throw new InvalidOperationException("Falta " + PvLiraModelos + "/PuebloVivoLira.png (Art/Valdara/pueblo-vivo/lira/modelar.py).");
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!mat)
            {
                mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.SetTexture("_BaseMap", texture);
            mat.SetColor("_BaseColor", Color.white);
            mat.SetFloat("_Smoothness", .15f);
            mat.SetFloat("_Metallic", 0f);
            mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
            mat.EnableKeyword("_EMISSION");
            mat.SetTexture("_EmissionMap", texture);
            // El interior queda bajo el terreno: el rebote conserva la veta, como en la mesa de cotejo.
            mat.SetColor("_EmissionColor", new Color(.60f, .52f, .44f));
            EditorUtility.SetDirty(mat);
            AssetDatabase.SaveAssetIfDirty(mat);
            return mat;
        }

        static Transform PvLiraPieza(string mesh, string label, Transform parent, Material material)
        {
            var fbx = AssetDatabase.LoadAssetAtPath<GameObject>(PvLiraFbx);
            if (!fbx) throw new InvalidOperationException("Falta " + PvLiraFbx);
            var source = fbx.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(m => m.name == mesh);
            if (!source) throw new InvalidOperationException("El FBX no tiene la malla " + mesh);
            var piece = Group(label, parent);
            piece.gameObject.AddComponent<MeshFilter>().sharedMesh = source.sharedMesh;
            var renderer = piece.gameObject.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = Enumerable.Repeat(material, source.sharedMesh.subMeshCount).ToArray();
            return piece;
        }

        // C01.04 la pone dentro, entre sus libros: mientras exista la lectora, la vecina del descanso exterior no se ve. Su gate de
        // siempre sigue mandando sobre el objeto (dos gates sobre el mismo se pelearían); este, en el propio objeto, solo apaga su
        // figura hasta lira_espera. Si se reconstruye ClaridadMundo, hay que volver a lanzar este menú.
        static void PvLiraOcultarDelDescanso(Transform world)
        {
            var outside = world.Find(GrupoClaridad + "/Lira en su casa");
            var visual = outside ? outside.Find("Visual") : null;
            if (!visual) throw new InvalidOperationException("Falta la vecina Lira del descanso (ClaridadMundo).");
            var gate = outside.GetComponent<FlagGate>();
            if (!gate) gate = outside.gameObject.AddComponent<FlagGate>();
            SetRef(gate, "target", visual.gameObject);
            SetString(gate, "shownFrom", "lira_espera");
        }

        static void BuildPuebloVivoLira(Transform world)
        {
            var room = world.Find("Aldea/Biblioteca de Lira/Sala de lectura");
            if (!room) throw new InvalidOperationException("Falta la Sala de lectura de la biblioteca.");
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            if (!runner) throw new InvalidOperationException("Falta el DialogueRunner de la escena.");
            var material = PvLiraMaterial();
            var dialogue = PvLiraDialogo();

            Remove(room, "Fase: Lira lectora");
            Remove(room, PvLiraGrupo);
            var set = Group(PvLiraGrupo, room);

            // ---- La mesa baja de fichas ----
            var table = PvLiraPieza("MesaFichas", "Mesa de fichas de Lira", set, material);
            table.SetLocalPositionAndRotation(PvLiraMesa, Quaternion.Euler(0f, PvLiraGiro, 0f));
            Blocker("Mesa", table, new Vector3(0f, .3325f, 0f), new Vector3(1.0f, .665f, .6f));

            // La ficha corregida (malla aparte: la mueve el gesto) y los sitios a los que va.
            var card = PvLiraPieza("FichaMovil", "Ficha corregida", set, material);
            Transform Spot(string name, Vector3 local, float yaw)
            {
                var spot = Group(name, table);
                spot.SetLocalPositionAndRotation(local, Quaternion.Euler(0f, yaw, 0f));
                return spot;
            }
            var rest = Spot("Ficha sobre la mesa", PvFichaEnLaMesa, 8f);
            var apart = Spot("Ficha aparte, en el platillo", PvFichaEnElPlatillo, -24f);
            var point = Spot("Punto de la ficha", new Vector3(-.24f, .70f, -.27f), 0f);
            card.SetPositionAndRotation(rest.position, rest.rotation);

            // ---- Lira lectora, subida a su escabel detrás de la mesa, mirando hacia la entrada ----
            var stool = PvLiraPieza("Escabel", "Escabel de Lira", set, material);
            stool.SetPositionAndRotation(table.TransformPoint(new Vector3(PvSitioDeLira.x, 0f, PvSitioDeLira.z + .01f)), table.rotation);
            Blocker("Escabel", stool, new Vector3(0f, PvEscabel * .5f, 0f), new Vector3(.38f, PvEscabel, .28f));
            var actor = Group("Lira lectora", set);
            actor.SetPositionAndRotation(table.TransformPoint(PvSitioDeLira), Quaternion.Euler(0f, table.eulerAngles.y + 180f, 0f));
            var body = actor.gameObject.AddComponent<CapsuleCollider>();
            body.center = Vector3.up * .46f;
            body.height = .92f;
            body.radius = .20f;
            NpcModel(actor, "Lira");
            AplicarPelajeDeSala(actor);
            var talk = actor.gameObject.AddComponent<Talker>();
            var talkPoint = Group("Punto de interacción", actor);
            // Por encima del tablero, para que la mesa no le tape la línea de visión desde delante.
            talkPoint.localPosition = Vector3.up * .55f;
            SetRef(talk, "point", talkPoint);
            SetRef(talk, "runner", runner);
            SetString(talk, "displayName", "Lira");
            SetRef(talk, "dialogue", dialogue);
            SetString(talk, "reminder", "¿Otra vez por aquí? Bien. Los libros no se quejan de las visitas.");
            SetString(talk, "branchFlag", "pip_desplazado");
            SetString(talk, "branchNode", "charla_despues");
            Set(talk, "branchWhenReached", p => p.boolValue = true);
            var animation = AnimateNpc(actor, "Lira", runner);
            // Una charla de paso se queda en la cámara del juego: se ve el gesto con el gato delante, y el encuadre cercano
            // acababa dentro de una columna de la sala.
            Set(actor.gameObject.AddComponent<DialogueStage>(), "settings.staged", p => p.boolValue = false);

            // Al acabar de charlar vuelve a mirar al frente (el Talker la gira hacia el gato).
            Set(animation, "returnToStartYaw", p => p.boolValue = true);

            // Donde sostiene la ficha al atraparla: ante la barbilla, del lado libre (los brazos, de 0,14 m, no salen de la cabeza),
            // con la cara escrita hacia la entrada.
            var hold = Group("Ficha en alto", actor);
            hold.SetLocalPositionAndRotation(new Vector3(-.08f, .43f, .31f), Quaternion.Euler(-70f, 180f, 0f));

            // ---- El gesto de gato ----
            var verb = table.gameObject.AddComponent<PuebloVivoLiraLectura>();
            SetRef(verb, "point", point);
            SetRef(verb, "runner", runner);
            SetRef(verb, "dialogue", dialogue);
            SetRef(verb, "lira", animation);
            SetRef(verb, "card", card);
            SetRef(verb, "cardRest", rest);
            SetRef(verb, "cardApart", apart);
            SetRef(verb, "cardHand", hold);

            // Visible mientras Lira espera sola en su mesa; con lira_espera empieza su escena principal y esta se retira.
            Gate(room, actor.gameObject, "", "lira_espera");
            PvLiraOcultarDelDescanso(world);
            EditorUtility.SetDirty(room);
        }
    }
}
