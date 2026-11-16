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

            // Profundidad en metros desde la cámara, también con la cámara ortográfica de ISO.
            float EyeDepth(float2 uv)
            {
                float raw = SampleSceneDepth(uv);
                if (unity_OrthoParams.w > 0.5)
                {
                    #if UNITY_REVERSED_Z
                    raw = 1.0 - raw;
                    #endif
                    return lerp(_ProjectionParams.y, _ProjectionParams.z, raw);
                }
                return LinearEyeDepth(raw, _ZBufferParams);
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float2 uv = input.texcoord;
                float2 texel = _CameraDepthTexture_TexelSize.xy * max(1.0, _ElBosqueOutlinePixels);
                half4 color = SAMPLE_TEXTURE2D_X(_BlitTexture, sampler_PointClamp, uv);

                // Ocho vecinos a la distancia del grosor, por parejas opuestas: el contorno mide casi lo
                // mismo en cualquier dirección.
                const float d = 0.7071;
                float2 offsets[8] = { float2(-1, 0), float2(1, 0), float2(0, -1), float2(0, 1), float2(-d, -d), float2(d, d), float2(d, -d), float2(-d, d) };
                float depth = EyeDepth(uv);
                float3 normal = SampleSceneNormals(uv);
                // En perspectiva (TER) el umbral crece con la distancia; en ISO es constante.
                float threshold = _DepthThreshold * (unity_OrthoParams.w > 0.5 ? 1.0 : max(1.0, depth * 0.25));

                float behind = 0.0;
                float sum = 0.0;
                float crease = 0.0;
                float previous = 0.0;
                bool thin = false;
                [unroll]
                for (int i = 0; i < 8; i++)
                {
                    float2 at = uv + offsets[i] * texel;
                    float gap = EyeDepth(at) - depth;
                    // Fondo a los dos lados de una pareja: franja más estrecha que el contorno (hierbas,
                    // tallos, barandillas).
                    if (i % 2 == 1 && gap > threshold && previous > threshold) thin = true;
                    previous = gap;
                    behind = max(behind, gap);
                    sum += gap;
                    // Arista interior: la normal cambia sin que el vecino esté claramente delante.
                    if (_CreaseLight > 0.0 && gap > -threshold)
                        crease = max(crease, 1.0 - dot(normal, SampleSceneNormals(at)));
                }

                // Una franja estrecha no se rellena de contorno: solo su borde de un píxel, y conserva su color.
                if (thin)
                {
                    behind = 0.0;
                    sum = 0.0;
                    [unroll]
                    for (int j = 0; j < 4; j++)
                    {
                        float gap = EyeDepth(uv + offsets[j] * _CameraDepthTexture_TexelSize.xy) - depth;
                        behind = max(behind, gap);
                        sum += gap;
                    }
                }

                // Silueta: algún vecino queda detrás y este píxel está delante de la media (no es una pendiente).
                if (behind > threshold && sum > threshold)
                    return half4(lerp(color.rgb, _OutlineColor.rgb, _OutlineColor.a), color.a);
                if (crease > _NormalThreshold)
                    return half4(saturate(color.rgb * (1.0 + _CreaseLight)), color.a);
                return color;
            }
            ENDHLSL
        }
    }
}
