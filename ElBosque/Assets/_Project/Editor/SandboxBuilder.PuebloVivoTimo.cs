using System;
using System.Collections.Generic;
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
    /// Pueblo vivo, interacción 2: Timo en el taller del alambique. Menú incremental e idempotente
    /// («El Bosque/Valdara/Pueblo vivo/Timo»): quita lo suyo y lo vuelve a crear sobre la escena abierta, y la guarda en el mismo
    /// turno. Nunca reconstruye Valdara.
    /// Pone junto a Timo el aparato modelado en Blender (Art/Valdara/pueblo-vivo/timo, kit timo_taller.py): mesa de roble, alambique
    /// de cobre y un receptor de esmalte con el HUECO de la bobina (el «hueco del aparato» de C06.01), más las herramientas sobre la
    /// mesa. Antes del pliegue chispea en el hueco y el gato puede olfatearlo (Scripts/Interaction/PuebloVivoTimoAparato.cs); después
    /// del pliegue aparece una rueda de carrito recién arreglada con una etiqueta en blanco (PuebloVivoTimoRueda.cs).
    /// No toca VillageRoutine, ni C06 (PantanoExpedicion), ni los diálogos de otros paquetes.
    /// </summary>
    public static partial class SandboxBuilder
    {
        const string PvTimoGrupo = "Pueblo vivo - Timo en el taller";
        const string PvTimoFbx = Root + "/Art/Models/PuebloVivoTimo.fbx";
        const string PvTimoAudio = Root + "/Audio/PuebloVivo";

        // El aparato: junto a Timo, a la derecha de la puerta del taller y delante de su fachada (z = 26,65), con su frente (−z) a
        // la cámara. La franja de la derecha de la puerta (x 18,1–19,06) queda libre. Las lámparas y cajas de C06 van por delante
        // (z ≈ 24,6) y no se pisan.
        static readonly Vector3 PvTimoMesa = new Vector3(19.60f, 0f, 25.70f);
        // La rueda arreglada, al otro lado de Timo: entre la mesa y él quedaba tapada por su cabeza desde la cámara de juego. Aquí
        // se ve y no estorba a «El encargo del inventor» (C06) ni a la alforja del epílogo.
        static readonly Vector3 PvTimoRuedaSitio = new Vector3(16.80f, 0f, 24.10f);
        const float PvTimoMesaGiro = 20f;                                                // el frente, vuelto hacia la cámara ISO
        const float PvTimoRuedaGiro = 40f;
        // Timo trabaja de cara al hueco: desde (18,46; 24,89) el hueco queda a unos 72° del norte (Unity: +90 lleva +z a +x).
        const float PvTimoGiro = 72f;

        // Medidas del kit (las líneas [encaje] de timo_taller.py), relativas al origen del aparato: x, altura, z.
        static readonly Vector3 PvTimoHueco = new Vector3(.340f, .846f, -.199f);      // boca del nicho del tambor
        static readonly Vector3 PvTimoChispa = new Vector3(.340f, .862f, -.152f);     // entre los dos bornes
        static readonly Vector3 PvTimoBrasas = new Vector3(-.360f, .470f, -.240f);    // la boca del hornillo
        const float PvTimoTablero = .40f;                                              // cara de apoyo de las herramientas

        // Texturas pintadas propias (Art/Valdara/pueblo-vivo/timo/texturas_timo.py): material del FBX → repeticiones por metro.
        const string PvTimoTexturasEn = Root + "/Art/Textures/PuebloVivo";
        static readonly Dictionary<string, float> PvTimoTexturas = new Dictionary<string, float>
        {
            ["TimoCobre"] = 1.15f, ["TimoLaton"] = 1.35f, ["TimoHierro"] = 1.2f, ["TimoEsmalte"] = 1.0f,
            ["TimoNicho"] = 1.0f, ["TimoMarfil"] = 1.25f, ["TimoCinta"] = 1.5f,
        };

        [MenuItem("El Bosque/Valdara/Pueblo vivo/Timo")]
        public static void ApplyPuebloVivoTimo()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var world = scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform;
            BuildPuebloVivoTimo(world);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
        }

        // ---------- Diálogos (Timo_Ambiente.asset): rápido, técnico, entusiasta; quiere ver fuera y teme quedarse ----------

        static DialogueAsset PvTimoDialogo() => Dialogue("Timo_Ambiente",
            // Antes del pliegue: salta la chispa y el gato da un respingo.
            Node("antes", lines: new[]
            {
                Line("", "¡Ja! Perdona, perdona. Hace eso cuando alguien se acerca: salta, y tú, ¡zas!, un metro atrás."),
                Line("", "Cuando lo tenga entero, la señal llegará más lejos que el último farol. Más lejos que el camino, incluso."),
                Line("", "Quiero ver qué hay fuera. Fuera de aquí, digo. No me hagas caso: llevo tres noches sin dormir."),
            }),
            Node("antes_otra", lines: new[]
            {
                Line("", "¡Ja! Otra vez. Le caes bien, seguro. A mí no me salta tanto."),
            }),
            // Después del pliegue: la rueda arreglada, de alguien a quien ya no recuerda. No lo interpreta.
            Node("despues", lines: new[]
            {
                Line("", "Lo arreglé yo… pero ¿para quién?", "Senalar", PvTimoRuedaSitio + Vector3.up * .43f),
                Line("", "Alguien lo trajo, y yo lo dejé como nuevo. Es lo único que tengo claro."),
            }),
            Node("despues_otra", lines: new[]
            {
                Line("", "¿Para quién será? Si lo recuerdo, te lo digo."),
            }));

        // ---------- Piezas del FBX con texturas pintadas: las propias de Timo y las maderas del kit de Valdara ----------

        static Material PvTimoMaterial(Material source)
        {
            if (!PvTimoTexturas.TryGetValue(source.name, out float repeats)) return KitMat(source);
            string path = $"{PvTimoTexturasEn}/{source.name}.png";
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            var importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null)
                throw new InvalidOperationException("Falta " + path + " (Art/Valdara/pueblo-vivo/timo/texturas_timo.py).");
            if (importer.wrapMode != TextureWrapMode.Repeat || importer.filterMode != FilterMode.Trilinear || importer.anisoLevel != 4)
            {
                importer.wrapMode = TextureWrapMode.Repeat;
                importer.filterMode = FilterMode.Trilinear;
                importer.anisoLevel = 4;
                importer.mipmapEnabled = true;
                importer.SaveAndReimport();
            }
            var material = Mat(source.name, Color.white);
            material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(path));
            material.SetColor("_BaseColor", Color.white);
            material.SetFloat("_MapScale", repeats);
            material.SetFloat("_MapObjectSpace", 1f);
            material.SetFloat("_TileShuffle", 0f);
            EditorUtility.SetDirty(material);
            return material;
        }

        static Transform PvTimoPieza(string mesh, string label, Transform parent)
        {
            var fbx = AssetDatabase.LoadAssetAtPath<GameObject>(PvTimoFbx);
            if (!fbx) throw new InvalidOperationException("Falta " + PvTimoFbx + " (Art/Valdara/pueblo-vivo/timo/timo_taller.py).");
            Transform source = fbx.transform.Find(mesh);
            if (!source) throw new InvalidOperationException("El FBX no tiene la malla " + mesh);
            var piece = Group(label, parent);
            piece.gameObject.AddComponent<MeshFilter>().sharedMesh = source.GetComponent<MeshFilter>().sharedMesh;
            var renderer = piece.gameObject.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = source.GetComponent<MeshRenderer>().sharedMaterials.Select(PvTimoMaterial).ToArray();
            return piece;
        }

        static Transform PvTimoSitio(string name, Transform parent, Vector3 local)
        {
            var spot = Group(name, parent);
            spot.localPosition = local;
            return spot;
        }

        static AudioClip PvTimoClip(string file)
        {
            string path = $"{PvTimoAudio}/{file}";
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
            if (!clip) throw new InvalidOperationException("Falta " + path + " (Art/Valdara/pueblo-vivo/timo/audio/generar_audio.py).");
            return clip;
        }

        static void BuildPuebloVivoTimo(Transform world)
        {
            var stage = world.Find(GrupoClaridad);
            var timo = world.Find(GrupoClaridad + "/Timo en su casa");
            if (!stage || !timo) throw new InvalidOperationException("Falta Timo en su casa (SandboxBuilder.ClaridadMundo.cs).");
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            if (!runner) throw new InvalidOperationException("Falta el DialogueRunner de la escena.");
            var dialogue = PvTimoDialogo();

            Remove(stage, "Fase: " + PvTimoGrupo);
            Remove(stage, PvTimoGrupo);
            var set = Group(PvTimoGrupo, stage);

            // ---- Timo: su NpcAnimator (si C06 ya lo puso, se reutiliza) y de cara al aparato ----
            var animation = timo.GetComponent<NpcAnimator>();
            if (!animation) animation = AnimateNpc(timo, "Timo", runner);
            timo.SetPositionAndRotation(LugarDeTimoEnElTaller(), Quaternion.Euler(0f, PvTimoGiro, 0f));
            EditorUtility.SetDirty(timo);

            // ---- El aparato ----
            var machine = PvTimoPieza("Timo_Aparato", "Aparato de Timo", set);
            machine.SetPositionAndRotation(OnGround(PvTimoMesa), Quaternion.Euler(0f, PvTimoMesaGiro, 0f));
            Blocker("Mesa (bloqueo)", machine, new Vector3(-.09f, .20f, -.02f), new Vector3(1.62f, .40f, .60f));
            Blocker("Tambor (bloqueo)", machine, new Vector3(.34f, .86f, .02f), new Vector3(.62f, .86f, .36f));
            Blocker("Caldera (bloqueo)", machine, new Vector3(-.36f, .90f, .03f), new Vector3(.62f, 1.00f, .52f));
            Blocker("Serpentín (bloqueo)", machine, new Vector3(-.75f, .70f, -.02f), new Vector3(.28f, .60f, .28f));

            // Herramientas sobre la franja delantera de la mesa.
            void Tool(string mesh, string label, Vector3 xz, float yaw)
            {
                var tool = PvTimoPieza(mesh, label, machine);
                tool.localPosition = new Vector3(xz.x, PvTimoTablero + .004f, xz.z);
                tool.localRotation = Quaternion.Euler(0f, yaw, 0f);
            }
            Tool("Timo_Tenazas", "Tenazas", new Vector3(-.74f, 0f, -.26f), 80f);
            Tool("Timo_Martillo", "Martillo", new Vector3(-.42f, 0f, -.275f), 4f);
            Tool("Timo_Rollo_Hilo", "Rollo de hilo de cobre", new Vector3(-.09f, 0f, -.24f), 0f);
            Tool("Timo_Aceitera", "Aceitera", new Vector3(.40f, 0f, -.265f), 200f);

            // ---- El hueco: punto de interacción, chispas, luz, sonido y el verbo ----
            var hollow = PvTimoSitio("Hueco de la bobina", machine, PvTimoHueco + new Vector3(0f, 0f, -.12f));
            var sparkSpot = PvTimoSitio("Chispa", machine, PvTimoChispa);
            sparkSpot.localRotation = Quaternion.Euler(0f, 180f, 0f);   // las chispas salen hacia la cámara
            var sparks = JardinParticles(sparkSpot, "Chispas", Vector3.zero, 811);
            var main = sparks.main;
            main.duration = 1f;
            main.loop = true;
            main.playOnAwake = true;
            main.startLifetime = new ParticleSystem.MinMaxCurve(.22f, .5f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(.6f, 1.9f);
            main.startSize = new ParticleSystem.MinMaxCurve(.03f, .075f);
            main.startColor = new Color(1f, .93f, .66f, 1f);
            main.gravityModifier = .7f;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = 64;
            main.cullingMode = ParticleSystemCullingMode.Pause;
            var emission = sparks.emission;
            emission.rateOverTime = 0f;
            var shape = sparks.shape;
            shape.shapeType = ParticleSystemShapeType.Cone;
            shape.angle = 52f;
            shape.radius = .012f;
            var fade = sparks.colorOverLifetime;
            fade.enabled = true;
            fade.color = new ParticleSystem.MinMaxGradient(FadeInOut(.05f, .45f));
            var particleRenderer = sparks.GetComponent<ParticleSystemRenderer>();
            particleRenderer.renderMode = ParticleSystemRenderMode.Billboard;
            particleRenderer.sharedMaterial = JardinGlowMaterial();
            // El destello lo llevan las partículas (un halo que se abre y se apaga); la luz solo tiñe el nicho.
            var halo = JardinParticles(sparkSpot, "Destello", Vector3.zero, 812);
            var haloMain = halo.main;
            haloMain.duration = 1f;
            haloMain.loop = true;
            haloMain.playOnAwake = true;
            haloMain.startLifetime = .22f;
            haloMain.startSpeed = 0f;
            haloMain.startSize = .62f;
            haloMain.startColor = new Color(.62f, .78f, 1f, .85f);
            haloMain.simulationSpace = ParticleSystemSimulationSpace.Local;
            haloMain.maxParticles = 4;
            haloMain.cullingMode = ParticleSystemCullingMode.Pause;
            var haloEmission = halo.emission;
            haloEmission.rateOverTime = 0f;
            var haloShape = halo.shape;
            haloShape.enabled = false;
            var haloSize = halo.sizeOverLifetime;
            haloSize.enabled = true;
            haloSize.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.EaseInOut(0f, .35f, 1f, 1.25f));
            var haloFade = halo.colorOverLifetime;
            haloFade.enabled = true;
            haloFade.color = new ParticleSystem.MinMaxGradient(FadeInOut(.08f, .25f));
            var haloRenderer = halo.GetComponent<ParticleSystemRenderer>();
            haloRenderer.renderMode = ParticleSystemRenderMode.Billboard;
            haloRenderer.sharedMaterial = JardinGlowMaterial();
            var flash = JardinLight(machine, "Luz de la chispa", PvTimoHueco + new Vector3(0f, 0f, -.05f), new Color(.66f, .80f, 1f), 0f, .75f);

            var sound = hollow.gameObject.AddComponent<AudioSource>();
            sound.playOnAwake = false;
            sound.spatialBlend = 1f;
            sound.minDistance = 1.2f;
            sound.maxDistance = 10f;
            sound.rolloffMode = AudioRolloffMode.Linear;
            sound.volume = .85f;

            var verb = hollow.gameObject.AddComponent<PuebloVivoTimoAparato>();
            SetRef(verb, "point", hollow);
            SetRef(verb, "runner", runner);
            SetRef(verb, "dialogue", dialogue);
            SetRef(verb, "timo", animation);
            SetRef(verb, "sparks", sparks);
            SetRef(verb, "sparkLight", flash);
            SetRef(verb, "halo", halo);
            SetRef(verb, "sparkAudio", sound);
            SetRef(verb, "zap", PvTimoClip("timo_chispa.wav"));
            SetRef(verb, "crackle", PvTimoClip("timo_chisporroteo.wav"));

            // Las brasas del hornillo: luz cálida que respira.
            var embers = JardinLight(machine, "Luz de las brasas", PvTimoBrasas + new Vector3(0f, .03f, -.10f), new Color(1f, .55f, .2f), .55f, 1.0f);
            AddHover(embers.gameObject, 0f, 2.4f, .3f, embers, .2f);

            // ---- Después del pliegue: la rueda arreglada con su etiqueta en blanco ----
            var fixedSet = Group("Rueda arreglada", set);
            var stand = PvTimoPieza("Timo_Rueda_Soporte", "Soporte de la rueda", fixedSet);
            stand.SetPositionAndRotation(OnGround(PvTimoRuedaSitio), Quaternion.Euler(0f, PvTimoRuedaGiro, 0f));
            Blocker("Caballete (bloqueo)", stand, new Vector3(.06f, .30f, .04f), new Vector3(.86f, .60f, .34f));
            var wheel = PvTimoPieza("Timo_Rueda_Carrito", "Rueda de carrito arreglada", stand);
            wheel.localPosition = new Vector3(0f, .43f, -.05f);
            var tag = PvTimoPieza("Timo_Etiqueta", "Etiqueta de papel", stand);
            tag.localPosition = new Vector3(.09f, .375f, -.150f);
            var tagPoint = PvTimoSitio("Etiqueta de la rueda", stand, new Vector3(.09f, .30f, -.27f));
            var wheelVerb = tagPoint.gameObject.AddComponent<PuebloVivoTimoRueda>();
            SetRef(wheelVerb, "point", tagPoint);
            SetRef(wheelVerb, "runner", runner);
            SetRef(wheelVerb, "dialogue", dialogue);
            SetRef(wheelVerb, "timo", animation);
            SetRef(wheelVerb, "label", tag);
            SetRef(wheelVerb, "wheel", wheel);
            // La rueda aparece con el pliegue, no antes.
            Gate(set, fixedSet.gameObject, "pip_desplazado", "");

            // Todo el taller (aparato incluido) se ve desde que Timo está en él.
            Gate(stage, set.gameObject, "llegada_plaza", "");
            EditorUtility.SetDirty(stage);
        }
    }
}
