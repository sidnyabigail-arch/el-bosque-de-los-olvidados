// Agua en movimiento: el río turquesa de los conceptos (Art/Regions/conceptos-v1/01-valdara.png). Fondo
// hondo en el centro y más claro hacia las orillas, trazos y ondas que bajan con la corriente, chispas
// de sol, espuma blanca en las orillas y rápidos blancos donde el agua cae. Luz suave como Dibujo.shader
// (sombras de puentes y árboles) y un poco de reflejo del cielo en ángulos rasantes (vista TER).
// La corriente sale de la malla (SandboxBuilder.BuildWater): UV0 = (u de orilla a orilla, metros aguas
// abajo, 1 = cinta), UV1.x = metros de corriente y UV2 = (ancho, ancho visible, pendiente). Las cajas de Unity
// (canal del molino, caída sobre la rueda) no traen nada de eso: corren a lo largo de su Z local (o de X
// si es más del doble de larga) y la pendiente sale de su giro.
Shader "ElBosque/Agua"
{
    Properties
    {
        _BaseColor ("Turquesa de las orillas", Color) = (0.24, 0.55, 0.62, 1)
        _DeepColor ("Azul hondo del centro", Color) = (0.1, 0.32, 0.44, 1)
        _DarkColor ("Valle de las ondas", Color) = (0.07, 0.24, 0.34, 1)
        _CrestColor ("Cresta de las ondas", Color) = (0.52, 0.8, 0.88, 1)
        _FoamColor ("Espuma", Color) = (0.92, 0.96, 0.97, 1)
        _SkyColor ("Reflejo del cielo", Color) = (0.72, 0.82, 0.9, 1)
        _FlowSpeed ("Corriente (m/s)", Float) = 0.7
        _CascadeSpeed ("Aceleración en las caídas (cajas)", Range(1, 6)) = 3.5
        _StreakAmount ("Trazos claros", Range(0, 1)) = 0.5
        _BankFoam ("Espuma de la orilla (m)", Range(0, 0.5)) = 0.18
        _Sparkle ("Chispas de sol", Range(0, 1)) = 0.6
        _ShadeColor ("Tono de la sombra", Color) = (0.6, 0.5, 0.62, 1)
        _LightAmount ("Luz de la escena (0 = sin luz)", Range(0, 1)) = 0.7
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half4 _DeepColor;
            half4 _DarkColor;
            half4 _CrestColor;
            half4 _FoamColor;
            half4 _SkyColor;
            float _FlowSpeed;
            float _CascadeSpeed;
            half _StreakAmount;
            float _BankFoam;
            half _Sparkle;
            half4 _ShadeColor;
            half _LightAmount;
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "Agua"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            // Enteros en el hash: estable lejos del origen y con el tiempo creciendo.
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Luz/ReflejoComun.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float4 uv : TEXCOORD0;
                float2 flowMeters : TEXCOORD1;
                float4 channel : TEXCOORD2;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                half fog : TEXCOORD2;
                // Metros de corriente, metros desde el eje (positivo a la derecha mirando aguas abajo),
                // medio ancho visible y pendiente (0–1).
                float4 flow : TEXCOORD3;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.fog = ComputeFogFactor(output.positionCS.z);
                // Las cajas de Unity traen UV de dos componentes: la GPU completa z con 0.
                if (input.uv.z > 0.5)
                {
                    output.flow = float4(input.flowMeters.x, (input.uv.x - 0.5) * input.channel.x, input.channel.y * 0.5, input.channel.z);
                }
                else
                {
                    float4x4 m = GetObjectToWorldMatrix();
                    float3 axisX = m._m00_m10_m20, axisZ = m._m02_m12_m22;
                    float sizeX = max(length(axisX), 1e-5), sizeZ = max(length(axisZ), 1e-5);
                    bool alongX = sizeX > 2.0 * sizeZ;
                    float3 flowAxis = alongX ? axisX / sizeX : axisZ / sizeZ;
                    // Lado derecho mirando aguas abajo: −Z si corre por X, +X si corre por Z.
                    float along = alongX ? input.positionOS.x * sizeX : input.positionOS.z * sizeZ;
                    float across = alongX ? -input.positionOS.z * sizeZ : input.positionOS.x * sizeX;
                    float halfWidth = 0.5 * (alongX ? sizeZ : sizeX);
                    // Lo que baja el eje de la corriente: las láminas de la caída sobre la rueda corren más.
                    float steep = saturate(-flowAxis.y * 1.4);
                    output.flow = float4(along / (1.0 + (_CascadeSpeed - 1.0) * steep), across, halfWidth, steep);
                }
                return output;
            }

            uint HashUint(uint3 q)
            {
                uint h = q.x * 0x8da6b343u + q.y * 0xd8163841u + q.z * 0xcb1ab31fu;
                h ^= h >> 16;
                h *= 0x7feb352du;
                h ^= h >> 15;
                h *= 0x846ca68bu;
                h ^= h >> 16;
                return h;
            }

            float Hash(float2 cell, float seed)
            {
                return (HashUint(asuint(int3(floor(float3(cell, seed))))) >> 8) / 16777216.0;
            }

            float ValueNoise(float2 p, float seed)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(Hash(i, seed), Hash(i + float2(1, 0), seed), f.x), lerp(Hash(i + float2(0, 1), seed), Hash(i + float2(1, 1), seed), f.x), f.y);
            }

            // Color del agua en un punto de la corriente: w (metros de corriente), c (metros desde el eje,
            // positivo a la derecha), medio ancho visible y pendiente. Todo avanza aguas abajo con el tiempo;
            // donde la corriente acelera, w avanza más despacio y los trazos se estiran y corren más.
            half3 WaterColor(float w, float c, float halfWidth, float steep, out float sparkle)
            {
                float t = _Time.y;
                float fast = w - t * _FlowSpeed;
                float slow = w - t * _FlowSpeed * 0.6;
                float toBank = halfWidth - abs(c);
                float edge = saturate(abs(c) / halfWidth);

                // Fondo: hondo en el centro, turquesa hacia la orilla, con manchas grandes que bajan despacio.
                float broad = ValueNoise(float2(slow * 0.45, c * 1.1), 1.0);
                half3 color = lerp(_DeepColor.rgb, _BaseColor.rgb, saturate(edge * edge * 1.1 + (broad - 0.5) * 0.6));
                color = lerp(color, _CrestColor.rgb, steep * 0.35);

                // Ondas: ruido estirado a lo largo de la corriente; crestas claras y valles más oscuros.
                float ripple = ValueNoise(float2(fast * 1.6, c * 9.0), 2.0) * 0.65 + ValueNoise(float2(fast * 3.1, c * 17.0), 3.0) * 0.35;
                float crestFrom = lerp(0.8, 0.5, saturate(_StreakAmount + steep * 0.5));
                float crest = smoothstep(crestFrom, crestFrom + 0.14, ripple);
                float trough = 1.0 - smoothstep(0.22, 0.38, ripple);
                color = lerp(color, _DarkColor.rgb, trough * 0.35 * (1.0 - steep));
                color = lerp(color, lerp(_CrestColor.rgb, _FoamColor.rgb, steep), crest * 0.8);

                // Rápidos: espuma blanca en vetas a lo largo de la caída.
                if (steep > 0.01)
                {
                    float churn = ValueNoise(float2(fast * 2.5, c * 6.0), 4.0) * 0.6 + ValueNoise(float2(fast * 5.0, c * 12.0), 5.0) * 0.4;
                    float white = smoothstep(0.75 - 0.55 * steep, 0.92 - 0.5 * steep, churn) * smoothstep(0.05, 0.4, steep);
                    color = lerp(color, _FoamColor.rgb, white);
                }

                // Orilla: una franja de espuma de ancho cambiante que deriva despacio y se deshace en copos.
                float foamWidth = _BankFoam * saturate(halfWidth / 0.6) * (0.6 + 0.8 * ValueNoise(float2(slow * 1.5, c > 0.0 ? 5.0 : 9.0), 6.0));
                float core = 1.0 - smoothstep(foamWidth * 0.25, foamWidth * 0.6, toBank);
                float flecks = (1.0 - smoothstep(foamWidth * 0.6, foamWidth * 1.7, toBank)) * smoothstep(0.55, 0.7, ValueNoise(float2(fast * 5.0, c * 16.0), 7.0));
                color = lerp(color, _FoamColor.rgb, saturate(max(core, flecks)) * 0.9);

                // Chispas: puntos pequeños sobre las crestas que se encienden y apagan.
                sparkle = smoothstep(0.86, 0.93, ValueNoise(float2(fast * 7.0, c * 22.0), 8.0))
                    * smoothstep(0.5, 0.8, ValueNoise(float2(w * 3.0 + t * 1.7, c * 8.0), 9.0)) * _Sparkle;
                return color;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float sparkle;
                half3 albedo = WaterColor(input.flow.x, input.flow.y, max(input.flow.z, 0.05), saturate(input.flow.w), sparkle);

                float3 normal = normalize(input.normalWS);
                Light mainLight = GetMainLight(TransformWorldToShadowCoord(input.positionWS));
                half shadow = mainLight.shadowAttenuation * ElBosqueSombraDeNubes(input.positionWS);
                half lit = smoothstep(-0.4h, 0.5h, dot(normal, mainLight.direction)) * shadow;
                half3 ambient = SampleSH(half3(0, 1, 0));
                half3 light = lerp(ElBosqueTonoDeSombra(_ShadeColor.rgb), half3(1, 1, 1), lit) * mainLight.color + ambient * 0.45h;

                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                #if defined(_ADDITIONAL_LIGHTS)
                uint lightCount = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(lightCount)
                    Light extra = GetAdditionalLight(lightIndex, input.positionWS, half4(1, 1, 1, 1));
                    light += extra.color * saturate(extra.distanceAttenuation) * extra.shadowAttenuation * 0.8h;
                LIGHT_LOOP_END
                #endif

                // El agua guarda su color aunque la luz de la tarde sea cálida.
                light = lerp(half3(1, 1, 1), light, _LightAmount);
                half3 color = albedo * light;
                // Reflejo del cielo en ángulos rasantes y chispas de sol (no en la sombra).
                half fresnel = pow(1.0h - saturate(dot(normal, GetWorldSpaceNormalizeViewDir(input.positionWS))), 4.0h);
                color = lerp(color, _SkyColor.rgb, fresnel * 0.5h);
                color += sparkle * shadow * mainLight.color * 0.6h;
                color = ReflejoBrillo(color, input.positionWS, normal, mainLight, 1 - saturate(input.flow.w));
                color = MixFog(color, input.fog);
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
