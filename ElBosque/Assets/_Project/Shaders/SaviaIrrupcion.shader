Shader "ElBosque/Conservador/Savia en la corteza"
{
    Properties
    {
        [HDR] _BaseColor ("Color de la savia", Color) = (1, .63, .12, 1)
        _EdadBrote ("Segundos desde el brote", Float) = 1
        _Pulso ("Intensidad del pulso", Range(0,1)) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass
        {
            Name "Savia"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float _EdadBrote, _Pulso;
            CBUFFER_END
            struct A { float4 p : POSITION; float2 uv : TEXCOORD0; };
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; half fog : TEXCOORD1; };
            V Vert(A a)
            {
                V o;
                o.p = TransformObjectToHClip(a.p.xyz);
                o.uv = a.uv;
                o.fog = ComputeFogFactor(o.p.z);
                return o;
            }
            half4 Frag(V i) : SV_Target
            {
                // Las UV siguen cada bifurcación de la veta, incluso cuando se arquea la punta.
                float altura = i.uv.y;
                half centro = 1.0h - smoothstep(.20h, .94h, abs(2.0h * i.uv.x - 1.0h));
                float distancia = 2.35 * _EdadBrote - altura;
                half cabeza = exp2(-48.0 * distancia * distancia) * _Pulso;
                half brasa = smoothstep(-.12, .02, distancia) * exp2(-2.2 * max(0., distancia));
                half4 c = _BaseColor;
                half3 madera = c.rgb * half3(.46h, .34h, .24h);
                half3 miel = lerp(c.rgb, half3(1,.93,.78), .20h);
                half3 color = madera + miel * (.32h + .48h * brasa + cabeza * 2.6h) * (.26h + .74h * centro);
                return half4(MixFog(color, i.fog), 1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Unlit/DepthOnly"
        UsePass "Universal Render Pipeline/Unlit/DepthNormalsOnly"
    }
}
