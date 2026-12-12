using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Los enseres quedan dentro de la bóveda. El farol interior sigue al de la ayuda.</summary>
    public sealed class HeartClearingShelterArt : MonoBehaviour
    {
        Mesh furniture;
        const string GroupName = "Enseres de los vecinos";

        public static void Install(Transform clearing, int number, GameObject missionLamp)
        {
            var arch = clearing.Find("Refugio de desplazados/Refugio_Piedra_A");
            var model = clearing.root.Find("Fuera del anillo/Refugio del este");
            if (!arch || !model || arch.Find(GroupName) || !missionLamp) return;
            bool guards = number == 1;
            var art = new GameObject(GroupName).AddComponent<HeartClearingShelterArt>();
            art.transform.SetParent(arch, false);
            var blankets = model.Find("Fardo_Mantas");
            CopyVisual(blankets, art.transform, new Vector3(guards ? .12f : -.64f, .02f, .06f),
                       guards ? -9 : 12, .89f);
            // Materiales compartidos de los textiles, caja y vasija que ya usa el refugio del anillo.
            var palette = new Dictionary<string, Material>();
            foreach (string piece in new[]{"Fardo_Mantas","Tinaja_Planta","Alfombra","Caja_Madera"})
            {
                var source = model.Find(piece);
                if (!source || !source.TryGetComponent<MeshRenderer>(out var r)) continue;
                foreach (var material in r.sharedMaterials)
                    if (material) palette[material.name] = material;
            }
            Material Pick(string key)
            {
                palette.TryGetValue("Corazon "+key, out var material);
                return material;
            }
            var materials = new[] { Pick("madera") ?? Pick("madera gastada"), Pick("barro"),
                                    Pick("tela crema"), Pick(guards ? "tela granate" : "tela naranja") };
            if (System.Array.TrueForAll(materials, m => m))
            {
                var draft = new Joinery();
                draft.Supplies(guards);
                art.furniture = draft.Finish();
                art.gameObject.AddComponent<MeshFilter>().sharedMesh = art.furniture;
                art.gameObject.AddComponent<MeshRenderer>().sharedMaterials = materials;
            }

            // La raíz del farol es la misma que activa LightRefuge y restaura Start al cargar la partida.
            var hanging = new GameObject("Farol bajo la bóveda").transform;
            hanging.SetParent(arch, false);
            hanging.localPosition = new Vector3(guards ? -.49f : .19f, 1.18f, -.25f);
            hanging.SetParent(missionLamp.transform, true);
            CopyVisual(model.Find("Farol_Colgante"), hanging, Vector3.zero, 0, .55f);
            CopyVisual(model.Find("Farol_Colgante_Vidrio"), hanging, Vector3.zero, 0, .55f);
            var flame = new GameObject("Luz de la mecha").AddComponent<Light>();
            flame.transform.SetParent(hanging, false);
            flame.transform.localPosition = new Vector3(0,-.24f,-.06f);
            flame.type = LightType.Point;
            flame.color = new Color(1f,.77f,.49f);
            flame.range = 2.5f;
            flame.intensity = 1.85f;
            flame.shadows = LightShadows.None;
        }

        static void CopyVisual(Transform source, Transform parent, Vector3 place, float yaw, float scale)
        {
            if (!source || !source.TryGetComponent<MeshFilter>(out var f) || !f.sharedMesh ||
                !source.TryGetComponent<MeshRenderer>(out var r)) return;
            var copy = new GameObject(source.name);
            copy.transform.SetParent(parent, false);
            copy.transform.SetLocalPositionAndRotation(place,Quaternion.Euler(0,yaw,0));
            copy.transform.localScale = Vector3.one*scale;
            copy.AddComponent<MeshFilter>().sharedMesh = f.sharedMesh;
            copy.AddComponent<MeshRenderer>().sharedMaterials = r.sharedMaterials;
        }

        void OnDestroy()
        {
            if (furniture) Destroy(furniture);
        }

        sealed class Joinery
        {
            readonly List<Vector3> points = new List<Vector3>();
            readonly List<int>[] faces = { new List<int>(), new List<int>(), new List<int>(), new List<int>() };

            public void Supplies(bool guards)
            {
                // La bóveda tiene 1,45 m de ancho. El borde anterior de la repisa queda detrás del jergón.
                float x = guards ? -.52f : .08f;
                Box(0,new Vector3(x,.34f,.31f),new Vector3(.64f,.065f,.29f));
                foreach(float dx in new[]{-.23f,.23f})
                    Box(0,new Vector3(x+dx,.20f,.39f),new Vector3(.060f,.25f,.11f));
                Vessel(new Vector3(x-.15f,.374f,.31f),.087f,.235f);
                Vessel(new Vector3(x+.06f,.374f,.33f),.102f,.18f);
                Vessel(new Vector3(x+.21f,.374f,.28f),.061f,.117f);

                // Paño ondulado bajo el dintel. Las bandas del vado evocan el agua, las de las vigías los dos avisos.
                float width = .53f;
                float Z(float u) => .43f+.036f*Mathf.Sin(3f*Mathf.PI*u);
                Vector3 Cloth(float u,float h,float inset=0)
                    => new Vector3(x+(u-.5f)*width,h+.025f*Mathf.Cos(2f*Mathf.PI*u),Z(u)-inset);
                for (int i=0;i<12;i++)
                {
                    float a=i/12f,b=(i+1)/12f;
                    Quad(3,Cloth(a,.63f),Cloth(a,1.026f),Cloth(b,1.026f),Cloth(b,.63f));
                    foreach(float h in new[]{.67f,.97f})
                        Quad(2,Cloth(a,h,.005f),Cloth(a,h+.025f,.005f),Cloth(b,h+.025f,.005f),Cloth(b,h,.005f));
                    if (i<2 || i>=10) continue;
                    float Mark(float u) => guards ? .77f+.12f*(1-Mathf.Abs(2*u-1)) : .80f+.028f*Mathf.Sin(3*Mathf.PI*u);
                    for (int stripe=0;stripe<2;stripe++)
                    {
                        float dy=stripe*.045f;
                        Quad(2,Cloth(a,Mark(a)+dy,.008f),Cloth(a,Mark(a)+dy+.016f,.008f),
                               Cloth(b,Mark(b)+dy+.016f,.008f),Cloth(b,Mark(b)+dy,.008f));
                    }
                }
                Box(0,new Vector3(x,1.045f,.45f),new Vector3(.58f,.032f,.031f));
            }

            void Vessel(Vector3 c,float radius,float height)
            {
                var profile = new[]{new Vector2(.60f,0),new Vector2(.90f,.09f),new Vector2(1,.44f),
                                    new Vector2(.85f,.70f),new Vector2(.59f,.81f),new Vector2(.66f,.88f),
                                    new Vector2(.67f,.97f),new Vector2(.45f,1)};
                const int sides=10;
                Vector3 Point(Vector2 level,int k)
                {
                    float a=k*2*Mathf.PI/sides;
                    return c+new Vector3(level.x*radius*Mathf.Cos(a),level.y*height,level.x*radius*Mathf.Sin(a));
                }
                for(int k=0;k<sides;k++)
                {
                    for(int j=1;j<profile.Length;j++)
                        Quad(j==5?2:1,Point(profile[j-1],k+1),Point(profile[j-1],k),Point(profile[j],k),Point(profile[j],k+1));
                    var top=c+Vector3.up*height;
                    Quad(2,top,Point(profile[7],k+1),Point(profile[7],k),top);
                }
            }

            void Box(int slot,Vector3 c,Vector3 size)
            {
                var x=Vector3.right*size.x*.5f; var y=Vector3.up*size.y*.5f; var z=Vector3.forward*size.z*.5f;
                Quad(slot,c-x-y-z,c-x+y-z,c+x+y-z,c+x-y-z);
                Quad(slot,c+x-y+z,c+x+y+z,c-x+y+z,c-x-y+z);
                Quad(slot,c-x+y-z,c-x+y+z,c+x+y+z,c+x+y-z);
                Quad(slot,c-x-y+z,c-x-y-z,c+x-y-z,c+x-y+z);
                Quad(slot,c-x-y+z,c-x+y+z,c-x+y-z,c-x-y-z);
                Quad(slot,c+x-y-z,c+x+y-z,c+x+y+z,c+x-y+z);
            }

            void Quad(int slot,Vector3 a,Vector3 b,Vector3 c,Vector3 d)
            {
                int n=points.Count;
                points.Add(a); points.Add(b); points.Add(c); points.Add(d);
                faces[slot].AddRange(new[]{n,n+1,n+2,n,n+2,n+3});
            }

            public Mesh Finish()
            {
                var mesh=new Mesh { name="Víveres y paño bordado" };
                mesh.SetVertices(points);
                mesh.subMeshCount=faces.Length;
                for(int i=0;i<faces.Length;i++) mesh.SetTriangles(faces[i],i);
                mesh.RecalculateNormals();
                mesh.RecalculateBounds();
                return mesh;
            }
        }
    }
}
