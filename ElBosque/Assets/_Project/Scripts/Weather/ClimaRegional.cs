using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Rendering;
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
        CameraZone vestibulo, galeria;
        AudioSource sonido;
        MeshRenderer trazos;
        Material material;
        Mesh semillas;
        Texture2D alturas;
        bool nieve;
        float reloj, edad;
        float humedad, deposito;
        ReflectionSurface reflejos;
        OndasPisadas ondas;
        readonly Dictionary<Collider, bool> suelosNevables = new();
        MantoNieve manto;
        public Texture2D CartaDeAlturas => alturas;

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
                if (!nieve && !reflejos) raiz.TryGetComponent(out reflejos);
                var rig = raiz.GetComponentInChildren<CameraRigISO>();
                if (rig != null) { iso = rig; camara = rig.GetComponent<Camera>(); }
            }
            if (camara == null || iso == null) { enabled = false; return; }

            if (nieve)
                foreach (var zona in CameraZone.All)
                {
                    if (zona.gameObject.scene != escena) continue;
                    if (zona.ZoneId == "cumbres.Vestíbulo") vestibulo = zona;
                    else if (zona.ZoneId == "cumbres.Galería") galeria = zona;
                }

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
            bool enEstaRegion = gameObject.scene == SceneManager.GetActiveScene();
            bool activa = Activo && Nivel != CalidadClima.Apagada && enEstaRegion;
            if (!activa)
            {
                if (dueña == this || trazos.enabled) Apaga();
                if (!enEstaRegion && edad > 0f)
                {
                    edad = reloj = 0f;
                    manto?.Reiniciar();
                }
                return;
            }
            if (alturas == null) PreparaCarta();
            if (dueña != this)
            {
                dueña = this;
                Shader.SetGlobalFloat(Mojado, 0f);
            }
            float dt = Time.deltaTime;
            edad += dt;
            float intensidad = nieve ? 1f : Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(6f, 16f, edad));
            humedad = nieve ? 0f : .82f * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(8f, 30f, edad));
            Shader.SetGlobalFloat(Mojado, humedad);
            // La estancia sigue teniendo techo durante una inspección o una cinemática;
            // el modo de la cámara puede cambiar sin que se haya movido el gato.
            bool bajoTecho = false;
            if (nieve && iso.Target)
            {
                Vector3 pies = iso.Target.position;
                bajoTecho = (vestibulo && vestibulo.Contains(pies,false)) || (galeria && galeria.Contains(pies,false));
            }
            trazos.enabled = intensidad > 0f && !bajoTecho;
            if (sonido)
            {
                sonido.volume = .34f * intensidad * GameAudio.AmbienceVolume;
                if (intensidad > 0f && !sonido.isPlaying && dt > 0f) sonido.Play();
            }
            if (nieve)
            {
                deposito = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(edad / 92f));
                manto ??= new MantoNieve(transform, alturas);
                manto.Actualizar(edad, deposito);
            }
            ondas?.Actualizar(dt);
            if (dt <= 0f || !trazos.enabled) return;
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
            material.SetVector(Ajuste, new Vector4(nieve ? 1f : 0f, densidad * intensidad * (reducido ? .30f : 1f),
                reducido ? .35f : 1f, 0f));
            trazos.transform.position = foco;
            Profiler.EndSample();
        }

        // Una capa fina ya admite una huella; el crujido domina sólo cuando el depósito gana espesor.
        internal float MezclaDePisada(float capa, bool charco) => nieve
            ? Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(.12f, .78f, capa))
            : capa * (charco ? 1f : .77f);

        internal string SonidoPisada => nieve ? SoundKeys.StepSnow : SoundKeys.StepWet;

        internal static ClimaRegional EnEscena(Scene escena) =>
            Activo && Nivel != CalidadClima.Apagada && dueña && dueña.gameObject.scene == escena &&
            escena == SceneManager.GetActiveScene() ? dueña : null;

        // El horneado dibuja estas piezas. La rampa transitable de cada escalera cuelga de su pieza visible.
        public static bool RecibeManto(string nombre) =>
            nombre.StartsWith("Cumbres_Risco_Ladera_", StringComparison.Ordinal) ||
            nombre.StartsWith("Cumbres_Risco_Asiento_", StringComparison.Ordinal) ||
            nombre.StartsWith("Cumbres_Terraza_", StringComparison.Ordinal) ||
            nombre.StartsWith("Cumbres_Sendero_", StringComparison.Ordinal) ||
            nombre.StartsWith("Cumbres_Encuentro_", StringComparison.Ordinal) ||
            nombre.StartsWith("Cumbres_Borde_", StringComparison.Ordinal) ||
            nombre.StartsWith("Cornisa_De_Granito", StringComparison.Ordinal) ||
            nombre.StartsWith("Laja_De_Cornisa", StringComparison.Ordinal) ||
            nombre.StartsWith("Bloque_Rodado", StringComparison.Ordinal) || nombre.StartsWith("Piedra_De_Poza", StringComparison.Ordinal) ||
            nombre == "Cumbres_Acceso_Sobre_El_Umbral" || nombre == "Cumbres_Banqueta_Del_Patio_Medio" ||
            nombre == "Cumbres_Risco_Basamento_De_Terrazas" || nombre == "Escalera_Al_Taller" ||
            nombre == "Puente_Bajo" || nombre == "Puente_Alto";

        bool TieneManto(Collider suelo)
        {
            if (suelosNevables.TryGetValue(suelo, out bool recibe)) return recibe;
            for (var pieza = suelo.transform; pieza && !recibe; pieza = pieza.parent)
                recibe = RecibeManto(pieza.name);
            suelosNevables.Add(suelo, recibe);
            return recibe;
        }

        internal float CapaEn(RaycastHit apoyo, out bool charco)
        {
            charco = false;
            if (!alturas || apoyo.normal.y < .45f || (nieve ? deposito : humedad) <= .002f) return 0f;
            Vector3 sitio = apoyo.point;
            Vector4 rect = RectanguloCarta(nieve);
            float u = (sitio.x - rect.x) * rect.z, v = (sitio.z - rect.y) * rect.w;
            if (u < 0f || u >= 1f || v < 0f || v >= 1f) return 0f;
            float cota = alturas.GetPixel((int)(u * alturas.width), (int)(v * alturas.height)).r * 128f - 60f;
            float techo = cota - sitio.y;
            if (nieve)
            {
                if (Mathf.Abs(techo) > .27f || !TieneManto(apoyo.collider)) return 0f;
                float cielo = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(.10f, .27f, techo));
                return cielo * deposito * (manto == null ? 1f : manto.NieveEnSenda(sitio, rect));
            }
            // En las juntas el atlas puede ver el agua más abajo. Sólo una cubierta superior intercepta la lluvia.
            float expuesto = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(.13f, .42f, techo));
            if (expuesto <= 0f) return 0f;
            charco = reflejos && reflejos.EsCharcoDeLluvia(sitio);
            return expuesto * (humedad / .82f);
        }

        internal void Pisar(RaycastHit apoyo, Vector3 direccion, float velocidad, float cantidad, bool charco)
        {
            if (nieve)
                manto?.ImprimirPaso(edad, apoyo.point, direccion);
            else
            {
                ondas ??= new OndasPisadas(transform);
                ondas.Emitir(apoyo.point, apoyo.normal, direccion, velocidad, cantidad, charco);
            }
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
            alturas.Apply(false, false);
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
            manto?.Ocultar();
            ondas?.Limpiar();
            if (dueña == this) { Shader.SetGlobalFloat(Mojado, 0f); dueña = null; }
        }

        void OnDisable() => Apaga();

        void OnDestroy()
        {
            manto?.Liberar();
            ondas?.Liberar();
            if (alturas) Destroy(alturas);
            if (material) Destroy(material);
            if (semillas) Destroy(semillas);
        }
    }
}
