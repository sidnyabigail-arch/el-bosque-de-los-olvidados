using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Mission
{
    /// <summary>El agua y las flores comparten una fase local. Solo el gato que presencia una caída puede cotejarla.</summary>
    public sealed class GardenFountainLoop : PersistentInteractable
    {
        public const string StationId = "jardin.fuente.losa";
        public const string Expedition = "jardin_expedicion_iniciada";
        public const string Observed = "jardin_fuente_observada";
        public const string Marked = "jardin_losa_marcada";
        public const string Confirmed = "jardin_marca_persistente";
        public const string ChalkFilm = "jardin.corto.huella_de_tiza";
        const string Watching = "jardin_fuente_atenta";
        const string WitnessedAgain = "jardin_gota_repetida";
        const string MarkSurvivedReset = "jardin_tiza_tras_reinicio";
        const string LocalTime = "jardin/fuente/fase";
        public const float Period = 4.8f;
        public const float Impact = 2.48f;
        [SerializeField]
        SkinnedMeshRenderer[] flowers;
        [SerializeField] SkinnedMeshRenderer[] terraceFlowers;
        [SerializeField]
        Transform spill, bead, crown, frontRipple, backRipple;
        [SerializeField]
        Transform[] drops;
        [SerializeField]
        GameObject chalk;
        [SerializeField]
        AudioSource landing;
        [SerializeField]
        PlayerInputReader player;
        [SerializeField]
        Camera view;
        Cutscene chalkFilm;
        MeshFilter chalkFilter;
        Mesh originalChalk, drawingChalk;
        SubMeshDescriptor wholeStroke;
        // Corolas bajas entre los macizos altos. La inclinación señala el siguiente recodo
        // incluso con el ciclo quieto o con movimiento reducido.
        SkinnedMeshRenderer[] pathBlooms;
        public bool PathInBloom => pathBlooms != null && pathBlooms[0].gameObject.activeSelf;
        public Vector3 FirstPathBloom => pathBlooms[0].transform.position;
        bool wasNear;
        float visibleApproach;
        int lastArchivedCycle = -1;
        public float Phase { get; private set; }
        public int Cycles { get; private set; }
        public bool ChalkVisible => chalk.activeSelf;
        public bool CanCompare => GameState.HasFlag(WitnessedAgain);

        public static string GuideText
        {
            get {
                if (GameState.HasFlag(Confirmed))
                    return GardenFawnInvestigation.Available ? GardenFawnInvestigation.GuideText : GardenRootSupport.GuideText;
                if (GameState.HasFlag(WitnessedAgain))
                    return "Compara la marca de tiza con la salpicadura, junto al brocal sur.";
                if (GameState.HasFlag(Marked))
                    return "Quédate junto a tu marca hasta que vuelva a caer la gota de la fuente.";
                if (GameState.HasFlag(Observed))
                    return "Deja una marca de tiza en la losa frente a la fuente.";
                if (GameState.HasFlag(Watching))
                    return "Mira cómo se abren las flores y dónde cae la gota. Quédate cerca de la fuente.";
                return "Cruza el arco y sigue las flores que se abren hasta el frente de la fuente.";
            }
        }

        public override string Prompt
        {
            get {
                if (GameState.HasFlag(Confirmed))
                    return "Mirar la marca de tiza";
                if (GameState.HasFlag(Marked))
                    return "Comparar la marca con la fuente";
                return GameState.HasFlag(Observed) ? "Marcar la losa con tiza" : "Observar la salpicadura";
            }
        }

        public override Availability GetAvailability(Interactor interactor, out string blockedReason)
        {
            blockedReason = null;
            if (!GameState.HasFlag(Expedition))
                return Availability.Hidden;
            if (GameState.HasFlag(Watching) && !GameState.HasFlag(Observed) || GameState.HasFlag(Marked) && !CanCompare)
            {
                blockedReason = "Mira la gota que cae después de la última flor.";
                return Availability.Blocked;
            }
            return Availability.Ready;
        }

        public override IInteractionSession Interact(Interactor interactor)
        {
            if (GetAvailability(interactor, out _) != Availability.Ready)
                return null;
            interactor.Motor.FaceTowards(spill.position - interactor.transform.position);
            if (GameState.HasFlag(Confirmed))
                Messages.Show("Las tres gotas caen en los mismos sitios. Mi huella de tiza sigue intacta.");
            else if (CanCompare)
            {
                GameState.SetFlag(Confirmed);
                Notebook.NotePlace(
                    "Fuente del Último Atardecer",
                    "Las flores se abren en tres tandas y el agua repite los tres saltos. La huella que dibujé después sigue sobre la losa. El jardín repite su recuerdo. Yo puedo añadir algo nuevo.");
                GameAudio.Play(SoundKeys.EvidenceNoted);
                Messages.Show("Mi huella sigue aquí. Por el lado de las flores bajas se puede rodear el agua hasta la escalera.");
            }
            else if (GameState.HasFlag(Observed))
            {
                bool firstMark = !GameState.HasFlag(Marked);
                GameState.SetFlag(Marked);
                chalk.SetActive(true);
                GameAudio.PlayAt(SoundKeys.Place, chalk.transform.position, 0f, .52f);
                if (firstMark)
                {
                    chalkFilm = ShowLandmark(gameObject, interactor.Motor, ChalkFilm, chalk.transform,
                        new Vector3(1.05f, 1.40f, -1.8f), (spill.position - chalk.transform.position) * .35f,
                        "Mi huella está junto al agua. Esperaré aquí.");
                    BeginChalkStroke();
                }
                Messages.Show("¿Seguirá la tiza en la losa después de la próxima gota?");
            }
            else
            {
                GameState.SetFlag(Watching);
                Messages.Show("Primero se abren las flores del camino…");
            }
            Notebook.SetObjective(GuideText);
            return null;
        }

        internal static Cutscene ShowLandmark(GameObject owner, CatMotor cat, string id, Transform landmark,
            Vector3 offset, Vector3 aim, string caption)
        {
            var film = Cutscene.CreateManual(owner, id, cat);
            film.Steps.Add(new CutsceneStep {
                kind = CutsceneStepKind.Shot, frame = CutsceneFrame.Follow, target = landmark,
                from = offset, lookAt = aim, fieldOfView = 45f, blend = .4f, stillWhenReduced = true
            });
            film.Steps.Add(new CutsceneStep {
                kind = CutsceneStepKind.Line, start = .2f, seconds = 2.6f, speaker = "Gato", text = caption
            });
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.ReturnToGame, start = 2.85f, seconds = .65f });
            film.Play();
            return film;
        }

        void BeginChalkStroke()
        {
            if (GameSettings.ReducedMotion || !chalk.TryGetComponent(out chalkFilter)) return;
            originalChalk = chalkFilter.sharedMesh;
            if (!originalChalk || !originalChalk.isReadable || originalChalk.subMeshCount != 1) return;
            // La geometría está trazada en orden: primero la palma y después los dedos.
            // Solo la copia de esta losa se dibuja. La malla del escenario queda completa.
            drawingChalk = Instantiate(originalChalk);
            wholeStroke = originalChalk.GetSubMesh(0);
            chalkFilter.sharedMesh = drawingChalk;
            AdvanceChalkStroke();
        }

        void AdvanceChalkStroke()
        {
            if (!drawingChalk) return;
            float progress = Mathf.Clamp01((chalkFilm.CurrentTime - .25f) / 1.2f);
            if (GameSettings.ReducedMotion || (chalkFilm.HasPlayed && !chalkFilm.IsPlaying) || progress >= 1f)
            {
                FinishChalkStroke();
                return;
            }
            var visible = wholeStroke;
            visible.indexCount = Mathf.FloorToInt(wholeStroke.indexCount / 3 * progress) * 3;
            drawingChalk.SetSubMesh(0, visible, MeshUpdateFlags.DontRecalculateBounds);
        }

        void FinishChalkStroke()
        {
            if (!drawingChalk) return;
            if (chalkFilter) chalkFilter.sharedMesh = originalChalk;
            Destroy(drawingChalk);
            drawingChalk = null;
        }

        protected override void OnDisable()
        {
            FinishChalkStroke();
            base.OnDisable();
        }

        void Start()
        {
            PrepareFlowerPath();
            if(GameState.HasFlag(GardenGuardian.Change)) { chalk.SetActive(GameState.HasFlag(Marked)); EndLastCycle(); return; }
            Phase = Mathf.Repeat(GameState.GetValue(LocalTime, 0f), Period);
            chalk.SetActive(GameState.HasFlag(Marked));
            if (GameState.HasFlag(Expedition))
                Notebook.SetObjective(GuideText);
            DrawCycle();
        }

        void PrepareFlowerPath()
        {
            if (flowers.Length == 0 || terraceFlowers == null || terraceFlowers.Length == 0) return;
            pathBlooms = new SkinnedMeshRenderer[terraceFlowers.Length];
            var previous = flowers[flowers.Length - 1].transform;
            for (int i = 0; i < terraceFlowers.Length; i++)
            {
                var next = terraceFlowers[i].transform;
                var bloom = Instantiate(terraceFlowers[i], next.parent);
                bloom.name = "Corolas bajas hacia el siguiente macizo";
                bloom.transform.position = Vector3.Lerp(previous.position, next.position, .55f);
                Vector3 direction = Vector3.ProjectOnPlane(next.position - previous.position, Vector3.up);
                bloom.transform.rotation = Quaternion.LookRotation(direction) * Quaternion.Euler(20f, 0, 0);
                bloom.transform.localScale *= .64f;
                bloom.gameObject.SetActive(GameState.HasFlag(Confirmed));
                pathBlooms[i] = bloom;
                previous = next;
            }
        }

        public void EndLastCycle()
        {
            bead.gameObject.SetActive(false);
            crown.gameObject.SetActive(false);
            frontRipple.gameObject.SetActive(false);
            backRipple.gameObject.SetActive(false);
            foreach (var drop in drops) drop.gameObject.SetActive(false);
            foreach (var flower in flowers) flower.SetBlendShapeWeight(0,100);
            foreach (var flower in terraceFlowers) flower.SetBlendShapeWeight(0,100);
            if (pathBlooms != null)
                foreach (var bed in pathBlooms) bed.SetBlendShapeWeight(0, 100f);
            enabled = false;
        }

        void Update()
        {
            AdvanceChalkStroke();
            if ((!player.IsGameplay && !GameState.HasFlag(GardenGuardian.Change)) || Time.deltaTime <= 0f)
                return;
            if (GameState.HasFlag(GardenGuardian.Change) && lastArchivedCycle < 0) lastArchivedCycle = Cycles;
            if (lastArchivedCycle >= 0 && Cycles > lastArchivedCycle)
            {
                EndLastCycle();
                return;
            }
            float last = Phase;
            Phase += Time.deltaTime;
            if (Phase >= Period)
            {
                Phase %= Period;
                Cycles++;
                if (GameState.HasFlag(Marked))
                    GameState.SetFlag(MarkSurvivedReset);
            }
            bool near = (player.transform.position - transform.position).sqrMagnitude < 3.4f * 3.4f;
            if (near)
            {
                Vector3 screen = view.WorldToViewportPoint(spill.position);
                near = screen.z > 0 && screen.x > .03f && screen.x < .97f && screen.y > .05f && screen.y < .95f;
            }
            visibleApproach = near && wasNear ? visibleApproach + Time.deltaTime : 0f;
            wasNear = near;
            if (last < Impact && Phase >= Impact)
            {
                if ((player.transform.position - spill.position).sqrMagnitude < 196f && GameAudio.EffectsVolume > 0)
                    landing.PlayOneShot(landing.clip, GameAudio.EffectsVolume * .82f);
                if (visibleApproach >= .15f && GameState.HasFlag(Expedition) && GameState.HasFlag(Watching))
                {
                    if (!GameState.HasFlag(Observed))
                    {
                        GameState.SetFlag(Observed);
                        Notebook.SetObjective(GuideText);
                        Messages.Show("Una gota se divide en tres. ¿Volverán a caer en los mismos sitios?");
                    }
                    else if (GameState.HasFlag(MarkSurvivedReset) && !CanCompare)
                    {
                        GameState.SetFlag(WitnessedAgain);
                        Notebook.SetObjective(GuideText);
                        Messages.Show("El mismo salto. Mira la losa que marcaste.");
                    }
                }
            }
            if (GameState.HasFlag(Expedition))
                GameState.SetValue(LocalTime, Phase);
            DrawCycle();
        }

        static float Ease(float t) => Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t));

        void DrawCycle()
        {
            bool reduced = Vfx.Vfx.ReducedMotion;
            for (int i = 0; i < flowers.Length; i++)
            {
                float age = Phase - i * .48f - .14f;
                float opening = Ease(age / .48f) * (1f - Ease((age - 1.60f) / .68f));
                flowers[i].SetBlendShapeWeight(0, opening * 100f);
            }
            if (terraceFlowers != null)
                for (int i = 0; i < terraceFlowers.Length; i++)
                {
                    float age = Phase - .45f - i * .58f;
                    float opening = GameState.HasFlag(Confirmed) ? Ease(age / .52f) * (1f - Ease((age - 1.58f) / .74f)) : 0f;
                    terraceFlowers[i].SetBlendShapeWeight(0, 100f * opening);
                    if (pathBlooms != null)
                    {
                        var low = pathBlooms[i];
                        bool visible = GameState.HasFlag(Confirmed);
                        if (low.gameObject.activeSelf != visible) low.gameObject.SetActive(visible);
                        if (visible)
                        {
                            float between = age + .29f;
                            float wave = Ease(between / .52f) * (1f - Ease((between - 1.58f) / .74f));
                            low.SetBlendShapeWeight(0, reduced ? 82f : 55f + 45f * wave);
                        }
                    }
                }
            float after = Phase - Impact;
            float fall = Mathf.Clamp01((after + .76f) / .76f);
            bool falling = after >= -.76f && after < 0f;
            if (Visible(bead, falling))
            {
                Vector3 lip = new Vector3(-.22f, .91f, .20f);
                bead.localPosition = new Vector3(lip.x * (1 - fall), lip.y * (1 - fall * fall), lip.z * (1 - fall));
                bead.localScale = new Vector3(.13f, .17f + .10f * fall, .13f) * Ease(fall * 5);
            }
            float rise = Mathf.Clamp01(after / .58f);
            if (Visible(crown, after >= 0 && after < .58f))
                crown.localScale =
                    new Vector3(.37f + .48f * rise, Mathf.Sin(Mathf.PI * rise) * (reduced ? .23f : .48f), .37f + .48f * rise);
            Ripple(frontRipple, after, .86f, .58f);
            Ripple(backRipple, after - .21f, 1f, .45f);
            for (int i = 0; i < drops.Length; i++)
            {
                float t = (after - .055f * i) / (.57f + .055f * i);
                if (!Visible(drops[i], t >= 0 && t < 1))
                    continue;
                float angle = (-132f + i * 59f) * Mathf.Deg2Rad;
                float distance = (.28f + .09f * i) * t;
                drops[i].localPosition =
                    new Vector3(Mathf.Cos(angle) * distance, .065f + 4f * (reduced ? .16f : .43f + .09f * i) * t * (1f - t),
                                Mathf.Sin(angle) * distance);
                float size = .115f * (1f - .28f * t);
                drops[i].localScale = new Vector3(size, size * (1.25f + .45f * Mathf.Abs(2f * t - 1)), size);
            }
        }

        static void Ripple(Transform ripple, float age, float life, float radius)
        {
            if (!Visible(ripple, age >= 0 && age < life))
                return;
            float t = Mathf.Clamp01(age / life);
            float width = (.12f + Ease(t) * radius);
            ripple.localScale = new Vector3(width, 1f, width);
            // La ondulación vuelve a hundirse bajo la superficie del agua al disiparse.
            ripple.localPosition = new Vector3(0f, .016f - .065f * Ease((t - .57f) / .43f), 0f);
        }

        static bool Visible(Transform t, bool visible)
        {
            if (t.gameObject.activeSelf != visible)
                t.gameObject.SetActive(visible);
            return visible;
        }
    }
}
