using System.Collections;
using System;
using Random = UnityEngine.Random;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Mission;
using UnityEngine;
using Step = ElBosque.Mission.TimoMachineQuest.Step;

namespace ElBosque.Interaction
{
    /// <summary>
    /// Pueblo vivo, interacción 2: Timo en el taller del alambique. Antes del pliegue (pip_desplazado) Timo trabaja junto a su
    /// aparato, que de vez en cuando suelta una chispa en el HUECO de la bobina (el mismo nicho que en C06.01 es «el hueco del
    /// aparato»). Verbo de gato: olfatear el hueco. Salta una chispa, el gato da un respingo y Timo se ríe y habla deprisa de lo
    /// suyo y de ver fuera (tres líneas, entre cinco y quince segundos). Sin encargo, sin objetivo en el HUD y sin recompensa.
    /// <list type="bullet">
    /// <item>Disponible desde que Timo está en el taller hasta <see cref="hiddenFrom"/> (pip_desplazado). Después del pliegue el
    /// aparato calla y la escena pasa a la rueda arreglada (<see cref="PuebloVivoTimoRueda"/>).</item>
    /// <item>La primera vez lleva las tres líneas; las siguientes, una sola. Eso se guarda como evento consumido
    /// (<see cref="SeenFirst"/>), así que sobrevive a guardar y cargar.</item>
    /// <item>Accesibilidad: con movimiento reducido (Vfx.ReducedMotion) no hay chispas sueltas ni parpadeo ni respingo: solo un
    /// resplandor que sube y baja despacio y el sonido; todo el sentido está también en las líneas.</item>
    /// </list>
    /// </summary>
    public class PuebloVivoTimoAparato : Interactable
    {
        /// <summary>Evento consumido: ya se vio la conversación larga de la chispa.</summary>
        public const string SeenFirst = "pueblo_vivo.timo.chispa_vista";

        [SerializeField] DialogueRunner runner;
        [Tooltip("Nodos: antes, antes_otra.")]
        [SerializeField] DialogueAsset dialogue;
        [SerializeField] string speaker = "Timo";
        [SerializeField] NpcAnimator timo;
        [Header("La chispa")]
        [Tooltip("Partículas dentro del nicho; sin bucle ni emisión propia, se disparan con Emit.")]
        [SerializeField] ParticleSystem sparks;
        [Tooltip("Destello aditivo (partículas): es quien da el fogonazo, para no encender al gato.")]
        [SerializeField] ParticleSystem halo;
        [Tooltip("Luz blanco-azulada pequeña dentro del nicho; se queda a 0 y solo destella.")]
        [SerializeField] Light sparkLight;
        [SerializeField] AudioSource sparkAudio;
        [SerializeField] AudioClip zap;
        [SerializeField] AudioClip crackle;
        [Header("Cuándo")]
        [Tooltip("Deja de ofrecerse (y de chispear solo) a partir de este hito.")]
        [SerializeField] string hiddenFrom = "pip_desplazado";
        [SerializeField] string prompt = "Olfatear el hueco del aparato";
        [Tooltip("Segundos entre chispas sueltas, antes del pliegue.")]
        [SerializeField] Vector2 idleSeconds = new Vector2(7f, 13f);

        bool busy;
        float nextIdle;
        Coroutine routine;
        Coroutine flash;
        Transform proyeccion;
        Material tinta;

        void CerrarProyeccion()
        {
            if (proyeccion) Destroy(proyeccion.gameObject);
            if (tinta) Destroy(tinta);
        }

        LineRenderer Trazo(string nombre, Color color, params Vector3[] puntos)
        {
            var objeto = new GameObject(nombre);
            objeto.transform.SetParent(proyeccion, false);
            var trazo = objeto.AddComponent<LineRenderer>();
            trazo.useWorldSpace = false;
            trazo.sharedMaterial = tinta;
            trazo.startColor = trazo.endColor = color;
            trazo.startWidth = trazo.endWidth = .025f;
            trazo.positionCount = puntos.Length;
            trazo.SetPositions(puntos);
            return trazo;
        }

        Action<float> Proyectar(bool accidente, bool pruebaVehiculo)
        {
            var shader = Shader.Find("Sprites/Default");
            if (!shader) return null;
            tinta = new Material(shader);
            proyeccion = new GameObject("Transmisión de la bobina").transform;
            proyeccion.position = InteractionPoint + Vector3.up * .63f;
            proyeccion.SetParent(transform, true);
            var luz = new Color(.51f, 1f, .94f);
            Vector3[] aro = new Vector3[25];
            for (int i = 0; i < aro.Length; i++)
            {
                float angulo = i * Mathf.PI / 12f;
                aro[i] = new Vector3(-.25f + .17f * Mathf.Cos(angulo), .18f * Mathf.Sin(angulo), 0f);
            }
            var rueda = Trazo("Rueda", luz, aro);
            var eje = Trazo("Eje del carro", luz, aro[12], aro[0]);
            var puerta = Trazo("Hoja de la puerta", luz, new Vector3(.13f,-.2f), new Vector3(.13f,.26f),
                new Vector3(.39f,.26f), new Vector3(.39f,-.2f), new Vector3(.13f,-.2f));
            return progreso =>
            {
                var camara = Camera.main;
                if (camara) proyeccion.rotation = camara.transform.rotation;
                puerta.transform.localPosition = Vector3.right * (accidente ? .19f * progreso : 0f);
                eje.transform.localRotation = Quaternion.Euler(0f, 0f, progreso * (accidente ? -36f : pruebaVehiculo ? 180f : 0f));
                if (accidente) eje.startColor = eje.endColor = Color.Lerp(luz, new Color(1f,.55f,.28f), progreso);
                rueda.transform.localPosition = pruebaVehiculo ? Vector3.right * (.12f * progreso) : Vector3.zero;
                eje.transform.localPosition = rueda.transform.localPosition;
            };
        }

        public bool IsRunning => busy;
        bool HasMachineAction => TimoMachineQuest.Can(Step.Start) || TimoMachineQuest.Can(Step.Pulse);
        Step MachineAction => TimoMachineQuest.Can(Step.Pulse) ? Step.Pulse : Step.Start;
        public override string Prompt => HasMachineAction ? TimoMachineQuest.Prompt(MachineAction) : prompt;

        void Start()
        {
            TimoMachineWorkshop.Install(transform.parent);
            if (timo && !timo.GetComponent<TimoConversacionMaquina>())
                timo.gameObject.AddComponent<TimoConversacionMaquina>().Configure(runner, this);
        }

        bool Quiet => !string.IsNullOrEmpty(hiddenFrom) && GameState.Reached(hiddenFrom);

        protected override void OnEnable()
        {
            base.OnEnable();
            nextIdle = Time.time + Random.Range(idleSeconds.x, idleSeconds.y) * .5f;
            if (sparkLight != null) sparkLight.intensity = 0f;
        }

        protected override void OnDisable()
        {
            base.OnDisable();
            CerrarProyeccion();
            if (routine != null) StopCoroutine(routine);
            if (flash != null) StopCoroutine(flash);
            routine = flash = null;
            busy = false;
            if (sparkLight != null) sparkLight.intensity = 0f;
        }

        void Update()
        {
            if (busy || Time.time < nextIdle) return;
            nextIdle = Time.time + Random.Range(idleSeconds.x, idleSeconds.y);
            // La chispa de fondo: solo con el aparato «vivo» (antes del pliegue), sin movimiento reducido y sin otra cosa en pantalla.
            if (Quiet || ElBosque.Vfx.Vfx.ReducedMotion) return;
            if ((runner != null && runner.IsRunning) || Cutscene.AnyPlaying) return;
            Spark(false);
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (busy || (runner != null && runner.IsRunning) || Cutscene.AnyPlaying) return Availability.Hidden;
            if (Quiet && !HasMachineAction) return Availability.Hidden;
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (busy || dialogue == null || runner == null) return null;
            Vector3 toHollow = Vector3.ProjectOnPlane(InteractionPoint - interactor.transform.position, Vector3.up);
            if (toHollow.sqrMagnitude > 1e-4f) interactor.Motor.FaceTowards(toHollow);
            routine = StartCoroutine(HasMachineAction ? MostrarTransmision(MachineAction) : Run(interactor));
            return null;
        }

        IEnumerator MostrarTransmision(Step step)
        {
            busy = true;
            bool antigua = TimoMachineQuest.Postgame;
            string primera = step == Step.Start
                ? (antigua ? "BOBINA DESCONECTADA · Ensayo archivado del vehículo." : "ORDEN PENDIENTE · Preparando una versión del taller.")
                : (antigua ? "PRUEBA DE RUTA · La rueda entra en carga." : GameState.Reached(HeartJourney.Restored) ? "PULSACIÓN ARCHIVADA · Reproduciendo el registro." : "PULSACIÓN RECIBIDA · Comprobando el taller.");
            string segunda = step == Step.Start
                ? "El eje se parte. La hoja de la puerta se desplaza. Queda una orden en espera."
                : (antigua ? "El eje reparado gira. La puerta queda en su sitio. El simulador sigue aislado."
                    : "ORDEN RECHAZADA · El eje permanece entero. La puerta sigue en su marco.");
            var pelicula = ScriptableObject.CreateInstance<DialogueAsset>();
            var nodo = new DialogueNode { id = "transmision" };
            nodo.lines.Add(new DialogueLine { speaker = "Aparato de Timo", text = primera });
            nodo.lines.Add(new DialogueLine { speaker = "Aparato de Timo", text = segunda });
            pelicula.Nodes.Add(nodo);
            Spark(true);
            if (timo) timo.PlayTowards("Senalar", InteractionPoint);
            var dibujar = Proyectar(step == Step.Start, antigua && step == Step.Pulse);
            runner.Begin(pelicula, speaker);
            float progreso = 0f;
            while (runner.IsRunning)
            {
                progreso = ElBosque.Vfx.Vfx.ReducedMotion ? 1f : Mathf.MoveTowards(progreso, 1f, Time.deltaTime * .7f);
                dibujar?.Invoke(progreso);
                yield return null;
            }
            CerrarProyeccion();
            TimoMachineQuest.TryAct(step);
            Destroy(pelicula);
            if (timo) timo.Stop();
            busy = false;
            routine = null;
        }

        static IEnumerator Wait(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime) yield return null;
        }

        IEnumerator Run(Interactor who)
        {
            busy = true;
            bool still = ElBosque.Vfx.Vfx.ReducedMotion;
            string node = GameState.TryConsume(SeenFirst) ? "antes" : "antes_otra";

            // 1. El gato acerca la nariz (el Interactor ya puso su gesto de «Usar») y, entonces, salta la chispa.
            yield return Wait(.5f);
            Spark(true);
            // 2. Respingo: el golpe recibido del gato, sin daño, y de vuelta a la marcha.
            if (!still) yield return Startle(who);
            yield return Wait(.45f);

            // 3. Timo se ríe y habla: tres líneas la primera vez, una después.
            runner.BeginAt(dialogue, speaker, dialogue.Find(node));
            float guard = 120f;
            while (runner.IsRunning && guard > 0f) { guard -= Time.deltaTime; yield return null; }
            yield return Wait(.2f);
            if (timo != null) timo.Stop();
            nextIdle = Time.time + Random.Range(idleSeconds.x, idleSeconds.y);
            busy = false;
            routine = null;
        }

        /// <summary>Chispa en el hueco: partículas, destello y chasquido. Con movimiento reducido, solo un resplandor lento y el sonido.</summary>
        void Spark(bool strong)
        {
            bool still = ElBosque.Vfx.Vfx.ReducedMotion;
            if (sparks != null && !still) sparks.Emit(strong ? 24 : 7);
            if (halo != null && !still) halo.Emit(strong ? 2 : 1);
            AudioClip clip = strong ? zap : crackle;
            if (sparkAudio != null && clip != null) sparkAudio.PlayOneShot(clip, strong ? 1f : .45f);
            if (sparkLight == null) return;
            if (flash != null) StopCoroutine(flash);
            flash = StartCoroutine(Flash(strong ? .8f : .4f, still));
        }

        IEnumerator Flash(float peak, bool still)
        {
            if (still)
            {
                // Sube y baja despacio, sin parpadeo.
                for (float t = 0f; t < .7f; t += Time.deltaTime)
                {
                    float k = t < .2f ? t / .2f : 1f - (t - .2f) / .5f;
                    sparkLight.intensity = peak * .5f * Mathf.SmoothStep(0f, 1f, k);
                    yield return null;
                }
            }
            else
            {
                for (float t = 0f; t < .38f; t += Time.deltaTime)
                {
                    sparkLight.intensity = peak * Mathf.Exp(-t / .07f) * (.72f + .28f * Mathf.Sin(t * 90f));
                    yield return null;
                }
            }
            sparkLight.intensity = 0f;
            flash = null;
        }

        /// <summary>Respingo del gato: el estado «Impacto» de su controlador (el mismo del golpe recibido), sin tocar su vida.</summary>
        static IEnumerator Startle(Interactor who)
        {
            Animator animator = who != null && who.Motor != null ? who.Motor.GetComponentInChildren<Animator>(true) : null;
            if (animator == null || !animator.isInitialized || !animator.HasState(0, Animator.StringToHash("Impacto"))) yield break;
            animator.CrossFadeInFixedTime("Impacto", .03f, 0, 0f);
            yield return Wait(.30f);
            if (animator != null && animator.HasState(0, Animator.StringToHash("Locomoción")))
                animator.CrossFadeInFixedTime("Locomoción", .10f, 0);
        }
    }
}
