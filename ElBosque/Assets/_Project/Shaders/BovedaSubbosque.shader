Shader "ElBosque/Subbosque/Boveda de la gruta"
{
    Properties
    {
        _BaseMap ("Pintura", 2D) = "white" {}
        _BaseColor ("Pigmento", Color) = (1,1,1,1)
        _MapScale ("Repeticiones por metro", Float) = .3
        _ShadeColor ("Color de sombra", Color) = (.55,.5,.68,1)
        [HideInInspector] _Cull ("Caras", Float) = 2
        [HideInInspector] _PatchStrength ("Manchas", Float) = 0
        [HideInInspector] _EmissionColor ("Emisión", Color) = (0,0,0,0)
        [NoScaleOffset] _VaultProfile ("Distancia desde el centro hasta la bóveda (RG16)", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull Back
        ZWrite On

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half4 _ShadeColor;
            float _MapScale;
        CBUFFER_END
        TEXTURE2D(_BaseMap);
        TEXTURE2D(_VaultProfile);
        SAMPLER(sampler_VaultProfile);

        struct Attributes
        {
            float3 positionOS : POSITION;
            float3 normalOS : NORMAL;
            UNITY_VERTEX_INPUT_INSTANCE_ID
        };
        struct Varyings
        {
            float4 positionCS : SV_POSITION;
            float3 positionWS : TEXCOORD0;
            float3 normalWS : TEXCOORD1;
            float cutDistance : TEXCOORD2;
            half fog : TEXCOORD3;
            UNITY_VERTEX_OUTPUT_STEREO
        };

        // El perfil se mide desde el mismo centro, en metros. Se consulta a nivel
        // cero en el vértice: la cámara es común a los triángulos de cada ojo.
        float VaultCutDistance(float3 positionWS)
        {
            const float3 center = float3(-1,4,0);
            float3 toEye = GetCameraPositionWS() - center;
            float eyeDistance = length(toEye);
            float3 direction = toEye / max(eyeDistance, .001);
            float longitude = (abs(direction.x) + abs(direction.z) > .00001)
                ? atan2(direction.z, direction.x) : 0;
            float2 uv = float2(.5 + longitude / TWO_PI,
                               .5 + asin(clamp(direction.y,-1,1)) / PI);
            float2 radiusRG = SAMPLE_TEXTURE2D_LOD(_VaultProfile, sampler_VaultProfile, uv, 0).rg;
            float wallDistance = dot(radiusRG, float2(65280.0,255.0)) * (64.0/65535.0);
            // El pequeño margen evita conmutar el recorte sobre la propia roca.
            return eyeDistance > wallDistance + .06
                ? -dot(positionWS - center, direction) : 1.0;
        }

        Varyings VaultVertex(Attributes input)
        {
            Varyings output;
            UNITY_SETUP_INSTANCE_ID(input);
            UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
            output.positionWS = TransformObjectToWorld(input.positionOS);
            output.positionCS = TransformWorldToHClip(output.positionWS);
            output.normalWS = TransformObjectToWorldNormal(input.normalOS);
            output.cutDistance = VaultCutDistance(output.positionWS);
            output.fog = ComputeFogFactor(output.positionCS.z);
            return output;
        }
        ENDHLSL

        Pass
        {
            Name "Boveda"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex VaultVertex
            #pragma fragment VaultColor
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            half4 VaultColor(Varyings input) : SV_Target
            {
                clip(input.cutDistance);
                float3 n = normalize(input.normalWS);
                float3 p = input.positionWS * _MapScale;
                float3 weights = pow(abs(n),4.0);
                weights /= max(dot(weights,float3(1,1,1)),.0001);
                half3 paint = SAMPLE_TEXTURE2D(_BaseMap,sampler_TrilinearRepeat,p.zy).rgb * weights.x
                            + SAMPLE_TEXTURE2D(_BaseMap,sampler_TrilinearRepeat,p.xz).rgb * weights.y
                            + SAMPLE_TEXTURE2D(_BaseMap,sampler_TrilinearRepeat,p.xy).rgb * weights.z;
                Light sun = GetMainLight(TransformWorldToShadowCoord(input.positionWS));
                half lit = smoothstep(-.415h,.515h,dot(n,sun.direction)) * sun.shadowAttenuation;
                half3 light = lerp(_ShadeColor.rgb,half3(1,1,1),lit) * sun.color
                            + .45h * SampleSH(normalize(.5*n + float3(0,.6,0)));
                #if defined(_ADDITIONAL_LIGHTS)
                    InputData inputData = (InputData)0;
                    inputData.positionWS = input.positionWS;
                    inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                    uint count = GetAdditionalLightsCount();
                    LIGHT_LOOP_BEGIN(count)
                        Light lamp = GetAdditionalLight(lightIndex,input.positionWS,half4(1,1,1,1));
                        half facing = .3h + .7h * smoothstep(-.2h,.6h,dot(n,lamp.direction));
                        light += lamp.color * saturate(lamp.distanceAttenuation) * lamp.shadowAttenuation * facing * .8h;
                    LIGHT_LOOP_END
                #endif
                return half4(MixFog(paint * _BaseColor.rgb * light,input.fog),1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex VaultVertex
            #pragma fragment VaultDepth
            float VaultDepth(Varyings input) : SV_Target
            {
                clip(input.cutDistance);
                return input.positionCS.z;
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex VaultVertex
            #pragma fragment VaultNormals
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            half4 VaultNormals(Varyings input) : SV_Target
            {
                clip(input.cutDistance);
                float3 n = NormalizeNormalPerPixel(input.normalWS);
                #if defined(_GBUFFER_NORMALS_OCT)
                    return half4(PackFloat2To888(saturate(PackNormalOctQuadEncode(n)*.5+.5)),0);
                #else
                    return half4(n,0);
                #endif
            }
            ENDHLSL
        }
    }
}
