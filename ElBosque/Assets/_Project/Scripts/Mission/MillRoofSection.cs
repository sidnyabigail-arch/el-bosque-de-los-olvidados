using ElBosque.Cameras;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>En el cuarto isométrico se retira el tejado para que se puedan leer la mesa y las piezas desde la entrada.</summary>
    public sealed class MillRoofSection : MonoBehaviour
    {
        [SerializeField] Transform mill;
        [SerializeField] CatMotor player;
        [SerializeField] CameraDirector director;
        [SerializeField] IsoOccluder roof;
        bool open;

        void LateUpdate()
        {
            Vector3 at = mill.InverseTransformPoint(player.transform.position);
            bool inside = at.z > 7.3f && at.z < 14.4f && Mathf.Abs(at.x) < 4.05f
                && !director.CinematicActive && director.Target == CameraDirector.Mode.Iso;
            if (inside == open) return;
            roof.SetHidden(inside);
            open = inside;
        }

        void OnDisable()
        {
            if (open && roof != null) roof.SetHidden(false);
            open = false;
        }
    }
}
