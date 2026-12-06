using System;
using ElBosque.Core;
using ElBosque.Player;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Ambient
{
    /// <summary>Una bandada o un emisor comparte su rincón con el escenario. La CPU solo envía
    /// el reloj del juego, la fase y la posición del gato. Las alas y el vuelo se animan en los vértices.</summary>
    [DisallowMultipleComponent]
    [RequireComponent(typeof(MeshFilter), typeof(MeshRenderer))]
    public sealed class VidaAmbiental : MonoBehaviour
    {
        public enum Especie { Mariposa, Polen, Luciernaga, Polilla, Humo, Libelula, Fatuo, Espora, Gota, Pez, Burbuja, Ave, Petalo }
        public enum Horario { Siempre, Diurno, Nocturno, FarolDePip, CasaDePip }
        public enum Nivel { Apagado, Bajo, Medio, Alto }

        [Serializable]
        public struct Habitat
        {
            public Especie especie;
            public Horario horario;
            public Vector3 centro;
            public float radio, altura, tamano;
            public int cantidad;
        }

        [SerializeField] Shader dibujo;
        [SerializeField] Habitat[] habitats;
        [SerializeField] TimeOfDay dia;
        [SerializeField] CatMotor gato;
        [SerializeField] Light farolPip;
        [SerializeField] GameObject[] bocanadasAnteriores;
        [SerializeField] ParticleSystemRenderer[] luciernagasDelSendero;
        [SerializeField] ParticleSystemRenderer[] hojasYPetalos;

        public static bool Activada { get; set; } = true;
        public static Nivel Calidad { get; set; } = Nivel.Alto;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void RestablecerCalidad()
        {
            Activada = true;
            Calidad = Nivel.Alto;
        }

        static readonly ProfilerMarker Muestra = new ProfilerMarker("ElBosque.VidaAmbiental");
        static readonly int Estado = Shader.PropertyToID("_VidaEstado");
        static readonly int Gato = Shader.PropertyToID("_VidaGato");
        static readonly int Farol = Shader.PropertyToID("_VidaFarol");
        Material material;
        Mesh malla;
        MeshRenderer dibujoEscena;
        float reloj;
        bool reemplazo;
        bool luciernagasTapadas;
        bool hojasTapadas;
        AlasDeJardin alas;
        FaunaDeAguaYAire fauna;

        public int Individuos => (malla != null ? malla.vertexCount / 4 : 0) + (alas?.Individuos ?? 0) + (fauna ? fauna.Individuos : 0);
        public float Reloj => reloj;

        public void Configurar(Shader shader, Habitat[] grupos, TimeOfDay fase, CatMotor jugador, Light luzDePip,
            GameObject[] humo, ParticleSystemRenderer[] luciernagas, ParticleSystemRenderer[] hojas)
        {
            dibujo = shader;
            habitats = grupos;
            dia = fase;
            gato = jugador;
            farolPip = luzDePip;
            bocanadasAnteriores = humo;
            luciernagasDelSendero = luciernagas;
            hojasYPetalos = hojas;
        }

        void Awake()
        {
            dibujoEscena = GetComponent<MeshRenderer>();
            if (dibujo == null || habitats == null || habitats.Length == 0) return;
            material = new Material(dibujo) { name = "Vida pintada de la región" };
            // El lote del lago vive bajo AguaClara (cola 2990); la espuma y la hondura lo cubren.
            if (gameObject.scene.name == "AldeaSumergida") material.renderQueue = (int)RenderQueue.Transparent - 12;
            alas = AlasDeJardin.Crear(transform, habitats, hojasYPetalos, farolPip);
            fauna = FaunaDeAguaYAire.Crear(transform, habitats);
            malla = ConstruirMalla();
            GetComponent<MeshFilter>().sharedMesh = malla;
            dibujoEscena.sharedMaterial = material;
            dibujoEscena.shadowCastingMode = ShadowCastingMode.Off;
            dibujoEscena.lightProbeUsage = LightProbeUsage.Off;
            dibujoEscena.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }

        void LateUpdate()
        {
            if (material == null) return;
            using (Muestra.Auto())
            {
                bool visible = Activada && Calidad != Nivel.Apagado;
                bool noche = dia != null && dia.Current == TimeOfDay.Phase.Night;
                bool reducido = Vfx.Vfx.ReducedMotion;
                bool dibujarLote = visible && malla.vertexCount != 0;
                if (dibujoEscena.enabled != dibujarLote) dibujoEscena.enabled = dibujarLote;
                CambiarHumo(visible);
                TaparParticulas(luciernagasDelSendero, visible && (!noche || reducido), ref luciernagasTapadas);
                TaparParticulas(hojasYPetalos, reducido && visible, ref hojasTapadas);
                if (visible) reloj += Time.deltaTime * (reducido ? 0.26f : 1f);
                float densidad = Calidad == Nivel.Alto ? 1f : Calidad == Nivel.Medio ? 0.67f : 0.36f;
                if (reducido) densidad *= 0.45f;
                Vector3 posicionGato = gato ? gato.transform.position : new Vector3(10000f, 0f, 10000f);
                bool farolEncendido = farolPip != null && farolPip.isActiveAndEnabled;
                alas?.Actualizar(visible, reloj, densidad, noche, reducido, posicionGato, farolEncendido);
                if (fauna) fauna.Actualizar(reloj, visible, densidad, reducido);
                if (!dibujarLote) return;
                material.SetVector(Estado, new Vector4(reloj, densidad, noche ? 1f : 0f, reducido ? 0.33f : 1f));
                material.SetVector(Gato, posicionGato);
                material.SetVector(Farol, new Vector4(farolEncendido ? 1f : 0f,
                    farolPip != null && farolPip.gameObject.activeInHierarchy ? 1f : 0f, 0f, 0f));
            }
        }

        // Se presta el lugar de las viejas esferas al humo pintado solamente durante Play.
        // Guardamos referencias solo de grupos habilitados al construir la escena.
        void CambiarHumo(bool sustituir)
        {
            if (reemplazo == sustituir) return;
            reemplazo = sustituir;
            foreach (GameObject grupo in bocanadasAnteriores)
                if (grupo != null) grupo.SetActive(!sustituir);
        }

        static void TaparParticulas(ParticleSystemRenderer[] sistemas, bool ocultar, ref bool previo)
        {
            if (previo == ocultar || sistemas == null) return;
            previo = ocultar;
            foreach (ParticleSystemRenderer sistema in sistemas)
                if (sistema != null) sistema.forceRenderingOff = ocultar;
        }

        void OnDisable()
        {
            alas?.Ocultar();
            if (fauna) fauna.Actualizar(reloj, false, 0, false);
            CambiarHumo(false);
            TaparParticulas(luciernagasDelSendero, false, ref luciernagasTapadas);
            TaparParticulas(hojasYPetalos, false, ref hojasTapadas);
            if (dibujoEscena != null) dibujoEscena.enabled = false;
        }

        void OnDestroy()
        {
            alas?.Liberar();
            if (material != null) Destroy(material);
            if (malla != null) Destroy(malla);
        }

        bool TieneModelo(Especie especie) =>
            especie == Especie.Mariposa || especie == Especie.Polilla || (alas != null && especie == Especie.Petalo) ||
            (fauna && (especie == Especie.Pez || especie == Especie.Ave));

        Mesh ConstruirMalla()
        {
            int n = 0;
            foreach (Habitat h in habitats)
                if (!TieneModelo(h.especie)) n += h.cantidad;
            var centros = new Vector3[4 * n];
            var esquinas = new Vector2[4 * n];
            var figuras = new Vector4[4 * n];
            var escalas = new Vector2[4 * n];
            var triangulos = new int[6 * n];
            var azar = new System.Random(28409);
            var uv = new[] { Vector2.zero, Vector2.right, Vector2.one, Vector2.up };
            int k = 0;
            foreach (Habitat h in habitats)
            {
                if (TieneModelo(h.especie)) continue;
                for (int i = 0; i < h.cantidad; i++, k++)
                {
                    float angulo = (float)azar.NextDouble() * Mathf.PI * 2f;
                    float r = Mathf.Sqrt((float)azar.NextDouble()) * h.radio;
                    var centro = h.centro + new Vector3(r * Mathf.Cos(angulo), (float)azar.NextDouble() * h.altura, r * Mathf.Sin(angulo));
                    var figura = new Vector4((int)h.especie, (float)azar.NextDouble(), (i + 0.35f) / h.cantidad, (int)h.horario);
                    var escala = new Vector2(h.tamano * (0.82f + 0.36f * (float)azar.NextDouble()), i / (float)h.cantidad);
                    for (int j = 0; j < 4; j++)
                    {
                        int v = k * 4 + j;
                        centros[v] = transform.InverseTransformPoint(centro);
                        esquinas[v] = uv[j];
                        figuras[v] = figura;
                        escalas[v] = escala;
                    }
                    int t = k * 6, v0 = k * 4;
                    triangulos[t] = triangulos[t + 3] = v0;
                    triangulos[t + 1] = v0 + 1;
                    triangulos[t + 2] = triangulos[t + 4] = v0 + 2;
                    triangulos[t + 5] = v0 + 3;
                }
            }
            var mesh = new Mesh { name = "Criaturas y partículas de ambiente" };
            mesh.vertices = centros;
            mesh.uv = esquinas;
            mesh.SetUVs(1, figuras);
            mesh.SetUVs(2, escalas);
            mesh.triangles = triangulos;
            Bounds b = mesh.bounds;
            b.Expand(18f); // Incluye el vuelo de las aves y la huida del gato en el sombreador.
            mesh.bounds = b;
            mesh.UploadMeshData(true);
            return mesh;
        }
    }
}
