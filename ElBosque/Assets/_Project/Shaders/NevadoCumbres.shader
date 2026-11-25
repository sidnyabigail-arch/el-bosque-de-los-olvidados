Shader "ElBosque/Cumbres/Nevado"
{
    Properties
    {
        _RocaUmbria("Esquisto bajo el hielo", Color)=(.32,.34,.44,1)
        _RocaSol("Roca al sol", Color)=(.60,.53,.54,1)
        _NieveUmbria("Luz del cielo", Color)=(.63,.68,.80,1)
        _NieveSol("Nieve al sol", Color)=(.93,.91,.93,1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" "RenderType"="Opaque" }
        Pass
        {
            Name "Risco nevado" Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _RocaUmbria, _RocaSol, _NieveUmbria, _NieveSol;
            CBUFFER_END
            struct A {float3 pos:POSITION;float3 normal:NORMAL;float4 hielo:TEXCOORD2;};
            struct V {float4 pos:SV_POSITION;float3 mundo:TEXCOORD0;half3 normal:TEXCOORD1;half2 hielo:TEXCOORD2;half niebla:TEXCOORD3;};
            V vert(A a)
            {
                V o;o.mundo=TransformObjectToWorld(a.pos);o.pos=TransformWorldToHClip(o.mundo);
                o.normal=TransformObjectToWorldNormal(a.normal);o.hielo=a.hielo.xy;o.niebla=ComputeFogFactor(o.pos.z);return o;
            }
            float azar(float2 p)
            {
                float3 q=frac(p.xyx*float3(.1031,.1030,.0973));
                q+=dot(q,q.yzx+33.33);
                return frac((q.x+q.y)*q.z);
            }
            float manchas(float2 p)
            {
                float2 i=floor(p),f=frac(p);f=f*f*(3-2*f);
                return lerp(lerp(azar(i),azar(i+float2(1,0)),f.x),lerp(azar(i+float2(0,1)),azar(i+1),f.x),f.y);
            }
            // Una fractura se abre entre dos lajas, no alrededor de cuatro lados de una tesela.
            float2 Diaclasa(float2 uv)
            {
                float2 cel=floor(uv),q=frac(uv);
                float menor=9,segundo=9,tinta=0;
                [unroll] for(int y=-1;y<=1;y++)
                [unroll] for(int x=-1;x<=1;x++)
                {
                    float2 id=cel+float2(x,y);
                    float dato=azar(id+17.4);
                    float2 eje=float2(x,y)+.12+.76*float2(dato,azar(id-33.72))-q;
                    float dis=dot(eje,eje);
                    if(dis<menor){segundo=menor;menor=dis;tinta=dato;}
                    else segundo=min(segundo,dis);
                }
                return float2(sqrt(segundo)-sqrt(menor),tinta);
            }
            half4 frag(V v):SV_Target
            {
                float3 p=v.mundo;half3 n=normalize(v.normal);
                float2 costado=float2(p.x+p.z*.22,p.y+p.z*.14);
                float gran=manchas(costado*float2(.60,.41));
                float rotura=manchas(costado*float2(2.12,1.48));
                float2 bloque=float2(p.x*.43+p.y*.12+p.z*.15,p.y*.28+p.z*.084-p.x*.16);
                bloque+=float2(manchas(costado*.37),manchas(costado*.41+9.4))*.36;
                float2 junta=Diaclasa(bloque);
                float diaclasa=(1-smoothstep(.005,.07,junta.x))*smoothstep(.14,.74,gran);
                float estria=manchas(float2(p.x*1.16-p.y*.81+p.z*.18,p.y*.52+p.x*.097));
                float viruta=manchas(float2(p.x*2.48+p.y*.52,p.y*1.07-p.z*.41));
                float cara=n.x*.98-n.z*.22;
                float luz=smoothstep(-.39,.57,cara+(gran-.5)*.38+(junta.y-.5)*.49);
                // Las caras reciben dos luces: el cielo violeta por la sombra y el sol rosado por levante.
                // Los estratos claros son pinceladas oblicuas interrumpidas por otra fractura.
                float claro=saturate(.82*luz+(estria-.45)*.48+(viruta-.45)*.25+(rotura-.5)*.18);
                half3 roca=lerp(_RocaUmbria.rgb*half3(.66,.73,.88),_RocaSol.rgb,claro);
                roca*=1-.27*diaclasa;
                roca+=half3(.057,.025,.009)*smoothstep(.67,.85,.54*estria+.46*rotura)*(.25+.75*luz);
                float cornisa=smoothstep(.54,.91,n.y);
                float manchon=manchas(float2(p.x*.73+p.y*.16,p.y*.30+p.z*.21));
                float deposito=.47*v.hielo.x+.35*cornisa+.20*manchon+.13*gran+.083*rotura+
                    .050*junta.y+.037*estria+.044*v.hielo.y;
                float borde=max(fwidth(deposito)*.64,.011);
                float manto=smoothstep(.815-borde,.815+borde,deposito);
                float placa=smoothstep(-.40,.71,cara+(gran-.5)*.29);
                float ondula=manchas(costado*float2(.63,.18)+gran*.38);
                // En Cumbres el relleno se refleja en la nieve de la vertiente de sombra. La
                // cresta conserva el blanco cálido y la hendidura mantiene un azul de mayor croma.
                half3 nieve=lerp(_NieveUmbria.rgb,_NieveSol.rgb,saturate(.30+.62*placa+.14*ondula));
                nieve=min(nieve*1.28h,half3(.92,.91,.97));
                roca=lerp(roca,_RocaSol.rgb,.11h+.08h*claro);
                roca*=1.25h;
                half3 col=lerp(roca,nieve,manto);
                col=lerp(col,_NieveUmbria.rgb,.10*v.hielo.y);
                return half4(lerp(col,MixFog(col,v.niebla),.29),1);
            }
            ENDHLSL
        }
        UsePass "ElBosque/Cumbres/Ladera pintada/DepthOnly"
        UsePass "ElBosque/Cumbres/Ladera pintada/DepthNormals"
    }
}
