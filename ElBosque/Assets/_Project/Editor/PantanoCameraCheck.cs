using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace ElBosque.EditorTools
{
    /// <summary>Puerta de fase 2: cajas de 1 m en los hitos medidos y captura con la cámara de la pintura.</summary>
    public static class PantanoCameraCheck
    {
        static readonly (string name, Vector3 point)[] Markers =
        {
            ("Entrada", new Vector3(-3.3f, 0f, -8.7f)), ("Caseta", new Vector3(-3.4f, 0f, 0f)),
            ("Tocon", new Vector3(0f, 0f, 0f)), ("Coro", new Vector3(-2.5f, 0f, 14.8f)),
            ("Laboratorio", new Vector3(4.8f, 0f, 9.6f)), ("Grua", new Vector3(1.8f, 0f, -4f)),
            ("Cascada", new Vector3(4.7f, 0f, -9f)), ("Cipres", new Vector3(-8.6f, 0f, 10.6f)),
        };

        [MenuItem("El Bosque/Pantano: comprobar cámara medida")]
        public static void Capture() => Debug.Log(CaptureAndRemove());

        public static string CaptureAndRemove()
        {
            var root = GameObject.Find("Mundo");
            if (root == null) return "Falta Mundo. Abre PantanoOlvido.";
            var markerRoot = new GameObject("Cajas de calibración (fase 2)").transform;
            markerRoot.SetParent(root.transform, false);
            Material material = new Material(Shader.Find("Unlit/Color")) { color = new Color(1f, 0.35f, 0.05f, 1f) };
            foreach (var marker in Markers)
            {
                GameObject box = GameObject.CreatePrimitive(PrimitiveType.Cube);
                box.name = "Caja de escala " + marker.name;
                box.transform.SetParent(markerRoot, false);
                box.transform.localPosition = marker.point + Vector3.up * (0.5f / SandboxBuilder.PantanoMetersPerUnit);
                box.transform.localScale = Vector3.one / SandboxBuilder.PantanoMetersPerUnit;
                box.GetComponent<Renderer>().sharedMaterial = material;
            }
            string path = PantanoReview.Capture("../Art/PantanoOlvido/camara-cajas.png", 1536, 1024, true);
            Object.DestroyImmediate(markerRoot.gameObject);
            Object.DestroyImmediate(material);
            EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene());
            return path;
        }
    }
}
