using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.Weather
{
    // Cada apoyo conserva su propio plano y reloj. Las seis ranuras comparten malla y material.
    sealed class OndasPisadas
    {
        const int Apoyos = 6;
        const int Gotas = 5;
        static readonly int Contactos = Shader.PropertyToID("_Apoyos");
        static readonly int Normales = Shader.PropertyToID("_Normales");
        static readonly int Avances = Shader.PropertyToID("_Avances");
        static readonly int Formas = Shader.PropertyToID("_Formas");
        static readonly int Reloj = Shader.PropertyToID("_RelojPisadas");

        readonly Vector4[] apoyos = new Vector4[Apoyos];
        readonly Vector4[] normales = new Vector4[Apoyos];
        readonly Vector4[] avances = new Vector4[Apoyos];
        readonly Vector4[] formas = new Vector4[Apoyos];
        readonly Material material;
        readonly Mesh malla;
        readonly MeshRenderer dibujo;
        int siguiente;
        float tiempo, fin;
        uint secuencia;

        public OndasPisadas(Transform padre)
        {
            var shader = Resources.Load<Shader>("Clima/OndasPisadas");
            if (!shader || !shader.isSupported) return;
            var hijo = new GameObject("Ondas y gotas de las patas");
            hijo.transform.SetParent(padre, false);
            material = new Material(shader) { name = "Agua desplazada por las patas" };
            malla = CrearMalla();
            hijo.AddComponent<MeshFilter>().sharedMesh = malla;
            dibujo = hijo.AddComponent<MeshRenderer>();
            dibujo.sharedMaterial = material;
            dibujo.shadowCastingMode = ShadowCastingMode.Off;
            dibujo.receiveShadows = false;
            dibujo.lightProbeUsage = LightProbeUsage.Off;
            dibujo.reflectionProbeUsage = ReflectionProbeUsage.Off;
            dibujo.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            dibujo.enabled = false;
        }

        public void Emitir(Vector3 punto, Vector3 normal, Vector3 direccion, float velocidad, float mojado, bool charco)
        {
            if (!dibujo || mojado <= .01f) return;
            bool reducido = Vfx.Vfx.ReducedMotion;
            float carrera = Mathf.InverseLerp(1.4f, 3.8f, velocidad);
            float agua = Mathf.Clamp01(mojado);
            float duracion = reducido ? .36f : charco ? .70f : .45f;
            float radio = (charco ? .34f : .205f) * Mathf.Lerp(.72f, 1.13f, agua) * Mathf.Lerp(.94f, 1.22f, carrera);
            if (reducido) radio *= .78f;
            normal.Normalize();
            direccion = Vector3.ProjectOnPlane(direccion, normal);
            if (direccion.sqrMagnitude < .0001f) direccion = Vector3.ProjectOnPlane(Vector3.forward, normal);
            direccion.Normalize();
            int gotas = charco ? 4 + Mathf.RoundToInt(carrera) : 2 + Mathf.RoundToInt(carrera);
            if (ClimaRegional.Nivel == CalidadClima.Baja) gotas = 1;
            if (reducido || agua < .12f) gotas = 0;

            // Variación local reproducible; nunca se consume el azar del juego.
            secuencia = secuencia * 1664525u + 1013904223u;
            float giro = (secuencia >> 8) * (6.2831853f / 16777216f);
            apoyos[siguiente] = new Vector4(punto.x, punto.y, punto.z, tiempo);
            normales[siguiente] = new Vector4(normal.x, normal.y, normal.z, agua);
            avances[siguiente] = new Vector4(direccion.x, direccion.y, direccion.z, duracion);
            formas[siguiente] = new Vector4(radio, charco ? 1f : 0f, gotas, giro);
            siguiente = (siguiente + 1) % Apoyos;

            material.SetVectorArray(Contactos, apoyos);
            material.SetVectorArray(Normales, normales);
            material.SetVectorArray(Avances, avances);
            material.SetVectorArray(Formas, formas);
            // Los vértices se expanden en mundo en la GPU. Limitar el culling a los apoyos todavía vivos.
            var limites = new Bounds(punto, Vector3.one * 1.2f);
            for (int i = 0; i < Apoyos; i++)
            {
                if (avances[i].w > 0 && apoyos[i].w + avances[i].w > tiempo)
                    limites.Encapsulate(new Bounds(apoyos[i], Vector3.one * 1.2f));
            }
            dibujo.bounds = limites;
            fin = Mathf.Max(fin, tiempo + duracion);
            material.SetFloat(Reloj, tiempo);
            dibujo.enabled = true;
        }

        public void Actualizar(float dt)
        {
            if (!dibujo || !dibujo.enabled || dt <= 0f) return;
            tiempo += dt;
            if (tiempo >= fin) Limpiar();
            else material.SetFloat(Reloj, tiempo);
        }

        public void Limpiar()
        {
            if (!dibujo || !dibujo.enabled) return;
            dibujo.enabled = false;
            System.Array.Clear(avances, 0, avances.Length);
            tiempo = fin = 0f;
        }

        public void Liberar()
        {
            if (dibujo) Object.Destroy(dibujo.gameObject);
            if (malla) Object.Destroy(malla);
            if (material) Object.Destroy(material);
        }

        static Mesh CrearMalla()
        {
            int planos = Apoyos * (Gotas + 1);
            var vertices = new Vector3[planos * 4];
            var indices = new int[planos * 6];
            var datos = new Vector2[vertices.Length];
            for (int p = 0; p < planos; p++)
            {
                int v = p * 4, k = p * 6;
                for (int e = 0; e < 4; e++)
                {
                    vertices[v+e] = new Vector3(e == 1 || e == 2 ? 1 : -1, e >= 2 ? 1 : -1, 0);
                    datos[v+e] = new Vector2(p / (Gotas + 1), p % (Gotas + 1));
                }
                indices[k] = v; indices[k+1] = v+1; indices[k+2] = v+2;
                indices[k+3] = v; indices[k+4] = v+2; indices[k+5] = v+3;
            }
            var malla = new Mesh { name = "Seis apoyos de agua", vertices = vertices, uv = datos, triangles = indices };
            malla.UploadMeshData(true);
            return malla;
        }
    }
}
