using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>Ayudas de la primera caminata, visibles desde que se devuelve el control al jugador.</summary>
    internal sealed class SenderoCoach
    {
        readonly VisualElement panel;
        readonly Label title, body, key;
        readonly PlayerInputReader input;
        readonly NotebookView notebook;
        readonly Transform player;
        Vector2 previous;
        float walked;
        float furthestZ = float.NegativeInfinity;

        public SenderoCoach(VisualElement hud, Transform player, PlayerInputReader input, NotebookView notebook)
        {
            panel = hud.Q("senderoCoach");
            title = panel.Q<Label>("senderoTitle");
            body = panel.Q<Label>("senderoBody");
            key = panel.Q<Label>("senderoKey");
            var assets = PauseMenuAssets.Load();
            if (assets != null && assets.textFont != null)
            {
                var font = FontDefinition.FromFont(assets.textFont);
                title.style.unityFontDefinition = font;
                body.style.unityFontDefinition = font;
                key.style.unityFontDefinition = font;
            }
            this.player = player;
            this.input = input;
            this.notebook = notebook;
            previous = new Vector2(player.position.x, player.position.z);
        }

        public bool Tick(bool canExplore, bool canLook)
        {
            Vector2 position = new Vector2(player.position.x, player.position.z);
            float moved = Vector2.Distance(previous, position);
            previous = position;
            bool visible = canExplore && position.y < -46f && !GameState.HasFlag("mora_entrada")
                && !GameState.Reached("valdara.puente_arroyo");
            panel.EnableInClassList("hidden", !visible);
            if (notebook) notebook.OpenToTravelSketch = false;
            if (!visible) return false;

            if (input.Move.sqrMagnitude > .04f && moved < 1f) walked += moved;
            furthestZ = Mathf.Max(furthestZ, position.y);
            bool pad = input.LastDevice == InputDeviceKind.Gamepad;
            if (furthestZ < -137f && walked < 1.25f)
                Show("Da tus primeros pasos", pad ? "Palanca izquierda" : "W A S D",
                    pad ? "Inclina la palanca para caminar. Sigue las piedras claras." : "Mantén W para avanzar. Con A y D vas a los lados, con S retrocedes.");
            else if (canLook && furthestZ < -135f)
                Show("Mira a tu alrededor", pad ? "Palanca derecha" : "Ratón",
                    pad ? "Mueve la palanca derecha para girar la cámara." : "Mueve el ratón para girar la cámara. Busca el camino de piedras claras.");
            else if (furthestZ < -123f)
                Show("Prueba a correr", pad ? "Palanca izquierda · L3" : input.RunGlyph,
                    pad ? "Aprieta la palanca izquierda hacia dentro y mantenla apretada mientras avanzas."
                        : "Mantén Mayús mientras caminas para ir más rápido.");
            else if (furthestZ < -99f && notebook && notebook.HasTravelSketch && !notebook.HasSeenTravelSketch)
            {
                notebook.OpenToTravelSketch = true;
                Show("Abre el croquis del bosque", pad ? "Botón Vista" : input.NotebookGlyph,
                    "Abre el cuaderno para ver los lugares del bosque. Pulsa el mismo botón para volver al camino.");
            }
            else
                Show("Encuentra a Mora", "", "Sigue el camino de piedras claras hasta el puente. Mora te espera allí.");
            return true;
        }

        void Show(string heading, string control, string instruction)
        {
            title.text = heading;
            key.text = control;
            key.EnableInClassList("hidden", string.IsNullOrEmpty(control));
            body.text = instruction;
        }
    }
}
