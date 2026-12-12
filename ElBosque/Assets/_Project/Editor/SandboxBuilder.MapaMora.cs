using System;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Valdara/Preparar el mapa de Mora en la plaza (C02.06)")]
        public static void ApplyMoraMapMenu() => Debug.Log(ApplyMoraMap());

        public static string ApplyMoraMap()
        {
            var scene = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || scene.path != ValdaraPath || !scene.isLoaded)
                throw new InvalidOperationException("Abre Valdara en edición para preparar el mapa de Mora.");
            Transform world = scene.GetRootGameObjects().Single(g => g.name == "Mundo").transform;
            var inspection = world.GetComponentsInChildren<InspectionPoint>(true).Single(p => p.PersistentId == MoraMapReading.Id);
            var data = new SerializedObject(inspection);
            var feet = data.FindProperty("actorPoint").objectReferenceValue as Transform;
            var point = data.FindProperty("point").objectReferenceValue as Transform;
            var cut = world.GetComponentsInChildren<Cutscene>(true).Single(c => c.PersistentId == "valdara.corto_mapa_de_mora");
            if (!feet || !point || point.IsChildOf(inspection.transform) ||
                cut.Steps.Count(s => s.kind == CutsceneStepKind.Shot && Mathf.Approximately(s.start, 1.75f)) != 1 ||
                cut.Steps.Count(s => s.kind == CutsceneStepKind.Shot && Mathf.Approximately(s.start, 3.1f)) != 1)
                throw new InvalidOperationException("Faltan las referencias del mapa de la plaza o sus dos planos.");

            Undo.IncrementCurrentGroup();
            int group = Undo.GetCurrentGroup();
            Undo.RegisterCompleteObjectUndo(new UnityEngine.Object[] {
                inspection, inspection.transform, inspection.GetComponent<MeshRenderer>(), feet, point, cut
            }, "Mapa de Mora en la plaza");
            try
            {
                ConfigurarMapaDeMora(world, inspection, feet, point, true);
                var shots = new CutsceneScript();
                EncuadrarElMapa(shots, inspection.transform);
                foreach (var shot in shots.Steps)
                {
                    int index = cut.Steps.FindIndex(s => s.kind == CutsceneStepKind.Shot && Mathf.Approximately(s.start, shot.start));
                    cut.Steps[index] = shot;
                }
                EditorUtility.SetDirty(cut);
                EditorSceneManager.MarkSceneDirty(scene);
                Undo.CollapseUndoOperations(group);
            }
            catch
            {
                Undo.RevertAllDownToGroup(group);
                throw;
            }
            return "Mapa de la plaza preparado para leer en INS, con las dos versiones del papel. Valdara queda sin guardar.";
        }

        static void ConfigurarMapaDeMora(Transform world, InspectionPoint inspection, Transform feet, Transform point, bool incremental = false)
        {
            // Hay una segunda Mesa_Mapas en el claro de la aldea. El croquis que usa
            // Mora en el patio del molino también comparte el nombre del papel.
            Transform desk = world.Find("Plaza/Mesa_Mapas");
            if (!desk) throw new InvalidOperationException("Falta la mesa de mapas de la plaza.");
            var table = desk.GetComponent<BoxCollider>();
            var camera = world.gameObject.scene.GetRootGameObjects()
                .SelectMany(r => r.GetComponentsInChildren<CameraDirector>(true)).Single();
            PrepareMoraMapLabel();
            var unnamed = AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "/Art/Lectura/PlanoDeMoraSinNombres.png");
            var render = inspection.GetComponent<MeshRenderer>();
            if (!table || !table.enabled || table.isTrigger || !unnamed || !render || !render.sharedMaterial ||
                !render.sharedMaterial.GetTexture("_BaseMap") || render.sharedMaterial.GetTexture("_BaseMap") == unnamed)
                throw new InvalidOperationException("Revisa la mesa, la hoja original y PlanoDeMoraSinNombres.png.");

            // La mesa del kit ocupa 1,24 x 0,72 m. El dibujo de base llega a 0,518 m
            // y el primer rollo empieza en x = 0,32. Conservamos el volumen sólido.
            Transform sheet = inspection.transform;
            sheet.SetPositionAndRotation(desk.TransformPoint(-.075f, .522f, -.02f), desk.rotation * Quaternion.Euler(90, 0, 0));
            sheet.localScale = new Vector3(.765f, .765f * .74f, 1f);
            render.enabled = true;
            render.shadowCastingMode = ShadowCastingMode.Off;
            render.receiveShadows = false;
            feet.position = OnGround(sheet.position - sheet.up * .91f);
            feet.rotation = Quaternion.LookRotation(sheet.up, Vector3.up);
            point.position = new Vector3(sheet.position.x, table.bounds.max.y + .08f, sheet.position.z);
            SetRef(inspection, "director", camera);
            SetRef(inspection, "point", point);
            SetRef(inspection, "actorPoint", feet);
            SetRef(inspection, "subject", point);
            // Al leer desde cualquier borde no se intenta atravesar la mesa para
            // alcanzar una marca al otro lado. La selección conserva la línea de visión.
            Set(inspection, "readFromReach", p => p.boolValue = true);
            SetString(inspection, "requiredFlag", "");
            SetString(inspection, "hiddenFrom", "");
            SetInt(inspection, "priority", 1);
            SetFloat(inspection, "lean", 0f);
            SetFloat(inspection, "fieldOfView", 47f);
            SetFloat(inspection, "yawLimit", 0f);
            Set(inspection, "pitchLimits", p => p.vector2Value = Vector2.zero);

            var reading = inspection.GetComponent<MoraMapReading>();
            if (!reading) reading = incremental ? Undo.AddComponent<MoraMapReading>(inspection.gameObject)
                                                : inspection.gameObject.AddComponent<MoraMapReading>();
            else if (incremental) Undo.RegisterCompleteObjectUndo(reading, "Actualizar el pliego de Mora");
            SetRef(reading, "director", camera);
            SetRef(reading, "unnamed", unnamed);
        }
    }
}
