using System;
using UnityEngine;
using ElBosque.Vfx;

namespace ElBosque.Lighting
{
    public sealed partial class LuzRegional
    {
        [SerializeField] Renderer[] vidriosFarol = Array.Empty<Renderer>();
        [SerializeField] int[] materialDelVidrio = Array.Empty<int>();
        [SerializeField] Light[] otrasLuces = Array.Empty<Light>();

        [SerializeField] Light[] farolesAdicionales = Array.Empty<Light>();
        [Serializable] public struct Acento
        {
            public Light luz;
            public float intensidad, alcance;
            public Color color;
        }
        [SerializeField] Acento[] acentos = Array.Empty<Acento>();
        Acento[] baseAcentos, baseFaroles, baseVentanas;
        bool[] activasBase, acentosBase;
        MaterialPropertyBlock[] vidriosBase;
        Light[] faroles;
        Light[] lucesConSombraPropia;
        LightShadows[] sombrasPropias;

        // Las mechas de misión mantienen sus interruptores. Sólo se arbitra su sombra con la del farol cercano.
        void SombrasInteriores(bool hayFarol)
        {
            int elegida = -1;
            float distancia = float.PositiveInfinity;
            if (!hayFarol && Nivel == Calidad.Alta && gato)
                for (int i = 0; i < lucesConSombraPropia.Length; i++)
                {
                    Light l = lucesConSombraPropia[i];
                    if (!l || !l.isActiveAndEnabled) continue;
                    float d = (l.transform.position - gato.position).sqrMagnitude;
                    if (d > l.range * l.range || d >= distancia) continue;
                    distancia = d; elegida = i;
                }
            for (int i = 0; i < lucesConSombraPropia.Length; i++)
            {
                Light l = lucesConSombraPropia[i];
                LightShadows deseada = i == elegida ? sombrasPropias[i] : LightShadows.None;
                if (l && l.shadows != deseada) l.shadows = deseada;
            }
        }


        public void ConfigurarAcentos(Acento[] fuentes) => acentos = fuentes;

        static Acento LeerBase(Light luz) => new Acento { luz = luz, intensidad = luz.intensity, alcance = luz.range, color = luz.color };
        static void Cambiar(Acento a)
        {
            a.luz.intensity = a.intensidad;
            a.luz.range = a.alcance;
            a.luz.color = a.color;
        }
        void GuardarAcentos()
        {
            baseAcentos = new Acento[acentos.Length];
            acentosBase = new bool[acentos.Length];
            for (int i = 0; i < acentos.Length; i++)
            {
                Light l = acentos[i].luz;
                if (!l) continue;
                baseAcentos[i] = LeerBase(l);
                acentosBase[i] = l.enabled;
            }
        }
        void AplicarAcentos(bool activos)
        {
            if (baseAcentos == null) return;
            for (int i = 0; i < acentos.Length; i++)
            {
                Light l = acentos[i].luz;
                if (!l) continue;
                Cambiar(activos ? acentos[i] : baseAcentos[i]);
                if (l.transform.parent == transform) l.enabled = activos || acentosBase[i];
            }
        }
        void AplicarAcentosDeNoche(float noche)
        {
            foreach (Acento a in acentos)
            {
                if (!a.luz) continue;
                a.luz.enabled = noche > .001f;
                if (a.luz.enabled) a.luz.intensity = a.intensidad * noche;
            }
        }

        void RestituirVidrios()
        {
            if (vidriosBase == null) return;
            for (int i = 0; i < lucesConSombraPropia.Length; i++)
                if (lucesConSombraPropia[i]) lucesConSombraPropia[i].shadows = sombrasPropias[i];
            for (int i = 0; i < vidriosFarol.Length; i++)
                if (vidriosFarol[i]) vidriosFarol[i].SetPropertyBlock(vidriosBase[i], materialDelVidrio[i]);
            for (int i = 0; i < ventanas.Length; i++)
                if (ventanas[i]) Cambiar(baseVentanas[i]);
            ultimoPesoVidrio = -1f;
        }

        static readonly int ColorVidrio = Shader.PropertyToID("_BaseColor");
        static readonly int EmisionVidrio = Shader.PropertyToID("_EmissionColor");
        const int MaximoLocales = 32;
        readonly int[] elegidas = new int[MaximoLocales];
        readonly float[] prioridades = new float[MaximoLocales];
        bool[] localesVisibles;
        float[] fundidos;
        int seleccionadas, cupoAnterior = -1;
        Vector3 centroVisible, centroGato;
        MaterialPropertyBlock bloqueDeVidrio;
        float ultimoPesoVidrio = -1f;

        public void ConfigurarVidrios(Renderer[] vidrios, int[] materiales, Light[] otras, Light[] adicionales)
        {
            vidriosFarol = vidrios;
            materialDelVidrio = materiales;
            otrasLuces = otras;
            farolesAdicionales = adicionales;
        }

        void PrepararSeleccion()
        {
            lucesConSombraPropia = Array.FindAll(otrasLuces, l => l && l.shadows != LightShadows.None);
            sombrasPropias = Array.ConvertAll(lucesConSombraPropia, l => l.shadows);
            faroles = new Light[dia.Faroles.Count + farolesAdicionales.Length];
            for (int i = 0; i < dia.Faroles.Count; i++) faroles[i] = dia.Faroles[i];
            Array.Copy(farolesAdicionales, 0, faroles, dia.Faroles.Count, farolesAdicionales.Length);
            activasBase = new bool[faroles.Length];
            baseFaroles = new Acento[faroles.Length];
            for (int i = 0; i < faroles.Length; i++)
            {
                if (!faroles[i]) continue;
                baseFaroles[i] = LeerBase(faroles[i]);
                activasBase[i] = faroles[i].enabled;
            }
            baseVentanas = new Acento[ventanas.Length];
            for (int i = 0; i < ventanas.Length; i++)
                if (ventanas[i]) baseVentanas[i] = LeerBase(ventanas[i]);
            vidriosBase = new MaterialPropertyBlock[vidriosFarol.Length];
            for (int i = 0; i < vidriosFarol.Length; i++)
            {
                if (!vidriosFarol[i]) continue;
                var b = new MaterialPropertyBlock();
                vidriosFarol[i].GetPropertyBlock(b, materialDelVidrio[i]);
                if (!b.isEmpty) vidriosBase[i] = b;
            }
            localesVisibles = new bool[faroles.Length + ventanas.Length];
            fundidos = new float[localesVisibles.Length];
            bloqueDeVidrio = new MaterialPropertyBlock();
            PrepararMechas();
        }

        void ActualizarVidrios(float noche)
        {
            if (noche == ultimoPesoVidrio || bloqueDeVidrio == null) return;
            ultimoPesoVidrio = noche;
            Color baseVidrio = Color.Lerp(new Color(.45f,.40f,.29f), new Color(1f,.81f,.52f), noche);
            Color emision = new Color(1.28f,.63f,.20f) * noche;
            for (int i = 0; i < vidriosFarol.Length; i++)
            {
                var r = vidriosFarol[i];
                if (!r) continue;
                int material = materialDelVidrio[i];
                r.GetPropertyBlock(bloqueDeVidrio, material);
                bloqueDeVidrio.SetColor(ColorVidrio, baseVidrio);
                bloqueDeVidrio.SetColor(EmisionVidrio, emision);
                r.SetPropertyBlock(bloqueDeVidrio, material);
            }
        }

        // Las mechas siguen visibles incluso cuando la luz de suelo ha cedido su puesto.
        // Dos discos por mecha y hasta ocho motas de Pip en una única capa del atlas de VFX.
        const int MaximoMechas = 64;
        ParticleSystem mechas;
        ParticleSystem.Particle[] discos;
        int usados;

        void PrepararMechas()
        {
            LocalizarFarolDeMano();
            if (faroles.Length == 0 && !farolPip) return;
            int capacidad = 2 * Mathf.Min(faroles.Length, MaximoMechas) + 2 + MaximoMotas;
            discos = new ParticleSystem.Particle[capacidad];
            var b = new VfxLibrary.Builder(VfxKey.Recoger, transform, VfxAssets.Shared);
            mechas = b.Layer("Mechas y rastro de Pip", true, VfxShape.Disco, 1f, capacidad);
            mechas.transform.parent.name = "Resplandor de los faroles";
            // El sesgo sólo adelanta la profundidad del dibujo hasta la cara del cristal.
            // El sombreador conserva ZTest LEqual, por lo que una pared sigue tapando la luz.
            b.Look(mechas, AnimationCurve.Linear(0f, 0f, 1f, 0f), 1f, 0f, .96f, .22f);
            var principal = mechas.main;
            principal.loop = true;
            principal.scalingMode = ParticleSystemScalingMode.Shape;
        }

        void Disco(Vector3 centro, float diametro, Color color)
        {
            if (usados >= discos.Length) return;
            discos[usados++] = new ParticleSystem.Particle
            {
                position = centro, startSize = diametro, startColor = color,
                startLifetime = 1f, remainingLifetime = 1f, randomSeed = 1
            };
        }

        void DibujarMechas(float noche, float escolta, bool reducido, float dt)
        {
            if (!mechas) return;
            usados = 0;
            DibujarFarolDeMano(noche, reducido, dt);
            for (int i = 0; i < faroles.Length; i++)
            {
                Light l = faroles[i];
                if (!l || !l.gameObject.activeInHierarchy) continue;
                Vector3 p = l.transform.position;
                float distancia = DistanciaLocal(p);
                if (distancia >= 54f) continue;
                float peso = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(54f, 32f, distancia)) * noche * escolta;
                if (Nivel != Calidad.Baja) Disco(p, .96f, new Color(1f, .47f, .12f, .21f * peso));
                Disco(p, .35f, new Color(1f, .84f, .49f, .87f * peso));
            }
            if (usados == 0)
            {
                if (mechas.isPlaying) mechas.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
                return;
            }
            if (!mechas.isPlaying) mechas.Play(false);
            mechas.SetParticles(discos, usados);
        }

        void ApagarMechas()
        {
            LimpiarEstela();
            AjustarLuzDeMano(0f);
            if (mechas) mechas.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
            if (fundidos != null) Array.Clear(fundidos, 0, fundidos.Length);
            proximaVisibilidad = 0f;
        }

        const float AlcanceSombraFarol = 5.8f;

        void ActualizarMezclaFarol(float dt)
        {
            // Para pasar el único foco entre dos postes, el primero se apaga antes de moverlo.
            if (mezclaSombraFarol == 0f) farolConSombra = siguienteFarolConSombra;
            if (farolConSombra < 0) return;
            Light farol = faroles[farolConSombra];
            float objetivo = 0f;
            if (farolConSombra == siguienteFarolConSombra && farol && gato)
            {
                float distancia = Vector3.Distance(farol.transform.position, gato.position);
                float proximidad = Mathf.InverseLerp(AlcanceSombraFarol, 4f, distancia);
                objetivo = Mathf.SmoothStep(0f, 1f, proximidad);
            }
            mezclaSombraFarol = Mathf.MoveTowards(mezclaSombraFarol, objetivo, dt * 4f);
            if (mezclaSombraFarol == 0f) farolConSombra = -1;
        }

        int CupoDisponible()
        {
            int cupo = MaximoLocales - (Nivel == Calidad.Alta && gato ? 1 : 0);
            foreach (Light otra in otrasLuces) if (otra && otra.isActiveAndEnabled) cupo--;
            return Mathf.Max(0, cupo);
        }

        // En una inspección la cámara puede apartarse del gato. Se mantienen los dos centros.
        float DistanciaLocal(Vector3 posicion)
        {
            float d = (posicion - centroVisible).sqrMagnitude;
            if (gato) d = Mathf.Min(d, (posicion - centroGato).sqrMagnitude);
            return Mathf.Sqrt(d);
        }

        void ActualizarCentroVisible()
        {
            if (!vista || !vista.isActiveAndEnabled) vista = Camera.main;
            centroGato = gato ? gato.position : transform.position;
            centroVisible = centroGato;
            if (vista)
            {
                // Mantiene la selección centrada en lo que muestra la cámara durante el diario y las inspecciones.
                Ray rayo = vista.ViewportPointToRay(new Vector3(.5f,.5f,0f));
                if (new Plane(Vector3.up, centroGato).Raycast(rayo, out float distancia) && distancia < 75f)
                    centroVisible = rayo.GetPoint(distancia);
            }
        }

        static float PesoLocal(bool farol, float distancia) =>
            farol ? Mathf.InverseLerp(40f, 22f, distancia) : Mathf.InverseLerp(30f, 17f, distancia);

        void SeleccionarLocales(int cupo)
        {
            proximaVisibilidad = Time.unscaledTime + .12f;
            cupoAnterior = cupo;
            if (vista) GeometryUtility.CalculateFrustumPlanes(vista, planos);
            Array.Clear(localesVisibles, 0, localesVisibles.Length);
            bool sombra = Nivel == Calidad.Alta && gato;
            int n = 0, candidatoSombra = -1;
            float masCerca = AlcanceSombraFarol * AlcanceSombraFarol;
            int limite = localesVisibles.Length;
            for (int i = 0; i < limite; i++)
            {
                bool farol = i < intensidades.Length;
                int ventana = i - intensidades.Length;
                Light l = farol ? faroles[i] : ventanas[ventana];
                if (!l || !l.gameObject.activeInHierarchy || (!farol && (!fachadas[ventana] || !fachadas[ventana].gameObject.activeInHierarchy))) continue;
                Vector3 p = l.transform.position;
                float distancia = DistanciaLocal(p);
                // La luz ya llega al máximo antes de entrar en plano. El margen extra al salir evita
                // que un paneo corto cambie de dueño una y otra vez el último puesto disponible.
                bool retenida = fundidos[i] > 0f;
                float margen = l.range + (retenida ? 8f : 5f);
                bool visible = true;
                if (vista)
                    foreach (Plane plano in planos)
                        if (plano.GetDistanceToPoint(p) < -margen) { visible = false; break; }
                if (!visible) continue;
                if (PesoLocal(farol, distancia) <= 0f) continue;
                float prioridad = distancia * distancia * (farol ? .66f : 1f) * (retenida ? .86f : 1f);
                int k = n;
                while (k > 0 && prioridades[k - 1] > prioridad) k--;
                if (k >= cupo) continue;
                if (n < cupo) n++;
                for (int j = n - 1; j > k; j--)
                { prioridades[j] = prioridades[j - 1]; elegidas[j] = elegidas[j - 1]; }
                prioridades[k] = prioridad;
                elegidas[k] = i;
                if (farol && sombra)
                {
                    float d = (p - gato.position).sqrMagnitude;
                    if (i == farolConSombra) d *= .82f;
                    if (d < masCerca) { masCerca = d; candidatoSombra = i; }
                }
            }
            seleccionadas = n;
            for (int i = 0; i < n; i++) localesVisibles[elegidas[i]] = true;
            siguienteFarolConSombra = candidatoSombra >= 0 && localesVisibles[candidatoSombra] ? candidatoSombra : -1;
        }

        // Un puesto sigue ocupado mientras se apaga. El relevo espera a que quede libre,
        // también cuando se invierte la marcha a mitad del fundido.
        bool FundirLocales(int cupo, float dt, bool inmediato)
        {
            float paso = dt / .36f;
            bool cambio = false;
            int ocupados = 0;
            for (int i = 0; i < fundidos.Length; i++)
            {
                if (fundidos[i] <= 0f) continue;
                if (!localesVisibles[i])
                {
                    fundidos[i] = inmediato ? 0f : Mathf.MoveTowards(fundidos[i], 0f, paso);
                    cambio = true;
                }
                if (fundidos[i] > 0f) ocupados++;
            }
            // Si una mecha de misión acaba de encenderse, ceder primero los puestos de salida.
            // La selección ya se recalculó con el nuevo cupo, por lo que siempre son suficientes.
            for (int i = 0; ocupados > cupo && i < fundidos.Length; i++)
                if (!localesVisibles[i] && fundidos[i] > 0f)
                {
                    fundidos[i] = 0f;
                    ocupados--;
                    cambio = true;
                }
            for (int k = 0; k < seleccionadas; k++)
            {
                int i = elegidas[k];
                float actual = fundidos[i];
                if (actual == 0f && ocupados >= cupo) continue;
                bool farol = i < faroles.Length;
                Light l = farol ? faroles[i] : ventanas[i - faroles.Length];
                float objetivo = l ? PesoLocal(farol, DistanciaLocal(l.transform.position)) : 0f;
                float siguiente = inmediato ? objetivo : Mathf.MoveTowards(actual, objetivo, paso);
                if (actual == siguiente) continue;
                if (actual == 0f) ocupados++;
                if (siguiente == 0f) ocupados--;
                fundidos[i] = siguiente;
                cambio = true;
            }
            return cambio;
        }
    }
}
