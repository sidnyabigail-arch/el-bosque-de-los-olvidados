using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Decorado que solo existe para la cámara en tercera persona (un telón de árboles, niebla en un vano): se
    /// enciende al entrar en TER y se apaga en isométrica y en las cinemáticas, donde desde arriba se vería falso.
    /// </summary>
    public class VisibleInThirdPerson : MonoBehaviour
    {
        [SerializeField] CameraDirector director;
        bool shown = true;

        void LateUpdate()
        {
            bool want = director.Target == CameraDirector.Mode.Ter && !director.CinematicActive;
            if (want == shown) return;
            shown = want;
            foreach (Transform child in transform) child.gameObject.SetActive(want);
        }
    }
}
