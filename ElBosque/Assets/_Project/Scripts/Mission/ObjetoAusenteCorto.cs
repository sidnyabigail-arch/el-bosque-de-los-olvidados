using System.Collections;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// C01.05: el cobertizo del este que se deshace. El corto solo dirige (<see cref="Brotar"/> y <see cref="Deshacer"/> son sus
    /// eventos); este componente anima las piezas, fija el estado final al omitir o cargar (<see cref="Settle"/>) y apunta la
    /// segunda contradicción una sola vez (<see cref="Apply"/>).
    /// Con movimiento reducido (Vfx.ReducedMotion) no hay raíces que crezcan, ni tiras que vuelen, ni vibración: las raíces
    /// aparecen quietas y el cobertizo se funde a luz pálida y deja paso a la hierba.
    /// </summary>
    public sealed class ObjetoAusenteCorto : MonoBehaviour
    {
        [SerializeField] GameObject objectVisual;
        [SerializeField] GameObject roots;
        [SerializeField] GameObject smoothGrass;
        [Tooltip("Colisiones del cobertizo: dejan de existir con él.")]
        [SerializeField] Collider[] solids = new Collider[0];
        [Tooltip("Tiras de pared, tejado, puerta y trastos, en el orden en que se despegan.")]
        [SerializeField] Transform[] strips = new Transform[0];
        [Tooltip("Cimiento y estructura: se hunden cuando ya no quedan tiras.")]
        [SerializeField] Transform[] core = new Transform[0];
        [Tooltip("Raíces blancas con el pivote en su nacimiento: crecen desde ahí hasta su forma.")]
        [SerializeField] Transform[] rootPieces = new Transform[0];

        public const string EvidenceFlag = "contradiccion_objeto_este";
        /// <summary>Elecciones de Pip durante el corto C01.05. Son flags para que SaveSystem las conserve.</summary>
        public const string PipAskedFlag = "c01.pip_pregunta_cobertizo";
        public const string PipSkippedFlag = "c01.pip_no_pregunta_cobertizo";
        const float RootGrowSeconds = 1.5f, RootStagger = .11f;
        const float ShakeSeconds = .6f, StripStagger = .045f, StripSeconds = 1.05f, SinkSeconds = 1.0f, RetractSeconds = .7f;
        const float FadeSeconds = .9f;
        static readonly int BaseEmission = Shader.PropertyToID("_EmissionColor");
        static readonly Color PaleLight = new Color(.86f, .90f, 1f);

        struct Pose
        {
            public Vector3 position, scale;
            public Quaternion rotation;
        }

        Pose[] stripPose, corePose, rootPose;
        Vector3 shedPosition, grassScale = Vector3.one;
        MaterialPropertyBlock block;
        Renderer[] shedRenderers;

        void Awake()
        {
            stripPose = Capture(strips);
            corePose = Capture(core);
            rootPose = Capture(rootPieces);
            if (objectVisual != null) shedPosition = objectVisual.transform.localPosition;
            if (smoothGrass != null) grassScale = smoothGrass.transform.localScale;
        }

        IEnumerator Start()
        {
            // El síntoma puede pasar fuera de la vista del gato. Al amanecer desaparece
            // el cobertizo también en esa rama, sin registrar una contradicción que no vio.
            if (!GameState.HasFlag(EvidenceFlag) && !HaAmanecido())
                yield return new WaitUntil(HaAmanecido);
            Settle();
        }

        static bool HaAmanecido() => NightSequence.Current == NightSequence.Step.Dawn || GameState.HasFlag("amanecer");

        static Pose[] Capture(Transform[] pieces)
        {
            var poses = new Pose[pieces.Length];
            for (int i = 0; i < pieces.Length; i++)
                if (pieces[i] != null)
                    poses[i] = new Pose { position = pieces[i].localPosition, rotation = pieces[i].localRotation, scale = pieces[i].localScale };
            return poses;
        }

        static void Restore(Transform[] pieces, Pose[] poses)
        {
            for (int i = 0; i < pieces.Length; i++)
                if (pieces[i] != null)
                {
                    pieces[i].SetLocalPositionAndRotation(poses[i].position, poses[i].rotation);
                    pieces[i].localScale = poses[i].scale;
                }
        }

        // ---------- Pasos del corto ----------

        /// <summary>Las raíces blancas asoman bajo la hierba y se enroscan al cobertizo.</summary>
        public void Brotar()
        {
            if (roots == null) return;
            roots.SetActive(true);
            Restore(rootPieces, rootPose);
            if (ElBosque.Vfx.Vfx.ReducedMotion || rootPieces.Length == 0) return;
            StartCoroutine(Grow());
        }

        /// <summary>El cobertizo vibra y se deshace en tiras y luz pálida; las raíces lo hunden y se retiran.</summary>
        public void Deshacer()
        {
            if (objectVisual == null || !objectVisual.activeSelf) return;
            StartCoroutine(ElBosque.Vfx.Vfx.ReducedMotion ? Fade() : Undo());
        }

        /// <summary>Estado final sin animación (al cargar y al omitir): hierba lisa y nada más.</summary>
        public void Settle()
        {
            StopAllCoroutines();
            ClearGlow();
            if (objectVisual != null) objectVisual.SetActive(false);
            if (roots != null) roots.SetActive(false);
            if (smoothGrass != null)
            {
                smoothGrass.transform.localScale = grassScale;
                smoothGrass.SetActive(true);
            }
            foreach (Collider solid in solids)
                if (solid != null) solid.enabled = false;
        }

        /// <summary>Fin del corto (visto u omitido): estado final y, la primera vez, bandera, nota y objetivo del guion.</summary>
        public void Apply()
        {
            bool first = !GameState.HasFlag(EvidenceFlag);
            Settle();
            if (!first) return;
            GameState.SetFlag(EvidenceFlag);
            string note = GameState.HasFlag(PipAskedFlag)
                ? "En el este había un cobertizo con un farol. Lo vi deshacerse entre raíces blancas. Pip dice que nunca existió."
                : "En el este había un cobertizo con un farol. Lo vi deshacerse entre raíces blancas. Pip pasó de largo.";
            Notebook.NotePlace("Este de Valdara", note);
            Notebook.SetObjective(ValdaraGuide.Current().ForNotebook);
        }

        // ---------- Animación ----------

        IEnumerator Grow()
        {
            foreach (Transform piece in rootPieces)
                if (piece != null) piece.localScale = Vector3.zero;
            float total = RootGrowSeconds + rootPieces.Length * RootStagger;
            for (float time = 0f; time < total; time += Time.deltaTime)
            {
                for (int i = 0; i < rootPieces.Length; i++)
                {
                    if (rootPieces[i] == null) continue;
                    float k = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((time - i * RootStagger) / RootGrowSeconds));
                    rootPieces[i].localScale = rootPose[i].scale * k;
                }
                yield return null;
            }
            Restore(rootPieces, rootPose);
        }

        IEnumerator Undo()
        {
            Transform shed = objectVisual.transform;
            // 1. Vibra, cada vez más.
            for (float time = 0f; time < ShakeSeconds; time += Time.deltaTime)
            {
                float amplitude = .014f * (time / ShakeSeconds);
                shed.localPosition = shedPosition + new Vector3(Mathf.Sin(time * 71f), 0f, Mathf.Cos(time * 83f)) * amplitude;
                yield return null;
            }
            shed.localPosition = shedPosition;
            foreach (Collider solid in solids)
                if (solid != null) solid.enabled = false;

            // 2. Las tiras se despegan una a una, ligeras y con luz pálida.
            float total = StripSeconds + strips.Length * StripStagger;
            for (float time = 0f; time < total; time += Time.deltaTime)
            {
                for (int i = 0; i < strips.Length; i++)
                {
                    Transform strip = strips[i];
                    if (strip == null) continue;
                    float k = Mathf.Clamp01((time - i * StripStagger) / StripSeconds);
                    if (k <= 0f) continue;
                    Vector3 flat = new Vector3(stripPose[i].position.x, 0f, stripPose[i].position.z);
                    Vector3 outward = flat.sqrMagnitude > .01f ? flat.normalized : Vector3.back;
                    float spin = Mathf.Sin(i * 12.9898f) * 42f;
                    float ease = k * k;
                    strip.localPosition = stripPose[i].position + Vector3.up * (.15f * k + 1.1f * ease) + outward * (.45f * ease);
                    strip.localRotation = stripPose[i].rotation * Quaternion.Euler(spin * k, spin * .6f * k, -spin * .8f * k);
                    strip.localScale = stripPose[i].scale * Mathf.Max(0f, 1f - ease * ease);
                    Glow(strip, Mathf.Sin(k * Mathf.PI) * 1.6f);
                }
                yield return null;
            }
            foreach (Transform strip in strips)
                if (strip != null) strip.gameObject.SetActive(false);

            // 3. Lo que queda (cimiento y estructura) se hunde bajo las raíces.
            for (float time = 0f; time < SinkSeconds; time += Time.deltaTime)
            {
                float k = Mathf.SmoothStep(0f, 1f, time / SinkSeconds);
                for (int i = 0; i < core.Length; i++)
                {
                    if (core[i] == null) continue;
                    core[i].localPosition = corePose[i].position + Vector3.down * (1.3f * k);
                    core[i].localScale = corePose[i].scale * (1f - .35f * k);
                }
                yield return null;
            }
            objectVisual.SetActive(false);

            // 4. Las raíces se retiran bajo la hierba y queda una franja lisa.
            smoothGrass.transform.localScale = grassScale * .55f;
            smoothGrass.SetActive(true);
            for (float time = 0f; time < RetractSeconds; time += Time.deltaTime)
            {
                float k = Mathf.SmoothStep(0f, 1f, time / RetractSeconds);
                for (int i = 0; i < rootPieces.Length; i++)
                    if (rootPieces[i] != null) rootPieces[i].localScale = rootPose[i].scale * (1f - k);
                smoothGrass.transform.localScale = Vector3.Lerp(grassScale * .55f, grassScale, k);
                yield return null;
            }
            roots.SetActive(false);
            smoothGrass.transform.localScale = grassScale;
        }

        /// <summary>Movimiento reducido: sin vuelo ni vibración; el cobertizo se funde a luz pálida y la hierba reaparece.</summary>
        IEnumerator Fade()
        {
            for (float time = 0f; time < FadeSeconds; time += Time.deltaTime)
            {
                GlowAll(Mathf.SmoothStep(0f, 1f, time / FadeSeconds) * 1.4f);
                yield return null;
            }
            objectVisual.SetActive(false);
            roots.SetActive(false);
            foreach (Collider solid in solids)
                if (solid != null) solid.enabled = false;
            ClearGlow();
            smoothGrass.transform.localScale = grassScale;
            smoothGrass.SetActive(true);
        }

        // ---------- Luz pálida ----------

        void GlowAll(float amount)
        {
            if (shedRenderers == null) shedRenderers = objectVisual.GetComponentsInChildren<Renderer>(true);
            if (block == null) block = new MaterialPropertyBlock();
            block.SetColor(BaseEmission, PaleLight * amount);
            foreach (Renderer shedRenderer in shedRenderers) shedRenderer.SetPropertyBlock(block);
        }

        void Glow(Transform piece, float amount)
        {
            if (block == null) block = new MaterialPropertyBlock();
            block.SetColor(BaseEmission, PaleLight * amount);
            foreach (Renderer pieceRenderer in piece.GetComponentsInChildren<Renderer>(true)) pieceRenderer.SetPropertyBlock(block);
        }

        void ClearGlow()
        {
            if (objectVisual == null) return;
            foreach (Renderer shedRenderer in objectVisual.GetComponentsInChildren<Renderer>(true)) shedRenderer.SetPropertyBlock(null);
            shedRenderers = null;
        }
    }
}
