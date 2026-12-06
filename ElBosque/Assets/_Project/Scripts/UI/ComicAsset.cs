using System;
using UnityEngine;

namespace ElBosque.UI
{
    /// <summary>Lo que se mueve por encima de la ilustración de una viñeta, recortado a ella.</summary>
    public enum ComicParticleKind { None, Motes, Embers, Rain }

    /// <summary>Cómo aparece una viñeta cuando la cámara llega a ella.</summary>
    public enum ComicEntrance
    {
        Fade,
        /// <summary>Entra desde la izquierda.</summary>
        SlideLeft,
        /// <summary>Entra desde la derecha.</summary>
        SlideRight,
        /// <summary>Sube desde abajo.</summary>
        SlideUp,
        /// <summary>Cae de golpe, algo más grande, con un destello.</summary>
        Slam,
    }

    /// <summary>Lo que hace la imagen mientras se mira la viñeta.</summary>
    public enum ComicMotion
    {
        None,
        /// <summary>Empuje lento hacia dentro de la imagen.</summary>
        PushIn,
        /// <summary>Desplazamiento lateral lento.</summary>
        Drift,
        /// <summary>Sacudida breve al entrar.</summary>
        Shake,
    }

    /// <summary>Qué es un texto: caja del narrador, carta, globo de diálogo o globo de pensamiento.</summary>
    public enum ComicCaptionKind { Narrator, Letter, Speech, Thought }

    /// <summary>Época de una página: decide el color de las cajas del narrador.</summary>
    public enum ComicTime { Past, Present }

    /// <summary>
    /// Historieta animada: páginas con viñetas de distintos tamaños y formas (rectángulos, polígonos inclinados,
    /// a sangre, giradas y superpuestas por capas, con personajes recortados que pisan los marcos) que
    /// <see cref="ComicView"/> recorre con una cámara, de viñeta en viñeta. Las medidas van en unidades de página
    /// (origen arriba a la izquierda). Los textos los pone el juego encima: las ilustraciones no llevan letras.
    /// </summary>
    [CreateAssetMenu(menuName = "El Bosque/Cómic")]
    public class ComicAsset : ScriptableObject
    {
        [Serializable]
        public class Caption
        {
            [TextArea] public string text;
            [Tooltip("Esquina superior izquierda de la caja, en fracción de la viñeta (0–1). La caja se recoloca si se saldría.")]
            public Vector2 anchor = new Vector2(0.05f, 0.05f);
            [Tooltip("Narrador (caja), carta (papel claro e itálica), globo de diálogo (con cola) o de pensamiento (borde punteado, sin cola).")]
            public ComicCaptionKind kind;
            [Tooltip("Globos de diálogo: punto de la viñeta (0–1, origen arriba a la izquierda) al que apunta la cola: la boca de quien habla.")]
            public Vector2 tail;
            public bool hasTail;

            public bool IsBalloon => kind == ComicCaptionKind.Speech || kind == ComicCaptionKind.Thought;
        }

        [Serializable]
        public class Panel
        {
            public string id;
            [Tooltip("Caja de la viñeta en la página: x, y, ancho y alto en unidades de página, origen arriba a la izquierda. La imagen la cubre; los textos se anclan a ella.")]
            public Rect rect;
            [Tooltip("Polígono convexo en unidades de página (vacío = el rectángulo). La imagen se dibuja recortada a él.")]
            public Vector2[] shape = Array.Empty<Vector2>();
            [Tooltip("Orden de dibujo dentro de la página: 0 = fondo; las mayores, encima (a igual capa, el orden de la lista). El orden de lectura es el de la lista.")]
            public int layer = 1;
            [Tooltip("Grosor del marco en unidades de página, centrado en el borde de la forma (0 = sin marco).")]
            [Min(0f)] public float frameWidth = 4f;
            public Color frameColor = new Color(0.914f, 0.886f, 0.816f); // #e9e2d0
            [Tooltip("Grados: gira la viñeta entera (marco, imagen y textos) sobre el centro de su caja.")]
            public float rotation;
            [Tooltip("Sombra suave debajo, para separarla de lo que tenga detrás.")]
            public bool shadow;
            [Tooltip("A sangre: llega al borde de la página. Si el guion no da marco, va sin él.")]
            public bool bleed;
            [Tooltip("No es una viñeta: es un personaje recortado (PNG con alfa) que se dibuja entero dentro de la caja, centrado, sin marco ni forma. Con «with», aparece con esa viñeta y la cámara no se detiene en él; sin «with», es una parada más (la cámara encuadra su caja y sus textos se anclan a ella).")]
            public bool cutout;
            [Tooltip("Id de la viñeta que muestra este dibujo mudo como detalle de la página. Vacío = parada de lectura.")]
            public string with;

            /// <summary>Dibujo mudo que acompaña a otra viñeta sin detener la lectura.</summary>
            public bool ComparteEncuadre(bool lecturaPorEncuadres) => Rides || (lecturaPorEncuadres && !string.IsNullOrEmpty(with));
            public bool Rides => !string.IsNullOrEmpty(with) && (captions == null || captions.Length == 0);
            [Tooltip("Lo que encuadra la cámara al llegar a esta viñeta, en unidades de página. Ancho 0 = su caja con margen.")]
            public Rect camera;
            [Tooltip("Ilustración. Si falta, la viñeta sale como recuadro provisional con su id y su nota.")]
            public Texture2D image;
            [Tooltip("Qué se ve: encargo de la ilustración y texto de la viñeta provisional.")]
            [TextArea] public string note;
            [Tooltip("Punto de la imagen (0–1, origen arriba a la izquierda) que queda centrado en la viñeta.")]
            public Vector2 focus = new Vector2(0.5f, 0.5f);
            [Tooltip("Aumento sobre el recorte que cubre la viñeta.")]
            [Min(1f)] public float zoom = 1f;
            public ComicEntrance entrance;
            public ComicMotion motion;
            public ComicParticleKind particles;
            [Tooltip("Efecto que suena al aparecer la viñeta. Vacío = ninguno.")]
            public AudioClip sound;
            public Caption[] captions = Array.Empty<Caption>();
        }

        [Serializable]
        public class Page
        {
            public string title;
            public ComicTime time;
            [Tooltip("Color del papel de la página.")]
            public Color background = new Color(0.068f, 0.066f, 0.088f);
            [Tooltip("Sonido ambiente en bucle mientras se lee la página.")]
            public AudioClip ambience;
            public Panel[] panels = Array.Empty<Panel>();
        }

        [Tooltip("La cámara presenta juntos los dibujos asociados y sus textos. Si las cartelas se pisan en la pantalla, se leen individualmente.")]
        public bool lecturaPorEncuadres;
        [Tooltip("Tamaño de cada página en unidades.")]
        public Vector2 pageSize = new Vector2(1000f, 1500f);
        public Page[] pages = Array.Empty<Page>();
        [Tooltip("Rótulo final sobre negro. Vacío = sin rótulo.")]
        public string closingTitle;
        [Tooltip("Sonido corto al viajar de una viñeta a otra.")]
        public AudioClip travelSound;
        [Tooltip("Sonido al pasar de página.")]
        public AudioClip pageSound;

        /// <summary>Paradas de la cámara (sin contar los recortes que acompañan a otra viñeta).</summary>
        public int PanelCount
        {
            get
            {
                int count = 0;
                foreach (Page page in pages)
                {
                    foreach (Panel panel in page.panels)
                    {
                        if (!panel.ComparteEncuadre(lecturaPorEncuadres)) count++;
                    }
                }
                return count;
            }
        }
    }
}
