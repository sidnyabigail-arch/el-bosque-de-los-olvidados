using System;
using System.Collections.Generic;
using ElBosque.Core;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Objetivos del recorrido S00–S09 (§9.3): al alcanzar un hito nuevo, el cuaderno pasa a su
    /// objetivo. También cuenta el tiempo jugado (se guarda con la partida) y anota en la consola el
    /// minuto de cada hito, para registrar la duración real antes de afirmar que cumple (P07).
    /// </summary>
    public class RouteProgress : MonoBehaviour
    {
        const string ClockKey = "recorrido/tiempo";

        [Serializable]
        public struct Step
        {
            [Tooltip("Marca o evento consumido que cierra el paso.")]
            public string key;
            [Tooltip("Nombre corto para el registro de tiempos.")]
            public string label;
            [Tooltip("Objetivo siguiente; vacío si ya lo pone el sistema que dispara el hito.")]
            [TextArea(2, 4)] public string objective;
        }

        [SerializeField] List<Step> steps = new List<Step>();

        readonly HashSet<string> reached = new HashSet<string>();

        public static float PlaySeconds => GameState.GetValue(ClockKey, 0f);

        public static string Format(float seconds) => $"{(int)(seconds / 60f):00}:{(int)(seconds % 60f):00}";

        void Start()
        {
            // Lo ya alcanzado (al cargar) no vuelve a cambiar el objetivo guardado.
            foreach (Step step in steps)
                if (GameState.Reached(step.key)) reached.Add(step.key);
        }

        void Update()
        {
            // Con el juego en pausa (timeScale 0, menú de pausa) el reloj no avanza: pausar detiene la partida (§12.5).
            if (Time.timeScale > 0f) GameState.SetValue(ClockKey, PlaySeconds + Time.unscaledDeltaTime);
            foreach (Step step in steps)
            {
                if (reached.Contains(step.key) || !GameState.Reached(step.key)) continue;
                reached.Add(step.key);
                if (!string.IsNullOrEmpty(step.objective)) Notebook.SetObjective(step.objective);
                Debug.Log($"[El Bosque] {Format(PlaySeconds)} · {step.label}");
            }
        }
    }
}
