using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Volumen que solicita tercera persona al entrar (§11.2). Para salir hay que superar un margen
    /// mayor que el de entrada, de modo que detenerse en un umbral no alterna TER e ISO (§11.8).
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
            Vector3 local = transform.InverseTransformPoint(point) - volume.center;
            Vector3 half = volume.size * 0.5f;
            if (withExitMargin) half += Vector3.one * exitMargin;
            return Mathf.Abs(local.x) <= half.x && Mathf.Abs(local.y) <= half.y && Mathf.Abs(local.z) <= half.z;
        }
    }
}
