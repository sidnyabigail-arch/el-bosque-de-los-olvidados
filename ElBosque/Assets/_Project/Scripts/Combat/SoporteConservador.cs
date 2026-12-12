using System;
using ElBosque.Resonance;
using ElBosque.Vfx;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>Conducto y cristal de C13.01. Un zarpazo deja expuesto el cristal para la campanilla.</summary>
    public sealed class SoporteConservador : MonoBehaviour, IDamageable, IResonant
    {
        [SerializeField] BoxCollider conducto;
        [SerializeField] GameObject cristalRoto;
        [SerializeField] GameObject cristalEntero;
        [SerializeField] GameObject glifoExpuesto;
        [SerializeField] GameObject raizDeBloqueo;

        bool enCombate;
        bool marcado;
        bool abierto;
        float bloqueoHasta;

        public bool ConductoRoto { get; private set; }
        public bool Restaurado { get; private set; }
        public bool Bloqueado => bloqueoHasta > Time.time;
        public bool IsAlive => enCombate && abierto && !ConductoRoto;
        public Vector3 PuntoDeGolpe => conducto.transform.TransformPoint(conducto.center);
        public Vector3 PuntoDePulso => transform.position + Vector3.up * 0.45f;
        public event Action Restauracion;
        /// <summary>En la campaña, el testimonio que alcanza el núcleo por este soporte (C13.01). Vacío en el ensayo.</summary>
        public string Testimonio => testimonio;
        [SerializeField] string testimonio;

        public void Configurar(BoxCollider conductoGolpeable, GameObject roto, GameObject entero, GameObject glifo, GameObject raiz)
        {
            conducto = conductoGolpeable;
            cristalRoto = roto;
            cristalEntero = entero;
            glifoExpuesto = glifo;
            raizDeBloqueo = raiz;
            Reiniciar(false);
        }

        public void Reiniciar(bool enCombate)
        {
            this.enCombate = enCombate;
            marcado = abierto = false;
            ConductoRoto = false;
            Restaurado = false;
            bloqueoHasta = 0f;
            ActualizarVisuales();
        }

        /// <summary>
        /// Un soporte que ya quedó estable en la campaña: entero y sin aviso. Dentro del combate (un reintento) o fuera de él
        /// (al salir del anillo, al cargar o con el pacto restaurado).
        /// </summary>
        public void ConservarRestaurado(bool enCombate = true)
        {
            this.enCombate = enCombate;
            marcado = abierto = false;
            ConductoRoto = true;
            Restaurado = true;
            bloqueoHasta = 0f;
            ActualizarVisuales();
        }

        public void Proteger(bool esObjetivo, bool permiteGolpe)
        {
            marcado = esObjetivo;
            abierto = esObjetivo && permiteGolpe;
            ActualizarVisuales();
        }

        void OnEnable() => Resonants.Register(this);
        void OnDisable() => Resonants.Unregister(this);

        void Update()
        {
            if (bloqueoHasta <= 0f || Bloqueado) return;
            bloqueoHasta = 0f;
            ActualizarVisuales();
        }

        public void TakeHit(Hit hit)
        {
            if (!IsAlive || hit.Amount <= 0 || !hit.Source || !hit.Source.TryGetComponent<CatCombat>(out _)) return;
            ConductoRoto = true;
            ActualizarVisuales();
            Vfx.Vfx.Play(VfxKey.CortezaAstillas, hit.HasPoint ? hit.Point : PuntoDeGolpe, hit.Direction, 0.85f);
        }

        public float ResonanceDistance(Vector3 origen)
        {
            if (!enCombate || !abierto || !ConductoRoto || Restaurado || Bloqueado) return float.PositiveInfinity;
            return Vector3.Distance(origen, PuntoDePulso);
        }

        public void Resonate(ResonancePulse pulse)
        {
            // ResonancePulse ya filtró por distancia desde el origen de la onda.
            if (!pulse || !enCombate || !abierto || !ConductoRoto || Restaurado || Bloqueado) return;
            Restaurado = true;
            ActualizarVisuales();
            Vfx.Vfx.Play(VfxKey.Recoger, PuntoDePulso, Vector3.up);
            Restauracion?.Invoke();
        }

        public void BloquearTemporalmente(float segundos)
        {
            if (!enCombate || !abierto || !ConductoRoto || Restaurado || Bloqueado || segundos <= 0f) return;
            bloqueoHasta = Time.time + segundos;
            ActualizarVisuales();
        }

        void ActualizarVisuales()
        {
            conducto.enabled = IsAlive;
            conducto.gameObject.SetActive(!ConductoRoto);
            cristalRoto.SetActive(!Restaurado);
            cristalEntero.SetActive(Restaurado);
            glifoExpuesto.SetActive(marcado && !Restaurado);
            raizDeBloqueo.SetActive(enCombate && !Restaurado && (!abierto || Bloqueado));
        }
    }
}
