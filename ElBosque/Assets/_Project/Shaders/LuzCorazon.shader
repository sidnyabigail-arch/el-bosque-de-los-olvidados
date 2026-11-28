// Luz de dentro del árbol del Corazón Blanco (Corazon_Arbol_Luz): los volúmenes que se ven entre las ramas.
// No es un objeto, es resplandor. Por eso, a diferencia de Dibujo:
// - transparente y sin escribir profundidad: el contorno de pantalla (Bordes.shader) no la perfila y la oclusión
//   ambiental de pantalla no la mancha ni oscurece lo que tiene detrás;
// - sin sombreado de tinta ni caras: el brillo sale de cuánto mira cada punto a quien lo ve (pleno en el centro del
//   volumen, nada en la silueta), así que el borde del icosaedro no se ve;
// - se funde con lo opaco que atraviesa (ramas, almohadillas) en vez de cortarlo con una línea dura;
// - un poco translúcida: suma su luz y tapa solo una parte de lo que hay detrás (_Cover).
// Sigue respetando la profundidad: detrás de una almohadilla no se ve, entre racimos sí.
Shader "ElBosque/Corazon/Luz"
{
    Properties
    {
        _Color ("Color de la luz", Color) = (1, 0.86, 0.62, 1)
        _Intensity ("Brillo", Range(0, 3)) = 1
        _Falloff ("Caída hacia la silueta", Range(0.3, 8)) = 1.6
        _Cover ("Cuánto tapa lo de detrás", Range(0, 1)) = 0.45
        _Soft ("Fundido con lo opaco (m)", Range(0.01, 3)) = 0.5
        _CoreColor ("Color del centro", Color) = (1, 0.97, 0.86, 1)
        _Core ("Centro más claro", Range(0, 1)) = 0.5
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" }

        Pass
        {
            Name "Luz"
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Back

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                half _Intensity;
                half _Falloff;
                half _Cover;
                float _Soft;
                half4 _CoreColor;
                half _Core;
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
                half fog : TEXCOORD2;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.fog = ComputeFogFactor(output.positionCS.z);
                return output;
            }

            // Profundidad en metros de lo opaco que hay detrás (también con la cámara ortográfica del juego).
            float SceneEyeDepth(float2 uv)
            {
                float raw = SampleSceneDepth(uv);
                if (unity_OrthoParams.w > 0.5)
                {
                    #if UNITY_REVERSED_Z
                    raw = 1.0 - raw;
                    #endif
                    return lerp(_ProjectionParams.y, _ProjectionParams.z, raw);
                }
                return LinearEyeDepth(raw, _ZBufferParams);
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float3 normal = normalize(input.normalWS);
                float3 view = GetWorldSpaceNormalizeViewDir(input.positionWS);
                half facing = saturate(dot(normal, view));
                // Pleno donde el volumen mira a quien lo ve, nada en la silueta.
                half mask = pow(facing, _Falloff);
                // Fundido con lo opaco que el volumen atraviesa.
                float2 uv = GetNormalizedScreenSpaceUV(input.positionCS);
                float behind = SceneEyeDepth(uv) - (-TransformWorldToView(input.positionWS).z);
                mask *= saturate(behind / max(_Soft, 0.001));
                half core = pow(facing, _Falloff * 3.0) * _Core;
                half3 color = lerp(_Color.rgb, _CoreColor.rgb, core) * (_Intensity * mask);
                color = MixFogColor(color, half3(0, 0, 0), input.fog);
                return half4(color, saturate(mask * _Cover));
            }
            ENDHLSL
        }
    }
}
