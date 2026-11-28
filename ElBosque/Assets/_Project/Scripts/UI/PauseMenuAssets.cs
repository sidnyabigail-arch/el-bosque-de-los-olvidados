using UnityEngine;
using UnityEngine.UIElements;

namespace ElBosque.UI
{
    /// <summary>
    /// Lo que el menú de pausa no puede recibir de un constructor de escena, porque se instala solo al cargarla:
    /// las fuentes de la pantalla de título y unos PanelSettings de reserva para una escena sin HUD. Vive en
    /// <c>UI/Resources/MenuPausa.asset</c>. Si faltara, el menú usa la letra del tema.
    /// </summary>
    public class PauseMenuAssets : ScriptableObject
    {
        public const string ResourcePath = "MenuPausa";

        [Tooltip("Rótulo del menú (Cinzel Decorative Bold, como el título del juego).")]
        public Font titleFont;
        [Tooltip("Opciones y preguntas (Alegreya Medium).")]
        public Font textFont;
        [Tooltip("Motivos de lo desactivado y avisos (Alegreya Italic).")]
        public Font noteFont;
        [Tooltip("Teclas y ayudas cortas (Alegreya SC Medium).")]
        public Font keyFont;
        [Tooltip("Solo si la escena no tiene HUD del que tomar los suyos.")]
        public PanelSettings fallbackPanel;

        static PauseMenuAssets cached;

        public static PauseMenuAssets Load()
        {
            if (cached == null) cached = Resources.Load<PauseMenuAssets>(ResourcePath);
            return cached;
        }
    }
}
