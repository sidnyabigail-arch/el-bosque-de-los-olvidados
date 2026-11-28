using UnityEngine;

namespace ElBosque.Vfx
{
    /// <summary>Mallas de las partículas que no son un cuadrado de cara a la cámara.</summary>
    public static class VfxMeshes
    {
        /// <summary>Ángulo (grados) a cada lado de +Z que abarca el arco.</summary>
        public const float ArcHalfAngle = 80f;
        /// <summary>Radio interior y exterior de la cinta, para un tamaño de partícula de 1.</summary>
        public const float ArcInner = 0.62f, ArcOuter = 1f;

        /// <summary>
        /// Cinta curva tumbada en el plano XZ, delante del origen (radio 1 a tamaño 1). La u recorre el arco de la cola (0) a la
        /// cabeza (1) en el sentido del zarpazo: de izquierda a derecha, o al revés con <paramref name="leftward"/>; la v cruza la
        /// cinta de dentro (0) a fuera (1). La forma del trazo (fino en la cola, gordo y redondo en la cabeza) la pone el atlas.
        /// </summary>
        public static Mesh Arc(string name, bool leftward, int segments = 28)
        {
            var vertices = new Vector3[(segments + 1) * 2];
            var uvs = new Vector2[vertices.Length];
            var normals = new Vector3[vertices.Length];
            var triangles = new int[segments * 6];
            for (int i = 0; i <= segments; i++)
            {
                float u = i / (float)segments;
                float a = Mathf.Lerp(-ArcHalfAngle, ArcHalfAngle, leftward ? 1f - u : u) * Mathf.Deg2Rad;
                var dir = new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a));
                vertices[i * 2] = dir * ArcInner;
                vertices[i * 2 + 1] = dir * ArcOuter;
                uvs[i * 2] = new Vector2(u, 0f);
                uvs[i * 2 + 1] = new Vector2(u, 1f);
                normals[i * 2] = normals[i * 2 + 1] = Vector3.up;
                if (i == segments) continue;
                int t = i * 6, v = i * 2;
                triangles[t] = v;
                triangles[t + 1] = v + 1;
                triangles[t + 2] = v + 2;
                triangles[t + 3] = v + 1;
                triangles[t + 4] = v + 3;
                triangles[t + 5] = v + 2;
            }
            var mesh = new Mesh { name = name, hideFlags = HideFlags.DontSave };
            mesh.vertices = vertices;
            mesh.uv = uvs;
            mesh.normals = normals;
            mesh.triangles = triangles;
            mesh.RecalculateBounds();
            return mesh;
        }
    }
}
