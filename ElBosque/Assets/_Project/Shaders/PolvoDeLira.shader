// Aire iluminado por la ventana del archivo. La misma máscara de radios modula el foco que llega a las tablas.
Shader "ElBosque/Biblioteca/Polvo del óculo"
{
    Properties
    {
        [NoScaleOffset] _Rose ("Cristal y radios", 2D) = "white" {}
        _BoundsCenter ("Centro del vidrio", Vector) = (0,0,0,0)
        _BoundsSize ("Medidas del vidrio", Vector) = (1,1,1,0)
    }
    SubShader
    {
        Tags {"RenderPipeline"="UniversalPipeline" "Queue"="Transparent-20" "RenderType"="Transparent"}
        Pass
        {
            Tags {"LightMode"="UniversalForward"}
            Cull Front
            ZWrite Off
            ZTest Always
            Blend One One
            ColorMask RGB
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            TEXTURE2D(_Rose);
            SAMPLER(sampler_Rose);
            CBUFFER_START(UnityPerMaterial)
                float4 _BoundsCenter;
                float4 _BoundsSize;
            CBUFFER_END
            float4 Vert(float3 pos : POSITION) : SV_POSITION { return TransformObjectToHClip(pos); }

            half4 Frag(float4 pixel : SV_POSITION) : SV_Target
            {
                float2 uv = GetNormalizedScreenSpaceUV(pixel);
                float depth = SampleSceneDepth(uv);
                #if UNITY_REVERSED_Z
                    float nearZ = 1.0;
                #else
                    float nearZ = UNITY_NEAR_CLIP_VALUE;
                    depth = lerp(nearZ,1.0,depth);
                #endif
                float3 origin = ComputeWorldSpacePosition(uv,nearZ,UNITY_MATRIX_I_VP);
                float3 stop = ComputeWorldSpacePosition(uv,depth,UNITY_MATRIX_I_VP);
                float lengthWS = max(length(stop - origin),.0001);
                float3 ray = mul((float3x3)unity_WorldToObject,(stop - origin)/lengthWS) / _BoundsSize.xyz;
                float3 eye = (TransformWorldToObject(origin) - _BoundsCenter.xyz) / _BoundsSize.xyz;
                // Limitar el tramo tanto a la envolvente como a la primera superficie visible.
                float3 safeDir = lerp(-1.,1.,step(0.,ray)) * max(abs(ray),.000001);
                float3 a = (-.5 - eye) / safeDir;
                float3 b = (.5 - eye) / safeDir;
                float3 lo = min(a,b), hi = max(a,b);
                float first = max(0,max(lo.x,max(lo.y,lo.z)));
                float last = min(lengthWS,min(hi.x,min(hi.y,hi.z)));
                if (last <= first) return 0;
                const int taps = 8;
                float stride = (last-first)/taps;
                half sum = 0;
                [unroll] for (int n=0;n<taps;n++)
                {
                    float3 p = eye + (first + (n+.5)*stride)*ray;
                    float along = saturate(p.z + .5);
                    float2 aperture = p.xy / lerp(.77,1.0,along);
                    half glass = SAMPLE_TEXTURE2D_LOD(_Rose,sampler_Rose,aperture + .5,2).r;
                    half edge = 1 - smoothstep(.28,.49,length(aperture));
                    sum += glass * edge * lerp(.22,.047,along);
                }
                return half4(sum * stride * half3(1,.59,.22),0);
            }
            ENDHLSL
        }
    }
}
