// Agua clara del lago de la Aldea Sumergida: un tono liso con ondas a rodales y chispas, que deja ver
// lo que hay hundido. La opacidad sale de la hondura: junto a muros y postes el agua es casi transparente y, al
// ganar fondo, se cierra en el color hondo. Donde algo corta la lámina deja un ribete claro de espuma.
// Necesita la textura de profundidad de la cámara (la misma que usa el pase de contornos).
Shader "ElBosque/AguaClara"
{
    Properties
    {
        _BaseColor ("Agua clara", Color) = (0.22, 0.63, 0.58, 1)
        _DeepColor ("Agua honda", Color) = (0.08, 0.36, 0.4, 1)
        _RippleColor ("Cresta de las ondas", Color) = (0.75, 0.95, 0.9, 1)
        _SkyColor ("Reflejo del cielo", Color) = (0.55, 0.9, 0.82, 1)
        _Speed ("Velocidad", Float) = 0.4
        _Scale ("Tamaño del dibujo", Float) = 1
        _Sparkle ("Chispas", Range(0, 1)) = 0.5
        _ShadeColor ("Tono de la sombra", Color) = (0.5, 0.66, 0.7, 1)
        _LightAmount ("Luz de la escena (0 = sin luz)", Range(0, 1)) = 0.9
        _Clarity ("Hondura a la que deja de verse el fondo (m)", Float) = 1.6
        _ShallowAlpha ("Opacidad a ras de superficie", Range(0, 1)) = 0.4
        _Foam ("Ribete donde algo corta el agua", Range(0, 1)) = 0.6
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent-10" "IgnoreProjector" = "True" }
        Cull Off
        ZWrite Off
        Blend SrcAlpha OneMinusSrcAlpha

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half4 _DeepColor;
            half4 _RippleColor;
            half4 _SkyColor;
            float _Speed;
            float _Scale;
            half _Sparkle;
            half4 _ShadeColor;
            half _LightAmount;
            float _Clarity;
            half _ShallowAlpha;
            half _Foam;
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "AguaClara"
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
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            TEXTURE2D_X_FLOAT(_ElBosqueFondoLago);
            float _ElBosqueUsaFondoLago;

            struct Attributes
            {
                float4 positionOS : POSITION;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float eyeDepth : TEXCOORD1;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.eyeDepth = -TransformWorldToView(output.positionWS).z;
                return output;
            }

            float Hash(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }

            float Noise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(Hash(i), Hash(i + float2(1, 0)), f.x), lerp(Hash(i + float2(0, 1)), Hash(i + float2(1, 1)), f.x), f.y);
            }

            // Profundidad de lo que hay detrás del agua, en metros desde la cámara (vale en perspectiva y en ortográfica).
            float SceneEyeDepth(float2 uv)
            {
                float raw = _ElBosqueUsaFondoLago > .5
                    ? SAMPLE_TEXTURE2D_X_LOD(_ElBosqueFondoLago, sampler_PointClamp, UnityStereoTransformScreenSpaceTex(uv), 0).r
                    : SampleSceneDepth(uv);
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
                float t = _Time.y * _Speed;
                float3 p = input.positionWS * _Scale;

                // Hondura en vertical bajo este punto de la lámina.
                float2 uv = GetNormalizedScreenSpaceUV(input.positionCS);
                float3 forward = -UNITY_MATRIX_V[2].xyz;
                float3 ray = unity_OrthoParams.w > 0.5 ? forward : normalize(input.positionWS - _WorldSpaceCameraPos);
                float along = (SceneEyeDepth(uv) - input.eyeDepth) / max(dot(ray, forward), 0.1);
                float depth = max(along, 0.0) * abs(ray.y);

                // El agua pintada es un tono liso roto a pinceladas: manchas alargadas, más hondas unas y más claras
                // otras, de dos tamaños (unos 3 × 1 m y 1 × 0,4 m), que apenas se mueven; encima, las crestas finas de
                // las ondas, a rodales. Con la hondura se oscurece.
                float3 w = input.positionWS;
                float broad = Noise(w.xz * 0.11 + float2(t * 0.02, -t * 0.015));
                float stroke = Noise(float2(w.x * 0.35 + t * 0.03, w.z * 1.1 - t * 0.02)) * 0.6 + Noise(float2(w.x * 0.9 - t * 0.05, w.z * 2.6 + 5.3)) * 0.4;
                half deepness = saturate(0.1 + 0.35 * saturate(depth / 3.0) + (broad - 0.5) * 0.35);
                // Las manchas tienen borde: no es un degradado, son pinceladas de un tono sobre otro.
                half3 albedo = lerp(_BaseColor.rgb, _DeepColor.rgb, saturate(deepness + smoothstep(0.54, 0.4, stroke) * 0.75));
                albedo = lerp(albedo, _SkyColor.rgb, smoothstep(0.57, 0.7, stroke) * 0.55);
                float ripple = Noise(float2(p.x * 1.3 + t * 0.3, p.z * 5.5)) * 0.6 + Noise(float2(p.x * 2.9 - t * 0.42, p.z * 9.0 + 3.7)) * 0.4;
                float crest = smoothstep(0.62, 0.68, ripple) * (1.0 - smoothstep(0.7, 0.76, ripple));
                crest *= smoothstep(0.3, 0.65, Noise(w.xz * 0.35 + 4.2 + t * 0.02));
                albedo = lerp(albedo, _RippleColor.rgb, crest * 0.55);
                half sparkle = smoothstep(0.9, 0.96, Noise(p.xz * 17.0 + float2(t * 0.7, 0.0))) * smoothstep(0.5, 0.8, Noise(p.xz * 3.0 + t * 1.3)) * _Sparkle;

                // Ribete: anillos claros que se abren donde un poste o un muro corta el agua.
                float ring = 0.5 + 0.5 * sin(depth * 46.0 - t * 5.0 + Noise(p.xz * 2.0) * 3.0);
                half foam = (1.0 - smoothstep(0.0, 0.22, depth)) * smoothstep(0.35, 0.8, ring) * _Foam;
                // Y una línea clara fija justo donde el muro o el poste entra en el agua, como la pinta el concepto.
                foam = max(foam, (1.0 - smoothstep(0.015, 0.07, depth)) * _Foam);
                albedo = lerp(albedo, lerp(_RippleColor.rgb, half3(1, 1, 1), 0.45), foam);

                Light mainLight = GetMainLight(TransformWorldToShadowCoord(input.positionWS));
                half shadow = mainLight.shadowAttenuation * ElBosqueSombraDeNubes(input.positionWS);
                half lit = smoothstep(-0.4h, 0.5h, abs(mainLight.direction.y)) * shadow;
                half3 light = lerp(ElBosqueTonoDeSombra(_ShadeColor.rgb), half3(1, 1, 1), lit) * mainLight.color + SampleSH(half3(0, 1, 0)) * 0.45h;

                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.normalizedScreenSpaceUV = uv;
                // Reflejo de cada farol: con la cámara mirando desde arriba, la luz de un farol colgado se ve en el agua
                // algo más cerca de la cámara que él, partida por las ondas en un reguero vertical. La normal se tuerce
                // con las mismas ondas (más deprisa a lo largo de z: el reguero sale alargado en vertical).
                half3 glints = half3(0, 0, 0);
                float3 toCamera = unity_OrthoParams.w > 0.5 ? -forward : normalize(_WorldSpaceCameraPos - input.positionWS);
                float3 waveNormal = normalize(float3((ripple - 0.5) * 0.35, 1.0, (Noise(float2(p.x * 1.1 - t * 0.2, p.z * 7.5 + 9.1)) - 0.5) * 0.9));
                float3 mirror = reflect(-toCamera, waveNormal);
                #if defined(_ADDITIONAL_LIGHTS)
                uint lightCount = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(lightCount)
                    Light extra = GetAdditionalLight(lightIndex, input.positionWS, half4(1, 1, 1, 1));
                    light += extra.color * saturate(extra.distanceAttenuation) * 0.8h;
                    half spec = pow(saturate(dot(mirror, extra.direction)), 30.0h);
                    glints += extra.color * spec * saturate(extra.distanceAttenuation * 5.0h);
                LIGHT_LOOP_END
                #endif

                light = lerp(half3(1, 1, 1), light, _LightAmount);
                half3 color = albedo * light + sparkle * shadow * mainLight.color * 0.7h + glints * 1.6h;
                color = ReflejoBrillo(color, input.positionWS, float3(0,1,0), mainLight, .62);
                half alpha = saturate(lerp(_ShallowAlpha, 1.0h, saturate(depth / max(_Clarity, 0.05))) + crest * 0.25 + foam * 0.5 + sparkle
                    + dot(glints, half3(0.3h, 0.5h, 0.2h)) * 1.2h);
                return half4(color, alpha);
            }
            ENDHLSL
        }
        UsePass "ElBosque/Agua/DepthOnly"
        UsePass "ElBosque/Agua/DepthNormals"

        // URP omite la cola transparente en el previo. El pase geométrico del lago conserva el fondo
        // y añade la superficie al mismo previo que reciben Bordes, la bruma y el desenfoque.
        Pass
        {
            Name "Lámina del lago"
            Tags { "LightMode"="ElBosqueLagoProfundidad" }
            ZWrite On Blend Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex LagoVert
            #pragma fragment LagoNormals
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            #include "Luz/ReflejoLago.hlsl"
            ENDHLSL
        }
        Pass
        {
            Name "Lámina del lago (profundidad R32)"
            Tags { "LightMode"="ElBosqueLagoProfundidadColor" }
            ZWrite Off Blend Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex LagoVert
            #pragma fragment LagoMrt
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            #include "Luz/ReflejoLago.hlsl"
            ENDHLSL
        }
    }
}
