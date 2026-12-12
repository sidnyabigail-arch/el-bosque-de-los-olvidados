using System;
using ElBosque.Core;
using ElBosque.Dialogue;
using UnityEngine;
using UnityEngine.Events;

namespace ElBosque.Mission
{
    /// <summary>Qué hace un paso de un corto (<see cref="Cutscene"/>).</summary>
    public enum CutsceneStepKind
    {
        [InspectorName("Plano de cámara")] Shot,
        [InspectorName("Volver al juego (mezcla con la isométrica)")] ReturnToGame,
        [InspectorName("Mover por puntos")] Move,
        [InspectorName("Mirar a")] Turn,
        [InspectorName("Animación (clip)")] Animate,
        [InspectorName("Pieza: mostrar, ocultar, soltar, recoger")] Piece,
        [InspectorName("Escalar")] Scale,
        [InspectorName("Línea (subtítulo)")] Line,
        [InspectorName("Sonido")] Sound,
        [InspectorName("Hito")] Milestone,
        [InspectorName("Entregar objeto")] GiveItem,
        [InspectorName("Evento")] Event,
        [InspectorName("Esperar")] Wait,
        /// <summary>Una conversación del DialogueRunner dentro del corto: se avanza con A y el corto espera a que acabe.</summary>
        [InspectorName("Diálogo (se avanza con A)")] Dialogue,
        [InspectorName("Objetivo del cuaderno")] Objective,
    }

    /// <summary>Respecto a qué están dados el sitio y la mirada de un plano.</summary>
    public enum CutsceneFrame
    {
        /// <summary>Coordenadas del mundo.</summary>
        [InspectorName("Mundo")] World,
        /// <summary>Metros desde el objetivo, con los ejes del mundo: la cámara lo sigue sin girar con él.</summary>
        [InspectorName("Sigue al objetivo")] Follow,
        /// <summary>Metros desde el objetivo, con los ejes de hacia dónde mira al empezar el plano (x derecha, z delante).</summary>
        [InspectorName("Según mira el objetivo")] Facing,
        /// <summary>
        /// Dos personajes: x e y en metros (x a la derecha de la línea que los une, y sobre el suelo del primero) y z de 0
        /// (el objetivo) a 1 (el segundo). Vale estén donde estén.
        /// </summary>
        [InspectorName("Pareja (objetivo y segundo)")] Pair,
    }

    public enum CutscenePieceAction
    {
        [InspectorName("Mostrar")] Show,
        [InspectorName("Ocultar")] Hide,
        /// <summary>Una pieza del personaje se queda en el mundo donde está; un objeto suelto pasa a colgar del segundo.</summary>
        [InspectorName("Soltar")] Drop,
        /// <summary>Una pieza vuelve a su hueso; un objeto suelto pasa a colgar del segundo o, si no hay, desaparece.</summary>
        [InspectorName("Recoger")] PickUp,
    }

    /// <summary>
    /// Un paso de un corto: cuándo empieza, cuánto dura y qué hace. Es una sola clase con los campos de todas las clases
    /// de paso para que la lista se guarde y se retoque en el Inspector sin editor propio; CutsceneStepDrawer enseña solo
    /// los que usa cada una. Los segundos cuentan desde que empieza el corto.
    /// </summary>
    [Serializable]
    public class CutsceneStep
    {
        [Tooltip("Nota para quien lo retoque; no se usa en el juego.")]
        public string note;
        public CutsceneStepKind kind;
        [Tooltip("Segundo del corto en que empieza.")]
        [Min(0f)] public float start;
        [Tooltip("Cuánto dura. Plano: lo que tarda su movimiento. Mover: tope (0 = hasta el último punto). Línea: lo que se lee. "
            + "Animación: 0 = la deja puesta; más = la quita al pasar.")]
        [Min(0f)] public float seconds;
        [Tooltip("Personaje u objeto al que afecta. Plano: a quien sigue. Línea: quien habla (mueve la boca).")]
        public Transform target;
        [Tooltip("El otro. Plano en pareja: el segundo personaje. Mirar: a quién mira. Mover: de dónde sale (la pieza que llevaba en la mano). "
            + "Pieza: de quién cuelga después.")]
        public Transform target2;
        [Tooltip("No se hace si este hito ya se alcanzó (varios separados por «|»: cualquiera); vacío = siempre.")]
        public string skipIfReached;

        // ---------- Plano ----------
        public CutsceneFrame frame;
        [Tooltip("Sitio de la cámara.")]
        public Vector3 from;
        [Tooltip("Adónde mira.")]
        public Vector3 lookAt;
        [Tooltip("Campo visual vertical, en grados.")]
        public float fieldOfView = 40f;
        [Tooltip("Se desliza hasta otro sitio durante sus segundos.")]
        public bool moves;
        [Tooltip("Con movimiento reducido el plano se queda quieto: en su encuadre final, sin deslizarse, sin seguir al objetivo y sin mezcla.")]
        public bool stillWhenReduced;
        public Vector3 to;
        public Vector3 lookTo;
        public float fieldOfViewTo = 40f;
        [Tooltip("Segundos de mezcla desde el plano anterior; 0 = corte.")]
        [Min(0f)] public float blend;
        [Tooltip("Pareja: se pone en el lado desde el que se ve el juego (cambia el signo de x si hace falta) y, si algo lo tapa, en el otro.")]
        public bool nearSide;
        [Tooltip("Diálogo: empieza con los dos en plano y, desde la segunda línea, va a quien habla.")]
        public bool twoShotFirst;
        [Tooltip("Cómo acelera y frena: el deslizamiento del plano, la mezcla, el giro o el cambio de tamaño.")]
        public AnimationCurve curve = AnimationCurve.EaseInOut(0f, 0f, 1f, 1f);

        // ---------- Mover ----------
        [Tooltip("Puntos del mundo, con la altura del suelo. Sin «Desde donde esté», empieza en el primero.")]
        public Vector3[] points = new Vector3[0];
        [Tooltip("Sale de donde esté en ese momento en vez de aparecer en el primer punto.")]
        public bool fromCurrent;
        [Tooltip("Metros por segundo al empezar.")]
        public float speed = 1.4f;
        [Tooltip("Metros por segundo al acabar (frena o acelera de forma uniforme); negativo = la misma.")]
        public float endSpeed = -1f;
        [Tooltip("Altura del salto, en parábola, de punta a punta del recorrido; 0 = por el suelo. Con un solo punto, salta en el sitio.")]
        public float arc;
        [Tooltip("Mira hacia donde va.")]
        public bool faceMovement = true;
        [Tooltip("Grados por segundo al girar (Mover y Mirar sin segundos); 0 = al instante.")]
        public float turnSpeed = 720f;
        [Tooltip("Al acabar mira hacia este rumbo.")]
        public bool setYaw;
        public float yaw;
        [Tooltip("Lo que rueda al avanzar (un carrete, una rueda): gira según lo que recorre.")]
        public Transform roll;
        [Tooltip("Radio de lo que rueda, en metros, a tamaño 1.")]
        public float rollRadius;

        // ---------- Animación y piezas ----------
        [Tooltip("Clip del personaje. Con varios separados por «|» se usa el primero que tenga: «Oreja|Saludar». "
            + "En Mover, el que lleva mientras avanza (CorrerCarrete, Tropezar); vacío o sin él = lo que elija NpcAnimator por la velocidad.")]
        public string clip;
        public float fade = 0.15f;
        [Tooltip("Pieza del personaje por su nombre (Carrete, Cinta_Violeta…). Vacío = el objetivo entero. "
            + "En Mover, con cualquier nombre: lo que lleva en las manos se ve aunque el clip no lo sujete (KeepHeldVisible).")]
        public string part;
        public CutscenePieceAction pieceAction;
        [Tooltip("Tamaño final (1 = el suyo).")]
        public float scale = 1f;

        // ---------- Línea ----------
        [Tooltip("Nombre que se ve sobre el texto; vacío = sin nombre (todavía no se ha presentado).")]
        public string speaker;
        [TextArea(2, 4)] public string text;
        [Tooltip("Línea: en vez del texto, una línea de este diálogo (del primer nodo), así el guion está en un solo sitio. "
            + "Diálogo: la conversación entera, con «speaker» como quien habla por defecto y «target2» como su personaje.")]
        public DialogueAsset dialogue;
        public int dialogueLine;

        // ---------- Sonido ----------
        [Tooltip("Clave del sonido (SoundKeys). En Mover, el de los pasos.")]
        public string sound;
        [Range(0f, 1f)] public float volume = 1f;
        [Tooltip("Mover: segundos entre pasos.")]
        public float soundInterval;

        // ---------- Hito, objeto y evento ----------
        [Tooltip("Hito que se alcanza.")]
        public string flag;
        [Tooltip("Como evento consumido en vez de como marca.")]
        public bool consume;
        public ItemDefinition item;
        [Min(1)] public int amount = 1;
        public UnityEvent action = new UnityEvent();
    }
}
