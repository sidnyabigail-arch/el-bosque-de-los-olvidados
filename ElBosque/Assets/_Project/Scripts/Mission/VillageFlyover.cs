using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.Mission
{
    /// <summary>
    /// Bienvenida a la aldea (C01.04): la primera vez que el gato cruza el arco, la pantalla se funde a negro, el gato
    /// pasa a su sitio en el camino (sin que se vea) y la cámara recorre el pueblo como un dron: vuelo continuo hacia
    /// delante por una curva suave, mirando hacia donde va y anticipando los giros, con un leve alabeo al virar, y
    /// mirando a un detalle cuando se acerca a él. Lleva el rótulo de bienvenida y uno pequeño por lugar. Mientras vuela,
    /// la cámara tiene cielo (un degradado con los colores de la hora); el fondo de penumbra del bosque vuelve al acabar.
    /// Acaba bajando hacia el gato y fundiéndose con la isométrica, proyección incluida (la misma mezcla que usa el
    /// director): el último fotograma del vuelo es el primero de juego. Se puede omitir con Confirmar o Cancelar:
    /// entonces llega a ese mismo encuadre, más deprisa.
    /// Toma la cámara después del director (que sigue calculando su encuadre) y se la devuelve al acabar.
    /// </summary>
    [RequireComponent(typeof(BoxCollider))]
    [DefaultExecutionOrder(1000)]
    public class VillageFlyover : MonoBehaviour
    {
        /// <summary>Punto del recorrido: por dónde pasa la cámara, en qué segundo y cómo mira.</summary>
        [System.Serializable]
        public struct Waypoint
        {
            public Vector3 position;
            [Tooltip("Detalle al que mira la cámara cuando «aim» es mayor que 0.")]
            public Vector3 lookAt;
            [Tooltip("Segundo del vuelo (contado desde que se ve la imagen) en que la cámara pasa por aquí.")]
            public float time;
            [Tooltip("0 = mira hacia donde va, como un dron; 1 = mira el detalle «lookAt».")]
            [Range(0f, 1f)] public float aim;
            [Tooltip("Campo visual vertical, en grados.")]
            public float fieldOfView;
            [Tooltip("Grados que baja la mirada respecto a la dirección de avance.")]
            public float tilt;
        }

        /// <summary>Rótulo pequeño de lugar mientras la cámara pasa por un hito.</summary>
        [System.Serializable]
        public struct Caption
        {
            public string text;
            public float from;
            public float to;
        }

        /// <summary>Encuadre del vuelo en un instante, sin mezclar con la isométrica (para revisarlo en el editor).</summary>
        public struct Frame
        {
            public CameraPose pose;
            public float roll;
        }

        enum Phase { Waiting, FadeOut, Flight, Skip, Done }

        [SerializeField] string eventId = "bienvenida_valdara";
        [SerializeField] CameraDirector director;
        [SerializeField] CatMotor player;
        [SerializeField] PlayerInputReader input;

        [Header("Recorrido")]
        [SerializeField] Waypoint[] waypoints = new Waypoint[0];
        [Tooltip("Duración del vuelo: en este segundo la vista ya es la isométrica.")]
        [SerializeField] float seconds = 22f;
        [Tooltip("Segundos finales en los que el vuelo se funde con la isométrica, proyección incluida.")]
        [SerializeField] float settleSeconds = 2f;
        [Tooltip("Último encuadre en perspectiva, mirando al gato: rumbo, inclinación, distancia y campo visual.")]
        [SerializeField] float approachYaw = 35f;
        [SerializeField] float approachPitch = 38f;
        [SerializeField] float approachDistance = 36f;
        [SerializeField] float approachFieldOfView = 34f;
        [Tooltip("Distancia máxima del foco en la mezcla final: un hito lejano no arrastra la cámara.")]
        [SerializeField] float maxFocusDistance = 40f;
        [SerializeField] float farClip = 400f;

        [Header("Vuelo de dron")]
        [Tooltip("Segundos que mira por delante en la curva: la cámara anticipa los giros.")]
        [SerializeField] float lookAhead = 0.75f;
        [Tooltip("Alabeo máximo al virar, en grados.")]
        [SerializeField] float maxBank = 5f;
        [Tooltip("Aceleración lateral (m/s²) que da unos tres cuartos del alabeo máximo.")]
        [SerializeField] float bankAcceleration = 6f;
        [Tooltip("Distancia del foco cuando mira hacia donde va (solo cuenta para la mezcla con la isométrica y para omitir).")]
        [SerializeField] float travelFocus = 16f;

        [Header("Cielo durante el vuelo")]
        [Tooltip("Material de cielo panorámico (Skybox/Panoramic). Se le pone un degradado con los colores ambientales de la hora.")]
        [SerializeField] Material skyMaterial;

        [Header("Gato")]
        [Tooltip("Donde queda el gato al acabar. Se le lleva con la pantalla en negro, antes del vuelo.")]
        [SerializeField] Vector3 landing;
        [SerializeField] float landingYaw;

        [Header("Fundidos y omitir")]
        [SerializeField] float fadeOutSeconds = 0.4f;
        [SerializeField] float fadeInSeconds = 0.8f;
        [Tooltip("Al omitir, segundos que tarda en llegar a la isométrica.")]
        [SerializeField] float skipSeconds = 1.4f;

        [Header("Rótulos")]
        [SerializeField] Font titleFont;
        [SerializeField] Font smallCapsFont;
        [SerializeField] Font italicFont;
        [SerializeField] string welcome = "bienvenido a";
        [SerializeField] string title = "VALDARA";
        [SerializeField] string subtitle = "La aldea del bosque";
        [SerializeField] float titleFrom = 0.8f;
        [SerializeField] float titleTo = 4.4f;
        [SerializeField] Caption[] places = new Caption[0];

        Camera cam;
        float isoFar;
        Phase phase;
        bool inside;
        float time;
        float skipTime;
        float skipRoll;
        CameraPose skipFrom;
        CameraPose placed;
        float placedRoll;
        Overlay overlay;

        // Puntos del recorrido; el último es el acercamiento al gato y se recalcula cada fotograma.
        Vector3[] positions;
        Vector3[] velocities;
        Vector3[] looks;
        float[] times, aims, fovs, tilts;

        // Cielo del vuelo.
        Material skyInstance;
        Texture2D skyTexture;
        Material savedSkybox;
        CameraClearFlags savedClearFlags;
        bool skyOn;

        public bool IsPlaying => phase == Phase.FadeOut || phase == Phase.Flight || phase == Phase.Skip;
        /// <summary>Segundos de vuelo transcurridos (las pruebas sincronizan sus capturas con esto).</summary>
        public float FlightTime => phase == Phase.Flight || phase == Phase.Skip ? time : 0f;
        public float Seconds => seconds;
        public float SettleSeconds => settleSeconds;
        public Vector3 Landing => landing;
        public Material SkyMaterial => skyMaterial;

        void Awake() => GetComponent<BoxCollider>().isTrigger = true;

        void OnTriggerEnter(Collider other)
        {
            if (other.GetComponentInParent<CatMotor>() == player) inside = true;
        }

        void OnTriggerExit(Collider other)
        {
            if (other.GetComponentInParent<CatMotor>() == player) inside = false;
        }

        void LateUpdate()
        {
            // Un tirón de carga no se salta medio recorrido.
            float dt = Mathf.Min(Time.deltaTime, 0.05f);
            switch (phase)
            {
                case Phase.Waiting:
                    // Espera a que la cámara termine de volver a la isométrica y a que no haya combate: no se pisa nada.
                    if (!inside || waypoints.Length < 1 || GameState.IsConsumed(eventId)) return;
                    if (!director.IsCameraSafe || director.Target != CameraDirector.Mode.Iso || director.CombatActive || director.CinematicActive || Cinematics.Playing) return;
                    Begin();
                    return;

                case Phase.FadeOut:
                    // La cámara sigue siendo la del juego mientras se oscurece.
                    time += dt;
                    overlay.Shade = Mathf.Clamp01(time / fadeOutSeconds);
                    if (time < fadeOutSeconds) return;
                    // Con la pantalla en negro: el gato a su sitio, el cielo del vuelo y empieza el recorrido.
                    player.Teleport(landing, Quaternion.Euler(0f, landingYaw, 0f));
                    BuildKeys();
                    SkyOn();
                    phase = Phase.Flight;
                    time = 0f;
                    Fly(0f);
                    overlay.Shade = 1f;
                    return;

                case Phase.Flight:
                    time += dt;
                    if (time >= seconds)
                    {
                        Finish();
                        return;
                    }
                    // Omitir no corta: lleva al mismo final por el camino corto. En la mezcla final ya no hace falta, y
                    // el HUD deja de ofrecerlo.
                    bool settling = time >= seconds - settleSeconds;
                    Cinematics.SkipUnavailable = settling;
                    if (time > 0.3f && !settling && (input.ConfirmPressedThisFrame || input.CancelPressedThisFrame))
                    {
                        phase = Phase.Skip;
                        skipTime = 0f;
                        skipFrom = SkipStart();
                        skipRoll = placedRoll;
                        Cinematics.SkipUnavailable = true;
                        Skip();
                        return;
                    }
                    Fly(time);
                    overlay.Tick(time, 1f);
                    overlay.Shade = 1f - Mathf.Clamp01(time / fadeInSeconds);
                    return;

                case Phase.Skip:
                    time += dt;
                    skipTime += dt;
                    if (skipTime >= skipSeconds)
                    {
                        Finish();
                        return;
                    }
                    Skip();
                    return;
            }
        }

        void Skip()
        {
            float s = Mathf.SmoothStep(0f, 1f, skipTime / skipSeconds);
            CameraPose pose = director.Blend(skipFrom, 0f, director.IsoPose, 1f, s, out float mix);
            // El alabeo que llevaba se endereza en el primer tercio: sin salto de horizonte.
            Place(pose, mix, skipRoll * (1f - Mathf.SmoothStep(0f, 1f, skipTime / (skipSeconds * 0.35f))));
            overlay.Tick(time, 1f - Mathf.Clamp01(skipTime / 0.35f));
            overlay.Shade = 1f - Mathf.Clamp01(time / fadeInSeconds);
        }

        void Begin()
        {
            GameState.TryConsume(eventId);
            phase = Phase.FadeOut;
            time = 0f;
            cam = Camera.main;
            // El director acaba de poner la isométrica: su plano lejano es el del juego.
            isoFar = cam.farClipPlane;
            Cinematics.Playing = true;
            Cinematics.SkipUnavailable = false;
            director.CinematicActive = true;
            player.Lock(this);
            input.SetContext(InputContext.Cinematic);
            if (overlay == null)
            {
                VisualElement root = FindAnyObjectByType<HudView>().GetComponent<UIDocument>().rootVisualElement;
                overlay = new Overlay(root, titleFont, smallCapsFont, italicFont, welcome, title, subtitle, titleFrom, titleTo, places);
            }
            overlay.Show();
        }

        /// <summary>Último fotograma: exactamente la isométrica que el director pondrá en el siguiente.</summary>
        void Finish()
        {
            CameraPose pose = director.IsoPose;
            cam.transform.SetPositionAndRotation(pose.Position, pose.Rotation);
            cam.ResetProjectionMatrix();
            cam.orthographic = true;
            cam.orthographicSize = pose.OrthographicSize;
            cam.farClipPlane = isoFar;
            End();
        }

        void End()
        {
            phase = Phase.Done;
            overlay?.Hide();
            // La isométrica mira al suelo: el fondo no se ve y devolverle la penumbra no se nota.
            SkyOff();
            Cinematics.Playing = false;
            Cinematics.SkipUnavailable = false;
            director.CinematicActive = false;
            player.Unlock(this);
            input.SetContext(InputContext.Exploration);
        }

        void OnDisable()
        {
            if (IsPlaying) End();
        }

        void OnDestroy()
        {
            if (skyInstance != null) Destroy(skyInstance);
            if (skyTexture != null) Destroy(skyTexture);
        }

        // ---------- recorrido ----------

        /// <summary>Encuadre del vuelo en el segundo <paramref name="t"/>; al final, mezclado con la isométrica.</summary>
        void Fly(float t)
        {
            UpdateApproach(director.IsoPose.Focus);
            Frame frame = Sample(t);
            float settleFrom = seconds - settleSeconds;
            if (t <= settleFrom)
            {
                Place(frame.pose, 0f, frame.roll);
                return;
            }
            float s = Mathf.SmoothStep(0f, 1f, (t - settleFrom) / settleSeconds);
            Place(director.Blend(frame.pose, 0f, director.IsoPose, 1f, s, out float mix), mix, 0f);
        }

        void BuildKeys()
        {
            int n = waypoints.Length + 1;
            positions = new Vector3[n];
            velocities = new Vector3[n];
            looks = new Vector3[n];
            times = new float[n];
            aims = new float[n];
            fovs = new float[n];
            tilts = new float[n];
            for (int i = 0; i < waypoints.Length; i++)
            {
                Waypoint w = waypoints[i];
                positions[i] = w.position;
                looks[i] = w.lookAt;
                times[i] = w.time;
                aims[i] = w.aim;
                fovs[i] = w.fieldOfView > 1f ? w.fieldOfView : 48f;
                tilts[i] = w.tilt;
            }
        }

        /// <summary>
        /// Último punto: mira al foco de la isométrica (el gato) desde arriba, quieto. Se recalcula cada fotograma porque
        /// el foco del rig termina de alcanzar al gato después de llevarlo a su sitio.
        /// </summary>
        void UpdateApproach(Vector3 focus)
        {
            int last = positions.Length - 1;
            Quaternion rotation = Quaternion.Euler(approachPitch, approachYaw, 0f);
            positions[last] = focus - rotation * Vector3.forward * approachDistance;
            looks[last] = focus;
            times[last] = seconds;
            aims[last] = 1f;
            fovs[last] = approachFieldOfView;
            tilts[last] = 0f;
            // En cada punto, la dirección de la parábola por él y sus vecinos (Bessel: sin bucles aunque los tramos duren
            // distinto) con la rapidez media de los dos tramos: así la rapidez no se hunde en las curvas ni se dispara
            // a mitad de tramo. Empieza ya volando y acaba parada.
            velocities[0] = last > 0 ? (positions[1] - positions[0]) / Mathf.Max(times[1] - times[0], 1e-3f) : Vector3.zero;
            for (int i = 1; i < last; i++)
            {
                float h0 = Mathf.Max(times[i] - times[i - 1], 1e-3f), h1 = Mathf.Max(times[i + 1] - times[i], 1e-3f);
                Vector3 d0 = (positions[i] - positions[i - 1]) / h0, d1 = (positions[i + 1] - positions[i]) / h1;
                Vector3 direction = (d0 * h1 + d1 * h0) / (h0 + h1);
                float speed = (d0.magnitude + d1.magnitude) * 0.5f;
                velocities[i] = direction.sqrMagnitude > 1e-6f ? direction.normalized * speed : Vector3.zero;
            }
            velocities[last] = Vector3.zero;
        }

        int Segment(float t)
        {
            int i = 0;
            while (i < times.Length - 2 && t > times[i + 1]) i++;
            return i;
        }

        Vector3 PositionAt(float t)
        {
            int last = times.Length - 1;
            if (t <= times[0]) return positions[0] + velocities[0] * (t - times[0]);
            if (t >= times[last]) return positions[last];
            int i = Segment(t);
            float h = Mathf.Max(times[i + 1] - times[i], 1e-3f), u = Mathf.Clamp01((t - times[i]) / h);
            float u2 = u * u, u3 = u2 * u;
            return (2f * u3 - 3f * u2 + 1f) * positions[i] + (u3 - 2f * u2 + u) * h * velocities[i]
                + (-2f * u3 + 3f * u2) * positions[i + 1] + (u3 - u2) * h * velocities[i + 1];
        }

        /// <summary>Valor de un punto a otro con arranque y frenado suaves (mirada, campo visual e inclinación).</summary>
        float Ease(float[] values, float t)
        {
            int last = times.Length - 1;
            if (t <= times[0]) return values[0];
            if (t >= times[last]) return values[last];
            int i = Segment(t);
            float u = Mathf.Clamp01((t - times[i]) / Mathf.Max(times[i + 1] - times[i], 1e-3f));
            return Mathf.Lerp(values[i], values[i + 1], u * u * (3f - 2f * u));
        }

        Vector3 EaseLook(float t)
        {
            int last = times.Length - 1;
            if (t <= times[0]) return looks[0];
            if (t >= times[last]) return looks[last];
            int i = Segment(t);
            float u = Mathf.Clamp01((t - times[i]) / Mathf.Max(times[i + 1] - times[i], 1e-3f));
            return Vector3.Lerp(looks[i], looks[i + 1], u * u * (3f - 2f * u));
        }

        /// <summary>
        /// Encuadre en el segundo <paramref name="t"/>: posición en la curva; mirada hacia el punto de la curva que viene
        /// (anticipa los giros), bajada por la inclinación del punto y llevada hacia el detalle según «aim»; alabeo
        /// según la aceleración lateral, que se endereza antes de la mezcla final.
        /// </summary>
        Frame Sample(float t)
        {
            Vector3 p = PositionAt(t);
            Vector3 ahead = PositionAt(t + lookAhead) - p;
            if (ahead.sqrMagnitude < 0.01f) ahead = p - PositionAt(t - lookAhead);
            if (ahead.sqrMagnitude < 0.01f) ahead = EaseLook(t) - p;
            float heading = Mathf.Atan2(ahead.x, ahead.z) * Mathf.Rad2Deg;
            float climb = -Mathf.Atan2(ahead.y, new Vector2(ahead.x, ahead.z).magnitude) * Mathf.Rad2Deg;
            float pitch = Mathf.Clamp(climb + Ease(tilts, t), -20f, 80f);
            Vector3 travel = Quaternion.Euler(pitch, heading, 0f) * Vector3.forward;

            Vector3 look = EaseLook(t);
            Vector3 toLook = look - p;
            float aim = Ease(aims, t);
            Vector3 forward = toLook.sqrMagnitude > 0.01f ? Vector3.Slerp(travel, toLook.normalized, aim) : travel;
            Quaternion rotation = Quaternion.LookRotation(forward, Vector3.up);

            // Alabeo: un dron se inclina hacia el lado al que gira, en proporción a la aceleración lateral, media de
            // un segundo alrededor (sin vaivenes en las curvas cortas). Se endereza antes de la mezcla final.
            Vector3 right = Vector3.Cross(Vector3.up, new Vector3(forward.x, 0f, forward.z)).normalized;
            float lateral = 0f;
            for (int k = -2; k <= 2; k++)
            {
                float c = t + k * 0.15f;
                const float e = 0.4f;
                lateral += Vector3.Dot(PositionAt(c + e) - 2f * PositionAt(c) + PositionAt(c - e), right) / (e * e);
            }
            lateral /= 5f;
            float settleFrom = seconds - settleSeconds;
            float straighten = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(settleFrom - 1.5f, settleFrom, t));
            float roll = -maxBank * (float)System.Math.Tanh(lateral / Mathf.Max(bankAcceleration, 0.1f)) * straighten;

            float focus = Mathf.Lerp(travelFocus, Mathf.Clamp(toLook.magnitude, 4f, maxFocusDistance), aim);
            return new Frame { pose = CameraPose.Perspective(p + forward * focus, rotation, focus, Ease(fovs, t)), roll = roll };
        }

        /// <summary>
        /// Encuadre del vuelo en el segundo <paramref name="t"/> sin la mezcla final, para revisarlo en el editor sin
        /// entrar en Play. <paramref name="isoFocus"/> es el foco de la isométrica al acabar (el gato).
        /// </summary>
        public Frame Preview(float t, Vector3 isoFocus)
        {
            BuildKeys();
            UpdateApproach(isoFocus);
            return Sample(t);
        }

        /// <summary>
        /// Al omitir, el último encuadre del vuelo (la cámara ya la ha movido el director en este fotograma) con el foco
        /// a la profundidad del gato, o justo delante si el gato queda detrás.
        /// </summary>
        CameraPose SkipStart()
        {
            Vector3 forward = placed.Rotation * Vector3.forward;
            float depth = Mathf.Clamp(Vector3.Dot(director.IsoPose.Focus - placed.Position, forward), 8f, maxFocusDistance);
            return CameraPose.Perspective(placed.Position + forward * depth, Quaternion.LookRotation(forward, Vector3.up), depth, placed.FieldOfView);
        }

        /// <summary>Coloca la cámara. orthoMix: 0 = perspectiva, 1 = ortográfica (igual que el director).</summary>
        void Place(CameraPose pose, float orthoMix, float roll)
        {
            // La interpolación esférica de la mezcla inclina el horizonte (hasta 1° al omitir desde lejos): se conserva
            // la dirección de la mirada sin alabeo y se añade solo el del vuelo. Ni la posición ni el final cambian (la
            // isométrica no tiene alabeo).
            pose.Rotation = Quaternion.LookRotation(pose.Rotation * Vector3.forward, Vector3.up) * Quaternion.Euler(0f, 0f, roll);
            placed = pose;
            placedRoll = roll;
            cam.transform.SetPositionAndRotation(pose.Position, pose.Rotation);
            cam.farClipPlane = farClip;
            if (orthoMix >= 1f)
            {
                cam.ResetProjectionMatrix();
                cam.orthographic = true;
                cam.orthographicSize = pose.OrthographicSize;
                return;
            }
            cam.orthographic = false;
            cam.fieldOfView = pose.FieldOfView;
            if (orthoMix <= 0f)
            {
                cam.ResetProjectionMatrix();
                return;
            }
            // Ortográfica del mismo encuadre en el foco: el plano del foco no cambia al mezclar.
            float size = pose.OrthographicSize;
            Matrix4x4 ortho = Matrix4x4.Ortho(-size * cam.aspect, size * cam.aspect, -size, size, cam.nearClipPlane, cam.farClipPlane);
            Matrix4x4 perspective = Matrix4x4.Perspective(pose.FieldOfView, cam.aspect, cam.nearClipPlane, cam.farClipPlane);
            var mixed = new Matrix4x4();
            for (int i = 0; i < 16; i++) mixed[i] = Mathf.Lerp(perspective[i], ortho[i], orthoMix);
            cam.projectionMatrix = mixed;
        }

        // ---------- cielo ----------

        /// <summary>
        /// Cielo del vuelo: la cámara de Valdara tiene de fondo la penumbra del bosque, que en los planos que asoman
        /// al horizonte se vería como un vacío. Mientras vuela, el fondo es un degradado con los colores ambientales de
        /// la hora (cénit, horizonte claro y una bruma por debajo). Se quita al acabar, cuando la isométrica ya no ve fondo.
        /// </summary>
        void SkyOn()
        {
            if (skyOn || skyMaterial == null) return;
            if (skyInstance == null) skyInstance = new Material(skyMaterial) { name = skyMaterial.name + " (vuelo)" };
            skyTexture = SkyGradient(skyTexture);
            skyInstance.SetTexture("_MainTex", skyTexture);
            savedSkybox = RenderSettings.skybox;
            savedClearFlags = cam.clearFlags;
            RenderSettings.skybox = skyInstance;
            cam.clearFlags = CameraClearFlags.Skybox;
            skyOn = true;
        }

        void SkyOff()
        {
            if (!skyOn) return;
            RenderSettings.skybox = savedSkybox;
            if (cam != null) cam.clearFlags = savedClearFlags;
            skyOn = false;
        }

        /// <summary>Panorámica de 4 × 256 (latitud de abajo arriba) con los colores ambientales de la hora.</summary>
        public static Texture2D SkyGradient(Texture2D reuse = null)
        {
            const int w = 4, h = 256;
            Texture2D texture = reuse != null ? reuse : new Texture2D(w, h, TextureFormat.RGBA32, false, false)
            {
                name = "Cielo del vuelo", wrapModeU = TextureWrapMode.Repeat, wrapModeV = TextureWrapMode.Clamp,
                filterMode = FilterMode.Bilinear, hideFlags = HideFlags.DontSave,
            };
            Color sky = RenderSettings.ambientSkyColor, equator = RenderSettings.ambientEquatorColor, ground = RenderSettings.ambientGroundColor;
            Color zenith = sky * 1.12f;
            Color horizon = Color.Lerp(sky, equator, 0.62f) * 1.45f;
            Color haze = Color.Lerp(Color.Lerp(sky, equator, 0.5f), ground, 0.35f) * 0.95f;
            var pixels = new Color[w * h];
            for (int y = 0; y < h; y++)
            {
                float elevation = ((y + 0.5f) / h * 2f - 1f) * 90f;
                Color c = elevation >= 0f
                    ? Color.Lerp(horizon, zenith, Mathf.Pow(Mathf.Clamp01(elevation / 70f), 0.6f))
                    : Color.Lerp(horizon, haze, Mathf.SmoothStep(0f, 1f, -elevation / 14f));
                c.r = Mathf.Clamp01(c.r);
                c.g = Mathf.Clamp01(c.g);
                c.b = Mathf.Clamp01(c.b);
                c.a = 1f;
                for (int x = 0; x < w; x++) pixels[y * w + x] = c;
            }
            texture.SetPixels(pixels);
            texture.Apply(false);
            return texture;
        }

        // ---------- rótulos ----------

        /// <summary>
        /// Telón negro de los fundidos, el rótulo de bienvenida (versalitas, nombre, filete con rombo y subtítulo, sobre
        /// un halo oscuro que lo hace legible encima de cualquier fondo) y el rótulo pequeño de lugar, abajo a la izquierda.
        /// </summary>
        sealed class Overlay
        {
            static readonly Color Cream = new Color(0.99f, 0.95f, 0.86f);
            static readonly Color Gold = new Color(0.97f, 0.86f, 0.6f);
            static readonly Color Halo = new Color(0.02f, 0.03f, 0.03f, 0.78f);
            static readonly TextShadow Shadow = new TextShadow { offset = new Vector2(0f, 2f), blurRadius = 6f, color = new Color(0f, 0f, 0f, 1f) };
            // El subtítulo es fino (itálica): sombra más ancha y contorno más grueso para que no se pierda sobre el empedrado.
            static readonly TextShadow SubtitleShadow = new TextShadow { offset = new Vector2(0f, 2f), blurRadius = 10f, color = new Color(0f, 0f, 0f, 1f) };
            static Texture2D glow;

            readonly VisualElement root;
            readonly VisualElement shade;
            readonly VisualElement titleBlock;
            readonly VisualElement titleHalo;
            readonly Label welcomeLabel, titleLabel, subtitleLabel;
            readonly VisualElement subtitleHalo;
            readonly VisualElement rule;
            readonly VisualElement placeBlock;
            readonly VisualElement placeRule;
            readonly Label placeLabel;
            readonly float titleFrom, titleTo;
            readonly Caption[] places;

            public Overlay(VisualElement parent, Font titleFont, Font smallCaps, Font italic, string welcome, string title, string subtitle,
                float titleFrom, float titleTo, Caption[] places)
            {
                this.titleFrom = titleFrom;
                this.titleTo = titleTo;
                this.places = places;

                root = Fill(new VisualElement { name = "bienvenida" });
                parent.Add(root);

                titleBlock = new VisualElement { pickingMode = PickingMode.Ignore };
                titleBlock.style.position = Position.Absolute;
                titleBlock.style.left = 0f;
                titleBlock.style.right = 0f;
                titleBlock.style.top = Length.Percent(7f);
                titleBlock.style.alignItems = Align.Center;
                root.Add(titleBlock);
                var halo = titleHalo = Glow(new VisualElement { pickingMode = PickingMode.Ignore });
                halo.style.alignItems = Align.Center;
                halo.style.paddingLeft = halo.style.paddingRight = 220f;
                halo.style.paddingTop = 70f;
                // Más halo por debajo: el subtítulo queda dentro de la parte opaca, no en el borde difuso.
                halo.style.paddingBottom = 104f;
                titleBlock.Add(halo);

                welcomeLabel = Text(welcome, smallCaps, 38, Gold, 12f);
                halo.Add(welcomeLabel);
                titleLabel = Text(title, titleFont, 136, Cream, 12f);
                titleLabel.style.marginTop = -6f;
                titleLabel.style.marginBottom = -4f;
                halo.Add(titleLabel);
                rule = Ornament(220f, 10f, true);
                rule.style.marginTop = 4f;
                rule.style.marginBottom = 12f;
                halo.Add(rule);
                subtitleLabel = Text(subtitle, italic, 44, Cream, 1.5f);
                subtitleLabel.style.unityTextOutlineWidth = 1.6f;
                subtitleLabel.style.unityTextOutlineColor = new Color(0.03f, 0.02f, 0.02f, 0.95f);
                subtitleLabel.style.textShadow = SubtitleShadow;
                // Un halo propio bajo el subtítulo: cae en el borde del grande, donde el empedrado claro lo comía.
                subtitleHalo = Glow(new VisualElement { pickingMode = PickingMode.Ignore });
                subtitleHalo.style.paddingLeft = subtitleHalo.style.paddingRight = 80f;
                subtitleHalo.style.paddingTop = 16f;
                subtitleHalo.style.paddingBottom = 20f;
                subtitleHalo.style.marginTop = -16f;
                subtitleHalo.style.marginBottom = -20f;
                subtitleHalo.Add(subtitleLabel);
                halo.Add(subtitleHalo);

                placeBlock = Glow(new VisualElement { pickingMode = PickingMode.Ignore });
                placeBlock.style.position = Position.Absolute;
                placeBlock.style.left = Length.Percent(3f);
                placeBlock.style.bottom = Length.Percent(10f);
                placeBlock.style.paddingLeft = 64f;
                placeBlock.style.paddingRight = 120f;
                placeBlock.style.paddingTop = 30f;
                placeBlock.style.paddingBottom = 34f;
                placeBlock.style.alignItems = Align.FlexStart;
                root.Add(placeBlock);
                placeRule = Ornament(120f, 8f, false);
                placeRule.style.marginBottom = 6f;
                placeRule.style.marginLeft = 2f;
                placeBlock.Add(placeRule);
                placeLabel = Text("", smallCaps, 48, Cream, 4f);
                placeLabel.style.unityTextOutlineWidth = 0.9f;
                placeBlock.Add(placeLabel);

                shade = Fill(new VisualElement());
                shade.style.backgroundColor = Color.black;
                root.Add(shade);
                Hide();
            }

            public float Shade { set => shade.style.opacity = value; }

            public void Show()
            {
                root.style.display = DisplayStyle.Flex;
                root.BringToFront();
                Tick(-1f, 1f);
                shade.style.opacity = 0f;
            }

            public void Hide() => root.style.display = DisplayStyle.None;

            /// <summary>Entradas con fundido y un leve ascenso, salidas con fundido. <paramref name="alpha"/> apaga todo (al omitir).</summary>
            public void Tick(float t, float alpha)
            {
                // El halo entra un poco antes que el texto y sale con él (la opacidad se hereda: el texto nunca queda sin halo).
                float haloIn = Mathf.Clamp01((t - titleFrom + 0.2f) / 0.5f);
                float haloOut = Mathf.Clamp01((t - (titleTo - 0.7f)) / 0.7f);
                titleHalo.style.opacity = haloIn * (1f - haloOut) * alpha;
                Animate(welcomeLabel, t, titleFrom, titleTo, alpha);
                Animate(titleLabel, t, titleFrom + 0.25f, titleTo, alpha);
                float ruleIn = Animate(rule, t, titleFrom + 0.55f, titleTo, alpha);
                rule.style.scale = new Scale(new Vector2(0.2f + 0.8f * ruleIn, 1f));
                Animate(subtitleHalo, t, titleFrom + 0.85f, titleTo, alpha);

                Caption current = default;
                bool any = false;
                foreach (Caption caption in places)
                {
                    if (t < caption.from || t > caption.to) continue;
                    current = caption;
                    any = true;
                    break;
                }
                if (!any)
                {
                    placeBlock.style.opacity = 0f;
                    return;
                }
                if (placeLabel.text != current.text) placeLabel.text = current.text;
                float placeIn = Animate(placeBlock, t, current.from, current.to, alpha, 12f);
                placeRule.style.scale = new Scale(new Vector2(0.2f + 0.8f * placeIn, 1f));
            }

            /// <summary>Opacidad y posición de un elemento que entra en <paramref name="from"/> y sale antes de <paramref name="to"/>.</summary>
            static float Animate(VisualElement element, float t, float from, float to, float alpha, float rise = 18f)
            {
                float k = Mathf.Clamp01((t - from) / 0.8f);
                float entered = 1f - (1f - k) * (1f - k) * (1f - k);
                float left = Mathf.Clamp01((t - (to - 0.7f)) / 0.7f);
                element.style.opacity = entered * (1f - left) * alpha;
                element.style.translate = new Translate(0f, (1f - entered) * rise - left * 8f);
                return entered;
            }

            static Label Text(string text, Font font, int size, Color color, float spacing)
            {
                var label = new Label(text) { pickingMode = PickingMode.Ignore };
                if (font != null) label.style.unityFontDefinition = FontDefinition.FromFont(font);
                label.style.fontSize = size;
                label.style.unityFontStyleAndWeight = FontStyle.Normal;
                label.style.color = color;
                label.style.letterSpacing = spacing;
                label.style.unityTextAlign = TextAnchor.MiddleCenter;
                label.style.marginLeft = label.style.marginRight = label.style.marginTop = label.style.marginBottom = 0f;
                label.style.paddingLeft = label.style.paddingRight = label.style.paddingTop = label.style.paddingBottom = 0f;
                label.style.textShadow = Shadow;
                label.style.unityTextOutlineWidth = 0.6f;
                label.style.unityTextOutlineColor = new Color(0.04f, 0.03f, 0.02f, 0.85f);
                return label;
            }

            /// <summary>Filete fino con un rombo: centrado (dos líneas) o a la izquierda (rombo y una línea).</summary>
            static VisualElement Ornament(float lineWidth, float diamond, bool centered)
            {
                var row = new VisualElement { pickingMode = PickingMode.Ignore };
                row.style.flexDirection = FlexDirection.Row;
                row.style.alignItems = Align.Center;
                row.style.transformOrigin = new TransformOrigin(Length.Percent(centered ? 50f : 0f), Length.Percent(50f));
                if (centered) row.Add(Line(lineWidth));
                var rhombus = new VisualElement { pickingMode = PickingMode.Ignore };
                rhombus.style.width = rhombus.style.height = diamond;
                rhombus.style.backgroundColor = Gold;
                rhombus.style.rotate = new Rotate(new Angle(45f, AngleUnit.Degree));
                rhombus.style.marginLeft = centered ? 14f : 0f;
                rhombus.style.marginRight = 14f;
                row.Add(rhombus);
                row.Add(Line(lineWidth));
                return row;
            }

            static VisualElement Line(float width)
            {
                var line = new VisualElement { pickingMode = PickingMode.Ignore };
                line.style.width = width;
                line.style.height = 2f;
                line.style.backgroundColor = new Color(Gold.r, Gold.g, Gold.b, 0.9f);
                return line;
            }

            /// <summary>Halo oscuro de bordes difusos detrás del texto: contraste sobre fondo claro sin tapar la escena.</summary>
            static VisualElement Glow(VisualElement element)
            {
                if (glow == null)
                {
                    const int w = 128, h = 64;
                    glow = new Texture2D(w, h, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
                    var pixels = new Color32[w * h];
                    for (int y = 0; y < h; y++)
                        for (int x = 0; x < w; x++)
                        {
                            float dx = (x + 0.5f) / w * 2f - 1f, dy = (y + 0.5f) / h * 2f - 1f;
                            // Meseta opaca hasta algo más de la mitad del radio y caída suave hasta el borde (smoothstep de
                            // GLSL; Mathf.SmoothStep interpola entre sus dos primeros argumentos, no es lo mismo).
                            float k = Mathf.Clamp01((Mathf.Sqrt(dx * dx + dy * dy) - 0.55f) / 0.45f);
                            float a = 1f - k * k * (3f - 2f * k);
                            pixels[y * w + x] = new Color32(255, 255, 255, (byte)(a * 255f));
                        }
                    glow.SetPixels32(pixels);
                    glow.Apply();
                }
                element.style.backgroundImage = new StyleBackground(glow);
                element.style.backgroundSize = new BackgroundSize(Length.Percent(100f), Length.Percent(100f));
                element.style.unityBackgroundImageTintColor = Halo;
                return element;
            }

            static VisualElement Fill(VisualElement element)
            {
                element.pickingMode = PickingMode.Ignore;
                element.style.position = Position.Absolute;
                element.style.left = element.style.right = element.style.top = element.style.bottom = 0f;
                return element;
            }
        }
    }
}
