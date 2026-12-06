using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Patron = ElBosque.Combat.AtaquesConservador.Patron;

namespace ElBosque.Combat
{
    /// <summary>El aviso y el contacto comparten las aristas de cada tramo de suelo.</summary>
    internal sealed class HuellaRaicesConservador
    {
        const int Tramos = 48;
        readonly Patron patron;
        readonly Vector3[] izquierdo = new Vector3[Tramos + 1];
        readonly Vector3[] derecho = new Vector3[Tramos + 1];

        public Mesh Marca { get; }
        public Mesh Raiz { get; }
        public Mesh SaviaEnSuelo { get; }
        int primerTramo = -1, ultimoTramo = -1;
        const int IndicesDeSavia = 18;
        public int Cantidad => patron == Patron.Barrido ? 9 : 7;

        public HuellaRaicesConservador(Patron patron)
        {
            this.patron = patron;
            for (int i = 0; i <= Tramos; i++)
            {
                float t = i / (float)Tramos;
                izquierdo[i] = Punto(t, -1f);
                derecho[i] = Punto(t, 1f);
            }
            // La irrupción usa la geometría esculpida en Blender. Sólo necesita la huella de contacto.
            if (patron == Patron.Irrupcion) return;
            var vertices = new List<Vector3>();
            var indices = new List<int>();
            for (int i = 1; i <= Tramos; i++)
            {
                float desde = (i - 1) / (float)Tramos, hasta = i / (float)Tramos;
                Banda(vertices, indices, desde, hasta, -1f, -.89f);
                Banda(vertices, indices, desde, hasta, .89f, 1f);
            }
            // Incisiones de media luna: cada hoja apunta hacia el siguiente azote.
            for (int i = 0; i < 5; i++)
            {
                float t = (i + .5f) / 5f;
                Cara(vertices, indices, Punto(t-.045f,-.65f), Punto(t+.060f,.50f),
                    Punto(t+.022f,.12f), Punto(t-.040f,-.81f));
            }
            Banda(vertices, indices, 0f,.007f,-1f,1f);
            Banda(vertices, indices, .993f,1f,-1f,1f);
            Marca = Malla("Sello en el suelo · " + patron, vertices, indices);
            Raiz = CrearRaizBarrido();
            vertices.Clear();
            indices.Clear();
            // Tres vetas ocupan la porción realmente activa de la franja. El resto conserva sólo el contorno.
            for (int i = 0; i < Tramos; i++)
            {
                float anterior = i / (float)Tramos, actual = (i+1) / (float)Tramos;
                Banda(vertices, indices, anterior, actual, -.88f, -.62f);
                Banda(vertices, indices, anterior, actual, .62f, .88f);
                Banda(vertices, indices, anterior, actual, -.085f, .085f);
            }
            SaviaEnSuelo = Malla("Savia en la fisura · " + patron, vertices, indices);
        }

        // La luz y el daño consultan la misma demora por tramo, incluso en los extremos de la onda.
        public bool DibujarSavia(float edad, float avance, float hasta)
        {
            int primero = 0, ultimo = Tramos;
            if (avance > 0f)
            {
                primero = Mathf.Clamp(Mathf.FloorToInt((edad - hasta) * Tramos / avance + .5f), 0, Tramos);
                ultimo = Mathf.Clamp(Mathf.FloorToInt(edad * Tramos / avance + .5f), 0, Tramos);
            }
            else if (edad < 0f || edad >= hasta) ultimo = 0;
            if (primero >= ultimo) return false;
            if (primero != primerTramo || ultimo != ultimoTramo)
            {
                var ventana = new SubMeshDescriptor(primero*IndicesDeSavia, (ultimo-primero)*IndicesDeSavia);
                ventana.bounds = SaviaEnSuelo.bounds;
                ventana.vertexCount = SaviaEnSuelo.vertexCount;
                SaviaEnSuelo.SetSubMesh(0, ventana, MeshUpdateFlags.DontRecalculateBounds);
                primerTramo = primero;
                ultimoTramo = ultimo;
            }
            return true;
        }

        public Vector3 Punto(float t, float lado)
        {
            if (patron == Patron.Irrupcion)
            {
                float desplazamiento = Mathf.Sin(t * Mathf.PI * 4f) * .12f;
                return new Vector3(desplazamiento + lado * .60f, 0, (t-.5f)*5.8f);
            }
            float radio = 3.15f + lado * .66f;
            float a = Mathf.Lerp(-67f, 67f, t) * Mathf.Deg2Rad;
            return new Vector3(radio * Mathf.Sin(a), 0, radio * Mathf.Cos(a) - 3.15f);
        }

        public bool Alcanza(Vector3 punto, out float t)
        {
            for (int i = 0; i < Tramos; i++)
            {
                if (Dentro(punto, izquierdo[i], derecho[i], izquierdo[i+1]) ||
                    Dentro(punto, derecho[i], derecho[i+1], izquierdo[i+1]))
                {
                    t = (i+.5f)/Tramos;
                    return true;
                }
            }
            t = 0f;
            return false;
        }

        static float Cruz(Vector3 a, Vector3 b) => a.x*b.z - a.z*b.x;

        static bool Dentro(Vector3 p, Vector3 a, Vector3 b, Vector3 c)
        {
            const float e = .00001f;
            float u = Cruz(b-a,p-a), v = Cruz(c-b,p-b), w = Cruz(a-c,p-c);
            return (u >= -e && v >= -e && w >= -e) || (u <= e && v <= e && w <= e);
        }

        void Banda(List<Vector3> v, List<int> tri, float a, float b, float izq, float der) =>
            Cara(v, tri, Punto(a,izq), Punto(b,izq), Punto(b,der), Punto(a,der));

        static void Cara(List<Vector3> v, List<int> tri, Vector3 a, Vector3 b, Vector3 c, Vector3 d)
        {
            int n = v.Count;
            v.Add(a); v.Add(b); v.Add(c); v.Add(d);
            TrianguloPlano(v,tri,n,n+1,n+2);
            TrianguloPlano(v,tri,n,n+2,n+3);
        }

        static void TrianguloPlano(List<Vector3> v, List<int> tri, int a, int b, int c)
        {
            bool arriba = Vector3.Cross(v[b]-v[a],v[c]-v[a]).y > 0f;
            tri.Add(a); tri.Add(arriba ? b : c); tri.Add(arriba ? c : b);
        }

        // Sección a lo largo de una raíz: centro tridimensional y radio de la madera en metros.
        static Vector4 N(float x,float y,float z,float r) => new Vector4(x,y,z,r);

        static Mesh CrearRaizBarrido()
        {
            var vertices = new List<Vector3>();
            var madera = new List<int>();
            var savia = new List<int>();
            // El látigo cae de costado. Dos garfios salen de su lomo y la punta se repliega al suelo.
            Tubo(vertices,madera,N(0,-.04f,-.48f,.16f), N(-.12f,.29f,-.36f,.18f), N(-.19f,.65f,-.11f,.14f),
                N(-.13f,.76f,.19f,.12f), N(.04f,.73f,.42f,.09f), N(.15f,.54f,.55f,.055f), N(.16f,.30f,.51f,0));
            Tubo(vertices,madera,N(-.14f,.49f,-.27f,.085f), N(.09f,.80f,-.19f,.08f),
                N(.23f,.92f,-.12f,.045f), N(.30f,.86f,-.07f,0));
            Tubo(vertices,savia,N(-.18f,.09f,-.42f,.037f), N(-.25f,.34f,-.35f,.040f),
                N(-.30f,.68f,-.08f,.031f), N(-.22f,.80f,.19f,.019f), N(.02f,.79f,.41f,.008f));
            var malla = new Mesh { name = "Raíz del Conservador · Barrido" };
            malla.SetVertices(vertices);
            malla.subMeshCount = 2;
            malla.SetTriangles(madera,0);
            malla.SetTriangles(savia,1);
            malla.RecalculateNormals();
            malla.RecalculateBounds();
            return malla;
        }

        static void Tubo(List<Vector3> vertices, List<int> indices, params Vector4[] nudos)
        {
            const int Caras = 7;
            int inicio = vertices.Count;
            Vector3 lateral = Vector3.right;
            for (int j = 0; j < nudos.Length; j++)
            {
                Vector3 centro = nudos[j];
                Vector3 tangente = (Vector3)(nudos[Mathf.Min(j+1,nudos.Length-1)] - nudos[Mathf.Max(j-1,0)]);
                tangente.Normalize();
                lateral = Vector3.ProjectOnPlane(lateral,tangente).normalized;
                Vector3 dorso = Vector3.Cross(lateral,tangente);
                for (int i = 0; i < Caras; i++)
                {
                    float a = i * (Mathf.PI*2f/Caras) + j*.09f;
                    Vector3 seccion = lateral*Mathf.Cos(a) + dorso*Mathf.Sin(a);
                    float r = Mathf.Max(.0015f,nudos[j].w) * (i%3==0 ? .88f : 1f);
                    vertices.Add(centro+seccion*r);
                    if (j==0) continue;
                    int k=inicio+j*Caras;
                    int n=(i+1)%Caras;
                    indices.Add(k+i-Caras); indices.Add(k+i); indices.Add(k+n);
                    indices.Add(k+i-Caras); indices.Add(k+n); indices.Add(k+n-Caras);
                }
            }
        }

        static Mesh Malla(string nombre, List<Vector3> vertices, List<int> indices)
        {
            var malla = new Mesh { name = nombre };
            malla.SetVertices(vertices);
            malla.SetTriangles(indices,0);
            malla.RecalculateNormals();
            malla.RecalculateBounds();
            return malla;
        }
    }
}
