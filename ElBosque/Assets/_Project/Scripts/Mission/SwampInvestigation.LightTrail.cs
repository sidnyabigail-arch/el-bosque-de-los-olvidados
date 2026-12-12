using ElBosque.Audio;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    public sealed partial class SwampInvestigation
    {
        const string RaisedLamp = "pantano.raiz.alumbrada";
        const string TrailProgress = "pantano/raiz/nudos";
        const string EchoFilm = "pantano.corto.voz_en_el_vidrio";
        static readonly Color WetBark = new Color(.28f, .19f, .10f);
        static readonly Color LitSap = new Color(1f, .77f, .37f);
        [SerializeField] Material casetaWood, casetaGlass;
        Transform sash, secondGlint;

        Transform trailProps;
        PlayerInputReader lampInput;
        readonly LineRenderer[] forks = new LineRenderer[3];
        readonly LineRenderer[] sap = new LineRenderer[4];
        MaterialPropertyBlock sapTint;
        bool heardDrain;
        float lightExposure;
        int observedStage;

        internal int LitKnots => Mathf.Clamp(Mathf.RoundToInt(GameState.GetValue(TrailProgress, 0)), 0, 2);
        internal bool TrackingLight => Has(RaisedLamp) && !Has(Echo);
        internal Vector3 ForkFoot => timoWalk[timoWalk.Length - 3].position;
        internal Vector3 DrainFoot => timoWalk[timoWalk.Length - 4].position;
        internal Vector3 ReturnFoot => timoWalk[timoWalk.Length - 2].position;
        internal Vector3 GlassFoot => window.position;
        internal bool HeardDrain => heardDrain;

        void FitWindow()
        {
            if (!window || !casetaWood || !casetaGlass || sash || timoWalk.Length < 4) return;
            Vector3 facing = Vector3.ProjectOnPlane(ForkFoot - window.position, Vector3.up).normalized;
            sash = new GameObject("Ventana del mostrador de la herbolaria").transform;
            sash.SetPositionAndRotation(window.position + facing * .14f, Quaternion.LookRotation(facing));
            sash.SetParent(window, true);
            Transform Piece(string label, PrimitiveType shape, Vector3 position, Vector3 size, Material finish)
            {
                var piece = GameObject.CreatePrimitive(shape);
                piece.name = label;
                var collision = piece.GetComponent<Collider>();
                collision.enabled = false;
                Destroy(collision);
                piece.transform.SetParent(sash, false);
                piece.transform.localPosition = position;
                piece.transform.localScale = size;
                piece.GetComponent<Renderer>().sharedMaterial = finish;
                return piece.transform;
            }
            // El mostrador original es abierto. Las jambas descansan en el entablado,
            // y la tetera y las tazas siguen viéndose detrás del cristal.
            for (int edge = -1; edge <= 1; edge += 2)
            {
                Piece("Jamba", PrimitiveType.Cube, new Vector3(edge*.49f,.64f,0), new Vector3(.063f,1.28f,.078f), casetaWood);
                Piece("Pie de jamba", PrimitiveType.Cube, new Vector3(edge*.49f,.12f,0), new Vector3(.085f,.16f,.095f), casetaWood);
            }
            Piece("Alféizar", PrimitiveType.Cube, new Vector3(0,.50f,.012f), new Vector3(1.09f,.072f,.14f), casetaWood);
            Piece("Dintel", PrimitiveType.Cube, new Vector3(0,1.26f,0), new Vector3(1.05f,.07f,.086f), casetaWood);
            Piece("Travesaño del vidrio", PrimitiveType.Cube, new Vector3(0,1.055f,0), new Vector3(.94f,.026f,.052f), casetaWood);
            Piece("Parteluz", PrimitiveType.Cube, new Vector3(-.13f,.89f,0), new Vector3(.027f,.69f,.052f), casetaWood);
            Piece("Cristal antiguo", PrimitiveType.Quad, new Vector3(0,.875f,-.012f), new Vector3(.94f,.69f,1), casetaGlass);
            if (glintRoute != null && glintRoute.Length > 0)
            {
                glintRoute[glintRoute.Length - 1].position = sash.TransformPoint(.13f,.82f,.025f);
                var vein = luminousRoot ? luminousRoot.GetComponentInChildren<LineRenderer>(true) : null;
                if (vein && vein.positionCount > 0)
                {
                    Vector3 end = glintRoute[glintRoute.Length - 1].position;
                    vein.SetPosition(vein.positionCount - 1, vein.useWorldSpace ? end : vein.transform.InverseTransformPoint(end));
                }
                if (movingGlint)
                {
                    secondGlint = Instantiate(movingGlint, sash);
                    secondGlint.name = "Segunda señal fija en el vidrio";
                    secondGlint.position = sash.TransformPoint(.35f,.87f,.025f);
                    secondGlint.gameObject.SetActive(false);
                }
            }
        }

        string LampObjective => LitKnots switch
        {
            0 => "Acerca la mecha a la raíz que asoma entre las tablas, en la curva detrás de Timo.",
            1 => "Desde la horquilla salen dos raíces. Sigue con la lámpara la que contesta dos veces.",
            _ => "La savia corre hacia la caseta. Lleva la mecha hasta el marco de la ventana."
        };

        internal void RaiseLamp()
        {
            if (Has(Echo))
            {
                HearTimo(window.position, true);
                Messages.Show("El mismo «¿escuchas?» sale del marco vacío.");
                return;
            }
            if (!TrackingLight)
            {
                GameState.SetFlag(RaisedLamp);
                HearTimo(window.position, true);
                GameAudio.PlayAt(SoundKeys.DialClick, window.position);
            }
            Messages.Show(LampObjective);
            Notebook.SetObjective(LampObjective);
        }

        static void Tint(LineRenderer line, MaterialPropertyBlock block, Color color)
        {
            block.SetColor("_BaseColor", color);
            block.SetColor("_Color", color);
            line.SetPropertyBlock(block);
        }

        LineRenderer Strand(string title, Material material, float width, Color color)
        {
            var part = new GameObject(title);
            part.transform.SetParent(trailProps, false);
            var line = part.AddComponent<LineRenderer>();
            line.useWorldSpace = true;
            line.widthMultiplier = width;
            line.numCapVertices = 4;
            line.numCornerVertices = 4;
            line.sharedMaterial = material;
            line.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            Tint(line, sapTint, color);
            return line;
        }

        void LayTrail()
        {
            if (trailProps || !window || !luminousRoot || timoWalk.Length < 4) return;
            var painted = luminousRoot.GetComponentInChildren<LineRenderer>(true);
            if (!painted) return;
            lampInput = traveller ? traveller.GetComponent<PlayerInputReader>() : null;
            trailProps = new GameObject("Raíces que pasan bajo la pasarela").transform;
            trailProps.SetParent(transform, false);
            sapTint = new MaterialPropertyBlock();
            // Sobre el mismo canto de la pasarela: la bifurcación se lee desde el rellano seguro.
            Vector3 ledge = Vector3.Cross(Vector3.up, (ReturnFoot - ForkFoot).normalized) * .26f + Vector3.up * .09f;
            Vector3 start = ForkFoot + ledge, turn = ReturnFoot + ledge;
            for (int i = 0; i < forks.Length; i++)
            {
                Vector3 a = i == 2 ? turn : start;
                Vector3 b = i == 0 ? DrainFoot + ledge : i == 1 ? turn : (glintRoute != null && glintRoute.Length > 0 ? glintRoute[0].position : GlassFoot) + Vector3.up * .04f;
                var root = forks[i] = Strand("Veta de raíz", painted.sharedMaterial, .052f, WetBark);
                Vector3 side = Vector3.Cross(Vector3.up, (b - a).normalized);
                root.positionCount = 11;
                root.widthCurve = AnimationCurve.EaseInOut(0, 1, 1, .68f);
                for (int k = 0; k < root.positionCount; k++)
                {
                    float t = (float)k / (root.positionCount - 1);
                    float bend = Mathf.Sin(t * Mathf.PI) * (.10f + .13f * Mathf.Sin(t * 7.5f + i));
                    root.SetPosition(k, Vector3.Lerp(a, b, t) + side * bend);
                }
            }
            for (int i = 0; i < sap.Length; i++)
            {
                sap[i] = Strand("Pulso bajo la corteza", painted.sharedMaterial, .075f, LitSap);
                sap[i].positionCount = 2;
            }
        }

        static Vector3 Along(LineRenderer branch, float fraction)
        {
            float t = Mathf.Clamp01(fraction) * (branch.positionCount - 1);
            int leg = Mathf.Min(Mathf.FloorToInt(t), branch.positionCount - 2);
            return Vector3.Lerp(branch.GetPosition(leg), branch.GetPosition(leg + 1), t - leg) + Vector3.up * .025f;
        }

        bool SampleWindowLight(out float fraction)
        {
            if (TrackingLight)
            {
                // El vidrio enseña su llamada antes de que haya que escoger un ramal.
                if (ElBosque.Vfx.Vfx.ReducedMotion) { fraction = 1f; return true; }
                float elapsed = Mathf.Repeat(Time.time - (echoUntil - 1.35f), 2.9f);
                float stroke = elapsed < .68f ? elapsed : elapsed - .88f;
                fraction = Mathf.Clamp01(stroke / .68f);
                return stroke >= 0f && stroke < .68f;
            }
            fraction = ElBosque.Vfx.Vfx.ReducedMotion ? 1f : Mathf.Clamp01(1f - (echoUntil - Time.time) / 1.35f);
            return Has(Echo) && Time.time < echoUntil;
        }

        void DrawTrail(int stage)
        {
            // El ramal del desagüe da un golpe, el del vidrio dos. Ambos se distinguen en silencio.
            float beat = ElBosque.Vfx.Vfx.ReducedMotion ? .66f : Mathf.Repeat(Time.time * .48f, 1f);
            for (int i = 0; i < sap.Length; i++)
            {
                var branch = forks[i == 0 ? 0 : i < 3 ? 1 : 2];
                float t = i == 2 ? beat - .19f : beat;
                var light = sap[i];
                light.enabled = i == 3 ? stage == 2 : stage == 1 && t >= 0;
                if (!light.enabled) continue;
                light.SetPosition(0, Along(branch, t - .07f));
                light.SetPosition(1, Along(branch, t));
            }
            // La horquilla respira primero para que se pueda encontrar desde la ventana.
            if (stage == 0)
            {
                var light = sap[0];
                light.enabled = true;
                light.SetPosition(0, Along(forks[1], 0f));
                light.SetPosition(1, Along(forks[1], .11f + beat * .04f));
            }
        }

        bool UnderLamp(Vector3 feet, float radius)
        {
            Vector3 delta = cat.position - feet;
            return Mathf.Abs(delta.y) < 1.1f && delta.x * delta.x + delta.z * delta.z < radius * radius;
        }

        void FollowLight()
        {
            bool visible = TrackingLight && AtTheHut && Has(Lamp);
            if (visible) LayTrail();
            if (trailProps && trailProps.gameObject.activeSelf != visible) trailProps.gameObject.SetActive(visible);
            if (!visible || !cat || !window || timoWalk.Length < 4) return;
            int stage = LitKnots;
            if (trailProps) DrawTrail(stage);
            // La luz sigue en la mano durante el paso de ISO a tercera persona.
            if (!traveller || (lampInput && !lampInput.IsGameplay && lampInput.Context != InputContext.Transition)) return;
            if (stage == 1 && UnderLamp(DrainFoot, .8f) && !heardDrain)
            {
                heardDrain = true;
                GameAudio.PlayAt(SoundKeys.DialClick, DrainFoot);
                Messages.Show("Un solo toque. Bajo esta tabla sólo gotea agua. En la otra raíz, la luz vuelve por parejas.");
            }
            Vector3 goal = stage == 0 ? ForkFoot : stage == 1 ? ReturnFoot : GlassFoot;
            bool lit = UnderLamp(goal, stage == 2 ? 1.05f : .79f);
            if (stage != observedStage || !lit) lightExposure = 0f;
            observedStage = stage;
            if (!lit) return;
            lightExposure += Time.deltaTime;
            if (lightExposure < .34f) return;
            lightExposure = 0;
            if (stage != 2)
            {
                GameState.SetValue(TrailProgress, stage + 1);
                GameAudio.PlayAt(SoundKeys.DialClick, goal);
                Messages.Show(stage == 0 ? "La mecha descubre una horquilla. Por una raíz pasa un destello y por la otra pasan dos, como en el vidrio." :
                    "Dos destellos bajo tus patas. La raíz dobla hacia la ventana.");
                Notebook.SetObjective(LampObjective);
                SaveCheckpoint("La raíz que lleva la voz");
                return;
            }
            GameState.SetFlag(Echo);
            trailProps?.gameObject.SetActive(false);
            HearTimo(window.position, true);
            RecordVoices();
            Notebook.SetObjective(LocalQuestion);
            SaveCheckpoint("La voz que repite el vidrio");
            ShowWindowEcho();
        }

        internal void RecordVoices()
        {
            if (Voices)
                Notebook.NotePlace("La voz en dos sitios",
                    "El gesto de Timo coincide con su voz. Por la raíz de los dos destellos, la misma frase llega a la ventana vacía.");
        }

        void ShowWindowEcho()
        {
            if (!traveller || GameState.IsConsumed(EchoFilm)) return;
            Vector3 shore = Vector3.ProjectOnPlane(ForkFoot - window.position, Vector3.up).normalized;
            Vector3 side = Vector3.Cross(shore, Vector3.up);
            Transform glass = glintRoute != null && glintRoute.Length > 0 ? glintRoute[glintRoute.Length - 1] : window;
            var film = Cutscene.CreateManual(gameObject, EchoFilm, traveller);
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.Shot, frame = CutsceneFrame.Follow, target = glass,
                from = shore * .80f + side * .84f + Vector3.up * .38f, lookAt = Vector3.up * .03f, fieldOfView = 48,
                blend = .22f, stillWhenReduced = true });
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.Line, start = .18f, seconds = 1.65f,
                speaker = "Desde el vidrio", text = "¿Escuchas?" });
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.Shot, start = 1.85f, frame = CutsceneFrame.Follow,
                target = timo, from = shore * 1.65f + side * 1.65f + Vector3.up * 1.35f,
                lookAt = Vector3.up * .55f, fieldOfView = 46, blend = .3f, stillWhenReduced = true });
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.Turn, start = 1.85f, seconds = .38f,
                target = timo, target2 = traveller.transform });
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.Animate, start = 2f, seconds = 1.6f,
                target = timo, clip = "Senalar" });
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.Line, start = 1.98f, seconds = 2.4f,
                speaker = "Timo", text = "Si me oyes pedir ayuda, mira primero si sigo a tu lado." });
            film.Steps.Add(new CutsceneStep { kind = CutsceneStepKind.ReturnToGame, start = 4.5f, seconds = .55f });
            windowEchoFilm = film;
            if (ambientVoiceCaption != null)
                FindAnyObjectByType<HudView>()?.DismissToast(ambientVoiceCaption);
            film.Play();
        }
    }
}
