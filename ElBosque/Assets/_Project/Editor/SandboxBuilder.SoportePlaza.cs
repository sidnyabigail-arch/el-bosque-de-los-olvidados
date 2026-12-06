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
        const string NombreSoporte = "Derivación junto al pozo";
        const string GuiaSoporte = "Lleva el fragmento al soporte de bronce junto al pozo. Allí eliges qué proteger.";

        const string MoraPresentaSoporte = "El fragmento cabe en la ranura de bronce junto al pozo. Solo alcanza para proteger un lugar.";
        const string MoraFirmaFichas = "Uso los dos lugares. Dejé las fichas firmadas en el soporte del pozo. Allí eliges.";
        const string BrumoPresentaSoporte = "Claro. Primero registra la cinta en la caja. Luego lleva el fragmento al soporte de bronce junto al pozo.";
        const string BrumoInvitaAElegir = "Mora dejó allí las dos fichas. Lee qué puedes salvar y elige. Después vuelve a descansar.";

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
            closing.start = 6.18f;
            closing.seconds = 2.1f;
            closing.target = brumo;
            closing.speaker = "Brumo";
            closing.text = "Las dos fichas, junto al pozo.";
            // Termina la mirada antes de señalar y muestra cómo vuelve la cinta al bolso antes del contraplano.
            film.Steps.Single(s => s.note == "Brumo mira al gato").seconds = 4.63f;
            const string turn = "Brumo se orienta hacia el pozo";
            const string point = "Brumo señala sus fichas";
            const string shot = "El destino de su gesto junto al pozo";
            film.Steps.RemoveAll(s => s.note == turn || s.note == point || s.note == shot);
            var cue = new CutsceneScript();
            cue.Turn(5.68f, turn, brumo, post, .47f);
            cue.Animate(6.03f, point, brumo, "Senalar|Hablar");
            cue.Shot(6.91f, shot, CutsceneFrame.World, post.position + new Vector3(-2.9f, 1.68f, -2.75f),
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
