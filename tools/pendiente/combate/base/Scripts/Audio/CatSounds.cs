using System.Collections.Generic;
using System.Text;
using ElBosque.Combat;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Audio
{
    /// <summary>
    /// Sonidos del gato y de lo que hace, sin tocar sus scripts: mira el estado de <see cref="CatMotor"/>,
    /// <see cref="CatCombat"/>, <see cref="Health"/> e <see cref="Interactor"/> como hace <see cref="CatAnimation"/>.
    /// Si falta, el servicio lo añade al cargar la escena.
    ///
    /// - Pasos: mientras el Animator está en «Locomoción», suenan cuando el ciclo pasa por un contacto (Caminar y
    ///   Correr apoyan en el dibujo 0 y en la mitad: Art/scripts/gato_animaciones.py); así coinciden con el dibujo
    ///   también en ISO, donde la animación avanza a 12 dibujos por segundo. Sin ese estado (empujar, atacar
    ///   andando) se cuentan por distancia, con la zancada de los mismos ciclos (0,44 m al paso, 0,63 m a la carrera).
    /// - Paso contextual: impulso al empezar y dos apoyos al llegar. Zarpazo, esquiva y daño, por sus cambios.
    /// - Interacciones (<see cref="Interactor.Interacted"/>, ya ejecutadas): puerta (abrir o cerrar según quedó),
    ///   palanca, recoger, reparar (martillo con el verbo «Reparar»; colocar con los demás), rueda de símbolos y la
    ///   caja de testigos (campanilla y respuesta de la red, §14.4: es una conexión válida). Pulsar sobre algo
    ///   bloqueado: el «tup» de interfaz.
    /// - Empujar la caja: bucle mientras avanza o retrocede y el golpe del tope al llegar al final del carril.
    ///
    /// Superficie de los pasos, de más a menos explícita (se guarda por colisión y submalla, no se recalcula):
    /// 1. una zona <see cref="FootstepSurface"/> que contiene los pies;
    /// 2. un <see cref="FootstepSurface"/> en la colisión pisada o en sus padres;
    /// 3. el nombre del material pisado (en mallas de varias submallas, el de la submalla del triángulo) y, si no
    ///    dice nada, el del objeto y hasta tres padres: «piedra, losa, plaza, adoquín, roca, bordillo, sillar…» →
    ///    piedra; «madera, tabla, tablón, tablero, puente, pasarela, muelle, plataforma, tarima, caja…» → madera
    ///    (piedra se mira antes: «puente de piedra» es piedra);
    /// 4. tierra (también la hierba).
    /// </summary>
    public class CatSounds : MonoBehaviour
    {
        static readonly int LocomotionState = Animator.StringToHash("Locomoción");
        static readonly string[] StoneWords = { "piedra", "losa", "plaza", "adoqu", "empedr", "calzada", "roca", "stone", "bordill", "sillar", "muro", "pavimento", "baldosa", "mosaico", "cantera", "grava", "guijarr", "marmol" };
        static readonly string[] WoodWords = { "madera", "tabl", "puente", "pasarela", "muelle", "plataforma", "embarcadero", "tarima", "caja", "wood", "plank", "deck", "viga" };

        [Header("Pasos")]
        [Tooltip("Fracción del ciclo en la que apoya el primer pie (el segundo, media vuelta después).")]
        [SerializeField, Range(0f, 1f)] float contactPhase;
        [SerializeField] float minSpeed = 0.5f;
        [SerializeField] float walkSpeed = 2.2f;
        [SerializeField] float runSpeed = 3.8f;
        [SerializeField] float walkStride = 0.44f;
        [SerializeField] float runStride = 0.63f;
        [SerializeField, Range(0f, 1f)] float walkVolume = 0.55f;
        [SerializeField, Range(0f, 1f)] float runVolume = 0.7f;
        [SerializeField] LayerMask groundMask = ~0;

        CatMotor motor;
        CharacterController controller;
        CatCombat combat;
        Health health;
        Interactor interactor;
        Animator animator;

        readonly RaycastHit[] hits = new RaycastHit[8];
        readonly Dictionary<(Collider, int), Surface> surfaceCache = new Dictionary<(Collider, int), Surface>();
        int halfCycle = int.MinValue;
        float travelled;
        bool wasBusy;
        bool wasDodging;
        int swings;
        RailPushable pushed;
        float pushedTravel;
        bool pushedAtEnd;

        void Awake()
        {
            motor = GetComponent<CatMotor>();
            controller = GetComponent<CharacterController>();
            combat = GetComponent<CatCombat>();
            health = GetComponent<Health>();
            interactor = GetComponent<Interactor>();
            animator = GetComponentInChildren<Animator>();
        }

        void OnEnable()
        {
            if (health != null) health.Damaged += OnDamaged;
            if (interactor != null) interactor.Interacted += OnInteracted;
            if (combat != null) swings = combat.SwingsStarted;
        }

        void OnDisable()
        {
            if (health != null) health.Damaged -= OnDamaged;
            if (interactor != null) interactor.Interacted -= OnInteracted;
        }

        void OnDamaged(Hit hit) => GameAudio.PlayAt(SoundKeys.CatHurt, transform.position + Vector3.up * 0.4f);

        void Update()
        {
            if (motor == null) return;
            UpdateActions();
            UpdatePush();
            if (motor.IsBusy)
            {
                Rest();
                return;
            }
            float speed = motor.PlanarVelocity.magnitude;
            bool grounded = controller == null || controller.isGrounded;
            if (speed < minSpeed || !grounded)
            {
                Rest();
                return;
            }

            if (FollowAnimation(out bool contact))
            {
                travelled = 0f;
                if (contact) Step(speed);
                return;
            }
            travelled += speed * Time.deltaTime;
            float stride = Mathf.Lerp(walkStride, runStride, Mathf.InverseLerp(walkSpeed, runSpeed, speed));
            if (travelled < stride) return;
            travelled -= stride;
            Step(speed);
        }

        void Rest()
        {
            halfCycle = int.MinValue;
            travelled = 0f;
        }

        /// <summary>Zarpazo, esquiva, paso contextual y pulsar sobre algo bloqueado, por los cambios de estado.</summary>
        void UpdateActions()
        {
            if (combat != null)
            {
                if (combat.SwingsStarted != swings)
                {
                    swings = combat.SwingsStarted;
                    GameAudio.PlayAt(SoundKeys.CatSwing, transform.position + transform.forward * 0.4f + Vector3.up * 0.45f);
                }
                if (combat.IsDodging && !wasDodging) GameAudio.PlayAt(SoundKeys.CatDodge, transform.position);
                wasDodging = combat.IsDodging;
            }

            bool busy = motor.IsBusy;
            if (busy && !wasBusy) GameAudio.PlayAt(SoundKeys.CatHop, transform.position);
            else if (!busy && wasBusy)
            {
                // Llega al borde: dos apoyos seguidos, el segundo más suave.
                string key = StepKey(DetectSurface());
                GameAudio.PlayAt(key, transform.position, 0f, walkVolume);
                GameAudio.PlayAt(key, transform.position, 0.09f, walkVolume * 0.7f);
            }
            wasBusy = busy;

            // El Interactor no ejecuta lo bloqueado; el indicador ya explica por qué, esto solo confirma la pulsación.
            if (interactor != null && !interactor.IsActing && interactor.Current != null
                && interactor.CurrentAvailability == Availability.Blocked && interactor.Input.InteractPressedThisFrame)
                GameAudio.Play(SoundKeys.UiBlocked);
        }

        /// <summary>La caja suena mientras se mueve; al llegar al final del carril, el tope.</summary>
        void UpdatePush()
        {
            RailPushable box = interactor != null ? interactor.ActiveSession as RailPushable : null;
            if (box != null && box != pushed)
            {
                pushed = box;
                pushedTravel = box.Travelled;
                pushedAtEnd = box.AtEnd;
                return;
            }
            if (pushed == null) return;
            float travel = pushed.Travelled;
            if (box != null && Mathf.Abs(travel - pushedTravel) > 1e-4f) GameAudio.Sustain(SoundKeys.PushLoop, pushed, pushed.transform.position);
            if (pushed.AtEnd && !pushedAtEnd) GameAudio.PlayAt(SoundKeys.PushStop, pushed.transform.position);
            pushedTravel = travel;
            pushedAtEnd = pushed.AtEnd;
            // La sesión termina en el mismo fotograma en que llega al tope: se mira una vez más y se suelta.
            if (box == null) pushed = null;
        }

        void OnInteracted(IInteractable target)
        {
            Vector3 at = target.InteractionPoint;
            switch (target)
            {
                case Door door: GameAudio.PlayAt(door.IsOpen ? SoundKeys.DoorOpen : SoundKeys.DoorClose, at); break;
                case Lever _: GameAudio.PlayAt(SoundKeys.Lever, at); break;
                case Pickup _: GameAudio.PlayAt(SoundKeys.Pickup, at); break;
                case RepairSpot spot: GameAudio.PlayAt(spot.Prompt.StartsWith("Reparar") ? SoundKeys.Repair : SoundKeys.Place, at); break;
                case SymbolDial _: GameAudio.PlayAt(SoundKeys.DialClick, at); break;
                case WitnessBox _:
                    // La caja reconoce la prueba: la campanilla y la respuesta de la red, como una conexión válida.
                    GameAudio.PlayAt(SoundKeys.BellRing, at);
                    GameAudio.PlayAt(SoundKeys.BellAnswer, at, SoundKeys.AnswerDelay);
                    break;
            }
        }

        /// <summary>True si los pasos siguen al Animator; <paramref name="contact"/>, si en este fotograma apoya un pie.</summary>
        bool FollowAnimation(out bool contact)
        {
            contact = false;
            if (animator == null || animator.runtimeAnimatorController == null || !animator.gameObject.activeInHierarchy) return false;
            AnimatorStateInfo state = animator.GetCurrentAnimatorStateInfo(0);
            if (state.shortNameHash != LocomotionState)
            {
                halfCycle = int.MinValue;
                return false;
            }
            int half = Mathf.FloorToInt((state.normalizedTime - contactPhase) * 2f);
            // Al empezar a andar (o si el estado vuelve a empezar) solo se sincroniza: el primer apoyo llega solo.
            if (halfCycle == int.MinValue || half < halfCycle)
            {
                halfCycle = half;
                return true;
            }
            if (half == halfCycle) return true;
            halfCycle = half;
            contact = true;
            return true;
        }

        void Step(float speed)
        {
            float t = Mathf.InverseLerp(walkSpeed, runSpeed, speed);
            GameAudio.PlayAt(StepKey(DetectSurface()), transform.position, 0f, Mathf.Lerp(walkVolume, runVolume, t));
        }

        static string StepKey(Surface surface) =>
            surface == Surface.Madera ? SoundKeys.StepWood : surface == Surface.Piedra ? SoundKeys.StepStone : SoundKeys.StepEarth;

        // ---------- Superficie ----------

        /// <summary>Material del suelo bajo los pies (ver el orden en la descripción de la clase).</summary>
        public Surface DetectSurface()
        {
            Vector3 feet = transform.position;
            if (FootstepSurface.TryZone(feet + Vector3.up * 0.05f, out Surface zoned)) return zoned;

            int count = Physics.RaycastNonAlloc(feet + Vector3.up * 0.3f, Vector3.down, hits, 1.2f, groundMask, QueryTriggerInteraction.Ignore);
            int best = -1;
            for (int i = 0; i < count; i++)
            {
                if (hits[i].collider.transform.IsChildOf(transform)) continue;
                if (best < 0 || hits[i].distance < hits[best].distance) best = i;
            }
            return best < 0 ? Surface.Tierra : Classify(hits[best]);
        }

        Surface Classify(RaycastHit hit)
        {
            Collider collider = hit.collider;
            int submesh = Submesh(hit);
            if (surfaceCache.TryGetValue((collider, submesh), out Surface cached)) return cached;

            if (!TryMarked(collider.transform, out Surface surface) && !TryWords(MaterialName(collider, submesh), out surface))
            {
                surface = Surface.Tierra;
                Transform t = collider.transform;
                for (int depth = 0; t != null && depth < 4; depth++, t = t.parent)
                    if (TryWords(t.name, out surface)) break;
            }
            surfaceCache[(collider, submesh)] = surface;
            return surface;
        }

        static bool TryMarked(Transform from, out Surface surface)
        {
            for (Transform t = from; t != null; t = t.parent)
            {
                var mark = t.GetComponent<FootstepSurface>();
                if (mark == null || mark.IsZone) continue;
                surface = mark.Kind;
                return true;
            }
            surface = Surface.Tierra;
            return false;
        }

        /// <summary>Submalla del triángulo pisado en una MeshCollider de varias submallas; −1 si no aplica.</summary>
        static int Submesh(RaycastHit hit)
        {
            if (!(hit.collider is MeshCollider meshCollider) || hit.triangleIndex < 0) return -1;
            Mesh mesh = meshCollider.sharedMesh;
            if (mesh == null || mesh.subMeshCount < 2 || !mesh.isReadable) return -1;
            int index = hit.triangleIndex * 3;
            for (int i = 0; i < mesh.subMeshCount; i++)
            {
                UnityEngine.Rendering.SubMeshDescriptor sub = mesh.GetSubMesh(i);
                if (index >= sub.indexStart && index < sub.indexStart + sub.indexCount) return i;
            }
            return -1;
        }

        static string MaterialName(Collider collider, int submesh)
        {
            var renderer = collider.GetComponent<Renderer>();
            if (renderer == null) return null;
            Material[] materials = renderer.sharedMaterials;
            if (materials.Length == 0) return null;
            // La submalla solo vale si la colisión es la misma malla que se dibuja.
            if (submesh >= 0)
            {
                var filter = collider.GetComponent<MeshFilter>();
                bool sameMesh = filter != null && collider is MeshCollider meshCollider && filter.sharedMesh == meshCollider.sharedMesh;
                if (sameMesh && submesh < materials.Length) return materials[submesh] != null ? materials[submesh].name : null;
            }
            return materials[0] != null ? materials[0].name : null;
        }

        static bool TryWords(string name, out Surface surface)
        {
            surface = Surface.Tierra;
            if (string.IsNullOrEmpty(name)) return false;
            string plain = Plain(name);
            foreach (string word in StoneWords)
            {
                if (!plain.Contains(word)) continue;
                surface = Surface.Piedra;
                return true;
            }
            foreach (string word in WoodWords)
            {
                if (!plain.Contains(word)) continue;
                surface = Surface.Madera;
                return true;
            }
            return false;
        }

        /// <summary>Minúsculas y sin tildes: «Tablón» → «tablon».</summary>
        static string Plain(string text)
        {
            var builder = new StringBuilder(text.Length);
            foreach (char c in text.ToLowerInvariant())
            {
                switch (c)
                {
                    case 'á': builder.Append('a'); break;
                    case 'é': builder.Append('e'); break;
                    case 'í': builder.Append('i'); break;
                    case 'ó': builder.Append('o'); break;
                    case 'ú': case 'ü': builder.Append('u'); break;
                    default: builder.Append(c); break;
                }
            }
            return builder.ToString();
        }
    }
}
