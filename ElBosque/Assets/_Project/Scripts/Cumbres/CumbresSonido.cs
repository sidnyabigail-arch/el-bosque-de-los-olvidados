using System;
using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Regiones.Cumbres
{
    // Comparte el banco general cuando está instalado. El capítulo también se puede abrir desde su propio hito.
    public static class CumbresSonido
    {
        public const string Palanca = "palanca", Disco = "dial_clic", Respuesta = "campanilla_respuesta",
            SinRespuesta = "campanilla_sin_respuesta";
        public const float RetardoRespuesta = .38f;

        static readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>();
        static readonly Action<string, Vector3, float, float> general = EncontrarBanco();

        static Action<string, Vector3, float, float> EncontrarBanco()
        {
            var servicio = typeof(CumbresSonido).Assembly.GetType("ElBosque.Audio.GameAudio");
            var sonido = servicio?.GetMethod("PlayAt", new[] { typeof(string), typeof(Vector3), typeof(float), typeof(float) });
            return sonido == null ? null : (Action<string, Vector3, float, float>)Delegate.CreateDelegate(
                typeof(Action<string, Vector3, float, float>), sonido);
        }

        public static void Tocar(string clave, Vector3 punto, float retardo = 0f, float volumen = 1f)
        {
            if (general != null)
            {
                general(clave, punto, retardo, volumen);
                return;
            }
            if (!clips.TryGetValue(clave, out var clip) || !clip)
            {
                clip = Crear(clave);
                clips[clave] = clip;
            }
            Emitir(clip, punto, retardo, volumen, 1f);
        }

        static void Emitir(AudioClip clip, Vector3 punto, float retardo, float volumen, float afinacion)
        {
            var voz = new GameObject("Sonido de Cumbres").AddComponent<AudioSource>();
            voz.transform.position = punto;
            voz.playOnAwake = false;
            voz.clip = clip;
            voz.pitch = afinacion;
            voz.volume = Mathf.Clamp01(volumen * PlayerPrefs.GetFloat("opciones/volumen_efectos", 1f));
            voz.spatialBlend = .45f;
            voz.minDistance = 1.5f;
            voz.maxDistance = 19f;
            voz.rolloffMode = AudioRolloffMode.Linear;
            voz.PlayDelayed(retardo);
            UnityEngine.Object.Destroy(voz.gameObject, retardo + clip.length / afinacion + .1f);
        }

        // Cada símbolo conserva su intervalo al cambiar de campanario. El bronce pequeño
        // tiene registro agudo; la campana de la terraza alta tiene registro grave.
        static readonly int[] grados = { 0, 2, 4, 5, 7, 9, 12 };
        static AudioClip notaDeBronce;

        public static void TocarNota(SignoCumbres signo, int campana, Vector3 punto, float intensidad)
        {
            if (!notaDeBronce) notaDeBronce = Crear(Respuesta);
            int grado = grados[(int)signo] - 5 * Mathf.Clamp(campana, 0, 2);
            float afinacion = Mathf.Pow(2f, grado / 12f);
            Emitir(notaDeBronce, punto, 0f, intensidad, afinacion);
        }

        static AudioClip Crear(string clave)
        {
            const int hz = 24000;
            bool campanilla = clave == Respuesta || clave == SinRespuesta;
            float duracion = campanilla ? .90f : clave == Palanca ? .34f : .12f;
            var datos = new float[Mathf.CeilToInt(hz * duracion)];
            float fundamental = clave == Respuesta ? 750f : 475f;
            uint estado = 9451;
            for (int i = 0; i < datos.Length; i++)
            {
                float t = (float)i / hz;
                float fase = 2f * Mathf.PI * t;
                float entrada = Mathf.Min(1f, t / .004f);
                float salida = Mathf.Min(1f, (duracion - t) / .038f);
                float muestra;
                if (campanilla)
                {
                    float bronce = Mathf.Sin(fase * fundamental) + .44f * Mathf.Sin(fase * fundamental * 2.68f)
                        * Mathf.Exp(-t * 8.2f) + .16f * Mathf.Sin(fase * fundamental * 4.12f) * Mathf.Exp(-t * 15f);
                    muestra = .31f * bronce * Mathf.Exp(-t * (clave == Respuesta ? 4.9f : 8.8f));
                }
                else
                {
                    estado = unchecked(1664525u * estado + 1013904223u);
                    float roce = (estado >> 8) / 8388608f - 1f;
                    if (clave == Palanca)
                        muestra = (.17f * roce + .27f * Mathf.Sin(fase * (133f - 56f * t))) * Mathf.Exp(-t * 19f)
                            + .15f * Mathf.Sin(fase * 280f) * Mathf.Exp(-Mathf.Abs(t - .15f) * 80f);
                    else
                        muestra = (.25f * roce + .34f * Mathf.Sin(fase * 1150f)) * Mathf.Exp(-t * 78f);
                }
                datos[i] = entrada * salida * muestra;
            }
            var audio = AudioClip.Create("Cumbres " + clave, datos.Length, 1, hz, false);
            audio.SetData(datos, 0);
            return audio;
        }
    }
}
