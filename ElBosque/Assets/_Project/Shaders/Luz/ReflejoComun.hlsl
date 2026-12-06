#ifndef ELBOSQUE_REFLEJO_COMUN
#define ELBOSQUE_REFLEJO_COMUN
#include "LuzComun.hlsl"

// x = intensidad regional, y = movimiento permitido, z = pasos de pantalla (0 en baja), w = segundos de simulación del agua.
float4 _ElBosqueReflejos;

float2 ReflejoOndas(float2 p, float t)
{
    float2 ondas = float2(sin(dot(p, float2(1.2, 3.8)) + t * 1.35),
                          cos(dot(p, float2(3.1, -.8)) - t * .85));
    return ondas * .62 + .38 * sin(p.yx * float2(7.2, 10.1) - t * 1.6);
}

float2 ReflejoAnillos(float2 p, float tiempo)
{
    // Cada impacto cabe en su celda. El último anillo se esfuma antes de alcanzar la vecina.
    float2 celda = floor(p);
    float3 h = frac(float3(celda.xyx) * float3(.1031, .1030, .0973));
    h += dot(h, h.yzx + 33.33);
    float2 azar = frac((h.xx + h.yz) * h.zy);
    float2 d = frac(p) - (.42 + .16 * azar);
    float radio = length(d);
    float edad = frac(tiempo * .78 + azar.x);
    float banda = radio - edad * .38;
    float pulso = (1 - smoothstep(.012, .045 + fwidth(radio), abs(banda))) * sin(banda * 95);
    return d / max(.02, radio) * pulso * (1 - edad) * smoothstep(.0, .16, edad);
}

half3 ReflejoBrillo(half3 color, float3 mundo, float3 normal, Light luz, float fuerza)
{
    if (_ElBosqueReflejos.x <= 0 || fuerza <= 0) return color;
    float2 ondas = ReflejoOndas(mundo.xz, _ElBosqueReflejos.w);
    float mojado = ElBosqueMojado();
    float2 lluvia = 0;
    if (mojado > .001)
        lluvia = mojado * ReflejoAnillos(mundo.xz * 2.1, _ElBosqueReflejos.w);
    float3 n = normalize(normal + float3(ondas.x * .09 + lluvia.x * .22, 0, ondas.y * .13 + lluvia.y * .22));
    float3 v = GetWorldSpaceNormalizeViewDir(mundo);
    float destello = pow(saturate(dot(reflect(-v, n), luz.direction)), 58);
    float sombra = luz.shadowAttenuation * ElBosqueSombraDeNubes(mundo);
    return color + _ElBosqueReflejos.x * fuerza *
        (destello * .82h * sombra * luz.color + length(lluvia) * half3(.09,.13,.14));
}
#endif
