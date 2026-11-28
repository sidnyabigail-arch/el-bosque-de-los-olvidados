namespace ElBosque.Vfx
{
    /// <summary>
    /// Asa de un efecto pedido con <see cref="Vfx.Attach(VfxKey, UnityEngine.Transform, UnityEngine.Vector3)"/>. Es un valor
    /// (no reserva memoria) y caduca sola: cuando el efecto acaba y su objeto vuelve a la reserva, Stop() ya no hace nada aunque
    /// ese objeto se reutilice para otro efecto. El valor por defecto no apunta a nada.
    /// </summary>
    public readonly struct VfxHandle
    {
        readonly VfxInstance instance;
        readonly int serial;

        internal VfxHandle(VfxInstance instance, int serial)
        {
            this.instance = instance;
            this.serial = serial;
        }

        /// <summary>El efecto sigue vivo (emitiendo o desvaneciéndose).</summary>
        public bool IsAlive => instance != null && instance.Busy && instance.Serial == serial;

        /// <summary>Deja de emitir; lo que ya salió termina su vida con normalidad.</summary>
        public void Stop()
        {
            if (IsAlive) instance.StopEmitting();
        }

        /// <summary>Lo borra en el acto (sin desvanecerse).</summary>
        public void StopImmediately()
        {
            if (IsAlive) instance.ClearNow();
        }
    }
}
