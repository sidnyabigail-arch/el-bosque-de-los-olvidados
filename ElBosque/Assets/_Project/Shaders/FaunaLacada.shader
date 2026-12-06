Shader "ElBosque/Fauna lacada"
{
    Properties { _BaseMap ("Librea pintada", 2D) = "white" {} }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "Librea"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            struct A {float4 position:POSITION; float3 normal:NORMAL; float2 uv:TEXCOORD0;};
            struct V {float4 clip:SV_POSITION; float3 normal:TEXCOORD0; float3 world:TEXCOORD1; float2 uv:TEXCOORD2;};
            V Vert(A v) {
                V o; o.world=TransformObjectToWorld(v.position.xyz); o.clip=TransformWorldToHClip(o.world);
                o.normal=TransformObjectToWorldNormal(v.normal);o.uv=v.uv;return o;
            }
            half4 Frag(V f):SV_Target {
                half3 n=normalize(f.normal); Light sol=GetMainLight(TransformWorldToShadowCoord(f.world));
                half luz=smoothstep(-.33,.74,dot(n,sol.direction))*lerp(.42,1.,sol.shadowAttenuation);
                half3 tono=lerp(half3(.56,.63,.73),half3(1.05,1.02,.94),luz);
                half3 color=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,f.uv).rgb;
                return half4(color*tono*(.74+.26*clamp(sol.color,.35,1.4)),1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
}
