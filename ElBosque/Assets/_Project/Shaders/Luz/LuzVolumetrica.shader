// Luz volumétrica (frente V del plan «Luz viva», docs/PLAN-LUZ-VIVA.md): bruma con altura, haces del sol con su
// sombra en cascada, bruma baja y halos de las luces puntuales. Lo dibuja VolumetricLightPass.cs en seis pasadas:
// 4 mira qué lámparas quedan tapadas (16 × 16), 5 suma por lámpara (16 × 1), 0 integra a media resolución, 1 y 2 desenfocan sin cruzar bordes de
// profundidad, 3 compone sobre el color HDR de la cámara antes del posprocesado.
Shader "Hidden/ElBosque/LuzVolumetrica"
{
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" }
        ZWrite Off
        ZTest Always
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
        #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"
        #include "LuzVolumetrica.hlsl"

        TEXTURE2D(_VolLuzTex);
        TEXTURE2D_FLOAT(_VolDistTex);

        int2 VolLimite() { return int2(_VolTamano.zw) - 1; }

        // Desenfoque bilateral 1/2-1-1-1-1/2 en una dirección: borra el tramado 4×4 de los pasos y no mezcla la
        // bruma de un objeto con la del fondo que tiene detrás.
        float4 VolDesenfoque(float4 positionCS, int2 paso)
        {
            int2 c = int2(positionCS.xy);
            int2 limite = VolLimite();
            float d0 = LOAD_TEXTURE2D(_VolDistTex, c).r;
            float escala = 1.0 / (0.15 + 0.01 * d0);
            float4 suma = 0.0;
            float pesos = 0.0;
            [unroll]
            for (int j = -2; j <= 2; j++)
            {
                int2 cc = clamp(c + paso * j, int2(0, 0), limite);
                float dj = LOAD_TEXTURE2D(_VolDistTex, cc).r;
                float k = (j == -2 || j == 2) ? 0.5 : 1.0;
                float diferencia = (dj - d0) * escala;
                float w = k * exp(-diferencia * diferencia);
                suma += LOAD_TEXTURE2D(_VolLuzTex, cc) * w;
                pesos += w;
            }
            return suma / max(pesos, 1e-5);
        }
        ENDHLSL

        // 0: integra la bruma a media resolución. Luz recogida y transmitancia; distancia de la escena en el rayo.
        Pass
        {
            Name "Integra"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            struct Salida
            {
                float4 luz : SV_Target0;
                float distancia : SV_Target1;
            };

            Salida Frag(Varyings input)
            {
                uint2 pixel = uint2(input.positionCS.xy);
                // Cada píxel de media resolución usa un píxel concreto de la profundidad completa (el 2i, 2j) para
                // que la composición sepa a qué profundidad corresponde.
                uint2 completo = min(pixel * 2u, uint2(_VolTamano.xy) - 1u);
                float raw = LoadSceneDepth(completo);
                float2 uv = (float2(completo) + 0.5) / _VolTamano.xy;
                float3 origen, dir;
                float tEscena;
                VolRayo(uv, raw, origen, dir, tEscena);

                Salida o;
                o.luz = VolIntegra(origen, dir, tEscena, pixel, int2(completo));
                o.distancia = tEscena;
                return o;
            }
            ENDHLSL
        }

        // 1: desenfoque horizontal.
        Pass
        {
            Name "DesenfoqueH"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            float4 Frag(Varyings input) : SV_Target
            {
                return VolDesenfoque(input.positionCS, int2(1, 0));
            }
            ENDHLSL
        }

        // 2: desenfoque vertical.
        Pass
        {
            Name "DesenfoqueV"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            float4 Frag(Varyings input) : SV_Target
            {
                return VolDesenfoque(input.positionCS, int2(0, 1));
            }
            ENDHLSL
        }

        // 3: compone sobre el color de la cámara: color × transmitancia + luz (Blend One SrcAlpha; el alfa del
        // destino no cambia). Reescala de media a completa con pesos bilineales y de profundidad.
        Pass
        {
            Name "Compone"
            Blend One SrcAlpha, Zero One

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            float4 Frag(Varyings input) : SV_Target
            {
                int2 p = int2(input.positionCS.xy);
                float raw = LoadSceneDepth(uint2(p));
                float2 uv = (float2(p) + 0.5) / _VolTamano.xy;
                float3 origen, dir;
                float tP;
                VolRayo(uv, raw, origen, dir, tP);

                // El texel i de media resolución se calculó en el píxel 2i: este píxel cae en i = p/2.
                float2 s = float2(p) * 0.5;
                int2 b = int2(floor(s));
                float2 f = s - float2(b);
                int2 limite = VolLimite();
                float escala = 1.0 / (0.15 + 0.01 * tP);

                float4 suma = 0.0;
                float pesos = 0.0;
                float mejor = 1e20;
                float4 cercano = float4(0.0, 0.0, 0.0, 1.0);
                [unroll]
                for (int k = 0; k < 4; k++)
                {
                    int2 o = int2(k & 1, k >> 1);
                    int2 c = clamp(b + o, int2(0, 0), limite);
                    float bilineal = (o.x == 1 ? f.x : 1.0 - f.x) * (o.y == 1 ? f.y : 1.0 - f.y);
                    float dj = LOAD_TEXTURE2D(_VolDistTex, c).r;
                    float4 v = LOAD_TEXTURE2D(_VolLuzTex, c);
                    float diferencia = (dj - tP) * escala;
                    float w = bilineal * exp(-diferencia * diferencia);
                    suma += v * w;
                    pesos += w;
                    float error = abs(dj - tP);
                    if (error < mejor) { mejor = error; cercano = v; }
                }
                // Si ningún vecino está a la misma profundidad (borde fino), el más parecido.
                float4 vol = pesos > 1e-4 ? suma / pesos : cercano;
                float intensidad = _VolRuidoDesp.w;
                return float4(vol.rgb * intensidad, lerp(1.0, vol.a, intensidad));
            }
            ENDHLSL
        }

        // 4: una columna por lámpara y una fila por grupo de muestras de su entorno.
        Pass
        {
            Name "Lamparas"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            float4 Frag(Varyings input) : SV_Target
            {
                int i = (int)input.positionCS.x;
                int grupo = (int)input.positionCS.y;
                return float4(i < (int)_VolPasos.z ? VolVisibilidadLampara(_VolLucesPos[i], grupo) : float2(0.0, 0.0), 0.0, 1.0);
            }
            ENDHLSL
        }

        // 5: reduce las dieciséis contribuciones antes de que la integración muestree la visibilidad.
        Pass
        {
            Name "SumaLamparas"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            float4 Frag(Varyings input) : SV_Target
            {
                int luz = (int)input.positionCS.x;
                float2 suma = 0.0;
                [unroll]
                for (int grupo = 0; grupo < kVolGruposLampara; grupo++)
                    suma += LOAD_TEXTURE2D(_VolVisTex, int2(luz, grupo)).rg;
                return float4(saturate(suma), 0.0, 1.0);
            }
            ENDHLSL
        }
    }
}
