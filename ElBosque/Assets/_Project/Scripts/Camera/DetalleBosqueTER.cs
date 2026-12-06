using System;
using UnityEngine;

namespace ElBosque.Cameras
{
    /// <summary>El director activa las mallas con niveles de detalle al entrar en TER. ISO e INS conservan los modelos de la escena.</summary>
    public sealed class DetalleBosqueTER : MonoBehaviour
    {
        [Serializable]
        public struct Especie
        {
            public Mesh original, conDetalle;
            public MeshFilter[] ejemplares;
        }

        [SerializeField] Especie[] especies = Array.Empty<Especie>();
        // En el sendero los árboles dibujan el horizonte. En interiores basta el alcance de la habitación.
        public const float ObjetosExterior = 65f, DecoradoExterior = 32f;
        public const float FondoInterior = 39f, DecoradoInterior = 17f, Sombras = 19f;
        bool aplicado;
        public void Configurar(Especie[] grupos) => especies = grupos;

        public void Aplicar(bool terceraPersona)
        {
            if (terceraPersona == aplicado) return;
            aplicado = terceraPersona;
            foreach (Especie especie in especies)
                foreach (MeshFilter filtro in especie.ejemplares)
                    if (filtro) filtro.sharedMesh = terceraPersona ? especie.conDetalle : especie.original;
        }

        void OnDisable() => Aplicar(false);
    }
}
