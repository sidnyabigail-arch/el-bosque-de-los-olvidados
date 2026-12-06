using System;
using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>Losas arrancadas del adoquinado. Todos los fragmentos de un surco comparten malla y material.</summary>
    internal static class BordesDeLaGrieta
    {
        // EmbateConservador limita el destino a 11 m. El extremo más allá queda enterrado por el shader.
        const float LargoMolde = 11.1f;
        static readonly Vector2[] Contorno =
        {
            new Vector2(.06f,-.36f), new Vector2(.57f,-.5f), new Vector2(.95f,-.34f),
            new Vector2(1f,.11f), new Vector2(.74f,.47f), new Vector2(.26f,.50f), new Vector2(0f,.23f)
        };

        internal static Mesh CrearMalla()
        {
            var conjunto = new Canteria();
            conjunto.Hilera(-1);
            conjunto.Hilera(1);
            return conjunto.Terminar();
        }

        // Esta geometría se prepara una vez. Cada UV lleva el gozne y el ángulo de SU losa.
        sealed class Canteria
        {
            readonly System.Random azar = new System.Random(4669);
            readonly List<Vector3> posiciones = new List<Vector3>();
            readonly List<Vector3> normales = new List<Vector3>();
            readonly List<Color> colores = new List<Color>();
            readonly List<Vector2> veta = new List<Vector2>();
            readonly List<Vector4> goznes = new List<Vector4>();
            readonly List<Vector2> giros = new List<Vector2>();
            readonly List<int> indices = new List<int>();
            readonly Vector3[] labio = new Vector3[Contorno.Length];
            readonly Vector3[] cabeza = new Vector3[Contorno.Length];
            readonly Vector3[] hilo = new Vector3[Contorno.Length];
            readonly Vector3[] hiloInferior = new Vector3[Contorno.Length];
            readonly Vector3[] baseRoca = new Vector3[Contorno.Length];
            Vector4 gozne;
            Vector2 giro;

            float Entre(float min,float max) => Mathf.Lerp(min,max,(float)azar.NextDouble());

            internal void Hilera(int lado)
            {
                float z = lado < 0 ? .19f : .53f;
                for (int i=0; z<LargoMolde; i++)
                {
                    bool grande = (i + (lado < 0 ? 0 : 1)) % 3 == 1;
                    float ancho = grande ? Entre(.31f,.43f) : Entre(.14f,.28f);
                    float largo = grande ? Entre(.46f,.69f) : Entre(.25f,.48f);
                    Losa(lado,z,ancho,largo,grande ? Entre(.75f,1.16f) : Entre(.44f,.91f));
                    // Pequeño grupo en algunas juntas, dejando entre los demás un trecho de suelo descubierto.
                    if (azar.Next(3) != 0)
                        Losa(lado,z+largo*.56f+Entre(.06f,.14f),Entre(.09f,.19f),Entre(.13f,.23f),Entre(.31f,.77f));
                    z += Entre(.78f,1.34f);
                }
            }

            void Losa(int lado,float z,float ancho,float largo,float angulo)
            {
                float yaw=Entre(-.33f,.33f);
                var eje=new Vector3(Mathf.Sin(yaw),0f,Mathf.Cos(yaw));
                var adentro=new Vector3(-eje.z,0f,eje.x)*lado;
                var bisagra=new Vector3(lado*(.45f+ancho+Entre(-.11f,-.012f)),0f,z);
                gozne=new Vector4(bisagra.x,bisagra.z,eje.x,eje.z);
                giro=new Vector2(-lado*angulo,z);
                float grueso=ancho*.32f+Entre(.022f,.044f);
                float tono=Entre(.06f,.95f);
                var cara=Color.Lerp(new Color(.23f,.155f,.164f),new Color(.40f,.31f,.24f),tono);
                var costado=Color.Lerp(new Color(.064f,.029f,.043f),new Color(.18f,.085f,.068f),tono);
                var canto=Color.Lerp(cara,new Color(.58f,.40f,.29f),.33f);
                var medio=bisagra+adentro*ancho*.50f;
                var cumbre=medio+Vector3.up*Entre(.018f,.038f);
                int n=Contorno.Length;
                for (int i=0;i<n;i++)
                {
                    float v=Mathf.Clamp01(Contorno[i].x+Entre(-.07f,.055f));
                    float u=Contorno[i].y+Entre(-.065f,.065f);
                    Vector3 borde=bisagra+adentro*(ancho*v)+eje*(largo*u);
                    Vector3 abajo=Vector3.Lerp(borde,medio,Entre(.06f,.17f));
                    cabeza[i]=Vector3.Lerp(borde,medio,Entre(.12f,.22f))+Vector3.up*Entre(.004f,.018f);
                    labio[i]=borde-Vector3.up*Entre(.012f,.027f);
                    hilo[i]=Vector3.Lerp(borde,abajo,.34f)-Vector3.up*(grueso*Entre(.37f,.63f));
                    hiloInferior[i]=hilo[i]-Vector3.up*(.008f+grueso*.065f);
                    baseRoca[i]=abajo-Vector3.up*grueso;
                }
                for (int i=0;i<n;i++)
                {
                    int j=(i+1)%n;
                    Vector3 fuera=Vector3.ProjectOnPlane((labio[i]+labio[j])*.5f-medio,Vector3.up).normalized;
                    bool frente=Vector3.Dot(fuera,adentro)>.27f;
                    float vetaViva=frente ? Entre(.64f,1f) : 0f;
                    Triangulo(cumbre,cabeza[i],cabeza[j],Vector3.up,cara*Entre(.91f,1.07f),0f);
                    Cara(cabeza[i],cabeza[j],labio[j],labio[i],fuera+Vector3.up*.35f,canto*Entre(.82f,1.07f),0f);
                    Cara(labio[i],labio[j],hilo[j],hilo[i],fuera,costado*Entre(.76f,1.13f),frente ? .06f : 0f);
                    Cara(hilo[i],hilo[j],hiloInferior[j],hiloInferior[i],fuera,costado,vetaViva);
                    Cara(hiloInferior[i],hiloInferior[j],baseRoca[j],baseRoca[i],fuera,costado*.73f,frente ? .10f : 0f);
                    // El vuelco a veces deja ver el reverso de la placa, en sombra por encima de la junta.
                    Triangulo(medio-Vector3.up*(grueso*1.06f),baseRoca[j],baseRoca[i],Vector3.down,costado*.59f,.02f);
                }
            }

            void Cara(Vector3 a,Vector3 b,Vector3 c,Vector3 d,Vector3 fuera,Color tono,float brasa)
            {
                Triangulo(a,b,c,fuera,tono,brasa);
                Triangulo(a,c,d,fuera,tono,brasa);
            }

            void Triangulo(Vector3 a,Vector3 b,Vector3 c,Vector3 fuera,Color tono,float brasa)
            {
                Vector3 normal=Vector3.Cross(b-a,c-a);
                if(Vector3.Dot(normal,fuera)<0f)
                {
                    (b,c)=(c,b);
                    normal=-normal;
                }
                normal.Normalize();
                Vertice(a,normal,tono,brasa);
                Vertice(b,normal,tono,brasa);
                Vertice(c,normal,tono,brasa);
            }

            void Vertice(Vector3 p,Vector3 normal,Color tono,float brasa)
            {
                indices.Add(posiciones.Count);
                posiciones.Add(p);
                normales.Add(normal);
                colores.Add(tono);
                veta.Add(new Vector2(brasa,0f));
                goznes.Add(gozne);
                giros.Add(giro);
            }

            internal Mesh Terminar()
            {
                var m=new Mesh { name="Dovelas desprendidas del Embate" };
                m.SetVertices(posiciones);
                m.SetNormals(normales);
                m.SetColors(colores);
                m.SetUVs(0,veta);
                m.SetUVs(1,goznes);
                m.SetUVs(2,giros);
                m.SetTriangles(indices,0,false);
                m.bounds=new Bounds(new Vector3(0f,.17f,LargoMolde/2f),new Vector3(2.2f,.88f,LargoMolde+1.4f));
                m.UploadMeshData(true);
                return m;
            }
        }
    }
}
