using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using static ElBosque.Ambient.VidaAmbiental;

namespace ElBosque.Ambient
{
    /// <summary>Mallas de mariposas, pétalos y hojas. Cada mariposa visita tres flores de su parterre.</summary>
    internal sealed class AlasDeJardin
    {
        sealed class Modelo
        {
            public Vector3[] posiciones;
            public Vector2[] uv;
            public int[] indices;

            public Modelo(BinaryReader r)
            {
                int n = r.ReadInt32(), t = r.ReadInt32();
                posiciones = new Vector3[n];
                uv = new Vector2[n];
                indices = new int[t];
                for (int i = 0; i < n; i++)
                {
                    posiciones[i] = new Vector3(r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                    uv[i] = new Vector2(r.ReadSingle(), r.ReadSingle());
                }
                for (int i = 0; i < t; i++) indices[i] = r.ReadUInt16();
            }

            public Mesh Hoja(string nombre)
            {
                var m = new Mesh { name = nombre, vertices = posiciones, uv = uv, triangles = indices };
                m.RecalculateNormals();
                m.UploadMeshData(false); // Shuriken también admite emulación de instancias.
                return m;
            }
        }

        // Shuriken conserva vida, viento, punto narrativo y población de cada emisor existente.
        // Al desactivar el efecto se devuelven el material, el modo de dibujo y las mallas que tenía.
        sealed class Emisor
        {
            readonly ParticleSystemRenderer renderer;
            readonly ParticleSystem ps;
            readonly ParticleSystemRenderMode modo;
            readonly ParticleSystemRenderSpace alineacion;
            readonly Material material;
            readonly Mesh[] mallas;
            readonly bool hojaDeSprites, instancias, ocultoOriginal;
            readonly Mesh[] nuevas;
            public Emisor(ParticleSystemRenderer renderer, Mesh[] nuevas)
            {
                this.renderer = renderer;
                this.nuevas = nuevas;
                ps = renderer.GetComponent<ParticleSystem>();
                modo = renderer.renderMode;
                alineacion = renderer.alignment;
                material = renderer.sharedMaterial;
                instancias = renderer.enableGPUInstancing;
                ocultoOriginal = renderer.forceRenderingOff;
                hojaDeSprites = ps.textureSheetAnimation.enabled;
                mallas = new Mesh[renderer.meshCount];
                renderer.GetMeshes(mallas);
            }

            public void Ocultar(bool ocultar)
            {
                if (renderer) renderer.forceRenderingOff = ocultar || ocultoOriginal;
            }

            public void Cambiar(bool poner, Material pintado)
            {
                if (!renderer || !ps) return;
                var recortes = ps.textureSheetAnimation;
                recortes.enabled = poner ? false : hojaDeSprites;
                renderer.enableGPUInstancing = poner ? false : instancias;
                if (poner)
                {
                    renderer.renderMode = ParticleSystemRenderMode.Mesh;
                    renderer.SetMeshes(nuevas);
                    renderer.alignment = ParticleSystemRenderSpace.World;
                    renderer.sharedMaterial = pintado;
                }
                else
                {
                    if (mallas.Length > 0) renderer.SetMeshes(mallas);
                    renderer.renderMode = modo;
                    renderer.alignment = alineacion;
                    renderer.sharedMaterial = material;
                }
            }
        }

        static readonly int Estado = Shader.PropertyToID("_EstadoAlas");
        static readonly int Gato = Shader.PropertyToID("_GatoAlas");
        readonly GameObject grupo;
        readonly MeshRenderer renderer;
        readonly MeshFilter filtro;
        readonly Mesh mallaDiurna, mallaNocturna;
        bool nocheActual;
        readonly Material pigmento;
        readonly Material follaje;
        readonly List<Emisor> emisores = new List<Emisor>();
        readonly List<Mesh> hojas = new List<Mesh>();
        bool prestado, ocultos;
        public int Individuos { get; private set; }

        public static AlasDeJardin Crear(Transform raiz, Habitat[] habitats, ParticleSystemRenderer[] anteriores, Light farolDePip)
        {
            string region = raiz.gameObject.scene.name;
            if (region != "Valdara" && region != "JardinUltimo" && region != "CorazonBlanco") return null;
            var datos = Resources.Load<TextAsset>("ModelosAlas");
            var baseAlas = Resources.Load<Material>("PigmentoAlas");
            var baseFollaje = Resources.Load<Material>("PigmentoFollaje");
            if (!datos || !baseAlas || !baseFollaje) return null;
            return new AlasDeJardin(raiz, habitats, anteriores, datos, baseAlas, baseFollaje, farolDePip);
        }

        AlasDeJardin(Transform raiz, Habitat[] habitats, ParticleSystemRenderer[] anteriores,
            TextAsset datos, Material baseAlas, Material baseFollaje, Light farolDePip)
        {
            Modelo[] modelos;
            using (var r = new BinaryReader(new MemoryStream(datos.bytes)))
            {
                modelos = new Modelo[r.ReadInt32()];
                for (int i = 0; i < modelos.Length; i++) modelos[i] = new Modelo(r);
            }
            grupo = new GameObject("Mariposas y pétalos modelados");
            grupo.transform.SetParent(raiz, false);
            grupo.layer = raiz.gameObject.layer;
            // La luz de Pip está a 35 cm de la pared sur de su casa. Su eje local negativo mira al porche.
            Vector3 margenPorche = farolDePip ? -farolDePip.transform.forward * .40f : Vector3.zero;
            (mallaDiurna, mallaNocturna) = Construir(raiz, habitats, modelos, margenPorche);
            filtro = grupo.AddComponent<MeshFilter>();
            filtro.sharedMesh = mallaDiurna;
            renderer = grupo.AddComponent<MeshRenderer>();
            pigmento = new Material(baseAlas);
            renderer.sharedMaterial = pigmento;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
            follaje = baseFollaje;
            if (anteriores == null) return;
            for (int i = 4; i < 8; i++) hojas.Add(modelos[i].Hoja("Follaje articulado " + i));
            var otono = new[] { hojas[0], hojas[1] };
            var petalos = new[] { hojas[2], hojas[3] };
            foreach (var sistema in anteriores)
            {
                if (!sistema) continue;
                if (sistema.name == "Hojas que caen") emisores.Add(new Emisor(sistema, otono));
                else if (sistema.name == "Pétalos" || sistema.name.StartsWith("Pétalos que caen", StringComparison.Ordinal))
                    emisores.Add(new Emisor(sistema, petalos));
            }
        }

        static float Aleatorio(System.Random azar) => (float)azar.NextDouble();

        // Se admiten parterres vecinos a su misma cota. En un bancal aislado se visitan otras dos flores del mismo grupo.
        static Vector3 Destino(Vector3 origen, Vector3 primero, List<Vector3> flores, System.Random azar, float angulo)
        {
            int inicio = azar.Next(flores.Count);
            for (int k = 0; k < flores.Count; k++)
            {
                Vector3 centro = flores[(inicio + k) % flores.Count];
                float d = Vector3.Distance(centro, origen);
                if (d > 1.6f && d < 5.5f && Mathf.Abs(centro.y - origen.y) < 1.15f && (centro - primero).sqrMagnitude > 1.2f)
                    return centro + new Vector3(.24f * Mathf.Cos(angulo), .06f, .24f * Mathf.Sin(angulo));
            }
            return origen + new Vector3(Mathf.Cos(angulo), .06f, Mathf.Sin(angulo)) * (1f + Aleatorio(azar) * .6f);
        }

        // Los hábitats heredados conservan el pie de cada planta. El néctar está en la corola,
        // que en un lupino puede quedar 70 cm por encima de la altura de un macizo de flores coral.
        static List<Vector3> Cimas(Transform raiz)
        {
            var resultado = new List<Vector3>();
            var piezas = new List<MeshRenderer>();
            foreach (var objeto in raiz.gameObject.scene.GetRootGameObjects())
            {
                objeto.GetComponentsInChildren(false, piezas);
                foreach (var r in piezas)
                {
                    string n = r.name;
                    if (n != "Flores_Coral" && n != "Lupinos_Rosa" && n != "Parterre_Rosa" &&
                        n != "Parterre_Violeta" && n != "Bancal") continue;
                    Bounds b = r.bounds;
                    resultado.Add(new Vector3(b.center.x, b.max.y + .045f, b.center.z));
                }
            }
            return resultado;
        }

        static Vector3 Posadero(Vector3 punto, List<Vector3> cimas, Vector3 previo)
        {
            Vector3 reposo = punto;
            float mejor = 2.45f * 2.45f;
            foreach (Vector3 cima in cimas)
            {
                Vector3 d = cima - punto;
                if (Mathf.Abs(d.y) > 1.4f || (cima - previo).sqrMagnitude < .45f) continue;
                float distancia = d.x * d.x + d.z * d.z;
                if (distancia >= mejor) continue;
                mejor = distancia;
                reposo = cima;
            }
            return reposo;
        }

        // Un solo renderer dibuja los individuos de la fase actual. Los perfiles
        // sin horario (Jardín y Corazón) siguen compartiendo una sola malla.
        sealed class LoteAlas
        {
            readonly List<Vector3> posiciones = new();
            readonly List<Vector2> uv = new();
            readonly List<Vector4> salida = new(), paso = new(), llegada = new(), factores = new();
            readonly List<int> indices = new();

            public void Agregar(Modelo modelo, float escala, Vector4 a, Vector4 b, Vector4 c, Vector4 f)
            {
                int primera = posiciones.Count;
                foreach (int indice in modelo.indices) indices.Add(primera + indice);
                for (int j = 0; j < modelo.posiciones.Length; j++)
                {
                    posiciones.Add(modelo.posiciones[j] * escala);
                    uv.Add(modelo.uv[j]);
                    salida.Add(a); paso.Add(b); llegada.Add(c); factores.Add(f);
                }
            }

            public Mesh Crear(string nombre, Bounds limites)
            {
                if (posiciones.Count == 0) return null;
                var mesh = new Mesh { name = nombre };
                if (posiciones.Count > ushort.MaxValue) mesh.indexFormat = IndexFormat.UInt32;
                mesh.SetVertices(posiciones);
                mesh.SetUVs(0, uv); mesh.SetUVs(1, salida); mesh.SetUVs(2, paso);
                mesh.SetUVs(3, llegada); mesh.SetUVs(4, factores);
                mesh.SetTriangles(indices, 0);
                mesh.bounds = limites;
                mesh.UploadMeshData(true);
                return mesh;
            }
        }

        (Mesh, Mesh) Construir(Transform raiz, Habitat[] grupos, Modelo[] modelos, Vector3 margenPorche)
        {
            var flores = new List<Vector3>();
            bool porFase = false;
            foreach (var h in grupos)
            {
                if (h.especie == Especie.Mariposa) flores.Add(h.centro);
                if (h.especie is Especie.Mariposa or Especie.Polilla or Especie.Petalo)
                    porFase |= h.cantidad > 0 && h.horario != Horario.Siempre;
            }
            var cimas = flores.Count > 0 ? Cimas(raiz) : null;
            var diurno = new LoteAlas();
            var nocturno = porFase ? new LoteAlas() : diurno;
            var azar = new System.Random(82431);
            Bounds limite = default;
            foreach (var h in grupos)
            {
                bool esAla = h.especie == Especie.Mariposa;
                bool polilla = h.especie == Especie.Polilla;
                if (!esAla && !polilla && h.especie != Especie.Petalo) continue;
                for (int i = 0; i < h.cantidad; i++)
                {
                    float semilla = Aleatorio(azar), angulo = Aleatorio(azar) * 2 * Mathf.PI;
                    float u = Mathf.Sqrt(Aleatorio(azar)) * h.radio;
                    Vector3 a = h.centro + new Vector3(Mathf.Cos(angulo) * u, .06f * semilla, Mathf.Sin(angulo) * u);
                    Vector3 b = esAla ? Destino(h.centro, a, flores, azar, angulo + 2f) : a;
                    Vector3 c = esAla ? Destino(h.centro, b, flores, azar, angulo - 2f) : a;
                    if (esAla)
                    {
                        a = Posadero(a, cimas, Vector3.positiveInfinity);
                        b = Posadero(b, cimas, a);
                        c = Posadero(c, cimas, b);
                    }
                    if (polilla) a = b = c = h.centro + (h.horario == Horario.FarolDePip ? margenPorche : Vector3.zero);
                    int tipo = polilla ? 8 + i % 2 : esAla ? (Individuos + (int)(h.centro.sqrMagnitude * 3f)) % 4 : 6 + i % 2;
                    var modelo = modelos[tipo];
                    float escala = h.tamano * (esAla ? .72f : polilla ? 1.008f : 1.82f) * (.88f + Aleatorio(azar) * .26f);
                    if (esAla && tipo == 2) escala *= 1.1f;
                    var localA = raiz.InverseTransformPoint(a);
                    var localB = raiz.InverseTransformPoint(b);
                    var localC = raiz.InverseTransformPoint(c);
                    if (Individuos == 0) limite = new Bounds(localA, Vector3.zero);
                    limite.Encapsulate(localA); limite.Encapsulate(localB); limite.Encapsulate(localC);
                    var fa = new Vector4(localA.x, localA.y, localA.z, semilla);
                    var fb = new Vector4(localB.x, localB.y, localB.z, (i + .35f) / h.cantidad);
                    var fc = new Vector4(localC.x, localC.y, localC.z, (float)h.horario);
                    var f = new Vector4(polilla ? 2f : esAla ? 0f : 1f, tipo, .16f + Aleatorio(azar) * .11f, angulo);
                    // Los destinos y semillas se sortean una vez y en el orden original.
                    if ((int)h.horario < (int)Horario.Nocturno) diurno.Agregar(modelo, escala, fa, fb, fc, f);
                    if (porFase && h.horario != Horario.Diurno) nocturno.Agregar(modelo, escala, fa, fb, fc, f);
                    Individuos++;
                }
            }
            limite.Expand(7f);
            var dia = diurno.Crear("Alas articuladas y pétalos curvos", limite);
            return (dia, porFase ? nocturno.Crear("Alas articuladas nocturnas", limite) : dia);
        }

        public void Actualizar(bool visible, float reloj, float densidad, bool noche, bool reducido, Vector3 gato, bool farolDePip)
        {
            if (noche != nocheActual)
            {
                filtro.sharedMesh = noche ? mallaNocturna : mallaDiurna;
                nocheActual = noche;
            }
            bool dibujar = visible && (noche ? mallaNocturna : mallaDiurna);
            if (renderer.enabled != dibujar) renderer.enabled = dibujar;
            CambiarEmisores(visible);
            OcultarEmisores(visible && reducido);
            if (!visible) return;
            pigmento.SetVector(Estado, new Vector4(reloj, densidad, noche ? 1f : 0f, reducido ? .42f : 1f));
            pigmento.SetVector(Gato, new Vector4(gato.x, gato.y, gato.z, farolDePip ? 1f : 0f));
        }

        void CambiarEmisores(bool poner)
        {
            if (prestado == poner) return;
            prestado = poner;
            foreach (var e in emisores) e.Cambiar(poner, follaje);
        }

        void OcultarEmisores(bool ocultar)
        {
            if (ocultos == ocultar) return;
            ocultos = ocultar;
            foreach (var e in emisores) e.Ocultar(ocultar);
        }

        public void Ocultar()
        {
            if (renderer) renderer.enabled = false;
            CambiarEmisores(false);
            OcultarEmisores(false);
        }

        public void Liberar()
        {
            Ocultar();
            foreach (var m in hojas) UnityEngine.Object.Destroy(m);
            if (mallaDiurna) UnityEngine.Object.Destroy(mallaDiurna);
            if (mallaNocturna && mallaNocturna != mallaDiurna) UnityEngine.Object.Destroy(mallaNocturna);
            UnityEngine.Object.Destroy(pigmento);
            if (grupo) UnityEngine.Object.Destroy(grupo);
        }
    }
}
