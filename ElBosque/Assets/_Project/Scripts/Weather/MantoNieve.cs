using System.IO;
using System.IO.Compression;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;
using System;

namespace ElBosque.Weather
{
    // El manto utiliza las caras reales de la senda y la fábrica de piedra. Se mezcla con su color
    // conservando las juntas, y abre las pisadas en esa misma capa, también sobre las escaleras.
    sealed class MantoNieve
    {
        static readonly int Escarcha = Shader.PropertyToID("_ElBosqueNieveEnFlores");
        static readonly int Deposito = Shader.PropertyToID("_Deposito");
        static readonly int EdadAtlas = Shader.PropertyToID("_EdadAtlas");
        static readonly int Rectangulo = Shader.PropertyToID("_Rectangulo");
        static readonly int Carta = Shader.PropertyToID("_Carta");
        static readonly int Huellas = Shader.PropertyToID("_Huellas");
        static readonly int VentanaHuellas = Shader.PropertyToID("_VentanaHuellas");
        static readonly int Senda = Shader.PropertyToID("_Senda");
        static MantoNieve mantoPublicado;
        readonly Texture2D cartaRegional;
        readonly Texture2D tramos;
        float depositoPrevio = -1f, edadPrevia = -1f;
        const int Capacidad = 96;
        const float Ventana = 20f;
        const float Recubrimiento = 27f;
        readonly Vector3[] pasos = new Vector3[Capacidad]; // X, Z y orientación
        readonly float[] fechas = new float[Capacidad];
        readonly Vector3[] esquinas = new Vector3[Capacidad * 4];
        readonly MeshRenderer capa;
        readonly Mesh suelo, sellos;
        readonly Material pintura;
        readonly RenderTexture pisadas;
        readonly CommandBuffer mando;
        int escritos, siguiente;
        float ultimaImpresion;
        Vector2 origen;

        public MantoNieve(Transform padre, Texture2D carta)
        {
            var recurso = Resources.Load<TextAsset>("Clima/SuperficiesCumbres");
            var shader = Resources.Load<Shader>("Clima/MantoNieve");
            if (!recurso || !shader) throw new FileNotFoundException("Falta el suelo o el pigmento de nieve de Cumbres.");
            var camino = Resources.Load<TextAsset>("Clima/TramosDeCumbres");
            tramos = new Texture2D(2,2,TextureFormat.RGBA32,false,true) { name = "Banda de nieve pisada",
                filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
            if (!camino || !tramos.LoadImage(camino.bytes)) throw new FileNotFoundException("Falta el plano de nieve de Cumbres.");
            suelo = LeeSuperficies(recurso);
            pintura = new Material(shader) { name = "Nieve reciente y pisadas de Cumbres" };
            // La cobertura pintada de los materiales exteriores consulta el mismo techo cenital.
            cartaRegional = carta;
            pintura.SetTexture(Carta, carta);
            pintura.SetTexture(Senda, tramos);
            pintura.SetVector(Rectangulo, ClimaRegional.RectanguloCarta(true));
            var terreno = new GameObject("Nieve depositada en la senda y las terrazas");
            terreno.transform.SetParent(padre, false);
            terreno.AddComponent<MeshFilter>().sharedMesh = suelo;
            capa = terreno.AddComponent<MeshRenderer>();
            capa.sharedMaterial = pintura;
            capa.shadowCastingMode = ShadowCastingMode.Off;
            capa.lightProbeUsage = LightProbeUsage.Off;
            capa.reflectionProbeUsage = ReflectionProbeUsage.Off;
            capa.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            capa.enabled = false;
            var formato = SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.RG16)
                ? RenderTextureFormat.RG16 : RenderTextureFormat.ARGB32;
            pisadas = new RenderTexture(1536, 1536, 0, formato, RenderTextureReadWrite.Linear)
            { name = "Huellas recientes de patas", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            pisadas.Create();
            mando = new CommandBuffer { name = "Huellas sobre nieve nueva" };
            sellos = CreaSellos();
            pintura.SetTexture(Huellas, pisadas);
            // Una RT recién creada tiene contenido indefinido.
            mando.SetRenderTarget(pisadas);
            mando.ClearRenderTarget(false, true, Color.clear);
            Graphics.ExecuteCommandBuffer(mando);
        }

        static Mesh LeeSuperficies(TextAsset recurso)
        {
            using var datos = new MemoryStream(recurso.bytes);
            using var comprimido = new GZipStream(datos, CompressionMode.Decompress);
            using var entrada = new BinaryReader(comprimido);
            if (entrada.ReadInt32() != 0x3245494E) throw new InvalidDataException("Versión incorrecta del casquete de nieve.");
            int n = entrada.ReadInt32(), ni = entrada.ReadInt32();
            var bloque = new byte[checked(n * 36 + ni * 4)];
            int leido = 0;
            while (leido < bloque.Length)
            {
                int parte = comprimido.Read(bloque, leido, bloque.Length - leido);
                if (parte == 0) throw new EndOfStreamException("Malla incompleta del manto de Cumbres.");
                leido += parte;
            }
            int pos = 0;
            T[] Leer<T>(int cantidad, int bytes) where T : struct
            {
                int tamano = cantidad * bytes;
                var valores = MemoryMarshal.Cast<byte,T>(bloque.AsSpan(pos,tamano)).ToArray();
                pos += tamano;
                return valores;
            }
            var malla = new Mesh { name = "Casquetes de nieve con borde redondeado", indexFormat = n > 65535
                ? IndexFormat.UInt32 : IndexFormat.UInt16 };
            malla.vertices = Leer<Vector3>(n,12);
            malla.normals = Leer<Vector3>(n,12);
            malla.uv = Leer<Vector2>(n,8);
            malla.colors32 = Leer<Color32>(n,4);
            malla.triangles = Leer<int>(ni,4);
            var limites = malla.bounds; limites.Expand(.5f); malla.bounds = limites;
            malla.UploadMeshData(true);
            return malla;
        }

        Mesh CreaSellos()
        {
            var uv = new Vector2[esquinas.Length];
            var indices = new int[Capacidad * 6];
            for (int i = 0; i < Capacidad; i++)
            {
                int v = 4 * i, k = 6 * i;
                uv[v] = new Vector2(-1,-1); uv[v+1] = new Vector2(1,-1);
                uv[v+2] = new Vector2(1,1); uv[v+3] = new Vector2(-1,1);
                indices[k] = v; indices[k+1] = v+1; indices[k+2] = v+2;
                indices[k+3] = v; indices[k+4] = v+2; indices[k+5] = v+3;
            }
            var malla = new Mesh { name = "Sellos de las patas" };
            malla.MarkDynamic();
            malla.vertices = esquinas;
            malla.uv = uv;
            malla.triangles = indices;
            return malla;
        }

        public void Actualizar(float tiempo, float cantidad)
        {
            if (mantoPublicado != this)
            {
                Shader.SetGlobalTexture("_ElBosqueAlturasNevadas", cartaRegional);
                Shader.SetGlobalVector("_ElBosqueRectNieve", ClimaRegional.RectanguloCarta(true));
                mantoPublicado = this;
                depositoPrevio = -1f;
            }
            capa.enabled = cantidad > .002f;
            if (depositoPrevio != cantidad) { pintura.SetFloat(Deposito, cantidad); Shader.SetGlobalFloat(Escarcha, cantidad); depositoPrevio = cantidad; }
            float edad = Mathf.Clamp01((tiempo - ultimaImpresion) / Recubrimiento);
            if (edadPrevia != edad) { pintura.SetFloat(EdadAtlas, edad); edadPrevia = edad; }
        }

        public float NieveEnSenda(Vector3 punto, Vector4 rect)
        {
            Color tramo = tramos.GetPixelBilinear((punto.x-rect.x)*rect.z,(punto.z-rect.y)*rect.w);
            float altura = Mathf.Abs(tramo.g*32f-8f-punto.y);
            float recorrido = tramo.r * (1f-Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(.20f,.57f,altura)));
            return 1f-.32f*recorrido;
        }

        public void ImprimirPaso(float tiempo, Vector3 sitio, Vector3 direccion)
        {
            pasos[siguiente] = new Vector3(sitio.x, sitio.z, Mathf.Atan2(direccion.x, direccion.z));
            fechas[siguiente] = tiempo;
            siguiente = (siguiente + 1) % Capacidad;
            escritos = Mathf.Min(escritos + 1, Capacidad);
            Imprime(tiempo, new Vector2(sitio.x, sitio.z));
        }

        void Imprime(float tiempo, Vector2 centro)
        {
            origen = centro - Vector2.one * (Ventana * .5f);
            ultimaImpresion = tiempo;
            for (int i = 0; i < Capacidad; i++)
            {
                int slot = (siguiente - escritos + i + Capacidad) % Capacidad;
                float resto = 1f - (tiempo - fechas[slot]) / Recubrimiento;
                if (i >= escritos || resto <= 0f)
                {
                    for (int k = 0; k < 4; k++) esquinas[4 * i + k] = new Vector3(3,3,0);
                    continue;
                }
                Vector3 p = pasos[slot];
                Vector2 frente = new Vector2(Mathf.Sin(p.z), Mathf.Cos(p.z));
                Vector2 lado = new Vector2(frente.y, -frente.x);
                for (int k = 0; k < 4; k++)
                {
                    float x = (k == 1 || k == 2 ? 1 : -1) * .124f;
                    float y = (k >= 2 ? 1 : -1) * .145f;
                    Vector2 clip = ((new Vector2(p.x,p.y) + lado*x + frente*y - origen) / Ventana) * 2f - Vector2.one;
                    esquinas[4*i+k] = new Vector3(clip.x, clip.y, resto);
                }
            }
            sellos.SetVertices(esquinas, 0, esquinas.Length, MeshUpdateFlags.DontRecalculateBounds);
            sellos.bounds = new Bounds(Vector3.zero, Vector3.one * 10f);
            mando.Clear();
            mando.SetRenderTarget(pisadas);
            mando.ClearRenderTarget(false, true, Color.clear);
            mando.DrawMesh(sellos, Matrix4x4.identity, pintura, 0, 1);
            Graphics.ExecuteCommandBuffer(mando);
            pintura.SetVector(VentanaHuellas, new Vector4(origen.x, origen.y, 1f/Ventana, 0));
            pintura.SetFloat(EdadAtlas, 0f); edadPrevia = 0f;
        }

        public void Reiniciar()
        {
            escritos = siguiente = 0;
            ultimaImpresion = -Recubrimiento;
            Ocultar();
        }

        public void Ocultar()
        {
            if (capa) capa.enabled = false;
            if (mantoPublicado == this)
            {
                Shader.SetGlobalFloat(Escarcha, 0f);
                Shader.SetGlobalVector("_ElBosqueRectNieve", Vector4.zero);
                Shader.SetGlobalTexture("_ElBosqueAlturasNevadas", (Texture)null);
                mantoPublicado = null;
            }
            depositoPrevio = -1f;
        }

        public void Liberar()
        {
            UnityEngine.Object.Destroy(tramos);
            mando.Release();
            pisadas.Release();
            UnityEngine.Object.Destroy(pisadas);
            UnityEngine.Object.Destroy(sellos);
            UnityEngine.Object.Destroy(pintura);
            UnityEngine.Object.Destroy(suelo);
        }
    }
}
