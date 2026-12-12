using System;
using ElBosque.Core;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>
    /// M-PIP (opcional): restaurar el puesto de flores de Pip en Valdara tras el rescate del Subbosque.
    /// Todo el estado vive en <see cref="GameState"/> (marcas y un valor), así que se guarda con la partida sin más.
    /// El paso actual se deduce de las marcas, no se almacena: una partida antigua que ya tiene el rescate y ninguna marca
    /// nueva queda en <see cref="Paso.Ofrecer"/>. No bloquea la campaña ni toca el objetivo del cuaderno de ValdaraGuide:
    /// avisa con <see cref="Messages"/> y anota el progreso como lugar del cuaderno.
    /// </summary>
    public static class PuestoDePip
    {
        public const string Ofrecido = "pip_puesto.ofrecido", Reparado = "pip_puesto.reparado", Cerrado = "pip_puesto.historia_cerrada";
        /// <summary>Valor de GameState: 0 sin elegir, 1 = Lugares[0], 2 = Lugares[1].</summary>
        public const string Lugar = "pip_puesto.lugar";
        const string NotaNombre = "El puesto de flores de Pip";

        public enum Paso { NoDisponible, Ofrecer, Reparar, Elegir, Cerrar, Terminado }

        /// <summary>Se dispara tras cada cambio de paso; el montaje rehace el arte.</summary>
        public static event Action Cambio;

        public static Paso Actual
        {
            get
            {
                if (!GameState.Reached(ElBosque.Regions.Archive.ArchiveExpedition.Rescued)) return Paso.NoDisponible;
                if (GameState.Reached(Cerrado)) return Paso.Terminado;
                if (LugarElegido != 0) return Paso.Cerrar;
                if (GameState.Reached(Reparado)) return Paso.Elegir;
                if (GameState.Reached(Ofrecido)) return Paso.Reparar;
                return Paso.Ofrecer;
            }
        }

        /// <summary>0 si aún no se eligió; 1 o 2 si ya (cualquier otro valor guardado cuenta como no elegido).</summary>
        public static int LugarElegido
        {
            get
            {
                int value = Mathf.RoundToInt(GameState.GetValue(Lugar, 0f));
                return value == 1 || value == 2 ? value : 0;
            }
        }

        /// <summary>Pregunta breve para el cuaderno o un aviso; null si no hay misión que mostrar.</summary>
        public static string Objetivo => Actual switch
        {
            Paso.Ofrecer => "¿Qué le preocupa a Pip del puesto de flores?",
            Paso.Reparar => "¿Puedes enderezar el puesto viejo de Pip?",
            Paso.Elegir => "¿Dónde conviene montar el puesto de Pip?",
            Paso.Cerrar => "¿Qué quiere contarte Pip ahora que tiene su puesto?",
            _ => null,
        };

        public static void Aceptar()
        {
            if (Actual != Paso.Ofrecer) return;
            GameState.SetFlag(Ofrecido);
            Messages.Show("Pip quiere volver a montar su puesto de flores. El viejo sigue volcado en el patio de su casa.");
            Anotar();
            Cambio?.Invoke();
        }

        public static void Reparar()
        {
            if (Actual != Paso.Reparar) return;
            GameState.SetFlag(Reparado);
            Messages.Show("Has enderezado el puesto de flores. Falta decidir dónde montarlo.");
            Anotar();
            Cambio?.Invoke();
        }

        /// <summary>lugar = 1 (Lugares[0]) o 2 (Lugares[1]). No se puede cambiar una vez elegido.</summary>
        public static void Elegir(int lugar)
        {
            if (Actual != Paso.Elegir || (lugar != 1 && lugar != 2)) return;
            GameState.SetValue(Lugar, lugar);
            Messages.Show("El puesto de Pip queda montado. Habla con Pip cuando quieras.");
            Anotar();
            Cambio?.Invoke();
        }

        public static void CerrarHistoria()
        {
            if (Actual != Paso.Cerrar) return;
            GameState.SetFlag(Cerrado);
            Anotar();
            Cambio?.Invoke();
        }

        static void Anotar()
        {
            string nota = Actual switch
            {
                Paso.Reparar => "Pip quiere volver a montar su puesto de flores. El puesto viejo está volcado en el patio de su casa.",
                Paso.Elegir => "El puesto viejo ya está recto. Pip marcó dos sitios para montarlo, uno junto al pozo y otro junto al mercado.",
                Paso.Cerrar => "El puesto de Pip está montado donde lo elegiste. Pip tiene algo que decirte.",
                Paso.Terminado => "El puesto de flores de Pip vuelve a abrir en Valdara.",
                _ => null,
            };
            if (nota != null)
            {
                Notebook.NotePlace(NotaNombre, nota);
                UnityEngine.Object.FindAnyObjectByType<SaveSystem>()?.RequestSave(NotaNombre,string.Empty);
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetOnEnterPlayMode() => Cambio = null;
    }
}
