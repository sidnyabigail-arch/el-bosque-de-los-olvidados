using System;
using System.Collections.Generic;
using System.Text;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>
    /// Reproduce un <see cref="ComicAsset"/> como una historieta que recorre una cámara: las páginas son lienzos con
    /// las viñetas en su sitio (rectángulos, polígonos inclinados, a sangre, giradas y por capas, con personajes
    /// recortados que pisan los marcos); la cámara encuadra una viñeta, la hace aparecer, deja leer sus textos y
    /// viaja a la siguiente. Al acabar una página se abre a la página entera y pasa a la siguiente; al final, el
    /// rótulo de cierre sobre negro. Confirmar (o un clic) avanza; sin pulsar nada no avanza solo. Cancelar abre las opciones para omitir una página o el cómic.
    /// Todo se construye por código sobre el UIDocument del mismo objeto. Las viñetas se dibujan con mallas
    /// (<see cref="ComicShape"/>), porque UI Toolkit solo recorta rectángulos. Las cajas de texto viven dentro de la
    /// viñeta, en unidades de página, con un tamaño calculado para que en pantalla, con su viñeta encuadrada, salgan
    /// siempre igual de grandes.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    [DefaultExecutionOrder(210)]
    public class ComicView : MonoBehaviour
    {
        // Página y cámara. Las páginas están una al lado de otra, como hojas sobre una mesa oscura, separadas por una
        // calle ancha: pasar de página es un viaje de la cámara de una hoja a la siguiente.
        const float PageGap = 360f;
        const float FrameMarginX = 0.07f;   // margen alrededor de la viñeta encuadrada, en fracción de la pantalla
        const float FrameMarginY = 0.085f;
        const float CameraMargin = 0.02f;   // margen cuando la viñeta dice qué encuadrar
        const float OverviewMargin = 0.035f;
        const float MaxScale = 3.2f;
        // Tiempos (segundos, tiempo real)
        const float OpeningFade = 0.35f;
        const float OverviewMove = 0.45f;    // solo al final: la última página entera antes del rótulo
        const float OverviewHold = 0.65f;
        const float PageTurnMove = 0.55f;
        const float PageTurnArc = 0.12f;    // cuánto se curva el viaje entre páginas (fracción de la distancia)
        const float PageTurnView = 0.72f;   // a mitad del viaje se ven unas 0,72 alturas de página
        const float LeftPageDim = 0.45f;    // atenuado de la hoja que queda atrás
        const float EntranceSeconds = 0.28f;
        const float RiderDelay = 0.07f;     // los recortes aparecen un poco después que su viñeta
        const float CutSeconds = 0.24f;
        const float TitleBlackout = 0.35f;
        const float TitleIn = 0.55f;
        const float TitleHold = 1.5f;
        const float AmbienceFade = 1.8f;
        // Tamaños EN PANTALLA (unidades del panel de UI: 1 = 1 px a 1920×1080). Letra redonda (Alegreya) en minúsculas,
        // con mayúscula solo donde la lleva el texto; las líneas, de unas 30–34 letras. El ancho de la caja sale del
        // ancho medio de una letra en un texto en castellano: 0,41 em en Alegreya y 0,37 em en su itálica. El
        // interlineado lo da la fuente (1,36 em); entre frases (los saltos de línea del texto) hay algo más de aire.
        const float CaptionFontPx = 32f;
        const float LetterFontPx = 33f;
        const float BalloonFontPx = 32f;
        const float RomanCharEm = 0.41f;
        const float ItalicCharEm = 0.37f;
        const float CaptionLineChars = 34f;
        const float LetterLineChars = 36f;
        const float BalloonLineChars = 30f;
        const float SentenceGapEm = 0.3f;   // espacio de más entre frases, en fracción del cuerpo de letra
        const float CaptionInsetPx = 18f;
        const float CaptionGapPx = 14f;     // separación entre dos textos apilados de una misma viñeta
        // Al salir un texto nuevo, los anteriores de la viñeta se atenúan: la tinta se acerca al papel lo justo para
        // que se note cuál es el nuevo sin bajar de un contraste de 4,5:1.
        const float CaptionDimInk = 0.3f;
        // Una frase que pasa poco del largo de línea (hasta un 12 %: 38 letras en el narrador) no se parte en dos.
        const float ShortSentenceSlack = 1.12f;
        const float CaptionDimSeconds = 0.35f;

        static readonly Color OutsideColor = new Color(0.028f, 0.026f, 0.033f); // la mesa
        static readonly Color PlaceholderColor = new Color(0.22f, 0.26f, 0.32f);

        [SerializeField] PlayerInputReader input;
        [Tooltip("Sin sacudidas, deslizamientos, empujes ni partículas: la cámara corta con un fundido en vez de viajar.")]
        [SerializeField] bool reducedMotion;
        [Tooltip("Fuente del rótulo de cierre (Cinzel Decorative). Vacío = la del tema.")]
        [SerializeField] Font titleFont;
        [Tooltip("Fuente del narrador y de los globos: redonda, en minúsculas (Alegreya). Vacío = la del tema.")]
        [SerializeField] Font captionFont;
        [Tooltip("Fuente de las cartas (Alegreya Italic). Vacío = la del narrador.")]
        [SerializeField] Font letterFont;
        [Tooltip("Versalitas para rótulos cortos: la tecla de avanzar, el aviso de saltar y las viñetas provisionales (Alegreya SC). Vacío = la del narrador.")]
        [SerializeField] Font labelFont;
        [SerializeField, Range(0f, 1f)] float effectsVolume = 0.6f;
        [SerializeField, Range(0f, 1f)] float ambienceVolume = 0.35f;

        enum Phase { Idle, Opening, Travel, Entering, Reading, OverviewHold, Title }
        enum SkipMenu { Closed, Choices, Page, Comic }

        struct Cam
        {
            public Vector2 center; // punto del lienzo en el centro de la pantalla
            public float scale;    // píxeles de UI por unidad de página
        }

        class CaptionView
        {
            public ComicAsset.Caption data;
            public VisualElement wrap;
            public VisualElement shadow;
            public VisualElement plate;
            public VisualElement inner;
            public ComicBalloon balloon; // globos: el propio contenedor, que dibuja el globo
            public Label[] lines;        // una por frase: el texto partido por sus saltos de línea
            public string[] sentences;   // las frases tal como vienen
            public Color ink;            // tinta y papel: el atenuado acerca la una al otro
            public Color paper;
            public Color edge;
            public float dim;            // 0–1: atenuado de un texto que ya no es el último de su viñeta
            public float chrome;         // relleno y marcos a los lados del texto, en unidades de página
            public float lineMax;        // largo de línea (unas 30–34 letras), en unidades de página
            public float lineChars;      // el mismo, en letras
            public bool balanced;        // ya tiene el ancho que reparte sus líneas por igual
            public int narrowed;         // veces que se ha estrechado para caber donde ha quedado
            public bool visible;
        }

        class PanelView
        {
            public ComicAsset.Panel data;
            public int page;
            public Rect rect;            // caja de la viñeta en el lienzo (unidades de página)
            public Rect box;             // lo que encuadra la cámara, en el lienzo
            public bool tight;           // el encuadre lo da la viñeta: casi sin margen
            public VisualElement root;
            public ComicShape body;
            public ComicShape frame;
            public ComicShape shade;
            public VisualElement fx;
            public VisualElement captionHost;
            public Label placeholderId;
            public Label placeholderNote;
            public CaptionView[] captions = Array.Empty<CaptionView>();
            public Vector2[] polygon;    // relativo a la esquina de rect, en sentido horario
            public Vector2 imagePos;     // imagen ajustada (cubrir + foco + zoom), relativa a rect
            public Vector2 imageSize;
            public float frameScale = 1f;
            public bool visited;
            public bool crowded;         // sus textos no caben uno debajo de otro: alguno pisa a otro (ver LayoutCaptions)
            public float entrance = -1f; // segundos desde que empezó a aparecer (negativo = espera)
            public bool impact;
            public float motion;         // segundos mirándola
            public float shadeValue;
            public PanelView host;       // recortes: la viñeta con la que aparecen
            public Vector2 pageSize;
            public bool lecturaPorEncuadres;
            public readonly List<CaptionView> lectura = new List<CaptionView>();
            public readonly List<PanelView> riders = new List<PanelView>();
            public bool EntranceDone => entrance >= EntranceSeconds;
        }

        VisualElement root;
        VisualElement stage;
        VisualElement canvas;
        VisualElement curtain;
        VisualElement titleGroup;
        Label title;
        VisualElement prompt;
        Label promptKey;
        Label promptArrow;
        Label skipHint;
        VisualElement skipOverlay;
        Label skipQuestion;
        readonly Label[] skipOptions = new Label[3];
        readonly PanelNavigation skipNavigation = new PanelNavigation();
        SkipMenu skipMenu;
        int skipSelected;
        int skipPointer = -1;
        bool requestOptions;
        ComicParticles particles;
        AudioSource effects;
        readonly AudioSource[] ambience = new AudioSource[2];
        int ambienceFront;
        float ambienceFrontTarget;
        float ambienceFadeSpeed = 0.2f;

        ComicAsset comic;
        Action finished;
        bool holdBlack;
        InputContext returnContext;
        readonly List<PanelView> views = new List<PanelView>();   // paradas de la cámara, en orden de lectura
        int[] pageStart = Array.Empty<int>();
        int current;
        int captionIndex = -1;
        bool textosJuntos;
        Phase phase = Phase.Idle;
        float phaseTime;
        Vector2 viewport;

        // Movimiento de cámara en curso
        Cam cam;
        Cam moveFrom;
        Cam moveTo;
        float moveTime;
        float moveDuration;
        bool movePageTurn;
        float moveMidScale;      // aumento a mitad de un viaje entre páginas
        bool movePageSound;      // el sonido de pasar página aún no ha sonado en este viaje
        bool moveCut;
        int moveEntrance = -1;
        float moveEntranceAt;
        Phase moveThen;
        bool showingPage;        // la cámara está o va hacia la página entera (solo la última, antes del rótulo)
        readonly List<VisualElement> pageShades = new List<VisualElement>();
        float[] pageShadeValues = Array.Empty<float>();
        int targetPage = -1;     // ≥ 0: el encuadre de destino es esa página entera; si no, la viñeta actual

        float shakeTime = -1f;
        float shakeDuration;
        float shakeAmplitude;
        bool clicked;
        bool titleFadingOut;
        float titleOutTime;

        public bool IsPlaying => comic != null;
        public bool ReducedMotion { get => reducedMotion; set => reducedMotion = value; }
        /// <summary>Multiplica el paso del tiempo del cómic (1 = normal). Para pruebas y capturas a cámara lenta.</summary>
        public float Speed { get; set; } = 1f;
        /// <summary>Página actual (0…), para pruebas.</summary>
        public int PageIndex => views.Count > 0 ? views[current].page : -1;
        /// <summary>Parada actual dentro de su página (0…, sin contar recortes), para pruebas.</summary>
        public int PanelIndex => views.Count > 0 ? current - pageStart[views[current].page] : -1;
        /// <summary>Id de la viñeta actual, para pruebas.</summary>
        public string PanelId => views.Count > 0 ? views[current].data.id : "";
        /// <summary>Qué está haciendo el reproductor, para pruebas.</summary>
        public string Stage => phase.ToString();
        /// <summary>Textos de la viñeta actual, para pruebas.</summary>
        public int CaptionCount => views.Count > 0 ? views[current].lectura.Count : 0;
        /// <summary>Cuántos textos de la viñeta actual se ven ya enteros (aparecidos, escritos y con el atenuado de
        /// los anteriores terminado), para pruebas y capturas.</summary>
        public int CaptionsShown
        {
            get
            {
                if (views.Count == 0 || phase != Phase.Reading) return 0;
                List<CaptionView> captions = views[current].lectura;
                int shown = 0;
                for (int i = 0; i < captions.Count; i++)
                {
                    CaptionView caption = captions[i];
                    float dim = !comic.lecturaPorEncuadres && i < captionIndex ? 1f : 0f;
                    if (caption.visible && Mathf.Abs(caption.dim - dim) < 0.01f) shown++;
                }
                return shown;
            }
        }
        /// <summary>La viñeta actual tiene textos que no caben uno debajo de otro, para pruebas.</summary>
        public bool Crowded => views.Count > 0 && views[current].crowded;

        Font LabelFont => labelFont != null ? labelFont : captionFont;

        void Awake()
        {
            effects = NewSource(false);
            ambience[0] = NewSource(true);
            ambience[1] = NewSource(true);
        }

        AudioSource NewSource(bool loop)
        {
            var source = gameObject.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = loop;
            source.spatialBlend = 0f;
            source.ignoreListenerPause = true;
            source.volume = loop ? 0f : 1f;
            return source;
        }

        void OnEnable()
        {
            VisualElement document = GetComponent<UIDocument>().rootVisualElement;
            root = Fill(new VisualElement { name = "comic" });
            root.style.backgroundColor = OutsideColor;
            root.style.overflow = Overflow.Hidden;
            root.style.display = DisplayStyle.None;
            document.Add(root);

            stage = Fill(new VisualElement { name = "stage", pickingMode = PickingMode.Ignore });
            stage.style.overflow = Overflow.Hidden;
            root.Add(stage);

            particles = new ComicParticles();
            Fill(particles);

            curtain = Fill(new VisualElement { name = "curtain", pickingMode = PickingMode.Ignore });
            curtain.style.backgroundColor = Color.black;
            root.Add(curtain);

            titleGroup = Fill(new VisualElement { name = "closing-title", pickingMode = PickingMode.Ignore });
            titleGroup.style.alignItems = Align.Center;
            titleGroup.style.justifyContent = Justify.Center;
            titleGroup.style.opacity = 0f;
            title = Text(84, new Color(0.97f, 0.92f, 0.8f));
            title.style.unityTextAlign = TextAnchor.MiddleCenter;
            title.style.unityFontStyleAndWeight = FontStyle.Bold;
            title.style.letterSpacing = 6f;
            if (titleFont != null)
            {
                // La fuente de título ya es gruesa: sin negrita sintética.
                title.style.unityFontDefinition = FontDefinition.FromFont(titleFont);
                title.style.unityFontStyleAndWeight = FontStyle.Normal;
                title.style.fontSize = 78;
                title.style.letterSpacing = 4f;
            }
            title.style.textShadow = new TextShadow { offset = new Vector2(0f, 3f), blurRadius = 16f, color = new Color(0f, 0f, 0f, 0.9f) };
            titleGroup.Add(title);
            var rule = new VisualElement { pickingMode = PickingMode.Ignore };
            rule.style.width = 260f;
            rule.style.height = 1.5f;
            rule.style.marginTop = 26f;
            rule.style.backgroundColor = new Color(0.82f, 0.66f, 0.38f, 0.75f);
            titleGroup.Add(rule);
            root.Add(titleGroup);

            prompt = new VisualElement { name = "advance-hint", pickingMode = PickingMode.Ignore };
            prompt.style.position = Position.Absolute;
            prompt.style.right = 44f;
            prompt.style.bottom = 30f;
            prompt.style.flexDirection = FlexDirection.Row;
            prompt.style.alignItems = Align.Center;
            prompt.style.opacity = 0f;
            promptKey = Text(21, new Color(0.95f, 0.9f, 0.78f));
            SetFont(promptKey, LabelFont);
            promptKey.style.paddingLeft = 9f;
            promptKey.style.paddingRight = 9f;
            promptKey.style.paddingTop = 2f;
            promptKey.style.paddingBottom = 3f;
            Border(promptKey, 1.5f, new Color(0.95f, 0.9f, 0.78f, 0.7f), 5f);
            promptKey.style.backgroundColor = new Color(0f, 0f, 0f, 0.5f);
            prompt.Add(promptKey);
            promptArrow = Text(32, new Color(0.95f, 0.78f, 0.42f));
            promptArrow.text = "›";
            promptArrow.style.marginLeft = 10f;
            prompt.Add(promptArrow);
            root.Add(prompt);

            skipHint = Text(22f, new Color(.98f, .93f, .82f));
            skipHint.name = "comic-omitir";
            skipHint.pickingMode = PickingMode.Position;
            SetFont(skipHint, LabelFont);
            skipHint.style.position = Position.Absolute;
            skipHint.style.right = 32f;
            skipHint.style.top = 20f;
            Pad(skipHint, 4f, 12f);
            skipHint.style.backgroundColor = new Color(.07f, .055f, .08f, .85f);
            skipHint.RegisterCallback<PointerDownEvent>(e =>
            {
                if (e.button == 0) requestOptions = true;
                e.StopPropagation();
            });
            root.Add(skipHint);

            skipOverlay = Fill(new VisualElement { name = "comic-saltos" });
            skipOverlay.style.alignItems = Align.Center;
            skipOverlay.style.justifyContent = Justify.Center;
            skipOverlay.style.backgroundColor = new Color(.045f, .035f, .055f, .78f);
            skipOverlay.RegisterCallback<PointerDownEvent>(e => e.StopPropagation());
            var card = new VisualElement();
            Pad(card, 22f, 32f);
            card.style.backgroundColor = new Color(.12f, .10f, .14f);
            Border(card, 1.5f, new Color(.68f, .52f, .29f), 5f);
            skipOverlay.Add(card);
            skipQuestion = Text(33f, new Color(.98f, .94f, .85f));
            SetFont(skipQuestion, captionFont);
            skipQuestion.style.marginBottom = 14f;
            card.Add(skipQuestion);
            for (int i = 0; i < skipOptions.Length; i++)
            {
                int index = i;
                Label option = Text(26f, Color.white);
                option.name = $"comic-opcion-{i}";
                SetFont(option, captionFont);
                Pad(option, 5f, 12f);
                option.pickingMode = PickingMode.Position;
                option.RegisterCallback<PointerDownEvent>(e =>
                {
                    if (e.button == 0) skipPointer = index;
                    e.StopPropagation();
                });
                card.Add(option);
                skipOptions[i] = option;
            }
            root.Add(skipOverlay);
            SetSkipMenu(SkipMenu.Closed);
            root.RegisterCallback<PointerDownEvent>(e => { if (e.button == 0) clicked = true; });
        }

        void SetSkipMenu(SkipMenu menu)
        {
            skipMenu = menu;
            skipSelected = 0;
            skipPointer = -1;
            bool open = menu != SkipMenu.Closed;
            skipOverlay.style.display = open ? DisplayStyle.Flex : DisplayStyle.None;
            skipHint.style.display = open ? DisplayStyle.None : DisplayStyle.Flex;
            if (!open) return;
            bool choices = menu == SkipMenu.Choices;
            bool page = menu == SkipMenu.Page;
            string number = $"{PageIndex + 1}/{pageStart.Length}";
            skipQuestion.text = choices ? $"Página {number}" : page ? $"¿Omitir el resto de la página {number}?" : "¿Omitir todo el cómic?";
            skipOptions[0].text = "Seguir leyendo";
            skipOptions[1].text = choices ? "Omitir esta página…" : page ? "Sí, omitir la página" : "Sí, ir al sendero";
            skipOptions[2].text = "Omitir todo el cómic…";
            skipOptions[2].style.display = choices ? DisplayStyle.Flex : DisplayStyle.None;
            SelectSkip(0);
        }

        void SelectSkip(int index)
        {
            skipSelected = index;
            for (int i = 0; i < skipOptions.Length; i++)
            {
                bool selected = i == index;
                skipOptions[i].style.backgroundColor = selected ? new Color(.92f, .71f, .33f) : Color.clear;
                skipOptions[i].style.color = selected ? new Color(.12f, .08f, .07f) : new Color(.95f, .91f, .82f);
            }
        }

        void ChooseSkip(int index)
        {
            if (index == 0) { SetSkipMenu(SkipMenu.Closed); return; }
            if (skipMenu == SkipMenu.Choices)
            {
                SetSkipMenu(index == 1 ? SkipMenu.Page : SkipMenu.Comic);
                return;
            }
            bool page = skipMenu == SkipMenu.Page;
            SetSkipMenu(SkipMenu.Closed);
            if (!page || phase == Phase.Title) { Finish(); return; }
            if (PageIndex + 1 < pageStart.Length)
            {
                JumpTo(PageIndex + 1, 0);
                FinishEntrance(views[current]);
                BeginReading();
            }
            else LeavePage();
        }

        void OnDisable()
        {
            if (IsPlaying) Cinematics.Playing = false;
            comic = null;
            phase = Phase.Idle;
            StopAudio();
            root?.RemoveFromHierarchy();
        }

        /// <summary>Empieza el cómic. Al terminar llama a <paramref name="onFinished"/>; con
        /// <paramref name="keepBlack"/> la pantalla se queda en negro (para cargar otra escena detrás).</summary>
        public void Play(ComicAsset asset, Action onFinished = null, bool keepBlack = false)
        {
            if (asset == null || asset.PanelCount == 0)
            {
                onFinished?.Invoke();
                return;
            }
            comic = asset;
            finished = onFinished;
            holdBlack = keepBlack;
            titleFadingOut = false;
            requestOptions = false;
            clicked = false;
            SetSkipMenu(SkipMenu.Closed);
            shakeTime = -1f;
            showingPage = false;
            targetPage = -1;
            BuildCanvas();
            current = 0;
            captionIndex = -1;
            viewport = Vector2.zero;
            root.style.opacity = 1f;
            root.style.display = DisplayStyle.Flex;
            root.BringToFront();
            curtain.style.opacity = 1f;
            titleGroup.style.opacity = 0f;
            prompt.style.opacity = 0f;
            Cinematics.Playing = true;
            if (input != null)
            {
                returnContext = input.Context;
                input.SetContext(InputContext.Cinematic);
            }
            // Arranca de verdad en Update, cuando la interfaz ya tiene tamaño.
            SetPhase(Phase.Opening);
        }

        /// <summary>Avanza como Confirmar (también lo hace un clic).</summary>
        public void Advance() => clicked = true;

        /// <summary>Salta a una parada dando por vistas las anteriores. Para pruebas y para retomar.</summary>
        public void JumpTo(int page, int panel)
        {
            if (comic == null || page < 0 || page >= pageStart.Length) return;
            int target = Mathf.Clamp(pageStart[page] + panel, 0, views.Count - 1);
            for (int i = 0; i < views.Count; i++)
            {
                PanelView view = views[i];
                bool before = i < target;
                SetSeen(view, before);
                foreach (PanelView rider in view.riders) SetSeen(rider, before);
                foreach (CaptionView caption in view.lectura)
                {
                    caption.visible = before;
                    caption.wrap.style.opacity = before ? 1f : 0f;
                    caption.dim = 0f;
                    ApplyDim(caption);
                }
            }
            current = target;
            captionIndex = -1;
            for (int p = 0; p < pageShades.Count; p++)
            {
                pageShadeValues[p] = p < views[current].page ? LeftPageDim : 0f;
                pageShades[p].style.opacity = pageShadeValues[p];
            }
            curtain.style.opacity = 0f;
            titleGroup.style.opacity = 0f;
            showingPage = false;
            targetPage = -1;
            if (ViewportReady() && viewport != Vector2.zero)
            {
                cam = FrameOf(views[current]);
                ApplyCamera();
            }
            SwitchAmbience(views[current].page, AmbienceFade * 0.5f);
            StartEntrance(current);
            SetPhase(viewport == Vector2.zero ? Phase.Opening : Phase.Entering);
        }

        void SetSeen(PanelView view, bool seen)
        {
            view.visited = seen;
            view.entrance = seen ? EntranceSeconds + 1f : -1f;
            view.impact = seen;
            view.shadeValue = seen ? 0.55f : 0f;
            ShowEntrance(view, seen ? EntranceSeconds + 1f : 0f);
            view.root.visible = seen;
            ApplyShade(view);
        }

        void Update()
        {
            if (comic == null) return;
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.1f) * Mathf.Max(0f, Speed);
            bool confirm = clicked || (input != null && input.ConfirmPressedThisFrame);
            bool cancel = input != null && input.CancelPressedThisFrame;
            if (!ViewportReady())
            {
                clicked = confirm;
                return;
            }
            clicked = false;

            Vector2 size = root.layout.size;
            if (size != viewport)
            {
                viewport = size;
                ApplyScale();
                if (phase != Phase.Opening && phase != Phase.Travel) cam = TargetCam();
            }

            skipHint.text = $"{(input != null ? input.CancelGlyph : "Clic")}  Omitir…";
            if (cancel || requestOptions)
            {
                requestOptions = false;
                SetSkipMenu(skipMenu == SkipMenu.Closed ? SkipMenu.Choices : SkipMenu.Closed);
                return;
            }
            if (skipMenu != SkipMenu.Closed)
            {
                int count = skipMenu == SkipMenu.Choices ? 3 : 2;
                int step = input == null ? 0 : skipNavigation.Step(input.Navigate).y;
                if (step != 0) SelectSkip((skipSelected + step + count) % count);
                if (skipPointer >= 0 || confirm) ChooseSkip(skipPointer >= 0 ? skipPointer : skipSelected);
                return;
            }

            phaseTime += dt;
            UpdateAudio(dt);
            UpdatePanels(dt);
            if (shakeTime >= 0f) shakeTime += dt;

            bool waiting = false;
            switch (phase)
            {
                case Phase.Opening:
                    if (phaseTime <= dt)
                    {
                        // Primer fotograma con tamaño: encuadre de la primera viñeta y aparición desde negro.
                        targetPage = -1;
                        cam = FrameOf(views[current]);
                        SwitchAmbience(views[current].page, AmbienceFade);
                        StartEntrance(current);
                    }
                    curtain.style.opacity = 1f - Smooth(phaseTime / OpeningFade);
                    if (confirm)
                    {
                        curtain.style.opacity = 0f;
                        FinishEntrance(views[current]);
                        BeginReading();
                    }
                    else if (phaseTime >= OpeningFade) SetPhase(Phase.Entering);
                    break;

                case Phase.Travel:
                    UpdateMove(confirm ? moveDuration : dt);
                    if (confirm && phase == Phase.Entering)
                    {
                        FinishEntrance(views[current]);
                        BeginReading();
                    }
                    break;

                case Phase.Entering:
                    if (confirm) FinishEntrance(views[current]);
                    if (confirm || views[current].EntranceDone) BeginReading();
                    break;

                case Phase.Reading:
                    if (confirm)
                    {
                        if (captionIndex + 1 < views[current].lectura.Count) ShowNextCaption();
                        else NextPanel();
                    }
                    waiting = phase == Phase.Reading;
                    break;

                case Phase.OverviewHold:
                    if (confirm || phaseTime >= OverviewHold) LeavePage();
                    break;

                case Phase.Title:
                    UpdateTitle(confirm, dt);
                    if (comic == null) return;
                    break;

            }

            ApplyCamera();
            UpdatePrompt(waiting, dt);
        }

        // ---------------------------------------------------------------- recorrido

        void SetPhase(Phase next)
        {
            phase = next;
            phaseTime = 0f;
        }

        void BeginReading()
        {
            SetPhase(Phase.Reading);
            captionIndex = -1;
            var lectura = views[current].lectura;
            textosJuntos = comic.lecturaPorEncuadres && !SeSuperponen(lectura);
            if (textosJuntos)
            {
                foreach (CaptionView caption in lectura) SetCaptionVisible(caption, true);
                captionIndex = lectura.Count - 1;
            }
            else ShowNextCaption();
        }

        static void SetCaptionVisible(CaptionView caption, bool visible)
        {
            caption.visible = visible;
            caption.wrap.style.opacity = visible ? 1f : 0f;
        }

        // Incluye rotación y las cartelas de los dibujos contiguos del mismo encuadre.
        static bool SeSuperponen(List<CaptionView> lectura)
        {
            for (int i = 1; i < lectura.Count; i++)
            {
                Rect caja = lectura[i].wrap.worldBound;
                if (caja.width <= 1f || caja.height <= 1f) continue;
                for (int j = 0; j < i; j++)
                    if (caja.Overlaps(lectura[j].wrap.worldBound)) return true;
            }
            return false;
        }

        void ShowNextCaption()
        {
            var lectura = views[current].lectura;
            if (comic.lecturaPorEncuadres && captionIndex >= 0) SetCaptionVisible(lectura[captionIndex], false);
            captionIndex++;
            if (captionIndex < lectura.Count) SetCaptionVisible(lectura[captionIndex], true);
        }

        void NextPanel()
        {
            int next = current + 1;
            if (next < views.Count && views[next].page == views[current].page)
            {
                current = next;
                targetPage = -1;
                Cam to = FrameOf(views[current]);
                BeginMove(to, TravelSeconds(cam, to), false, current, Phase.Entering);
                Play(comic.travelSound, 0.8f);
                return;
            }
            if (next < views.Count)
            {
                // Pasar de página: un solo viaje, sin corte, de la última viñeta a la primera de la hoja siguiente.
                current = next;
                targetPage = -1;
                SwitchAmbience(views[current].page, AmbienceFade);
                BeginMove(FrameOf(views[current]), PageTurnMove, true, current, Phase.Entering);
                return;
            }
            // Fin del cómic: la cámara se abre a la última página entera un momento y luego viene el rótulo.
            targetPage = views[current].page;
            showingPage = true;
            BeginMove(PageCam(targetPage), OverviewMove, false, -1, Phase.OverviewHold);
        }

        void LeavePage()
        {
            showingPage = false;
            SetPhase(Phase.Title);
            titleFadingOut = false;
            title.text = comic.closingTitle ?? "";
            FadeAmbienceOut(TitleBlackout + TitleIn);
        }

        void BeginMove(Cam to, float duration, bool pageTurn, int entrancePanel, Phase then)
        {
            moveFrom = cam;
            moveTo = to;
            moveTime = 0f;
            moveDuration = reducedMotion ? CutSeconds : duration;
            movePageTurn = pageTurn;
            movePageSound = pageTurn;
            moveCut = reducedMotion;
            moveEntrance = entrancePanel;
            // La primera viñeta de la hoja nueva empieza a entrar durante el viaje de cámara.
            moveEntranceAt = moveCut ? 0.45f : pageTurn ? 0.45f : 0.5f;
            if (pageTurn)
            {
                // A mitad del viaje la cámara se ha alejado lo justo para ver la hoja que acaba y la que empieza.
                float both = viewport.y / (PageTurnView * comic.pageSize.y);
                moveMidScale = Mathf.Min(both, Mathf.Min(moveFrom.scale, to.scale));
            }
            moveThen = then;
            SetPhase(Phase.Travel);
        }

        void UpdateMove(float dt)
        {
            moveTime += dt;
            float u = Mathf.Clamp01(moveTime / moveDuration);
            if (moveCut)
            {
                // Movimiento reducido: fundido a oscuro, corte y fundido de vuelta.
                const float cut = 0.45f;
                curtain.style.opacity = u < cut ? Smooth(u / cut) * 0.92f : (1f - Smooth((u - cut) / (1f - cut))) * 0.92f;
                cam = u < cut ? moveFrom : moveTo;
            }
            else cam = movePageTurn ? PageTurn(moveFrom, moveTo, u, moveMidScale) : Blend(moveFrom, moveTo, u);
            if (movePageSound && u >= 0.5f)
            {
                movePageSound = false;
                Play(comic.pageSound, 1f);
            }

            if (moveEntrance >= 0 && u >= moveEntranceAt)
            {
                StartEntrance(moveEntrance);
                moveEntrance = -1;
            }
            if (u < 1f) return;
            cam = moveTo;
            if (moveCut) curtain.style.opacity = 0f;
            if (moveEntrance >= 0)
            {
                StartEntrance(moveEntrance);
                moveEntrance = -1;
            }
            SetPhase(moveThen);
        }

        /// <summary>Viaje entre viñetas de la misma página.</summary>
        static Cam Blend(Cam a, Cam b, float u)
        {
            float e = EaseInOut(u);
            float scale = Mathf.Exp(Mathf.Lerp(Mathf.Log(a.scale), Mathf.Log(b.scale), e));
            // En los viajes largos la cámara se retira un poco a mitad de camino.
            float reach = (b.center - a.center).magnitude * Mathf.Min(a.scale, b.scale);
            scale *= 1f - Mathf.Clamp(reach / 9000f, 0f, 0.09f) * Mathf.Sin(Mathf.PI * u);
            return new Cam { center = Vector2.Lerp(a.center, b.center, e), scale = scale };
        }

        /// <summary>Viaje de una hoja a la siguiente: el centro recorre un arco suave (curva de Bézier con el punto
        /// de control desplazado hacia arriba) y el aumento baja hasta <paramref name="mid"/> a mitad de camino y
        /// vuelve a subir. Arranque y frenada suaves (smootherstep: velocidad y aceleración nulas en los extremos),
        /// sin rebote.</summary>
        static Cam PageTurn(Cam a, Cam b, float u, float mid)
        {
            float t = Mathf.Clamp01(u);
            float e = t * t * t * (t * (6f * t - 15f) + 10f);
            Vector2 d = b.center - a.center;
            var side = new Vector2(-d.y, d.x).normalized;
            if (side.y > 0f) side = -side;
            Vector2 control = (a.center + b.center) * 0.5f + side * d.magnitude * PageTurnArc;
            float r = 1f - e;
            Vector2 center = r * r * a.center + 2f * r * e * control + e * e * b.center;
            float la = Mathf.Log(a.scale), lb = Mathf.Log(b.scale);
            float dip = Mathf.Max(0f, Mathf.Lerp(la, lb, 0.5f) - Mathf.Log(mid));
            float scale = Mathf.Exp(Mathf.Lerp(la, lb, e) - dip * 4f * e * r);
            return new Cam { center = center, scale = scale };
        }

        static float TravelSeconds(Cam a, Cam b)
        {
            float reach = (b.center - a.center).magnitude * 0.5f * (a.scale + b.scale);
            return Mathf.Lerp(0.30f, 0.48f, Mathf.Clamp01(reach / 1500f));
        }

        void UpdateTitle(bool confirm, float dt)
        {
            if (confirm) { Finish(); return; }
            if (!titleFadingOut)
            {
                curtain.style.opacity = Mathf.Max(curtain.resolvedStyle.opacity, Smooth(phaseTime / TitleBlackout));
                bool empty = string.IsNullOrEmpty(title.text);
                titleGroup.style.opacity = empty ? 0f : Smooth((phaseTime - TitleBlackout) / TitleIn);
                if (phaseTime >= TitleBlackout + TitleIn + TitleHold || (empty && phaseTime >= TitleBlackout))
                {
                    titleFadingOut = true;
                    titleOutTime = 0f;
                }
                return;
            }
            titleOutTime += dt;
            float fade = Mathf.Clamp01(titleOutTime / 0.45f);
            titleGroup.style.opacity = 1f - Smooth(fade);
            curtain.style.opacity = 1f;
            if (fade >= 1f) Finish();
        }

        void Finish()
        {
            Action callback = finished;
            comic = null;
            finished = null;
            phase = Phase.Idle;
            skipHint.style.display = DisplayStyle.None;
            skipOverlay.style.display = DisplayStyle.None;
            particles.Configure(ComicParticleKind.None, 1f, null);
            particles.RemoveFromHierarchy();
            StopAudio();
            Cinematics.Playing = false;
            prompt.style.opacity = 0f;
            if (!holdBlack)
            {
                root.style.display = DisplayStyle.None;
                if (input != null) input.SetContext(returnContext);
            }
            else
            {
                curtain.style.opacity = 1f;
                titleGroup.style.opacity = 0f;
            }
            callback?.Invoke();
        }

        void UpdatePrompt(bool waiting, float dt)
        {
            float now = prompt.resolvedStyle.opacity;
            if (!waiting)
            {
                prompt.style.opacity = Mathf.MoveTowards(now, 0f, dt * 6f);
                return;
            }
            float target = 0.6f + 0.25f * Mathf.Sin(Time.unscaledTime * 3.2f);
            prompt.style.opacity = Mathf.MoveTowards(Mathf.Max(now, 0.3f), target, dt * 3f);
            promptKey.text = input != null ? input.ConfirmGlyph : "Clic";
            promptArrow.style.translate = new Translate(4f * Mathf.Sin(Time.unscaledTime * 3.2f), 0f);
        }

        // ---------------------------------------------------------------- cámara

        bool ViewportReady()
        {
            Rect layout = root.layout;
            return !float.IsNaN(layout.width) && layout.width > 1f && layout.height > 1f;
        }

        Cam FrameOf(PanelView view) => new Cam { center = view.box.center, scale = view.frameScale };

        float FrameScale(PanelView view)
        {
            float mx = view.tight ? CameraMargin : FrameMarginX;
            float my = view.tight ? CameraMargin : FrameMarginY;
            float scale = Mathf.Min(viewport.x * (1f - 2f * mx) / view.box.width, viewport.y * (1f - 2f * my) / view.box.height);
            return Mathf.Min(scale, MaxScale);
        }

        Rect PageRect(int page) => new Rect(page * (comic.pageSize.x + PageGap), 0f, comic.pageSize.x, comic.pageSize.y);

        Cam PageCam(int page)
        {
            Rect rect = PageRect(page);
            float scale = Mathf.Min(viewport.x * (1f - 2f * OverviewMargin) / rect.width, viewport.y * (1f - 2f * OverviewMargin) / rect.height);
            return new Cam { center = rect.center, scale = scale };
        }

        Cam TargetCam() => targetPage >= 0 ? PageCam(targetPage) : FrameOf(views[current]);

        void ApplyCamera()
        {
            Vector2 offset = viewport * 0.5f - cam.center * cam.scale + ShakeOffset();
            canvas.style.translate = new Translate(offset.x, offset.y);
            canvas.style.scale = new Scale(new Vector3(cam.scale, cam.scale, 1f));
        }

        void Shake(float amplitude, float seconds)
        {
            if (reducedMotion) return;
            shakeTime = 0f;
            shakeDuration = seconds;
            shakeAmplitude = amplitude;
        }

        Vector2 ShakeOffset()
        {
            if (shakeTime < 0f || shakeTime >= shakeDuration) return Vector2.zero;
            float fall = 1f - shakeTime / shakeDuration;
            float amount = shakeAmplitude * fall * fall;
            float t = shakeTime * 38f;
            return new Vector2(Mathf.PerlinNoise(t, 0.3f) * 2f - 1f, Mathf.PerlinNoise(0.7f, t) * 2f - 1f) * amount;
        }

        // ---------------------------------------------------------------- viñetas

        void UpdatePanels(float dt)
        {
            int page = views[current].page;
            for (int i = 0; i < views.Count; i++)
            {
                PanelView view = views[i];
                if (!view.visited) continue;
                Animate(view, dt);
                float shade = showingPage ? (view.page == page ? 0.06f : 0.55f) : i == current ? 0f : 0.55f;
                if (!Mathf.Approximately(view.shadeValue, shade))
                {
                    view.shadeValue = Mathf.MoveTowards(view.shadeValue, shade, dt / 0.45f);
                    ApplyShade(view);
                }
                foreach (PanelView rider in view.riders)
                {
                    if (!rider.visited) continue;
                    Animate(rider, dt);
                    if (!Mathf.Approximately(rider.shadeValue, view.shadeValue))
                    {
                        rider.shadeValue = view.shadeValue;
                        ApplyShade(rider);
                    }
                }
                if (i == current)
                {
                    // Además de al cambiar de tamaño (GeometryChangedEvent, que no siempre llega mientras la viñeta está
                    // oculta), los textos de la viñeta que se mira se colocan en cada fotograma; si ya están en su
                    // sitio no cambia nada.
                    LayoutCaptions(view);
                    foreach (PanelView rider in view.riders) LayoutCaptions(rider);
                    // Si cambia la relación de aspecto durante la lectura, ninguna cartela tapa otra.
                    if (phase == Phase.Reading && comic.lecturaPorEncuadres && view.lectura.Count > 1
                        && (textosJuntos || captionIndex == 0))
                    {
                        bool caben = !SeSuperponen(view.lectura);
                        if (caben != textosJuntos)
                        {
                            textosJuntos = caben;
                            for (int c = 0; c < view.lectura.Count; c++) SetCaptionVisible(view.lectura[c], caben || c == 0);
                            captionIndex = caben ? view.lectura.Count - 1 : 0;
                        }
                    }
                    view.motion += dt;
                    ShowMotion(view);
                    for (int c = 0; c < view.captions.Length; c++) UpdateCaption(view.captions[c], dt, !comic.lecturaPorEncuadres && c < captionIndex && phase == Phase.Reading);
                }
            }
            if (particles.parent != null) particles.Tick(dt);

            // La hoja que queda atrás se apaga mientras la cámara se va.
            for (int p = 0; p < pageShades.Count; p++)
            {
                float target = p < page ? LeftPageDim : 0f;
                if (Mathf.Approximately(pageShadeValues[p], target)) continue;
                pageShadeValues[p] = Mathf.MoveTowards(pageShadeValues[p], target, dt / 0.9f);
                pageShades[p].style.opacity = pageShadeValues[p];
            }
        }

        void Animate(PanelView view, float dt)
        {
            if (view.entrance >= EntranceSeconds + 0.4f) return;
            view.entrance += dt;
            ShowEntrance(view, view.entrance);
        }

        /// <summary>Atenuado de las viñetas ya vistas. Las viñetas llevan una capa oscura con su forma; los
        /// recortes, que no tienen forma, se oscurecen tiñendo la imagen.</summary>
        static void ApplyShade(PanelView view)
        {
            if (view.data.cutout)
            {
                view.body.Model.Darken = view.shadeValue;
                view.body.MarkDirtyRepaint();
                // Sus textos no tienen capa oscura encima: se apagan con la opacidad.
                if (view.captionHost != null) view.captionHost.style.opacity = 1f - 0.8f * view.shadeValue;
                return;
            }
            view.shade.Model.Dim = view.shadeValue;
            view.shade.MarkDirtyRepaint();
        }

        void StartEntrance(int index)
        {
            PanelView view = views[index];
            if (view.visited) return;
            Reveal(view, 0f);
            Play(view.data.sound, 1f);
            foreach (PanelView rider in view.riders)
            {
                Reveal(rider, -RiderDelay);
                Play(rider.data.sound, 1f);
            }

            particles.RemoveFromHierarchy();
            ComicParticleKind kind = reducedMotion ? ComicParticleKind.None : view.data.particles;
            particles.Configure(kind, 1f / view.frameScale, view.polygon);
            if (kind != ComicParticleKind.None && view.fx != null) view.fx.Add(particles);
            if (view.data.motion == ComicMotion.Shake && view.data.entrance != ComicEntrance.Slam) Shake(12f, 0.55f);
        }

        static void Reveal(PanelView view, float startTime)
        {
            view.visited = true;
            view.entrance = startTime;
            view.impact = false;
            view.motion = 0f;
            view.shadeValue = 0f;
            ApplyShade(view);
            view.root.visible = true;
        }

        void FinishEntrance(PanelView view)
        {
            if (!view.visited) return;
            view.entrance = EntranceSeconds + 0.4f;
            ShowEntrance(view, view.entrance);
            foreach (PanelView rider in view.riders)
            {
                rider.entrance = view.entrance;
                ShowEntrance(rider, rider.entrance);
            }
        }

        /// <summary>Aparición de la viñeta según su entrada. Con movimiento reducido, todas son fundidos.</summary>
        void ShowEntrance(PanelView view, float t)
        {
            VisualElement panel = view.root;
            ComicEntrance kind = reducedMotion ? ComicEntrance.Fade : view.data.entrance;
            float u = Mathf.Clamp01(t / EntranceSeconds);
            Vector2 offset = Vector2.zero;
            float scale = 1f;
            float opacity;
            float flash = 0f;
            switch (kind)
            {
                case ComicEntrance.SlideLeft:
                case ComicEntrance.SlideRight:
                case ComicEntrance.SlideUp:
                    float rest = 1f - EaseOut(u);
                    if (kind == ComicEntrance.SlideLeft) offset.x = -0.28f * view.rect.width * rest;
                    else if (kind == ComicEntrance.SlideRight) offset.x = 0.28f * view.rect.width * rest;
                    else offset.y = 0.28f * view.rect.height * rest;
                    opacity = Mathf.Clamp01(t / (EntranceSeconds * 0.6f));
                    break;
                case ComicEntrance.Slam:
                    const float drop = 0.16f;
                    float fall = Mathf.Clamp01(t / drop);
                    scale = Mathf.Lerp(1.2f, 1f, fall * fall);
                    opacity = Mathf.Clamp01(t / (drop * 0.5f));
                    if (fall >= 1f && !view.impact)
                    {
                        view.impact = true;
                        bool strong = view.data.motion == ComicMotion.Shake;
                        Shake(strong ? 14f : 6f, strong ? 0.6f : 0.25f);
                    }
                    float glow = t < drop ? 0f : Mathf.Clamp01(1f - (t - drop) / 0.35f);
                    flash = 0.55f * glow * glow;
                    break;
                default:
                    opacity = Smooth(t / (EntranceSeconds * 1.15f));
                    break;
            }
            panel.style.opacity = opacity;
            panel.style.translate = new Translate(offset.x, offset.y);
            panel.style.scale = new Scale(new Vector3(scale, scale, 1f));
            if (!Mathf.Approximately(view.body.Model.Flash, flash))
            {
                view.body.Model.Flash = flash;
                view.body.MarkDirtyRepaint();
            }
        }

        /// <summary>Movimiento de la imagen dentro del marco mientras se mira la viñeta: se anima dónde cae la
        /// imagen (sus UV), no el elemento, así la forma y el marco no se mueven.</summary>
        void ShowMotion(PanelView view)
        {
            if (view.data.image == null || view.data.cutout) return;
            float zoom = 1f;
            float shift = 0f;
            float w = view.rect.width;
            float h = view.rect.height;
            var c = new Vector2(w * 0.5f, h * 0.5f);
            if (!reducedMotion)
            {
                switch (view.data.motion)
                {
                    case ComicMotion.PushIn:
                        zoom = 1f + 0.075f * (1f - Mathf.Exp(-view.motion / 7f));
                        break;
                    case ComicMotion.Drift:
                        zoom = 1.06f;
                        // Recorrido que no destapa los bordes de la imagen al ampliar sobre el centro de la caja.
                        float left = view.imagePos.x;
                        float hi = zoom * (c.x - left) - c.x;
                        float lo = w - c.x - zoom * (left + view.imageSize.x - c.x);
                        float amplitude = Mathf.Min((hi - lo) * 0.5f * 0.85f, 0.04f * w);
                        shift = (hi + lo) * 0.5f - amplitude * Mathf.Cos(2f * Mathf.PI * view.motion / 26f);
                        break;
                }
            }
            var placed = new Rect(
                c.x + zoom * (view.imagePos.x - c.x) + shift,
                c.y + zoom * (view.imagePos.y - c.y),
                zoom * view.imageSize.x,
                zoom * view.imageSize.y);
            if (placed == view.body.Model.Image) return;
            view.body.Model.Image = placed;
            view.body.MarkDirtyRepaint();
        }

        // ---------------------------------------------------------------- textos

        void UpdateCaption(CaptionView caption, float dt, bool older)
        {
            if (!caption.visible) return;
            float dim = older ? 1f : 0f;
            if (!Mathf.Approximately(caption.dim, dim))
            {
                caption.dim = Mathf.MoveTowards(caption.dim, dim, dt / CaptionDimSeconds);
                ApplyDim(caption);
            }
        }

        /// <summary>Atenuado de un texto que ya no es el último de su viñeta: la tinta y el filete se acercan al papel
        /// (la caja sigue opaca, así que el contraste no depende de la ilustración).</summary>
        static void ApplyDim(CaptionView caption)
        {
            float k = CaptionDimInk * caption.dim;
            foreach (Label line in caption.lines) line.style.color = Color.Lerp(caption.ink, caption.paper, k);
            if (caption.balloon != null)
            {
                caption.balloon.Ink = Color.Lerp(caption.edge, caption.paper, k);
                caption.balloon.MarkDirtyRepaint();
            }
            else if (caption.plate != null)
            {
                SetBorderColor(caption.plate, Color.Lerp(caption.edge, caption.paper, k));
                SetBorderColor(caption.inner, Color.Lerp(new Color(caption.edge.r, caption.edge.g, caption.edge.b, 0.45f), caption.paper, k));
            }
        }

        // ---------------------------------------------------------------- construcción

        void BuildCanvas()
        {
            canvas?.RemoveFromHierarchy();
            particles.RemoveFromHierarchy();
            views.Clear();
            int pages = comic.pages.Length;
            canvas = new VisualElement { name = "comic-canvas", pickingMode = PickingMode.Ignore };
            canvas.style.position = Position.Absolute;
            canvas.style.left = 0f;
            canvas.style.top = 0f;
            canvas.style.width = pages * comic.pageSize.x + (pages - 1) * PageGap;
            canvas.style.height = comic.pageSize.y;
            pageShades.Clear();
            pageShadeValues = new float[pages];
            canvas.style.transformOrigin = new TransformOrigin(0f, 0f);
            stage.Add(canvas);

            pageStart = new int[pages];
            for (int p = 0; p < pages; p++)
            {
                ComicAsset.Page data = comic.pages[p];
                pageStart[p] = views.Count;
                Rect area = PageRect(p);
                // Sombra de la hoja sobre la mesa.
                var sheet = new ComicShape.Shape
                {
                    Polygon = new[] { Vector2.zero, new Vector2(area.width, 0f), new Vector2(area.width, area.height), new Vector2(0f, area.height) },
                    Fill = data.background,
                    Shadow = true,
                };
                var sheetShadow = new ComicShape(sheet, ComicShape.Part.Body) { name = $"sheet-{p + 1}" };
                sheetShadow.style.position = Position.Absolute;
                sheetShadow.style.left = area.x;
                sheetShadow.style.top = area.y;
                sheetShadow.style.width = area.width;
                sheetShadow.style.height = area.height;
                canvas.Add(sheetShadow);
                var page = new VisualElement { name = $"page-{p + 1}", pickingMode = PickingMode.Ignore };
                page.style.position = Position.Absolute;
                page.style.left = area.x;
                page.style.top = area.y;
                page.style.width = area.width;
                page.style.height = area.height;
                page.style.backgroundColor = data.background;
                page.style.overflow = Overflow.Hidden; // lo que va a sangre se corta en el borde de la página
                canvas.Add(page);
                // Canto del papel, para que la página entera se lea como una hoja (debajo de las viñetas a sangre).
                var paperEdge = Fill(new VisualElement { name = "edge", pickingMode = PickingMode.Ignore });
                Border(paperEdge, 2f, new Color(1f, 1f, 1f, 0.08f), 0f);
                page.Add(paperEdge);

                var onPage = new List<PanelView>();
                foreach (ComicAsset.Panel panel in data.panels)
                {
                    PanelView view = BuildPanel(panel, p, data.time, area.position);
                    onPage.Add(view);
                    if (!panel.ComparteEncuadre(comic.lecturaPorEncuadres)) views.Add(view);
                }
                foreach (PanelView cutout in onPage)
                {
                    if (!cutout.data.ComparteEncuadre(comic.lecturaPorEncuadres)) continue;
                    PanelView host = onPage.Find(v => !v.data.ComparteEncuadre(comic.lecturaPorEncuadres) && v.data.id == cutout.data.with);
                    if (host == null)
                    {
                        Debug.LogWarning($"[El Bosque] El recorte {cutout.data.id} dice aparecer con «{cutout.data.with}», que no está en su página: sale con la primera parada.");
                        host = onPage.Find(v => !v.data.ComparteEncuadre(comic.lecturaPorEncuadres));
                    }
                    cutout.host = host;
                    host?.riders.Add(cutout);
                }
                // Orden de lectura de los globos si el ancho de pantalla obliga a mostrarlos uno por uno.
                foreach (PanelView dibujo in onPage) (dibujo.host ?? dibujo).lectura.AddRange(dibujo.captions);
                // Orden de dibujo: por capa y, a igual capa, el de la lista (como la maqueta).
                var order = new List<PanelView>(onPage);
                order.Sort((a, b) =>
                {
                    int byLayer = a.data.layer.CompareTo(b.data.layer);
                    return byLayer != 0 ? byLayer : onPage.IndexOf(a).CompareTo(onPage.IndexOf(b));
                });
                foreach (PanelView view in order) page.Add(view.root);
                var pageShade = Fill(new VisualElement { name = "page-shade", pickingMode = PickingMode.Ignore });
                pageShade.style.backgroundColor = Color.black;
                pageShade.style.opacity = 0f;
                page.Add(pageShade);
                pageShades.Add(pageShade);
            }
        }

        PanelView BuildPanel(ComicAsset.Panel data, int page, ComicTime time, Vector2 origin)
        {
            var view = new PanelView { data = data, page = page, pageSize = comic.pageSize, lecturaPorEncuadres = comic.lecturaPorEncuadres };
            float w = Mathf.Max(1f, data.rect.width);
            float h = Mathf.Max(1f, data.rect.height);
            view.rect = new Rect(data.rect.x + origin.x, data.rect.y + origin.y, w, h);
            view.polygon = LocalPolygon(data, w, h);

            var panel = new VisualElement { name = data.id, pickingMode = PickingMode.Ignore };
            panel.style.position = Position.Absolute;
            panel.style.left = data.rect.x;
            panel.style.top = data.rect.y;
            panel.style.width = w;
            panel.style.height = h;
            if (!Mathf.Approximately(data.rotation, 0f)) panel.style.rotate = new Rotate(data.rotation);
            panel.visible = false;
            panel.style.opacity = 0f;
            view.root = panel;

            // Lo que encuadra la cámara: lo que diga la viñeta o su caja (girada) con margen.
            if (data.camera.width > 1f && data.camera.height > 1f)
            {
                view.box = new Rect(data.camera.x + origin.x, data.camera.y + origin.y, data.camera.width, data.camera.height);
                view.tight = true;
            }
            else view.box = RotatedBounds(view.polygon, data.rotation, w, h, new Vector2(view.rect.x, view.rect.y));

            var model = new ComicShape.Shape
            {
                Polygon = view.polygon,
                Texture = data.image,
                Fill = data.cutout ? new Color(PlaceholderColor.r, PlaceholderColor.g, PlaceholderColor.b, 0.6f) : PlaceholderColor,
                Cutout = data.cutout,
                Shadow = data.shadow,
                FrameWidth = data.cutout ? 0f : data.frameWidth,
                FrameColor = data.frameColor,
            };
            if (data.image != null)
            {
                float iw = data.image.width;
                float ih = data.image.height;
                if (data.cutout)
                {
                    // Recorte: entero dentro de su caja y centrado.
                    float fit = Mathf.Min(w / iw, h / ih);
                    view.imageSize = new Vector2(iw * fit, ih * fit);
                    view.imagePos = (new Vector2(w, h) - view.imageSize) * 0.5f;
                }
                else
                {
                    // Cubrir la caja, ampliar con el zoom y centrar el foco sin destapar los bordes (como la maqueta).
                    float cover = Mathf.Max(w / iw, h / ih) * Mathf.Max(1f, data.zoom);
                    view.imageSize = new Vector2(iw * cover, ih * cover);
                    view.imagePos = new Vector2(
                        Mathf.Clamp(w * 0.5f - data.focus.x * view.imageSize.x, w - view.imageSize.x, 0f),
                        Mathf.Clamp(h * 0.5f - data.focus.y * view.imageSize.y, h - view.imageSize.y, 0f));
                }
                model.Image = new Rect(view.imagePos, view.imageSize);
            }
            view.body = Fill(new ComicShape(model, ComicShape.Part.Body) { name = "body" });
            panel.Add(view.body);

            if (data.image == null)
            {
                var box = Fill(new VisualElement { pickingMode = PickingMode.Ignore });
                box.style.alignItems = Align.Center;
                box.style.justifyContent = Justify.Center;
                view.placeholderId = Text(20, new Color(0.8f, 0.84f, 0.9f, 0.9f));
                SetFont(view.placeholderId, LabelFont);
                view.placeholderId.text = data.cutout ? $"{data.id} (recorte)" : data.id;
                box.Add(view.placeholderId);
                view.placeholderNote = Text(12, new Color(0.78f, 0.82f, 0.88f, 0.75f));
                view.placeholderNote.text = data.note ?? "";
                view.placeholderNote.style.unityTextAlign = TextAnchor.UpperCenter;
                box.Add(view.placeholderNote);
                panel.Add(box);
            }
            // El dibujo asociado lleva el mismo marco y atenuado que el resto de la página.
            // Los efectos y las cartelas pertenecen solo a las paradas de lectura.
            if (!data.Rides || data.captions?.Length > 0)
            {
                if (!data.cutout)
                {
                    view.fx = Fill(new VisualElement { name = "fx", pickingMode = PickingMode.Ignore });
                    panel.Add(view.fx);
                }

                view.captionHost = Fill(new VisualElement { name = "captions", pickingMode = PickingMode.Ignore });
                panel.Add(view.captionHost);
                view.captions = new CaptionView[data.captions.Length];
                for (int i = 0; i < data.captions.Length; i++)
                {
                    CaptionView caption = BuildCaption(data.captions[i], time, new Vector2(w, h));
                    view.captionHost.Add(caption.wrap);
                    caption.wrap.RegisterCallback<GeometryChangedEvent>(_ => LayoutCaptions(view));
                    view.captions[i] = caption;
                }
            }
            if (data.cutout) return view;

            view.frame = Fill(new ComicShape(model, ComicShape.Part.Frame) { name = "frame" });
            panel.Add(view.frame);
            view.shade = Fill(new ComicShape(model, ComicShape.Part.Shade) { name = "shade" });
            panel.Add(view.shade);
            return view;
        }

        /// <summary>Forma de la viñeta relativa a su caja, en sentido horario (en pantalla, con y hacia abajo).</summary>
        static Vector2[] LocalPolygon(ComicAsset.Panel data, float w, float h)
        {
            if (data.cutout || data.shape == null || data.shape.Length < 3)
                return new[] { new Vector2(0f, 0f), new Vector2(w, 0f), new Vector2(w, h), new Vector2(0f, h) };
            var points = new Vector2[data.shape.Length];
            float area = 0f;
            for (int i = 0; i < points.Length; i++)
            {
                points[i] = data.shape[i] - data.rect.position;
                Vector2 a = data.shape[i];
                Vector2 b = data.shape[(i + 1) % data.shape.Length];
                area += a.x * b.y - b.x * a.y;
            }
            if (area < 0f) Array.Reverse(points);
            return points;
        }

        static Rect RotatedBounds(Vector2[] polygon, float degrees, float w, float h, Vector2 origin)
        {
            float radians = degrees * Mathf.Deg2Rad;
            float cos = Mathf.Cos(radians);
            float sin = Mathf.Sin(radians);
            var c = new Vector2(w * 0.5f, h * 0.5f);
            var min = new Vector2(float.MaxValue, float.MaxValue);
            var max = new Vector2(float.MinValue, float.MinValue);
            foreach (Vector2 point in polygon)
            {
                Vector2 d = point - c;
                var turned = new Vector2(c.x + d.x * cos - d.y * sin, c.y + d.x * sin + d.y * cos);
                min = Vector2.Min(min, turned);
                max = Vector2.Max(max, turned);
            }
            return new Rect(origin + min, max - min);
        }

        CaptionView BuildCaption(ComicAsset.Caption data, ComicTime time, Vector2 panelSize)
        {
            data.text ??= "";
            var caption = new CaptionView { data = data };
            if (data.IsBalloon)
            {
                // Globo: lo dibuja ComicBalloon detrás del texto; la cola apunta a la boca de quien habla.
                caption.balloon = new ComicBalloon
                {
                    name = data.kind == ComicCaptionKind.Thought ? "thought" : "speech",
                    Thought = data.kind == ComicCaptionKind.Thought,
                    HasTail = data.kind == ComicCaptionKind.Speech && data.hasTail,
                    TailTarget = Vector2.Scale(data.tail, panelSize),
                };
                caption.wrap = caption.balloon;
                caption.wrap.style.position = Position.Absolute;
                caption.wrap.style.opacity = 0f;
                caption.ink = new Color(0.1f, 0.08f, 0.07f);
                caption.paper = caption.balloon.Paper;
                caption.edge = caption.balloon.Ink;
                caption.wrap.style.alignItems = Align.Center;
                BuildLines(caption, caption.wrap, caption.ink, TextAnchor.UpperCenter, captionFont, false);
                return caption;
            }

            bool letter = data.kind == ComicCaptionKind.Letter;
            Color paper, ink, edge;
            if (letter)
            {
                paper = new Color(0.96f, 0.93f, 0.83f);
                ink = new Color(0.24f, 0.16f, 0.09f);
                edge = new Color(0.55f, 0.41f, 0.25f);
            }
            else if (time == ComicTime.Past)
            {
                paper = new Color(0.12f, 0.095f, 0.135f);
                ink = new Color(0.95f, 0.9f, 0.8f);
                edge = new Color(0.8f, 0.65f, 0.4f);
            }
            else
            {
                paper = new Color(0.94f, 0.9f, 0.79f);
                ink = new Color(0.17f, 0.12f, 0.08f);
                edge = new Color(0.47f, 0.34f, 0.2f);
            }

            caption.wrap = new VisualElement { name = letter ? "letter" : "caption", pickingMode = PickingMode.Ignore };
            caption.wrap.style.position = Position.Absolute;
            caption.wrap.style.opacity = 0f;
            if (letter) caption.wrap.style.rotate = new Rotate(-0.8f);

            caption.shadow = new VisualElement { pickingMode = PickingMode.Ignore };
            caption.shadow.style.position = Position.Absolute;
            caption.shadow.style.backgroundColor = new Color(0f, 0f, 0f, 0.42f);
            caption.wrap.Add(caption.shadow);

            caption.plate = new VisualElement { pickingMode = PickingMode.Ignore };
            caption.plate.style.backgroundColor = paper;
            SetBorderColor(caption.plate, edge);
            caption.wrap.Add(caption.plate);

            // Filete interior: una segunda línea fina, como en las cajas de un libro ilustrado.
            caption.inner = new VisualElement { pickingMode = PickingMode.Ignore };
            SetBorderColor(caption.inner, new Color(edge.r, edge.g, edge.b, 0.45f));
            caption.plate.Add(caption.inner);

            caption.ink = ink;
            caption.paper = paper;
            caption.edge = edge;
            caption.inner.style.alignItems = Align.FlexStart;
            BuildLines(caption, caption.inner, ink, TextAnchor.UpperLeft, letter && letterFont != null ? letterFont : captionFont, letter && letterFont == null);
            return caption;
        }

        /// <summary>
        /// Una etiqueta por frase (el texto trae un salto de línea entre frases, puesto a propósito): así cada frase
        /// empieza en su línea, con algo de aire antes, y reparte sus palabras por igual entre sus líneas sin dejar una
        /// sola al final (ver <see cref="LayoutCaptions"/>). Desde el principio llevan todo el texto, en transparente:
        /// el contenedor tiene ya su tamaño final y los textos de la viñeta se colocan una sola vez, sin moverse cuando sale
        /// el siguiente.
        /// </summary>
        static void BuildLines(CaptionView caption, VisualElement host, Color ink, TextAnchor align, Font font, bool italic)
        {
            caption.sentences = caption.data.text.Split('\n');
            caption.lines = new Label[caption.sentences.Length];
            for (int i = 0; i < caption.sentences.Length; i++)
            {
                Label line = Text(CaptionFontPx, ink);
                line.enableRichText = true;
                line.style.unityTextAlign = align;
                line.style.flexShrink = 0f;
                SetFont(line, font);
                if (italic) line.style.unityFontStyleAndWeight = FontStyle.Italic;
                line.text = caption.sentences[i];
                host.Add(line);
                caption.lines[i] = line;
            }
        }

        /// <summary>Recalcula lo que depende del tamaño de pantalla: el aumento de cada viñeta y los textos.</summary>
        void ApplyScale()
        {
            foreach (PanelView view in views)
            {
                view.frameScale = FrameScale(view);
                float px = 1f / view.frameScale; // unidades de página por píxel de pantalla con la viñeta encuadrada
                SizePlaceholder(view, px);
                foreach (CaptionView caption in view.captions) SizeCaption(caption, view, px);
                foreach (PanelView rider in view.riders)
                {
                    rider.frameScale = view.frameScale;
                    if (comic.lecturaPorEncuadres)
                    {
                        rider.box = view.box;
                        rider.tight = view.tight;
                        foreach (CaptionView caption in rider.captions) SizeCaption(caption, rider, px);
                    }
                    SizePlaceholder(rider, px);
                }
            }
            if (views.Count > 0 && particles.parent != null) particles.SetUnit(1f / views[current].frameScale);
        }

        static void SizePlaceholder(PanelView view, float px)
        {
            if (view.placeholderId == null) return;
            view.placeholderId.style.fontSize = 30f * px;
            view.placeholderNote.style.fontSize = 20f * px;
            view.placeholderNote.style.marginTop = 12f * px;
            view.placeholderNote.style.paddingLeft = view.placeholderNote.style.paddingRight = 30f * px;
        }

        void SizeCaption(CaptionView caption, PanelView view, float px)
        {
            bool letter = caption.data.kind == ComicCaptionKind.Letter;
            bool balloon = caption.balloon != null;
            float inset = CaptionInsetPx * px;
            float left = caption.data.anchor.x * view.rect.width;
            float top = caption.data.anchor.y * view.rect.height;
            // Sitio a la derecha del ancla, a la altura del ancla, hasta el borde de la forma (no el de la caja), de
            // la página y de lo que encuadra la cámara. Si la caja no cabe, LayoutCaptions la recoloca cuando tenga
            // tamaño.
            float edge = Mathf.Min(Extent(view.polygon, Mathf.Min(top + 2f, view.rect.height), true).y, ViewRight(view));
            float room = Mathf.Max(edge - left - inset - view.body.Model.FrameWidth * 0.5f, 240f * px);
            caption.wrap.style.left = left;
            caption.wrap.style.top = top;

            // Ancho: el de unas 30–34 letras del cuerpo de letra de la caja, más el relleno.
            float font = balloon ? BalloonFontPx : letter ? LetterFontPx : CaptionFontPx;
            float chars = balloon ? BalloonLineChars : letter ? LetterLineChars : CaptionLineChars;
            float charEm = letter ? ItalicCharEm : RomanCharEm;
            float padX = balloon ? 24f : letter ? 22f : 20f;
            float padY = balloon ? 14f : letter ? 14f : 12f;
            float chrome = balloon ? 0f : 1.6f + 3.5f + 0.9f; // marco, margen y filete de las cajas
            // La caja puede llegar hasta el borde; lo que limita el largo de línea son las etiquetas de cada frase
            // (LayoutCaptions), que empiezan con el largo nominal.
            caption.wrap.style.maxWidth = Mathf.Max(80f * px, room);
            caption.chrome = 2f * (padX + chrome) * px;
            caption.lineMax = chars * charEm * font * px;
            caption.lineChars = chars;
            caption.balanced = false;
            caption.narrowed = 0;
            for (int i = 0; i < caption.lines.Length; i++)
            {
                caption.lines[i].style.maxWidth = caption.lineMax;
                caption.lines[i].style.fontSize = font * px;
                caption.lines[i].style.marginTop = i > 0 ? SentenceGapEm * font * px : 0f;
            }

            if (balloon)
            {
                caption.balloon.Unit = px;
                Pad(caption.wrap, padY * px, padX * px);
                caption.balloon.MarkDirtyRepaint();
                return;
            }

            caption.shadow.style.left = 4f * px;
            caption.shadow.style.top = 5f * px;
            caption.shadow.style.right = -4f * px;
            caption.shadow.style.bottom = -5f * px;
            caption.shadow.style.borderTopLeftRadius = caption.shadow.style.borderTopRightRadius =
                caption.shadow.style.borderBottomLeftRadius = caption.shadow.style.borderBottomRightRadius = 3f * px;

            SetBorderWidth(caption.plate, 1.6f * px, 3f * px);
            Pad(caption.plate, 3.5f * px, 3.5f * px);
            SetBorderWidth(caption.inner, 0.9f * px, 2f * px);
            Pad(caption.inner, padY * px, padX * px);
            // La colocación la hace LayoutCaptions cuando la caja tenga su tamaño nuevo (GeometryChangedEvent).
        }

        /// <summary>
        /// Coloca los textos de una viñeta. Cada caja va donde dice su ancla, recolocada hacia dentro si se saldría de
        /// la forma (en una viñeta inclinada, el borde que cuenta es el del polígono), de la página o de lo que encuadra
        /// la cámara. Además se leen en el orden en que salen, de arriba abajo: ninguna caja empieza más arriba que el
        /// final de la anterior, así que dos textos nunca quedan a la misma altura uno al lado del otro ni se pisan. Si
        /// la pila no cabe por abajo, sube entera. Las cajas tienen su tamaño final desde el principio, incluso ocultas.
        /// </summary>
        static void LayoutCaptions(PanelView view)
        {
            CaptionView[] captions = view.captions;
            int n = captions.Length;
            if (n == 0) return;
            var boxes = new Rect[n];
            for (int i = 0; i < n; i++)
            {
                Rect layout = captions[i].wrap.layout;
                if (float.IsNaN(layout.width) || layout.width < 1f) return; // aún sin tamaño: volverá a llamarse
                boxes[i] = new Rect(captions[i].data.anchor.x * view.rect.width, captions[i].data.anchor.y * view.rect.height, layout.width, layout.height);
            }
            float unit = 1f / view.frameScale;
            float inset = CaptionInsetPx * unit + view.body.Model.FrameWidth * 0.5f;
            float gap = CaptionGapPx * unit;

            // Cortes de línea: cada frase ocupa su propia línea si cabe (o pasa poco del largo de línea); si no, se
            // parte en el menor número de líneas posible, repartiendo las palabras por igual y evitando dejar al final de
            // una línea palabras como «a», «de» o «la» (ver BreakLines). Los saltos se escriben en el texto: así la
            // etiqueta no vuelve a partirlo a su manera. Se mide con la letra ya aplicada, así que se hace aquí, después
            // de la maquetación; la colocación espera al fotograma siguiente.
            bool resized = false;
            foreach (CaptionView caption in captions)
            {
                if (caption.balanced) continue;
                caption.balanced = true;
                float max = caption.wrap.resolvedStyle.maxWidth.value;
                if (float.IsNaN(max) || max <= caption.chrome) continue;
                float room = max - caption.chrome;
                float line = Mathf.Min(room, caption.lineMax);
                for (int i = 0; i < caption.lines.Length; i++)
                {
                    Label label = caption.lines[i];
                    string sentence = caption.sentences[i];
                    float single = label.MeasureTextSize(sentence, 0f, VisualElement.MeasureMode.Undefined, 0f, VisualElement.MeasureMode.Undefined).x;
                    bool keep = single <= room - 1.5f && sentence.Length <= caption.lineChars * ShortSentenceSlack;
                    label.text = keep ? sentence : BreakLines(label, sentence, line);
                    label.style.maxWidth = room;
                }
                resized = true;
            }
            if (resized) return;

            // Respetar primero los espacios que dejó el dibujo para cada globo: dos globos a la misma
            // altura, uno a cada lado de una cara, no necesitan una pila vertical.
            bool crowded = false;
            if (view.lecturaPorEncuadres)
            {
                for (int i = 0; i < n; i++)
                {
                    Rect caja = boxes[i];
                    Place(view, ref caja, inset, caja.position);
                    for (int j = 0; j < i; j++) crowded |= caja.Overlaps(boxes[j]);
                    boxes[i] = caja;
                }
            }
            if (!view.lecturaPorEncuadres || crowded)
            {
                var anchors = new Vector2[n];
                for (int i = 0; i < n; i++)
                {
                    anchors[i] = boxes[i].position;
                    Vector2 want = anchors[i];
                    if (i > 0) want.y = Mathf.Max(want.y, boxes[i - 1].yMax + gap);
                    Rect box = boxes[i];
                    Place(view, ref box, inset, want);
                    boxes[i] = box;
                }
                // Si la última se sale por abajo, la pila sube lo justo, sin pasar del borde de arriba.
                for (int i = n - 1; i >= 0; i--)
                {
                    Rect box = boxes[i];
                    Vector2 down = Down(view, box);
                    float lowest = down.y - inset - box.height;
                    if (i < n - 1) lowest = Mathf.Min(lowest, boxes[i + 1].y - gap - box.height);
                    if (box.y <= lowest + 0.01f) break;
                    box.y = Mathf.Max(lowest, down.x + inset);
                    Across(view, ref box, inset, anchors[i].x);
                    boxes[i] = box;
                }

                crowded = false;
                for (int i = 1; i < n; i++) crowded |= boxes[i].y < boxes[i - 1].yMax + gap * 0.5f;
                if (crowded)
                {
                    // No caben uno debajo de otro: cada caja vuelve a su ancla (recolocada dentro), que en esas viñetas
                    // las escalona en diagonal, de arriba a la izquierda hacia abajo a la derecha. Lo avisa Crowded.
                    for (int i = 0; i < n; i++)
                    {
                        Rect box = boxes[i];
                        Place(view, ref box, inset, anchors[i]);
                        boxes[i] = box;
                    }
                }
            }
            view.crowded = crowded;
            for (int i = 0; i < n; i++)
            {
                CaptionView caption = captions[i];
                Rect box = boxes[i];
                Rect layout = caption.wrap.layout;
                if (Mathf.Abs(layout.x - box.x) > 0.5f) caption.wrap.style.left = box.x;
                if (Mathf.Abs(layout.y - box.y) > 0.5f) caption.wrap.style.top = box.y;
                // Si donde ha quedado la forma es más estrecha que la caja, la caja se estrecha (y se vuelve a colocar
                // cuando cambie de tamaño).
                Vector2 across = Sides(view, box);
                float fits = across.y - across.x - 2f * inset;
                float max = caption.wrap.resolvedStyle.maxWidth.value;
                if (box.width > fits + 1f && fits > 80f * unit && caption.narrowed < 4 && (float.IsNaN(max) || fits < max - 1f))
                {
                    caption.wrap.style.maxWidth = fits;
                    caption.balanced = false;
                    caption.narrowed++;
                }
            }
        }

        // Palabras que no deben quedar al final de una línea, porque se leen con la siguiente: artículos, preposiciones
        // y conjunciones (las fuertes) y otras palabras cortas que se pegan al verbo (las débiles).
        static readonly HashSet<string> Clingy = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "a", "al", "con", "de", "del", "el", "en", "la", "las", "los", "mi", "o", "para", "por", "su", "sus", "tu",
            "un", "una", "y", "«", "¿", "¡",
        };
        static readonly HashSet<string> SlightlyClingy = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            "lo", "me", "no", "que", "se", "si", "te", "ya",
        };
        const float ClingyCost = 0.5f;
        const float SlightlyClingyCost = 0.2f;
        const float PunctuationBonus = 0.06f;  // cortar después de coma, dos puntos, punto y coma o punto
        const float ExtraLineCost = 0.15f;     // una línea más que el mínimo, si así se corta mejor

        /// <summary>
        /// Parte una frase en líneas de como mucho <paramref name="limit"/> de ancho: con el mínimo de líneas (o una
        /// más, si así corta mucho mejor), repartiendo las palabras por igual (sin una palabra sola al final), mejor
        /// después de una coma o de dos puntos y sin dejar al final de línea palabras como «de», «la» o «y». Devuelve
        /// la frase con saltos de línea en lugar de los espacios donde corta (mismo largo, para la escritura letra a
        /// letra). </summary>
        static string BreakLines(Label label, string text, float limit)
        {
            string[] words = text.Split(' ');
            int count = words.Length;
            if (count < 2) return text;
            var widths = new float[count];
            for (int i = 0; i < count; i++) widths[i] = Measure(label, words[i]);
            float space = Mathf.Max(0f, Measure(label, "n n") - 2f * Measure(label, "n"));
            var prefix = new float[count + 1];
            for (int i = 0; i < count; i++) prefix[i + 1] = prefix[i] + widths[i];

            // Mínimo de líneas: el corte voraz al ancho límite.
            int fewest = 1;
            float run = widths[0];
            for (int i = 1; i < count; i++)
            {
                if (run + space + widths[i] > limit) { fewest++; run = widths[i]; }
                else run += space + widths[i];
            }
            if (fewest < 2) return text;

            int[] best = null;
            float bestCost = float.PositiveInfinity;
            for (int lines = fewest; lines <= Mathf.Min(fewest + 1, count); lines++)
            {
                int[] starts = SolveBreaks(words, prefix, space, limit, lines, out float cost);
                if (starts == null) continue;
                cost += ExtraLineCost * (lines - fewest);
                if (cost < bestCost)
                {
                    bestCost = cost;
                    best = starts;
                }
            }
            if (best == null) return text;
            var breaks = new HashSet<int>(best);
            var builder = new StringBuilder(text.Length);
            for (int i = 0; i < count; i++)
            {
                if (i > 0) builder.Append(breaks.Contains(i) ? '\n' : ' ');
                builder.Append(words[i]);
            }
            return builder.ToString();
        }

        /// <summary>Reparto de las palabras en exactamente <paramref name="lines"/> líneas con el menor coste
        /// (programación dinámica). Devuelve el índice de la palabra que empieza cada línea a partir de la segunda,
        /// o null si no se puede.</summary>
        static int[] SolveBreaks(string[] words, float[] prefix, float space, float limit, int lines, out float total)
        {
            int count = words.Length;
            total = float.PositiveInfinity;
            if (count < lines) return null;
            float target = (prefix[count] + space * (count - 1)) / lines;
            var cost = new float[lines + 1, count + 1];
            var from = new int[lines + 1, count + 1];
            for (int k = 0; k <= lines; k++)
                for (int i = 0; i <= count; i++) cost[k, i] = float.PositiveInfinity;
            cost[0, 0] = 0f;
            for (int k = 1; k <= lines; k++)
            {
                for (int i = k; i <= count; i++)
                {
                    for (int j = k - 1; j < i; j++)
                    {
                        if (float.IsPositiveInfinity(cost[k - 1, j])) continue;
                        float w = prefix[i] - prefix[j] + space * (i - j - 1);
                        if (w > limit && i - j > 1) continue;
                        float d = (target - w) / target;
                        float c = d * d;
                        if (i < count)
                        {
                            string last = words[i - 1];
                            string key = last.Trim('«', '»', ',', '.', ':', ';');
                            if (Clingy.Contains(key)) c += ClingyCost;
                            else if (SlightlyClingy.Contains(key)) c += SlightlyClingyCost;
                            char end = last[last.Length - 1];
                            if (end == ',' || end == ':' || end == ';' || end == '.') c -= PunctuationBonus;
                        }
                        if (cost[k - 1, j] + c < cost[k, i])
                        {
                            cost[k, i] = cost[k - 1, j] + c;
                            from[k, i] = j;
                        }
                    }
                }
            }
            if (float.IsPositiveInfinity(cost[lines, count])) return null;
            total = cost[lines, count];
            var starts = new int[lines - 1];
            for (int k = lines, i = count; k > 1; k--)
            {
                i = from[k, i];
                starts[k - 2] = i;
            }
            return starts;
        }

        static float Measure(Label label, string text) =>
            label.MeasureTextSize(text, 0f, VisualElement.MeasureMode.Undefined, 0f, VisualElement.MeasureMode.Undefined).x;

        /// <summary>Recoloca la caja dentro de lo visible de la viñeta. Dos pasadas: al moverla en vertical cambian
        /// los bordes laterales que le tocan, y al revés.</summary>
        static void Place(PanelView view, ref Rect box, float inset, Vector2 want)
        {
            box.position = want;
            // Cada pasada parte del sitio pedido (no del de la pasada anterior), así la caja no se aleja de él más de
            // lo necesario.
            for (int pass = 0; pass < 3; pass++)
            {
                Across(view, ref box, inset, want.x);
                Vector2 down = Down(view, box);
                box.y = Mathf.Clamp(want.y, down.x + inset, Mathf.Max(down.x + inset, down.y - inset - box.height));
            }
            Across(view, ref box, inset, want.x);
        }

        /// <summary>Solo en horizontal, a la altura en que está la caja: lo más cerca posible de <paramref name="wantX"/>.</summary>
        static void Across(PanelView view, ref Rect box, float inset, float wantX)
        {
            Vector2 across = Sides(view, box);
            box.x = Mathf.Clamp(wantX, across.x + inset, Mathf.Max(across.x + inset, across.y - inset - box.width));
        }

        static Vector2 Sides(PanelView view, Rect box)
        {
            Vector2 across = Span(view.polygon, box.y, box.yMax, true);
            return new Vector2(Mathf.Max(across.x, ViewLeft(view)), Mathf.Min(across.y, ViewRight(view)));
        }

        static Vector2 Down(PanelView view, Rect box)
        {
            Vector2 down = Span(view.polygon, box.x, box.xMax, false);
            return new Vector2(Mathf.Max(down.x, ViewTop(view)), Mathf.Min(down.y, ViewBottom(view)));
        }

        // Bordes de lo que se ve, en coordenadas de la caja de la viñeta: la página (que recorta lo que se sale) y,
        // si la viñeta dice qué encuadrar, ese encuadre (lo de fuera no sale en pantalla). En una viñeta girada no se
        // aplican: su caja no está alineada con la página.
        static bool Upright(PanelView view) => Mathf.Approximately(view.data.rotation, 0f);
        static float ViewLeft(PanelView view) => !Upright(view) ? float.MinValue : view.tight ? Mathf.Max(-view.data.rect.x, view.box.x - view.rect.x) : -view.data.rect.x;
        static float ViewTop(PanelView view) => !Upright(view) ? float.MinValue : view.tight ? Mathf.Max(-view.data.rect.y, view.box.y - view.rect.y) : -view.data.rect.y;
        static float ViewRight(PanelView view) => !Upright(view) ? float.MaxValue : view.tight ? Mathf.Min(view.pageSize.x - view.data.rect.x, view.box.xMax - view.rect.x) : view.pageSize.x - view.data.rect.x;
        static float ViewBottom(PanelView view) => !Upright(view) ? float.MaxValue : view.tight ? Mathf.Min(view.pageSize.y - view.data.rect.y, view.box.yMax - view.rect.y) : view.pageSize.y - view.data.rect.y;

        /// <summary>Lo que ocupa el polígono convexo en horizontal (x mín., x máx.) a lo largo de una franja de alturas
        /// [a, b], o en vertical (y mín., y máx.) a lo largo de una franja de anchos. En una forma convexa basta con
        /// mirar los dos extremos de la franja.</summary>
        static Vector2 Span(Vector2[] polygon, float a, float b, bool horizontal)
        {
            Vector2 first = Extent(polygon, a, horizontal);
            Vector2 second = Extent(polygon, b, horizontal);
            return new Vector2(Mathf.Max(first.x, second.x), Mathf.Min(first.y, second.y));
        }

        static Vector2 Extent(Vector2[] polygon, float at, bool horizontal)
        {
            float min = float.MaxValue, max = float.MinValue;
            for (int i = 0; i < polygon.Length; i++)
            {
                Vector2 p = polygon[i];
                Vector2 q = polygon[(i + 1) % polygon.Length];
                float pa = horizontal ? p.y : p.x, qa = horizontal ? q.y : q.x;
                float pb = horizontal ? p.x : p.y, qb = horizontal ? q.x : q.y;
                if ((at < Mathf.Min(pa, qa)) || (at > Mathf.Max(pa, qa))) continue;
                float cross = Mathf.Approximately(pa, qa) ? pb : Mathf.Lerp(pb, qb, (at - pa) / (qa - pa));
                if (Mathf.Approximately(pa, qa)) { min = Mathf.Min(min, Mathf.Min(pb, qb)); max = Mathf.Max(max, Mathf.Max(pb, qb)); }
                min = Mathf.Min(min, cross);
                max = Mathf.Max(max, cross);
            }
            if (min > max)
            {
                // Fuera de la forma: se usa su caja entera.
                foreach (Vector2 p in polygon)
                {
                    float value = horizontal ? p.x : p.y;
                    min = Mathf.Min(min, value);
                    max = Mathf.Max(max, value);
                }
            }
            return new Vector2(min, max);
        }

        // ---------------------------------------------------------------- sonido

        void Play(AudioClip clip, float volume)
        {
            if (clip == null || effects == null) return;
            effects.PlayOneShot(clip, effectsVolume * volume);
        }

        void SwitchAmbience(int page, float seconds)
        {
            AudioClip clip = comic.pages[page].ambience;
            AudioSource front = ambience[ambienceFront];
            ambienceFadeSpeed = ambienceVolume / Mathf.Max(0.05f, seconds);
            ambienceFrontTarget = clip != null ? ambienceVolume : 0f;
            if (front.clip == clip && front.isPlaying) return;
            ambienceFront = 1 - ambienceFront;
            AudioSource next = ambience[ambienceFront];
            next.Stop();
            next.clip = clip;
            next.volume = 0f;
            if (clip != null) next.Play();
        }

        void FadeAmbienceOut(float seconds)
        {
            ambienceFrontTarget = 0f;
            ambienceFadeSpeed = Mathf.Max(ambience[ambienceFront].volume, 0.01f) / Mathf.Max(0.05f, seconds);
        }

        void UpdateAudio(float dt)
        {
            for (int i = 0; i < ambience.Length; i++)
            {
                AudioSource source = ambience[i];
                if (source == null) continue;
                float target = i == ambienceFront ? ambienceFrontTarget : 0f;
                source.volume = Mathf.MoveTowards(source.volume, target, ambienceFadeSpeed * dt);
                if (i != ambienceFront && source.isPlaying && source.volume <= 0f) source.Stop();
            }
        }

        void StopAudio()
        {
            foreach (AudioSource source in ambience)
            {
                if (source == null) continue;
                source.Stop();
                source.volume = 0f;
            }
            ambienceFrontTarget = 0f;
        }

        // ---------------------------------------------------------------- utilidades

        static float Smooth(float t)
        {
            t = Mathf.Clamp01(t);
            return t * t * (3f - 2f * t);
        }

        static float EaseInOut(float t)
        {
            t = Mathf.Clamp01(t);
            return t < 0.5f ? 4f * t * t * t : 1f - Mathf.Pow(-2f * t + 2f, 3f) * 0.5f;
        }

        static float EaseOut(float t)
        {
            t = Mathf.Clamp01(t);
            return 1f - Mathf.Pow(1f - t, 3f);
        }

        static T Fill<T>(T element) where T : VisualElement
        {
            element.style.position = Position.Absolute;
            element.style.left = 0f;
            element.style.right = 0f;
            element.style.top = 0f;
            element.style.bottom = 0f;
            return element;
        }

        static Label Text(float size, Color color)
        {
            var label = new Label();
            label.style.fontSize = size;
            label.style.color = color;
            label.style.whiteSpace = WhiteSpace.Normal;
            label.style.marginLeft = label.style.marginRight = label.style.marginTop = label.style.marginBottom = 0f;
            label.style.paddingLeft = label.style.paddingRight = label.style.paddingTop = label.style.paddingBottom = 0f;
            label.pickingMode = PickingMode.Ignore;
            return label;
        }

        static void SetFont(VisualElement element, Font font)
        {
            if (font != null) element.style.unityFontDefinition = FontDefinition.FromFont(font);
        }

        static void Border(VisualElement element, float width, Color color, float radius)
        {
            SetBorderColor(element, color);
            SetBorderWidth(element, width, radius);
        }

        static void SetBorderColor(VisualElement element, Color color)
        {
            element.style.borderLeftColor = element.style.borderRightColor = element.style.borderTopColor = element.style.borderBottomColor = color;
        }

        static void SetBorderWidth(VisualElement element, float width, float radius)
        {
            element.style.borderLeftWidth = element.style.borderRightWidth = element.style.borderTopWidth = element.style.borderBottomWidth = width;
            element.style.borderTopLeftRadius = element.style.borderTopRightRadius =
                element.style.borderBottomLeftRadius = element.style.borderBottomRightRadius = radius;
        }

        static void Pad(VisualElement element, float vertical, float horizontal)
        {
            element.style.paddingTop = element.style.paddingBottom = vertical;
            element.style.paddingLeft = element.style.paddingRight = horizontal;
        }
    }

    /// <summary>
    /// Una viñeta dibujada con mallas, porque UI Toolkit solo recorta rectángulos. Tres partes comparten la misma
    /// forma: el cuerpo (sombra, imagen recortada al polígono con las UV calculadas y destello), el marco (trazo
    /// centrado en el borde del polígono, como la maqueta) y la capa oscura con la que se atenúan las viñetas ya vistas. Todo en coordenadas de la
    /// caja de la viñeta (unidades de página); la sombra y el suavizado de bordes pueden salirse de ella.
    /// </summary>
    public class ComicShape : VisualElement
    {
        public enum Part { Body, Frame, Shade }

        public class Shape
        {
            public Vector2[] Polygon;   // sentido horario, relativo a la caja
            public Texture2D Texture;
            public Rect Image;          // dónde cae la imagen entera (relativo a la caja); se anima con los efectos
            public Color Fill;          // sin imagen
            public bool Cutout;         // recorte con alfa: la imagen entera, sin forma ni marco
            public bool Shadow;
            public float FrameWidth;
            public Color FrameColor;
            public float Flash;         // destello blanco de la entrada «golpe»
            public float Dim;           // 0–1: capa oscura de las viñetas ya vistas (la dibuja la parte Shade)
            public float Darken;        // 0–1: oscurecido de la imagen de un recorte, que no lleva capa encima
        }

        const float Fringe = 1f;        // borde suavizado, en unidades de página
        static readonly Vector2 ShadowOffset = new Vector2(10f, 16f);
        static readonly Vector2[] ShadowTaps =
        {
            new Vector2(0f, 0f), new Vector2(-6f, 0f), new Vector2(6f, 0f), new Vector2(0f, -6f), new Vector2(0f, 6f),
            new Vector2(-12f, -4f), new Vector2(12f, 4f), new Vector2(-4f, 12f), new Vector2(4f, -12f),
        };
        static readonly Color ShadeColor = new Color(0.01f, 0.01f, 0.02f);

        public readonly Shape Model;
        readonly Part part;

        public ComicShape(Shape model, Part part)
        {
            Model = model;
            this.part = part;
            pickingMode = PickingMode.Ignore;
            generateVisualContent += Draw;
        }

        void Draw(MeshGenerationContext context)
        {
            Shape s = Model;
            switch (part)
            {
                case Part.Body:
                    DrawBody(context, s);
                    break;
                case Part.Frame:
                    if (s.FrameWidth <= 0f || s.Cutout) return;
                    Painter2D painter = context.painter2D;
                    Vector2[] edge = s.Polygon;
                    painter.lineWidth = s.FrameWidth;
                    painter.strokeColor = s.FrameColor;
                    painter.lineJoin = LineJoin.Miter;
                    painter.BeginPath();
                    painter.MoveTo(edge[0]);
                    for (int i = 1; i < edge.Length; i++) painter.LineTo(edge[i]);
                    painter.ClosePath();
                    painter.Stroke();
                    break;
                case Part.Shade:
                    if (s.Dim > 0.002f) FillPolygon(context, s.Polygon, new Color(ShadeColor.r, ShadeColor.g, ShadeColor.b, s.Dim), Fringe);
                    break;
            }
        }

        static void DrawBody(MeshGenerationContext context, Shape s)
        {
            var tint = new Color(1f - s.Darken, 1f - s.Darken, 1f - s.Darken, 1f);
            if (s.Cutout)
            {
                Vector2[] quad = Quad(s.Image);
                if (s.Texture == null)
                {
                    FillPolygon(context, quad, s.Fill, Fringe);
                    return;
                }
                if (s.Shadow)
                {
                    // Sombra del recorte: su silueta en negro, desplazada (10, 16) como en la maqueta y repetida
                    // alrededor de ese punto para que el borde salga difuminado.
                    for (int i = 0; i < ShadowTaps.Length; i++)
                    {
                        var at = new Rect(s.Image.position + ShadowOffset + ShadowTaps[i], s.Image.size);
                        TexturedPolygon(context, Quad(at), s.Texture, at, new Color(0f, 0f, 0f, 0.13f), 0f);
                    }
                }
                TexturedPolygon(context, quad, s.Texture, s.Image, tint, 0f);
                return;
            }
            if (s.Shadow)
            {
                // Sombra suave: la forma desplazada (10, 16) con un borde ancho que se desvanece (≈ desenfoque de 14).
                Vector2[] dropped = Offset(s.Polygon, -6f);
                for (int i = 0; i < dropped.Length; i++) dropped[i] += ShadowOffset;
                FillPolygon(context, dropped, new Color(0f, 0f, 0f, 0.7f), 30f);
            }
            if (s.Texture != null) TexturedPolygon(context, s.Polygon, s.Texture, s.Image, tint, Fringe);
            else FillPolygon(context, s.Polygon, s.Fill * tint, Fringe);
            if (s.Flash > 0.002f) FillPolygon(context, s.Polygon, new Color(1f, 0.97f, 0.9f, s.Flash), Fringe);
        }

        static Vector2[] Quad(Rect r) => new[] { new Vector2(r.xMin, r.yMin), new Vector2(r.xMax, r.yMin), new Vector2(r.xMax, r.yMax), new Vector2(r.xMin, r.yMax) };

        /// <summary>Polígono convexo relleno de un color, con un anillo exterior que se desvanece (suavizado o sombra).</summary>
        static void FillPolygon(MeshGenerationContext context, Vector2[] polygon, Color color, float fringe)
        {
            int n = polygon.Length;
            Vector2[] outer = Offset(polygon, fringe);
            MeshWriteData mesh = context.Allocate(n * 2, (n - 2) * 3 + n * 6);
            Color32 solid = color;
            Color32 clear = new Color(color.r, color.g, color.b, 0f);
            for (int i = 0; i < n; i++) mesh.SetNextVertex(new Vertex { position = new Vector3(polygon[i].x, polygon[i].y, Vertex.nearZ), tint = solid });
            for (int i = 0; i < n; i++) mesh.SetNextVertex(new Vertex { position = new Vector3(outer[i].x, outer[i].y, Vertex.nearZ), tint = clear });
            WriteIndices(mesh, n);
        }

        /// <summary>Polígono convexo con la imagen: cada vértice toma la UV del punto de la imagen que le cae encima.</summary>
        static void TexturedPolygon(MeshGenerationContext context, Vector2[] polygon, Texture2D texture, Rect image, Color tint, float fringe)
        {
            int n = polygon.Length;
            bool soft = fringe > 0f;
            Vector2[] outer = soft ? Offset(polygon, fringe) : null;
            MeshWriteData mesh = context.Allocate(soft ? n * 2 : n, (n - 2) * 3 + (soft ? n * 6 : 0), texture);
            Color32 solid = tint;
            Color32 clear = new Color(tint.r, tint.g, tint.b, 0f);
            for (int i = 0; i < n; i++) mesh.SetNextVertex(TexturedVertex(polygon[i], image, solid));
            if (soft)
            {
                for (int i = 0; i < n; i++) mesh.SetNextVertex(TexturedVertex(outer[i], image, clear));
            }
            for (int i = 1; i < n - 1; i++)
            {
                mesh.SetNextIndex(0);
                mesh.SetNextIndex((ushort)i);
                mesh.SetNextIndex((ushort)(i + 1));
            }
            if (soft) WriteRing(mesh, n);
        }

        static Vertex TexturedVertex(Vector2 point, Rect image, Color32 tint)
        {
            float u = (point.x - image.x) / image.width;
            float v = 1f - (point.y - image.y) / image.height; // las UV de una textura van de abajo arriba
            return new Vertex
            {
                position = new Vector3(point.x, point.y, Vertex.nearZ),
                tint = tint,
                uv = new Vector2(u, v), // el renderizador las lleva al atlas si hace falta
            };
        }

        static void WriteIndices(MeshWriteData mesh, int n)
        {
            for (int i = 1; i < n - 1; i++)
            {
                mesh.SetNextIndex(0);
                mesh.SetNextIndex((ushort)i);
                mesh.SetNextIndex((ushort)(i + 1));
            }
            WriteRing(mesh, n);
        }

        static void WriteRing(MeshWriteData mesh, int n)
        {
            for (int i = 0; i < n; i++)
            {
                int j = (i + 1) % n;
                ushort a = (ushort)i, b = (ushort)j, outerA = (ushort)(n + i), outerB = (ushort)(n + j);
                mesh.SetNextIndex(a);
                mesh.SetNextIndex(outerA);
                mesh.SetNextIndex(outerB);
                mesh.SetNextIndex(a);
                mesh.SetNextIndex(outerB);
                mesh.SetNextIndex(b);
            }
        }

        /// <summary>Desplaza un polígono convexo en sentido horario: hacia fuera con distancia positiva.</summary>
        public static Vector2[] Offset(Vector2[] polygon, float distance)
        {
            int n = polygon.Length;
            var result = new Vector2[n];
            for (int i = 0; i < n; i++)
            {
                Vector2 previous = polygon[(i - 1 + n) % n];
                Vector2 point = polygon[i];
                Vector2 next = polygon[(i + 1) % n];
                Vector2 n1 = Normal(point - previous);
                Vector2 n2 = Normal(next - point);
                float k = 1f + Vector2.Dot(n1, n2);
                result[i] = point + (k > 0.2f ? (n1 + n2) * (distance / k) : (n1 + n2).normalized * distance);
            }
            return result;
        }

        static Vector2 Normal(Vector2 edge) => new Vector2(edge.y, -edge.x).normalized;

        /// <summary>¿Está el punto dentro del polígono convexo (sentido horario)?</summary>
        public static bool Contains(Vector2[] polygon, Vector2 point)
        {
            for (int i = 0; i < polygon.Length; i++)
            {
                Vector2 a = polygon[i];
                Vector2 b = polygon[(i + 1) % polygon.Length];
                Vector2 edge = b - a;
                Vector2 to = point - a;
                if (edge.x * to.y - edge.y * to.x < 0f) return false;
            }
            return true;
        }
    }

    /// <summary>
    /// Globo de historieta dibujado con Painter2D detrás de su texto: fondo claro, borde oscuro y esquinas muy
    /// redondeadas. El de diálogo lleva una cola hacia <see cref="TailTarget"/> (la boca de quien habla, en
    /// coordenadas de la viñeta); el de pensamiento, borde punteado y sin cola. Grosores en píxeles de pantalla
    /// multiplicados por <see cref="Unit"/> (unidades de página por píxel con la viñeta encuadrada).
    /// </summary>
    public class ComicBalloon : VisualElement
    {
        public bool Thought;
        public bool HasTail;
        public Vector2 TailTarget;
        public float Unit = 1f;
        public Color Paper = new Color(0.985f, 0.97f, 0.935f);
        public Color Ink = new Color(0.1f, 0.08f, 0.08f);

        public ComicBalloon()
        {
            pickingMode = PickingMode.Ignore;
            generateVisualContent += Draw;
            // Al recolocarse (para no salirse de la viñeta) la cola tiene que seguir apuntando al mismo sitio.
            RegisterCallback<GeometryChangedEvent>(_ => MarkDirtyRepaint());
        }

        void Draw(MeshGenerationContext context)
        {
            float w = layout.width, h = layout.height;
            if (float.IsNaN(w) || w < 1f || h < 1f) return;
            Painter2D painter = context.painter2D;
            float line = 2.2f * Unit;
            float radius = Thought ? h * 0.5f : Mathf.Min(h * 0.5f, 28f * Unit);
            painter.fillColor = Paper;
            painter.strokeColor = Ink;
            painter.lineJoin = LineJoin.Round;
            painter.lineCap = LineCap.Round;

            // Cola: un triángulo desde dentro del globo hasta casi la boca. Se dibuja antes y después del cuerpo:
            // primero con su borde; luego, solo relleno, para borrar el borde del cuerpo donde se juntan.
            bool tail = false;
            Vector2 baseA = default, baseB = default, end = default;
            if (HasTail && !Thought)
            {
                Vector2 tip = TailTarget - layout.position;
                var root = new Vector2(Mathf.Clamp(tip.x, radius, w - radius), Mathf.Clamp(tip.y, h * 0.5f, h * 0.5f));
                if (tip.y < 0f || tip.y > h) root.y = Mathf.Clamp(tip.y, h * 0.35f, h * 0.65f);
                Vector2 toward = tip - root;
                if (toward.magnitude > Mathf.Max(w, h) * 0.5f + 8f * Unit || (tip.x < 0f || tip.x > w || tip.y < 0f || tip.y > h))
                {
                    tail = true;
                    Vector2 dir = toward.normalized;
                    var across = new Vector2(-dir.y, dir.x);
                    float half = Mathf.Min(h * 0.2f, 15f * Unit);
                    baseA = root + across * half;
                    baseB = root - across * half;
                    end = root + toward * 0.9f;
                    painter.lineWidth = line * 2f;
                    Triangle(painter, baseA, end, baseB);
                    painter.Fill();
                    painter.Stroke();
                }
            }

            painter.lineWidth = line;
            RoundedRect(painter, w, h, radius);
            painter.Fill();
            if (!Thought) painter.Stroke();
            else
            {
                // Pensamiento: borde de puntos.
                painter.fillColor = new Color(Ink.r, Ink.g, Ink.b, 0.75f);
                float perimeter = 2f * (w - 2f * radius) + 2f * (h - 2f * radius) + 2f * Mathf.PI * radius;
                int dots = Mathf.Max(8, Mathf.FloorToInt(perimeter / (9f * Unit)));
                for (int i = 0; i < dots; i++)
                {
                    painter.BeginPath();
                    painter.Arc(PointOnRoundedRect(w, h, radius, perimeter * i / dots), 2.2f * Unit, 0f, 360f);
                    painter.Fill();
                }
                painter.fillColor = Paper;
            }

            if (tail)
            {
                Triangle(painter, baseA, end, baseB);
                painter.Fill();
            }
        }

        static void Triangle(Painter2D painter, Vector2 a, Vector2 b, Vector2 c)
        {
            painter.BeginPath();
            painter.MoveTo(a);
            painter.LineTo(b);
            painter.LineTo(c);
            painter.ClosePath();
        }

        static void RoundedRect(Painter2D painter, float w, float h, float r)
        {
            painter.BeginPath();
            painter.MoveTo(new Vector2(r, 0f));
            painter.LineTo(new Vector2(w - r, 0f));
            painter.Arc(new Vector2(w - r, r), r, 270f, 360f);
            painter.LineTo(new Vector2(w, h - r));
            painter.Arc(new Vector2(w - r, h - r), r, 0f, 90f);
            painter.LineTo(new Vector2(r, h));
            painter.Arc(new Vector2(r, h - r), r, 90f, 180f);
            painter.LineTo(new Vector2(0f, r));
            painter.Arc(new Vector2(r, r), r, 180f, 270f);
            painter.ClosePath();
        }

        /// <summary>Punto del borde del rectángulo redondeado a una distancia <paramref name="s"/> recorrida desde la
        /// esquina de arriba a la izquierda, en el sentido de las agujas del reloj.</summary>
        static Vector2 PointOnRoundedRect(float w, float h, float r, float s)
        {
            float top = w - 2f * r, side = h - 2f * r, arc = 0.5f * Mathf.PI * r;
            float[] lengths = { top, arc, side, arc, top, arc, side, arc };
            for (int i = 0; i < lengths.Length; i++)
            {
                if (s > lengths[i] && i < lengths.Length - 1)
                {
                    s -= lengths[i];
                    continue;
                }
                float f = lengths[i] > 0f ? Mathf.Clamp01(s / lengths[i]) : 0f;
                switch (i)
                {
                    case 0: return new Vector2(r + f * top, 0f);
                    case 1: return Corner(new Vector2(w - r, r), r, 270f + 90f * f);
                    case 2: return new Vector2(w, r + f * side);
                    case 3: return Corner(new Vector2(w - r, h - r), r, 90f * f);
                    case 4: return new Vector2(w - r - f * top, h);
                    case 5: return Corner(new Vector2(r, h - r), r, 90f + 90f * f);
                    case 6: return new Vector2(0f, h - r - f * side);
                    default: return Corner(new Vector2(r, r), r, 180f + 90f * f);
                }
            }
            return Vector2.zero;
        }

        static Vector2 Corner(Vector2 center, float r, float degrees)
        {
            float a = degrees * Mathf.Deg2Rad;
            return center + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r;
        }
    }

    /// <summary>Motas de luz, ascuas o lluvia dibujadas dentro de una viñeta. Posiciones en fracción de la caja;
    /// solo se dibujan las que caen dentro de su forma. Tamaños en píxeles de pantalla multiplicados por
    /// <c>unit</c> (unidades de página por píxel con la viñeta encuadrada).</summary>
    public class ComicParticles : VisualElement
    {
        const int Count = 70;

        struct Particle
        {
            public Vector2 position;
            public Vector2 velocity;
            public float size;
            public float phase;
        }

        readonly Particle[] items = new Particle[Count];
        ComicParticleKind kind;
        Vector2[] clip;
        float unit = 1f;
        float clock;
        float fadeIn;

        public ComicParticles()
        {
            pickingMode = PickingMode.Ignore;
            generateVisualContent += Draw;
        }

        public void SetUnit(float value)
        {
            unit = value;
            MarkDirtyRepaint();
        }

        public void Configure(ComicParticleKind value, float pageUnitsPerPixel, Vector2[] polygon)
        {
            kind = value;
            unit = pageUnitsPerPixel;
            clip = polygon;
            fadeIn = 0f;
            var random = new System.Random(7);
            float Next() => (float)random.NextDouble();
            for (int i = 0; i < Count; i++)
            {
                var p = new Particle { position = new Vector2(Next(), Next()), phase = Next() * 6.28f };
                switch (value)
                {
                    case ComicParticleKind.Rain:
                        p.velocity = new Vector2(-0.1f, 1.3f + Next() * 0.6f);
                        p.size = 16f + Next() * 22f;
                        break;
                    case ComicParticleKind.Embers:
                        p.velocity = new Vector2((Next() - 0.5f) * 0.05f, -0.04f - Next() * 0.07f);
                        p.size = 1.6f + Next() * 2.6f;
                        break;
                    default:
                        p.velocity = new Vector2((Next() - 0.5f) * 0.02f, -0.008f - Next() * 0.018f);
                        p.size = 1.8f + Next() * 3.2f;
                        break;
                }
                items[i] = p;
            }
            MarkDirtyRepaint();
        }

        public void Tick(float dt)
        {
            if (kind == ComicParticleKind.None) return;
            clock += dt;
            fadeIn = Mathf.Min(1f, fadeIn + dt / 0.8f);
            for (int i = 0; i < Count; i++)
            {
                Vector2 p = items[i].position + items[i].velocity * dt;
                p.x = Mathf.Repeat(p.x, 1f);
                p.y = Mathf.Repeat(p.y, 1f);
                items[i].position = p;
            }
            MarkDirtyRepaint();
        }

        bool Inside(Vector2 point) => clip == null || ComicShape.Contains(clip, point);

        void Draw(MeshGenerationContext context)
        {
            if (kind == ComicParticleKind.None) return;
            Rect area = contentRect;
            if (area.width < 1f || area.height < 1f) return;
            Painter2D painter = context.painter2D;
            for (int i = 0; i < Count; i++)
            {
                Particle p = items[i];
                var at = new Vector2(p.position.x * area.width, p.position.y * area.height);
                float glow = (0.45f + 0.35f * Mathf.Sin(clock * 1.7f + p.phase)) * fadeIn;
                float size = p.size * unit;
                if (kind == ComicParticleKind.Rain)
                {
                    Vector2 end = at + new Vector2(-0.08f, 1f) * size;
                    if (!Inside(at) || !Inside(end)) continue;
                    painter.strokeColor = new Color(0.75f, 0.85f, 1f, 0.26f * fadeIn);
                    painter.lineWidth = 1.5f * unit;
                    painter.BeginPath();
                    painter.MoveTo(at);
                    painter.LineTo(end);
                    painter.Stroke();
                    continue;
                }
                if (!Inside(at)) continue;
                if (kind == ComicParticleKind.Embers)
                {
                    // Halo tenue y núcleo brillante.
                    painter.fillColor = new Color(1f, 0.45f, 0.15f, glow * 0.25f);
                    painter.BeginPath();
                    painter.Arc(at, size * 2.4f, 0f, 360f);
                    painter.Fill();
                    painter.fillColor = new Color(1f, 0.7f, 0.35f, glow);
                }
                else painter.fillColor = new Color(1f, 0.92f, 0.65f, glow * 0.7f);
                painter.BeginPath();
                painter.Arc(at, size, 0f, 360f);
                painter.Fill();
            }
        }
    }
}
