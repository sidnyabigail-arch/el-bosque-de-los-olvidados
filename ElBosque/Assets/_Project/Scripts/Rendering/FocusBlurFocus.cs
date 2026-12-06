using System.Collections.Generic;
using ElBosque.Cameras;
using UnityEngine;

namespace ElBosque.Rendering
{
    /// <summary>
    /// Dónde enfoca el desenfoque de maqueta y con qué perfil, cámara a cámara (lo llama <see cref="FocusBlurFeature"/>
    /// una vez por cámara y fotograma, antes de dibujar).
    ///
    /// - Si la cámara la ha colocado su <see cref="CameraDirector"/> (está donde la dejó, salvo la sacudida), enfoca el
    ///   punto que encuadra el director: el gato en ISO, el pivote de la tercera persona en TER, el objeto inspeccionado
    ///   en INS. En ISO y TER, fuera de una secuencia, la franja nítida se estira además hasta cubrir al gato: aunque el
    ///   encuadre vaya por detrás de él, el gato no se emborrona nunca. El perfil es el del modo del director.
    /// - Si la ha movido otro (el vuelo de bienvenida, un corto), o no hay director, enfoca lo que hay en el centro de la
    ///   pantalla (un rayo contra los colisionadores, suavizado) con el perfil ISO en ortográfica y el TER en perspectiva.
    ///
    /// El paso de un perfil a otro se suaviza en tiempo real (unos 0,2 s), así que las transiciones del director no dan
    /// saltos. Profundidad = distancia a lo largo de la vista, la misma que reconstruye el sombreador.
    /// </summary>
    public static class FocusBlurFocus
    {
        /// <summary>Lo que se decidió para una cámara en un fotograma (lo leen las pruebas).</summary>
        public struct Frame
        {
            public int FrameCount;
            /// <summary>Profundidad (m) por delante de la cual empieza el desenfoque del primer término.</summary>
            public float NearStart;
            /// <summary>Profundidad (m) por detrás de la cual empieza el desenfoque del fondo.</summary>
            public float FarStart;
            /// <summary>Profundidad del punto enfocado.</summary>
            public float FocusDepth;
            /// <summary>Profundidad del centro del gato, o NaN si no se tiene en cuenta.</summary>
            public float SubjectDepth;
            /// <summary>Pesos de los perfiles: x = ISO, y = TER, z = INS.</summary>
            public Vector3 Weights;
            /// <summary>El foco lo dio el director (si no, el rayo del centro de la pantalla).</summary>
            public bool FromDirector;
            public FocusBlurProfile Profile;
        }

        /// <summary>Altura del centro del gato sobre sus pies, y medio grosor que se mantiene nítido a su alrededor.</summary>
        const float SubjectHeight = 0.4f;
        const float SubjectRadius = 0.6f;
        /// <summary>Si la cámara está más lejos que esto del encuadre del director, la ha movido otro.</summary>
        const float OwnPoseTolerance = 1f;
        const float ProfileSeconds = 0.18f;
        const float RaySeconds = 0.25f;
        const float DefaultRayDepth = 12f;

        sealed class State
        {
            public int frame = -1;
            public bool initialized;
            /// <summary>Tiempo real del último avance: si la feature estuvo parada (intensidad 0, apagada), se recupera de golpe.</summary>
            public float time;
            public Vector3 weights;
            public bool rayValid;
            public float rayDepth = DefaultRayDepth;
            public Frame last;
        }

        static readonly Dictionary<Camera, State> states = new Dictionary<Camera, State>();

        /// <summary>Lo último que se decidió para la cámara del juego (la que tiene director), para las pruebas.</summary>
        public static Frame Last { get; private set; }

        /// <summary>
        /// Foco y perfil de <paramref name="camera"/> en este fotograma. Se puede llamar varias veces en el mismo fotograma
        /// (capturas con Camera.Render): el suavizado solo avanza una vez.
        /// </summary>
        public static Frame Resolve(Camera camera, FocusBlur settings)
        {
            if (!states.TryGetValue(camera, out State state))
            {
                // Cámaras de usar y tirar (capturas, previsualizaciones): no se acumulan.
                if (states.Count >= 16) states.Clear();
                state = new State();
                states.Add(camera, state);
            }

            int now = Time.frameCount;
            bool advance = state.frame != now;
            state.frame = now;
            // En tiempo real (sigue a la cámara también en pausa y en las paradas de golpe) y contado desde el último
            // avance, no desde el fotograma anterior: con la feature parada un rato no queda arrastrando un perfil viejo.
            float dt = 0f;
            if (advance)
            {
                dt = Application.isPlaying && state.initialized ? Mathf.Max(0f, Time.unscaledTime - state.time) : 0f;
                state.time = Time.unscaledTime;
            }

            Matrix4x4 view = camera.worldToCameraMatrix;
            Vector3 position = camera.transform.position;
            CameraDirector director = camera.TryGetComponent(out CameraDirector found) && found.isActiveAndEnabled ? found : null;
            CameraPose pose = default;
            bool own = director != null && Application.isPlaying;
            if (own)
            {
                pose = director.AppliedPose;
                own = (position - pose.Position).sqrMagnitude < OwnPoseTolerance * OwnPoseTolerance;
            }

            var frame = new Frame { FrameCount = now, SubjectDepth = float.NaN, FromDirector = own };
            Vector3 target;
            float nearest, farthest;
            if (own)
            {
                CameraDirector.Mode mode = director.Target;
                target = mode == CameraDirector.Mode.Ins ? new Vector3(0f, 0f, 1f) : mode == CameraDirector.Mode.Ter ? new Vector3(0f, 1f, 0f) : new Vector3(1f, 0f, 0f);
                frame.FocusDepth = Depth(view, pose.Focus);
                nearest = farthest = frame.FocusDepth;
                Transform subject = director.Subject;
                if (mode != CameraDirector.Mode.Ins && !director.CinematicActive && subject != null)
                {
                    frame.SubjectDepth = Depth(view, subject.position + Vector3.up * SubjectHeight);
                    nearest = Mathf.Min(nearest, frame.SubjectDepth - SubjectRadius);
                    farthest = Mathf.Max(farthest, frame.SubjectDepth + SubjectRadius);
                }
            }
            else
            {
                target = camera.orthographic ? new Vector3(1f, 0f, 0f) : new Vector3(0f, 1f, 0f);
                if (advance) UpdateRay(camera, view, state, dt);
                frame.FocusDepth = state.rayDepth;
                nearest = farthest = state.rayDepth;
            }

            if (advance)
            {
                float k = state.initialized && dt > 0f ? 1f - Mathf.Exp(-dt / ProfileSeconds) : 1f;
                state.weights = Vector3.Lerp(state.weights, target, k);
                state.initialized = true;
            }
            frame.Weights = state.weights;
            frame.Profile = settings.Blend(state.weights);
            frame.NearStart = nearest - frame.Profile.NearSharp;
            frame.FarStart = farthest + frame.Profile.FarSharp;
            state.last = frame;
            if (director != null) Last = frame;
            return frame;
        }

        /// <summary>Profundidad de un punto a lo largo de la vista (la vista de Unity mira hacia −z).</summary>
        public static float Depth(Matrix4x4 worldToCamera, Vector3 point) => -worldToCamera.MultiplyPoint3x4(point).z;

        /// <summary>Lo que hay en el centro de la pantalla, con un suavizado corto para que un corte de plano no dé un salto seco.</summary>
        static void UpdateRay(Camera camera, Matrix4x4 view, State state, float dt)
        {
            Ray ray = camera.ViewportPointToRay(new Vector3(0.5f, 0.5f, 0f));
            if (!Physics.Raycast(ray, out RaycastHit hit, camera.farClipPlane, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)) return;
            float depth = Mathf.Max(camera.nearClipPlane, Depth(view, hit.point));
            float k = state.rayValid && dt > 0f ? 1f - Mathf.Exp(-dt / RaySeconds) : 1f;
            state.rayDepth = Mathf.Lerp(state.rayDepth, depth, k);
            state.rayValid = true;
        }
    }
}
