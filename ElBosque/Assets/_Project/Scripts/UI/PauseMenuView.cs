using System;
using System.Collections.Generic;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>
    /// Menú de pausa (§10.1, §12.5) con el aspecto de la pantalla de título: Reanudar, Guardar, Cargar, Opciones,
    /// Volver al título y Salir.
    /// <list type="bullet">
    /// <item>Se abre con Esc o Start solo en exploración y combate («Esc cuando no hay otra interacción que cerrar»).
    /// En un diálogo, una inspección, el cuaderno, un panel o una cinemática Esc sigue cerrando u omitiendo y Start no
    /// hace nada; cerrado eso, la siguiente pulsación abre la pausa. Si llega en una transición de cámara, se abre al
    /// acabarla.</item>
    /// <item>Mientras está abierto se paran el tiempo del mundo (<see cref="Time.timeScale"/>) y su sonido
    /// (<see cref="AudioListener.pause"/>) y la entrada queda en <see cref="InputContext.Pause"/>. Al cerrarlo todo
    /// vuelve como estaba, también si la escena se descarga con el menú abierto.</item>
    /// <item>Guardar sigue a <see cref="SaveSystem"/>: no en combate ni durante una escena; en un cambio corto de
    /// estado se guarda al llegar al siguiente estado seguro y se avisa (§12.5). Cargar, Volver al título y Salir
    /// piden confirmación.</item>
    /// </list>
    /// No lo pone el constructor de la escena: <see cref="PauseMenuInstaller"/> lo crea al cargar cada escena de juego,
    /// encima del HUD y con sus mismos PanelSettings.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    [DefaultExecutionOrder(200)]
    public class PauseMenuView : MonoBehaviour
    {
        public const string TitleScene = "Inicio";
        const string ManualSaveLabel = "Guardado manual";
        /// <summary>Lo que se espera a que acabe una transición de cámara (duran menos de medio segundo).</summary>
        const float TransitionWaitSeconds = 1f;

        // Colores de la pantalla de título (GameStartView) y de las teclas del HUD.
        static readonly Color Backdrop = new Color(0.035f, 0.05f, 0.07f, 0.86f);
        static readonly Color Cream = new Color(0.98f, 0.93f, 0.8f);
        static readonly Color Selected = new Color(0.98f, 0.8f, 0.42f);
        static readonly Color Idle = new Color(0.8f, 0.82f, 0.82f, 0.75f);
        static readonly Color Disabled = new Color(0.8f, 0.82f, 0.82f, 0.3f);
        static readonly Color Muted = new Color(0.66f, 0.62f, 0.56f);
        static readonly Color BarBack = new Color(0.23f, 0.165f, 0.063f);
        static readonly Color KeycapBack = new Color(0.953f, 0.918f, 0.843f);
        static readonly Color KeycapText = new Color(0.118f, 0.098f, 0.141f);

        enum Page { Main, Options, Confirm }

        /// <summary>Una línea del menú: un botón, un deslizador 0–1 o un sí/no.</summary>
        sealed class Row
        {
            public string text;
            public VisualElement element;
            public Label label;
            public Label value;
            public VisualElement fill;
            public Label note;
            /// <summary>Por qué está desactivada ahora; null o vacío = se puede elegir.</summary>
            public Func<string> blocked;
            public Action choose;
            public Action<int> step;
            public Func<string> valueText;
            public Func<float> amount;

            public string Reason => blocked?.Invoke();
            public bool Enabled => string.IsNullOrEmpty(Reason);
        }

        PlayerInputReader input;
        SaveSystem saves;
        CameraDirector director;
        Font titleFont;
        Font textFont;
        Font noteFont;
        Font keyFont;

        VisualElement root;
        Label heading;
        Label question;
        Label consequence;
        VisualElement list;
        Label status;
        VisualElement footer;
        Label confirmKey;
        Label cancelKey;
        Label cancelHint;
        readonly List<Row> rows = new List<Row>();
        readonly PanelNavigation navigation = new PanelNavigation();
        Page page;
        int selected;
        int returnRow;
        float waitUntil;
        bool navigationArmed;
        bool leaving;
        bool holdsWorld;
        float heldTimeScale = 1f;
        bool heldAudioPause;

        public bool IsOpen { get; private set; }

        /// <summary>Lo llama <see cref="PauseMenuInstaller"/> con el objeto aún inactivo.</summary>
        public void Bind(PlayerInputReader reader, SaveSystem saveSystem, CameraDirector cameraDirector, PauseMenuAssets assets)
        {
            input = reader;
            saves = saveSystem;
            director = cameraDirector;
            if (assets == null) return;
            titleFont = assets.titleFont;
            textFont = assets.textFont;
            noteFont = assets.noteFont;
            keyFont = assets.keyFont;
        }

        void OnEnable()
        {
            VisualElement document = GetComponent<UIDocument>().rootVisualElement;
            if (document == null)
            {
                Debug.LogWarning("[El Bosque] El menú de pausa no tiene panel donde dibujarse");
                enabled = false;
                return;
            }
            // El documento ocupa toda la pantalla: que solo el menú abierto reciba el puntero, no su raíz vacía.
            document.pickingMode = PickingMode.Ignore;
            root = new VisualElement { name = "pause" };
            root.style.position = Position.Absolute;
            root.style.left = 0f;
            root.style.right = 0f;
            root.style.top = 0f;
            root.style.bottom = 0f;
            root.style.backgroundColor = Backdrop;
            root.style.alignItems = Align.Center;
            root.style.justifyContent = Justify.Center;
            root.style.display = DisplayStyle.None;
            document.Add(root);

            heading = Text("Pausa", titleFont, 72f, Cream);
            heading.style.letterSpacing = 4f;
            heading.style.marginBottom = 56f;
            heading.style.textShadow = new TextShadow { offset = new Vector2(0f, 3f), blurRadius = 12f, color = new Color(0f, 0f, 0f, 0.9f) };
            if (titleFont == null) heading.style.unityFontStyleAndWeight = FontStyle.Bold;
            root.Add(heading);

            question = Text("", textFont, 38f, Cream);
            question.style.marginBottom = 6f;
            root.Add(question);
            consequence = Text("", noteFont, 30f, Muted);
            consequence.style.marginBottom = 44f;
            root.Add(consequence);

            list = new VisualElement();
            list.style.alignItems = Align.Center;
            root.Add(list);

            status = Text("", noteFont, 30f, Selected);
            status.style.marginTop = 24f;
            status.style.minHeight = 40f;
            root.Add(status);

            footer = new VisualElement();
            footer.style.flexDirection = FlexDirection.Row;
            footer.style.alignItems = Align.Center;
            footer.style.marginTop = 30f;
            confirmKey = Keycap();
            footer.Add(confirmKey);
            footer.Add(Hint("Elegir"));
            cancelKey = Keycap();
            footer.Add(cancelKey);
            cancelHint = Hint("Volver");
            footer.Add(cancelHint);
            root.Add(footer);

            if (input != null) input.DeviceChanged += OnDeviceChanged;
        }

        void OnDisable()
        {
            // La escena se descarga (cargar, volver al título, salir) o el objeto se apaga: nada se queda parado.
            ReleaseWorld();
            if (IsOpen && input != null) input.Resume();
            IsOpen = false;
            if (input != null) input.DeviceChanged -= OnDeviceChanged;
            root?.RemoveFromHierarchy();
        }

        void Update()
        {
            if (input == null || leaving) return;
            if (!IsOpen)
            {
                WatchForOpen();
                return;
            }
            if (!input.IsPaused)
            {
                // Solo este menú cierra la pausa; si otra cosa la quitara, el mundo no se queda parado.
                Close();
                return;
            }

            // Esc llega a la vez como Cancelar y como Pausa: cuenta como Cancelar (atrás). Start cierra desde cualquier página.
            // Los sonidos de interfaz llevan ignoreListenerPause: se oyen con el mundo callado (AudioService).
            if (input.PauseCancelPressedThisFrame)
            {
                GameAudio.Play(SoundKeys.UiCancel);
                Back();
            }
            else if (input.PausePressedThisFrame)
            {
                GameAudio.Play(SoundKeys.UiCancel);
                Close();
            }
            else
            {
                Vector2 raw = input.PauseNavigate;
                // La dirección que ya se mantenía al abrir (el gato andaba) no mueve la selección hasta soltarla.
                if (!navigationArmed) navigationArmed = raw.sqrMagnitude < 0.25f;
                Vector2Int step = navigationArmed ? navigation.Step(raw) : Vector2Int.zero;
                if (step.y != 0)
                {
                    // Aquí y no en Move: Move también salta solo las filas desactivadas al abrir una página.
                    Move(step.y);
                    GameAudio.Play(SoundKeys.UiMove);
                }
                else if (step.x != 0) Adjust(step.x);
                if (input.PauseConfirmPressedThisFrame) Choose();
            }
        }

        void WatchForOpen()
        {
            if (input.PausePressedThisFrame)
            {
                if (input.IsGameplay)
                {
                    Open();
                    return;
                }
                waitUntil = Time.unscaledTime + TransitionWaitSeconds;
            }
            if (waitUntil <= 0f) return;
            if (input.IsGameplay) Open();
            else if (input.Context != InputContext.Transition || Time.unscaledTime > waitUntil) waitUntil = 0f;
        }

        // ---------- abrir y cerrar ----------

        void Open()
        {
            waitUntil = 0f;
            IsOpen = true;
            navigationArmed = false;
            HoldWorld();
            input.Pause();
            status.text = "";
            list.style.display = DisplayStyle.Flex;
            footer.style.display = DisplayStyle.Flex;
            ShowMain(0);
            root.style.display = DisplayStyle.Flex;
        }

        void Close()
        {
            if (!IsOpen) return;
            if (page == Page.Options) GameSettings.Save();
            IsOpen = false;
            root.style.display = DisplayStyle.None;
            ClearRows();
            ReleaseWorld();
            input.Resume();
        }

        void Back()
        {
            switch (page)
            {
                case Page.Main:
                    Close();
                    break;
                case Page.Options:
                    CloseOptions();
                    break;
                default:
                    ShowMain(returnRow);
                    break;
            }
        }

        void HoldWorld()
        {
            if (holdsWorld) return;
            holdsWorld = true;
            heldTimeScale = Time.timeScale;
            heldAudioPause = AudioListener.pause;
            Time.timeScale = 0f;
            AudioListener.pause = true;
        }

        void ReleaseWorld()
        {
            if (!holdsWorld) return;
            holdsWorld = false;
            Time.timeScale = heldTimeScale > 0f ? heldTimeScale : 1f;
            AudioListener.pause = heldAudioPause;
        }

        /// <summary>Se va de la escena: el mundo vuelve a correr y el menú ya no atiende (la escena se descarga).</summary>
        void Leave(string message)
        {
            leaving = true;
            list.style.display = DisplayStyle.None;
            footer.style.display = DisplayStyle.None;
            question.text = "";
            consequence.text = "";
            status.text = message;
            ReleaseWorld();
        }

        // ---------- páginas ----------

        void ShowMain(int select)
        {
            page = Page.Main;
            heading.text = "Pausa";
            SetQuestion("", "");
            ClearRows();
            AddButton("Reanudar", Close);
            AddButton("Guardar", Save, SaveBlocked);
            AddButton("Cargar", () => Ask("¿Cargar la última partida guardada?", "Perderás lo que hayas hecho desde entonces.", "Cargar", LoadGame), LoadBlocked);
            AddButton("Opciones", ShowOptions);
#if BOSQUE_PRUEBAS_PLAZA
            if (ElBosque.DevTools.PlazaTestRoutes.AwayFromPlaza)
                AddButton("Volver a la plaza de pruebas", () =>
                    Ask("¿Terminar la visita de prueba?", "Volverás al puesto de Valdara donde empezaste esta visita.",
                        "Volver a la plaza", () => { Close(); ElBosque.DevTools.PlazaTestRoutes.ReturnToPlaza(); }));
#endif
            AddButton("Volver al título", () => Ask("¿Volver a la pantalla de título?", "Perderás lo que no hayas guardado.", "Volver al título", ToTitle), TitleBlocked);
            AddButton("Salir", () => Ask("¿Salir del juego?", "Perderás lo que no hayas guardado.", "Salir", Quit));
            SelectNearest(select);
        }

        void ShowOptions()
        {
            returnRow = selected;
            page = Page.Options;
            heading.text = "Opciones";
            status.text = "";
            SetQuestion("", "");
            ClearRows();
            AddOptionRows();
            AddButton("Volver", CloseOptions);
            SelectNearest(0);
        }

        /// <summary>
        /// Filas del panel de opciones. Cada control nuevo es una línea: <c>AddSlider(etiqueta, leer, escribir)</c> para un
        /// valor 0–1 (se muestra en %), <c>AddToggle(etiqueta, leer, escribir)</c> para sí/no o
        /// <c>AddChoice(etiqueta, nombres, leer, escribir)</c> para elegir entre unos pocos niveles. Quien escribe guarda su
        /// valor; al salir del panel se llama a <see cref="GameSettings.Save"/>. Los volúmenes de efectos y de ambiente
        /// del servicio de sonido (ElBosque.Audio) van aquí, debajo del general. Las tres gráficas cambian estáticos que
        /// los efectos leen en cada fotograma: con la pausa abierta ya se ven detrás del velo.
        /// </summary>
        void AddOptionRows()
        {
            AddSlider("Volumen general", () => GameSettings.MasterVolume, v => GameSettings.MasterVolume = v);
            AddSlider("Efectos", () => GameAudio.EffectsVolume, v => GameAudio.EffectsVolume = v);
            AddSlider("Ambiente", () => GameAudio.AmbienceVolume, v => GameAudio.AmbienceVolume = v);
            AddToggle("Pantalla completa", () => GameSettings.Fullscreen, v => GameSettings.Fullscreen = v);
            AddToggle("Movimiento reducido", () => GameSettings.ReducedMotion, v => GameSettings.ReducedMotion = v);
            AddSlider("Sacudidas de cámara", () => GameSettings.CameraShake, v => GameSettings.CameraShake = v);
            AddToggle("Alternar resonancia sostenida con un toque", () => GameSettings.ToggleResonance, GameSettings.SetToggleResonance);
            AddToggle("Mostrar objetivo", () => GameSettings.ShowObjective, GameSettings.SetShowObjective);
            AddChoice("Calidad gráfica", GraphicsLevelNames, () => (int)GameSettings.GraphicsQuality,
                v => GameSettings.GraphicsQuality = (GameSettings.GraphicsLevel)v);
            AddToggle("Desenfoque", () => GameSettings.FocusBlurEnabled, v => GameSettings.FocusBlurEnabled = v);
            AddToggle("Luz volumétrica", () => GameSettings.VolumetricLightEnabled, v => GameSettings.VolumetricLightEnabled = v);
        }

        /// <summary>Nombres de <see cref="GameSettings.GraphicsLevel"/>, en su orden.</summary>
        static readonly string[] GraphicsLevelNames = { "Baja", "Media", "Alta" };

        void CloseOptions()
        {
            GameSettings.Save();
            ShowMain(returnRow);
        }

        /// <summary>Confirmación de lo que pierde progreso. Empieza en «Cancelar»: nada se pierde por inercia.</summary>
        void Ask(string text, string loss, string yes, Action action)
        {
            returnRow = selected;
            page = Page.Confirm;
            status.text = "";
            SetQuestion(text, loss);
            ClearRows();
            AddButton(yes, action);
            AddButton("Cancelar", () => ShowMain(returnRow));
            SelectNearest(1);
        }

        void SetQuestion(string text, string loss)
        {
            question.text = text;
            consequence.text = loss;
            question.style.display = string.IsNullOrEmpty(text) ? DisplayStyle.None : DisplayStyle.Flex;
            consequence.style.display = string.IsNullOrEmpty(loss) ? DisplayStyle.None : DisplayStyle.Flex;
        }

        // ---------- acciones ----------

        string SaveBlocked()
        {
            if (saves == null) return "Esta región todavía no guarda partidas.";
            if (input.ResumeContext == InputContext.Combat || (director != null && director.CombatActive))
                return "No se puede guardar en combate. Si caes, vuelves al punto de control.";
            if (Cinematics.Playing || (director != null && director.CinematicActive)) return "No se puede guardar mientras dura una escena.";
            return null;
        }

        string LoadBlocked()
        {
            if (saves == null) return "Esta región todavía no guarda partidas.";
            return saves.HasSave ? null : "Todavía no hay ninguna partida guardada.";
        }

        static string TitleBlocked() =>
            Application.CanStreamedLevelBeLoaded(TitleScene) ? null : "La pantalla de título no está en esta compilación.";

        void Save()
        {
            // En un estado seguro se escribe ya; si el gato está a mitad de una acción, al acabarla (§12.5).
            saves.RequestSave(ManualSaveLabel);
            status.text = saves.SavePending ? "Se guardará al terminar la acción en curso." : "Partida guardada.";
        }

        void LoadGame()
        {
            bool loading;
            try
            {
                loading = saves.Load();
            }
            catch (Exception exception)
            {
                Debug.LogException(exception);
                loading = false;
            }
            if (loading)
            {
                Leave("Cargando…");
                return;
            }
            ShowMain(returnRow);
            status.text = "No se pudo cargar la partida.";
        }

        void ToTitle()
        {
            Leave("");
            PauseMenuInstaller.ClearSessionAtTitle();
            SceneManager.LoadScene(TitleScene);
        }

        void Quit()
        {
            Leave("");
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }

        // ---------- filas ----------

        void ClearRows()
        {
            rows.Clear();
            list.Clear();
        }

        void AddButton(string text, Action choose, Func<string> blocked = null)
        {
            var row = new Row { text = text, choose = choose, blocked = blocked };
            row.element = new VisualElement();
            row.element.style.alignItems = Align.Center;
            row.element.style.marginBottom = 16f;
            row.label = Text(text, textFont, 40f, Idle);
            row.label.style.paddingLeft = 36f;
            row.label.style.paddingRight = 36f;
            row.element.Add(row.label);
            row.note = Text("", noteFont, 25f, Muted);
            row.note.style.display = DisplayStyle.None;
            row.element.Add(row.note);
            AddRow(row);
        }

        void AddSlider(string text, Func<float> get, Action<float> set, float step = 0.05f)
        {
            var row = new Row { text = text, amount = get };
            row.valueText = () => $"{Mathf.RoundToInt(get() * 100f)} %";
            row.step = direction => set(Mathf.Clamp01(Mathf.Round(get() / step + direction) * step));
            row.element = OptionLine();
            row.label = Text(text, textFont, 36f, Idle);
            row.label.style.flexGrow = 1f;
            row.element.Add(row.label);

            var bar = new VisualElement();
            bar.style.width = 300f;
            bar.style.height = 14f;
            bar.style.marginRight = 22f;
            bar.style.backgroundColor = BarBack;
            Round(bar, 7f);
            row.fill = new VisualElement { pickingMode = PickingMode.Ignore };
            row.fill.style.height = Length.Percent(100f);
            Round(row.fill, 7f);
            bar.Add(row.fill);
            row.element.Add(bar);

            row.value = Text("", textFont, 36f, Idle);
            row.value.style.width = 110f;
            row.value.style.unityTextAlign = TextAnchor.MiddleRight;
            row.element.Add(row.value);

            int index = rows.Count;
            void SetFrom(float x)
            {
                set(Mathf.Clamp01(Mathf.Round(x / Mathf.Max(1f, bar.resolvedStyle.width) * 100f) / 100f));
                Refresh();
            }
            // Ratón: pulsar o arrastrar sobre la barra.
            bar.RegisterCallback<PointerDownEvent>(evt =>
            {
                if (evt.button != 0 || leaving) return;
                Select(index);
                bar.CapturePointer(evt.pointerId);
                SetFrom(evt.localPosition.x);
                evt.StopPropagation();
            });
            bar.RegisterCallback<PointerMoveEvent>(evt =>
            {
                if (bar.HasPointerCapture(evt.pointerId)) SetFrom(evt.localPosition.x);
            });
            bar.RegisterCallback<PointerUpEvent>(evt =>
            {
                if (bar.HasPointerCapture(evt.pointerId)) bar.ReleasePointer(evt.pointerId);
            });
            AddRow(row);
        }

        void AddToggle(string text, Func<bool> get, Action<bool> set)
        {
            var row = new Row { text = text };
            row.valueText = () => get() ? "Sí" : "No";
            row.step = _ => set(!get());
            row.choose = () => set(!get());
            row.element = OptionLine();
            row.label = Text(text, textFont, 36f, Idle);
            row.label.style.flexGrow = 1f;
            row.element.Add(row.label);
            row.value = Text("", textFont, 36f, Idle);
            row.value.style.width = 110f;
            row.value.style.unityTextAlign = TextAnchor.MiddleRight;
            row.element.Add(row.value);
            AddRow(row);
        }

        /// <summary>
        /// Un nivel entre <paramref name="names"/> (índices 0…n-1, de menos a más). Izquierda y derecha bajan y suben sin
        /// dar la vuelta; Elegir (o pulsar con el ratón) pasa al siguiente y del último vuelve al primero.
        /// </summary>
        void AddChoice(string text, string[] names, Func<int> get, Action<int> set)
        {
            var row = new Row { text = text };
            int Current() => Mathf.Clamp(get(), 0, names.Length - 1);
            row.valueText = () => names[Current()];
            row.step = direction =>
            {
                int next = Mathf.Clamp(Current() + direction, 0, names.Length - 1);
                if (next != Current()) set(next);
            };
            row.choose = () => set((Current() + 1) % names.Length);
            row.element = OptionLine();
            row.label = Text(text, textFont, 36f, Idle);
            row.label.style.flexGrow = 1f;
            row.element.Add(row.label);
            row.value = Text("", textFont, 36f, Idle);
            row.value.style.width = 110f;
            row.value.style.unityTextAlign = TextAnchor.MiddleRight;
            row.element.Add(row.value);
            AddRow(row);
        }

        static VisualElement OptionLine()
        {
            var line = new VisualElement();
            line.style.flexDirection = FlexDirection.Row;
            line.style.alignItems = Align.Center;
            line.style.width = 820f;
            line.style.marginBottom = 16f;
            return line;
        }

        void AddRow(Row row)
        {
            int index = rows.Count;
            rows.Add(row);
            list.Add(row.element);
            row.element.RegisterCallback<PointerEnterEvent>(_ =>
            {
                if (!leaving && row.Enabled) Select(index);
            });
            row.element.RegisterCallback<PointerDownEvent>(evt =>
            {
                if (evt.button != 0 || leaving || !row.Enabled) return;
                Select(index);
                Choose();
            });
        }

        void Select(int index)
        {
            selected = index;
            Refresh();
        }

        /// <summary>La fila pedida o, si está desactivada, la siguiente que se pueda elegir.</summary>
        void SelectNearest(int index)
        {
            selected = Mathf.Clamp(index, 0, rows.Count - 1);
            if (!rows[selected].Enabled) Move(1);
            else Refresh();
        }

        void Move(int direction)
        {
            for (int n = 1; n <= rows.Count; n++)
            {
                int candidate = ((selected + direction * n) % rows.Count + rows.Count) % rows.Count;
                if (!rows[candidate].Enabled) continue;
                Select(candidate);
                return;
            }
        }

        void Adjust(int direction)
        {
            if (selected >= rows.Count || rows[selected].step == null) return;
            rows[selected].step(direction);
            GameAudio.Play(SoundKeys.UiMove);
            Refresh();
        }

        void Choose()
        {
            if (selected >= rows.Count) return;
            Row row = rows[selected];
            if (!row.Enabled || row.choose == null) return;
            GameAudio.Play(SoundKeys.UiConfirm);
            row.choose();
            if (IsOpen && !leaving) Refresh();
        }

        void Refresh()
        {
            for (int i = 0; i < rows.Count; i++)
            {
                Row row = rows[i];
                string reason = row.Reason;
                bool enabled = string.IsNullOrEmpty(reason);
                bool on = enabled && i == selected;
                Color color = !enabled ? Disabled : on ? Selected : Idle;
                row.label.style.color = color;
                // Como en la pantalla de título: «›  Opción  ‹» la elegida; en las de dos columnas, solo la marca de delante.
                row.label.text = !on ? row.text : row.value == null ? $"›  {row.text}  ‹" : $"›  {row.text}";
                if (row.value != null)
                {
                    row.value.text = row.valueText();
                    row.value.style.color = color;
                }
                if (row.fill != null)
                {
                    row.fill.style.width = Length.Percent(Mathf.Clamp01(row.amount()) * 100f);
                    row.fill.style.backgroundColor = on ? Selected : Idle;
                }
                if (row.note != null)
                {
                    row.note.text = reason ?? "";
                    row.note.style.display = enabled ? DisplayStyle.None : DisplayStyle.Flex;
                }
            }
            confirmKey.text = input.ConfirmGlyph;
            cancelKey.text = input.CancelGlyph;
            cancelHint.text = page == Page.Main ? "Reanudar" : "Volver";
        }

        void OnDeviceChanged(InputDeviceKind kind)
        {
            if (IsOpen && !leaving) Refresh();
        }

        // ---------- estilo ----------

        static Label Text(string text, Font font, float size, Color color)
        {
            var label = new Label(text) { pickingMode = PickingMode.Ignore };
            label.style.fontSize = size;
            label.style.color = color;
            if (font != null) label.style.unityFontDefinition = FontDefinition.FromFont(font);
            return label;
        }

        Label Keycap()
        {
            Label key = Text("", keyFont, 26f, KeycapText);
            key.style.minWidth = 40f;
            key.style.paddingLeft = 10f;
            key.style.paddingRight = 10f;
            key.style.paddingTop = 2f;
            key.style.paddingBottom = 2f;
            key.style.unityTextAlign = TextAnchor.MiddleCenter;
            key.style.backgroundColor = KeycapBack;
            Round(key, 7f);
            return key;
        }

        Label Hint(string text)
        {
            Label hint = Text(text, keyFont, 26f, Idle);
            hint.style.marginLeft = 10f;
            hint.style.marginRight = 30f;
            return hint;
        }

        static void Round(VisualElement element, float radius)
        {
            element.style.borderTopLeftRadius = radius;
            element.style.borderTopRightRadius = radius;
            element.style.borderBottomLeftRadius = radius;
            element.style.borderBottomRightRadius = radius;
        }
    }

    /// <summary>
    /// Pone el menú de pausa en cada escena de juego al cargarla, sin tocar sus constructores: si la escena tiene el
    /// lector de entrada del gato (PlayerInputReader junto a CatMotor) y no es la pantalla de título, crea un
    /// UIDocument con los PanelSettings del HUD (mismo panel, misma escala y tema) y un orden de dibujo mayor, de modo
    /// que el menú queda por encima del HUD y de lo que otros añadan a él (el vuelo de bienvenida).
    /// </summary>
    public static class PauseMenuInstaller
    {
        /// <summary>Cuánto por encima del HUD se dibuja el menú dentro del mismo panel.</summary>
        const float AboveHud = 100f;

        static bool clearAtTitle;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Register()
        {
            clearAtTitle = false;
            // Sin recarga de dominio (Enter Play Mode Options) la suscripción anterior sigue viva: primero se quita.
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneLoaded += OnSceneLoaded;
        }

        // Seguro barato por si la primera escena no llegara por sceneLoaded: instalar dos veces no hace nada.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void InstallInLoadedScenes()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++) Install(SceneManager.GetSceneAt(i));
        }

        /// <summary>«Volver al título»: al llegar a la pantalla de título la partida en memoria se vacía.</summary>
        public static void ClearSessionAtTitle() => clearAtTitle = true;

        static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (clearAtTitle && scene.name == PauseMenuView.TitleScene)
            {
                clearAtTitle = false;
                ClearSession();
            }
            Install(scene);
        }

        /// <summary>
        /// Deja la memoria como al arrancar el juego. Sin esto, «Nueva partida» tras volver al título empezaría con las
        /// marcas, objetos y pruebas de la partida anterior; «Continuar» no lo necesita (cargar ya sustituye todo).
        /// </summary>
        static void ClearSession()
        {
            GameState.Import(Array.Empty<string>(), Array.Empty<string>(), Array.Empty<string>(), Array.Empty<float>());
            Inventory.Import(Array.Empty<string>(), Array.Empty<int>());
            Notebook.Import(Array.Empty<string>(), Array.Empty<string>(), "", Array.Empty<string>(), Array.Empty<string>(), _ => null);
        }

        /// <summary>Instala el menú en una escena de juego cargada. Devuelve el que ya hubiera, o null si no es de juego.</summary>
        public static PauseMenuView Install(Scene scene)
        {
            if (!scene.IsValid() || !scene.isLoaded || scene.name == PauseMenuView.TitleScene) return null;
            PlayerInputReader input = null;
            foreach (PlayerInputReader reader in UnityEngine.Object.FindObjectsByType<PlayerInputReader>())
            {
                if (reader.gameObject.scene != scene || reader.GetComponent<CatMotor>() == null) continue;
                input = reader;
                break;
            }
            if (input == null || InScene<GameStartView>(scene) != null) return null;
            PauseMenuView existing = InScene<PauseMenuView>(scene);
            if (existing != null) return existing;

            PauseMenuAssets assets = PauseMenuAssets.Load();
            HudView hud = InScene<HudView>(scene);
            UIDocument hudDocument = hud != null ? hud.GetComponent<UIDocument>() : null;
            PanelSettings panel = hudDocument != null ? hudDocument.panelSettings : null;
            if (panel == null && assets != null) panel = assets.fallbackPanel;
            if (panel == null)
            {
                Debug.LogWarning($"[El Bosque] {scene.name}: sin HUD ni PanelSettings de reserva, no hay menú de pausa");
                return null;
            }
            if (assets == null) Debug.LogWarning($"[El Bosque] Falta Resources/{PauseMenuAssets.ResourcePath}: el menú de pausa usará la letra del tema");

            var menu = new GameObject("Menú de pausa");
            menu.SetActive(false);
            SceneManager.MoveGameObjectToScene(menu, scene);
            var document = menu.AddComponent<UIDocument>();
            document.panelSettings = panel;
            document.sortingOrder = (hudDocument != null ? hudDocument.sortingOrder : 0f) + AboveHud;
            var view = menu.AddComponent<PauseMenuView>();
            view.Bind(input, InScene<SaveSystem>(scene), InScene<CameraDirector>(scene), assets);
            menu.SetActive(true);
            return view;
        }

        static T InScene<T>(Scene scene) where T : Component
        {
            foreach (T candidate in UnityEngine.Object.FindObjectsByType<T>())
            {
                if (candidate.gameObject.scene == scene) return candidate;
            }
            return null;
        }
    }
}
