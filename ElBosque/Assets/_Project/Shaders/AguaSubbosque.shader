Shader "ElBosque/Subbosque/Agua de los manantiales"
{
    Properties
    {
        [Enum(Lago,0,Cauce,1,Cascada,2,Pilon,3,Espuma,4)] _Modo ("Superficie", Float) = 0
        _Velocidad ("Ritmo del agua", Range(0,2)) = 0.75
        _Fondo ("Sombra del agua", Color) = (0.16,0.23,0.38,1)
        _Agua ("Cuerpo", Color) = (0.27,0.50,0.66,1)
        _Luz ("Reflejo", Color) = (0.63,0.82,0.93,1)
        _Espuma ("Espuma", Color) = (0.86,0.94,1,1)
        _Impacto ("Impacto del chorro en el mundo", Vector) = (0,0,0,0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Cull Off
        Pass
        {
            Name "Agua"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Fondo, _Agua, _Luz, _Espuma;
                float4 _Impacto;
                float _Modo, _Velocidad;
            CBUFFER_END
            struct Attributes { float4 positionOS:POSITION; float2 uv:TEXCOORD0; };
            struct Varyings { float4 positionCS:SV_POSITION; float3 world:TEXCOORD0; float2 uv:TEXCOORD1; half fog:TEXCOORD2; };
            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.world=TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS=TransformWorldToHClip(o.world);
                o.uv=v.uv;
                o.fog=ComputeFogFactor(o.positionCS.z);
                return o;
            }
            // A medida que la cresta ocupa menos de un píxel se desvanece hacia su cobertura media.
            float crest(float phase,float width)
            {
                float footprint=max(fwidth(phase),0.009);
                float edge=abs(frac(phase+.5)-.5);
                float band=1-smoothstep(width,width+footprint,edge);
                return lerp(band,2*width,smoothstep(.17,.55,footprint));
            }
            half4 Frag(Varyings i):SV_Target
            {
                float t=_Time.y*_Velocidad;
                float2 p=i.world.xz;
                float along=dot(p,float2(.80,-.60)), across=dot(p,float2(.60,.80));
                if(_Modo>.5 && _Modo<1.5){along=i.uv.y;across=i.uv.x;}
                float speed=_Modo<.5 ? .23 : .74;
                float run=along-t*speed;
                float meander=.23*sin(across*4.7+run*1.2)+.13*sin(across*7.1-run*2.7);
                // En Valdara el reflejo ancho recorre el cauce al 60 % del avance de las crestas.
                float reflection=along-t*speed*.60;
                float tint=.51+.21*sin(reflection*3.3+meander*2.7)+.14*sin(across*4.3-reflection*1.9);
                half3 color=lerp(_Fondo.rgb,_Agua.rgb,saturate(tint));
                float mask=smoothstep(-.4,.66,sin(across*4.4+run*2.0)+.55*sin(run*5.1-across*2));
                float ripple=crest(run*1.82+meander,.056)*mask;
                color=lerp(color,_Luz.rgb,(_Modo>2.5 ? .21 : .51)*ripple);
                if(_Modo>1.5 && _Modo<2.5)
                {
                    // La pendiente y el desplazamiento hacia el sur mantienen la bajada en las repisas horizontales.
                    float down=-i.world.y-.42*p.y;
                    float travel=down*2.8-t*2.25;
                    float lane=p.x*8.1+.32*sin(down*3.7-t*2.9);
                    float rivulet=.5+.5*sin(lane+.58*sin(travel*2.1+lane*.49));
                    color=lerp(_Agua.rgb,_Luz.rgb,.27+.60*rivulet);
                    color=lerp(color,_Espuma.rgb,.78*crest(travel+.22*sin(lane),.11)*smoothstep(.08,.88,rivulet));
                }
                if(_Modo>2.5 && _Modo<3.5)
                {
                    float2 offset=p-_Impacto.xz;
                    float distanceToJet=length(offset);
                    float chop=.10*sin(offset.x*7.6+offset.y*4.1-t)+.035*sin(offset.y*15-t*.7);
                    float ring=crest(distanceToJet*3.0-t*1.43+chop,.050);
                    float spread=1-smoothstep(.50,1.63,distanceToJet);
                    float breaks=.39+.61*smoothstep(-.50,.68,sin(offset.x*8.2+offset.y*2.2-t*.8)+.42*sin(offset.y*12+t*.55));
                    color=lerp(color,_Luz.rgb,ring*breaks*(.23+.66*spread));
                    color=lerp(color,_Espuma.rgb,(1-smoothstep(.04,.17,distanceToJet))*(.70+.17*sin(9*t)));
                }
                if(_Modo>3.5)
                {
                    float swell=.5+.5*sin(p.x*12+p.y*4-t*4.7);
                    color=lerp(_Agua.rgb,_Espuma.rgb,.30+.70*swell);
                }
                return half4(MixFog(color,i.fog),1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
}
