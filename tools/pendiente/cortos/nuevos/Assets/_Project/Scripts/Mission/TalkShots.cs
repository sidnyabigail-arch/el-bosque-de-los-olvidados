using ElBosque.Cameras;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Planos de una conversación entre el gato y otro personaje, para los cortos y para cualquier diálogo: por encima del
    /// hombro de quien escucha hacia quien habla, siempre por el mismo lado de la línea que los une (el más cercano a la
    /// cámara del juego, salvo que algo lo tape). El encuadre se ajusta a la estatura de quien habla, medida de su modelo:
    /// cabe entero entre las barras y la cara queda por encima del cuadro del diálogo.
    /// </summary>
    public static class TalkShots
    {
        public struct Axes
        {
            public Transform cat, other;
            public Vector3 catAt, otherAt, forward, right, toViewer;
            public float side, distance, catHeight, otherHeight;
            // Si el plano de quien habla quedaría tapado (o metido en lo que no se ve desde el juego): entonces, los dos.
            public bool otherBlocked, catBlocked;
        }

        /// <summary>Estatura de juego del gato hasta lo alto del cráneo (Art/Personajes/LEEME.md).</summary>
        public const float CatHeight = 0.85f;
        public const float FieldOfView = 35f;
        // Altura del mundo que se ve, en estaturas de quien habla, y a qué altura de su cuerpo se mira.
        const float Span = 1.7f, FocusAt = 0.5f;
        // Ancho de la imagen respecto a su alto (16:9), y dónde queda el centro de quien escucha: un poco fuera del cuadro.
        const float Aspect = 1.78f, ListenerAt = 1.05f;
        const float Probe = 0.12f;
        static readonly RaycastHit[] hits = new RaycastHit[12];

        /// <summary>Estatura de un personaje: lo alto de sus mallas sobre sus pies (las orejas y el pelo, un poco menos).</summary>
        public static float Height(Transform actor, float fallback)
        {
            if (actor == null) return fallback;
            float top = float.NegativeInfinity;
            foreach (Renderer renderer in actor.GetComponentsInChildren<Renderer>())
            {
                if (!(renderer is SkinnedMeshRenderer) && !(renderer is MeshRenderer)) continue;
                if (!renderer.enabled || !renderer.gameObject.activeInHierarchy) continue;
                top = Mathf.Max(top, renderer.bounds.max.y);
            }
            if (float.IsNegativeInfinity(top)) return fallback;
            float height = (top - actor.position.y) * 0.92f;
            return height > 0.3f && height < 2.5f ? height : fallback;
        }

        /// <summary>Los ejes de la conversación, quietos desde que empieza: la cámara no se balancea si alguien se gira.</summary>
        public static Axes Make(Transform cat, Transform other, Vector3 gameCamera)
        {
            var a = new Axes
            {
                cat = cat,
                other = other,
                catAt = cat.position,
                otherAt = other.position,
                catHeight = Height(cat, CatHeight),
                otherHeight = Height(other, 0.9f),
            };
            Vector3 between = Vector3.ProjectOnPlane(a.otherAt - a.catAt, Vector3.up);
            a.distance = between.magnitude;
            a.forward = a.distance > 0.05f ? between / a.distance : Flat(cat.forward);
            a.right = Vector3.Cross(Vector3.up, a.forward);
            a.side = Vector3.Dot(a.right, gameCamera - a.catAt) >= 0f ? 1f : -1f;
            a.toViewer = Flat(gameCamera - (a.catAt + a.otherAt) * 0.5f);
            if (Blocked(a, true) || Blocked(a, false))
            {
                a.side = -a.side;
                if (Blocked(a, true) && Blocked(a, false)) a.side = -a.side;
            }
            a.otherBlocked = Blocked(a, true) || Behind(a, true);
            a.catBlocked = Blocked(a, false) || Behind(a, false);
            return a;
        }

        /// <summary>
        /// El plano de quien habla. <paramref name="push"/> (0–1) lo acerca un poco, para que un plano largo no quede muerto.
        /// </summary>
        public static CameraPose Pose(Axes a, bool otherSpeaking, float push = 0f)
        {
            if (otherSpeaking ? a.otherBlocked : a.catBlocked) return TwoShot(a);
            Shot(a, otherSpeaking, push, out Vector3 position, out Vector3 focus);
            Vector3 view = focus - position;
            return CameraPose.Perspective(focus, Quaternion.LookRotation(view, Vector3.up), view.magnitude, FieldOfView);
        }

        /// <summary>
        /// Los dos a la vez, de perfil desde el mismo lado que los demás planos y un poco por detrás del gato: el encuadre
        /// cercano con que empieza una conversación (C08.03). Caben los dos enteros entre las bandas.
        /// </summary>
        public static CameraPose TwoShot(Axes a)
        {
            float tall = Mathf.Max(a.catHeight, a.otherHeight, 0.45f);
            float tan = Mathf.Tan(FieldOfView * 0.5f * Mathf.Deg2Rad);
            // Alto: el más alto con aire; ancho: lo que los separa y medio cuerpo a cada lado.
            float distance = Mathf.Max(tall * 1.9f * 0.5f / tan, (a.distance + 0.9f) * 0.5f / (tan * Aspect));
            Vector3 focus = (a.catAt + a.otherAt) * 0.5f + Vector3.up * (tall * 0.5f);
            Vector3 position = focus + a.right * (a.side * distance * 0.95f) - a.forward * (distance * 0.3f) + Vector3.up * (tall * 0.25f);
            Vector3 view = focus - position;
            return CameraPose.Perspective(focus, Quaternion.LookRotation(view, Vector3.up), view.magnitude, FieldOfView);
        }

        static void Shot(Axes a, bool otherSpeaking, float push, out Vector3 position, out Vector3 focus)
        {
            Vector3 speaker = otherSpeaking ? a.otherAt : a.catAt;
            float height = Mathf.Max(otherSpeaking ? a.otherHeight : a.catHeight, 0.45f);
            float listener = otherSpeaking ? a.catHeight : a.otherHeight;
            Vector3 toSpeaker = otherSpeaking ? a.forward : -a.forward;
            float distance = height * Span * 0.5f / Mathf.Tan(FieldOfView * 0.5f * Mathf.Deg2Rad);
            distance = Mathf.Max(distance, a.distance + 0.5f) * (1f - 0.06f * Mathf.Clamp01(push));
            // Al lado del hombro de quien escucha, lo justo para que su centro caiga en el borde del cuadro: con las cabezas
            // grandes de estos personajes, más cerca taparía media imagen. Proyectado al plano de quien habla, quien escucha
            // se aparta del centro hombro · separación / (distancia − separación).
            float halfWidth = height * Span * 0.5f * Aspect;
            float behind = Mathf.Max(distance - a.distance, 0.3f);
            float shoulder = Mathf.Clamp(ListenerAt * halfWidth * behind / Mathf.Max(a.distance, 0.3f), 0.5f, 1.6f);
            float eye = Mathf.Clamp(Mathf.Max(height, listener) * 0.95f, 0.6f, 1.8f);
            focus = speaker + Vector3.up * (height * FocusAt);
            position = speaker - toSpeaker * distance + a.right * (a.side * shoulder) + Vector3.up * eye;
        }

        /// <summary>
        /// Si la cámara de ese plano se mete muy al fondo de lo que se ve desde el juego (detrás de la pareja según la cámara
        /// del juego): los decorados están hechos para verse desde delante, y por detrás hay paredes y casas sin colisión.
        /// </summary>
        static bool Behind(Axes a, bool otherSpeaking)
        {
            Shot(a, otherSpeaking, 0f, out Vector3 camera, out _);
            Vector3 middle = (a.catAt + a.otherAt) * 0.5f;
            return Vector3.Dot(Vector3.ProjectOnPlane(camera - middle, Vector3.up), a.toViewer) < -0.9f;
        }

        static bool Blocked(Axes a, bool otherSpeaking)
        {
            Shot(a, otherSpeaking, 0f, out Vector3 camera, out Vector3 focus);
            Vector3 view = camera - focus;
            int count = Physics.SphereCastNonAlloc(focus, Probe, view.normalized, hits, view.magnitude, ~0, QueryTriggerInteraction.Ignore);
            for (int k = 0; k < count; k++)
            {
                Transform hit = hits[k].collider.transform;
                if (hit.IsChildOf(a.cat) || hit.IsChildOf(a.other)) continue;
                return true;
            }
            return false;
        }

        static Vector3 Flat(Vector3 v)
        {
            v.y = 0f;
            return v.sqrMagnitude > 1e-6f ? v.normalized : Vector3.forward;
        }
    }
}
