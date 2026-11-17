// Sombreado del juego: aspecto pintado de los conceptos (Art/Regions/conceptos-v1). Luz suave en rampa
// entre la sombra malva cálida y el sol, sombras proyectadas suaves y texturas pintadas con filtrado y
// mipmaps; los bordes oscuros los dibuja un pase de pantalla (Bordes.shader). La textura se proyecta
// desde el eje dominante de la superficie, así primitivas y modelos no necesitan UV. Hojas, hierbas y
// flores se mecen con el viento (Editor/Viento.cs) igual en todos los pases, para que sombras y bordes
// las sigan. _BaseColor y _EmissionColor siguen los nombres de URP Lit: HitFlash cambia _BaseColor y el
// ocultado de paredes solo usa el pase de sombras.
Shader "ElBosque/Dibujo"
{
    Properties
    {
        _BaseColor ("Color", Color) = (1, 1, 1, 1)
        _BaseMap ("Textura", 2D) = "white" {}
        _MapScale ("Repeticiones por metro", Float) = 1
        [Toggle] _MapObjectSpace ("Textura pegada al objeto (piezas que se mueven)", Float) = 0
        [Toggle] _TileShuffle ("Romper la repetición (suelos sin juntas)", Float) = 0
        _ShadeColor ("Tono de la sombra", Color) = (0.55, 0.5, 0.68, 1)
        _ShadeThreshold ("Centro del paso a la sombra", Range(-1, 1)) = 0.05
        _LightWrap ("Rampa entre sombra y luz", Range(0, 1)) = 0.45
        _ShadeSoftness ("Suavidad extra de la rampa", Range(0, 0.5)) = 0.015
        _HighlightBoost ("Luz en las caras de frente al sol", Range(0, 0.5)) = 0
        _PatchStrength ("Manchas grandes (hierba)", Range(0, 1)) = 0
        _PatchDark ("Tinte de la mancha oscura", Color) = (0.8, 0.9, 0.82, 1)
        _PatchLight ("Tinte de la mancha clara", Color) = (1.12, 1.07, 0.8, 1)
        [HDR] _EmissionColor ("Emisión", Color) = (0, 0, 0, 0)
        _WindStrength ("Viento: balanceo (m del mundo)", Float) = 0
        _WindStart ("Viento: altura donde empieza (objeto)", Float) = 0
        _WindHeight ("Viento: altura del balanceo pleno (objeto)", Float) = 1
        _WindCeiling ("Viento: altura donde deja de mover (objeto)", Float) = 1000
        _WindRadius ("Viento: radio desde el pie (objeto)", Float) = 1000
        _ReactiveStrength ("Vegetación: reacción al paso", Range(0, 1.2)) = 0
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            float _MapScale;
            float _MapObjectSpace;
            float _TileShuffle;
            half4 _ShadeColor;
            half _ShadeThreshold;
            half _LightWrap;
            half _ShadeSoftness;
            half _HighlightBoost;
            half _PatchStrength;
            half4 _PatchDark;
            half4 _PatchLight;
            half4 _EmissionColor;
            float _WindStrength;
            float _WindStart;
            float _WindHeight;
            float _WindCeiling;
            float _WindRadius;
            half _ReactiveStrength;
        CBUFFER_END

        // Estado de interacción publicado una vez por frame por VegetationInteraction. Es global para que
        // miles de flores compartan el mismo cálculo y no necesiten colliders ni MonoBehaviours propios.
        float4 _VegetationPlayer;
        float4 _VegetationMotion;
        float4 _VegetationParams;
        float4 _VegetationTrail0;
        float4 _VegetationTrail1;
        float4 _VegetationTrail2;
        float4 _VegetationTrail3;

        // El viento sopla del suroeste al noreste.
        static const float2 WindDirection = float2(0.8, 0.6);

        // Viento: cuánto se aparta un vértice, en metros del mundo (no crece con la escala del objeto). La
        // altura y el radio se miden en el espacio del objeto, así el reparto sigue igual en árboles grandes
        // y pequeños; por encima del techo o fuera del radio no se mueve nada (jardineras de las fachadas,
        // libros y emblemas que comparten material con las flores). Una ráfaga larga cruza el mundo a favor
        // del viento y mueve cada objeto entero; encima, un vaivén propio y un temblor de hojas por vértice.
        float3 WindOffset(float3 positionOS, float3 positionWS)
        {
            if (_WindStrength <= 0.0) return 0;
            float rise = saturate((positionOS.y - _WindStart) / max(_WindHeight - _WindStart, 0.001));
            float weight = rise * rise * (3.0 - 2.0 * rise);
            weight *= 1.0 - smoothstep(_WindCeiling - 0.15, _WindCeiling, positionOS.y);
            weight *= 1.0 - smoothstep(_WindRadius - 0.15, _WindRadius, length(positionOS.xz));

            float t = _Time.y;
            float4x4 m = GetObjectToWorldMatrix();
            float2 origin = float2(m._m03, m._m23);
            float along = dot(origin, WindDirection);
            // Ráfaga de unos 19 m que avanza a 4,5 m/s, dentro de una marejada lenta de 70 m.
            float gust = 0.5 + 0.5 * sin(along * 0.33 - t * 1.5);
            float swell = 0.5 + 0.5 * sin(along * 0.09 - t * 0.45 + 1.7);
            float sway = (0.2 + 0.8 * gust) * (0.5 + 0.5 * swell);
            float bob = sin(t * 2.4 + dot(origin, float2(1.3, 0.7)));
            float3 flutter = sin(dot(positionWS, float3(2.7, 1.9, 3.1)) + t * float3(5.3, 4.1, 6.2) + float3(0.0, 1.9, 3.7));

            float3 offset = float3(WindDirection.x, 0.0, WindDirection.y) * (sway + 0.12 * bob);
            offset += flutter * float3(0.2, 0.08, 0.2) * (0.4 + 0.6 * gust);
            return offset * (_WindStrength * weight);
        }

        float2 ReactivePush(float3 positionWS, float4 sample, float2 motion)
        {
            if (sample.w <= 0.001) return 0;
            float2 delta = positionWS.xz - sample.xz;
            float distance = length(delta);
            float influence = (1.0 - smoothstep(0.12, max(_VegetationParams.x, 0.13), distance)) * sample.w;
            if (influence <= 0.001) return 0;

            float2 direction = distance > 0.001 ? delta / distance : -normalize(motion + float2(0.001, 0.001));
            float motionLength = length(motion);
            if (motionLength > 0.05) direction = normalize(direction + motion / motionLength * 0.18);
            return direction * influence;
        }

        float3 ReactiveOffset(float3 positionOS, float3 positionWS)
        {
            // Materiales guardados antes de introducir la propiedad no tienen _ReactiveStrength serializado.
            // Sus parámetros de viento distinguen a matas, flores y juncos: tienen un techo bajo y viento
            // activo. Eso mantiene la reacción al actualizar una escena antigua sin tocar todos sus .mat.
            half reactiveStrength = _ReactiveStrength;
            if (reactiveStrength <= 0.001 && _WindStrength > 0.01 && _WindCeiling <= 1.25) reactiveStrength = 1.0;
            if (reactiveStrength <= 0.0 || _VegetationPlayer.w <= 0.001) return 0;
            float rise = saturate((positionOS.y - _WindStart) / max(_VegetationParams.z - _WindStart, 0.001));
            rise = rise * rise * (3.0 - 2.0 * rise);
            if (rise <= 0.001) return 0;

            float2 motion = _VegetationMotion.xz;
            float2 push = ReactivePush(positionWS, _VegetationPlayer, motion);
            push += ReactivePush(positionWS, _VegetationTrail0, motion);
            push += ReactivePush(positionWS, _VegetationTrail1, motion);
            push += ReactivePush(positionWS, _VegetationTrail2, motion);
            push += ReactivePush(positionWS, _VegetationTrail3, motion);
            return float3(push.x, 0.0, push.y) * (_VegetationParams.y * reactiveStrength * rise);
        }

        // Posición en el mundo ya mecida por el viento y por el paso del gato.
        float3 WindyWorld(float3 positionOS)
        {
            float3 positionWS = TransformObjectToWorld(positionOS);
            return positionWS + WindOffset(positionOS, positionWS) + ReactiveOffset(positionOS, positionWS);
        }
        ENDHLSL

        Pass
        {
            Name "Dibujo"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                // Con viento: la luz y las sombras usan la posición mecida; la textura, la de reposo.
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                half fog : TEXCOORD2;
                // Posición del objeto en metros (escala aplicada) y su normal, para texturas que se mueven con él.
                float3 positionMS : TEXCOORD3;
                float3 normalOS : TEXCOORD4;
                float3 restWS : TEXCOORD5;
            };

            TEXTURE2D(_BaseMap);

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.restWS = TransformObjectToWorld(input.positionOS.xyz);
                output.positionWS = output.restWS + WindOffset(input.positionOS.xyz, output.restWS) + ReactiveOffset(input.positionOS.xyz, output.restWS);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.fog = ComputeFogFactor(output.positionCS.z);
                float4x4 m = GetObjectToWorldMatrix();
                float3 scale = float3(length(m._m00_m10_m20), length(m._m01_m11_m21), length(m._m02_m12_m22));
                output.positionMS = input.positionOS.xyz * scale;
                output.normalOS = input.normalOS;
                return output;
            }

            float Hash21(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }

            float ValueNoise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(Hash21(i), Hash21(i + float2(1, 0)), f.x), lerp(Hash21(i + float2(0, 1)), Hash21(i + float2(1, 1)), f.x), f.y);
            }

            // Textura pintada, filtrada y con mipmaps. El mip sale de la posición (continua), no de la UV, que
            // salta al cambiar de eje y entre desplazamientos: así no aparecen líneas en esos cortes.
            half3 SampleMap(float2 uv, float2 dx, float2 dy)
            {
                return SAMPLE_TEXTURE2D_GRAD(_BaseMap, sampler_TrilinearRepeat, uv, dx, dy).rgb;
            }

            half3 Albedo(Varyings input)
            {
                // Proyección desde el eje dominante (sin mezcla de ejes: la textura no se emborrona).
                float3 p = lerp(input.restWS, input.positionMS, _MapObjectSpace) * _MapScale;
                float3 dpdx = ddx(p), dpdy = ddy(p);
                float3 n = abs(lerp(input.normalWS, input.normalOS, _MapObjectSpace));
                bool top = n.y >= n.x && n.y >= n.z;
                bool side = !top && n.x >= n.z;
                float2 uv = top ? p.xz : (side ? p.zy : p.xy);
                float2 dx = top ? dpdx.xz : (side ? dpdx.zy : dpdx.xy);
                float2 dy = top ? dpdy.xz : (side ? dpdy.zy : dpdy.xy);

                half3 albedo;
                if (_TileShuffle > 0.5)
                {
                    // Suelos sin juntas (hierba, tierra): un ruido suave elige entre ocho desplazamientos de la
                    // textura y funde dos vecinos, sin costuras (técnica 3 de Íñigo Quílez). Deja de verse la
                    // repetición de cada baldosa.
                    float k = ValueNoise(uv * 0.35) * 8.0;
                    float i = floor(k);
                    half3 a = SampleMap(uv + sin(float2(3.0, 7.0) * i), dx, dy);
                    half3 b = SampleMap(uv + sin(float2(3.0, 7.0) * (i + 1.0)), dx, dy);
                    half3 d = a - b;
                    albedo = lerp(a, b, smoothstep(0.2, 0.8, frac(k) - 0.1 * (d.r + d.g + d.b)));
                }
                else
                {
                    albedo = SampleMap(uv, dx, dy);
                }
                albedo *= _BaseColor.rgb;

                // Hierba: manchas grandes y suaves (más oscuras y verdes o más claras y doradas) y ráfagas de
                // viento que cruzan el prado como franjas doradas, del suroeste al noreste.
                if (_PatchStrength > 0.0)
                {
                    float2 w = input.restWS.xz;
                    float patch = ValueNoise(w * 0.16) * 0.65 + ValueNoise(w * 0.5 + 17.3) * 0.35;
                    patch = smoothstep(0.28, 0.74, patch);
                    albedo *= lerp(half3(1, 1, 1), lerp(_PatchDark.rgb, _PatchLight.rgb, patch), _PatchStrength);

                    float wave = sin(dot(w, WindDirection) * 0.42 - _Time.y * 1.1 + ValueNoise(w * 0.21 + 5.1) * 4.0) * 0.75
                        + sin(dot(w, float2(-0.6, 0.8)) * 0.23 + _Time.y * 0.37) * 0.25;
                    float gust = smoothstep(0.45, 0.95, wave) * (0.55 + 0.45 * ValueNoise(w * 1.3 + 9.7));
                    albedo *= lerp(half3(1, 1, 1), _PatchLight.rgb, gust * 0.45 * _PatchStrength);
                }
                return albedo;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float3 normal = normalize(input.normalWS);
                Light mainLight = GetMainLight(TransformWorldToShadowCoord(input.positionWS));
                half facing = dot(normal, mainLight.direction);
                // Rampa suave entre sombra y luz (no un escalón) y sombra proyectada con su borde suave.
                half wrap = max(_LightWrap + _ShadeSoftness, 0.001h);
                half shadow = mainLight.shadowAttenuation;
                half lit = smoothstep(_ShadeThreshold - wrap, _ShadeThreshold + wrap, facing) * shadow;

                // Cielo y rebote del suelo según la normal, a medias con el relleno plano de arriba; el sol pasa
                // de la sombra malva al blanco, algo más claro en las caras que lo miran de lleno.
                half3 ambient = SampleSH(normalize(normal * 0.5 + float3(0.0, 0.6, 0.0)));
                half glow = 1.0h + _HighlightBoost * smoothstep(0.45h, 0.95h, facing) * shadow;
                half3 light = lerp(_ShadeColor.rgb, half3(glow, glow, glow), lit) * mainLight.color + ambient * 0.45h;

                // Faroles: caída suave con la distancia y paso suave entre cara iluminada y sombra.
                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                #if defined(_ADDITIONAL_LIGHTS)
                uint lightCount = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(lightCount)
                    Light extra = GetAdditionalLight(lightIndex, input.positionWS, half4(1, 1, 1, 1));
                    half towards = smoothstep(-0.2h, 0.6h, dot(normal, extra.direction)) * 0.7h + 0.3h;
                    light += extra.color * saturate(extra.distanceAttenuation) * extra.shadowAttenuation * towards * 0.8h;
                LIGHT_LOOP_END
                #endif

                half3 color = Albedo(input) * light + _EmissionColor.rgb;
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
                float3 positionWS = WindyWorld(input.positionOS.xyz);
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

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            float4 Vert(float4 positionOS : POSITION) : SV_POSITION { return TransformWorldToHClip(WindyWorld(positionOS.xyz)); }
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
                output.positionCS = TransformWorldToHClip(WindyWorld(input.positionOS.xyz));
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target { return half4(NormalizeNormalPerPixel(input.normalWS), 0); }
            ENDHLSL
        }
    }
}
