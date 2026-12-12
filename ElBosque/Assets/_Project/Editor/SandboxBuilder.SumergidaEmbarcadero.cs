using System;
using System.Linq;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        [MenuItem("El Bosque/Aldea Sumergida/Actualizar solo el embarcadero")]
        public static void ApplyFloodedPier()
        {
            var scene = SceneManager.GetActiveScene();
            if (EditorApplication.isPlayingOrWillChangePlaymode || scene.name != "AldeaSumergida")
                throw new InvalidOperationException("Abre AldeaSumergida en edición.");
            var world = scene.GetRootGameObjects().Single(o => o.name == "Mundo");
            var journey = world.transform.Find("Recorrido del lago y casa del relojero");
            if (!journey) throw new InvalidOperationException("Falta el recorrido del lago.");
            LoadSumergidaPieces();
            FurnishFloodedPier(journey);
            EditorSceneManager.MarkSceneDirty(scene);
        }

        static void FurnishFloodedPier(Transform journey)
        {
            foreach (var name in new[] { "Atril_de_la_lonja", "Carta_de_la_calle", "Carta_del_puente", "Amarre_del_ponton" })
                if (!HasSumergidaPiece(name)) throw new InvalidOperationException("Falta la pieza del muelle " + name);

            var stations = journey.GetComponentsInChildren<FloodedStation>(true);
            var charts = journey.GetComponentsInChildren<InspectionPoint>(true);
            var table = stations.Single(s => s.PersistentId == FloodedVillage.MapTable).transform;
            // El lado libre del pretil deja pasar entre la nasa y el poste de la biblioteca.
            table.position = new Vector3(-3.02f, .78f, -12.43f);
            Remove(table, "Atril_de_la_lonja");
            var desk = SKit("Atril_de_la_lonja", table, Vector3.zero);
            var body = desk.AddComponent<BoxCollider>();
            body.center = new Vector3(0, .20f, 0);
            body.size = new Vector3(2.05f, .40f, .69f);

            void PlaceChart(string id, string sealId, string mesh, float x)
            {
                var chart = charts.Single(p => p.PersistentId == id);
                var seal = stations.Single(s => s.PersistentId == sealId);
                chart.transform.SetParent(table, false);
                chart.transform.localPosition = new Vector3(x, 0, 0);
                seal.transform.SetParent(table, false);
                seal.transform.localPosition = new Vector3(x, .419f, -.40f);
                seal.transform.Find("Asidero de " + seal.Prompt).localPosition = Vector3.zero;

                // Las escenas anteriores tenían dos copias de cada pictograma.
                foreach (var parent in new[] { chart.transform, seal.transform })
                {
                    Remove(parent, "Plano_Dos_Calles");
                    Remove(parent, "Plano_Puntales");
                }
                Remove(chart.transform, mesh);
                var tilt = Quaternion.Euler(-32f, 0, 0);
                var sheet = SKit(mesh, chart.transform, Vector3.up * .66f + tilt * Vector3.up * .002f);
                sheet.transform.localRotation = tilt;

                // Se mira cada relieve de frente, incluso al aproximarse de lado.
                chart.transform.Find("Frente del pliego").localPosition = new Vector3(.06f, .645f, -.045f);
                chart.transform.Find("Lectura desde el rellano").localPosition = new Vector3(0, .02f, -.97f);
                Set(chart, "readFromReach", p => p.boolValue = false);
                SetFloat(chart, "fieldOfView", 48f);
            }

            PlaceChart(FloodedVillage.MapOld, "sumergida.marca_calle", "Carta_de_la_calle", -.49f);
            PlaceChart(FloodedVillage.MapNow, "sumergida.marca_pasarela", "Carta_del_puente", .49f);

            for (int i = 1; i <= 3; i++)
            {
                var deck = journey.Find("Plataforma del Barquero " + i);
                Remove(deck, "Amarre_del_ponton");
                SKit("Amarre_del_ponton", deck, Vector3.zero);
                deck.Find("Cuña de aviso del tirón " + i).gameObject.SetActive(false);
            }
            ApplyFloodedPierClimb(journey);
        }
    }
}
