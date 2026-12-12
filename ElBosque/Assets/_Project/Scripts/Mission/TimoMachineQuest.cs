using ElBosque.Core;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.Mission
{
    public static class TimoMachineQuest
    {
        public enum Step { Start, BrokenPart, ShiftedDoor, Order, Study, Repair, Isolate, Pulse, Finish }

        const string Prefix = "timo.maquina.";
        const string OldSimulation = Prefix + "simulacion_antigua";
        const string Maintenance = Prefix + "mantenimiento";
        static bool Restored => GameState.Reached(HeartJourney.Restored);
        public static bool Rewarded => GameState.HasFlag(Maintenance);
        // Antes de iniciar se puede presentar el aparato que encontrará el jugador.
        public static bool Postgame => Done(Step.Start) ? GameState.HasFlag(OldSimulation) : Restored;

        static string Flag(Step step) => step switch
        {
            Step.Start => Prefix + "transmision",
            Step.BrokenPart => Prefix + "pasador",
            Step.ShiftedDoor => Prefix + "puerta",
            Step.Order => Prefix + "orden",
            Step.Study => Prefix + "cotejada",
            Step.Repair => Prefix + "eje_reparado",
            Step.Isolate => Prefix + "aislada",
            Step.Pulse => Prefix + "prueba_superada",
            Step.Finish => Maintenance,
            _ => null
        };

        public static bool Done(Step step) => GameState.HasFlag(Flag(step));

        public static bool Can(Step step)
        {
            if (Done(step)) return false;
            return step switch
            {
                Step.Start => Restored || GameState.Reached("firma_nara_cotejada"),
                Step.BrokenPart or Step.ShiftedDoor or Step.Order => Done(Step.Start),
                Step.Study => Done(Step.BrokenPart) && Done(Step.ShiftedDoor) && Done(Step.Order),
                Step.Repair or Step.Isolate => Done(Step.Study),
                Step.Pulse => Done(Step.Repair) && Done(Step.Isolate),
                Step.Finish => Done(Step.Pulse),
                _ => false
            };
        }

        public static string Prompt(Step step) => step switch
        {
            Step.Start => Postgame ? "Escuchar la bobina desconectada" : "Escuchar la transmisión",
            Step.BrokenPart => "Examinar el pasador del eje",
            Step.ShiftedDoor => "Comprobar la puerta",
            Step.Order => "Leer el registro de la bobina",
            Step.Study => "Comparar los tres detalles con Timo",
            Step.Repair => "Cambiar el pasador del eje",
            Step.Isolate => Postgame ? "Aislar el simulador" : "Desconectar la raíz",
            Step.Pulse => Postgame ? "Probar el vehículo" : "Comprobar la pulsación",
            Step.Finish => "Hablar con Timo del próximo viaje",
            _ => ""
        };

        public static bool TryAct(Step step)
        {
            if (!Can(step)) return false;
            if (step == Step.Start) GameState.SetFlag(OldSimulation, Restored);
            GameState.SetFlag(Flag(step));
            var (title, words) = Account(step);
            Notebook.NotePlace(title, words);
            Object.FindAnyObjectByType<SaveSystem>()?.RequestSave(title, string.Empty);
            Messages.Show(words);
            return true;
        }

        static (string title, string words) Account(Step step)
        {
            switch (step)
            {
                case Step.Start:
                    return ("La máquina del mañana", Postgame
                        ? "La bobina está desconectada. Al darle cuerda, se oye un golpe y la puerta salta del marco. Timo detiene el carrete. «Esa prueba es vieja. Vamos a ver qué falló»."
                        : "En el aparato cruje un eje y la puerta sale despedida. En el taller sigue en su sitio. Timo para la cinta. «Antes de tocar nada, comprobemos qué se ve y qué se oye».");
                case Step.BrokenPart:
                    return ("El pasador del eje", Postgame
                        ? "En la grabación se parte el pasador. El del vehículo nuevo tiene una grieta en la misma muesca."
                        : "La cinta muestra el pasador partido. Bajo la grasa del eje del taller se distingue dónde empieza la grieta.");
                case Step.ShiftedDoor:
                    return ("La puerta del taller", "La hoja de la grabación se desplaza hacia el banco. Aquí roza el marco por ese mismo lado. El eje empujaría la puerta si cediera el pasador.");
                case Step.Order:
                    return ("El registro de la bobina", Postgame
                        ? "En la bobina se lee «Corrección pendiente». Es la etiqueta de la simulación archivada. El cable de entrada sigue suelto."
                        : "«Corrección pendiente». La orden está anotada en la bobina, pero el indicador de ejecución sigue apagado.");
                case Step.Study:
                    return ("El cotejo de Timo", Postgame
                        ? "Timo gira el eje del vehículo. «Le puse el mismo pasador que al prototipo. Cambiémoslo y separemos el simulador del banco antes de probar las ruedas»."
                        : Restored
                            ? "Timo coteja la cinta con el eje. «El archivo estaba preparando aquel accidente. El pacto detuvo las órdenes, pero la grieta sigue ahí. Cambiemos el pasador y soltemos la raíz»."
                            : "Timo rebobina. «El archivo está preparando esa versión del taller. No ha visto el futuro. Cambiemos el pasador y soltemos la raíz que traería la orden».");
                case Step.Repair:
                    return ("El pasador nuevo", Postgame
                        ? "El pasador nuevo atraviesa el eje del vehículo hasta el tope. La rueda ya gira sin empujar la puerta."
                        : "El pasador nuevo encaja en el eje del taller. Timo gira la manivela y la puerta conserva su sitio.");
                case Step.Isolate:
                    return ("El banco aislado", Postgame
                        ? "Desenchufas el simulador del banco de pruebas. Ahora el eje del vehículo solo responde a su manivela."
                        : "Sueltas la raíz del borne del taller. Queda un hueco entre sus dos extremos. El eje puede girar por su cuenta.");
                case Step.Pulse:
                    return ("La prueba del taller", Postgame
                        ? "El vehículo avanza una vuelta en el banco. El pasador aguanta y la puerta abre sin rozar. La bobina sigue desconectada."
                        : Restored
                            ? "Timo reproduce la pulsación guardada con la raíz suelta. El lector marca «Orden rechazada». El eje sigue entero y la puerta abre."
                            : "Llega la pulsación. El lector marca «Orden rechazada». El eje sigue entero y la puerta abre. Timo guarda el registro del taller tal como quedó.");
                default:
                    return ("La máquina de mantenimiento", Restored
                        ? "«¿Qué construimos para el próximo viaje?», pregunta Timo. Dibuja una ruta para su vehículo. En la pasarela del molino queda un gancho de repuesto. La lámpara llega más lejos y avisa cuando un conducto del Pantano va a descargar."
                        : "«Cuando ya no tenga que prevenir correcciones, ¿qué construimos? Yo quiero salir de viaje». Timo dibuja un vehículo. En la pasarela del molino queda un gancho de repuesto. La lámpara llega más lejos y avisa antes de las descargas del Pantano.");
            }
        }
    }
}
