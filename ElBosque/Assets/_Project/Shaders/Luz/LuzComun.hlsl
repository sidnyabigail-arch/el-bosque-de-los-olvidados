#ifndef ELBOSQUE_LUZ_COMUN_INCLUDED
#define ELBOSQUE_LUZ_COMUN_INCLUDED

// x = profundidad de la sombra; y = umbral de cobertura; z = suavidad; w = escala (ciclos/m).
float4 _ElBosqueNubes;
float4 _ElBosqueDerivaNubes;
float4 _ElBosqueTinteSombra;
float4 _ElBosqueRibete;
TEXTURE2D(_ElBosqueMapaNubes);

half ElBosqueSombraDeNubes(float3 positionWS)
{
    UNITY_BRANCH if (_ElBosqueNubes.x <= 0) return 1.0h;
    float2 uv = (positionWS.xz - _ElBosqueDerivaNubes.xy) * _ElBosqueNubes.w;
    half nube = SAMPLE_TEXTURE2D_LOD(_ElBosqueMapaNubes, sampler_LinearRepeat, uv, 0).r;
    return 1.0h - _ElBosqueNubes.x * smoothstep(_ElBosqueNubes.y - _ElBosqueNubes.z, _ElBosqueNubes.y + _ElBosqueNubes.z, nube);
}

half3 ElBosqueTonoDeSombra(half3 tonoDelMaterial)
{
    return tonoDelMaterial * (1.0h + _ElBosqueTinteSombra.rgb);
}

float _ElBosqueMojado;
half ElBosqueMojado() { return saturate(_ElBosqueMojado); }

// x: brillo del entorno; y: transmisión de hojas; z: ribete de personajes.
float4 _ElBosqueRespuestaMaterial;

half ElBosqueBrillo(half3 normal, half3 vista, half3 haciaLuz, half mojado)
{
    // La película de agua conserva el reflejo ancho y suma un centro más intenso.
    half nh = saturate(dot(normal, SafeNormalize(vista + haciaLuz)));
    half nh2 = nh * nh;
    half nh4 = nh2 * nh2;
    half ancho = nh4 * nh4;
    half centro = ancho * ancho;
    return saturate(dot(normal, haciaLuz)) * (0.085h * ancho + mojado * (0.10h * ancho + 0.39h * centro * centro));
}

half ElBosqueLuzDeBorde(half3 normal, half3 vista, half3 haciaLuz)
{
    // Solo la arista que mira a la fuente, cuando ésta se encuentra de lado o detrás del personaje.
    half filo = 1.0h - saturate(dot(normal, vista));
    half desdeAtras = 1.0h - smoothstep(-0.55h, 0.60h, dot(vista, haciaLuz));
    return 0.54h * filo * filo * desdeAtras * smoothstep(-0.34h, 0.70h, dot(normal, haciaLuz));
}

#endif
