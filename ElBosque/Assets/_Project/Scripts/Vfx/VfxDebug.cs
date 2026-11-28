using UnityEngine;

namespace ElBosque.Vfx
{
    /// <summary>Medidas y vista previa para pruebas, la galería y las herramientas (no las usa el juego).</summary>
    public static class VfxDebug
    {
        /// <summary>Efectos vivos ahora (emitiendo o desvaneciéndose).</summary>
        public static int ActiveEffects => VfxRuntime.Current != null ? VfxRuntime.Current.ActiveCount : 0;

        /// <summary>Partículas vivas de todos los efectos.</summary>
        public static int LiveParticles => VfxRuntime.Current != null ? VfxRuntime.Current.LiveParticles() : 0;

        /// <summary>Partículas que podrían vivir a la vez con lo lanzado (lo que se compara con <see cref="VfxRuntime.ParticleBudget"/>).</summary>
        public static int ActiveCapacity => VfxRuntime.Current != null ? VfxRuntime.Current.ActiveCapacity : 0;

        /// <summary>Efectos montados en las reservas (vivos o libres).</summary>
        public static int PooledEffects => VfxRuntime.Current != null ? VfxRuntime.Current.PooledCount() : 0;

        /// <summary>
        /// Monta un efecto suelto fuera de las reservas (también fuera de Play) para verlo con
        /// <see cref="VfxInstance.SimulateAt"/>. Quien lo pide lo destruye (<see cref="Object.DestroyImmediate(Object)"/> de su Root).
        /// </summary>
        public static VfxInstance Preview(VfxKey key, Transform parent = null)
        {
            VfxInstance inst = VfxLibrary.Build(key, parent, VfxAssets.Shared);
            inst.Root.hideFlags = HideFlags.DontSave;
            return inst;
        }

        /// <summary>Raíz del efecto montado con <see cref="Preview"/>.</summary>
        public static GameObject RootOf(VfxInstance instance) => instance?.Root;

        /// <summary>Duración nominal (s) hasta que muere la última partícula, y segundo del momento fuerte.</summary>
        public static Vector2 Timing(VfxInstance instance) => instance == null ? Vector2.zero : new Vector2(instance.Length, instance.Peak);

        /// <summary>Atlas de formas actual (para guardarlo en PNG y revisarlo).</summary>
        public static Texture2D Atlas => VfxAssets.Shared.Atlas;

        public static Material Material => VfxAssets.Shared.Material;
    }
}
