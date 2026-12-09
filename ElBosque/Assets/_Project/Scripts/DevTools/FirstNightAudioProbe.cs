#if UNITY_EDITOR
using System;
using System.IO;
using System.Globalization;
using ElBosque.Core;
using ElBosque.Mission;
using ElBosque.UI;
using UnityEngine;

namespace ElBosque.DevTools
{
    // La prueba recoge el bus del oyente en el hilo de audio. Sigue muestreando si el Editor
    // tarda un fotograma al tomar capturas. Guarda sólo un pequeño fragmento durante el ensayo.
    [RequireComponent(typeof(AudioListener))]
    public sealed class FirstNightAudioProbe : MonoBehaviour
    {
        readonly object sync = new object();
        float[] ring;
        int rate, lastChannels, next;
        long written;
        double endDsp;

        string outputFolder;
        ScriptedWalk escort;
        double arrival = -1, subtitle = -1, lockReady = -1;

        public void FollowPorch(ScriptedWalk pip, string folder)
        {
            escort = pip;
            outputFolder = folder;
            Messages.Shown += OnMessage;
        }

        void OnMessage(string message)
        {
            if (message == "Pip: «¡Papá, abre!»") subtitle = AudioSettings.dspTime;
        }

        void OnDisable() => Messages.Shown -= OnMessage;

        void LateUpdate()
        {
            if (!escort || !GameState.HasFlag(NightSequence.HelpFlag)) return;
            double now = AudioSettings.dspTime;
            if (arrival < 0 && escort.CurrentLeg >= 0 && !escort.IsWalking) arrival = now;
            if (arrival < 0) return;
            if (lockReady < 0 && GameState.HasFlag(NightSequence.DoorFlag)) lockReady = now;
            if (lockReady < 0 || subtitle < 0 || now-arrival < 2.12) return;
            if (!SaveWindow(Path.Combine(outputFolder, "mezcla-puerta.wav"), arrival, out var offset)) return;
            File.WriteAllText(Path.Combine(outputFolder, "referencia-DSP.tsv"),
                string.Format(CultureInfo.InvariantCulture, "{0:F6}\t{1:F6}\t{2:F6}\n", offset, lockReady-arrival, subtitle-arrival));
            enabled = false;
        }

        void Awake()
        {
            rate = AudioSettings.outputSampleRate;
            ring = new float[rate * 16];
        }

        void OnAudioFilterRead(float[] data, int channels)
        {
            lock (sync)
            {
                if (ring == null) return;
                for (int i = 0; i < data.Length; i += channels)
                {
                    ring[next] = data[i];
                    ring[next+1] = channels > 1 ? data[i+1] : data[i];
                    next = (next+2) % ring.Length;
                    written += 2;
                }
                lastChannels = channels;
                endDsp = AudioSettings.dspTime + (double)(data.Length / channels) / rate;
            }
        }

        public bool SaveWindow(string filename, double eventDsp, out double startsAt)
        {
            float[] samples;
            lock (sync)
            {
                int count = Mathf.Min((int)Math.Min(written, ring.Length), rate * 8);
                if (lastChannels <= 0 || count < rate*5) { startsAt = 0; return false; }
                samples = new float[count];
                int start = (next-count+ring.Length) % ring.Length;
                int first = Math.Min(count, ring.Length-start);
                Array.Copy(ring,start,samples,0,first);
                Array.Copy(ring,0,samples,first,count-first);
                startsAt = endDsp - (double)(count/2)/rate - eventDsp;
            }
            using var writer = new BinaryWriter(File.Create(filename));
            writer.Write(System.Text.Encoding.ASCII.GetBytes("RIFF"));
            writer.Write(36 + 2*samples.Length);
            writer.Write(System.Text.Encoding.ASCII.GetBytes("WAVEfmt "));
            writer.Write(16); writer.Write((short)1); writer.Write((short)2);
            writer.Write(rate); writer.Write(4*rate); writer.Write((short)4); writer.Write((short)16);
            writer.Write(System.Text.Encoding.ASCII.GetBytes("data")); writer.Write(samples.Length*2);
            foreach (float sample in samples) writer.Write((short)Mathf.RoundToInt(Mathf.Clamp(sample,-1,1)*32767));
            return true;
        }
    }
}
#endif
