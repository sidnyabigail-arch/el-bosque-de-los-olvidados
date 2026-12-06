using System;
using UnityEngine;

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
            bloqueDeVidrio = new MaterialPropertyBlock();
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

        void SeleccionarLocales()
        {
            proximaVisibilidad = Time.unscaledTime + .16f;
            if (!vista || !vista.isActiveAndEnabled) vista = Camera.main;
            Vector3 centro = gato ? gato.position : transform.position;
            if (vista)
            {
                GeometryUtility.CalculateFrustumPlanes(vista, planos);
                // Mantiene la selección centrada en lo que muestra la cámara durante el diario y las inspecciones.
                Ray rayo = vista.ViewportPointToRay(new Vector3(.5f,.5f,0f));
                if (new Plane(Vector3.up, centro).Raycast(rayo, out float distancia) && distancia < 75f)
                    centro = rayo.GetPoint(distancia);
            }
            Array.Clear(localesVisibles, 0, localesVisibles.Length);
            bool sombra = Nivel == Calidad.Alta && gato;
            int cupo = MaximoLocales - (sombra ? 1 : 0);
            foreach (Light otra in otrasLuces) if (otra && otra.isActiveAndEnabled) cupo--;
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
                bool visible = true;
                if (vista)
                    foreach (Plane plano in planos)
                        if (plano.GetDistanceToPoint(p) < -l.range) { visible = false; break; }
                if (!visible) continue;
                float prioridad = (p - centro).sqrMagnitude * (farol ? .72f : 1f);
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
            for (int i = 0; i < n; i++) localesVisibles[elegidas[i]] = true;
            siguienteFarolConSombra = candidatoSombra >= 0 && localesVisibles[candidatoSombra] ? candidatoSombra : -1;
        }
    }
}
