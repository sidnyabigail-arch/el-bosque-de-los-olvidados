using ElBosque.Resonance;
using ElBosque.Vfx;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Combat
{
    /// <summary>Ligaduras del sello sujetas al pecho: dos en el ensayo de Sandbox y tres en la campaña (una por testimonio).
    /// Cada apertura admite un zarpazo y un pulso.</summary>
    public sealed class SelloDelConservador : MonoBehaviour, IDamageable, IResonant
    {
        static readonly int ColorBase = Shader.PropertyToID("_BaseColor");
        static readonly int Emision = Shader.PropertyToID("_EmissionColor");
        static readonly Color Guardia = new Color(.46f, .21f, .57f);
        static readonly Color Expuesto = new Color(1f, .68f, .22f);
        static readonly Color Resuena = new Color(.54f, 1f, .93f);

        LineRenderer[] ligaduras = new LineRenderer[0];
        MaterialPropertyBlock propiedades;
        Transform medallon;
        bool activo;
        bool abierto;
        bool usada;

        public int Nudos { get; private set; } = 2;
        public int NudosRotos { get; private set; }
        public bool Cortado { get; private set; }
        public bool IsAlive => activo && abierto && !usada && !Cortado && NudosRotos < Nudos;

        public void Configurar(Animator figura, Material material, int nudos = 2)
        {
            if (medallon) return;
            Nudos = Mathf.Clamp(nudos, 1, 3);
            ligaduras = new LineRenderer[Nudos];
            var piel = figura.GetComponentInChildren<SkinnedMeshRenderer>(true);
            Transform torso = null;
            foreach (Transform hueso in piel.bones)
                if (hueso && hueso.name == "Torso") { torso = hueso; break; }
            if (!torso) throw new System.InvalidOperationException("El Conservador necesita el hueso Torso para sujetar el sello.");

            // Medida sobre la figura de 3,4 m en reposo. Mantener el espacio mundo al vincular al esqueleto
            // conserva los metros y los ejes aunque el FBX importe sus huesos con una escala de centímetros.
            medallon = new GameObject("Ligaduras del medallón").transform;
            medallon.SetPositionAndRotation(figura.transform.TransformPoint(new Vector3(0f, 2.13f, .31f)), figura.transform.rotation);
            medallon.SetParent(torso, true);
            propiedades = new MaterialPropertyBlock();
            for (int i = 0; i < Nudos; i++)
            {
                var go = new GameObject(Nudos == 3 && i == 1 ? "Ligadura central" : i == 0 ? "Ligadura izquierda" : "Ligadura derecha");
                go.transform.SetParent(medallon, false);
                var hilo = go.AddComponent<LineRenderer>();
                hilo.sharedMaterial = material;
                hilo.useWorldSpace = false;
                hilo.alignment = LineAlignment.View;
                hilo.numCapVertices = 3;
                hilo.numCornerVertices = 3;
                hilo.shadowCastingMode = ShadowCastingMode.Off;
                hilo.receiveShadows = false;
                hilo.positionCount = 11;
                ligaduras[i] = hilo;
            }
            Actualizar();
        }

        void OnEnable()
        {
            Resonants.Register(this);
            Actualizar();
        }
        void OnDisable()
        {
            Resonants.Unregister(this);
            Cerrar();
            if (medallon) medallon.gameObject.SetActive(false);
        }

        void OnDestroy()
        {
            if (medallon) Destroy(medallon.gameObject);
        }

        public void Reiniciar()
        {
            activo = false;
            NudosRotos = 0;
            Cerrar();
        }

        public void Activar()
        {
            if (activo) return;
            activo = true;
            Cerrar();
        }

        public void Abrir()
        {
            if (!activo || abierto || NudosRotos == Nudos) return;
            abierto = true;
            usada = false;
            Cortado = false;
            Actualizar();
        }

        public void Cerrar()
        {
            abierto = false;
            usada = false;
            Cortado = false;
            Actualizar();
        }

        public void TakeHit(Hit hit)
        {
            if (!IsAlive || hit.Amount <= 0 || !hit.Source || !hit.Source.TryGetComponent<CatCombat>(out _)) return;
            Cortado = true;
            Actualizar();
            Vfx.Vfx.Play(VfxKey.GolpeLigero, medallon.position, hit.Direction, .75f);
        }

        public float ResonanceDistance(Vector3 origen) =>
            activo && abierto && Cortado && !usada && medallon
                ? Vector3.Distance(origen, medallon.position) : float.PositiveInfinity;

        public void Resonate(ResonancePulse pulso)
        {
            if (!pulso || !activo || !abierto || !Cortado || usada) return;
            NudosRotos++;
            Cortado = false;
            usada = true;
            Actualizar();
            Vfx.Vfx.Play(VfxKey.Recoger, medallon.position, Vector3.up, 1.15f);
        }

        void Actualizar()
        {
            if (!medallon) return;
            medallon.gameObject.SetActive(activo && NudosRotos < Nudos && isActiveAndEnabled);
            if (!medallon.gameObject.activeSelf) return;
            for (int i = 0; i < Nudos; i++)
            {
                var hilo = ligaduras[i];
                hilo.enabled = i >= NudosRotos;
                if (!hilo.enabled) continue;
                bool siguiente = i == NudosRotos && abierto && !usada;
                bool suelto = siguiente && Cortado;
                var color = suelto ? Resuena : siguiente ? Expuesto : Guardia;
                propiedades.SetColor(ColorBase, color);
                propiedades.SetColor(Emision, color * (siguiente ? .75f : .18f));
                hilo.SetPropertyBlock(propiedades);
                hilo.widthMultiplier = siguiente ? .064f : .039f;
                Trazar(hilo, Nudos == 3 ? i - 1f : i == 0 ? -1f : 1f, suelto);
            }
        }

        static void Trazar(LineRenderer hilo, float lado, bool suelto)
        {
            if (lado == 0f)
            {
                // Tercera ligadura (campaña): un lazo que sube por el centro de la coraza, entre las otras dos.
                float baja = suelto ? -.27f : 0f;
                Vector3[] lazo = {
                    new Vector3(0f, .025f + baja, .06f), new Vector3(.05f, .12f + baja * .5f, .10f), new Vector3(.10f, .24f, .08f),
                    new Vector3(.07f, .35f, .03f), new Vector3(0f, .40f, -.01f), new Vector3(-.07f, .35f, .03f),
                    new Vector3(-.10f, .24f, .08f), new Vector3(-.05f, .12f, .10f), new Vector3(0f, .07f, .07f),
                    new Vector3(0f, .03f, -.18f), new Vector3(0f, .02f, -.40f)
                };
                for (int i = 0; i < lazo.Length; i++) hilo.SetPosition(i, lazo[i]);
                return;
            }
            // Dos lazos sobre la coraza. Al soltarse el extremo interior cae y deja un hueco sobre el sello.
            float caida = suelto ? -.29f : 0f;
            hilo.SetPosition(0, new Vector3((suelto ? .28f : .045f) * lado, .025f + caida, .055f));
            hilo.SetPosition(1, new Vector3(.22f * lado, -.08f + caida * .57f, .10f));
            hilo.SetPosition(2, new Vector3(.39f * lado, -.035f + caida * .25f, .09f));
            hilo.SetPosition(3, new Vector3(.48f * lado, .06f, .035f));
            hilo.SetPosition(4, new Vector3(.59f * lado, .20f, -.02f));
            hilo.SetPosition(5, new Vector3(.71f * lado, .09f, -.09f));
            hilo.SetPosition(6, new Vector3(.61f * lado, -.09f, -.035f));
            hilo.SetPosition(7, new Vector3(.48f * lado, .06f, .035f));
            hilo.SetPosition(8, new Vector3(.52f * lado, .22f, -.10f));
            hilo.SetPosition(9, new Vector3(.46f * lado, .30f, -.23f));
            hilo.SetPosition(10, new Vector3(.34f * lado, .32f, -.43f));
        }
    }
}
