using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>
    /// Lo que se ve en el suelo con los ataques de una Corteza (piezas de Art/Personajes/fbx/CortezaRaices.fbx), sin tocar su
    /// lógica: mira <see cref="Corteza.Current"/>, <see cref="Corteza.CurrentPattern"/> y <see cref="Corteza.StateTime"/>
    /// como CortezaAnimator. Las piezas están colocadas en Blender sobre la zona que daña cada ataque.
    /// - Raíces («Marca del golpe»): en el aviso la tierra se agrieta desde sus brazos clavados hacia el fondo de la franja,
    ///   el alma de las grietas se enciende con la luz del sello, cada vez más deprisa, y asoman puntas temblando; al golpear
    ///   brotan de golpe las raíces gruesas, de la más cercana a la más lejana, girando un poco y con terrones; en la
    ///   recuperación se sostienen un momento, tiemblan y se hunden, y la grieta se cierra.
    /// - Barrido («Marca del barrido»): el abanico de grietas se abre desde ella en el aviso, destella al barrer y se cierra
    ///   en la recuperación.
    /// Interrumpida por el pulso o vencida a mitad, todo se retira deprisa; reiniciada (reintento, vuelta a casa), al momento.
    /// Fuera de un ataque los dos grupos están apagados (así HitFlash, que recoge los renderers al empezar, no los tiñe).
    /// </summary>
    [DefaultExecutionOrder(110)]
    [RequireComponent(typeof(Corteza))]
    public class CortezaRoots : MonoBehaviour
    {
        [SerializeField] Corteza corteza;
        [Tooltip("Grupo del ataque de raíces: Raiz_*, Punta_*, Grieta_Raices y Terrones_Raices.")]
        [SerializeField] GameObject rootsMark;
        [Tooltip("Grupo del barrido: Grieta_Barrido.")]
        [SerializeField] GameObject sweepMark;
        [Tooltip("Metros que asoman las puntas durante el aviso.")]
        [SerializeField] float tipPeek = 0.06f;
        [Tooltip("Segundos entre el brote de una raíz y la siguiente, de la más cercana a la más lejana.")]
        [SerializeField] float burstSpread = 0.015f;
        [Tooltip("Segundos que tarda cada raíz en salir del todo.")]
        [SerializeField] float burstSeconds = 0.07f;
        [Tooltip("Segundos que siguen arriba al empezar la recuperación antes de hundirse.")]
        [SerializeField] float holdSeconds = 0.3f;
        [SerializeField] float retractSeconds = 0.5f;
        [Tooltip("Cuánto más brilla el alma de las grietas que su material: desde la isométrica las grietas son finas y la luz las ensancha.")]
        [SerializeField] float glowBoost = 1.8f;

        class Piece
        {
            public Transform T;
            public Vector3 Rest;
            public Quaternion RestRotation;
            public Vector3 RestScale;
            /// <summary>Un metro hacia abajo, en el espacio del padre.</summary>
            public Vector3 Down;
            /// <summary>Un giro alrededor de la vertical, en el espacio del padre.</summary>
            public Vector3 Up;
            /// <summary>Metros por encima del suelo: lo que tiene que bajar para esconderse.</summary>
            public float Height;
            /// <summary>0 = la más cercana a la Corteza, 1 = la más lejana.</summary>
            public float Order;
            public float Seed;
            public float Level;
        }

        readonly List<Piece> roots = new List<Piece>();
        readonly List<Piece> tips = new List<Piece>();
        Piece crack, clods, fan;
        int crackForward = 2, crackSide;
        readonly List<(Renderer renderer, int slot, Color emission, bool sweep)> glow = new List<(Renderer, int, Color, bool)>();
        MaterialPropertyBlock block;
        float crackReveal, crackGlow, clodLevel, fanReveal, fanGlow;
        bool ready;

        void Awake()
        {
            if (corteza == null) corteza = GetComponent<Corteza>();
            block = new MaterialPropertyBlock();
            Collect();
            Show(rootsMark, false);
            Show(sweepMark, false);
        }

        /// <summary>Las piezas por su nombre y su pose de reposo (la de Blender).</summary>
        void Collect()
        {
            if (ready) return;
            ready = true;
            if (rootsMark != null)
                foreach (Transform t in rootsMark.GetComponentsInChildren<Transform>(true))
                {
                    if (t.name.StartsWith("Raiz_")) roots.Add(NewPiece(t));
                    else if (t.name.StartsWith("Punta_")) tips.Add(NewPiece(t));
                    else if (t.name.StartsWith("Grieta_Raices")) crack = NewPiece(t);
                    else if (t.name.StartsWith("Terrones")) clods = NewPiece(t);
                }
            if (sweepMark != null)
                foreach (Transform t in sweepMark.GetComponentsInChildren<Transform>(true))
                    if (t.name.StartsWith("Grieta_Barrido")) fan = NewPiece(t);
            SortByDistance(roots);
            SortByDistance(tips);
            if (crack != null)
            {
                crackForward = Axis(crack.T.InverseTransformDirection(transform.forward));
                crackSide = Axis(crack.T.InverseTransformDirection(transform.right));
            }
            foreach (var (mark, sweep) in new[] { (rootsMark, false), (sweepMark, true) })
            {
                if (mark == null) continue;
                foreach (Renderer renderer in mark.GetComponentsInChildren<Renderer>(true))
                {
                    Material[] materials = renderer.sharedMaterials;
                    for (int i = 0; i < materials.Length; i++)
                        if (materials[i] != null && materials[i].name.Contains("Grieta") && materials[i].HasProperty("_EmissionColor"))
                            glow.Add((renderer, i, materials[i].GetColor("_EmissionColor"), sweep));
                }
            }
        }

        Piece NewPiece(Transform t)
        {
            Transform parent = t.parent;
            return new Piece
            {
                T = t,
                Rest = t.localPosition,
                RestRotation = t.localRotation,
                RestScale = t.localScale,
                Down = parent != null ? parent.InverseTransformVector(Vector3.down) : Vector3.down,
                Up = parent != null ? parent.InverseTransformDirection(Vector3.up).normalized : Vector3.up,
                Height = HeightAboveOrigin(t),
                Seed = Mathf.Abs(t.name.GetHashCode() % 1000) / 1000f,
            };
        }

        void SortByDistance(List<Piece> pieces)
        {
            if (pieces.Count == 0) return;
            pieces.Sort((a, b) => Forward(a).CompareTo(Forward(b)));
            for (int i = 0; i < pieces.Count; i++) pieces[i].Order = pieces.Count > 1 ? i / (pieces.Count - 1f) : 0f;
        }

        float Forward(Piece piece) => transform.InverseTransformPoint(piece.T.position).z;

        static int Axis(Vector3 v)
        {
            Vector3 a = new Vector3(Mathf.Abs(v.x), Mathf.Abs(v.y), Mathf.Abs(v.z));
            return a.x >= a.y && a.x >= a.z ? 0 : a.y >= a.z ? 1 : 2;
        }

        /// <summary>Lo más alto de la malla sobre su origen (la base, en el suelo), en metros del mundo.</summary>
        static float HeightAboveOrigin(Transform t)
        {
            var filter = t.GetComponent<MeshFilter>();
            if (filter == null || filter.sharedMesh == null) return 0.3f;
            Bounds b = filter.sharedMesh.bounds;
            float top = float.MinValue;
            for (int i = 0; i < 8; i++)
            {
                var corner = new Vector3((i & 1) == 0 ? -1f : 1f, (i & 2) == 0 ? -1f : 1f, (i & 4) == 0 ? -1f : 1f);
                top = Mathf.Max(top, t.TransformPoint(b.center + Vector3.Scale(b.extents, corner)).y);
            }
            return Mathf.Max(0.04f, top - t.position.y);
        }

        void Update()
        {
            if (corteza == null) return;
            Collect();
            Corteza.State state = corteza.Current;
            float time = corteza.StateTime;
            bool attack = state == Corteza.State.Windup || state == Corteza.State.Strike || state == Corteza.State.Recovery;
            bool sweep = corteza.CurrentPattern == Corteza.Pattern.Sweep;
            // Reiniciada o de vuelta a casa: nada en el suelo, ya.
            bool snap = state == Corteza.State.Dormant || state == Corteza.State.Returning;

            if (attack && !sweep) RootsPose(state, time);
            else Retreat(snap, roots, tips, ref crackReveal, ref crackGlow, ref clodLevel);
            if (attack && sweep) SweepPose(state, time);
            else
            {
                float none = 0f;
                Retreat(snap, null, null, ref fanReveal, ref fanGlow, ref none);
            }
            // Durante el aviso y el golpe el grupo está encendido aunque aún no se vea nada (lo buscan las autopruebas).
            bool live = state == Corteza.State.Windup || state == Corteza.State.Strike;
            Apply(live && !sweep, live && sweep);
        }

        void RootsPose(Corteza.State state, float time)
        {
            switch (state)
            {
                case Corteza.State.Windup:
                {
                    // Los brazos se clavan hacia el 40 % del aviso (Cargar f9–10): de ahí sale la grieta.
                    float u = time / Mathf.Max(0.01f, corteza.WindupDuration);
                    crackReveal = EaseOut(Smooth(0.3f, 0.72f, u));
                    crackGlow = Smooth(0.3f, 0.6f, u) * Pulse(time, u);
                    clodLevel = 0f;
                    foreach (Piece tip in tips)
                    {
                        float start = 0.42f + 0.3f * tip.Order;
                        tip.Level = Smooth(start, start + 0.14f, u) * tipPeek * (0.7f + 0.6f * tip.Seed);
                    }
                    foreach (Piece root in roots) root.Level = 0f;
                    break;
                }
                case Corteza.State.Strike:
                {
                    crackReveal = 1f;
                    crackGlow = 1.6f;
                    clodLevel = Mathf.Clamp01(time / 0.06f);
                    foreach (Piece tip in tips) tip.Level = tip.Level * Mathf.Clamp01(1f - time / 0.05f);
                    foreach (Piece root in roots)
                        root.Level = BackOut(Mathf.Clamp01((time - root.Order * burstSpread * (roots.Count - 1)) / Mathf.Max(0.01f, burstSeconds)));
                    break;
                }
                default:
                {
                    // Recuperación: arriba un momento, temblando, y se hunden; la grieta se apaga y se cierra.
                    float down = EaseIn(Smooth(holdSeconds, holdSeconds + retractSeconds, time));
                    foreach (Piece root in roots)
                        root.Level = (1f - down) * (time < holdSeconds ? 1f + 0.02f * Mathf.Sin(time * 60f + root.Seed * 6f) : 1f);
                    foreach (Piece tip in tips) tip.Level = 0f;
                    clodLevel = 1f - Smooth(0.5f, 1f, time);
                    crackGlow = 1.2f * (1f - Smooth(0f, 0.7f, time));
                    crackReveal = 1f - Smooth(0.6f, 1.1f, time);
                    break;
                }
            }
        }

        void SweepPose(Corteza.State state, float time)
        {
            switch (state)
            {
                case Corteza.State.Windup:
                {
                    float u = time / Mathf.Max(0.01f, corteza.WindupDuration);
                    fanReveal = EaseOut(Smooth(0.08f, 0.5f, u));
                    fanGlow = Smooth(0.08f, 0.45f, u) * Pulse(time, u);
                    break;
                }
                case Corteza.State.Strike:
                    fanReveal = 1f;
                    fanGlow = 1.7f - 0.5f * Mathf.Clamp01(time / Mathf.Max(0.01f, corteza.StrikeDuration));
                    break;
                default:
                    fanGlow = 1.2f * (1f - Smooth(0f, 0.45f, time));
                    fanReveal = 1f - Smooth(0.35f, 0.8f, time);
                    break;
            }
        }

        /// <summary>Fuera del ataque: todo baja deprisa (en ~0,25 s) o, con <paramref name="snap"/>, de golpe.</summary>
        void Retreat(bool snap, List<Piece> rising, List<Piece> peeking, ref float reveal, ref float light, ref float extra)
        {
            float k = snap ? 0f : Mathf.Exp(-Time.deltaTime * 12f);
            reveal = Fade(reveal * k);
            light = Fade(light * k);
            extra = Fade(extra * k);
            if (rising != null) foreach (Piece p in rising) p.Level = Fade(p.Level * k);
            if (peeking != null) foreach (Piece p in peeking) p.Level = Fade(p.Level * k);
        }

        static float Fade(float v) => v < 0.005f ? 0f : v;

        void Apply(bool rootsLive, bool sweepLive)
        {
            bool rootsOn = rootsLive || crackReveal > 0f || clodLevel > 0f;
            foreach (Piece p in roots) rootsOn |= p.Level > 0f;
            foreach (Piece p in tips) rootsOn |= p.Level > 0f;
            Show(rootsMark, rootsOn);
            Show(sweepMark, sweepLive || fanReveal > 0f);
            float now = Time.time;

            if (rootsOn)
            {
                foreach (Piece root in roots)
                {
                    bool up = root.Level > 0f;
                    if (root.T.gameObject.activeSelf != up) root.T.gameObject.SetActive(up);
                    if (!up) continue;
                    // Escondida, la punta queda 5 cm bajo el suelo; por encima de 1 sube un poco más (el golpe del brote).
                    float sink = (1f - root.Level) * (root.Height + 0.05f);
                    root.T.localPosition = root.Rest + root.Down * sink;
                    float twist = (1f - Mathf.Clamp01(root.Level)) * (root.Seed > 0.5f ? 18f : -18f);
                    root.T.localRotation = Quaternion.AngleAxis(twist, root.Up) * root.RestRotation;
                }
                foreach (Piece tip in tips)
                {
                    bool up = tip.Level > 0f;
                    if (tip.T.gameObject.activeSelf != up) tip.T.gameObject.SetActive(up);
                    if (!up) continue;
                    // Tiemblan: algo empuja desde abajo.
                    float shake = Mathf.Sin(now * 47f + tip.Seed * 20f) * 0.006f;
                    tip.T.localPosition = tip.Rest + tip.Down * (tip.Height + 0.02f - tip.Level - shake);
                    tip.T.localRotation = Quaternion.AngleAxis(Mathf.Sin(now * 31f + tip.Seed * 9f) * 6f, tip.Up) * tip.RestRotation;
                }
                if (crack != null)
                {
                    bool on = crackReveal > 0f;
                    if (crack.T.gameObject.activeSelf != on) crack.T.gameObject.SetActive(on);
                    // La grieta sale de ella (el origen) hacia el fondo de la franja y se ensancha.
                    Vector3 s = crack.RestScale;
                    s[crackForward] *= Mathf.Lerp(0.12f, 1f, crackReveal);
                    s[crackSide] *= Mathf.Lerp(0.55f, 1f, crackReveal);
                    crack.T.localScale = s;
                }
                if (clods != null)
                {
                    bool on = clodLevel > 0f;
                    if (clods.T.gameObject.activeSelf != on) clods.T.gameObject.SetActive(on);
                    clods.T.localPosition = clods.Rest + clods.Down * (0.08f * (1f - BackOut(clodLevel)));
                }
            }
            if (fan != null && (sweepLive || fanReveal > 0f))
            {
                Vector3 s = fan.RestScale * Mathf.Lerp(0.3f, 1f, fanReveal);
                int vertical = Axis(fan.T.InverseTransformDirection(Vector3.up));
                s[vertical] = fan.RestScale[vertical];
                fan.T.localScale = s;
            }
            foreach (var (renderer, slot, emission, sweep) in glow)
            {
                if (renderer == null || !renderer.gameObject.activeInHierarchy) continue;
                renderer.GetPropertyBlock(block, slot);
                block.SetColor("_EmissionColor", emission * (glowBoost * (sweep ? fanGlow : crackGlow)));
                renderer.SetPropertyBlock(block, slot);
            }
        }

        static void Show(GameObject mark, bool on)
        {
            if (mark != null && mark.activeSelf != on) mark.SetActive(on);
        }

        static float Smooth(float a, float b, float x) => Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(a, b, x));
        static float EaseOut(float x) => 1f - (1f - x) * (1f - x);
        static float EaseIn(float x) => x * x;

        /// <summary>Sale pasándose un poco y vuelve (el empujón del brote).</summary>
        static float BackOut(float x)
        {
            const float c = 1.9f;
            float y = x - 1f;
            return 1f + (c + 1f) * y * y * y + c * y * y;
        }

        /// <summary>Latido de la luz del aviso, cada vez más rápido hasta el golpe.</summary>
        static float Pulse(float time, float u) => 0.6f + 0.4f * (0.5f + 0.5f * Mathf.Sin(time * Mathf.Lerp(14f, 42f, Mathf.Clamp01(u))));
    }
}
