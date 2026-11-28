using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Registro de lo que pasa en el combate del gato, fotograma a fotograma, para medirlo contra la tabla de
    /// <see cref="CatMoves"/>: pulsaciones, inicio de cada golpe, primer fotograma activo, contacto, paradas, fin de la
    /// recuperación, esquivas (distancia, invulnerabilidad), daño y derrota. Cada línea lleva el fotograma, el tiempo de juego,
    /// el real y el timeScale. Guarda las últimas <see cref="Capacity"/> líneas; no escribe en disco ni en la consola.
    /// </summary>
    public static class CombatLog
    {
        public const int Capacity = 600;
        static readonly Queue<string> lines = new Queue<string>();
        static readonly StringBuilder builder = new StringBuilder();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetShared() => lines.Clear();

        public static int Count => lines.Count;

        public static void Add(string message)
        {
            if (!Application.isPlaying) return;
            if (lines.Count >= Capacity) lines.Dequeue();
            lines.Enqueue($"f{Time.frameCount} t{Time.time:0.0000} r{Time.unscaledTime:0.0000} x{Time.timeScale:0.00} | {message}");
        }

        /// <summary>Todas las líneas guardadas, separadas por saltos de línea; con <paramref name="clear"/>, las vacía.</summary>
        public static string Dump(bool clear = true)
        {
            builder.Clear();
            foreach (string line in lines) builder.AppendLine(line);
            if (clear) lines.Clear();
            return builder.ToString();
        }
    }
}
