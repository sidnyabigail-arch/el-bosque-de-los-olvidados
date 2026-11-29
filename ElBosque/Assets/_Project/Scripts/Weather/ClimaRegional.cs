using System.IO;
using System.IO.Compression;
using ElBosque.Audio;
using ElBosque.Cameras;
using UnityEngine;
using UnityEngine.Profiling;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace ElBosque.Weather
{
    public enum CalidadClima { Apagada, Baja, Media, Alta }

    /// <summary>Precipitación del Pantano y de las Cumbres. Una malla fija de semillas por cámara
    /// y una carta cenital de las superficies que interceptan la precipitación.</summary>
    [DisallowMultipleComponent, DefaultExecutionOrder(200)]
    public sealed class ClimaRegional : MonoBehaviour
    {
        public static CalidadClima Nivel { get; set; } = CalidadClima.Alta;
        public static bool Activo { get; set; } = true;
        public const string Recurso = "Clima/PrecipitacionRegional";

        [SerializeField] Shader sombreador;
        [SerializeField] AudioClip lluvia;

        const int Semillas = 2048;
        public const int Resolucion = 1024;
        static readonly int Mojado = Shader.PropertyToID("_ElBosqueMojado");
        static readonly int Carta = Shader.PropertyToID("_Carta");
        static readonly int Rectangulo = Shader.PropertyToID("_Rectangulo");
        static readonly int Foco = Shader.PropertyToID("_Foco");
        static readonly int Ajuste = Shader.PropertyToID("_Ajuste");
        static ClimaRegional dueña;
        Camera camara;
        CameraRigISO iso;
        AudioSource sonido;
        MeshRenderer trazos;
        Material material;
        Mesh semillas;
        Texture2D alturas;
        public Texture2D CartaDeAlturas => alturas;
        bool nieve;
        float reloj;

        public static bool TieneClima(Scene escena) => (escena.name == "PantanoOlvido" || escena.name == "CumbresEco") &&
            escena.path == "Assets/_Project/Scenes/" + escena.name + ".unity";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reinicia()
        {
            dueña = null;
            Activo = true;
            Nivel = CalidadClima.Alta;
            Shader.SetGlobalFloat(Mojado, 0f);
            SceneManager.sceneLoaded -= AlCargar;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Escucha() => SceneManager.sceneLoaded += AlCargar;

        static void AlCargar(Scene escena, LoadSceneMode modo)
        {
            if (!TieneClima(escena)) return;
            foreach (var raiz in escena.GetRootGameObjects())
                if (raiz.TryGetComponent<ClimaRegional>(out _)) return;
            var plantilla = Resources.Load<GameObject>(Recurso);
            if (plantilla != null)
            {
                var instancia = Instantiate(plantilla);
                instancia.name = "Clima";
                SceneManager.MoveGameObjectToScene(instancia, escena);
            }
        }

        void Start()
        {
            var escena = gameObject.scene;
            if (!TieneClima(escena) || sombreador == null || !sombreador.isSupported)
            {
                enabled = false;
                return;
            }
            nieve = escena.name == "CumbresEco";
            foreach (var raiz in escena.GetRootGameObjects())
            {
                var rig = raiz.GetComponentInChildren<CameraRigISO>();
                if (rig != null) { iso = rig; camara = rig.GetComponent<Camera>(); }
            }
            if (camara == null || iso == null) { enabled = false; return; }

            var campo = new GameObject(nieve ? "Copos al viento" : "Lluvia, gotas y salpicaduras");
            campo.transform.SetParent(transform, false);
            semillas = CrearSemillas();
            campo.AddComponent<MeshFilter>().sharedMesh = semillas;
            material = new Material(sombreador) { name = "Clima de " + escena.name };
            trazos = campo.AddComponent<MeshRenderer>();
            trazos.sharedMaterial = material;
            trazos.shadowCastingMode = ShadowCastingMode.Off;
            trazos.receiveShadows = false;
            trazos.lightProbeUsage = LightProbeUsage.Off;
            trazos.reflectionProbeUsage = ReflectionProbeUsage.Off;
            trazos.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            trazos.enabled = false;
            if (Activo && Nivel != CalidadClima.Apagada) PreparaCarta();
            if (!nieve && lluvia != null)
            {
                sonido = campo.AddComponent<AudioSource>();
                sonido.playOnAwake = false;
                sonido.clip = lluvia;
                sonido.loop = true;
                sonido.spatialBlend = 0f;
            }
        }

        void LateUpdate()
        {
            if (trazos == null) return;
            bool activa = Activo && Nivel != CalidadClima.Apagada && gameObject.scene == SceneManager.GetActiveScene();
            if (!activa)
            {
                if (trazos.enabled) Apaga();
                return;
            }
            if (alturas == null) PreparaCarta();
            if (!trazos.enabled)
            {
                trazos.enabled = true;
                dueña = this;
                Shader.SetGlobalFloat(Mojado, nieve ? 0f : .82f);
                if (sonido != null) sonido.Play();
            }
            if (sonido != null) sonido.volume = .34f * GameAudio.AmbienceVolume;
            if (Time.deltaTime <= 0f) return;

            Profiler.BeginSample("ClimaRegional.Actualizar");
            // El foco ISO también sigue al gato durante TER/INS; en perspectiva se adelanta la
            // caja para cubrir el fondo y conservar precipitación cercana al objetivo.
            Vector3 foco = iso.Pose.Focus;
            Vector3 posicion = camara.transform.position;
            var dir = Vector3.ProjectOnPlane(camara.transform.forward, Vector3.up);
            var adelantado = posicion + dir * 7f;
            adelantado.y = Mathf.Lerp(foco.y, posicion.y, .30f);
            // Durante la mezcla el director ya marca perspectiva aunque la cámara aún esté
            // a 40 m en su posición ISO. El desplazamiento crece al acercarse el objetivo.
            float cerca = 1f - Mathf.SmoothStep(0f, 1f,
                Mathf.InverseLerp(6f, 17f, Vector3.Distance(posicion, foco)));
            foco = Vector3.Lerp(foco, adelantado, cerca);
            bool reducido = Vfx.Vfx.ReducedMotion;
            reloj += Time.deltaTime * (reducido ? .62f : 1f);
            float densidad = Nivel == CalidadClima.Alta ? 1f : Nivel == CalidadClima.Media ? .62f : .32f;
            material.SetVector(Foco, new Vector4(foco.x, foco.y, foco.z, reloj));
            material.SetVector(Ajuste, new Vector4(nieve ? 1f : 0f, densidad * (reducido ? .30f : 1f),
                reducido ? .35f : 1f, 0f));
            trazos.transform.position = foco;
            Profiler.EndSample();
        }

        public static Vector4 RectanguloCarta(bool nieve) => nieve
            ? new Vector4(-44f, -46f, 1f / 118f, 1f / 128f)
            : new Vector4(-50f, -54f, 1f / 100f, 1f / 112f);

        void PreparaCarta()
        {
            var recurso = Resources.Load<TextAsset>("Clima/Alturas" + gameObject.scene.name);
            if (!recurso)
            {
                enabled = false;
                throw new FileNotFoundException("Falta la carta de precipitación de " + gameObject.scene.name);
            }
            // Ya horneada desde arriba. Evita reenviar las miles de piezas de la región durante la partida.
            var datos = new byte[Resolucion * Resolucion * 2];
            using (var archivo = new MemoryStream(recurso.bytes))
            using (var gzip = new GZipStream(archivo, CompressionMode.Decompress))
            {
                for (int pos = 0; pos < datos.Length;)
                {
                    int n = gzip.Read(datos, pos, datos.Length - pos);
                    if (n == 0) throw new EndOfStreamException("Carta de clima incompleta.");
                    pos += n;
                }
            }
            alturas = new Texture2D(Resolucion, Resolucion, TextureFormat.RHalf, false, true)
            {
                name = "Altura de techos, copas y suelo",
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp
            };
            alturas.LoadRawTextureData(datos);
            alturas.Apply(false, true);
            material.SetVector(Rectangulo, RectanguloCarta(nieve));
            material.SetTexture(Carta, alturas);
        }

        static Mesh CrearSemillas()
        {
            var azar = new System.Random(17631);
            var posiciones = new Vector3[Semillas * 4];
            var esquinas = new Vector2[posiciones.Length];
            var variacion = new Color32[posiciones.Length];
            var indices = new int[Semillas * 6];
            for (int i = 0; i < Semillas; i++)
            {
                int p = i * 4, t = i * 6;
                var semilla = new Vector3((float)azar.NextDouble(), (float)azar.NextDouble(), (float)azar.NextDouble());
                var color = new Color32((byte)azar.Next(256), (byte)azar.Next(256), (byte)azar.Next(256), 255);
                for (int j = 0; j < 4; j++)
                {
                    posiciones[p + j] = semilla;
                    variacion[p + j] = color;
                    esquinas[p + j] = new Vector2((j == 1 || j == 2) ? 1 : -1, j >= 2 ? 1 : -1);
                }
                indices[t] = p; indices[t + 1] = p + 1; indices[t + 2] = p + 2;
                indices[t + 3] = p; indices[t + 4] = p + 2; indices[t + 5] = p + 3;
            }
            var mesh = new Mesh { name = "Semillas de precipitación en el mundo", vertices = posiciones,
                uv = esquinas, colors32 = variacion, triangles = indices, bounds = new Bounds(Vector3.zero, new Vector3(40f, 30f, 40f)) };
            mesh.UploadMeshData(true);
            return mesh;
        }

        void Apaga()
        {
            if (trazos) trazos.enabled = false;
            if (sonido) sonido.Stop();
            if (dueña == this) { Shader.SetGlobalFloat(Mojado, 0f); dueña = null; }
        }

        void OnDisable() => Apaga();

        void OnDestroy()
        {
            if (alturas) Destroy(alturas);
            if (material) Destroy(material);
            if (semillas) Destroy(semillas);
        }
    }
}
