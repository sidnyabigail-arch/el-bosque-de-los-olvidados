using System;
using System.Collections.Generic;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// Autoguardados de una misión (§12.4–12.5; molino: al entrar y tras obtener el diagrama). Cada punto guarda una sola
    /// vez por partida: al alcanzarse su hito espera sus segundos (que acabe un golpe, una figura o un diálogo) y a que el
    /// control sea del jugador, y pide el guardado con su nombre. Cargar una partida anterior los rearma, porque lo
    /// ya guardado también forma parte del estado.
    /// </summary>
    public class MissionAutosave : MonoBehaviour
    {
        [Serializable]
        public struct SavePoint
        {
            [Tooltip("Marca o evento consumido que lo dispara.")]
            public string key;
            [Tooltip("Nombre del guardado.")]
            public string label;
            public float delay;
        }

        [SerializeField] SaveSystem saves;
        [SerializeField] CameraDirector director;
        [SerializeField] PlayerInputReader input;
        [SerializeField] CatMotor player;
        [SerializeField] SavePoint[] points = new SavePoint[0];

        readonly Dictionary<int, float> dueAt = new Dictionary<int, float>();

        static string DoneId(string key) => "autoguardado/" + key;

        void Start()
        {
            // Lo alcanzado antes de cargar (o en una partida anterior a estos puntos) no se vuelve a guardar en cadena.
            foreach (SavePoint point in points)
                if (GameState.Reached(point.key)) GameState.TryConsume(DoneId(point.key));
        }

        void Update()
        {
            for (int i = 0; i < points.Length; i++)
            {
                SavePoint point = points[i];
                if (!GameState.Reached(point.key) || GameState.IsConsumed(DoneId(point.key))) continue;
                if (!dueAt.TryGetValue(i, out float due))
                {
                    dueAt[i] = Time.time + point.delay;
                    continue;
                }
                if (Time.time < due || !input.IsGameplay || !director.IsCameraSafe || director.CombatActive || saves.SavePending
                    || player.IsBusy || player.IsLocked) continue;
                // Antes de escribir: la partida guardada ya lo lleva como hecho.
                GameState.TryConsume(DoneId(point.key));
                saves.RequestSave(point.label);
                // Uno por fotograma, para que los avisos no se pisen.
                return;
            }
        }
    }
}
