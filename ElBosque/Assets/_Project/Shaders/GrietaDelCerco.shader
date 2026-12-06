Shader "ElBosque/Conservador/Grieta del cerco"
{
    Properties
    {
        [HDR] _BaseColor ("Savia", Color) = (1,.66,.22,1)
        _Carga ("Progreso del cierre",Range(0,1))=0
        _Intensidad ("Presencia de la grieta",Range(0,1))=1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent+1" }
        Pass
        {
            Name "Raíces bajo el pavimento"
            Blend SrcAlpha OneMinusSrcAlpha
            Cull Off
            ZWrite Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float _Carga, _Intensidad;
            CBUFFER_END
            struct A { float3 pos:POSITION; float2 uv:TEXCOORD0; };
            struct V { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; };
            V Vert(A a) { V o; o.pos=TransformObjectToHClip(a.pos); o.uv=a.uv; return o; }
            half4 Frag(V v):SV_Target
            {
                float2 p=(v.uv-.5)*4.8;
                float radio=length(p);
                float a=atan2(p.y,p.x);
                // Una fisura de madera con quiebres finos, leíble sobre losas claras y oscuras.
                float zig=abs(frac(a*29./6.283185+.18*sin(7.*a))-.5);
                float r=1.72+.034*sin(9.*a)+.08*(zig-.25);
                float d=abs(radio-r);
                float aa=max(fwidth(radio),.007);
                float orilla=1.-smoothstep(.046,.046+aa,d);
                float hilo=1.-smoothstep(.013,.013+aa,d);
                float arco=abs(frac(a/6.283185+.5)-.5)*2.;
                float frente=smoothstep(arco-.06,arco+.04,_Carga*1.08);
                // Las ramificaciones crecen fuera del anillo. El centro queda libre para leer el tiro.
                float tramo=radio-r;
                float sector=a*8./6.283185+.5;
                float nervio=abs(frac(sector+tramo*(.61+.16*sin(4.*a))+.05*sin(28.*tramo))-.5);
                float ramal=(1.-smoothstep(.012,.040,nervio))*smoothstep(-.025,.028,tramo)*
                    (1.-smoothstep(.16,.35,tramo))*frente;
                float aureola=exp2(-26.*d)*.36*frente;
                float alpha=saturate(.70*orilla+.80*hilo+.90*ramal+aureola)*_Intensidad;
                half3 oscuro=half3(.067,.026,.041);
                half3 luz=lerp(_BaseColor.rgb,half3(1,.88,.68),.27);
                half3 color=lerp(oscuro,luz*(1.22+.55*frente),saturate(hilo*(.38+.62*frente)+ramal+.6*aureola));
                return half4(color,alpha);
            }
            ENDHLSL
        }
    }
}
