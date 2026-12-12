using UnityEngine;

namespace ElBosque.Vfx
{
    /// <summary>
    /// Un efecto montado (un objeto con un sistema de partículas por capa) que vive en la reserva de su clave y se reutiliza. Las
    /// capas son hermanas, no subemisores: cada una se lanza y se para por separado, y las que solo adornan se saltan con
    /// movimiento reducido.
    /// </summary>
    public sealed class VfxInstance
    {
        internal readonly VfxKey Key;
        internal readonly GameObject Root;
        internal readonly Transform Transform;
        readonly ParticleSystem[] systems;
        readonly bool[] informative;
        readonly float[] baseSpeed;

        /// <summary>Segundos (a velocidad normal) hasta que muere la última partícula de un disparo.</summary>
        internal readonly float Length;
        /// <summary>Segundo del fotograma más fuerte, el que tiene que coincidir con el momento de juego.</summary>
        internal readonly float Peak;
        /// <summary>Emite sin parar hasta Stop (o, pedido con Play, durante un ciclo).</summary>
        internal readonly bool Loops;
        /// <summary>Orienta la raíz solo con la parte horizontal de forward (casi todos: el suelo manda).</summary>
        internal readonly bool Flat;
        /// <summary>
        /// 0–1: cuánto se inclina el plano del efecto hacia la cámara (los arcos de los zarpazos: tumbados del todo, atacando
        /// hacia la cámara se verían de canto).
        /// </summary>
        internal readonly float CameraTilt;

        internal int Serial;
        internal bool Busy;
        internal bool Listed;
        internal float StartTime;
        internal float CheckAt;
        internal float StopAt;
        /// <summary>Partículas que pueden llegar a vivir a la vez en lo que se lanzó (suma de maxParticles de las capas lanzadas).</summary>
        internal int Capacity;
        internal Transform Follow;
        internal Vector3 Offset;
        internal bool Following;
        bool emitting;

        internal VfxInstance(VfxKey key, GameObject root, ParticleSystem[] systems, bool[] informative, float length, float peak, bool loops, bool flat, float cameraTilt)
        {
            Key = key;
            Root = root;
            Transform = root.transform;
            this.systems = systems;
            this.informative = informative;
            baseSpeed = new float[systems.Length];
            for (int i = 0; i < systems.Length; i++) baseSpeed[i] = systems[i].main.simulationSpeed;
            Length = length;
            Peak = peak;
            Loops = loops;
            Flat = flat;
            CameraTilt = cameraTilt;
        }

        public int LayerCount => systems.Length;
        public ParticleSystem Layer(int i) => systems[i];
        public bool IsInformative(int i) => informative[i];

        internal void Play(Vector3 position, Quaternion rotation, float scale, float speed, bool reduced, float now)
        {
            Serial++;
            Busy = true;
            emitting = true;
            Transform.SetPositionAndRotation(position, rotation);
            Transform.localScale = new Vector3(scale, scale, scale);
            Capacity = 0;
            for (int i = 0; i < systems.Length; i++)
            {
                ParticleSystem ps = systems[i];
                ps.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
                if (reduced && !informative[i]) continue;
                ParticleSystem.MainModule main = ps.main;
                main.simulationSpeed = baseSpeed[i] * speed;
                Capacity += main.maxParticles;
                ps.Play(false);
            }
            StartTime = now;
            float scaledLength = Length / Mathf.Max(0.05f, speed);
            StopAt = Loops ? now + scaledLength : float.PositiveInfinity;
            // Antes de esto no hace falta preguntar si quedan partículas.
            CheckAt = now + (Loops ? scaledLength : scaledLength * 0.5f);
        }

        internal void StopEmitting()
        {
            if (!emitting) return;
            emitting = false;
            for (int i = 0; i < systems.Length; i++)
                if (systems[i]) systems[i].Stop(false, ParticleSystemStopBehavior.StopEmitting);
            StopAt = float.PositiveInfinity;
            CheckAt = Mathf.Min(CheckAt, Time.time);
        }

        internal void ClearNow()
        {
            emitting = false;
            // Al salir de Play la reserva puede destruirse antes que quien guarda el asa (CortezaReaction.OnDisable).
            for (int i = 0; i < systems.Length; i++)
                if (systems[i]) systems[i].Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
            StopAt = float.PositiveInfinity;
            CheckAt = 0f;
        }

        internal bool AnyAlive()
        {
            for (int i = 0; i < systems.Length; i++)
                if (systems[i].IsAlive(false)) return true;
            return false;
        }

        /// <summary>Partículas posibles si se lanza entero (todas las capas) o solo lo que informa.</summary>
        internal int FullCapacity(bool informativeOnly)
        {
            int n = 0;
            for (int i = 0; i < systems.Length; i++)
                if (!informativeOnly || informative[i]) n += systems[i].main.maxParticles;
            return n;
        }

        internal int ParticleCount()
        {
            int n = 0;
            for (int i = 0; i < systems.Length; i++) n += systems[i].particleCount;
            return n;
        }

        internal void Release()
        {
            Busy = false;
            Following = false;
            Follow = null;
            emitting = false;
        }

        /// <summary>
        /// Para la galería y las pruebas fuera de Play: deja el efecto en el instante <paramref name="seconds"/> de un disparo con
        /// semilla fija (mismo resultado cada vez). No pasa por las reservas.
        /// </summary>
        public void SimulateAt(float seconds, Vector3 position, Vector3 forward, float scale, bool reduced, uint seed)
            => SimulateAt(seconds, position, forward, scale, reduced, seed, Camera.main != null ? Camera.main.transform.forward : Vector3.zero);

        /// <summary>Como el anterior, con la dirección de la cámara que mira (para los efectos que se inclinan hacia ella).</summary>
        public void SimulateAt(float seconds, Vector3 position, Vector3 forward, float scale, bool reduced, uint seed, Vector3 cameraForward)
        {
            Transform.SetPositionAndRotation(position, VfxRuntime.Orientation(forward, Flat, CameraTilt, cameraForward));
            Transform.localScale = new Vector3(scale, scale, scale);
            for (int i = 0; i < systems.Length; i++)
            {
                ParticleSystem ps = systems[i];
                ps.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
                ps.useAutoRandomSeed = false;
                ps.randomSeed = seed + (uint)i * 7919u;
                if (reduced && !informative[i]) continue;
                ps.Simulate(Mathf.Max(0f, seconds), false, true, false);
            }
        }
    }
}
