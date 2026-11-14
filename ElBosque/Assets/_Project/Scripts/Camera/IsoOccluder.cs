using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Cameras
{
    /// <summary>
    /// Grupo de geometría (tejado, fachada, copa de árbol) que la cámara ISO deja de dibujar
    /// mientras tapa al protagonista (§11.9). Conserva sombra y colisiones.
    /// No usar en paredes necesarias para leer un puzle sin dar otra lectura.
    /// </summary>
    public class IsoOccluder : MonoBehaviour
    {
        Renderer[] renderers;
        ShadowCastingMode[] originalModes;
        bool hidden;

        void Awake()
        {
            renderers = GetComponentsInChildren<Renderer>();
            originalModes = new ShadowCastingMode[renderers.Length];
            for (int i = 0; i < renderers.Length; i++) originalModes[i] = renderers[i].shadowCastingMode;
        }

        public void SetHidden(bool value)
        {
            if (hidden == value) return;
            hidden = value;
            for (int i = 0; i < renderers.Length; i++)
            {
                renderers[i].shadowCastingMode = value ? ShadowCastingMode.ShadowsOnly : originalModes[i];
            }
        }
    }
}
