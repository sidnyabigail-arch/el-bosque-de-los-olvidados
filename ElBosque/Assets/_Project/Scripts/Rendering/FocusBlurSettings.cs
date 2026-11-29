namespace ElBosque.Rendering
{
    /// <summary>Niveles de calidad del desenfoque de maqueta (menú de pausa).</summary>
    public enum FocusBlurQuality
    {
        /// <summary>Sin desenfoque: el pase no se encola.</summary>
        Off,
        /// <summary>16 muestras por píxel de media resolución.</summary>
        Low,
        /// <summary>25 muestras.</summary>
        Medium,
        /// <summary>43 muestras.</summary>
        High,
    }

    /// <summary>
    /// Opciones del jugador para el desenfoque de maqueta (frente D del plan «Luz viva»). Son estáticas y no se
    /// guardan aquí: el menú de pausa (GameSettings) las fija al cargar y al cambiar. Con <see cref="Enabled"/> a
    /// false o la calidad en <see cref="FocusBlurQuality.Off"/>, <see cref="FocusBlurFeature"/> no encola nada y la
    /// imagen es la misma que sin la feature.
    /// </summary>
    public static class FocusBlurSettings
    {
        /// <summary>Interruptor del jugador. Por defecto encendido: lo que manda es la intensidad del volumen.</summary>
        public static bool Enabled { get; set; } = true;

        public static FocusBlurQuality Quality { get; set; } = FocusBlurQuality.High;

        /// <summary>El desenfoque puede dibujarse (el volumen aún tiene que pedirlo con intensidad mayor que 0).</summary>
        public static bool Active => Enabled && Quality != FocusBlurQuality.Off;
    }
}
