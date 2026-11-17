// Vidrio del invernadero del Jardín Último: transparente, a dos caras, más opaco en ángulos rasantes,
// con brillos diagonales y un resplandor ámbar que viene de dentro. No escribe profundidad: el pase de
// bordes perfila la estructura y lo que hay detrás.
Shader "ElBosque/Cristal"
{
    Properties
    {
        _BaseColor ("Tinte del vidrio", Color) = (0.86, 0.93, 0.97, 1)
        _Alpha ("Opacidad de frente", Range(0, 1)) = 0.14
        _EdgeAlpha ("Opacidad en ángulo rasante", Range(0, 1)) = 0.45
        _GlowColor ("Resplandor interior", Color) = (1, 0.72, 0.36, 1)
        _Glow ("Cantidad de resplandor", Range(0, 2)) = 0.5
        _Streaks ("Brillos diagonales", Range(0, 1)) = 0.35
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" }

        Pass
        {
            Name "Cristal"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha, One OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half _Alpha;
                half _EdgeAlpha;
                half4 _GlowColor;
                half _Glow;
                half _Streaks;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float3 normal = normalize(input.normalWS);
                float3 view = GetWorldSpaceNormalizeViewDir(input.positionWS);
                half facing = abs(dot(normal, view));
                half fresnel = pow(1.0h - facing, 2.5h);
                // Brillos: franjas diagonales anchas y estrechas que cruzan cada paño.
                float band = input.positionWS.x * 0.9 + input.positionWS.y * 1.6 + input.positionWS.z * 0.5;
                half streak = smoothstep(0.78, 0.9, frac(band * 0.55)) * 0.7h + smoothstep(0.9, 0.97, frac(band * 1.3 + 0.37)) * 0.5h;
                streak *= _Streaks;
                half alpha = saturate(lerp(_Alpha, _EdgeAlpha, fresnel) + streak * 0.5h);
                half3 color = _BaseColor.rgb + _GlowColor.rgb * _Glow * (0.55h + 0.45h * facing) + streak;
                return half4(color, alpha);
            }
            ENDHLSL
        }
    }
}
