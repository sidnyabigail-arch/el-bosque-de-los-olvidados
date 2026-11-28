using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // El desagüe del salto norte cruza el machón del puente y el muro del descansillo.
        // Todas las piezas comparten esta sección, de modo que jambas, lecho y rosca casan.
        static readonly Vector3 SubWaterMouth = new Vector3(-3.274f,-.052f,11.603f);
        static readonly Vector3 SubWaterRun = new Vector3(-.582f,0,-.813f).normalized;
        static readonly Vector3 SubWaterCross = Vector3.Cross(Vector3.up,SubWaterRun);
        const float SubWaterHalfWidth=.72f, SubWaterSpring=.26f, SubWaterArchHeight=.57f;
        const int SubWaterStones=9;
        static Vector3 SubWaterArch(float angle,float thickness=0)
        {
            return SubWaterCross*(Mathf.Cos(angle)*(SubWaterHalfWidth+thickness))
                 +Vector3.up*(SubWaterSpring+Mathf.Sin(angle)*(SubWaterArchHeight+thickness));
        }

        sealed partial class SubGeometry
        {
            public void SubCarveWaterwall(string name)
            {
                if(name!="Descansillo de los dos archivos - fábrica" && name!="Archivo de las primeras órdenes - fábrica"
                   && name!="Puente alto del archivo - alzados" && name!="Puente alto del archivo - roscas"
                   && name!="Archivo de las primeras órdenes - dovelas y albardillas")return;
                var p=SubWaterMouth;
                var planes=new List<Plane>{
                    new Plane(SubWaterRun,p-SubWaterRun*1.90f),new Plane(-SubWaterRun,p+SubWaterRun*.62f),
                    new Plane(SubWaterCross,p-SubWaterCross*SubWaterHalfWidth),
                    new Plane(-SubWaterCross,p+SubWaterCross*SubWaterHalfWidth),
                    new Plane(Vector3.up,p-Vector3.up*1.00f)};
                for(int i=0;i<SubWaterStones;i++)
                {
                    float theta=(i+.5f)*Mathf.PI/SubWaterStones;
                    var outside=SubWaterCross*(Mathf.Cos(theta)/SubWaterHalfWidth)+Vector3.up*(Mathf.Sin(theta)/SubWaterArchHeight);
                    planes.Add(new Plane(-outside.normalized,p+SubWaterArch(i*Mathf.PI/SubWaterStones)));
                }
                var result=new SubGeometry();
                for(int i=0;i<triangles.Count;i+=3)
                {
                    var a=vertices[triangles[i]];var b=vertices[triangles[i+1]];var c=vertices[triangles[i+2]];
                    if(planes.Exists(h=>h.GetDistanceToPoint(a)<0 && h.GetDistanceToPoint(b)<0 && h.GetDistanceToPoint(c)<0))
                    {result.Triangle(a,b,c);continue;}
                    var inner=new List<Vector3>{a,b,c};
                    foreach(var plane in planes)
                    {
                        if(inner.Count<3)break;
                        var behind=new List<Vector3>();var outside=new List<Vector3>();
                        for(int k=0;k<inner.Count;k++)
                        {
                            var l=inner[k];var r=inner[(k+1)%inner.Count];
                            float dl=plane.GetDistanceToPoint(l),dr=plane.GetDistanceToPoint(r);
                            if(dl>=0)behind.Add(l);else outside.Add(l);
                            if((dl<0 && dr>0)||(dl>0 && dr<0))
                            { var hit=Vector3.LerpUnclamped(l,r,dl/(dl-dr));behind.Add(hit);outside.Add(hit); }
                        }
                        for(int j=1;j+1<outside.Count;j++)
                            if(Vector3.Cross(outside[j]-outside[0],outside[j+1]-outside[0]).sqrMagnitude>1e-12f)
                                result.Triangle(outside[0],outside[j],outside[j+1]);
                        inner=behind;
                    }
                }
                vertices.Clear();vertices.AddRange(result.vertices);
                triangles.Clear();triangles.AddRange(result.triangles);
                uv.Clear();uv.AddRange(result.uv);
            }
        }

        static void SubWaterPortal(Transform parent)
        {
            var reveal=new SubGeometry();var stones=new SubGeometry();
            // La boca exterior sigue el plano real del muro; no es un arco suelto delante del pilar.
            var normal=new Vector3(-.143f,0,-.99f).normalized;
            Vector3 Mouth(Vector3 section,float depth)
            {
                float run=depth-Vector3.Dot(section,normal)/Vector3.Dot(SubWaterRun,normal);
                return SubWaterMouth+section+SubWaterRun*run;
            }
            void InwardFace(SubGeometry geometry,Vector3 a,Vector3 b,Vector3 c,Vector3 d,Vector3 normalHint)
            {
                if(Vector3.Dot(Vector3.Cross(b-a,c-a),normalHint)<0)geometry.Quad(d,c,b,a);
                else geometry.Quad(a,b,c,d);
            }
            for(int i=0;i<SubWaterStones;i++)
            {
                float lo=i*Mathf.PI/SubWaterStones,hi=(i+1)*Mathf.PI/SubWaterStones;
                var a=SubWaterArch(lo);var b=SubWaterArch(hi);
                var inward=-(a+b-Vector3.up*(2*SubWaterSpring)).normalized;
                InwardFace(reveal,Mouth(a,-1.64f),Mouth(b,-1.64f),Mouth(b,.04f),Mouth(a,.04f),inward);
                var c=SubWaterArch(lo+.012f);var d=SubWaterArch(hi-.012f);
                var e=SubWaterArch(hi-.012f,.14f);var f=SubWaterArch(lo+.012f,.14f);
                InwardFace(stones,Mouth(c,.055f),Mouth(d,.055f),Mouth(e,.055f),Mouth(f,.055f),normal);
                InwardFace(stones,Mouth(f,.055f),Mouth(e,.055f),Mouth(e,-.08f),Mouth(f,-.08f),-inward);
            }
            foreach(float sign in new[]{-1f,1f})
            {
                var x=sign*SubWaterCross*SubWaterHalfWidth;
                var top=x+Vector3.up*SubWaterSpring;var bed=x-Vector3.up*.46f;
                InwardFace(reveal,Mouth(bed,.04f),Mouth(top,.04f),Mouth(top,-1.64f),Mouth(bed,-1.64f),-sign*SubWaterCross);
                var edge=sign*SubWaterCross*.14f;
                InwardFace(stones,Mouth(bed,.055f),Mouth(bed+edge,.055f),Mouth(top+edge,.055f),Mouth(top,.055f),normal);
            }
            reveal.Save("Alcantarilla del manantial · intradós",parent,SubWall);
            stones.Save("Alcantarilla del manantial · dovelas",parent,SubCap);
        }
    }
}
