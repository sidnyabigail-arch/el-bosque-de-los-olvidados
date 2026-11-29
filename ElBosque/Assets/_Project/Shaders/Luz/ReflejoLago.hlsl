#include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Packing.hlsl"
struct LagoDatos { float4 clip : SV_POSITION; half3 normal : TEXCOORD0; };
LagoDatos LagoVert(float4 p : POSITION, half3 n : NORMAL)
{
    LagoDatos v;
    v.clip = TransformObjectToHClip(p.xyz);
    v.normal = TransformObjectToWorldNormal(n);
    return v;
}
half4 LagoNormals(LagoDatos v) : SV_Target0
{
    half3 n = NormalizeNormalPerPixel(v.normal);
    #if defined(_GBUFFER_NORMALS_OCT)
        return half4(PackFloat2To888(PackNormalOctQuadEncode(n) * .5 + .5), 0);
    #else
        return half4(n, 0);
    #endif
}
void LagoMrt(LagoDatos v, out half4 normal : SV_Target0, out float profundidad : SV_Target1)
{
    normal = LagoNormals(v);
    profundidad = v.clip.z;
}
