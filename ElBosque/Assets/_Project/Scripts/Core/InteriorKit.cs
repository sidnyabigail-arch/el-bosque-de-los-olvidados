using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Core
{
    // Las fuentes de Blender muestran las piezas separadas. Los puntos de montaje
    // usan el origen de cada malla y conservan la escala y el espacio de la sala.
    internal sealed class InteriorKit : MonoBehaviour
    {
        readonly Dictionary<string, MeshFilter> piezas = new();

        internal static InteriorKit Load(Transform room, string resource)
        {
            var modelo = Resources.Load<GameObject>("Interiores/" + resource);
            if (!modelo)
            {
                Debug.LogError("Falta el modelo de interior " + resource, room);
                return null;
            }

            var kit = room.gameObject.AddComponent<InteriorKit>();
            foreach (var pieza in modelo.GetComponentsInChildren<MeshFilter>(true))
            {
                if (!pieza.sharedMesh) continue;
                kit.piezas[pieza.sharedMesh.name] = pieza;
                kit.piezas[pieza.name] = pieza;
            }
            return kit;
        }

        internal Transform Place(string mesh, Transform parent, Vector3 local, float yaw = 0f)
        {
            var pieza = new GameObject(mesh, typeof(MeshFilter), typeof(MeshRenderer)).transform;
            pieza.SetParent(parent, false);
            pieza.SetLocalPositionAndRotation(local, Quaternion.Euler(0f, yaw, 0f));
            Replace(mesh, pieza);
            return pieza;
        }

        internal void Replace(string mesh, Transform target)
        {
            if (!target || !piezas.TryGetValue(mesh, out var origen) ||
                !target.TryGetComponent<MeshFilter>(out var filtro) ||
                !target.TryGetComponent<MeshRenderer>(out var visual))
            {
                Debug.LogError("No se ha podido montar " + mesh + " en " + name, this);
                return;
            }
            filtro.sharedMesh = origen.sharedMesh;
            visual.sharedMaterials = origen.GetComponent<MeshRenderer>().sharedMaterials;
        }

        internal static Light Lamp(Transform room, Vector3 local, Color color, float range, float intensity)
        {
            var luz = new GameObject("Luz de interior").AddComponent<Light>();
            luz.transform.SetParent(room, false);
            luz.transform.localPosition = local;
            luz.type = LightType.Point;
            luz.shadows = LightShadows.None;
            luz.color = color;
            luz.range = range;
            luz.intensity = intensity;
            return luz;
        }
    }
}
