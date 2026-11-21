// Luz de las ventanas y contacto de los muebles con sus losas. Las mallas se
// recortan contra el suelo de la terraza al construir el Subbosque.
Shader "ElBosque/Subbosque/Luz en losas"
{
    Properties
    {
        _Tint ("Pigmento",Color) = (1,.65,.30,.3)
        [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("Mezcla de destino", Float) = 10
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-180" "RenderType"="Transparent" }
        Pass
        {
            Cull Off ZWrite Off Offset -1,-1
            Blend SrcAlpha [_Dst]
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Tint;
            CBUFFER_END
            struct Attributes { float3 positionOS:POSITION; float2 uv:TEXCOORD0; half4 color:COLOR; };
            struct Varyings { float4 positionCS:SV_POSITION; float2 radial:TEXCOORD0; half opacity:TEXCOORD1; };
            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.positionCS=TransformObjectToHClip(v.positionOS);
                o.radial=v.uv; o.opacity=v.color.a; return o;
            }
            half4 Frag(Varyings i):SV_Target
            {
                float d=dot(i.radial,i.radial);
                float fade=1-smoothstep(.005,1,d);
                return half4(_Tint.rgb,fade*fade*_Tint.a*i.opacity);
            }
            ENDHLSL
        }
    }
}
