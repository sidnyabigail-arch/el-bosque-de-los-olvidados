using System;
using System.Collections.Generic;
using ElBosque.Core;
using ElBosque.Interaction;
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

        bool valdara;
        ElBosque.Cameras.CameraDirector director;

        [SerializeField] RailPushable cajaDelMolino;
        [SerializeField] Transform estriboDelPasillo;
        [SerializeField] BoxCollider cuerpoDeLaCaja;
        static RouteProgress recorridoDelMolino;

        internal static RailPushable CajaDelMolino => recorridoDelMolino ? recorridoDelMolino.cajaDelMolino : null;

        internal static Transform EstriboAlTope =>
            recorridoDelMolino && recorridoDelMolino.cajaDelMolino && recorridoDelMolino.estriboDelPasillo
            && recorridoDelMolino.cajaDelMolino.AtEnd ? recorridoDelMolino.estriboDelPasillo : null;

        internal static bool SobreCajaDelMolino(Vector3 pies)
        {
            var cuerpo = recorridoDelMolino ? recorridoDelMolino.cuerpoDeLaCaja : null;
            if (!cuerpo || Mathf.Abs(pies.y - cuerpo.bounds.max.y) > .12f) return false;
            Vector3 local = cuerpo.transform.InverseTransformPoint(pies) - cuerpo.center;
            Vector3 mitad = cuerpo.size * .5f;
            return Mathf.Abs(local.x) <= mitad.x && Mathf.Abs(local.z) <= mitad.z;
        }

        void OnEnable()
        {
            if (cajaDelMolino && estriboDelPasillo) recorridoDelMolino = this;
        }

        void OnDisable()
        {
            if (recorridoDelMolino == this) recorridoDelMolino = null;
        }

        void Start()
        {
            valdara = gameObject.scene.name == "Valdara";
            if (valdara)
            {
                director = FindAnyObjectByType<ElBosque.Cameras.CameraDirector>();
                // Guardados hechos después del disparador antiguo y antes del cambio de camino en el corto.
                if (GameState.HasFlag("sendero_fuera_de_vista")) GameState.SetFlag("sendero_camino_perdido");
            }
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
            // El cuaderno sigue la tabla que falta y conserva la indicación correcta al cargar un guardado antiguo.
            if (valdara && GameState.HasFlag("mora_entrada") && !GameState.Reached("valdara.puente_arroyo"))
                Notebook.SetObjective(ValdaraGuide.Current(director && director.CombatActive).Text);
            // También actualiza una partida anterior con el texto antiguo o con fichas leídas en otro orden.
            if (valdara && GameState.HasFlag("prueba_cinta_preservada") && NightSequence.Current < NightSequence.Step.Fight)
                Notebook.SetObjective(ValdaraGuide.Current().ForNotebook);
            // Las partidas de la antigua vista previa también pueden llevar su placa al archivo.
            if (valdara && !GameState.HasFlag("lira_espera") && GameState.HasFlag("fin_vista_previa")
                && GameState.Reached("valdara.molino.copia_placa"))
                GameState.SetFlag("lira_espera");
            if (!valdara) return;
            // El cuaderno guarda el paso exacto que el aviso del HUD solo enseña tras un rato sin avanzar (ValdaraGuide.Step).
            var guia = ValdaraGuide.Current(inLibrary: director && director.Zone && director.Zone.ZoneId == "valdara.biblioteca.archivo",
                position: director && director.Subject ? director.Subject.position : (Vector3?)null);
            if (!string.IsNullOrEmpty(guia.Step) || GameState.HasFlag("amanecer") && !GameState.HasFlag("brumo_mapa")
                || GameState.HasFlag("molino_restaurado") || GameState.HasFlag("refugio_entregado")
                || ValdaraGuide.PendientePalanca)
                Notebook.SetObjective(guia.ForNotebook);
        }
    }
}
