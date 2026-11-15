using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>Encuadre que propone un rig: posición, orientación, proyección y punto de interés.</summary>
    public struct CameraPose
    {
        public Vector3 Position;
        public Quaternion Rotation;
        /// <summary>Punto que debe conservar tamaño y posición durante una transición (§11.5).</summary>
        public Vector3 Focus;
        public bool Orthographic;
        public float OrthographicSize;
        public float FieldOfView;

        /// <summary>Altura del mundo visible en el plano del foco: 2·d·tan(fov/2) en perspectiva (§11.5).</summary>
        public float VisibleHeight => Orthographic
            ? OrthographicSize * 2f
            : 2f * Vector3.Distance(Position, Focus) * Mathf.Tan(FieldOfView * 0.5f * Mathf.Deg2Rad);

        public static CameraPose Perspective(Vector3 focus, Quaternion rotation, float distance, float fieldOfView) => new CameraPose
        {
            Focus = focus,
            Rotation = rotation,
            Position = focus - rotation * Vector3.forward * distance,
            FieldOfView = fieldOfView,
        };
    }
}
