#ifndef ELBOSQUE_SILUETA_COMUN_INCLUDED
#define ELBOSQUE_SILUETA_COMUN_INCLUDED

float MetrosDesdeCamara(float raw)
{
    if (unity_OrthoParams.w > 0.5)
    {
        #if UNITY_REVERSED_Z
        raw = 1.0 - raw;
        #endif
        return lerp(_ProjectionParams.y, _ProjectionParams.z, raw);
    }
    return LinearEyeDepth(raw, _ZBufferParams);
}

float ProfundidadParaSilueta(float2 uv)
{
    #if defined(ELBOSQUE_FANTASMA)
        float delante = SAMPLE_TEXTURE2D_X_LOD(_ElBosqueDistanciaFantasma, sampler_PointClamp, uv, 0).r;
        if (delante > 0) return delante;
    #endif
    return MetrosDesdeCamara(SampleSceneDepth(uv));
}

// El fondo a ambos lados identifica una rama más estrecha que el grosor de la línea.
bool EsSilueta(float2 uv, float depth, float3 normal, float threshold, out float crease)
{
    float2 texel = _CameraDepthTexture_TexelSize.xy * max(1.0, _ElBosqueOutlinePixels);
    const float d = 0.7071;
    float2 offsets[8] = { float2(-1, 0), float2(1, 0), float2(0, -1), float2(0, 1), float2(-d, -d), float2(d, d), float2(d, -d), float2(-d, d) };
    float behind = 0.0;
    float sum = 0.0;
    crease = 0.0;
    float previous = 0.0;
    bool thin = false;
    [unroll]
    for (int i = 0; i < 8; i++)
    {
        float2 at = uv + offsets[i] * texel;
        float gap = ProfundidadParaSilueta(at) - depth;
        // Fondo a los dos lados de una pareja: franja más estrecha que el contorno (hierbas,
        // tallos, barandillas).
        if (i % 2 == 1 && gap > threshold && previous > threshold) thin = true;
        previous = gap;
        behind = max(behind, gap);
        sum += gap;
        // Arista interior: la normal cambia sin que el vecino esté claramente delante.
        #if defined(ELBOSQUE_ARISTAS)
        if (_CreaseLight > 0.0 && gap > -threshold)
            crease = max(crease, 1.0 - dot(normal, SampleSceneNormals(at)));
        #endif
    }

    // Una franja estrecha no se rellena de contorno: solo su borde de un píxel, y conserva su color.
    if (thin)
    {
        behind = 0.0;
        sum = 0.0;
        [unroll]
        for (int j = 0; j < 4; j++)
        {
            float gap = ProfundidadParaSilueta(uv + offsets[j] * _CameraDepthTexture_TexelSize.xy) - depth;
            behind = max(behind, gap);
            sum += gap;
        }
    }

    return behind > threshold && sum > threshold;
}
#endif
