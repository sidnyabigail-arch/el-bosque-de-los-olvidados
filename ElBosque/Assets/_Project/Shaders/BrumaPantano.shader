// Bruma de ribera. La densidad se integra en metros de mundo hasta la primera
// superficie opaca, tanto con la cámara ortográfica del gato como con la de la pintura.
Shader "ElBosque/Pantano/BrumaBaja"
{
    Properties
    {
        _FogColor ("Sombra húmeda", Color) = (.17,.25,.25,1)
        _MistLight ("Luz difusa del vapor", Color) = (.55,.64,.64,1)
        _Density ("Densidad por metro", Float) = .27
        _Drift ("Deriva de la bruma del agua (m/s)", Float) = .18
        _Crosswind ("Viento sobre las pasarelas (m/s)", Float) = .84
        [NoScaleOffset] _Vapor ("Densidad y turbulencia del aire", 3D) = "" {}
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-40" "RenderType"="Transparent" }
        Pass
        {
            Name "Vapor entre los pilotes"
            Tags { "LightMode"="UniversalForward" }
            Cull Front
            ZWrite Off
            ZTest Always
            Blend One OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            TEXTURE3D(_Vapor);
            SAMPLER(sampler_Vapor);
            CBUFFER_START(UnityPerMaterial)
                half4 _FogColor, _MistLight;
                float _Density, _Drift, _Crosswind;
            CBUFFER_END

            // La caja de las escenas ya guardadas termina en y=.5. Esta extensión
            // conserva su base y deja espacio a los jirones que suben sobre el tablero.
            static const float bottom = -.5;
            static const float ceiling = 1.18;
            struct Varyings { float4 positionCS : SV_POSITION; };
            Varyings Vert(float3 pos : POSITION)
            {
                pos.y = lerp(bottom, ceiling, pos.y + .5);
                Varyings o;
                o.positionCS = TransformObjectToHClip(pos);
                return o;
            }

            float Pool(float2 positionXZ, float2 center, float2 radii)
            {
                float2 d = (positionXZ - center) / radii;
                return 1 - smoothstep(.12, 1, dot(d, d));
            }

            half4 Frag(Varyings i) : SV_Target
            {
                float2 uv = GetNormalizedScreenSpaceUV(i.positionCS);
                float depth = SampleSceneDepth(uv);
                #if UNITY_REVERSED_Z
                    float nearDevice = 1;
                #else
                    depth = lerp(UNITY_NEAR_CLIP_VALUE, 1, depth);
                    float nearDevice = UNITY_NEAR_CLIP_VALUE;
                #endif
                float3 origin = ComputeWorldSpacePosition(uv, nearDevice, UNITY_MATRIX_I_VP);
                float3 end = ComputeWorldSpacePosition(uv, depth, UNITY_MATRIX_I_VP);
                float rayLength = max(.0001, distance(origin, end));
                float3 dir = (end - origin) / rayLength;
                float3 eye = TransformWorldToObject(origin);
                float3 ray = mul((float3x3)unity_WorldToObject, dir);
                float3 safeRay = lerp(-1., 1., step(0., ray)) * max(abs(ray), .000001);
                float3 a = (float3(-.5, bottom, -.5) - eye) / safeRay;
                float3 b = (float3(.5, ceiling, .5) - eye) / safeRay;
                float3 lo = min(a, b), hi = max(a, b);
                float start = max(0, max(lo.x, max(lo.y, lo.z)));
                float stop = min(rayLength, min(hi.x, min(hi.y, hi.z)));
                if (stop <= start) return 0;

                float2 footprint = (origin + dir * ((start + stop) * .5)).xz;
                float localHumidity = max(Pool(footprint, float2(-6,-14), float2(9,8)),
                                          Pool(footprint, float2(4,-6), float2(10,8)));
                localHumidity = max(localHumidity, Pool(footprint, float2(-3,-7), float2(8,9)));
                localHumidity = max(localHumidity, Pool(footprint, float2(-7,12), float2(13,10)));
                float humidity = lerp(.13, 1, localHumidity);
                float waterY = TransformObjectToWorld(float3(0, -.36735, 0)).y;
                float2 lowWind = float2(.94, .34) * (_Time.y * _Drift);
                float2 upperWind = float2(.59,-.81) * (_Time.y * _Crosswind);

                const int steps = 16;
                float stride = (stop - start) / steps;
                float transmission = 1;
                half3 light = 0;
                [loop] for (int k = 0; k < steps; k++)
                {
                    float t = start + (k + .5) * stride;
                    float3 p = origin + dir * t;
                    float h = p.y - waterY;
                    float2 boxXZ = eye.xz + ray.xz * t;
                    float margin = 1 - smoothstep(.42, .498, max(abs(boxXZ.x), abs(boxXZ.y)));
                    // Aire pesado entre las raíces. La cizalladura aumenta con la
                    // altura; las volutas altas alcanzan y adelantan a las bajas.
                    // Desplazar dos campos independientes evita que una diferencia de
                    // velocidad entre estratos estire indefinidamente un mismo campo.
                    float3 basalUVW = float3((p.x - lowWind.x) * .055, h * .13,
                                             (p.z - lowWind.y) * .075);
                    float3 lower = SAMPLE_TEXTURE3D_LOD(_Vapor, sampler_Vapor, basalUVW, 0).rgb;
                    float3 upperUVW = float3((p.x - upperWind.x) * .078, h * .175,
                                             (p.z - upperWind.y) * .10);
                    float3 billow = SAMPLE_TEXTURE3D_LOD(_Vapor, sampler_Vapor,
                        upperUVW + .136 * (lower.gbr - .5), 0).rgb;
                    float3 eddyUVW = float3((p.x - upperWind.x * .76) * .164,
                                            h * .34 - _Time.y * .031,
                                            (p.z - upperWind.y * .76) * .145);
                    float curl = SAMPLE_TEXTURE3D_LOD(_Vapor, sampler_Vapor,
                        eddyUVW + .12 * (billow.gbr - .5), 0).r;
                    float floorFog = (1 - smoothstep(.12, .87, h)) * (.27 + 1.1 * lower.r);
                    float lift = smoothstep(.35,.69,billow.g);
                    float crown = .34 + humidity * (1.66 * lift + .44 * (curl - .5));
                    float body = smoothstep(.47, .72, billow.r + .45 * (curl - .5));
                    float bank = body * (1 - smoothstep(crown * .52, crown + .18, h));
                    float wisp = smoothstep(.59, .80, curl + .35 * (billow.b - .5))
                               * (1 - smoothstep(.10, .57, abs(h - (.60 + 1.10 * lift))));
                    float lightDensity = humidity * (3.25 * bank + 1.65 * wisp);
                    float thickness = floorFog + lightDensity;
                    float opacity = 1 - exp(-_Density * margin * thickness * stride);
                    float facingLight = saturate(.49 + .22 * h + .27 * (curl - .5));
                    half3 bankLight = _MistLight.rgb * lerp(.57, 1.00, facingLight);
                    half3 tint = lerp(_FogColor.rgb * .58, bankLight, lightDensity / max(.001, thickness));
                    light += transmission * opacity * tint;
                    transmission *= 1 - opacity;
                }
                return half4(light, 1 - transmission);
            }
            ENDHLSL
        }
    }
}
