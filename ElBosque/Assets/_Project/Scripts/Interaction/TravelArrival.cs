using System.Collections;
using ElBosque.Cameras;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Interaction
{
    /// <summary>Recuperación compartida de las llegadas entre dos sectores seguros.</summary>
    public static class TravelArrival
    {
        public const float MaximumWait = 4f;

        public static IEnumerator Cross(CatMotor cat, CameraDirector director, Transform destination, object owner)
        {
            if (!cat || !director || !destination) yield break;
            cat.Lock(owner);
            try
            {
                for (float t = 0; t < 1; t += Time.unscaledDeltaTime / .23f)
                {
                    director.OverlayFade = Mathf.SmoothStep(0, 1, t);
                    yield return null;
                }
                director.OverlayFade = 1;
                if (TryLanding(cat, destination, out Vector3 feet))
                {
                    cat.Teleport(feet, destination.rotation);
                    yield return Settle(cat, director, destination);
                }
                else Warn(destination, "El paso está ocupado. Puedes intentarlo otra vez desde este lado.");
                for (float t = 0; t < 1; t += Time.unscaledDeltaTime / .23f)
                {
                    director.OverlayFade = 1 - Mathf.SmoothStep(0, 1, t);
                    yield return null;
                }
            }
            finally
            {
                if (director) director.OverlayFade = 0;
                if (cat) cat.Unlock(owner);
            }
        }

        public static IEnumerator Settle(CatMotor cat, CameraDirector director, Transform destination, float waitSeconds = MaximumWait)
        {
            if (!cat || !director || !destination) yield break;
            double deadline = Time.realtimeSinceStartupAsDouble + Mathf.Clamp(waitSeconds, 0, MaximumWait);
            yield return null;
            yield return null;
            while (director && !director.IsCameraSafe && Time.realtimeSinceStartupAsDouble < deadline)
                yield return null;
            if (!cat || !director || !destination) yield break;
            bool timedOut = !director.IsCameraSafe;
            Vector3 current = cat.transform.position;
            bool safe = (current - destination.position).sqrMagnitude < 2.6f && Supported(cat, current, out _);
            if (!safe)
            {
                if (TryLanding(cat, destination, out Vector3 arrival))
                    cat.Teleport(arrival, destination.rotation);
                else
                    Warn(destination, "No hay apoyo libre junto al punto de llegada.");
            }
            if (!timedOut && safe) yield break;
            director.RestoreTravelView();
            if (timedOut) Warn(destination, "Se ha restablecido la vista desde el punto de llegada.");
        }

        static bool TryLanding(CatMotor cat, Transform marker, out Vector3 feet)
        {
            if (Supported(cat, marker.position, out feet)) return true;
            // Un acompañante puede estar ocupando el centro tras cargar una partida.
            for (int ring = 1; ring <= 4; ring++)
                for (int i = 0; i < 8; i++)
                {
                    Vector3 offset = Quaternion.Euler(0, i * 45, 0) * Vector3.forward * (ring * .32f);
                    if (Supported(cat, marker.position + offset, out feet)) return true;
                }
            feet = marker.position;
            return false;
        }

        static bool Supported(CatMotor cat, Vector3 point, out Vector3 feet)
        {
            feet = point;
            float nearest = float.PositiveInfinity;
            foreach (RaycastHit hit in Physics.RaycastAll(point + Vector3.up * .20f, Vector3.down, .64f, ~0, QueryTriggerInteraction.Ignore))
            {
                if (hit.collider.transform.IsChildOf(cat.transform) || hit.normal.y < .68f || hit.distance >= nearest) continue;
                nearest = hit.distance;
                feet = hit.point + Vector3.up * .026f;
            }
            return !float.IsPositiveInfinity(nearest) && cat.IsSpaceFree(feet);
        }

        static void Warn(Transform marker, string status)
        {
            Debug.LogWarning("Viaje · " + marker.gameObject.scene.name + "/" + marker.name + " · " + status);
            Messages.Show(status);
        }
    }
}
