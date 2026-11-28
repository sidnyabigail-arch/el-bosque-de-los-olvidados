using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Vfx
{
    /// <summary>
    /// El dueño de los efectos en Play: un objeto oculto que sobrevive a los cambios de escena («Efectos (Vfx)»), con el material y
    /// el atlas compartidos y una reserva por clave. Se crea solo al cargar la primera escena (no hay que colocarlo) o con el primer
    /// efecto que se pida. Cada reserva crece hasta su tope la primera vez que hace falta; después, pedir un efecto reutiliza uno
    /// libre o, si todos están ocupados, el más antiguo. Nada se destruye ni se crea por disparo.
    /// </summary>
    [AddComponentMenu("")]
    [DefaultExecutionOrder(1000)]
    public sealed class VfxRuntime : MonoBehaviour
    {
        static VfxRuntime current;
        static bool quitting;

        /// <summary>
        /// Tope de partículas vivas de todos los efectos a la vez, por construcción: si un efecto nuevo, entero, haría pasar de aquí
        /// la suma de capacidades vivas, se lanza solo con sus capas que informan (como con movimiento reducido); si ni eso cabe y
        /// es de los que solo adornan (<see cref="VfxLibrary.Essential"/>), no se lanza. Los que comunican juego salen siempre.
        /// </summary>
        // El presupuesto es de 300 a la vez; se corta en 260 porque los efectos esenciales siguen saliendo (con lo que informa)
        // aunque no quepan: medido con todas las reservas llenas en un fotograma, cortando en 300 se llegaba a 304 vivas.
        public const int ParticleBudget = 260;

        VfxAssets assets;
        List<VfxInstance>[] pools;
        int activeCapacity;
        readonly List<VfxInstance> active = new List<VfxInstance>(64);

        /// <summary>El de ahora, sin crearlo.</summary>
        public static VfxRuntime Current => current;

        // Con la recarga de dominio desactivada al entrar en Play, lo estático sobrevive entre partidas del Editor.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            current = null;
            quitting = false;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot() => Get();

        internal static VfxRuntime Get()
        {
            if (current != null) return current;
            if (quitting || !Application.isPlaying) return null;
            var go = new GameObject("Efectos (Vfx)");
            DontDestroyOnLoad(go);
            current = go.AddComponent<VfxRuntime>();
            return current;
        }

        void Awake()
        {
            assets = VfxAssets.Shared;
            pools = new List<VfxInstance>[VfxLibrary.KeyCount];
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            Application.quitting += OnQuitting;
        }

        void OnDestroy()
        {
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
            Application.quitting -= OnQuitting;
            if (current == this) current = null;
        }

        static void OnQuitting() => quitting = true;

        // Lo que estaba en el aire pertenece a la escena que se va.
        void OnSceneUnloaded(Scene scene) => ClearAll();

        internal VfxHandle Spawn(VfxKey key, Vector3 position, Vector3 forward, float scale, float seconds, Transform follow, Vector3 offset)
        {
            int k = (int)key;
            if (k < 0 || k >= pools.Length) return default;
            VfxInstance inst = Acquire(key, k);
            if (inst.Listed)
            {
                // Reutilizada en caliente: lo suyo ya no cuenta.
                activeCapacity -= inst.Capacity;
                inst.Capacity = 0;
            }
            float speed = seconds > 0f && inst.Peak > 0f ? Mathf.Clamp(inst.Peak / seconds, 0.25f, 4f) : 1f;
            bool reduced = Vfx.ReducedMotion;
            if (activeCapacity + inst.FullCapacity(reduced) > ParticleBudget)
            {
                // Sin sitio: solo lo que informa; y si ni eso cabe, los efectos que solo adornan (polvo, astillas) no salen.
                reduced = true;
                if (!VfxLibrary.Essential(key) && activeCapacity + inst.FullCapacity(true) > ParticleBudget) return default;
            }
            inst.Play(position, Orientation(forward, inst.Flat, inst.CameraTilt, CameraForward()), Mathf.Max(0.01f, scale), speed, reduced, Time.time);
            activeCapacity += inst.Capacity;
            inst.Follow = follow;
            inst.Offset = offset;
            inst.Following = follow != null;
            if (!inst.Listed)
            {
                inst.Listed = true;
                active.Add(inst);
            }
            return new VfxHandle(inst, inst.Serial);
        }

        VfxInstance Acquire(VfxKey key, int k)
        {
            List<VfxInstance> pool = pools[k];
            if (pool == null)
            {
                pool = new List<VfxInstance>(VfxLibrary.PoolCap(key));
                pools[k] = pool;
            }
            for (int i = 0; i < pool.Count; i++)
                if (!pool[i].Busy) return pool[i];
            if (pool.Count < VfxLibrary.PoolCap(key))
            {
                VfxInstance made = VfxLibrary.Build(key, transform, assets);
                pool.Add(made);
                return made;
            }
            // Todas ocupadas: se reutiliza la más antigua (sus partículas desaparecen en el acto).
            VfxInstance oldest = pool[0];
            for (int i = 1; i < pool.Count; i++)
                if (pool[i].StartTime < oldest.StartTime) oldest = pool[i];
            oldest.ClearNow();
            return oldest;
        }

        static Vector3 CameraForward()
        {
            Camera cam = Camera.main;
            return cam != null ? cam.transform.forward : Vector3.zero;
        }

        /// <summary>
        /// Giro de la raíz de un efecto: mira a forward (solo su parte horizontal si <paramref name="flat"/>) con la vertical arriba.
        /// Con <paramref name="tilt"/> &gt; 0, su «arriba» se inclina esa parte hacia la cámara y forward se ajusta a ese plano: un
        /// arco tumbado delante del gato se sigue leyendo como arco ataque hacia donde ataque.
        /// </summary>
        internal static Quaternion Orientation(Vector3 forward, bool flat, float tilt, Vector3 cameraForward)
        {
            if (flat) forward.y = 0f;
            if (forward.sqrMagnitude < 1e-6f) forward = Vector3.forward;
            forward.Normalize();
            Vector3 up = Mathf.Abs(forward.y) > 0.99f ? Vector3.forward : Vector3.up;
            if (tilt > 0f && cameraForward.sqrMagnitude > 1e-6f)
            {
                up = Vector3.Slerp(Vector3.up, -cameraForward.normalized, tilt);
                Vector3 f = forward - Vector3.Dot(forward, up) * up;
                if (f.sqrMagnitude > 1e-4f) forward = f.normalized;
            }
            return Quaternion.LookRotation(forward, up);
        }

        void LateUpdate()
        {
            float now = Time.time;
            for (int i = active.Count - 1; i >= 0; i--)
            {
                VfxInstance inst = active[i];
                if (inst.Following)
                {
                    Transform f = inst.Follow;
                    if (f == null || !f.gameObject.activeInHierarchy)
                    {
                        inst.Following = false;
                        inst.Follow = null;
                        inst.StopEmitting();
                    }
                    else
                    {
                        inst.Transform.SetPositionAndRotation(f.TransformPoint(inst.Offset), Orientation(f.forward, inst.Flat, inst.CameraTilt, CameraForward()));
                    }
                }
                if (now >= inst.StopAt) inst.StopEmitting();
                if (now < inst.CheckAt || inst.AnyAlive()) continue;
                activeCapacity -= inst.Capacity;
                inst.Release();
                inst.Listed = false;
                int last = active.Count - 1;
                active[i] = active[last];
                active.RemoveAt(last);
            }
        }

        /// <summary>Borra en el acto todo lo vivo y lo devuelve a las reservas.</summary>
        internal void ClearAll()
        {
            for (int i = 0; i < active.Count; i++)
            {
                active[i].ClearNow();
                active[i].Release();
                active[i].Listed = false;
            }
            active.Clear();
            activeCapacity = 0;
        }

        // --- Medidas (VfxDebug) ---

        internal int ActiveCount => active.Count;

        internal int ActiveCapacity => activeCapacity;

        internal int LiveParticles()
        {
            int n = 0;
            for (int i = 0; i < active.Count; i++) n += active[i].ParticleCount();
            return n;
        }

        internal int PooledCount()
        {
            int n = 0;
            for (int i = 0; i < pools.Length; i++) if (pools[i] != null) n += pools[i].Count;
            return n;
        }
    }
}
