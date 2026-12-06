using System;
using System.Collections.Generic;
using ElBosque.Rendering;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Cameras
{
    /// <summary>Desvanece las superficies que cubren al gato. Una copa y su madera pueden tapar por separado.</summary>
    public sealed class IsoOccluder : MonoBehaviour
    {
        [Flags]
        internal enum Part
        {
            None = 0,
            Body = 1,
            Crown = 2,
            All = Body | Crown
        }
        internal static readonly List<IsoOccluder> Groups = new(768);
        [SerializeField]
        IsoOccluder[] attached = Array.Empty<IsoOccluder>();
        [SerializeField]
        Collider[] probes = Array.Empty<Collider>();
        [SerializeField, Range(0, 1)]
        float hiddenOpacity = .3f;
        [SerializeField, Range(0, 1)] float hiddenBodyOpacity = .42f;
        [SerializeField, Min(.01f)]
        float fadeOut = .25f;
        [SerializeField, Min(.01f)]
        float fadeIn = .35f;

        sealed class Piece
        {
            public Renderer renderer;
            public Mesh mesh;
            public MeshCollider shape;
            public Material[] original, current, ghosts;
            public Part[] parts;
            public int[] triangleEnds;
            public bool split, candidate, hasBackFaces;
            public CullMode[] culling;
            public Matrix4x4 inverse;
            public Bounds bounds;
            public ShadowCastingMode shadow;
            public Part applied;
        }

        static int Opacity;
        static ShaderTagId LightMode;
        static bool shaderIdsReady;
        Piece[] pieces;
        Vector3 center;
        float radius;
        Part detected, coveringOpponent;
        // El aviso de ataque también debe distinguirse cuando coinciden varias capas de hojas y ramas.
        const float CombatOpacity = .08f;
        int carried;
        bool manuallyHidden;
        float bodyOpacity = 1, crownOpacity = 1;
        bool animating;
        Shader usedShader;
        internal bool HasCrown { get; private set; }
        public bool IsHidden => manuallyHidden || detected != Part.None || carried != 0;
        public float OpacityOfBody => bodyOpacity;
        public float OpacityOfCrown => crownOpacity;

        void Awake()
        {
            if (!shaderIdsReady)
            {
                Opacity = Shader.PropertyToID("_GhostOpacity");
                LightMode = new ShaderTagId("LightMode");
                shaderIdsReady = true;
            }
            Collect();
        }
        void OnEnable()
        {
            Groups.Add(this);
            if (IsHidden) Change(true);
        }
        void OnDisable()
        {
            Groups.Remove(this);
            SetHidden(false);
            Detected(Part.None);
            EndFade();
        }

        void Collect()
        {
            if (pieces != null) return;
            var found = new List<Piece>();
            bool tree = name.StartsWith("Árbol", StringComparison.OrdinalIgnoreCase) ||
                        name.StartsWith("Arbol", StringComparison.OrdinalIgnoreCase) ||
                        name.StartsWith("Arce", StringComparison.OrdinalIgnoreCase);
            foreach (var renderer in GetComponentsInChildren<Renderer>(true))
            {
                if (renderer.GetComponentInParent<IsoOccluder>() != this) continue;
                var mats = renderer.sharedMaterials;
                var p = new Piece { renderer = renderer,
                                    original = mats,
                                    current = (Material[])mats.Clone(),
                                    ghosts = new Material[mats.Length],
                                    parts = new Part[mats.Length],
                                    shadow = renderer.shadowCastingMode };
                for (int k = 0; k < mats.Length; k++)
                {
                    string n = mats[k] ? mats[k].name : "";
                    bool leaves = n.IndexOf("copa", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                  n.IndexOf("hoja", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                  n.IndexOf("follaje", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                  renderer is ParticleSystemRenderer;
                    p.culling ??= new CullMode[mats.Length];
                    p.culling[k] =
                        mats[k] && mats[k].HasProperty("_Cull") ? (CullMode)(int)mats[k].GetFloat("_Cull") : CullMode.Back;
                    p.hasBackFaces |= p.culling[k] != CullMode.Back;
                    p.parts[k] = tree && leaves ? Part.Crown : Part.Body;
                    HasCrown |= p.parts[k] == Part.Crown;
                }
                if (renderer is MeshRenderer && renderer.TryGetComponent<MeshFilter>(out var mf) && mf.sharedMesh)
                {
                    p.mesh = mf.sharedMesh;
                    int n = p.mesh.subMeshCount;
                    p.triangleEnds = new int[n];
                    int end = 0;
                    for (int k = 0; k < n; k++)
                    {
                        end += (int)p.mesh.GetIndexCount(k) / 3;
                        p.triangleEnds[k] = end;
                    }
                    p.split = Array.IndexOf(p.parts, Part.Crown) >= 0 && Array.IndexOf(p.parts, Part.Body) >= 0;
                }
                found.Add(p);
            }
            pieces = found.ToArray();
            UpdateBounds();
        }

        void UpdateBounds()
        {
            var b = new Bounds(transform.position, Vector3.zero);
            foreach (var piece in pieces)
                if (piece.mesh && piece.renderer) b.Encapsulate(piece.renderer.bounds);
            center = b.center;
            radius = b.extents.magnitude + .48f;
        }

        internal bool MightCover(Ray ray, float length)
        {
            if (transform.hasChanged)
            {
                UpdateBounds();
                transform.hasChanged = false;
            }
            Vector3 d = center - ray.origin;
            float t = Mathf.Clamp(Vector3.Dot(d, ray.direction), 0, length);
            return (d - ray.direction * t).sqrMagnitude <= radius * radius;
        }

        internal void Prewarm(OcclusionFader fader)
        {
            foreach (var piece in pieces)
                if (piece.mesh && !piece.shape) piece.shape = fader.Shape(piece.mesh);
        }

        internal Part Coverage(OcclusionFader fader, Ray[] rays, float[] lengths, int mask, int sampleCount)
        {
            int body = 0, crown = 0;
            // Una muestra confirma que algo sigue tapando. Para iniciar hacen falta dos.
            int needBody = (detected & Part.Body) != 0 ? 1 : 2;
            int needCrown = (detected & Part.Crown) != 0 ? 1 : 2;
            Part possible = Part.None;
            foreach (var p in pieces)
            {
                p.candidate = false;
                if (!p.mesh || !p.renderer || p.parts.Length == 0 || !p.renderer.enabled ||
                    !p.renderer.gameObject.activeInHierarchy || (mask & (1 << p.renderer.gameObject.layer)) == 0)
                    continue;
                p.bounds = p.renderer.bounds;
                var expanded = p.bounds;
                expanded.Expand(.9f);
                if (!expanded.IntersectRay(rays[0], out float near) || near > lengths[0] + .45f) continue;
                if (!p.shape) p.shape = fader.Shape(p.mesh);
                p.inverse = p.renderer.localToWorldMatrix.inverse;
                p.candidate = true;
                possible |= p.split ? Part.All : p.parts[0];
            }
            Part confirmed = Part.None;
            for (int i = 0; i < sampleCount && confirmed != possible; i++)
            {
                if (probes.Length > 0 && !ProbeHit(rays[i], lengths[i])) continue;
                Part hit = Part.None;
                foreach (var p in pieces)
                {
                    if (!p.candidate) continue;
                    Part only = p.split ? Part.All : p.parts[0];
                    if (((hit | confirmed) & only) == only || !p.bounds.IntersectRay(rays[i], out float near) ||
                        near > lengths[i])
                        continue;
                    hit |= Hits(p, rays[i], lengths[i]);
                }
                if ((hit & Part.Body) != 0 && ++body >= needBody) confirmed |= Part.Body;
                if ((hit & Part.Crown) != 0 && ++crown >= needCrown) confirmed |= Part.Crown;
            }
            return confirmed;
        }

        bool ProbeHit(Ray ray, float length)
        {
            foreach (var p in probes)
                if (p && p.enabled && (p.bounds.Contains(ray.origin) || p.Raycast(ray, out _, length))) return true;
            return false;
        }

        static Part Hits(Piece p, Ray world, float length)
        {
            var inv = p.inverse;
            var origin = inv.MultiplyPoint3x4(world.origin);
            var delta = inv.MultiplyVector(world.direction);
            float scale = delta.magnitude;
            if (scale < .00001f) return Part.None;
            var dir = delta / scale;
            float remaining = length * scale;
            Part result = CastSurfaces(p, origin, dir, remaining, scale, false, Part.None);
            if (p.hasBackFaces && (p.split ? result != Part.All : result == Part.None))
                result = CastSurfaces(p, origin + dir * remaining, -dir, remaining, scale, true, result);
            return result;
        }

        static Part CastSurfaces(Piece p, Vector3 origin, Vector3 direction, float remaining, float scale, bool backwards,
                                 Part result)
        {
            // Se recorren las capas para encontrar madera detrás de hojas. Para las
            // láminas de dos caras se comprueba también el segmento inverso, sin
            // modificar Physics.queriesHitBackfaces del juego.
            while (remaining > 0f && p.shape.Raycast(new Ray(origin, direction), out var hit, remaining))
            {
                int slot = 0;
                while (slot + 1 < p.triangleEnds.Length && hit.triangleIndex >= p.triangleEnds[slot])
                    slot++;
                slot = Mathf.Min(slot, p.parts.Length - 1);
                if (backwards ? p.culling[slot] != CullMode.Back : p.culling[slot] != CullMode.Front)
                {
                    result |= p.parts[slot];
                    if (!p.split || result == Part.All) break;
                }
                float step = hit.distance + Mathf.Max(.0001f, .001f * scale);
                origin += direction * step;
                remaining -= step;
            }
            return result;
        }

        public void Configure(IsoOccluder[] attachedGroups, Collider[] probeColliders)
        {
            attached = attachedGroups ?? Array.Empty<IsoOccluder>();
            probes = probeColliders ?? Array.Empty<Collider>();
        }
        public bool DetectedBy(Collider other) => probes.Length == 0 || Array.IndexOf(probes, other) >= 0;
        public void SetHidden(bool value)
        {
            if (manuallyHidden == value) return;
            bool before = IsHidden;
            manuallyHidden = value;
            Change(before);
        }

        internal void Detected(Part value, Part opponent = Part.None)
        {
            if (detected == value && coveringOpponent == opponent) return;
            bool before = IsHidden;
            detected = value;
            coveringOpponent = opponent;
            Change(before);
        }
        void Carry(bool value)
        {
            bool before = IsHidden;
            carried = Mathf.Max(0, carried + (value ? 1 : -1));
            Change(before);
        }
        void Change(bool before)
        {
            if (before != IsHidden)
                foreach (var item in attached)
                    if (item && item != this) item.Carry(IsHidden);
            if (isActiveAndEnabled && !animating)
            {
                animating = true;
                GhostFeature.Moving.Add(this);
            }
        }

        internal bool Advance(float dt)
        {
            var target = manuallyHidden || carried > 0 ? Part.All : detected;
            float Next(float value, Part part)
            {
                bool hidden = (target & part) != 0;
                float opacity = part == Part.Body ? hiddenBodyOpacity : hiddenOpacity;
                if ((coveringOpponent & part) != 0) opacity = Mathf.Min(opacity, CombatOpacity);
                return Mathf.MoveTowards(value, hidden ? opacity : 1f,
                                         dt * (1f - opacity) / Mathf.Max(.01f, hidden ? fadeOut : fadeIn));
            }
            float body = Next(bodyOpacity, Part.Body), crown = Next(crownOpacity, Part.Crown);
            if (body != bodyOpacity || crown != crownOpacity || usedShader != GhostFeature.SurfaceShader)
            {
                bodyOpacity = body;
                crownOpacity = crown;
                ApplyMaterials();
            }
            // El pase también necesita el grupo cuando ya alcanzó la opacidad de reposo.
            // Con dt=0 puede seguir a 1 y tener ya una detección pendiente.
            if (target != Part.None || bodyOpacity < 1 || crownOpacity < 1) return true;
            animating = false;
            return false;
        }

        void ApplyMaterials()
        {
            var shader = GhostFeature.SurfaceShader;
            bool featureChanged = usedShader != shader;
            usedShader = shader;
            Part faded = (bodyOpacity < 1 ? Part.Body : 0) | (crownOpacity < 1 ? Part.Crown : 0);
            foreach (var p in pieces)
            {
                if (!p.renderer) continue;
                if (!shader || !(p.renderer is MeshRenderer))
                {
                    if (featureChanged && p.applied != Part.None)
                    {
                        p.renderer.sharedMaterials = p.original;
                        p.applied = Part.None;
                    }
                    // Sin feature activa, una malla compartida de tronco y hojas usa
                    // la ocultación clásica del grupo entero cuando tapa cualquiera.
                    bool off = p.split ? faded != Part.None : p.parts.Length > 0 && (faded & p.parts[0]) != 0;
                    p.renderer.shadowCastingMode = off ? ShadowCastingMode.ShadowsOnly : p.shadow;
                    continue;
                }
                if (featureChanged) p.renderer.shadowCastingMode = p.shadow;
                bool changed = featureChanged || p.applied != faded;
                if (!changed && faded == Part.None) continue;
                for (int k = 0; k < p.original.Length; k++)
                {
                    var source = p.original[k];
                    if (!source) continue;
                    if ((p.parts[k] & faded) == 0)
                    {
                        p.current[k] = source;
                        continue;
                    }
                    if (!p.ghosts[k])
                    {
                        var clone = new Material(source) { hideFlags = HideFlags.DontSave };
                        if (source.FindPass("Dibujo") >= 0)
                        {
                            clone.shader = shader;
                            clone.CopyMatchingPropertiesFromMaterial(source);
                        }
                        else
                        {
                            // Un material propio de otra región conserva únicamente su ShadowCaster.
                            for (int pass = 0; pass < source.passCount; pass++)
                            {
                                string mode = source.shader.FindPassTagValue(pass, LightMode).name;
                                if (mode != "ShadowCaster")
                                    clone.SetShaderPassEnabled(string.IsNullOrEmpty(mode) ? "SRPDefaultUnlit" : mode, false);
                            }
                        }
                        p.ghosts[k] = clone;
                    }
                    var ghost = p.ghosts[k];
                    if (ghost.shader == shader)
                        ghost.SetFloat(Opacity, p.parts[k] == Part.Crown ? crownOpacity : bodyOpacity);
                    p.current[k] = ghost;
                }
                if (changed) p.renderer.sharedMaterials = p.current;
                p.applied = faded;
            }
        }

        internal void EndFade()
        {
            if (!animating) return;
            GhostFeature.Moving.Remove(this);
            animating = false;
            crownOpacity = bodyOpacity = 1;
            ApplyMaterials();
        }

        void OnDestroy()
        {
            if (pieces == null) return;
            foreach (var p in pieces)
                foreach (var m in p.ghosts)
                    if (m) Destroy(m);
        }
    }
}
