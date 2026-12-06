Shader "ElBosque/Chapoteo koi"
{
    Properties { _Edad ("Edad del impacto", Range(0,1)) = 0 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+5" "RenderType"="Transparent" }
        Pass
        {
            Cull Off ZWrite Off ZTest LEqual Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float _Edad;
            CBUFFER_END

            struct Datos { float3 pos:POSITION; float3 normal:NORMAL; float4 tipo:TEXCOORD0; };
            struct Variantes { float4 clip:SV_POSITION; float2 local:TEXCOORD0; float4 gota:TEXCOORD1; float3 mundo:TEXCOORD2; };
            Variantes Vert(Datos v)
            {
                Variantes o;
                float3 p=v.pos;
                float alpha=0;
                if (v.tipo.w>.5)
                {
                    float semilla=v.tipo.z;
                    float t=max(0,_Edad*1.28-(.012+.066*semilla));
                    float empuje=1.02+1.32*semilla;
                    float3 viaje=float3(v.tipo.x*(.09+t*(.45+.24*semilla)),
                        .011+t*(empuje-4.3*t),v.tipo.y*(.045+t*.37)+t*.26);
                    p+=viaje;
                    alpha=smoothstep(.008,.052,viaje.y)*(1-smoothstep(.26,.60,t));
                }
                o.mundo=TransformObjectToWorld(p);
                o.clip=TransformWorldToHClip(o.mundo);
                o.local=v.pos.xz;
                o.gota=float4(TransformObjectToWorldNormal(v.normal),alpha);
                if (v.tipo.w<.5) o.gota.w=-1;
                return o;
            }

            // Cada cresta tiene un lado que atrapa el cielo y otro que devuelve el verde oscuro del lago.
            float2 Cresta(float distancia, float radio, float grosor, float2 derivada)
            {
                float x=(distancia-radio)/grosor;
                return float2(exp(-x*x*1.7),exp(-(x+1.05)*(x+1.05)*1.45))
                    * saturate(grosor/max(.0008,length(derivada)));
            }

            half4 Frag(Variantes f):SV_Target
            {
                Light sol=GetMainLight();
                if (f.gota.w>=0)
                {
                    half3 n=normalize(f.gota.xyz);
                    half nl=saturate(dot(n,sol.direction));
                    half brillo=pow(saturate(dot(n,normalize(sol.direction+GetWorldSpaceNormalizeViewDir(f.mundo)))),17);
                    half borde=1-saturate(dot(n,GetWorldSpaceNormalizeViewDir(f.mundo)));
                    return half4(lerp(half3(.10,.37,.42),half3(.79,.93,.88),.12+.34*nl+.34*borde)+.42*brillo,
                        f.gota.w*(.32+.46*borde+.19*brillo));
                }

                float t=_Edad;
                float2 q=f.local;
                q.y=(q.y-.046*t)*.90;
                float d=length(q);
                float2 dir=q/max(.001,d);
                float banda=sin(4*dir.x+5*dir.y)+.55*sin(11*dir.y-7*dir.x);
                d+=banda*(.003+.006*t);
                float2 dd=float2(ddx(d),ddy(d));
                float2 ola=Cresta(d,.047+.67*pow(max(t,0),.79),.009+.009*t,dd);
                float t2=saturate((t-.11)/.89);
                ola+=.58*Cresta(d,.045+.47*t2,.009+.006*t2,dd)*smoothstep(.11,.21,t);
                float t3=saturate((t-.22)/.78);
                ola+=.27*Cresta(d,.054+.32*t3,.008+.006*t3,dd)*smoothstep(.22,.31,t);
                float tramo=.62+.38*sin(banda*2.1+dir.y*9.0+t*2.2);
                float vida=smoothstep(0,.045,t)*(1-smoothstep(.26,1,t));
                float luz=ola.x*tramo*vida;
                float sombra=ola.y*(.67+.23*dir.y)*vida;
                float centro=exp(-36*d*d)*(1-smoothstep(.045,.26,t))*smoothstep(0,.04,t);
                float brillo=luz*(.43+.25*saturate(dot(dir,normalize(sol.direction.xz+float2(.0001,0)))));
                float densidad=sombra*.34+brillo+centro*.11;
                clip(densidad-.003);
                half3 color=(half3(.075,.32,.34)*(sombra*.34+centro*.11)+half3(.66,.86,.80)*brillo)/max(.003,densidad);
                return half4(color,saturate(densidad));
            }
            ENDHLSL
        }
    }
}
