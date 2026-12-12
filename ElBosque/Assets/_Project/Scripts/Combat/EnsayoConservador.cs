using System;
using UnityEngine;
using ElBosque.Cameras;
using ElBosque.Player;

namespace ElBosque.Combat
{
    /// <summary>Defensa del Corazón. En el Sandbox es un ensayo aislado: su progreso pertenece solo a ese intento. En la
    /// campaña (C13) los soportes estables se conservan entre intentos y el sello lleva tres ligaduras, una por testimonio.</summary>
    public sealed class EnsayoConservador : MonoBehaviour
    {
        public enum Fase { Fuera, Preparando, Defensa, Caida, Cedido }

        [SerializeField] CatMotor gato;
        [SerializeField] CameraDirector camara;
        [SerializeField] AtaquesConservador raices;
        [SerializeField] Animator figura;
        [SerializeField] SoporteConservador[] soportes;
        [SerializeField] Transform inicio;
        [SerializeField] bool campaign;
        bool finalStage, retreating;
        /// <summary>Campaña: qué soportes quedaron estables en intentos anteriores (C13.01, «cada tramo conserva el último
        /// soporte estable»).</summary>
        public Func<int, bool> Conservado;
        public bool Campana => campaign;
        public bool FaseFinal => finalStage;
        public SoporteConservador[] Soportes => soportes;
        public int Ligaduras => sello ? sello.Nudos : 2;
        public int LigadurasRotas => sello ? sello.NudosRotos : 0;

        public PasosDelSello Pasos {get;private set;}
        CameraRigISO iso;
        Health salud;
        CatCombat combate;
        PlayerInputReader entrada;
        int saludDeEntrada;
        float proteccionDeEntrada;
        Vector3 regreso;
        Quaternion orientacionRegreso;
        SoporteConservador objetivo;
        enum Orden { Irrupcion, Barrido, Cerco, Embate }
        // Alterna una cadena que lleva al jugador hacia el sello con otra que corta la salida.
        static readonly Orden[][] Cadenas = {
            new[] { Orden.Irrupcion, Orden.Barrido },
            new[] { Orden.Embate, Orden.Cerco },
            new[] { Orden.Barrido, Orden.Embate, Orden.Cerco },
            new[] { Orden.Cerco, Orden.Irrupcion, Orden.Embate },
            new[] { Orden.Embate, Orden.Cerco, Orden.Barrido, Orden.Irrupcion },
            new[] { Orden.Cerco, Orden.Barrido, Orden.Embate, Orden.Irrupcion },
            new[] { Orden.Barrido, Orden.Irrupcion, Orden.Embate, Orden.Cerco },
            new[] { Orden.Cerco, Orden.Embate, Orden.Irrupcion, Orden.Barrido, Orden.Embate }
        };
        float espera;
        int ronda, nudosPrevios;
        float demoraEco;
        bool ecoPendiente;
        Vector3 puntoEco, direccionEco;
        AtaquesConservador.Patron patronEco;
        Material avisoEco;
        SelloDelConservador sello;
        public AtaquesConservador Eco { get; private set; }
        public bool DueloDelSello => Presion == soportes.Length && Estado == Fase.Defensa;
        EmbateConservador embate;
        Vector3 puestoOriginal, puntoOrden, pieAnterior, velocidad;
        Quaternion orientacionOrden;
        float velocidadDeGiro;
        AtaquesConservador remate, cercoRematado;
        public int Presion { get; private set; }
        public int GolpesDeCadena { get; private set; }
        public bool BrechaAbierta { get; private set; }
        public string UltimaOrden { get; private set; }
        public SoporteConservador SoporteMarcado => objetivo;
        GUIStyle texto;
        public Fase Estado { get; private set; }
        public bool PuedeEntrar => isActiveAndEnabled && Estado == Fase.Fuera && salud && salud.IsAlive
            && entrada.Context == InputContext.Exploration && !camara.CombatActive && !camara.CinematicActive;

        public int Restaurados
        {
            get
            {
                int total = 0;
                foreach (var soporte in soportes) if (soporte.Restaurado) total++;
                return total;
            }
        }

        void Awake()
        {
            iso = camara.GetComponent<CameraRigISO>();
            salud = gato.GetComponent<Health>();
            combate = gato.GetComponent<CatCombat>();
            puestoOriginal = raices.transform.position;
            embate = raices.gameObject.AddComponent<EmbateConservador>();
            embate.Configurar(salud, raices.MaterialAviso, campaign);
            sello = raices.gameObject.AddComponent<SelloDelConservador>();
            sello.Configurar(figura, raices.MaterialAviso, campaign ? 3 : 2);
            var emisorEco = new GameObject("Eco del Conservador");
            emisorEco.transform.SetParent(raices.transform, false);
            Eco = emisorEco.AddComponent<AtaquesConservador>();
            avisoEco = new Material(raices.MaterialAviso) { name = "Eco lavanda del sello" };
            avisoEco.SetColor("_BaseColor", new Color(0.74f,0.56f,1f));
            Eco.Configurar(salud, raices.MaterialMadera, avisoEco);
            raices.VincularMano(figura);
            Eco.VincularMano(figura);
            Eco.Impacto += GolpeEco;
            entrada = gato.GetComponent<PlayerInputReader>();
        }

        void OnDestroy()
        {
            if (Eco) Eco.Impacto -= GolpeEco;
            if (remate) remate.Impacto -= GolpeDeRemate;
            if (avisoEco) Destroy(avisoEco);
        }

        void OnEnable()
        {
            salud.Died += Caer;
            raices.Impacto += GolpearSoporte;
        }

        void OnDisable()
        {
            salud.Died -= Caer;
            raices.Impacto -= GolpearSoporte;
            if (Estado != Fase.Fuera && gato && camara) Salir();
        }

        public void Entrar()
        {
            if (!PuedeEntrar) return;
            saludDeEntrada = salud.Current;
            proteccionDeEntrada = salud.ProtectionRemaining;
            regreso = gato.transform.position;
            orientacionRegreso = gato.transform.rotation;
            Preparar();
        }

        /// <summary>Campaña, fase 3 (C13.03): con los tres soportes estables, el duelo empieza directamente en el sello.</summary>
        public void EnterFinalSeal()
        {
            if (!campaign || !PuedeEntrar) return;
            finalStage = true;
            Entrar();
        }

        void Preparar()
        {
            Estado = Fase.Preparando;
            Presion = GolpesDeCadena = ronda = nudosPrevios = 0;
            LimpiarEco();
            sello.Reiniciar();
            BrechaAbierta = false;
            UltimaOrden = "";
            espera = 0.85f;
            raices.PrepararCerco();
            Eco.PrepararCerco();
            PrepararRemate();
            embate.Cancelar();
            raices.transform.position = puestoOriginal;
            orientacionOrden = Quaternion.LookRotation(Vector3.ProjectOnPlane(inicio.position - puestoOriginal, Vector3.up));
            figura.transform.rotation = orientacionOrden;
            objetivo = null;
            raices.Cancelar();
            combate.Cancel();
            gato.Unlock(this);
            if (!campaign || retreating || Vector3.Distance(gato.transform.position, inicio.position) > 4f)
                gato.Teleport(inicio.position, inicio.rotation);
            retreating = false;
            salud.Restore();
            iso.Snap();
            foreach (var soporte in soportes) soporte.Reiniciar(true);
            if (campaign)
                for (int i = 0; i < soportes.Length; i++)
                    if (finalStage || (Conservado != null && Conservado(i))) soportes[i].ConservarRestaurado();
            pieAnterior = gato.transform.position;
            velocidad = Vector3.zero;
            velocidadDeGiro = 0f;
            if (finalStage)
            {
                Pasos ??= gameObject.AddComponent<PasosDelSello>();
                Pasos.Iniciar(gato,inicio.position,raices.MaterialMadera,raices.MaterialAviso);
                Presion = soportes.Length;
                sello.Activar();
                foreach (var soporte in soportes) soporte.Proteger(false, false);
            }
            else
            {
                Presion = Restaurados;
                ElegirSoporte();
            }
            Gesto("Despertar", 1.6f);
            camara.CombatActive = true;
            camara.CloseInspection();
        }

        public void Salir()
        {
            if (Estado == Fase.Fuera) return;
            Pasos?.Terminar();
            Estado = Fase.Fuera;
            LimpiarEco();
            sello.Reiniciar();
            BrechaAbierta = false;
            embate.Cancelar();
            raices.transform.position = puestoOriginal;
            objetivo = null;
            raices.Cancelar();
            foreach (var soporte in soportes) soporte.Reiniciar(false);
            if (campaign && Conservado != null)
                for (int i = 0; i < soportes.Length; i++)
                    if (Conservado(i)) soportes[i].ConservarRestaurado(false);
            gato.Unlock(this);
            combate.Cancel();
            salud.Restore(saludDeEntrada, proteccionDeEntrada);
            // En la campaña el gato sale por el borde donde está (el sello de retorno o el final de una fase).
            if (!campaign) gato.Teleport(regreso, orientacionRegreso);
            finalStage = false;
            iso.OverrideFocus(null);
            iso.Snap();
            entrada.SetContext(InputContext.Exploration);
            camara.CombatActive = false;
            Gesto("Reposo");
        }

        void Update()
        {
            if (Estado == Fase.Fuera || entrada.IsPaused) return;
            if (Estado == Fase.Caida)
            {
                espera -= Time.deltaTime;
                if (espera <= 0f) { retreating = true; Preparar(); }
                return;
            }
            // Una esquiva contra el borde conserva el intento. El sello de retorno es la salida voluntaria.
            Vector3 radio = Vector3.ProjectOnPlane(gato.transform.position - transform.position, Vector3.up);
            if (radio.sqrMagnitude > 9.65f * 9.65f || gato.transform.position.y < transform.position.y - 0.6f)
            {
                Vector3 borde = transform.position + Vector3.ClampMagnitude(radio, 9.58f) + Vector3.up * 0.035f;
                gato.Teleport(borde, gato.transform.rotation);
            }
            // El medallón, la mano que da la orden y el suelo del gato deben caber en el mismo plano.
            Vector3 pies = gato.transform.position + Vector3.up * 0.45f;
            iso.OverrideFocus(pies + Vector3.ClampMagnitude((figura.transform.position + Vector3.up * 1.8f - pies) * 0.34f, 2.5f));
            if (Estado == Fase.Preparando)
            {
                if (camara.Target != CameraDirector.Mode.Iso || !camara.IsCameraSafe) return;
                entrada.SetContext(InputContext.Combat);
                Estado = Fase.Defensa;
            }
            if (Estado != Fase.Defensa) return;
            float dt = Time.deltaTime;
            if (dt <= 0f) return;
            if(Pasos && Pasos.Activo){Pasos.Observar();return;}
            ObservarTrayectoria(dt);
            figura.transform.rotation = Quaternion.RotateTowards(figura.transform.rotation, orientacionOrden, 630f * dt);
            if (DueloDelSello && sello.NudosRotos > nudosPrevios)
            {
                nudosPrevios = sello.NudosRotos;
                sello.Cerrar();
                BrechaAbierta = false;
                if (nudosPrevios == sello.Nudos)
                {
                    Estado = Fase.Cedido;
                    embate.Cancelar();
                    raices.Cancelar();
                    LimpiarEco();
                    Gesto("Cesion");
                    entrada.SetContext(InputContext.Exploration);
                    return;
                }
                PrepararCadena(nudosPrevios);
                return;
            }
            if (objetivo != null && objetivo.Restaurado)
            {
                Presion = Restaurados;
                BrechaAbierta = false;
                if (DueloDelSello)
                {
                    objetivo = null;
                    sello.Activar();
                }
                else ElegirSoporte();
                PrepararCadena(0);
                return;
            }
            if (AtenderCaptura()) return;
            if (ecoPendiente)
            {
                demoraEco -= dt;
                // Una jaula del eco puede exigir que el jefe se plante para invocar el remate.
                if (demoraEco <= 0f && (patronEco != AtaquesConservador.Patron.Cerco || !embate.Ocupado))
                {
                    if (patronEco == AtaquesConservador.Patron.Cerco)
                        puntoEco = PrediccionDelCerco(Presion);
                    if (Eco.Ordenar(patronEco, puntoEco, direccionEco, Mathf.Min(Presion, 2)))
                    {
                        ecoPendiente = false;
                        if (patronEco == AtaquesConservador.Patron.Irrupcion)
                        {
                            Vector3 rumbo = Vector3.ProjectOnPlane(puntoEco - raices.transform.position, Vector3.up);
                            if (rumbo.sqrMagnitude > .0001f) orientacionOrden = Quaternion.LookRotation(rumbo);
                            Gesto("Irrupcion", Eco.RitmoDeInvocacion);
                        }
                        AudioConservador.Avisar(patronEco, patronEco == AtaquesConservador.Patron.Irrupcion
                            ? raices.transform.position : puntoEco);
                    }
                }
            }
            if (raices.Ocupado || embate.Ocupado || Eco.Ocupado || ecoPendiente) return;
            espera -= dt;
            if (espera > 0f) return;
            if (BrechaAbierta)
            {
                BrechaAbierta = false;
                ronda++;
                GolpesDeCadena = 0;
                if (DueloDelSello) sello.Cerrar();
                else ElegirSoporte();
            }
            Orden[] cadena = Cadenas[Presion * 2 + ronda % 2];
            if (GolpesDeCadena == cadena.Length)
            {
                BrechaAbierta = true;
                if (DueloDelSello) sello.Abrir();
                else objetivo.Proteger(true, true);
                espera = DueloDelSello ? 2.15f : 2.45f - 0.35f * Presion;
                return;
            }
            Lanzar(cadena[GolpesDeCadena]);
        }

        void ObservarTrayectoria(float dt)
        {
            Vector3 paso = Vector3.ProjectOnPlane(gato.transform.position - pieAnterior, Vector3.up);
            pieAnterior = gato.transform.position;
            // Medir lo que avanzó el cuerpo también recoge la curva contra el borde de la arena.
            float maxima = gato.RunSpeed * gato.SpeedScale;
            Vector3 muestra = Vector3.ClampMagnitude(paso / dt, maxima);
            Vector3 anterior = velocidad;
            velocidad = Vector3.Lerp(anterior, muestra, 1f - Mathf.Exp(-15f * dt));
            float giro = 0f;
            if (anterior.sqrMagnitude > 1f && velocidad.sqrMagnitude > 1f)
                giro = Mathf.Clamp(Vector3.SignedAngle(anterior, velocidad, Vector3.up) * Mathf.Deg2Rad / dt, -2.2f, 2.2f);
            velocidadDeGiro = Mathf.Lerp(velocidadDeGiro, giro, 1f - Mathf.Exp(-9f * dt));
        }

        Vector3 PrediccionDelCerco(int presion)
        {
            float plazo = AtaquesConservador.AvisoCerco(presion);
            float giro = velocidadDeGiro * plazo;
            Vector3 adelanto = velocidad * plazo;
            if (Mathf.Abs(giro) > .035f)
            {
                // Integra un arco a velocidad de giro constante en el plano del suelo.
                Vector3 normal = Vector3.Cross(Vector3.up, velocidad);
                adelanto = (velocidad * Mathf.Sin(giro) + normal * (1f - Mathf.Cos(giro))) / velocidadDeGiro;
            }
            Vector3 radial = Vector3.ProjectOnPlane(gato.transform.position + adelanto - transform.position, Vector3.up);
            // La pista tiene radio 10,5 m y la pared 1,72 m. Un gato pegado al borde sigue dentro del alcance.
            return transform.position + Vector3.ClampMagnitude(radial, 8.70f);
        }

        void PrepararRemate()
        {
            if (remate) return;
            // Durante el despertar se precalienta una reserva distinta de la hilera principal y del eco.
            var objeto = new GameObject("Remate del Conservador");
            objeto.transform.SetParent(raices.transform, false);
            remate = objeto.AddComponent<AtaquesConservador>();
            remate.Configurar(salud, raices.MaterialMadera, raices.MaterialAviso);
            remate.VincularMano(figura);
            remate.Impacto += GolpeDeRemate;
        }

        bool AtenderCaptura()
        {
            var cerco = raices.GatoEncerrado ? raices : Eco.GatoEncerrado ? Eco : null;
            if (!cerco)
            {
                cercoRematado = null;
                return remate && remate.Ocupado;
            }
            if (cerco == cercoRematado || (remate && remate.Ocupado)) return true;

            remate.Cancelar();
            if (remate.MaterialAviso != cerco.MaterialAviso)
                remate.Configurar(salud, raices.MaterialMadera, cerco.MaterialAviso);
            Vector3 pie = gato.transform.position;
            pie.y = transform.position.y;
            Vector3 rumbo = Vector3.ProjectOnPlane(pie - raices.transform.position, Vector3.up);
            if (rumbo.sqrMagnitude < .01f) rumbo = figura.transform.forward;
            if (!remate.OrdenarRemate(pie, rumbo.normalized, Mathf.Min(Presion, 2))) return true;
            cercoRematado = cerco;
            orientacionOrden = Quaternion.LookRotation(rumbo);
            UltimaOrden = "Remate";
            Gesto("Irrupcion", remate.RitmoDeInvocacion);
            AudioConservador.Avisar(AtaquesConservador.Patron.Irrupcion, raices.transform.position);
            return true;
        }

        void GolpeDeRemate(AtaquesConservador.Patron patron) =>
            AudioConservador.Golpear(patron, remate.OrigenDeIrrupcion);

        void PrepararCadena(int secuencia)
        {
            ronda = secuencia;
            GolpesDeCadena = 0;
            Gesto("Despertar", 1.55f);
            espera = DueloDelSello ? 1.05f : 0.87f;
        }

        void LimpiarEco()
        {
            ecoPendiente = false;
            if (Eco) Eco.Cancelar();
            if (remate) remate.Cancelar();
            cercoRematado = null;
        }

        void GolpeEco(AtaquesConservador.Patron patron) => AudioConservador.Golpear(patron,
            patron == AtaquesConservador.Patron.Irrupcion ? Eco.OrigenDeIrrupcion : puntoEco);

        void ElegirSoporte()
        {
            objetivo = null;
            float mejor = float.PositiveInfinity;
            foreach (var soporte in soportes)
            {
                if (soporte.Restaurado) continue;
                float distancia = (soporte.PuntoDePulso - gato.transform.position).sqrMagnitude;
                // Un conducto que ya se rompió conserva su prioridad en la siguiente apertura.
                if (soporte.ConductoRoto) distancia -= 1000f;
                if (distancia >= mejor) continue;
                mejor = distancia;
                objetivo = soporte;
            }
            foreach (var soporte in soportes) soporte.Proteger(soporte == objetivo, false);
        }

        void Lanzar(Orden orden)
        {
            puntoOrden = orden == Orden.Cerco ? PrediccionDelCerco(Presion) : gato.transform.position;
            if (orden == Orden.Embate)
                puntoOrden += Vector3.ClampMagnitude(velocidad * (.27f + .035f * Mathf.Min(2, Presion)), 1.45f);
            if (orden == Orden.Irrupcion) puntoOrden += velocidad * (0.09f * Presion);
            puntoOrden.y = transform.position.y;
            Vector3 rumbo = Vector3.ProjectOnPlane(puntoOrden - raices.transform.position, Vector3.up);
            if (rumbo.sqrMagnitude < 0.01f) rumbo = figura.transform.forward;
            orientacionOrden = Quaternion.LookRotation(rumbo);
            float contacto;
            float aviso;
            if (orden == Orden.Embate)
            {
                embate.Iniciar(transform.position, puntoOrden, Mathf.Min(2,Presion));
                aviso = EmbateConservador.Aviso(Mathf.Min(2,Presion));
                orientacionOrden = Quaternion.LookRotation(embate.Direccion);
                contacto = aviso;
            }
            else
            {
                var patron = orden switch {
                    Orden.Irrupcion => AtaquesConservador.Patron.Irrupcion,
                    Orden.Barrido => AtaquesConservador.Patron.Barrido,
                    _ => AtaquesConservador.Patron.Cerco
                };
                if (!raices.Ordenar(patron, puntoOrden, rumbo.normalized, Mathf.Min(2,Presion))) return;
                AudioConservador.Avisar(patron, raices.transform.position);
                aviso = raices.DuracionAviso;
                contacto = orden == Orden.Cerco ? 0.79f : orden == Orden.Barrido ? 0.67f : 0.54f;
            }
            UltimaOrden = orden.ToString();
            Gesto(UltimaOrden, orden == Orden.Irrupcion ? raices.RitmoDeInvocacion : contacto / aviso);
            GolpesDeCadena++;
            espera = 0.18f - 0.055f * Mathf.Min(2,Presion);
            // El cerco principal reserva la mano para su remate. Un cerco fallido deja respirar la cadena.
            bool turnoDeEco = (Presion >= 1 && GolpesDeCadena == 2) || (Presion >= 2 && GolpesDeCadena == 4);
            if (orden != Orden.Cerco && turnoDeEco)
            {
                ecoPendiente = true;
                demoraEco = Presion == 1 ? 0.49f : 0.37f;
                puntoEco = gato.transform.position;
                puntoEco.y = transform.position.y;
                direccionEco = Vector3.Cross(Vector3.up, rumbo.normalized);
                patronEco = orden == Orden.Barrido
                    ? AtaquesConservador.Patron.Irrupcion : AtaquesConservador.Patron.Cerco;
                // Termina el gesto del barrido antes de apoyar la mano para invocar su eco.
                if (patronEco == AtaquesConservador.Patron.Irrupcion) demoraEco = aviso + .07f;
            }
        }

        void Gesto(string estado, float ritmo = 1f)
        {
            figura.SetFloat("Ritmo", ritmo);
            figura.CrossFadeInFixedTime(estado, 0.065f, 0, 0f);
        }

        void GolpearSoporte(AtaquesConservador.Patron patron)
        {
            if (Estado != Fase.Defensa) return;
            AudioConservador.Golpear(patron,
                patron == AtaquesConservador.Patron.Irrupcion ? raices.OrigenDeIrrupcion : puntoOrden);
        }

        void Caer()
        {
            if (Estado != Fase.Defensa) return;
            Estado = Fase.Caida;
            LimpiarEco();
            sello.Cerrar();
            BrechaAbierta = false;
            embate.Cancelar();
            foreach (var soporte in soportes) soporte.Proteger(false, false);
            objetivo = null;
            raices.Cancelar();
            gato.Lock(this);
            espera = 1.25f;
        }

        static readonly string[] Testimonios = { "Memoria", "Cambio", "Despedida" };
        string MensajeDeCampana()
        {
            if(Pasos && Pasos.Activo)return Pasos.Ayuda(entrada);
            string ligadura = Testimonios[Mathf.Clamp(sello.NudosRotos, 0, 2)];
            return Estado switch
            {
                Fase.Caida => "Las raíces te alcanzaron. Vuelves al borde de la arena; los soportes estables siguen en pie.",
                Fase.Cedido => "El Conservador deja de resistir.",
                _ when cercoRematado => $"La grieta viene de la mano   ·   {entrada.DodgeGlyph} Esquiva de lado",
                _ when DueloDelSello && BrechaAbierta => $"Sello {sello.NudosRotos}/{sello.Nudos}   ·   Ligadura de {ligadura}   ·   {entrada.AttackGlyph} Corta   ·   {entrada.ResonateGlyph} Campanilla junto al pecho",
                _ when DueloDelSello => $"Sello {sello.NudosRotos}/{sello.Nudos}   ·   Sigue al Conservador   ·   El eco lavanda golpea después",
                _ when BrechaAbierta => $"{Restaurados}/3   ·   {objetivo?.name} abierto   ·   {entrada.AttackGlyph} Corta   ·   {entrada.ResonateGlyph} Campanilla",
                _ => $"{Restaurados}/3   ·   {objetivo?.name}   ·   {entrada.DodgeGlyph} Esquiva la cadena y acércate al glifo"
            };
        }

        void OnGUI()
        {
            if (Estado == Fase.Fuera || entrada.IsPaused) return;
            texto ??= new GUIStyle(GUI.skin.box) { alignment = TextAnchor.MiddleCenter, wordWrap = true };
            texto.normal.textColor = new Color(1f, 0.96f, 0.84f);
            texto.fontSize = Mathf.Clamp(Screen.height / 54, 13, 22);
            string mensaje = campaign ? MensajeDeCampana() : Estado switch
            {
                Fase.Caida => "Las raíces te alcanzaron. Volvés a la entrada del anillo.",
                Fase.Cedido => "El Conservador cede. La campanilla ha liberado el sello. Volvé por el cristal de la entrada.",
                _ when cercoRematado => $"La grieta viene de la mano   ·   {entrada.DodgeGlyph} Esquiva de lado",
                _ when DueloDelSello && BrechaAbierta => $"Medallón {sello.NudosRotos}/2   ·   {entrada.AttackGlyph} Corta el filamento   ·   {entrada.ResonateGlyph} Pulsa junto al pecho",
                _ when DueloDelSello => $"Medallón {sello.NudosRotos}/2   ·   Sigue al Conservador   ·   El eco lavanda golpea después",
                _ when BrechaAbierta => $"{Restaurados}/3   ·   {objetivo.name} abierto   ·   {entrada.AttackGlyph} Corta   ·   {entrada.ResonateGlyph} Toca la campanilla",
                _ => $"{Restaurados}/3   ·   {objetivo?.name}   ·   {entrada.DodgeGlyph} Esquiva la cadena y acércate al glifo"
            };
            float ancho = Mathf.Min(Screen.width - 24, texto.CalcSize(new GUIContent(mensaje)).x + 26f);
            GUI.Box(new Rect((Screen.width - ancho) / 2f, 14, ancho, texto.CalcHeight(new GUIContent(mensaje), ancho) + 14), mensaje, texto);
        }
    }
}
