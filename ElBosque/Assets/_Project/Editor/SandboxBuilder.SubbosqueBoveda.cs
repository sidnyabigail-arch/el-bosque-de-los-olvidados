using UnityEngine;
using UnityEngine.Rendering;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        // Sección longitudinal de la gruta. El arco exterior alcanza el suelo por
        // detrás de los cantiles. La bóveda se continúa sobre las calles a 17–25 m.
        static void SubVaultEnvelope(Transform parent)
        {
            const int count=132, levels=23;
            var ring=new Vector3[levels,count];
            var surfaces=new[]{new SubGeometry(),new SubGeometry(),new SubGeometry(),new SubGeometry()};
            for(int i=0;i<count;i++)
            {
                float ang=2f*Mathf.PI*i/count;
                float x=Mathf.Cos(ang),z=Mathf.Sin(ang);
                // Un óvalo rectangular da más aire a los rincones del pozo y el portón.
                float ux=Mathf.Sign(x)*Mathf.Pow(Mathf.Abs(x),.67f);
                float uz=Mathf.Sign(z)*Mathf.Pow(Mathf.Abs(z),.67f);
                float width=29f+2.2f*Mathf.Sin(3*ang+.18f)+.9f*Mathf.Sin(13*ang);
                float length=(z<0?41f:37f)+1.6f*Mathf.Sin(5*ang+.6f);
                float spring=Mathf.Lerp(9.2f,17.2f,Mathf.SmoothStep(0,1,(z+.89f)*1.4f));
                for(int j=0;j<levels;j++)
                {
                    float radius,height;
                    if(j<8)
                    {
                        float t=j/7f;
                        radius=1+.024f*Mathf.Sin(2.7f*t+3*ang)+.011f*Mathf.Sin(j*2.4f+8*ang);
                        height=Mathf.Lerp(-6.5f,spring,t);
                    }
                    else
                    {
                        float t=(j-7f)/(levels-6f);
                        float theta=t*Mathf.PI*.5f;
                        radius=Mathf.Cos(theta);
                        height=spring+(24.3f-spring)*Mathf.Sin(theta);
                    }
                    float jitter=Mathf.PerlinNoise(17+ux*7.2f*radius+j*.21f,31+uz*9.4f*radius-j*.13f);
                    float cliff=.79f*Mathf.Sin(11*ang+j*.74f)*Mathf.Min(1f,radius*3);
                    ring[j,i]=new Vector3(-1+ux*width*radius,height+(jitter-.5f)*2.6f+cliff,uz*length*radius);
                }
            }
            var cave=Group("Bóveda y pared sur de la gruta",parent);
            for(int j=0;j<levels-1;j++)for(int i=0;i<count;i++)
            {
                int next=(i+1)%count;
                var a=ring[j,i];var b=ring[j,next];var c=ring[j+1,next];var d=ring[j+1,i];
                float band=Mathf.PerlinNoise(a.x*.13f+j*.035f,40+a.z*.13f);
                int color=band<.32f?0:band<.51f?1:band<.72f?2:3;
                SubRockTriangle(surfaces[color],a,b,c);
                SubRockTriangle(surfaces[color],a,c,d);
            }
            var crown=new Vector3(-1,24.6f,0);
            for(int i=0;i<count;i++)SubRockTriangle(surfaces[1],ring[levels-1,i],ring[levels-1,(i+1)%count],crown);
            SubVaultRoots(cave,ring);
            string[] tints={"696377","776984","81748f","706782"};
            for(int i=0;i<surfaces.Length;i++)
            {
                var mat=SubMat("Estrías de la bóveda "+i,tints[i],Root+"/Art/Textures/Sumergida/Risco.png",.30f);
                SubVaultSurface(mat);
                var go=surfaces[i].Save("Bóveda de esquisto "+i,cave,mat,true);
                // La luz cenital de lectura es iluminación artística de la gruta;
                // una nueva sombra global oscurecería todas las estaciones del nivel.
                go.GetComponent<MeshRenderer>().shadowCastingMode=ShadowCastingMode.Off;
            }
        }
        // Cada fibra sigue una línea continua de la misma pared. Su canto se
        // hunde en la roca y el lomo sobresale hacia el interior de la cámara.
        static void SubVaultRoots(Transform root,Vector3[,] ring)
        {
            string[] tint={"554459","776078","9b859c"};
            var materials=new Material[tint.Length];
            for(int i=0;i<materials.Length;i++)
            {
                materials[i]=SubMat("Madera fósil de la bóveda "+i,tint[i],"Fibras de raíz perla",.26f);
                SubVaultSurface(materials[i]);
            }
            int columns=ring.GetLength(1),levels=ring.GetLength(0);
            Vector3 Wall(float azimuth,float tier)
            {
                float col=Mathf.Repeat(azimuth,columns);
                int c=(int)col,d=(c+1)%columns;
                float row=Mathf.Clamp(tier,0,levels-1.001f);
                int a=(int)row,b=a+1;
                return Vector3.Lerp(Vector3.Lerp(ring[a,c],ring[a,d],col-c),
                                    Vector3.Lerp(ring[b,c],ring[b,d],col-c),row-a);
            }
            void Tendril(float start,float level,float run,float rise,float curve,float size,int salt,string name,params int[] knots)
            {
                const int steps=34,edges=6;
                var channels=new[]{new SubGeometry(),new SubGeometry(),new SubGeometry()};
                int section=1;
                var previous=new Vector3[edges];
                Vector2 Track(float t)=>new Vector2(start+t*run+curve*Mathf.Sin(t*5.4f+salt*.18f)*Mathf.Sin(t*Mathf.PI),
                      level+t*rise+1.2f*Mathf.Sin(Mathf.PI*t)*Mathf.Sin(t*5.5f+salt*.39f));
                Vector3 Site(float t){var uv=Track(t);return Wall(uv.x,uv.y);}
                for(int j=0;j<=steps;j++)
                {
                    float t=j/(float)steps;
                    var uv=Track(t);
                    Vector3 pos=Wall(uv.x,uv.y);
                    var side=Wall(uv.x+.12f,uv.y)-Wall(uv.x-.12f,uv.y);
                    var climb=Wall(uv.x,uv.y+.12f)-Wall(uv.x,uv.y-.12f);
                    var inward=Vector3.Cross(side,climb).normalized;
                    if(Vector3.Dot(inward,new Vector3(-1,2,0)-pos)<0)inward=-inward;
                    var tangent=(Site(Mathf.Min(1,t+.012f))-Site(Mathf.Max(0,t-.012f))).normalized;
                    var width=Vector3.Cross(tangent,inward).normalized;
                    float rad=size*Mathf.Pow(Mathf.Max(0,Mathf.Sin(t*Mathf.PI)),.32f)*Mathf.Lerp(1,.28f,t);
                    var current=new Vector3[edges];
                    for(int e=0;e<edges;e++)
                    {
                        float u=e/(float)(edges-1),arc=Mathf.PI*u;
                        current[e]=pos+width*(Mathf.Cos(arc)*rad)+inward*(rad*.85f*Mathf.Sin(arc)-.035f);
                        if(j>0 && e>0){
                            int color=e==1 || e==5?0:e==3?2:1;
                            SubRockTriangle(channels[color],previous[e-1],previous[e],current[e]);
                            SubRockTriangle(channels[color],previous[e-1],current[e],current[e-1]);
                        }
                    }
                    if(j==steps || System.Array.IndexOf(knots,j)>=0)
                    {
                        SubSaveRootSection(name+" · sección "+section++,root,channels,materials);
                        channels=new[]{new SubGeometry(),new SubGeometry(),new SubGeometry()};
                    }
                    previous=current;
                }
            }
            var rng=new System.Random(11796);
            for(int k=0;k<20;k++)
            {
                float start=k*columns/20f+rng.Next(-3,4);
                float level=2+rng.Next(4);
                float run=rng.Next(7,19)*(k%3==1?-1:1),rise=rng.Next(9,16);
                int salt=rng.Next(100);
                string name="Raíz fósil "+(k+1).ToString("00");
                Tendril(start,level,run,rise,1.8f,.95f,salt,name+" · tronco",
                        k==18?new[]{14,24}:new[]{14});
                const float knot=.41f;
                float fork=start+knot*run+1.8f*Mathf.Sin(knot*5.4f+salt*.18f)*Mathf.Sin(knot*Mathf.PI);
                float forkH=level+knot*rise+1.2f*Mathf.Sin(Mathf.PI*knot)*Mathf.Sin(knot*5.5f+salt*.39f);
                Tendril(fork,forkH,-.6f*run,.58f*rise,1.15f,.36f,salt+3,name+" · horquilla inferior");
                Tendril(fork+1.6f,forkH+.4f,.68f*run,.30f*rise,.8f,.21f,salt+7,name+" · horquilla superior",k==18?new[]{18}:new int[0]);
                if(k==18)
                {
                    // En el hombro largo de la gruta, otras dos ramificaciones anclan el tronco a la bóveda.
                    void Ramificar(float t,float x,float y,float recorrido,float subida,float curva,int fase,string rama)
                    {
                        float cx=x+t*recorrido+curva*Mathf.Sin(t*5.4f+fase*.18f)*Mathf.Sin(t*Mathf.PI);
                        float cy=y+t*subida+1.2f*Mathf.Sin(Mathf.PI*t)*Mathf.Sin(t*5.5f+fase*.39f);
                        Tendril(cx,cy,-3.2f,2.6f,.34f,.10f,fase+13,name+rama);
                    }
                    Ramificar(24f/34,start,level,run,rise,1.8f,salt," · bifurcación alta");
                    Ramificar(18f/34,fork+1.6f,forkH+.4f,.68f*run,.30f*rise,.8f,salt+7," · bifurcación exterior");
                }
            }
        }
        static void SubVaultSurface(Material material)
        {
            // Las cámaras de recorrido están dentro de la gruta. Una cámara de
            // plano general puede mirar desde fuera a través de su pared próxima.
            var shader=UnityEditor.AssetDatabase.LoadAssetAtPath<Shader>(Root+"/Shaders/BovedaSubbosque.shader");
            if(shader==null)throw new System.InvalidOperationException("Falta el shader de la bóveda del Subbosque.");
            material.shader=shader;
            var profile=UnityEditor.AssetDatabase.LoadAssetAtPath<Texture2D>(SubTextures+"/Perfil de la gruta.png");
            if(!profile)throw new System.IO.FileNotFoundException("Falta el perfil de la bóveda del Subbosque.");
            material.SetTexture("_VaultProfile",profile);
            material.SetFloat("_Cull",(float)CullMode.Back);
            UnityEditor.EditorUtility.SetDirty(material);
        }
        static void SubRockTriangle(SubGeometry rock,Vector3 a,Vector3 b,Vector3 c)
        {
            Vector3 towardChamber=new Vector3(-1,2,0)-(a+b+c)/3;
            if(Vector3.Dot(Vector3.Cross(b-a,c-a),towardChamber)<0)rock.Triangle(b,a,c);
            else rock.Triangle(a,b,c);
        }
    }
}
