namespace ElBosque.Rendering
{
    /// <summary>Niveles de calidad de la luz volumétrica, de más barato a más caro.</summary>
    public enum VolumetricLightQuality
    {
        /// <summary>No se pinta, aunque el volumen la pida.</summary>
        Off = 0,
        /// <summary>Media resolución, 12 pasos por píxel y 4 halos.</summary>
        Low = 1,
        /// <summary>Media resolución, 20 pasos por píxel y 8 halos.</summary>
        Medium = 2,
        /// <summary>Media resolución, 32 pasos por píxel y 16 halos.</summary>
        High = 3,
    }

    /// <summary>
    /// Interruptor y nivel de calidad de la luz volumétrica, comunes a todas las escenas. Son estáticos: el menú
    /// de pausa (frente I del plan «Luz viva») los fija y guarda donde guarde los demás ajustes. El cambio se nota
    /// en el fotograma siguiente.
    /// </summary>
    public static class VolumetricLightSettings
    {
        /// <summary>Interruptor general. Apagado, el pase no se encola en ninguna cámara.</summary>
        public static bool Enabled { get; set; } = true;

        /// <summary>Nivel de calidad. <see cref="VolumetricLightQuality.Off"/> equivale a apagar el interruptor.</summary>
        public static VolumetricLightQuality Quality { get; set; } = VolumetricLightQuality.High;

        /// <summary>Si con los ajustes actuales se pinta (además, el volumen tiene que pedirlo).</summary>
        public static bool IsOn => Enabled && Quality != VolumetricLightQuality.Off;

        /// <summary>Pasos de integración por píxel (de media resolución) dentro de la capa de bruma.</summary>
        internal static int Steps(VolumetricLightQuality quality) => quality switch
        {
            VolumetricLightQuality.High => 32,
            VolumetricLightQuality.Medium => 20,
            _ => 12,
        };

        /// <summary>Cuántas luces puntuales, como mucho, dan halo en cada fotograma.</summary>
        internal static int MaxLights(VolumetricLightQuality quality) => quality switch
        {
            VolumetricLightQuality.High => 16,
            VolumetricLightQuality.Medium => 8,
            _ => 4,
        };
    }
}
