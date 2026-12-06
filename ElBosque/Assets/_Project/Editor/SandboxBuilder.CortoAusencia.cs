using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Dialogue;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEditor;
using UnityEditor.Events;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Cortos/Aplicar síntoma C01.05")]
        public static void ApplyCortoObjetoAusenteMenu()
        {
            if (EditorApplication.isPlaying) return;
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (scene.path != ValdaraPath) return;
            Ids = "valdara";
            Transform world = GameObject.Find("Mundo").transform;
            Remove(world.Find("Sector de Pip"), "Síntoma del este · C01.05");
            BuildCortoObjetoAusente(world, Object.FindAnyObjectByType<DialogueRunner>(), Object.FindAnyObjectByType<CatMotor>().transform, world.Find("Sector de Pip"));
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
            UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
        }

        /// <summary>C01.05: síntoma pequeño al anochecer, antes de la primera noche, sin sustituir una casa.</summary>
        static void BuildCortoObjetoAusente(Transform world, DialogueRunner runner, Transform player, Transform sector)
        {
            Transform group = Group("Síntoma del este · C01.05", sector);
            group.localPosition = new Vector3(-4.2f, 0f, -4.4f);
            Transform shed = Group("Cobertizo que no encaja", group);
            Material wood = Mat("Madera de Pip", new Color(.52f, .34f, .22f));
            Part(PrimitiveType.Cube, "Cobertizo", shed, new Vector3(0f, .55f, 0f), new Vector3(1.7f, 1.1f, 1.25f), wood);
            Part(PrimitiveType.Cube, "Techo", shed, new Vector3(0f, 1.18f, 0f), new Vector3(1.95f, .16f, 1.45f), Mat("Tejado de Pip", new Color(.42f, .24f, .20f)));
            Transform lantern = Group("Farol del cobertizo", shed);
            lantern.localPosition = new Vector3(.55f, .72f, -.66f);
            Part(PrimitiveType.Cube, "Luz", lantern, Vector3.zero, new Vector3(.18f, .28f, .12f), Mat("Luz miel", new Color(1f, .68f, .25f), emissive: true));
            var light = new GameObject("Luz cálida").AddComponent<Light>();
            light.transform.SetParent(lantern, false);
            light.type = LightType.Point;
            light.range = 3.2f;
            light.intensity = 1.4f;
            light.color = new Color(1f, .67f, .35f);

            Transform roots = Group("Raíces blancas del síntoma", group);
            Material rootMat = Mat("Raíz blanca", new Color(.92f, .92f, .88f), emissive: true);
            for (int i = 0; i < 6; i++)
            {
                float x = -.95f + i * .38f;
                Part(PrimitiveType.Capsule, "Raíz que borra", roots, new Vector3(x, .18f, -.1f + .12f * Mathf.Sin(i)), new Vector3(.10f, .36f, .10f), rootMat,
                    Quaternion.Euler(90f, -25f + i * 17f, 0f));
            }
            roots.localScale = Vector3.one * .05f;
            roots.gameObject.SetActive(false);

            Transform grass = Group("Hierba lisa que queda", group);
            Part(PrimitiveType.Cube, "Clareo", grass, new Vector3(0f, .015f, 0f), new Vector3(2.4f, .03f, 1.8f), Mat("Hierba", new Color(.23f, .34f, .16f)));
            grass.gameObject.SetActive(false);

            var result = group.gameObject.AddComponent<ObjetoAusenteCorto>();
            SetRef(result, "objectVisual", shed.gameObject);
            SetRef(result, "roots", roots.gameObject);
            SetRef(result, "smoothGrass", grass.gameObject);

            var s = new CutsceneScript { VillageSky = false };
            Vector3 focus = shed.position + Vector3.up * .55f;
            CutsceneStep shot = s.Shot(0f, "El cobertizo del este", CutsceneFrame.World, shed.position + new Vector3(3.2f, 2.1f, -3.5f), focus, 42f);
            shot.blend = .25f;
            s.Turn(.2f, "La campanilla escucha", player, shed, .4f);
            s.Piece(.85f, "Las raíces asoman", roots, CutscenePieceAction.Show);
            CutsceneStep grow = s.Add(CutsceneStepKind.Scale, .85f, "Las raíces salen de la tierra", roots, 1.25f);
            grow.scale = 1f;
            s.Piece(2.10f, "El cobertizo se deshace", shed, CutscenePieceAction.Hide);
            s.Piece(2.14f, "Queda hierba lisa", grass, CutscenePieceAction.Show);
            s.Sound(2.55f, SoundKeys.BellNoAnswer, group, .82f);
            s.Line(2.75f, null, "", "La campanilla suena distinto.", 1.7f);
            CutsceneStep apply = s.Add(CutsceneStepKind.Event, 4.45f, "Anota la segunda contradicción");
            UnityEventTools.AddPersistentListener(apply.action, result.Apply);
            s.Milestone(4.46f, "contradiccion_objeto_este");
            s.Return(4.50f, 1.1f);
            AddCutscene(group, "Lo que nadie ve", Id("corto_objeto_ausente"), s, runner, player,
                "llegada_plaza", new string[0], group, 12f, .15f);
        }
    }
}
