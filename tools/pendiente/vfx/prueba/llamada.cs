// Solo para «instalar.sh comprobar»: llama al API de los efectos como lo hará el código de juego (desde un namespace ElBosque.*),
// para que un cambio que lo rompa se vea antes de instalar. No se instala.
using ElBosque.Vfx;
using UnityEngine;

namespace ElBosque.Combat
{
    using Efectos = ElBosque.Vfx.Vfx;

    internal static class VfxLlamadaDePrueba
    {
        internal static void Llama(Transform gato, Animator animator)
        {
            Efectos.Play(VfxKey.GolpeLigero, gato.position, gato.forward);
            Vfx.Vfx.Play(VfxKey.GolpeRemate, gato.position, gato.forward, 1.2f);
            Efectos.Play(VfxKey.CortezaAviso, gato.position, gato.forward, 1f, 0.8f);
            VfxHandle aviso = Efectos.PlayFor(VfxKey.CortezaAviso, gato.position, gato.forward, 0.9f);
            VfxHandle aviso2 = Efectos.Play(VfxKey.CortezaAvisoBarrido, gato.position, gato.forward, 1f, 0.9f);
            aviso.StopImmediately();
            aviso2.Stop();
            VfxHandle h = Efectos.Attach(VfxKey.PolvoCarrera, gato, Vector3.zero);
            VfxHandle b = Efectos.Attach(VfxKey.GatoHerido, animator, HumanBodyBones.Chest);
            Efectos.PlayAtBone(VfxKey.PolvoPaso, animator, HumanBodyBones.LeftFoot, gato.forward);
            if (h.IsAlive) h.Stop();
            b.StopImmediately();
            Efectos.ReducedMotion = !Efectos.ReducedMotion;
            Efectos.StopAll();
        }
    }
}
