#ifndef ELBOSQUE_LUZ_VOLUMETRICA_INCLUDED
#define ELBOSQUE_LUZ_VOLUMETRICA_INCLUDED

// Luz volumétrica (frente V del plan «Luz viva»). Lo usa LuzVolumetrica.shader; los valores los pone
// VolumetricLightPass.cs en cada fotograma. Necesita antes Core.hlsl, Shadows.hlsl y DeclareDepthTexture.hlsl.

#include "LuzComun.hlsl"

float4x4 _VolInvVP;     // inversa de vista-proyección de la GPU (textura intermedia)
float4 _VolTamano;      // ancho y alto completos, ancho y alto de media resolución
float4 _VolCapa;        // densidad, altura base, 1/caída con la altura, techo de la capa
float4 _VolSol;         // luz del sol en la bruma (lineal: color × intensidad × fuerza × tinte), anisotropía
float4 _VolSolDir;      // dirección hacia el sol, 1 si hay mapa de sombras del sol
float4 _VolCielo;       // luz del cielo en la bruma (lineal), cielo que queda a la sombra
float4 _VolRuido;       // fuerza del ruido, 1/tamaño del ruido, cascadas del sol, opacidad máxima
float4 _VolRuidoDesp;   // desplazamiento del ruido (unidades de la textura), intensidad del efecto
float4 _VolPasos;       // pasos, 1/pasos, luces con halo, distancia máxima del rayo
float4 _VolHalo;        // fuerza de los halos, densidad mínima de los halos, núcleo², -
float4 _VolLucesPos[16];   // posición en el mundo y alcance
float4 _VolLucesColor[16]; // color lineal × intensidad

TEXTURE3D(_VolRuidoTex);
SAMPLER(sampler_VolRuidoTex);

// Rayo de la cámara por un píxel: del plano cercano a la superficie de la escena, ambos con la inversa de
// vista-proyección. Vale en ortográfica, en perspectiva y con la matriz mezclada de las transiciones.
void VolRayo(float2 uv, float rawDepth, out float3 origen, out float3 dir, out float tEscena)
{
    float3 cerca = ComputeWorldSpacePosition(uv, UNITY_NEAR_CLIP_VALUE, _VolInvVP);
    #if UNITY_REVERSED_Z
        float device = rawDepth;
    #else
        float device = lerp(UNITY_NEAR_CLIP_VALUE, 1.0, rawDepth);
    #endif
    float3 escena = ComputeWorldSpacePosition(uv, device, _VolInvVP);
    float3 d = escena - cerca;
    tEscena = length(d);
    dir = d / max(tEscena, 1e-5);
    origen = cerca;
}

// Densidad sin ruido a una altura: constante por debajo de la base y exponencial por encima.
float VolDensidadAltura(float y)
{
    return _VolCapa.x * exp(-max(y - _VolCapa.y, 0.0) * _VolCapa.z);
}

float VolDensidad(float3 p)
{
    float sigma = VolDensidadAltura(p.y);
    // Jirones: ruido de valor que se repite, estirado en horizontal y arrastrado por el viento.
    float3 q = p * _VolRuido.y * float3(1.0, 1.7, 1.0) + _VolRuidoDesp.xyz;
    float n = SAMPLE_TEXTURE3D_LOD(_VolRuidoTex, sampler_VolRuidoTex, q, 0).r;
    return sigma * max(0.0, 1.0 + _VolRuido.x * (n * 2.0 - 1.0) * 1.8);
}

// Henyey-Greenstein normalizada para que la dispersión uniforme valga 1 (no 1/4π).
float VolFase(float cosTheta, float g)
{
    float g2 = g * g;
    return (1.0 - g2) / pow(max(1.0 + g2 - 2.0 * g * cosTheta, 1e-4), 1.5);
}

// Luz del sol que llega a un punto del aire: sombra en cascada (un muestreo con PCF de hardware), con su
// fuerza y su desvanecido a lo lejos como en las superficies, por la sombra de las nubes del contrato de luz.
float VolSolVisible(float3 p)
{
    float visible = 1.0;
    if (_VolSolDir.w > 0.5)
    {
        int cascada = _VolRuido.z > 1.5 ? (int)ComputeCascadeIndex(p) : 0;
        float4 coord = mul(_MainLightWorldToShadow[cascada], float4(p, 1.0));
        float s = SAMPLE_TEXTURE2D_SHADOW(_MainLightShadowmapTexture, sampler_LinearClampCompare, coord.xyz);
        s = (BEYOND_SHADOW_FAR(coord)) ? 1.0 : s;
        s = lerp(1.0, s, _MainLightShadowParams.x);
        visible = lerp(s, 1.0, GetMainLightShadowFade(p));
    }
    return visible * ElBosqueSombraDeNubes(p);
}

// Tramado ordenado 4×4: el desenfoque 1/2-1-1-1-1/2 en las dos direcciones suma por igual sus 16 fases.
static const float kVolBayer[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };

float VolTramado(uint2 p)
{
    return (kVolBayer[(p.y & 3u) * 4u + (p.x & 3u)] + 0.5) / 16.0;
}

// Halo de las luces puntuales, sin pasos: integral exacta a lo largo del rayo de un núcleo
// 1/(d² + c²) - 1/(R² + c²) que vale 0 en el alcance R de la luz. El tramo acaba en la superficie de la escena,
// así que un farol detrás de una pared no brilla a través de ella.
float3 VolHalos(float3 origen, float3 dir, float tFin)
{
    float3 suma = 0.0;
    int luces = (int)_VolPasos.z;
    float nucleo2 = _VolHalo.z;
    [loop]
    for (int i = 0; i < luces; i++)
    {
        float4 luz = _VolLucesPos[i];
        float3 hacia = luz.xyz - origen;
        float tp = dot(hacia, dir);
        float h2 = max(dot(hacia, hacia) - tp * tp, 0.0);
        float r2 = luz.w * luz.w;
        if (h2 >= r2) continue;
        float mitad = sqrt(r2 - h2);
        float a = max(-tp, -mitad);
        float b = min(tFin - tp, mitad);
        if (b <= a) continue;
        float hc = sqrt(h2 + nucleo2);
        float integral = (atan(b / hc) - atan(a / hc)) / hc - (b - a) / (r2 + nucleo2);
        float densidad = max(VolDensidadAltura(luz.y), _VolHalo.y);
        suma += _VolLucesColor[i].rgb * (max(integral, 0.0) * densidad);
    }
    return suma * _VolHalo.x;
}

// Integra la bruma a lo largo de un rayo. Devuelve la luz recogida (rgb) y la transmitancia (a).
float4 VolIntegra(float3 origen, float3 dir, float tEscena, uint2 pixel)
{
    float tFin = min(tEscena, _VolPasos.w);
    float tIni = 0.0;
    // Solo dentro de la capa de bruma: por debajo de su techo (por debajo la acota la propia escena).
    float techo = _VolCapa.w;
    if (abs(dir.y) > 1e-5)
    {
        float tTecho = (techo - origen.y) / dir.y;
        if (dir.y < 0.0) tIni = max(tIni, tTecho);
        else tFin = min(tFin, tTecho);
    }
    else if (origen.y > techo)
    {
        tFin = 0.0;
    }

    float3 luz = 0.0;
    float transmitancia = 1.0;
    float largo = tFin - tIni;
    if (largo > 1e-3 && _VolCapa.x > 0.0)
    {
        int pasos = (int)_VolPasos.x;
        float dt = largo * _VolPasos.y;
        float tramado = VolTramado(pixel);
        float3 sol = _VolSol.rgb * VolFase(dot(dir, _VolSolDir.xyz), _VolSol.w);
        float3 cielo = _VolCielo.rgb;
        [loop]
        for (int i = 0; i < pasos; i++)
        {
            float3 p = origen + dir * (tIni + (i + tramado) * dt);
            float sigma = VolDensidad(p);
            if (sigma <= 1e-6) continue;
            float visible = VolSolVisible(p);
            float3 fuente = sol * visible + cielo * lerp(_VolCielo.w, 1.0, visible);
            // Integración que conserva la energía en cada paso (albedo 1).
            float tPaso = exp(-sigma * dt);
            luz += transmitancia * fuente * (1.0 - tPaso);
            transmitancia *= tPaso;
        }
        // Lo jugable se sigue leyendo: la bruma no tapa más que la opacidad máxima.
        float opacidad = 1.0 - transmitancia;
        if (opacidad > _VolRuido.w)
        {
            luz *= _VolRuido.w / opacidad;
            transmitancia = 1.0 - _VolRuido.w;
        }
    }

    luz += VolHalos(origen, dir, min(tEscena, _VolPasos.w)) * lerp(1.0, transmitancia, 0.5);
    return float4(luz, transmitancia);
}

#endif
