using System.Collections;
using ElBosque.Audio;
using ElBosque.Vfx;
using UnityEngine;
using VfxApi = ElBosque.Vfx.Vfx;

namespace ElBosque.Mission
{
    public static class PuestoDePipGesto
    {
        public static void Reparar(Transform puesto)
        {
            if (!puesto) return;
            var banco = puesto.Find("Mostrador de madera");
            var centro = banco && banco.TryGetComponent<Renderer>(out var madera)
                ? madera.bounds.center : puesto.position + Vector3.up * .4f;
            GameAudio.PlayAt(SoundKeys.Repair, centro);
            GameAudio.PlayAt(SoundKeys.Place, centro, .28f, .7f);
            if (VfxApi.ReducedMotion) return;
            VfxApi.Play(VfxKey.GolpeLigero, centro, puesto.forward, .65f);
            VfxApi.Play(VfxKey.PolvoAterrizaje, puesto.position + Vector3.up * .04f, Vector3.up, .6f);
        }

        // CatAnimation ya reproduce el gesto de usar al interactuar con el puesto.
        public static IEnumerator Colocar(Transform puesto, Transform gato)
        {
            if (!puesto) yield break;
            var ramo = puesto.Find("Ramo de Pip");
            if (!ramo) yield break;
            Vector3 destino = ramo.position;
            if (gato && !VfxApi.ReducedMotion)
            {
                Vector3 desde = gato.TransformPoint(new Vector3(.16f, .48f, .28f));
                const float duracion = .45f;
                for (float t = 0f; t < duracion; t += Time.deltaTime)
                {
                    float avance = Mathf.SmoothStep(0f, 1f, t / duracion);
                    ramo.position = Vector3.Lerp(desde, destino, avance)
                        + Vector3.up * (Mathf.Sin(avance * Mathf.PI) * .09f);
                    yield return null;
                }
                ramo.position = destino;
            }
            GameAudio.PlayAt(SoundKeys.Place, destino, 0f, .8f);
            if (!VfxApi.ReducedMotion) VfxApi.Play(VfxKey.Recoger, destino, Vector3.up, .55f);
        }
    }
}
