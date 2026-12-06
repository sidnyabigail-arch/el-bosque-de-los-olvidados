using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace ElBosque.Combat
{
    /// <summary>Ejecuta una orden sobre una huella fija. En las ondas sólo hiere la sección que aflora.</summary>
    [DefaultExecutionOrder(30)]
    public sealed class AtaquesConservador : MonoBehaviour
    {
        public enum Patron { Irrupcion, Barrido, Cerco }
        public enum Fase { Reposo, Aviso, Golpe, Retirada }

        [SerializeField] Health gato;
        [SerializeField] Material madera;
        [SerializeField] Material aviso;

        const int MaxRaices = 9;
        const float Brote = .052f;
        const float Retirada = .18f;
        readonly HuellaRaicesConservador[] huellas = new HuellaRaicesConservador[3];
        readonly Transform[] raices = new Transform[MaxRaices];
        readonly MeshFilter[] filtros = new MeshFilter[MaxRaices];
        readonly MeshRenderer[] cortezas = new MeshRenderer[MaxRaices];
        readonly float[] alturas = new float[MaxRaices];
        readonly float[] rumbos = new float[MaxRaices];

        Transform grupo;
        IrrupcionDeRaices irrupcion;
        CarcelDeRaices carcel;
        MeshFilter filtroAviso, filtroSavia;
        MeshRenderer dibujoAviso, dibujoSavia;
        float avance, contacto;
        Transform mano, marcaPalma, figuraInvocadora;

        // El contacto de la mano ocurre en el fotograma 9 del clip a 24 fps (primer fotograma = 1).
        internal float RitmoDeInvocacion => (8f / 24f) / (DuracionAviso * IrrupcionDeRaices.FraccionPalma);
        bool impactoIntentado;
        HuellaRaicesConservador Huella => huellas[(int)Actual];

        public Fase Estado { get; private set; }
        public Patron Actual { get; private set; }
        public float Tiempo { get; private set; }
        public float DuracionAviso { get; private set; }
        public Material MaterialAviso => aviso;
        internal Vector3 OrigenDeIrrupcion => irrupcion.Origen;
        internal Material MaterialMadera => madera;
        internal bool GatoEncerrado => carcel != null && carcel.Capturado;
        internal static float AvisoCerco(int presion) => .82f - .06f * Mathf.Clamp(presion, 0, 2);
        public bool Ocupado => Estado != Fase.Reposo;
        public event Action<Patron> Impacto;

        public void Configurar(Health objetivo, Material materialMadera, Material materialAviso)
        {
            gato = objetivo;
            madera = materialMadera;
            aviso = materialAviso;
            if (grupo != null)
            {
                AplicarMateriales();
                if (irrupcion) irrupcion.TenirSavia(aviso);
            }
        }

        internal void VincularMano(Animator figura)
        {
            figuraInvocadora = figura.transform;
            foreach (var hueso in figura.GetComponentsInChildren<Transform>(true))
            {
                if (hueso.name == "Mano_D") mano = hueso;
                if (hueso.name == "ContactoPalma") marcaPalma = hueso;
            }
        }

        void Start()
        {
            if (madera && aviso) Preparar();
        }

        public bool Ordenar(Patron patron, Vector3 puntoSuelo, Vector3 direccion) =>
            Ordenar(patron, puntoSuelo, direccion, 0);

        public bool Ordenar(Patron patron, Vector3 puntoSuelo, Vector3 direccion, int presion) =>
            IniciarOrden(patron, puntoSuelo, direccion, presion, 10.2f);

        internal bool OrdenarRemate(Vector3 punto, Vector3 direccion, int presion) =>
            IniciarOrden(Patron.Irrupcion, punto, direccion, presion, 23f);

        internal bool PrepararCerco()
        {
            if (carcel != null) return true;
            Preparar();
            var modelo = Resources.Load<GameObject>("Conservador/CarcelDeRaices");
            var suelo = Resources.Load<Material>("Conservador/FracturaDelCerco");
            if (!modelo || !suelo) return false;
            carcel = new CarcelDeRaices(grupo, modelo, suelo);
            return true;
        }

        bool IniciarOrden(Patron patron, Vector3 puntoSuelo, Vector3 direccion, int presion, float alcance)
        {
            if (!isActiveAndEnabled || Ocupado || !gato || !gato.IsAlive || !madera || !aviso ||
                (uint)patron >= huellas.Length) return false;
            Preparar();
            if (patron == Patron.Irrupcion && (!irrupcion || irrupcion.gameObject.activeSelf || !mano)) return false;
            if (patron == Patron.Cerco && !PrepararCerco()) return false;
            int nivel = Mathf.Clamp(presion, 0, 2);
            Actual = patron;
            Estado = Fase.Aviso;
            Tiempo = 0f;
            impactoIntentado = false;
            switch (patron)
            {
                case Patron.Irrupcion:
                    DuracionAviso = .83f - .06f * nivel;
                    avance = .40f;
                    contacto = .13f;
                    break;
                case Patron.Barrido:
                    DuracionAviso = .75f - .06f * nivel;
                    avance = .34f;
                    contacto = .14f;
                    break;
                default:
                    DuracionAviso = AvisoCerco(nivel);
                    avance = 0f;
                    contacto = .22f;
                    break;
            }
            avance *= 1f - nivel*.07f;
            direccion.y = 0f;
            grupo.SetPositionAndRotation(puntoSuelo + Vector3.up*.028f,
                Quaternion.LookRotation(direccion.sqrMagnitude > .0001f ? direccion : Vector3.forward));
            grupo.gameObject.SetActive(true);
            bool barrido = patron == Patron.Barrido;
            dibujoAviso.enabled = barrido;
            dibujoSavia.enabled = false;
            if (barrido)
            {
                filtroAviso.sharedMesh = Huella.Marca;
                filtroSavia.sharedMesh = Huella.SaviaEnSuelo;
            }
            for (int i = 0; i < MaxRaices; i++)
            {
                bool usada = barrido && i < Huella.Cantidad;
                raices[i].gameObject.SetActive(usada);
                if (!usada) continue;
                float t = (i + .5f) / Huella.Cantidad;
                filtros[i].sharedMesh = Huella.Raiz;
                raices[i].localPosition = Huella.Punto(t, 0f);
                rumbos[i] = Mathf.Lerp(-67f, 67f, t) + 90f;
                alturas[i] = .90f + t * .24f;
            }
            if (patron == Patron.Cerco)
            {
                carcel.Iniciar(aviso.GetColor("_BaseColor"));
                carcel.Avanzar(0f, DuracionAviso, gato.transform.position);
            }
            else if (patron == Patron.Irrupcion)
                irrupcion.Iniciar(puntoSuelo, grupo.forward, DuracionAviso, avance, Brote, aviso.GetColor("_BaseColor"), alcance);
            else Animar();
            return true;
        }

        public void Cancelar()
        {
            if (irrupcion) irrupcion.Cancelar();
            carcel?.Cancelar();
            TerminarOrden();
        }

        void TerminarOrden()
        {
            Estado = Fase.Reposo;
            Tiempo = 0f;
            if (grupo) grupo.gameObject.SetActive(false);
        }

        void Update()
        {
            if (!Ocupado) return;
            if (!gato || !gato.IsAlive) { Cancelar(); return; }
            if (Time.deltaTime <= 0f) return;
            Tiempo += Time.deltaTime;
            float edad = Tiempo - DuracionAviso;
            if (edad >= 0f && Estado == Fase.Aviso)
            {
                Estado = Fase.Golpe;
                Impacto?.Invoke(Actual);
                if (Estado != Fase.Golpe) return;
            }
            if (Actual == Patron.Cerco)
            {
                if (carcel.Avanzar(Tiempo, DuracionAviso, gato.transform.position))
                {
                    carcel.Cancelar();
                    TerminarOrden();
                }
                return;
            }
            if (edad >= avance + Brote + contacto)
            {
                Estado = Fase.Retirada;
                dibujoAviso.enabled = false;
                if (edad >= avance + Brote + contacto + Retirada) { TerminarOrden(); return; }
            }
            Animar();
            if (Estado == Fase.Golpe && Actual != Patron.Irrupcion) ComprobarContacto(edad);
        }

        void LateUpdate()
        {
            if (!irrupcion || !irrupcion.gameObject.activeSelf || Time.deltaTime <= 0f) return;
            if (!gato || !gato.IsAlive) { irrupcion.Cancelar(); return; }
            // LateUpdate ve la palma una vez evaluado el Animator, también durante un eco.
            Vector3 palma = marcaPalma ? marcaPalma.position : mano.TransformPoint(irrupcion.CentroPalmaEnMano);
            irrupcion.Avanzar(Time.deltaTime, palma, transform.position.y, figuraInvocadora);
            if (irrupcion.Alcanza(gato.transform.position)) Herir(gato.transform.position);
        }

        void ComprobarContacto(float edad)
        {
            if (impactoIntentado) return;
            Vector3 pie = gato.transform.position;
            Vector3 local = grupo.InverseTransformPoint(pie);
            if (local.y < -.30f || local.y > 1.35f || !Huella.Alcanza(local,out float t)) return;
            float golpeLocal = edad - avance*t - Brote;
            if (golpeLocal < 0f || golpeLocal >= contacto) return;
            // Atravesar el frente durante la invulnerabilidad consume este golpe.
            impactoIntentado = true;
            Herir(pie);
        }

        void Herir(Vector3 pie)
        {
            Vector3 direccion = Vector3.ProjectOnPlane(pie-transform.position,Vector3.up);
            gato.TakeHit(new Hit { Source = gameObject, Amount = 1, Knockback = .45f,
                Direction = direccion.sqrMagnitude > .0001f ? direccion.normalized : grupo.forward,
                Point = pie+Vector3.up*.45f, HasPoint = true });
        }

        void Animar()
        {
            float edad = Tiempo - DuracionAviso;
            if (Actual == Patron.Irrupcion) return;
            dibujoSavia.enabled = Estado == Fase.Golpe && Huella.DibujarSavia(edad-Brote,avance,contacto);
            float carga = Mathf.SmoothStep(0f,1f,Tiempo/DuracionAviso);
            for (int i = 0; i < Huella.Cantidad; i++)
            {
                float t = (i+.5f)/Huella.Cantidad;
                float local = edad-avance*t;
                float ataque = Mathf.SmoothStep(0f,1f,local/(Brote*1.6f));
                float caida = Mathf.SmoothStep(0f,1f,(local-Brote-contacto)/Retirada);
                float brote = .012f + carga*.065f;
                float alto = Mathf.Lerp(brote,1f,ataque)*(1f-caida);
                Transform raiz = raices[i];
                raiz.localRotation = Quaternion.Euler(0f, rumbos[i] + Mathf.Lerp(-23f,16f,ataque), 0f);
                float ancho = Mathf.Lerp(.36f,1f,Mathf.Sqrt(alto));
                raiz.localScale = new Vector3(ancho,Mathf.Max(.001f,alturas[i]*alto),ancho);
            }
        }

        void Preparar()
        {
            if (grupo) return;
            var zona = new GameObject("Raíces del Conservador · huella fijada");
            if (zona.scene != gameObject.scene) SceneManager.MoveGameObjectToScene(zona,gameObject.scene);
            zona.SetActive(false);
            grupo = zona.transform;
            filtroAviso = zona.AddComponent<MeshFilter>();
            dibujoAviso = zona.AddComponent<MeshRenderer>();
            dibujoAviso.shadowCastingMode = ShadowCastingMode.Off;
            dibujoAviso.receiveShadows = false;
            var pulso = new GameObject("Frente de savia");
            pulso.transform.SetParent(grupo,false);
            pulso.transform.localPosition = Vector3.up*.005f;
            filtroSavia = pulso.AddComponent<MeshFilter>();
            dibujoSavia = pulso.AddComponent<MeshRenderer>();
            dibujoSavia.shadowCastingMode = ShadowCastingMode.Off;
            dibujoSavia.receiveShadows = false;
            huellas[(int)Patron.Irrupcion] = new HuellaRaicesConservador(Patron.Irrupcion);
            huellas[(int)Patron.Barrido] = new HuellaRaicesConservador(Patron.Barrido);
            for (int i=0; i<MaxRaices; i++)
            {
                var pieza = new GameObject("Brote " + (i+1));
                raices[i] = pieza.transform;
                pieza.transform.SetParent(grupo,false);
                filtros[i] = pieza.AddComponent<MeshFilter>();
                cortezas[i] = pieza.AddComponent<MeshRenderer>();
                cortezas[i].shadowCastingMode = ShadowCastingMode.Off;
            }
            var modelo = Resources.Load<GameObject>("Conservador/Irrupcion");
            if (modelo)
            {
                var instancia = Instantiate(modelo);
                if (instancia.scene != gameObject.scene) SceneManager.MoveGameObjectToScene(instancia, gameObject.scene);
                irrupcion = instancia.GetComponent<IrrupcionDeRaices>();
                irrupcion.Preparar(aviso, huellas[(int)Patron.Irrupcion]);
                irrupcion.Cancelar();
            }
            else Debug.LogError("Falta el efecto de la irrupción del Conservador.", this);
            AplicarMateriales();
        }

        void AplicarMateriales()
        {
            dibujoAviso.sharedMaterial = aviso;
            dibujoSavia.sharedMaterial = aviso;
            var par = new[] { madera, aviso };
            foreach (var corteza in cortezas) corteza.sharedMaterials = par;
        }

        void OnDisable() => Cancelar();

        void OnDestroy()
        {
            if (grupo) Destroy(grupo.gameObject);
            if (irrupcion) Destroy(irrupcion.gameObject);
            foreach (var huella in huellas)
            {
                if (huella == null) continue;
                Destroy(huella.Marca);
                Destroy(huella.SaviaEnSuelo);
                Destroy(huella.Raiz);
            }
        }
    }
}
