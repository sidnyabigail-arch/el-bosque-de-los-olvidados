using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Volumen que solicita tercera persona al entrar (§11.2). Para salir hay que superar un margen
    /// mayor que el de entrada, de modo que detenerse en un umbral no alterna TER e ISO (§11.8). Puede tener huecos
    /// (<see cref="cutouts"/>) donde vuelve la isométrica, con el mismo margen.
    /// </summary>
    [RequireComponent(typeof(BoxCollider))]
    public class CameraZone : MonoBehaviour
    {
        static readonly List<CameraZone> all = new List<CameraZone>();

        [SerializeField] string zoneId;
        [Tooltip("Su eje Z es la orientación base de la mirada en TER. Vacío = este objeto.")]
        [SerializeField] Transform baseForward;
        [Tooltip("Metros que hay que alejarse del volumen para volver a ISO.")]
        [SerializeField] float exitMargin = 0.6f;
        [Tooltip("Zona al aire libre (un bosque, un camino): la cámara gira sin tope, sigue el rumbo del gato y se aleja más.")]
        [SerializeField] bool openAir;
        [Tooltip("Huecos del volumen, en su espacio local, donde no hay tercera persona (el claro del mojón del sendero, que es de " +
                 "combate: allí la cámara es isométrica). Se sale al hueco con el mismo margen que al salir del volumen.")]
        [SerializeField] Bounds[] cutouts = new Bounds[0];

        BoxCollider volume;

        public static IReadOnlyList<CameraZone> All => all;
        public string ZoneId => zoneId;
        public bool OpenAir => openAir;
        public float BaseYaw => (baseForward != null ? baseForward : transform).eulerAngles.y;

        void Awake()
        {
            volume = GetComponent<BoxCollider>();
            volume.isTrigger = true;
        }

        void OnEnable() => all.Add(this);

        void OnDisable() => all.Remove(this);

        public bool Contains(Vector3 point, bool withExitMargin)
        {
            Vector3 p = transform.InverseTransformPoint(point);
            Vector3 local = p - volume.center;
            Vector3 half = volume.size * 0.5f;
            if (withExitMargin) half += Vector3.one * exitMargin;
            if (Mathf.Abs(local.x) > half.x || Mathf.Abs(local.y) > half.y || Mathf.Abs(local.z) > half.z) return false;
            if (cutouts == null) return true;
            foreach (Bounds cutout in cutouts)
            {
                // Dentro de la zona, para salir al hueco hay que entrar en él el margen de salida (no alterna en el borde).
                Vector3 inner = cutout.extents - (withExitMargin ? Vector3.one * exitMargin : Vector3.zero);
                Vector3 d = p - cutout.center;
                if (Mathf.Abs(d.x) < inner.x && Mathf.Abs(d.y) < inner.y && Mathf.Abs(d.z) < inner.z) return false;
            }
            return true;
        }
    }
}
