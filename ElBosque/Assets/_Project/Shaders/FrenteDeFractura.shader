Shader "ElBosque/Conservador/Frente de fractura"
{
    Properties
    {
        [HDR] _Color ("Savia", Color) = (1,.63,.12,1)
        _Frente ("Posición longitudinal en la falla", Float) = 0
        _Rescoldo ("Calor que queda en el suelo", Range(0,1)) = 1
        [Toggle] _Hebra ("Filamento de la mano", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent+10" }
        Pass
        {
            Blend One One
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                float _Frente, _Rescoldo, _Hebra;
            CBUFFER_END
            struct A { float4 p : POSITION; float2 uv : TEXCOORD0; half4 color : COLOR; };
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; half4 color : COLOR; };
            V Vert(A a)
            {
                V o;
                o.p = TransformObjectToHClip(a.p.xyz);
                o.uv = a.uv;
                o.color = a.color;
                return o;
            }
            half4 Frag(V i) : SV_Target
            {
                float borde = abs(i.uv.y * 2.0 - 1.0);
                float nucleo = 1.0 - smoothstep(.05,.30,borde);
                float halo = pow(saturate(1.0-borde), 2.4);
                // La UV longitudinal del lecho está grabada en metros del modelo original.
                float d = _Frente - i.uv.x;
                float cabeza = exp2(-9.0*d*d);
                float estela = smoothstep(-.13,.04,d) * (.20 + .55*exp2(-2.0*max(0.,d)));
                float calor = _Hebra > .5 ? i.color.a : (cabeza + estela) * _Rescoldo;
                half3 tono = _Color.rgb * halo + lerp(_Color.rgb, half3(1,.9,.72), .42h) * (1.6h*nucleo);
                return half4(tono * calor, 0);
            }
            ENDHLSL
        }
    }
}
