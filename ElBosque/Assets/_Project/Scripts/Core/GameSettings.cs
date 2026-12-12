using ElBosque.Ambient;
using ElBosque.Rendering;
using ElBosque.Weather;
using UnityEngine;

namespace ElBosque.Core
{
    /// <summary>
    /// Opciones del jugador que cambia el menú de pausa: volumen general, pantalla completa, sacudidas de cámara y las
    /// gráficas de la luz (calidad, desenfoque y luz volumétrica). Se guardan en PlayerPrefs y se aplican al arrancar,
    /// antes de la primera escena (también valen para el cómic de Inicio).
    /// El volumen general es <see cref="AudioListener.volume"/>: multiplica todo el sonido del juego.
    /// </summary>
    public static class GameSettings
    {
        /// <summary>Calidad gráfica del menú: fija a la vez la de los cinco efectos de luz, agua, vida y clima.</summary>
        public enum GraphicsLevel { Low, Medium, High }

        const string MasterVolumeKey = "opciones/volumen_general";
        const string FullscreenKey = "opciones/pantalla_completa";
        const string ReducedMotionKey = "opciones/movimiento_reducido";
        const string CameraShakeKey = "opciones/sacudida_camara";
        const string GraphicsQualityKey = "opciones/calidad_grafica";
        const string FocusBlurKey = "opciones/desenfoque";
        const string VolumetricLightKey = "opciones/luz_volumetrica";

        const string ToggleResonanceKey = "opciones/alternar_resonancia";
        public static bool ToggleResonance { get; private set; }
        public static void SetToggleResonance(bool enabled)
        {
            ToggleResonance = enabled;
            PlayerPrefs.SetInt(ToggleResonanceKey, enabled ? 1 : 0);
        }

        const string ShowObjectiveKey = "opciones/mostrar_objetivo";
        public static bool ShowObjective { get; private set; } = true;

        public static void SetShowObjective(bool visible)
        {
            ShowObjective = visible;
            PlayerPrefs.SetInt(ShowObjectiveKey, visible ? 1 : 0);
        }

        public static bool ReducedMotion
        {
            get => ElBosque.Vfx.Vfx.ReducedMotion;
            set
            {
                ElBosque.Vfx.Vfx.ReducedMotion = value;
                PlayerPrefs.SetInt(ReducedMotionKey, value ? 1 : 0);
            }
        }

        static float cameraShake = -1f;

        public static float MasterVolume
        {
            get => AudioListener.volume;
            set
            {
                float volume = Mathf.Clamp01(value);
                AudioListener.volume = volume;
                PlayerPrefs.SetFloat(MasterVolumeKey, volume);
            }
        }

        /// <summary>
        /// Pantalla completa sin bordes o ventana. En el Editor solo se recuerda: la vista Game no cambia.
        /// </summary>
        public static bool Fullscreen
        {
            get => PlayerPrefs.HasKey(FullscreenKey) ? PlayerPrefs.GetInt(FullscreenKey) != 0 : Screen.fullScreen;
            set
            {
                PlayerPrefs.SetInt(FullscreenKey, value ? 1 : 0);
                ApplyFullscreen(value);
            }
        }

        /// <summary>
        /// Intensidad de las sacudidas de cámara, 0–1 (§10.7: «se pueden reducir o desactivar»). La lee CameraDirector en
        /// cada sacudida; 0 las apaga. Por defecto, 1.
        /// </summary>
        public static float CameraShake
        {
            get
            {
                if (cameraShake < 0f) cameraShake = Mathf.Clamp01(PlayerPrefs.GetFloat(CameraShakeKey, 1f));
                return cameraShake;
            }
            set
            {
                cameraShake = Mathf.Clamp01(value);
                PlayerPrefs.SetFloat(CameraShakeKey, cameraShake);
            }
        }

        /// <summary>
        /// Calidad gráfica: Alta, Media o Baja para la luz volumétrica, el desenfoque, los reflejos, la vida ambiental y
        /// el clima a la vez. No apaga ninguno (eso son <see cref="FocusBlurEnabled"/> y
        /// <see cref="VolumetricLightEnabled"/>). Los efectos leen sus estáticos en cada fotograma: el cambio se nota en el
        /// siguiente. Por defecto, Alta.
        /// </summary>
        public static GraphicsLevel GraphicsQuality
        {
            get => (GraphicsLevel)Mathf.Clamp(PlayerPrefs.GetInt(GraphicsQualityKey, (int)GraphicsLevel.High),
                (int)GraphicsLevel.Low, (int)GraphicsLevel.High);
            set
            {
                PlayerPrefs.SetInt(GraphicsQualityKey, (int)value);
                ApplyGraphicsQuality(value);
            }
        }

        /// <summary>Desenfoque de maqueta (<see cref="FocusBlurSettings.Enabled"/>). Por defecto, encendido.</summary>
        public static bool FocusBlurEnabled
        {
            get => FocusBlurSettings.Enabled;
            set
            {
                FocusBlurSettings.Enabled = value;
                PlayerPrefs.SetInt(FocusBlurKey, value ? 1 : 0);
            }
        }

        /// <summary>Luz volumétrica (<see cref="VolumetricLightSettings.Enabled"/>). Por defecto, encendida.</summary>
        public static bool VolumetricLightEnabled
        {
            get => VolumetricLightSettings.Enabled;
            set
            {
                VolumetricLightSettings.Enabled = value;
                PlayerPrefs.SetInt(VolumetricLightKey, value ? 1 : 0);
            }
        }

        /// <summary>Escribe las opciones en disco (PlayerPrefs también lo hace al salir).</summary>
        public static void Save() => PlayerPrefs.Save();

        // Después de los SubsystemRegistration con que los efectos vuelven a sus valores por defecto. Lo que el jugador
        // no ha tocado nunca no se fija aquí: queda el valor por defecto de cada efecto.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void ApplySaved()
        {
            ElBosque.Vfx.Vfx.ReducedMotion = PlayerPrefs.GetInt(ReducedMotionKey, 0) != 0;
            ToggleResonance = PlayerPrefs.GetInt(ToggleResonanceKey, 0) != 0;
            ShowObjective = PlayerPrefs.GetInt(ShowObjectiveKey, 1) != 0;
            cameraShake = -1f;
            AudioListener.volume = Mathf.Clamp01(PlayerPrefs.GetFloat(MasterVolumeKey, 1f));
            if (PlayerPrefs.HasKey(FullscreenKey) && Screen.fullScreen != Fullscreen) ApplyFullscreen(Fullscreen);
            if (PlayerPrefs.HasKey(GraphicsQualityKey)) ApplyGraphicsQuality(GraphicsQuality);
            if (PlayerPrefs.HasKey(FocusBlurKey)) FocusBlurSettings.Enabled = PlayerPrefs.GetInt(FocusBlurKey) != 0;
            if (PlayerPrefs.HasKey(VolumetricLightKey)) VolumetricLightSettings.Enabled = PlayerPrefs.GetInt(VolumetricLightKey) != 0;
        }

        static void ApplyGraphicsQuality(GraphicsLevel level)
        {
            VolumetricLightSettings.Quality = level switch
            {
                GraphicsLevel.Low => VolumetricLightQuality.Low,
                GraphicsLevel.Medium => VolumetricLightQuality.Medium,
                _ => VolumetricLightQuality.High,
            };
            FocusBlurSettings.Quality = level switch
            {
                GraphicsLevel.Low => FocusBlurQuality.Low,
                GraphicsLevel.Medium => FocusBlurQuality.Medium,
                _ => FocusBlurQuality.High,
            };
            ReflectionSurface.Quality = level switch
            {
                GraphicsLevel.Low => ReflectionSurface.QualityLevel.Low,
                GraphicsLevel.Medium => ReflectionSurface.QualityLevel.Medium,
                _ => ReflectionSurface.QualityLevel.High,
            };
            VidaAmbiental.Calidad = level switch
            {
                GraphicsLevel.Low => VidaAmbiental.Nivel.Bajo,
                GraphicsLevel.Medium => VidaAmbiental.Nivel.Medio,
                _ => VidaAmbiental.Nivel.Alto,
            };
            ClimaRegional.Nivel = level switch
            {
                GraphicsLevel.Low => CalidadClima.Baja,
                GraphicsLevel.Medium => CalidadClima.Media,
                _ => CalidadClima.Alta,
            };
        }

        static void ApplyFullscreen(bool on)
        {
#if !UNITY_EDITOR
            int width = Display.main.systemWidth;
            int height = Display.main.systemHeight;
            if (on) Screen.SetResolution(width, height, FullScreenMode.FullScreenWindow);
            // En ventana, a dos tercios de la pantalla y con su misma proporción, para que se vean los bordes.
            else Screen.SetResolution(Mathf.RoundToInt(width * 2f / 3f), Mathf.RoundToInt(height * 2f / 3f), FullScreenMode.Windowed);
#endif
        }
    }
}
