Shader "ElBosque/Despedida del Conservador"
{
    Properties { [MainTexture] _MainTex("Piel", 2D) = "white" {} _CutHeight("Altura visible", Float) = -10000 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="TransparentCutout" "Queue"="AlphaTest" }
        Pass
        {
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial)
                float _CutHeight;
            CBUFFER_END
            struct V { float4 pos:POSITION; float3 normal:NORMAL; float2 uv:TEXCOORD0; };
            struct F { float4 pos:SV_POSITION; float3 world:TEXCOORD0; float2 uv:TEXCOORD1; float shade:TEXCOORD2; };
            F Vert(V v) {
                F o; o.world=TransformObjectToWorld(v.pos.xyz); o.pos=TransformWorldToHClip(o.world); o.uv=v.uv;
                o.shade=.65+.35*saturate(dot(TransformObjectToWorldNormal(v.normal),normalize(float3(-.4,.8,-.4)))); return o;
            }
            half4 Frag(F i):SV_Target {
                float remaining=i.world.y-_CutHeight+.06*sin(i.world.x*16+i.world.z*9);
                clip(remaining);
                half3 skin=SAMPLE_TEXTURE2D(_MainTex,sampler_MainTex,i.uv).rgb*i.shade;
                return half4(lerp(half3(1,.84,.54),skin,smoothstep(0,.13,remaining)),1);
            }
            ENDHLSL
        }
    }
}
