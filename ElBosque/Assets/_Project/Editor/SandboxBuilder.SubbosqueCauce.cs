using System;
using UnityEngine;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static void SubBedrock(Transform root)
        {
            // Se hunde el lecho solamente bajo las tres arterias azules medidas.
            // Las islas entre ellas son pizarra, y continúan bajo la mampostería.
            const float waterHeight=-3.81f;
            Vector3 Point(int x,int y)=>SubPixel(x,y,waterHeight);
            Vector3[][] streams={
                new[]{Point(775,269),Point(800,320),Point(716,380),Point(641,440),Point(653,483),Point(795,545),Point(890,587),Point(988,663),Point(1128,706),Point(1262,758),Point(1324,833),Point(1351,906),Point(1245,1014),Point(1160,1150)},
                new[]{Point(182,448),Point(279,473),Point(412,491),Point(522,468),Point(595,463),Point(649,482)},
                new[]{Point(901,591),Point(830,665),Point(881,737),Point(1032,787),Point(1197,823),Point(1325,842)}
            };
            const int nx=95,nz=120;const float unit=.61f;
            var grid=new Vector3[nx,nz];
            var rng=new System.Random(11185);
            Vector2 XZ(Vector3 v)=>new Vector2(v.x,v.z);
            for(int j=0;j<nz;j++)for(int i=0;i<nx;i++)
            {
                var p=new Vector2(-29+i*unit+((float)rng.NextDouble()-.5f)*.29f,-32+j*unit+((float)rng.NextDouble()-.5f)*.29f);
                float dist=999;
                foreach(var channel in streams)for(int k=1;k<channel.Length;k++)
                {
                    var a=XZ(channel[k-1]);var ab=XZ(channel[k])-a;
                    float t=Mathf.Clamp01(Vector2.Dot(p-a,ab)/ab.sqrMagnitude);
                    dist=Mathf.Min(dist,Vector2.Distance(p,a+t*ab));
                }
                float shelf=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.55f,2.15f,dist+.34f*Mathf.Sin(p.y*1.3f+p.x*.7f)));
                float layer=Mathf.PerlinNoise(p.x*.20f+11,p.y*.21f+93);
                float outer=Mathf.SmoothStep(0,1,Mathf.InverseLerp(17,25,Mathf.Abs(p.x+2)))+
                            Mathf.SmoothStep(0,1,Mathf.InverseLerp(21,36,p.y));
                grid[i,j]=new Vector3(p.x,waterHeight-.68f+shelf*(1.8f+1.34f*layer)+outer*(5+3.8f*layer),p.y);
            }
            var surfaces=new[]{new SubGeometry(),new SubGeometry(),new SubGeometry()};
            for(int j=0;j<nz-1;j++)for(int i=0;i<nx-1;i++)
            {
                var a=grid[i,j];var b=grid[i+1,j];var c=grid[i+1,j+1];var d=grid[i,j+1];
                float hue=Mathf.PerlinNoise(a.x*.32f+93,a.z*.25f+19);
                int tone=hue<.39f?0:hue<.61f?1:2;
                surfaces[tone].Top(a,b,c);surfaces[tone].Top(a,c,d);
            }
            string[] colors={"87769b","93809e","a294ab"};
            for(int i=0;i<3;i++)surfaces[i].Save("Lecho de los canales "+i,root,
                SubMat("Estrato profundo "+i,colors[i],Root+"/Art/Textures/Sumergida/Risco.png",.24f));
        }
    }
}
