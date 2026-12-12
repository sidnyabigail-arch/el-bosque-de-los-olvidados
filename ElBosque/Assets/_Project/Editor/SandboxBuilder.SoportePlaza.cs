using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        const string InvitacionAlPozo = "Ve a la plaza. Junto al pozo puedes proteger un lugar con tu campanilla.";
        const string NotaInvitacionAlPozo = "Brumo explica el uso de la campanilla en la plaza";
        const string NombreSoporte = "Derivación junto al pozo";
        const string GuiaSoporte = "Lleva el fragmento al soporte de bronce junto al pozo. Allí eliges qué proteger.";

        const string MoraPresentaSoporte = "El fragmento cabe en la ranura de bronce junto al pozo. Solo alcanza para proteger un lugar.";
        const string MoraFirmaFichas = "Uso los dos lugares. Dejé las fichas firmadas en el soporte del pozo. Allí eliges.";
        // Orden: cinta → caja → fragmento → soporte. «dormir» solo se ofrece con la cinta ya registrada (prueba_cinta_preservada).
        const string BrumoOfreceLaCama = "Claro, la cama de la cabaña es tuya. Si mañana quieres ayudarme con el tejado, nos vendrá bien a los dos.";
        const string BrumoPresentaSoporte = "Claro. Te guardo la cama. Antes de dormir, pasa por el pozo de la plaza.";
        const string BrumoInvitaAElegir = "Encaja el fragmento en el soporte de bronce. Allí podrás elegir qué lugar proteger esta noche.";

        [MenuItem("El Bosque/Valdara/Actualizar la elección junto al pozo")]
        public static void ApplySoporteDeLaPlaza()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var world = scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform;
            PrepararSoportePlaza(world);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        [MenuItem("El Bosque/Valdara/Actualizar la indicación de Brumo tras registrar la cinta")]
        public static void ApplyIndicacionDeBrumoAlPozo()
        {
            var scene = SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath || EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Abre Valdara en edición.");
            var world = scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform;
            PresentarDerivacionEnLaCaja(world, world.Find(GrupoClaridad).Find(NombreSoporte));
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void PresentarDerivacionEnLaCaja(Transform world, Transform post)
        {
            var film = world.GetComponentsInChildren<Cutscene>(true)
                .Single(c => c.PersistentId == "valdara.corto_caja_testigos");
            var brumo = film.Steps.Single(s => s.note == "Brumo mira al gato").target;
            var closing = film.Steps.Last(s => s.kind == CutsceneStepKind.Line);
            float packed = film.Steps.Single(s => s.kind == CutsceneStepKind.Piece && s.note == "La cinta vuelve al bolso").start;
            closing.note = NotaInvitacionAlPozo;
            closing.start = packed + 1.2f;
            closing.seconds = 4.15f;
            closing.target = brumo;
            closing.speaker = "Brumo";
            closing.text = InvitacionAlPozo;
            film.Steps.Single(s => s.kind == CutsceneStepKind.ReturnToGame).start = closing.start + closing.seconds + .05f;
            // Termina la mirada antes de señalar y muestra cómo vuelve la cinta al bolso antes del contraplano.
            var look = film.Steps.Single(s => s.note == "Brumo mira al gato");
            look.seconds = packed - .77f - look.start;
            const string turn = "Brumo se orienta hacia el pozo";
            const string point = "Brumo señala sus fichas";
            const string shot = "El destino de su gesto junto al pozo";
            film.Steps.RemoveAll(s => s.note == turn || s.note == point || s.note == shot);
            var cue = new CutsceneScript();
            cue.Turn(packed - .72f, turn, brumo, post, .47f);
            cue.Animate(packed - .37f, point, brumo, "Senalar|Hablar");
            cue.Shot(packed + 1.83f, shot, CutsceneFrame.World, post.position + new Vector3(-2.9f, 1.68f, -2.75f),
                post.position + new Vector3(.6f, .69f, .39f), 48f);
            film.Steps.AddRange(cue.Steps);
            EditorUtility.SetDirty(film);
        }

        static void PrepararSoportePlaza(Transform world)
        {
            var stage = world.Find(GrupoClaridad);
            var sites = world.GetComponentsInChildren<AnchorSite>(true);
            var bridge = sites.Single(site => site.PersistentId == "valdara.ancla_atajo");
            var depot = sites.Single(site => site.PersistentId == "valdara.ancla_deposito");
            // También actualiza una escena construida con el soporte portátil de cada destino.
            foreach (var site in new[] { bridge, depot })
            {
                Set(site, "seEligeEnLaPlaza", p => p.boolValue = true);
                Remove(stage, "El lugar protegido: " + site.Label);
                Remove(stage, "Raíces ante " + site.Label);
                Remove(stage, "Visión del sitio sin fragmento: " + site.Label);
                Remove(stage, "Fase: Pieza encajada en " + site.Label);
                Remove(stage, "Pieza encajada en " + site.Label);
            }
            Remove(stage, NombreSoporte);
            var post = Group(NombreSoporte, stage);
            post.position = new Vector3(-2.15f, .04f, -1.25f);
            Kit("Soporte_Destino", post, Vector3.zero);
            var pillar = post.gameObject.AddComponent<CapsuleCollider>();
            pillar.center = new Vector3(0, .52f, 0);
            pillar.height = 1.04f;
            pillar.radius = .22f;
            var point = Group("Ranura de bronce", post);
            point.localPosition = new Vector3(0, .84f, -.20f);
            var station = post.gameObject.AddComponent<SoporteDeLaPlaza>();
            SetString(station, "persistentId", SoporteDeLaPlaza.Id);
            SetRef(station, "pasarela", bridge);
            SetRef(station, "deposito", depot);
            SetRef(station, "panel", Object.FindAnyObjectByType<AnchorChoiceView>());
            SetRef(station, "point", point);
            SetInt(station, "priority", 5);
            var fragment = world.GetComponentsInChildren<ElBosque.Interaction.Pickup>(true)
                .Single(p => p.PersistentId == RecogidaDelMojon);
            var shard = Part(PrimitiveType.Cube, "Fragmento del mojón colocado", post, new Vector3(0, .94f, 0),
                new Vector3(.31f, .13f, .26f), fragment.GetComponent<Renderer>().sharedMaterial, Quaternion.Euler(-12, 23, 0));
            shard.GetComponent<MeshFilter>().sharedMesh = MallaDelFragmento();
            Gate(post, shard, "ancla/activada");
            var brass = Mat("Bronce de los testigos", new Color(.71f, .48f, .17f));
            for (int i = -1; i <= 1; i += 2)
                Part(PrimitiveType.Cube, "Ficha firmada " + (i < 0 ? "de la pasarela" : "del depósito"), post,
                    new Vector3(.23f * i, .62f, -.15f), new Vector3(.26f, .04f, .19f), brass, Quaternion.Euler(-22, 0, 0));

            var rootGate = world.Find("Plaza/Fase: Raíces del soporte").GetComponent<FlagGate>();
            SetString(rootGate, "shownFrom", "prueba_cinta_preservada");
            SetString(rootGate, "hiddenFrom", "ancla/activada");
            SetString(world.GetComponentsInChildren<WitnessBox>(true).Single(b => b.PersistentId == "valdara.caja_testigos.cinta"),
                "objectiveAfter", GuiaSoporte);
            var route = Object.FindAnyObjectByType<RouteProgress>();
            Set(route, "steps", steps =>
            {
                for (int i = 0; i < steps.arraySize; i++)
                {
                    var step = steps.GetArrayElementAtIndex(i);
                    var key = step.FindPropertyRelative("key").stringValue;
                    if (key == "mora_vinculo" || key == "prueba_cinta_preservada")
                        step.FindPropertyRelative("objective").stringValue = GuiaSoporte;
                }
            });
            var mora = AssetDatabase.LoadAssetAtPath<DialogueAsset>(DataFolder + "/Dialogues/Mora_Plaza.asset");
            var arraigo = mora.Find("arraigo");
            arraigo.lines[0].text = MoraPresentaSoporte;
            arraigo.lines[2].text = MoraFirmaFichas;
            EditorUtility.SetDirty(mora);
            var brumo = AssetDatabase.LoadAssetAtPath<DialogueAsset>(DataFolder + "/Dialogues/Brumo.asset");
            var dormir = brumo.Find("dormir");
            dormir.lines[0].text = BrumoPresentaSoporte;
            dormir.lines[1].text = BrumoInvitaAElegir;
            EditorUtility.SetDirty(brumo);
            var runner = Object.FindAnyObjectByType<DialogueRunner>();
            var cat = Object.FindAnyObjectByType<CatMotor>().transform;
            PresentarDerivacionEnLaCaja(world, post);
            CortoArraigo(post, runner, cat, bridge, depot, false);
            CortoArraigo(post, runner, cat, depot, bridge, true);
        }
    }
}
