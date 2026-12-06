// Bordes en pantalla (H8): junto con las texturas de 32×32, el aspecto pixel art sale de aquí y no
// de los assets. Con la profundidad de la cámara dibuja un contorno oscuro en la silueta de cada
// objeto (del lado del objeto que está delante). Su grosor, en píxeles de render, lo fija PixelView
// (_ElBosqueOutlinePixels): un píxel de textura visto en ISO. Opcionalmente aclara las aristas interiores.
Shader "ElBosque/Bordes"
{
    Properties
    {
        _OutlineColor ("Color del contorno (alfa = intensidad)", Color) = (0.07, 0.05, 0.06, 1)
        _CreaseLight ("Aclarar las aristas", Range(0, 1)) = 0
        _DepthThreshold ("Salto de profundidad (m)", Float) = 0.12
        _NormalThreshold ("Cambio de normal", Range(0, 1)) = 0.3
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" }
        ZWrite Off
        ZTest Always
        Cull Off

        Pass
        {
            Name "Bordes"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareNormalsTexture.hlsl"

            float4 _OutlineColor;
            float _CreaseLight;
            // Global de PixelView: grosor del contorno en píxeles de render.
            float _ElBosqueOutlinePixels;
            float _DepthThreshold;
            float _NormalThreshold;

            #define ELBOSQUE_ARISTAS 1
            #include "SiluetaComun.hlsl"

            half4 Frag(Varyings input) : SV_Target
            {
                float2 uv = input.texcoord;
                half4 color = SAMPLE_TEXTURE2D_X(_BlitTexture, sampler_PointClamp, uv);

                float depth = ProfundidadParaSilueta(uv);
                float3 normal = SampleSceneNormals(uv);
                float threshold = _DepthThreshold * (unity_OrthoParams.w > 0.5 ? 1.0 : max(1.0, depth * 0.25));
                float crease;
                // Silueta: algún vecino queda detrás y este píxel está delante de la media (no es una pendiente).
                if (EsSilueta(uv, depth, normal, threshold, crease))
                    return half4(lerp(color.rgb, _OutlineColor.rgb, _OutlineColor.a), color.a);
                if (crease > _NormalThreshold)
                    return half4(saturate(color.rgb * (1.0 + _CreaseLight)), color.a);
                return color;
            }
            ENDHLSL
        }
    }
}
