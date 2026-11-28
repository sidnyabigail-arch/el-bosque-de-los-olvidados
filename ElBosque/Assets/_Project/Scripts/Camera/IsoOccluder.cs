using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Grupo de geometría (tejado, fachada, copa de árbol) que la cámara ISO deja de dibujar
    /// mientras tapa al protagonista (§11.9). Conserva sombra y colisiones.
    /// No usar en paredes necesarias para leer un puzle sin dar otra lectura.
    /// Dos opciones, vacías por defecto (entonces se comporta como siempre):
    /// - <see cref="attached"/>: grupos que van unidos a este (lo que cuelga de una copa, la grieta de un tronco). Se ocultan
    ///   con él aunque no tapen, para que nada quede flotando. Uno puede ir unido a varios: se ve cuando no está oculto ninguno.
    /// - <see cref="probes"/>: si tiene alguna, solo esas colisiones (las sondas «Ocultación») lo ocultan; no las que cierran el
    ///   paso, que el gato roza al pasar por delante sin que le tapen.
    /// </summary>
    public class IsoOccluder : MonoBehaviour
    {
        [Tooltip("Grupos unidos a este: se ocultan cuando se oculta este. Uno puede ir unido a varios; se ve cuando no está oculto ninguno.")]
        [SerializeField] IsoOccluder[] attached = new IsoOccluder[0];
        [Tooltip("Si tiene alguna, solo estas colisiones (sondas «Ocultación») ocultan el grupo; las demás de la pieza, no.")]
        [SerializeField] Collider[] probes = new Collider[0];

        Renderer[] renderers;
        ShadowCastingMode[] originalModes;
        bool hidden;
        int hiddenBy;   // grupos ocultos de los que va unido

        public bool IsHidden => hidden || hiddenBy > 0;

        void Awake() => Collect();

        void Collect()
        {
            if (renderers != null) return;
            renderers = GetComponentsInChildren<Renderer>();
            originalModes = new ShadowCastingMode[renderers.Length];
            for (int i = 0; i < renderers.Length; i++) originalModes[i] = renderers[i].shadowCastingMode;
        }

        /// <summary>Para el constructor de la escena: lo que va unido a este grupo y las colisiones que lo ocultan.</summary>
        public void Configure(IsoOccluder[] attachedGroups, Collider[] probeColliders)
        {
            attached = attachedGroups ?? new IsoOccluder[0];
            probes = probeColliders ?? new Collider[0];
        }

        /// <summary>¿Oculta el grupo esta colisión cuando se cruza entre el gato y la cámara?</summary>
        public bool DetectedBy(Collider other) => probes == null || probes.Length == 0 || System.Array.IndexOf(probes, other) >= 0;

        public void SetHidden(bool value)
        {
            if (hidden == value) return;
            bool before = IsHidden;
            hidden = value;
            Apply(before);
        }

        void SetCarried(bool value)
        {
            bool before = IsHidden;
            hiddenBy = Mathf.Max(0, hiddenBy + (value ? 1 : -1));
            Apply(before);
        }

        void Apply(bool before)
        {
            bool now = IsHidden;
            if (now == before) return;
            Collect();
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] != null) renderers[i].shadowCastingMode = now ? ShadowCastingMode.ShadowsOnly : originalModes[i];
            }
            if (attached == null) return;
            foreach (IsoOccluder other in attached)
                if (other != null && other != this) other.SetCarried(now);
        }
    }
}
