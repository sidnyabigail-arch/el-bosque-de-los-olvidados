// Sombreado del juego para personajes con textura pintada sobre su UV (el gato de Tripo, 2026-11-26). Es Dibujo.shader
// (misma rampa de luz entre la sombra malva y el sol, mismas sombras, faroles y niebla, y los mismos pases de sombra y
// profundidad de los que vive el contorno de Bordes.shader) con dos cambios:
// - El color sale de _BaseMap muestreada con la UV de la malla (TEXCOORD0), no proyectada por posición.
// - El nivel de mip no sale de las derivadas de la UV, que saltan en cada costura entre islas (el atlas de Tripo tiene
//   2 058 islas, muchas de una o dos caras): sale del tamaño del píxel en el mundo y de los téxeles por metro del atlas,
//   que es continuo, y se limita con _MaxMip para que una isla pequeña no se mezcle con sus vecinas en los mips bajos.
// La textura ya trae su claroscuro pintado: _ShadeColor es la sombra propia que se pone encima (más clara que la de
// Dibujo). _BaseColor multiplica la textura (HitFlash lo cambia con un MaterialPropertyBlock); _EmissionColor como en URP.
Shader "ElBosque/DibujoPersonaje"
{
    Properties
    {
        _BaseColor ("Color (multiplica la textura)", Color) = (1, 1, 1, 1)
        _BaseMap ("Textura (UV de la malla)", 2D) = "white" {}
        _TexelsPerMeter ("Téxeles del atlas por metro de superficie", Float) = 1250
        _MipBias ("Sesgo del mip (negativo = más nítido)", Range(-3, 2)) = -0.5
        _MaxMip ("Mip más bajo que se usa", Range(0, 8)) = 2
        _ShadeColor ("Tono de la sombra", Color) = (0.72, 0.68, 0.8, 1)
        _ShadeThreshold ("Centro del paso a la sombra", Range(-1, 1)) = 0.05
        _LightWrap ("Rampa entre sombra y luz", Range(0, 1)) = 0.45
        _ShadeSoftness ("Suavidad extra de la rampa", Range(0, 0.5)) = 0.015
        _HighlightBoost ("Luz en las caras de frente al sol", Range(0, 0.5)) = 0
        _AmbientStrength ("Luz del cielo y del suelo", Range(0, 1)) = 0.45
        [HDR] _EmissionColor ("Emisión", Color) = (0, 0, 0, 0)
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Caras que se descartan", Float) = 2
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            float _TexelsPerMeter;
            float _MipBias;
            float _MaxMip;
            half4 _ShadeColor;
            half _ShadeThreshold;
            half _LightWrap;
            half _ShadeSoftness;
            half _HighlightBoost;
            half _AmbientStrength;
            half4 _EmissionColor;
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "DibujoPersonaje"
            Tags { "LightMode" = "UniversalForward" }
            Cull [_Cull]

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _LIGHT_COOKIES
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            #include "Luz/LuzComun.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float2 uv : TEXCOORD2;
                half fog : TEXCOORD3;
            };

            TEXTURE2D(_BaseMap);

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.uv = input.uv;
                output.fog = ComputeFogFactor(output.positionCS.z);
                return output;
            }

            half3 Albedo(Varyings input)
            {
                // Metros de superficie que cubre el píxel (lo más largo de sus dos lados) por téxeles por metro: el mip
                // que tocaría con una UV de densidad uniforme. Continuo en las costuras de la UV.
                float3 dx = ddx(input.positionWS), dy = ddy(input.positionWS);
                float texels = max(length(dx), length(dy)) * _TexelsPerMeter;
                float lod = clamp(log2(max(texels, 1e-4)) + _MipBias, 0.0, _MaxMip);
                return SAMPLE_TEXTURE2D_LOD(_BaseMap, sampler_TrilinearClamp, input.uv, lod).rgb * _BaseColor.rgb;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float3 normal = normalize(input.normalWS);
                Light mainLight = GetMainLight(TransformWorldToShadowCoord(input.positionWS));
                #if defined(_LIGHT_COOKIES)
                    mainLight.color *= SampleMainLightCookie(input.positionWS);
                #endif
                half facing = dot(normal, mainLight.direction);
                half wrap = max(_LightWrap + _ShadeSoftness, 0.001h);
                half shadow = mainLight.shadowAttenuation * ElBosqueSombraDeNubes(input.positionWS);
                half lit = smoothstep(_ShadeThreshold - wrap, _ShadeThreshold + wrap, facing) * shadow;

                half3 ambient = SampleSH(normalize(normal * 0.5 + float3(0.0, 0.6, 0.0)));
                half glow = 1.0h + _HighlightBoost * smoothstep(0.45h, 0.95h, facing) * shadow;
                half3 light = lerp(ElBosqueTonoDeSombra(_ShadeColor.rgb), half3(glow, glow, glow), lit) * mainLight.color + ambient * _AmbientStrength;

                half3 vista = GetWorldSpaceNormalizeViewDir(input.positionWS);
                half3 luzDeBorde = mainLight.color * shadow * ElBosqueLuzDeBorde(normal, vista, mainLight.direction);
                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                #if defined(_ADDITIONAL_LIGHTS)
                uint lightCount = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(lightCount)
                    Light extra = GetAdditionalLight(lightIndex, input.positionWS, half4(1, 1, 1, 1));
                    half towards = smoothstep(-0.2h, 0.6h, dot(normal, extra.direction)) * 0.7h + 0.3h;
                    luzDeBorde += extra.color * saturate(extra.distanceAttenuation) * extra.shadowAttenuation
                        * ElBosqueLuzDeBorde(normal, vista, extra.direction);
                    light += extra.color * saturate(extra.distanceAttenuation) * extra.shadowAttenuation * towards * 0.8h;
                LIGHT_LOOP_END
                #endif

                half3 color = Albedo(input) * light + _EmissionColor.rgb;
                half filo = 1.0h - saturate(dot(normal, GetWorldSpaceNormalizeViewDir(input.positionWS)));
                half3 ribetePrevio = _ElBosqueRibete.rgb * filo * filo * smoothstep(-.65h, .8h, facing);
                color += lerp(ribetePrevio, luzDeBorde, _ElBosqueRespuestaMaterial.z);
                color = MixFog(color, input.fog);
                return half4(color, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ZWrite On
            ZTest LEqual
            ColorMask 0
            Cull [_Cull]

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

            float3 _LightDirection;
            float3 _LightPosition;

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };

            float4 Vert(Attributes input) : SV_POSITION
            {
                float3 positionWS = TransformObjectToWorld(input.positionOS.xyz);
                float3 normalWS = TransformObjectToWorldNormal(input.normalOS);
                #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                float3 lightDirection = normalize(_LightPosition - positionWS);
                #else
                float3 lightDirection = _LightDirection;
                #endif
                float4 positionCS = TransformWorldToHClip(ApplyShadowBias(positionWS, normalWS, lightDirection));
                #if UNITY_REVERSED_Z
                positionCS.z = min(positionCS.z, UNITY_NEAR_CLIP_VALUE);
                #else
                positionCS.z = max(positionCS.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                return positionCS;
            }

            half4 Frag() : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On
            ColorMask R
            Cull [_Cull]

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
            Cull [_Cull]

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
