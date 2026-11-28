using UnityEngine;

namespace ElBosque.Core
{
    /// <summary>
    /// Opciones del jugador que cambia el menú de pausa: volumen general, pantalla completa y sacudidas de cámara. Se
    /// guardan en PlayerPrefs y se aplican al arrancar, antes de la primera escena (también valen para el cómic de Inicio).
    /// El volumen general es <see cref="AudioListener.volume"/>: multiplica todo el sonido del juego.
    /// </summary>
    public static class GameSettings
    {
        const string MasterVolumeKey = "opciones/volumen_general";
        const string FullscreenKey = "opciones/pantalla_completa";
        const string CameraShakeKey = "opciones/sacudida_camara";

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

        /// <summary>Escribe las opciones en disco (PlayerPrefs también lo hace al salir).</summary>
        public static void Save() => PlayerPrefs.Save();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void ApplySaved()
        {
            cameraShake = -1f;
            AudioListener.volume = Mathf.Clamp01(PlayerPrefs.GetFloat(MasterVolumeKey, 1f));
            if (PlayerPrefs.HasKey(FullscreenKey) && Screen.fullScreen != Fullscreen) ApplyFullscreen(Fullscreen);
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
