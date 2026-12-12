using System;
using ElBosque.Core;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering.Universal;

namespace ElBosque.Lighting
{
    /// <summary>La raíz de iluminación de una región. La carta de nubes se proyecta en metros sobre suelo, agua y bruma.</summary>
    [DisallowMultipleComponent]
    public sealed partial class LuzRegional : MonoBehaviour
    {
        public enum Calidad { Apagada, Baja, Media, Alta }
        public static Calidad Nivel { get; set; } = Calidad.Alta;

        [Serializable]
        public struct Perfil
        {
            [Range(0, 1)] public float sombraDeNube, umbral, suavidad;
            [Min(0)] public float velocidad;
            public Color multiplicadorSombra;
            [Tooltip("Perfil de volumen adicional de esta fase, admite bruma y desenfoque.")]
            public VolumeProfile volumen;
            public Perfil(float sombra, float umbral, float suavidad, float velocidad, Color tinte)
            {
                sombraDeNube = sombra; this.umbral = umbral; this.suavidad = suavidad;
                this.velocidad = velocidad; multiplicadorSombra = tinte; volumen = null;
            }
        }

        [SerializeField] Texture2D carta;
        [SerializeField] TimeOfDay dia;
        [SerializeField] Transform gato;
        [SerializeField] Light solRegional;
        [SerializeField] Color filtroRegional = Color.white;
        [SerializeField, Range(0, 1)] float sombraRegional;
        [SerializeField, Range(-1f, 89f)] float elevacionRegional = -1f;
        [SerializeField, Min(0f)] float intensidadRegional = 1f;
        [SerializeField] bool sombraDuraRegional;
        Color colorRegionalPrevio;
        Quaternion giroRegionalPrevio;
        LightShadows tipoRegionalPrevio;
        float intensidadRegionalPrevia;
        float sombraRegionalPrevia;
        [SerializeField] Perfil tarde, noche, amanecer;
        [SerializeField] Light[] ventanas = Array.Empty<Light>();
        [SerializeField] Renderer[] fachadas = Array.Empty<Renderer>();
        [SerializeField] Volume[] volumenes = Array.Empty<Volume>();
        [SerializeField] float metrosPorCarta = 96f;

        static readonly int Mapa = Shader.PropertyToID("_ElBosqueMapaNubes");
        static readonly int Nubes = Shader.PropertyToID("_ElBosqueNubes");
        static readonly int Deriva = Shader.PropertyToID("_ElBosqueDerivaNubes");
        static readonly int Tinte = Shader.PropertyToID("_ElBosqueTinteSombra");
        static readonly int Ribete = Shader.PropertyToID("_ElBosqueRibete");
        static readonly int RespuestaMaterial = Shader.PropertyToID("_ElBosqueRespuestaMaterial");
        static LuzRegional propietaria;
        float distanciaNubes, relojFarol;
        float[] intensidades;
        LightShadows[] sombrasOriginales;
        UniversalAdditionalLightData datosSol;
        float sesgoOriginal, sesgoNormalOriginal, fuerzaOriginal;
        bool usarSesgoDeURP, farolesApagados;
        Light luzBajoFarol;
        Calidad ultimoNivel;
        Vector3 ultimosPesos;
        int farolConSombra = -1, siguienteFarolConSombra = -1;
        float mezclaSombraFarol;
        float proximaVisibilidad;
        float pesoDeVentanas = -1, ultimaEscolta = 1f;
        readonly Plane[] planos = new Plane[6];
        Camera vista;

        public void Configurar(Texture2D mapa, TimeOfDay fases, Transform jugador, Perfil vespertino, Perfil nocturno,
            Perfil matutino, Light[] lucesVentana, Renderer[] emisoras, Volume[] capas,
            Light solFijo, Color filtro, float sombra, float escalaCarta = 96f,
            float alturaSolar = -1f, float factorSolar = 1f, bool sombraDura = false)
        {
            carta = mapa; dia = fases; gato = jugador; metrosPorCarta = escalaCarta;
            solRegional = solFijo; filtroRegional = filtro; sombraRegional = sombra;
            elevacionRegional = alturaSolar; intensidadRegional = factorSolar; sombraDuraRegional = sombraDura;
            tarde = vespertino; noche = nocturno; amanecer = matutino;
            ventanas = lucesVentana; fachadas = emisoras; volumenes = capas;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Inicio()
        {
            propietaria = null;
            Nivel = Calidad.Alta;
            Neutralizar();
        }
        static void Neutralizar()
        {
            Shader.SetGlobalVector(Nubes, Vector4.zero);
            Shader.SetGlobalVector(Tinte, Vector4.zero);
            Shader.SetGlobalVector(Ribete, Vector4.zero);
            Shader.SetGlobalVector(RespuestaMaterial, Vector4.zero);
        }

        void Awake()
        {
            if (solRegional)
            {
                colorRegionalPrevio = solRegional.color;
                giroRegionalPrevio = solRegional.transform.rotation;
                tipoRegionalPrevio = solRegional.shadows;
                intensidadRegionalPrevia = solRegional.intensity;
                sombraRegionalPrevia = solRegional.shadowStrength;
            }
            GuardarAcentos();
            if (!dia) return;
            vista = Camera.main;
            dia.LuzViva = Nivel != Calidad.Apagada;
            datosSol = dia.Solar.GetUniversalAdditionalLightData();
            usarSesgoDeURP = datosSol.usePipelineSettings;
            sesgoOriginal = dia.Solar.shadowBias;
            sesgoNormalOriginal = dia.Solar.shadowNormalBias;
            fuerzaOriginal = dia.Solar.shadowStrength;
            PrepararSeleccion();
            intensidades = new float[faroles.Length];
            sombrasOriginales = new LightShadows[intensidades.Length];
            // Una sola cara con sombra cubre el suelo bajo la pantalla del farol.
            // La bombilla puntual conserva el halo volumétrico y el rebote cálido sobre las paredes.
            var soporte = new GameObject("Luz bajo el farol cercano");
            soporte.transform.SetParent(transform, false);
            soporte.transform.rotation = Quaternion.Euler(90f, 0, 0);
            luzBajoFarol = soporte.AddComponent<Light>();
            luzBajoFarol.enabled = false;
            luzBajoFarol.type = LightType.Spot;
            luzBajoFarol.spotAngle = 126f;
            luzBajoFarol.innerSpotAngle = 92f;
            luzBajoFarol.shadows = LightShadows.Soft;
            luzBajoFarol.GetUniversalAdditionalLightData().additionalLightsShadowResolutionTier = 0;
            for (int i = 0; i < intensidades.Length; i++)
            {
                Light luz = faroles[i];
                if (!luz) continue;
                intensidades[i] = vidriosFarol.Length == 0 ? luz.intensity : 9f;
                sombrasOriginales[i] = luz.shadows;
            }
        }

        void OnEnable()
        {
            ultimoNivel = (Calidad)(-1);
            ultimosPesos = new Vector3(-1, -1, -1);
            SceneManager.activeSceneChanged += CambiaEscena;
            if (dia) dia.FaseAplicada += AplicarFaseInmediata;
        }

        void AplicarFaseInmediata()
        {
            if (!dia.LuzViva || Nivel == Calidad.Apagada || gameObject.scene != SceneManager.GetActiveScene()) return;
            ultimosPesos = dia.PesosDeFase;
            ActualizarPerfil(ultimosPesos);
            if (intensidades != null) IluminarNoche(ultimosPesos.y, Vfx.Vfx.ReducedMotion, 0f);
        }

        void CambiaEscena(Scene anterior, Scene actual)
        {
            if (gameObject.scene != actual) ApagarMechas();
            if (propietaria == this && gameObject.scene != actual)
            {
                Neutralizar();
                propietaria = null;
            }
        }

        void OnDisable()
        {
            ApagarMechas();
            SceneManager.activeSceneChanged -= CambiaEscena;
            if (dia) dia.FaseAplicada -= AplicarFaseInmediata;
            if (propietaria == this) { Neutralizar(); propietaria = null; }
            AplicarAcentos(false);
            if (solRegional) AplicarSolFijo(false);
            if (dia && dia.Solar && intensidades != null && Application.isPlaying) RestaurarFaroles();
            foreach (var luz in ventanas) if (luz) luz.enabled = false;
            foreach (Volume capa in volumenes)
                if (capa) { capa.weight = 0f; capa.enabled = false; }
        }

        void RestaurarFaroles()
        {
            ApagarMechas();
            if (luzBajoFarol) luzBajoFarol.enabled = false;
            datosSol.usePipelineSettings = usarSesgoDeURP;
            dia.Solar.shadowBias = sesgoOriginal;
            dia.Solar.shadowNormalBias = sesgoNormalOriginal;
            dia.Solar.shadowStrength = fuerzaOriginal;
            for (int i = 0; i < intensidades.Length; i++)
            {
                Light luz = faroles[i];
                if (!luz) continue;
                Cambiar(baseFaroles[i]);
                if (i >= dia.Faroles.Count) luz.enabled = activasBase[i];
                luz.shadows = sombrasOriginales[i];
            }
            RestituirVidrios();
            farolesApagados = false;
            pesoDeVentanas = -1f;
            proximaVisibilidad = 0;
            dia.LuzViva = false;
            // RenderSettings pertenece a la escena activa, también durante una descarga aditiva.
            if (gameObject.scene == SceneManager.GetActiveScene()) dia.Apply(dia.Current);
            farolConSombra = siguienteFarolConSombra = -1;
            mezclaSombraFarol = 0f;
        }

        void AplicarSolFijo(bool activo)
        {
            solRegional.color = activo ? colorRegionalPrevio * filtroRegional : colorRegionalPrevio;
            solRegional.intensity = activo ? intensidadRegionalPrevia * intensidadRegional : intensidadRegionalPrevia;
            solRegional.shadowStrength = activo ? sombraRegional : sombraRegionalPrevia;
            solRegional.shadows = activo && sombraDuraRegional ? LightShadows.Hard : tipoRegionalPrevio;
            Vector3 angulos = giroRegionalPrevio.eulerAngles;
            solRegional.transform.rotation = activo && elevacionRegional >= 0f
                ? Quaternion.Euler(elevacionRegional, angulos.y, angulos.z) : giroRegionalPrevio;
        }

        void LateUpdate()
        {
            if (gameObject.scene != SceneManager.GetActiveScene()) return;
            bool cambio = ultimoNivel != Nivel || propietaria != this;
            propietaria = this;
            ultimoNivel = Nivel;
            if (cambio && !dia) AplicarAcentos(Nivel != Calidad.Apagada);
            if (cambio && solRegional) AplicarSolFijo(Nivel != Calidad.Apagada);
            if (cambio && dia)
            {
                if (Nivel == Calidad.Apagada) RestaurarFaroles();
                else
                {
                    if (!dia.LuzViva)
                    {
                        dia.LuzViva = true;
                        dia.Apply(dia.Current);
                    }
                    datosSol.usePipelineSettings = false;
                    dia.Solar.shadowBias = .075f;
                    dia.Solar.shadowNormalBias = .30f;
                    dia.Solar.shadowStrength = 1f;
                    for (int i = 0; i < faroles.Length; i++)
                        if (faroles[i] && vidriosFarol.Length > 0)
                        {
                            faroles[i].range = 13f;
                            faroles[i].color = new Color(1f,.62f,.28f);
                        }
                    foreach (Light l in ventanas)
                        if (l) { l.range = 7.7f; l.color = new Color(1f,.68f,.39f); }
                    farolesApagados = false;
                }
            }
            Vector3 w = dia ? dia.PesosDeFase : Vector3.right;
            if (cambio || w != ultimosPesos)
            {
                ActualizarPerfil(w);
                ultimosPesos = w;
            }
            if (Nivel == Calidad.Apagada) return;
            float dt = Time.deltaTime;
            bool reducido = Vfx.Vfx.ReducedMotion;
            if (!reducido && dt > 0f && Nivel >= Calidad.Media)
            {
                float vel = w.x * tarde.velocidad + w.y * noche.velocidad + w.z * amanecer.velocidad;
                distanciaNubes = Mathf.Repeat(distanciaNubes + dt * vel, metrosPorCarta * 5f);
                Shader.SetGlobalVector(Deriva, new Vector4(.8f * distanciaNubes, .6f * distanciaNubes, 0, 0));
                relojFarol += dt;
            }
            if (dia) IluminarNoche(w.y, reducido, dt);
        }

        void ActualizarPerfil(Vector3 w)
        {
            bool activo = Nivel != Calidad.Apagada;
            // URP superpone los volúmenes por prioridad. Cada capa pesa respecto de la suma acumulada,
            // de modo que un fundido al 50 % conserve las dos mitades y no deje pasar el perfil base.
            float suma = 0;
            for (int i = 0; i < volumenes.Length; i++)
            {
                Volume v = volumenes[i];
                if (!v) continue;
                v.sharedProfile = i == 0 ? tarde.volumen : i == 1 ? noche.volumen : amanecer.volumen;
                float peso = activo && v.sharedProfile ? w[i] : 0f;
                suma += peso;
                v.weight = peso > 0f ? peso / suma : 0f;
                v.enabled = v.weight > 0f;
            }
            if (dia) AplicarAcentosDeNoche(activo ? w.y : 0f);
            if (!activo)
            {
                Neutralizar();
                foreach (Light v in ventanas) if (v) v.enabled = false;
                return;
            }
            Shader.SetGlobalVector(RespuestaMaterial, new Vector4(1, 1, 1, 0));
            if (carta) Shader.SetGlobalTexture(Mapa, carta);
            Vector4 datos = Parametros(tarde) * w.x + Parametros(noche) * w.y + Parametros(amanecer) * w.z;
            if (Nivel < Calidad.Media || !carta) datos.x = 0;
            datos.w = 1f / Mathf.Max(1f, metrosPorCarta);
            Shader.SetGlobalVector(Nubes, datos);
            Shader.SetGlobalVector(Deriva, new Vector4(.8f * distanciaNubes, .6f * distanciaNubes, 0, 0));
            Color color = tarde.multiplicadorSombra * w.x + noche.multiplicadorSombra * w.y + amanecer.multiplicadorSombra * w.z;
            Shader.SetGlobalVector(Tinte, new Vector4(color.r - 1, color.g - 1, color.b - 1, 0));
            Shader.SetGlobalVector(Ribete, new Vector4(.026f, .035f, .068f, 0) * w.y);
        }
        static Vector4 Parametros(Perfil p) => new Vector4(p.sombraDeNube, p.umbral, p.suavidad, 0);

        void IluminarNoche(float peso, bool reducido, float dt)
        {
            bool encendido = peso > .001f;
            if (!encendido && farolesApagados) { SombrasInteriores(false); return; }
            farolesApagados = !encendido;
            bool inicial = pesoDeVentanas <= .001f;
            int cupo = encendido ? CupoDisponible() : 0;
            bool recortar = encendido && (Time.unscaledTime >= proximaVisibilidad || inicial || cupo != cupoAnterior);
            if (encendido) ActualizarCentroVisible();
            if (recortar) SeleccionarLocales(cupo);
            bool fundiendo = encendido && FundirLocales(cupo, dt, inicial);
            if (!encendido) ApagarMechas();
            if (!encendido || Nivel < Calidad.Alta)
            {
                farolConSombra = siguienteFarolConSombra = -1;
                mezclaSombraFarol = 0f;
            }
            else ActualizarMezclaFarol(dt);
            SombrasInteriores(farolConSombra >= 0);
            float escolta = FactorEscolta(dt);
            ActualizarVidrios(peso * escolta);
            if (encendido) DibujarMechas(peso, escolta, reducido, dt);
            for (int i = 0; i < intensidades.Length; i++)
            {
                Light l = faroles[i];
                if (!l) continue;
                bool activo = encendido && fundidos[i] > 0f;
                if (l.enabled != activo) l.enabled = activo;
                if (l.shadows != LightShadows.None) l.shadows = LightShadows.None;
                if (!activo) continue;
                float vaiven = reducido || Nivel < Calidad.Media ? 1f : 1f + .028f * Mathf.Sin(relojFarol * 2.7f + i * 2.4f)
                    + .012f * Mathf.Sin(relojFarol * 5.1f + i);
                float potencia = intensidades[i] * peso * vaiven * escolta * Mathf.SmoothStep(0f, 1f, fundidos[i]);
                if (i == farolConSombra && l.gameObject.activeInHierarchy)
                {
                    luzBajoFarol.transform.position = l.transform.position;
                    luzBajoFarol.color = l.color;
                    luzBajoFarol.range = l.range;
                    luzBajoFarol.cullingMask = l.cullingMask;
                    luzBajoFarol.renderingLayerMask = l.renderingLayerMask;
                    // El cono toma parte de la potencia de la bombilla para proyectar su sombra.
                    float parteConSombra = potencia * (.45f * mezclaSombraFarol);
                    luzBajoFarol.intensity = parteConSombra;
                    potencia -= parteConSombra;
                }
                l.intensity = potencia;
            }
            bool proxima = farolConSombra >= 0 && faroles[farolConSombra] && faroles[farolConSombra].isActiveAndEnabled;
            if (luzBajoFarol.enabled != proxima) luzBajoFarol.enabled = proxima;
            if (!recortar && !fundiendo && peso == pesoDeVentanas && escolta == ultimaEscolta) return;
            pesoDeVentanas = peso;
            ultimaEscolta = escolta;
            for (int i = 0; i < ventanas.Length; i++)
            {
                Light l = ventanas[i];
                if (!l) continue;
                float fundido = fundidos[intensidades.Length + i];
                bool activo = encendido && fundido > 0f;
                if (l.enabled != activo) l.enabled = activo;
                if (activo) l.intensity = 4.5f * peso * escolta * Mathf.SmoothStep(0f, 1f, fundido);
            }
        }
    }
}
