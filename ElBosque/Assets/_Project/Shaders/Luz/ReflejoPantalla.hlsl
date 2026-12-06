#ifndef ELBOSQUE_REFLEJO_PANTALLA
#define ELBOSQUE_REFLEJO_PANTALLA
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"

// Cualquier punto del rayo se proyecta como origenCS + distancia * direccionCS, también
// durante la transición de la cámara. Para localizar el cruce basta comparar ambas Z en clip.
bool ReflejoMuestra(float4 puntoCS, out float2 uv, out float zEscena, out bool detras)
{
    uv = 0;
    zEscena = 0;
    detras = false;
    if (puntoCS.w <= 0) return false;
    uv = puntoCS.xy / puntoCS.w;
    #if UNITY_UV_STARTS_AT_TOP
        uv.y = -uv.y;
    #endif
    uv = uv * .5 + .5;
    if (any(uv <= .001) || any(uv >= .999)) return false;
    zEscena = SampleSceneDepth(uv);
    #if UNITY_REVERSED_Z
        detras = puntoCS.z < zEscena * puntoCS.w;
    #else
        zEscena = lerp(UNITY_NEAR_CLIP_VALUE, 1, zEscena);
        detras = puntoCS.z > zEscena * puntoCS.w;
    #endif
    return true;
}

half4 ReflejoPantalla(float3 origen, float3 direccion)
{
    float4 origenCS = TransformWorldToHClip(origen);
    float4 direccionCS = mul(UNITY_MATRIX_VP, float4(direccion, 0));
    int pasos = (int)_ElBosqueReflejos.z;
    float ultimo = .035;
    bool despejado = false;
    [loop] for (int i = 1; i <= pasos; ++i)
    {
        float u = (float)i / pasos;
        float distancia = .06 + 13.5 * u * u + 1.25 * u;
        float2 uv;
        float zEscena;
        bool detras;
        if (!ReflejoMuestra(origenCS + direccionCS * distancia, uv, zEscena, detras)) break;
        if (!detras) despejado = true;
        if (despejado && detras)
        {
            float a = ultimo, b = distancia;
            [unroll] for (int j = 0; j < 3; ++j)
            {
                float medio = .5 * (a + b);
                float2 uvMedio;
                float zMedio;
                bool detrasMedio;
                ReflejoMuestra(origenCS + direccionCS * medio, uvMedio, zMedio, detrasMedio);
                if (detrasMedio) { b = medio; uv = uvMedio; zEscena = zMedio; }
                else a = medio;
            }
            // Solo el impacto necesita una reconstrucción métrica para la confianza en la orilla.
            float3 pared = ComputeWorldSpacePosition(uv, zEscena, UNITY_MATRIX_I_VP);
            float diferencia = dot(origen + direccion * b - pared, -UNITY_MATRIX_V[2].xyz);
            float certeza = (1 - smoothstep(.12, .55, abs(diferencia))) *
                            smoothstep(.015, .10, pared.y - origen.y) * (1 - smoothstep(10, 15, b));
            float2 borde = min(uv, 1 - uv);
            certeza *= smoothstep(.004, .07, min(borde.x, borde.y));
            float2 muestra = ClampAndScaleUVForBilinear(UnityStereoTransformScreenSpaceTex(uv), _CameraOpaqueTexture_TexelSize.xy);
            return half4(SAMPLE_TEXTURE2D_X_LOD(_CameraOpaqueTexture, sampler_CameraOpaqueTexture, muestra, 0).rgb, certeza);
        }
        ultimo = distancia;
    }
    return 0;
}
#endif
