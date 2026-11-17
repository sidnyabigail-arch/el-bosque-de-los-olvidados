// Halo y chispas del Jardín Último (cervatilla, cristales, faroles): partículas aditivas con un degradado
// redondo calculado, sin textura. El color de cada partícula (HDR) decide cuánto alimenta el resplandor.
Shader "ElBosque/Resplandor"
{
    Properties
    {
        [HDR] _Color ("Tinte", Color) = (1, 1, 1, 1)
        _Power ("Caída del brillo", Range(0.5, 6)) = 2
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent+10" "IgnoreProjector" = "True" }

        Pass
        {
            Name "Resplandor"
            Tags { "LightMode" = "UniversalForward" }
            Blend One One
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                half _Power;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = input.uv;
                output.color = input.color;
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                half glow = pow(saturate(1.0h - length(input.uv - 0.5) * 2.0h), _Power);
                return half4(input.color.rgb * _Color.rgb * (glow * input.color.a), 0);
            }
            ENDHLSL
        }
    }
}
