using System;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Ajustes de cómo se pone en escena una conversación (DialogueStaging), en el objeto de su Talker o en el personaje.
    /// Sin este componente valen los de DialogueStaging.
    /// </summary>
    public class DialogueStage : MonoBehaviour
    {
        [Serializable]
        public struct Settings
        {
            [Tooltip("Si se pone en escena (encuadre cercano, bandas) o se queda en el plano del juego.")]
            public bool staged;
            [Tooltip("La primera línea, con los dos en plano; después, quien habla.")]
            public bool twoShotFirst;
            [Tooltip("Bandas negras arriba y abajo.")]
            public bool bars;
            [Tooltip("El personaje se gira hacia el gato al empezar.")]
            public bool turnToCat;
            [Tooltip("Segundos de la vuelta a la cámara del juego; el jugador ya tiene el control.")]
            [Min(0.2f)] public float returnSeconds;

            public static Settings Default => new Settings { staged = true, twoShotFirst = true, bars = true, turnToCat = true, returnSeconds = 0.8f };
        }

        [SerializeField] Settings settings = Settings.Default;

        public Settings Current => settings;
    }
}
