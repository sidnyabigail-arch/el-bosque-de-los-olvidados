#ifndef ELBOSQUE_REFLEJO_PANTALLA
#define ELBOSQUE_REFLEJO_PANTALLA
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"

bool ReflejoMuestra(float3 punto, out float2 uv, out float3 pared, out float diferencia)
{
    float4 clip = TransformWorldToHClip(punto);
    uv = ComputeNormalizedDeviceCoordinates(punto, UNITY_MATRIX_VP);
    pared = punto;
    diferencia = -1;
    if (clip.w <= 0 || any(uv <= .001) || any(uv >= .999)) return false;
    float z = SampleSceneDepth(uv);
    #if !UNITY_REVERSED_Z
        z = lerp(UNITY_NEAR_CLIP_VALUE, 1, z);
    #endif
    pared = ComputeWorldSpacePosition(uv, z, UNITY_MATRIX_I_VP);
    diferencia = dot(punto - pared, -UNITY_MATRIX_V[2].xyz);
    return true;
}

half4 ReflejoPantalla(float3 origen, float3 direccion)
{
    int pasos = (int)_ElBosqueReflejos.z;
    float ultimo = .035;
    bool despejado = false;
    [loop] for (int i = 1; i <= pasos; ++i)
    {
        float u = (float)i / pasos;
        float distancia = .06 + 13.5 * u * u + 1.25 * u;
        float2 uv;
        float3 pared;
        float diferencia;
        if (!ReflejoMuestra(origen + direccion * distancia, uv, pared, diferencia)) break;
        if (diferencia <= 0) despejado = true;
        if (despejado && diferencia > 0)
        {
            float a = ultimo, b = distancia;
            [unroll] for (int j = 0; j < 3; ++j)
            {
                float medio = .5 * (a + b);
                ReflejoMuestra(origen + direccion * medio, uv, pared, diferencia);
                if (diferencia > 0) b = medio; else a = medio;
            }
            ReflejoMuestra(origen + direccion * b, uv, pared, diferencia);
            // Descarta el agua propia y los saltos de silueta que simulan una pared infinita.
            float certeza = (1 - smoothstep(.12, .55, abs(diferencia))) *
                            smoothstep(.015, .10, pared.y - origen.y) * (1 - smoothstep(10, 15, b));
            float2 borde = min(uv, 1 - uv);
            certeza *= smoothstep(.004, .07, min(borde.x, borde.y));
            return half4(SampleSceneColor(uv), certeza);
        }
        ultimo = distancia;
    }
    return 0;
}
#endif
