using UnityEngine;

namespace ElBosque.Vfx
{
    /// <summary>
    /// Punto de entrada de los efectos de partículas. No hay nada que colocar en las escenas: la biblioteca se arranca sola al
    /// empezar el juego (<see cref="VfxRuntime"/>), crea sus reservas la primera vez que se pide cada efecto y las reutiliza.
    /// Pedir un efecto no reserva memoria ni crea objetos una vez calentada su reserva.
    ///
    /// OJO, nombre: desde código dentro de <c>namespace ElBosque.Algo</c>, «Vfx» se resuelve al espacio de nombres
    /// <c>ElBosque.Vfx</c> antes que a esta clase (aunque haya <c>using ElBosque.Vfx;</c>). Escribir <c>Vfx.Vfx.Play(...)</c>
    /// o poner un alias dentro del namespace: <c>namespace ElBosque.Combat { using Vfx = ElBosque.Vfx.Vfx; ... }</c>.
    /// <see cref="VfxKey"/> y <see cref="VfxHandle"/> no tienen ese problema.
    /// </summary>
    public static class Vfx
    {
        static bool reducedMotion;

        /// <summary>
        /// Movimiento reducido (§10.7 del guion): cada efecto conserva lo que informa (el destello del golpe, el aviso del suelo,
        /// el anillo del pulso) y pierde lo que solo adorna (chispas, polvo secundario, astillas que vuelan). Afecta a los efectos
        /// que empiezan después de cambiarlo.
        /// </summary>
        public static bool ReducedMotion
        {
            get => reducedMotion;
            set => reducedMotion = value;
        }

        /// <summary>Dispara un efecto en un punto. forward orienta los efectos con sentido (arcos, polvo, astillas); scale lo agranda entero.</summary>
        public static void Play(VfxKey key, Vector3 position, Vector3 forward, float scale = 1f)
        {
            VfxRuntime runtime = VfxRuntime.Get();
            if (runtime != null) runtime.Spawn(key, position, forward, scale, 0f, null, default);
        }

        /// <summary>
        /// Igual que <see cref="Play(VfxKey, Vector3, Vector3, float)"/>, pero estirado o encogido en el tiempo para que su
        /// momento fuerte caiga al final de <paramref name="seconds"/> (p. ej. el aviso de la Corteza ajustado a su ventana de 0,8 o 0,9 s).
        /// Devuelve el asa para poder pararlo antes (el pulso que corta el ataque: <see cref="VfxHandle.StopImmediately"/>).
        /// </summary>
        public static VfxHandle Play(VfxKey key, Vector3 position, Vector3 forward, float scale, float seconds)
        {
            VfxRuntime runtime = VfxRuntime.Get();
            return runtime != null ? runtime.Spawn(key, position, forward, scale, seconds, null, default) : default;
        }

        /// <summary>
        /// Lo mismo con la duración delante: el efecto ajustado a <paramref name="seconds"/> (su momento fuerte cae al final) y su
        /// asa para pararlo antes. Ej.: <c>aviso = Vfx.Vfx.PlayFor(VfxKey.CortezaAviso, centroFranja, frente, 0.8f);</c> y, si el
        /// pulso corta el ataque, <c>aviso.StopImmediately();</c>.
        /// </summary>
        public static VfxHandle PlayFor(VfxKey key, Vector3 position, Vector3 forward, float seconds, float scale = 1f)
            => Play(key, position, forward, scale, seconds);

        /// <summary>
        /// Efecto que sigue a un objeto (su posición más <paramref name="localOffset"/> en su espacio local, y su forward). Los de
        /// un solo disparo acaban solos; los continuos siguen hasta <see cref="VfxHandle.Stop"/>. Si el objeto se destruye o se
        /// apaga, el efecto deja de emitir y lo que ya salió se desvanece.
        /// </summary>
        public static VfxHandle Attach(VfxKey key, Transform follow, Vector3 localOffset = default)
        {
            if (follow == null) return default;
            VfxRuntime runtime = VfxRuntime.Get();
            return runtime != null ? runtime.Spawn(key, follow.TransformPoint(localOffset), follow.forward, 1f, 0f, follow, localOffset) : default;
        }

        /// <summary>
        /// Efecto que sigue a un hueso de un personaje Humanoid (<see cref="Animator.GetBoneTransform"/>), no a un objeto por su
        /// nombre: sobrevive a que se cambie el modelo. Si el Animator no es Humanoid o le falta el hueso, sigue al Animator.
        /// </summary>
        public static VfxHandle Attach(VfxKey key, Animator character, HumanBodyBones bone, Vector3 localOffset = default)
        {
            Transform t = VfxBones.Find(character, bone);
            return t != null ? Attach(key, t, localOffset) : default;
        }

        /// <summary>Dispara un efecto en la posición actual de un hueso Humanoid (p. ej. el polvo en el pie que pisa).</summary>
        public static void PlayAtBone(VfxKey key, Animator character, HumanBodyBones bone, Vector3 forward, float scale = 1f)
        {
            if (VfxBones.TryPosition(character, bone, out Vector3 p)) Play(key, p, forward, scale);
        }

        /// <summary>Apaga en el acto todos los efectos vivos (cambio de escena, cinemáticas). Las reservas se conservan.</summary>
        public static void StopAll()
        {
            VfxRuntime runtime = VfxRuntime.Current;
            if (runtime != null) runtime.ClearAll();
        }
    }
}
