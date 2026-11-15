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
        Transition,
    }

    /// <summary>Dispositivo usado por última vez; decide qué glifo muestra la interfaz (§10.1).</summary>
    public enum InputDeviceKind
    {
        KeyboardMouse,
        Gamepad,
    }
}
