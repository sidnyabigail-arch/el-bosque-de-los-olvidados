using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>El cuerpo cruza una franja fija. La pose y los roces del manto siguen el mismo recorrido.</summary>
    public sealed class EmbateConservador : MonoBehaviour
    {
        const float Radio = .67f, Borde = 8.8f;
        const float Aceleracion = .14f, InicioFrenada = .72f, Asiento = .29f;
        // Cuadros 19, 33 y 40 de los 49 de Blender. El recorrido cambia de duración con la distancia.
        const float PoseSalida = 18f / 48f, PoseFreno = 32f / 48f, PoseLlegada = 39f / 48f;
        static readonly int TiempoEmbate = Animator.StringToHash("TiempoEmbate");

        Health gato;
        RaycastHit[] suelo;
        float baseArena, alturaDisco;
        Animator figura;
        CapsuleCollider cuerpo;
        EstelaDelEmbate estela;
        GrietasDelEmbate grietas;
        Vector3 salida, llegada, direccion, pieAnterior, frenteAnterior;
        float aviso, recorrido;
        bool intento, originalTrigger, esperaSeparacion, arranco;
        public bool Ocupado { get; private set; }
        public bool EnCarrera { get; private set; }
        public float Tiempo { get; private set; }
        internal Vector3 Direccion => direccion;

        public void Configurar(Health salud, Material material, bool conGradas = false)
        {
            gato = salud;
            if (conGradas)
            {
                suelo = new RaycastHit[12];
                alturaDisco = transform.position.y;
            }
            figura = GetComponentInChildren<Animator>();
            cuerpo = GetComponent<CapsuleCollider>();
            originalTrigger = cuerpo.isTrigger;
            estela = new EstelaDelEmbate(transform, material);
            grietas = new GrietasDelEmbate(transform, gato);
        }

        public static float Aviso(int presion) => .72f - .065f * Mathf.Clamp(presion, 0, 2);

        public void Iniciar(Vector3 centro, Vector3 objetivo, int presion)
        {
            if (Ocupado) return;
            salida = transform.position;
            baseArena = centro.y;
            Vector3 delta = Vector3.ProjectOnPlane(objetivo - salida, Vector3.up);
            direccion = delta.sqrMagnitude > .01f ? delta.normalized : figura.transform.forward;
            Vector3 radial = Vector3.ProjectOnPlane(salida - centro, Vector3.up);
            float proyeccion = Vector3.Dot(radial, direccion);
            // Intersectar el rayo con el borde mantiene el rumbo que ve el jugador.
            float hastaBorde = Mathf.Sqrt(Mathf.Max(0f, Borde * Borde - radial.sqrMagnitude + proyeccion * proyeccion)) - proyeccion;
            float largo = Mathf.Min(Mathf.Clamp(delta.magnitude + 1.8f, 3.5f, 11f), Mathf.Max(0f, hastaBorde));
            llegada = salida + direccion * largo;
            if (largo < .85f)
            {
                // Acorralado junto al límite, arrastra el cuerpo por una cuerda del anillo.
                // El aviso sigue mostrando el trayecto entero y el gato puede quedarse fuera.
                float sentido = Vector3.Dot(Vector3.Cross(Vector3.up, radial), direccion) < 0f ? -1f : 1f;
                llegada = centro + Quaternion.AngleAxis(sentido * 27f, Vector3.up) * radial.normalized * (Borde - .25f);
                llegada.y = salida.y;
                direccion = (llegada - salida).normalized;
                largo = Vector3.Distance(salida, llegada);
            }
            int nivel = Mathf.Clamp(presion, 0, 2);
            aviso = Aviso(nivel);
            recorrido = Mathf.Max(.26f, largo / (14f + 1.8f * nivel));
            Tiempo = 0f;
            intento = arranco = EnCarrera = false;
            Ocupado = true;
            pieAnterior = gato.transform.position;
            frenteAnterior = salida;
            figura.SetFloat(TiempoEmbate, 0f);
            estela.Iniciar(salida, llegada, Radio);
            AudioConservador.AvisarEmbate(salida);
        }

        // Integral de una velocidad que acelera suavemente, se sostiene y decrece hasta cero.
        static float IntegralRampa(float x) => x*x*x*(1f - .5f*x);

        internal static float DistanciaNormalizada(float t)
        {
            const float frenada = 1f - InicioFrenada;
            const float area = 1f - .5f * (Aceleracion + frenada);
            if (t < Aceleracion) return Aceleracion * IntegralRampa(t / Aceleracion) / area;
            if (t <= InicioFrenada) return (t - .5f * Aceleracion) / area;
            return 1f - frenada * IntegralRampa((1f - t) / frenada) / area;
        }

        void Update()
        {
            if (esperaSeparacion && gato && !SolapaAlGato())
            {
                cuerpo.isTrigger = originalTrigger;
                esperaSeparacion = false;
            }
            if (Time.deltaTime <= 0f || !gato || !gato.IsAlive) return;
            ActualizarMovimiento();
            if (gato.IsAlive) grietas.Avanzar();
        }

        void ActualizarMovimiento()
        {
            if (!Ocupado) return;
            Tiempo += Time.deltaTime;
            if (Tiempo < aviso)
            {
                float carga = Tiempo / aviso;
                figura.SetFloat(TiempoEmbate, PoseSalida * carga);
                estela.Avisar(carga);
                pieAnterior = gato.transform.position;
                return;
            }
            if (!arranco)
            {
                arranco = EnCarrera = true;
                esperaSeparacion = false;
                cuerpo.isTrigger = true;
                grietas.Abrir(salida, llegada, recorrido, Time.time - (Tiempo - aviso));
                AudioConservador.LanzarEmbate(salida);
            }
            if (EnCarrera)
            {
                float t = Mathf.Clamp01((Tiempo - aviso) / recorrido);
                float distancia = DistanciaNormalizada(t);
                transform.position = Apoyar(Vector3.Lerp(salida, llegada, distancia));
                estela.Avanzar(transform.position);
                if (t >= InicioFrenada)
                    estela.Frenar(Vector3.Lerp(salida, llegada, DistanciaNormalizada(InicioFrenada)));

                float pose = t < InicioFrenada
                    ? Mathf.Lerp(PoseSalida, PoseFreno, t / InicioFrenada)
                    : Mathf.Lerp(PoseFreno, PoseLlegada, (t - InicioFrenada) / (1f - InicioFrenada));
                figura.SetFloat(TiempoEmbate, pose);
                // El hombro adelantado entra en contacto antes del pie. Nunca rebasa la punta del aviso.
                float hombro = 1.05f * Mathf.SmoothStep(0f, 1f, t / .29f)
                    * (1f - Mathf.SmoothStep(0f, 1f, (t - InicioFrenada) / (1f - InicioFrenada)));
                Vector3 frente = Vector3.MoveTowards(transform.position, llegada, hombro);
                ComprobarContacto(frente);
                if (!Ocupado || t < 1f) return;
                EnCarrera = false;
                RecuperarCuerpo();
            }
            float reposo = Mathf.Clamp01((Tiempo - aviso - recorrido) / Asiento);
            figura.SetFloat(TiempoEmbate, Mathf.Lerp(PoseLlegada, 1f, reposo));
            estela.Asentar(reposo);
            if (reposo >= 1f) TerminarMovimiento();
        }

        // En el Corazón el sello está elevado. El pie y el medallón bajan juntos hasta el adoquín.
        Vector3 Apoyar(Vector3 punto)
        {
            if (suelo == null) return punto;
            punto.y = alturaDisco + .15f;
            int count = Physics.RaycastNonAlloc(punto, Vector3.down, suelo, punto.y - baseArena + .1f,
                                                ~0, QueryTriggerInteraction.Ignore);
            punto.y = baseArena;
            for (int i = 0; i < count; i++)
            {
                var hit = suelo[i];
                if (hit.normal.y < .75f || hit.point.y > alturaDisco + .02f ||
                    hit.transform.IsChildOf(transform) || hit.transform.IsChildOf(gato.transform)) continue;
                punto.y = Mathf.Max(punto.y, hit.point.y);
            }
            return punto;
        }

        void ComprobarContacto(Vector3 frente)
        {
            Vector3 pie = gato.transform.position;
            Vector3 antes = pieAnterior - frenteAnterior;
            Vector3 ahora = pie - frente;
            pieAnterior = pie;
            frenteAnterior = frente;
            if (intento) return;
            Vector3 paso = Vector3.ProjectOnPlane(ahora - antes, Vector3.up);
            float t = paso.sqrMagnitude > .00001f ? Mathf.Clamp01(-Vector3.Dot(antes, paso) / paso.sqrMagnitude) : 1f;
            Vector3 cerca = Vector3.Lerp(antes, ahora, t);
            if (Mathf.Abs(cerca.y) >= 1.4f || cerca.x*cerca.x + cerca.z*cerca.z > Radio*Radio) return;
            intento = true;
            int vidaAntes = gato.HitsTaken;
            gato.TakeHit(new Hit { Source = gameObject, Amount = 1, Direction = direccion, Knockback = .55f,
                Point = pie + Vector3.up * .5f, HasPoint = true });
            if (gato.HitsTaken > vidaAntes && gato.IsAlive) grietas.ProtegerTrasImpacto();
        }

        bool SolapaAlGato() =>
            Vector3.ProjectOnPlane(gato.transform.position - transform.position, Vector3.up).sqrMagnitude < 1f;

        void RecuperarCuerpo()
        {
            esperaSeparacion = !originalTrigger && gato && SolapaAlGato();
            cuerpo.isTrigger = originalTrigger || esperaSeparacion;
        }

        public void Cancelar()
        {
            grietas?.Cancelar();
            TerminarMovimiento();
        }

        void TerminarMovimiento()
        {
            if (!Ocupado) return;
            if (EnCarrera && cuerpo) RecuperarCuerpo();
            Ocupado = EnCarrera = false;
            if (figura && figura.isActiveAndEnabled) figura.SetFloat(TiempoEmbate, 1f);
            estela.Cancelar();
        }

        void OnDestroy() => grietas?.Liberar();

        void OnDisable()
        {
            Cancelar();
            if (cuerpo) cuerpo.isTrigger = originalTrigger;
            esperaSeparacion = false;
        }
    }
}
