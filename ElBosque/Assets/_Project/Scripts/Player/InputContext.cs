namespace ElBosque.Player
{
    /// <summary>Qué acciones están habilitadas en cada momento (§11.2, InputContext).</summary>
    public enum InputContext
    {
        Exploration,
        Combat,
        Dialogue,
        Inspection,
        /// <summary>Paneles a pantalla completa: cuaderno, elección de arraigo.</summary>
        Menu,
        /// <summary>Secuencia breve sin control; E/A o Esc/B la omiten (§12.5).</summary>
        Cinematic,
        Transition,
        /// <summary>
        /// Menú de pausa: el mundo está parado y nada de él lee entrada; solo el menú (§10.1). Se entra y se sale
        /// con PlayerInputReader.Pause/Resume, nunca con SetContext.
        /// </summary>
        Pause,
    }

    /// <summary>Dispositivo usado por última vez; decide qué glifo muestra la interfaz (§10.1).</summary>
    public enum InputDeviceKind
    {
        KeyboardMouse,
        Gamepad,
    }
}
