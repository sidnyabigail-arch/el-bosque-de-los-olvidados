Shader "ElBosque/Ambiente/Hojas y pétalos"
{
    Properties { _Atlas ("Pigmentos del jardín", 2D) = "white" {} }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="AlphaTest+5" "RenderType"="TransparentCutout" }
        Cull Off ZWrite On

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_Atlas); SAMPLER(sampler_Atlas);
        struct Entrada { float3 posicion:POSITION;float4 color:COLOR;float2 uv:TEXCOORD0; };
        struct Salida { float4 pos:SV_POSITION;float3 mundo:TEXCOORD0;float2 uv:TEXCOORD1;half4 tinte:COLOR;float niebla:TEXCOORD2; };
        Salida Vert(Entrada i)
        {
            Salida o;
            o.mundo=TransformObjectToWorld(i.posicion);o.pos=TransformWorldToHClip(o.mundo);
            o.uv=i.uv;o.tinte=i.color;o.niebla=ComputeFogFactor(o.pos.z);
            return o;
        }
        // Los pétalos aparecen y se desvanecen según su emisor, con el centro de la hoja opaco.
        void Cobertura(Salida i)
        {
            float tramado = frac(52.9829189*frac(dot(floor(i.pos.xy),float2(.06711056,.00583715))));
            clip(smoothstep(.01,.24,i.tinte.a)-max(.001,tramado));
        }
        float3 Cara(Salida i) { return normalize(cross(ddy(i.mundo),ddx(i.mundo))); }
        half4 Pintar(Salida i):SV_Target
        {
            Cobertura(i);
            Light l=GetMainLight(TransformWorldToShadowCoord(i.mundo));
            half3 color=SAMPLE_TEXTURE2D(_Atlas,sampler_Atlas,i.uv).rgb * lerp(half3(1,1,1),i.tinte.rgb,.25h);
            half3 ambiente=max(half3(.22,.22,.25),SampleSH(half3(0,1,0)));
            half3 luz=min(half3(1.12,1.12,1.12),.30h+.5h*ambiente+l.color*(.17h+.39h*l.shadowAttenuation)*(.68h+.32h*abs(dot(Cara(i),l.direction))));
            return half4(MixFog(color*luz,i.niebla),1);
        }
        half4 Profundidad(Salida i):SV_Target { Cobertura(i); return 0; }
        half4 Normal(Salida i):SV_Target
        {
            Cobertura(i);
            float3 n=Cara(i);
            if(dot(n,GetWorldSpaceNormalizeViewDir(i.mundo))<0) n=-n;
            #if defined(_GBUFFER_NORMALS_OCT)
                return half4(PackFloat2To888(saturate(PackNormalOctQuadEncode(n)*.5+.5)),0);
            #else
                return half4(n,0);
            #endif
        }
        ENDHLSL

        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Pintar
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="DepthOnly" }
            ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Profundidad
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="DepthNormalsOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Normal
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            ENDHLSL
        }
    }
}
