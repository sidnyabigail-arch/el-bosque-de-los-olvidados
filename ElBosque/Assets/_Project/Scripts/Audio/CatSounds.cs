using System.Collections.Generic;
using System.Text;
using ElBosque.Combat;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.Resonance;
using ElBosque.Weather;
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
    /// - Paso contextual: impulso al empezar y dos apoyos al llegar. Esquiva y daño, por sus cambios. El zarpazo lo pone
    ///   CatCombat en el primer fotograma activo de cada golpe de la cadena (y el remate, el suyo).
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
    [RequireComponent(typeof(CatMotionFx))]
    public class CatSounds : MonoBehaviour
    {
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
        CatCombat combat;
        Health health;
        Interactor interactor;

        readonly Dictionary<(Collider, int), (Surface material, FootstepSurface marca)> surfaceCache = new();
        bool wasBusy;
        bool wasDodging;
        RailPushable pushed;
        float pushedTravel;
        bool pushedAtEnd;

        internal float FaseDeApoyo => contactPhase;
        internal float VelocidadMinima => minSpeed;
        internal int MascaraSuelo => groundMask;
        internal float Zancada(float velocidad) =>
            Mathf.Lerp(walkStride, runStride, Mathf.InverseLerp(walkSpeed, runSpeed, velocidad));

        void Awake()
        {
            motor = GetComponent<CatMotor>();
            combat = GetComponent<CatCombat>();
            health = GetComponent<Health>();
            interactor = GetComponent<Interactor>();
        }

        void OnEnable()
        {
            if (health != null) health.Damaged += OnDamaged;
            if (interactor != null) interactor.Interacted += OnInteracted;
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
        }

        /// <summary>Esquiva, paso contextual y pulsar sobre algo bloqueado, por los cambios de estado.</summary>
        void UpdateActions()
        {
            if (combat != null)
            {
                if (combat.IsDodging && !wasDodging) GameAudio.PlayAt(SoundKeys.CatDodge, transform.position);
                wasDodging = combat.IsDodging;
            }

            bool busy = motor.IsBusy;
            if (busy && !wasBusy) GameAudio.PlayAt(SoundKeys.CatHop, transform.position);
            else if (!busy && wasBusy)
            {
                // Llega al borde: dos apoyos seguidos, el segundo más suave.
                var punto = transform.position;
                bool toca = FootstepSurface.SueloBajo(punto, transform, groundMask, out var golpe) && golpe.distance <= .64f;
                Surface suelo = SuperficieEn(punto, toca ? golpe : default);
                var clima = ClimaRegional.EnEscena(gameObject.scene);
                bool charco = false;
                float cantidad = toca && clima ? clima.CapaEn(golpe, out charco) : 0f;
                if (toca) punto = golpe.point;
                if (cantidad > .025f) clima.Pisar(golpe, transform.forward, walkSpeed, cantidad, charco);
                MezclarPaso(suelo, punto, clima, cantidad, charco, walkVolume, 0f);
                MezclarPaso(suelo, punto, clima, cantidad, charco, walkVolume * .7f, .09f);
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
                case SymbolDial dial:
                    string sound = dial.Current switch
                    {
                        "gota" => SoundKeys.DialWater,
                        "rueda" => SoundKeys.DialWheel,
                        "casa" => SoundKeys.DialHouse,
                        _ => SoundKeys.DialClick
                    };
                    GameAudio.PlayAt(sound, at);
                    break;
                case WitnessBox _:
                    // La caja reconoce la prueba: la campanilla y la respuesta de la red, como una conexión válida.
                    GameAudio.PlayAt(SoundKeys.BellRing, at);
                    GameAudio.PlayAt(SoundKeys.BellAnswer, at, SoundKeys.AnswerDelay);
                    break;
            }
        }

        // El pie que toca el suelo, la onda y la voz comparten el contacto de CatMotionFx.
        internal void Step(Surface superficie, Vector3 pie, float velocidad, ClimaRegional clima, float cantidad, bool charco)
        {
            float t = Mathf.InverseLerp(walkSpeed, runSpeed, velocidad);
            MezclarPaso(superficie, pie, clima, cantidad, charco, Mathf.Lerp(walkVolume, runVolume, t), 0f);
        }

        static void MezclarPaso(Surface suelo, Vector3 pie, ClimaRegional clima, float cantidad, bool charco,
            float volumen, float retraso)
        {
            float mojado = clima ? clima.MezclaDePisada(cantidad, charco) : 0f;
            float seco = 1f - mojado;
            // Compensa la pérdida de sonoridad al mezclar dos grabaciones independientes a media acumulación.
            float ganancia = Mathf.Min(1.25f, 1f / Mathf.Sqrt(seco * seco + mojado * mojado));
            if (seco > .01f) GameAudio.PlayAt(StepKey(suelo), pie, retraso, volumen * seco * ganancia);
            if (mojado > .01f) GameAudio.PlayAt(clima.SonidoPisada, pie, retraso, volumen * mojado * ganancia);
        }

        static string StepKey(Surface surface) =>
            surface == Surface.Madera ? SoundKeys.StepWood : surface == Surface.Piedra ? SoundKeys.StepStone : SoundKeys.StepEarth;

        // ---------- Superficie ----------

        /// <summary>Material del suelo bajo los pies (ver el orden en la descripción de la clase).</summary>
        public Surface DetectSurface()
        {
            Vector3 feet = transform.position;
            FootstepSurface.SueloBajo(feet, transform, groundMask, out var golpe);
            return SuperficieEn(feet, golpe);
        }

        internal Surface SuperficieEn(Vector3 pie, RaycastHit golpe)
        {
            if (FootstepSurface.TryZone(pie + Vector3.up * .05f, out Surface zona)) return zona;
            return golpe.collider ? Classify(golpe) : Surface.Tierra;
        }

        Surface Classify(RaycastHit hit)
        {
            Collider collider = hit.collider;
            int submesh = Submesh(hit);
            var clave = (collider, submesh);
            if (!surfaceCache.TryGetValue(clave, out var entrada))
            {
                FootstepSurface marca = null;
                for (Transform t = collider.transform; t != null; t = t.parent)
                    if (t.TryGetComponent<FootstepSurface>(out var candidata) && !candidata.IsZone) { marca = candidata; break; }
                Surface material = Surface.Tierra;
                if (!marca && !TryWords(MaterialName(collider, submesh), out material))
                {
                    Transform t = collider.transform;
                    for (int depth = 0; t != null && depth < 4; depth++, t = t.parent)
                        if (TryWords(t.name, out material)) break;
                }
                entrada = (material, marca);
                surfaceCache[clave] = entrada;
            }
            return entrada.marca ? entrada.marca.MaterialEn(hit.point) : entrada.material;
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
