using ElBosque.Interaction;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.Regions.Archive
{
    /// <summary>
    /// Presentación del plano local del mercado del Subbosque (C11.01): una ficha a pantalla completa sobre el HUD
    /// con el dibujo de <see cref="SubbosquePlanoDibujo"/> y su leyenda. Bloquea al gato y pasa a contexto Menú mientras
    /// está abierta; se cierra con Cancelar, Confirmar, la tecla del cuaderno o un clic en el botón.
    /// Es un objeto temporal: <see cref="Abrir"/> lo crea y el cierre lo destruye.
    /// </summary>
    // Antes que el cuaderno (200): si la tecla del cuaderno llega con el plano abierto, el plano la consume al cerrarse
    // (SetContext la deja «esperando a soltar») y el cuaderno no se abre encima.
    [DefaultExecutionOrder(150)]
    public sealed class SubbosquePlanoVista : MonoBehaviour
    {
        const string PanelName = "subbosque-plano";

        static readonly Color Miel = new Color(242f / 255f, 184f / 255f, 75f / 255f);
        static readonly Color Crema = new Color(0.98f, 0.93f, 0.8f);
        static readonly Color Nota = new Color(0.82f, 0.78f, 0.7f);
        static readonly Color Fondo = new Color(0.035f, 0.05f, 0.07f, 0.86f);
        static readonly Color Tarjeta = new Color(22f / 255f, 18f / 255f, 28f / 255f, 0.92f);

        static SubbosquePlanoVista actual;

        PlayerInputReader input;
        CatMotor cat;
        VisualElement panel;
        Button closeButton;
        int openedFrame;

        /// <summary>Hay un plano abierto. Falsa en cuanto se destruye el objeto, aunque nadie llame a cerrar.</summary>
        public static bool Abierta => actual != null && actual.panel != null;

        // Sin recarga de dominio, la estática sobreviviría a la salida del modo de juego.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reiniciar() => actual = null;

        /// <summary>Abre el plano. Falso si no hay HUD, el contexto no es exploración, falta el gato o ya está abierto.</summary>
        public static bool Abrir(Interactor interactor, string ubicacion = SubbosquePlano.Pozo)
        {
            if (Abierta || interactor == null) return false;
            var hud = FindAnyObjectByType<HudView>();
            if (hud == null || hud.Root == null) return false;
            var reader = interactor.GetComponent<PlayerInputReader>();
            var motor = interactor.GetComponent<CatMotor>();
            if (reader == null || motor == null || reader.Context != InputContext.Exploration) return false;

            var host = new GameObject("SubbosquePlanoVista");
            var view = host.AddComponent<SubbosquePlanoVista>();
            if (!view.Montar(hud, reader, motor, ubicacion))
            {
                Destroy(host);
                return false;
            }
            return true;
        }

        /// <summary>Cierra el plano abierto con la misma limpieza que Cancelar; no hace nada si no hay ninguno.</summary>
        public static void Cerrar()
        {
            if (actual != null) actual.CerrarInstancia();
        }

        bool Montar(HudView hud, PlayerInputReader reader, CatMotor motor, string ubicacion)
        {
            input = reader;
            cat = motor;
            openedFrame = Time.frameCount;
            actual = this;
            cat.Lock(this);
            input.SetContext(InputContext.Menu);

            var assets = PauseMenuAssets.Load();
            Font titleFont = assets != null ? assets.titleFont : null;
            Font textFont = assets != null ? assets.textFont : null;
            Font noteFont = assets != null ? assets.noteFont : null;

            panel = new VisualElement { name = PanelName };
            panel.style.position = Position.Absolute;
            panel.style.left = panel.style.right = panel.style.top = panel.style.bottom = 0;
            panel.style.backgroundColor = Fondo;
            panel.style.alignItems = Align.Center;
            panel.style.justifyContent = Justify.Center;
            // Todo el puntero queda en el plano: ningún clic llega al HUD de debajo.
            panel.pickingMode = PickingMode.Position;
            hud.Root.Add(panel);

            var card = new VisualElement { name = "subbosque-plano-tarjeta" };
            card.style.width = Length.Percent(92);
            card.style.height = Length.Percent(90);
            card.style.maxWidth = 1500;
            card.style.flexDirection = FlexDirection.Column;
            card.style.paddingLeft = card.style.paddingRight = 36;
            card.style.paddingTop = 22;
            card.style.paddingBottom = 20;
            card.style.backgroundColor = Tarjeta;
            var borde = new Color(Miel.r, Miel.g, Miel.b, 0.45f);
            card.style.borderTopWidth = card.style.borderBottomWidth = card.style.borderLeftWidth = card.style.borderRightWidth = 2;
            card.style.borderTopColor = card.style.borderBottomColor = card.style.borderLeftColor = card.style.borderRightColor = borde;
            card.style.borderTopLeftRadius = card.style.borderTopRightRadius = 10;
            card.style.borderBottomLeftRadius = card.style.borderBottomRightRadius = 10;
            panel.Add(card);

            var title = Texto("Plano del mercado", titleFont, 46, Miel);
            title.name = "subbosque-plano-titulo";
            title.style.flexShrink = 0;
            if (titleFont == null) title.style.unityFontStyleAndWeight = FontStyle.Bold;
            card.Add(title);

            var note = Texto("Lo que ya has recorrido bajo las raíces.", noteFont, 28, Nota);
            note.style.flexShrink = 0;
            note.style.marginTop = 2;
            card.Add(note);

            var dibujo = new SubbosquePlanoDibujo(ubicacion) { name = "subbosque-plano-dibujo" };
            dibujo.style.flexGrow = 1;
            dibujo.style.flexShrink = 1;
            dibujo.style.flexBasis = 0;
            dibujo.style.minHeight = 120;
            dibujo.style.alignSelf = Align.Stretch;
            dibujo.style.marginTop = 10;
            dibujo.style.marginBottom = 10;
            card.Add(dibujo);
            dibujo.Refrescar();

            var legend = SubbosquePlanoDibujo.Leyenda(ubicacion);
            if (legend != null)
            {
                legend.style.flexShrink = 0;
                // A 1024×576 la leyenda no cabe en una fila: que pase a la siguiente en vez de salirse de la tarjeta.
                if (legend.childCount >= 9) legend.style.minHeight = 96;
                card.Add(legend);
            }

            closeButton = new Button(CerrarInstancia) { name = "subbosque-plano-cerrar", focusable = false };
            closeButton.style.flexShrink = 0;
            closeButton.style.alignSelf = Align.Center;
            closeButton.style.marginTop = 12;
            closeButton.style.marginLeft = closeButton.style.marginRight = 0;
            closeButton.style.minHeight = 46;
            closeButton.style.paddingLeft = closeButton.style.paddingRight = 28;
            closeButton.style.fontSize = 30;
            closeButton.style.color = Crema;
            closeButton.style.unityTextAlign = TextAnchor.MiddleCenter;
            closeButton.style.backgroundColor = new Color(Miel.r, Miel.g, Miel.b, 0.14f);
            closeButton.style.borderTopWidth = closeButton.style.borderBottomWidth = closeButton.style.borderLeftWidth = closeButton.style.borderRightWidth = 2;
            closeButton.style.borderTopColor = closeButton.style.borderBottomColor = closeButton.style.borderLeftColor = closeButton.style.borderRightColor = borde;
            closeButton.style.borderTopLeftRadius = closeButton.style.borderTopRightRadius = 8;
            closeButton.style.borderBottomLeftRadius = closeButton.style.borderBottomRightRadius = 8;
            if (textFont != null) closeButton.style.unityFontDefinition = FontDefinition.FromFont(textFont);
            closeButton.RegisterCallback<PointerEnterEvent>(_ => closeButton.style.backgroundColor = new Color(Miel.r, Miel.g, Miel.b, 0.30f));
            closeButton.RegisterCallback<PointerLeaveEvent>(_ => closeButton.style.backgroundColor = new Color(Miel.r, Miel.g, Miel.b, 0.14f));
            card.Add(closeButton);

            ActualizarGlifo(input.LastDevice);
            input.DeviceChanged += ActualizarGlifo;
            return true;
        }

        static Label Texto(string text, Font font, float size, Color color)
        {
            var label = new Label(text) { pickingMode = PickingMode.Ignore };
            label.style.fontSize = size;
            label.style.color = color;
            label.style.whiteSpace = WhiteSpace.Normal;
            if (font != null) label.style.unityFontDefinition = FontDefinition.FromFont(font);
            return label;
        }

        void ActualizarGlifo(InputDeviceKind device)
        {
            if (closeButton != null && input != null) closeButton.text = input.CancelGlyph + "  Cerrar";
        }

        void Update()
        {
            if (panel == null || Time.frameCount == openedFrame) return;
            // Si el HUD se reconstruyó (recarga de escena) el panel quedó huérfano: no dejar al gato bloqueado.
            if (panel.panel == null || input == null || cat == null) { CerrarInstancia(); return; }
            if (input.CancelPressedThisFrame || input.ConfirmPressedThisFrame || input.NotebookPressedThisFrame) CerrarInstancia();
        }

        void CerrarInstancia()
        {
            if (panel == null) return;
            if (input != null) input.DeviceChanged -= ActualizarGlifo;
            panel.RemoveFromHierarchy();
            panel = null;
            closeButton = null;
            if (cat != null) cat.Unlock(this);
            // Solo si sigue en Menú: si otro sistema ya cambió el contexto, no se lo pisamos.
            if (input != null && input.Context == InputContext.Menu) input.SetContext(InputContext.Exploration);
            if (actual == this) actual = null;
            if (this != null) Destroy(gameObject);
        }

        void OnDisable() => CerrarInstancia();

        void OnDestroy()
        {
            CerrarInstancia();
            if (actual == this) actual = null;
        }
    }
}
