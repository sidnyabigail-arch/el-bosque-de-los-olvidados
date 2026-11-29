// Agua quieta del Jardín Último (estanque de la fuente, taza y estanque de la cascada) y agua que cae
// (chorros de la fuente, cascada): el mismo material con _Fall a 0 o a 1. La lámina es verde azulada y
// honda, con manchas del cielo del atardecer, ondas finas que derivan despacio y chispas; el chorro es
// blanco azulado con vetas que bajan. No necesita UV: todo sale de la posición en el mundo.
// Luz suave como Agua.shader y Dibujo.shader.
Shader "ElBosque/Estanque"
{
    Properties
    {
        _BaseColor ("Agua clara", Color) = (0.2, 0.45, 0.5, 1)
        _DeepColor ("Agua honda", Color) = (0.08, 0.2, 0.28, 1)
        _RippleColor ("Cresta de las ondas", Color) = (0.75, 0.86, 0.88, 1)
        _SkyColor ("Reflejo del cielo", Color) = (1, 0.72, 0.55, 1)
        _FoamColor ("Espuma", Color) = (0.95, 0.97, 0.98, 1)
        _Fall ("Agua que cae (0 = lámina, 1 = chorro)", Range(0, 1)) = 0
        _Speed ("Velocidad", Float) = 0.5
        _Scale ("Tamaño del dibujo", Float) = 1
        _Sparkle ("Chispas", Range(0, 1)) = 0.5
        _ShadeColor ("Tono de la sombra", Color) = (0.6, 0.5, 0.62, 1)
        _LightAmount ("Luz de la escena (0 = sin luz)", Range(0, 1)) = 0.6
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half4 _DeepColor;
            half4 _RippleColor;
            half4 _SkyColor;
            half4 _FoamColor;
            half _Fall;
            float _Speed;
            float _Scale;
            half _Sparkle;
            half4 _ShadeColor;
            half _LightAmount;
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "Estanque"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Luz/ReflejoComun.hlsl"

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

            float Hash(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }

            float Noise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(Hash(i), Hash(i + float2(1, 0)), f.x), lerp(Hash(i + float2(0, 1)), Hash(i + float2(1, 1)), f.x), f.y);
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float t = _Time.y * _Speed;
                float3 p = input.positionWS * _Scale;
                half3 albedo;
                half sparkle = 0;
                if (_Fall > 0.5)
                {
                    // Chorro: vetas finas que bajan deprisa, más blancas donde se juntan.
                    float across = p.x * 0.8 + p.z * 0.6;
                    float streak = Noise(float2(across * 22.0, p.y * 2.2 + t * 5.0)) * 0.6 + Noise(float2(across * 9.0, p.y * 4.5 + t * 8.0)) * 0.4;
                    albedo = lerp(_RippleColor.rgb, _FoamColor.rgb, smoothstep(0.3, 0.7, streak));
                }
                else
                {
                    // Lámina: fondo hondo con manchas claras, reflejo del cielo y ondas finas que derivan.
                    float broad = Noise(p.xz * 0.7 + float2(t * 0.06, -t * 0.04));
                    albedo = lerp(_DeepColor.rgb, _BaseColor.rgb, smoothstep(0.25, 0.8, broad));
                    float sky = Noise(p.xz * 0.45 + float2(-t * 0.05, t * 0.03) + 11.3);
                    albedo = lerp(albedo, _SkyColor.rgb, smoothstep(0.5, 0.82, sky) * 0.5);
                    float ripple = Noise(float2(p.x * 2.6 + t * 0.35, p.z * 6.5)) * 0.6 + Noise(float2(p.x * 5.2 - t * 0.5, p.z * 11.0 + 3.7)) * 0.4;
                    float crest = smoothstep(0.6, 0.66, ripple) * (1.0 - smoothstep(0.7, 0.78, ripple));
                    albedo = lerp(albedo, _RippleColor.rgb, crest * 0.5);
                    sparkle = smoothstep(0.9, 0.96, Noise(p.xz * 17.0 + float2(t * 0.7, 0.0))) * smoothstep(0.5, 0.8, Noise(p.xz * 3.0 + t * 1.3)) * _Sparkle;
                }

                float3 normal = normalize(input.normalWS);
                Light mainLight = GetMainLight(TransformWorldToShadowCoord(input.positionWS));
                half shadow = mainLight.shadowAttenuation * ElBosqueSombraDeNubes(input.positionWS);
                half lit = lerp(smoothstep(-0.4h, 0.5h, abs(dot(normal, mainLight.direction))), 1.0h, _Fall) * shadow;
                half3 light = lerp(ElBosqueTonoDeSombra(_ShadeColor.rgb), half3(1, 1, 1), lit) * mainLight.color + SampleSH(half3(0, 1, 0)) * 0.45h;

                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                #if defined(_ADDITIONAL_LIGHTS)
                uint lightCount = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(lightCount)
                    Light extra = GetAdditionalLight(lightIndex, input.positionWS, half4(1, 1, 1, 1));
                    light += extra.color * saturate(extra.distanceAttenuation) * 0.8h;
                LIGHT_LOOP_END
                #endif

                light = lerp(half3(1, 1, 1), light, _LightAmount);
                half3 color = albedo * light + sparkle * shadow * mainLight.color * 0.7h;
                color = ReflejoBrillo(color, input.positionWS, normal, mainLight, 1 - _Fall);
                return half4(color, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On
            ColorMask R

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            float4 Vert(float4 positionOS : POSITION) : SV_POSITION { return TransformObjectToHClip(positionOS.xyz); }
            half Frag() : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }
            ZWrite On

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 normalWS : TEXCOORD0;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target { return half4(NormalizeNormalPerPixel(input.normalWS), 0); }
            ENDHLSL
        }
    }
}
