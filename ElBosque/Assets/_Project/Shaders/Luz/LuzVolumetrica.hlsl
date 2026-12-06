#ifndef ELBOSQUE_LUZ_VOLUMETRICA_INCLUDED
#define ELBOSQUE_LUZ_VOLUMETRICA_INCLUDED

// Luz volumétrica (frente V del plan «Luz viva»). Lo usa LuzVolumetrica.shader; los valores los pone
// VolumetricLightPass.cs en cada fotograma. Necesita antes Core.hlsl, Shadows.hlsl y DeclareDepthTexture.hlsl.

#include "LuzComun.hlsl"

float4x4 _VolInvVP;     // inversa de vista-proyección de la GPU (textura intermedia)
float4x4 _VolVP;        // vista-proyección de la GPU (la de _VolInvVP sin invertir)
float4 _VolTamano;      // ancho y alto completos, ancho y alto de media resolución
float4 _VolCapa;        // densidad, altura base, 1/caída con la altura, techo de la capa
float _VolBrumaDifusa;   // dispersión suave de la luz en la bruma baja del río
float4 _VolBaja;        // bruma baja: densidad, altura base, 1/caída con la altura, techo
float4 _VolSol;         // luz del sol en la bruma (lineal: color × intensidad × fuerza × tinte), anisotropía
float4 _VolSolDir;      // dirección hacia el sol, 1 si hay mapa de sombras del sol
float4 _VolCielo;       // luz del cielo en la bruma (lineal), cielo que queda a la sombra
float4 _VolRuido;       // fuerza del ruido, 1/tamaño del ruido, cascadas del sol, opacidad máxima
float4 _VolRuidoDesp;   // desplazamiento del ruido (unidades de la textura), intensidad del efecto
float4 _VolPasos;       // pasos, 1/pasos, luces con halo, distancia máxima del rayo
float4 _VolHalo;        // fuerza de los halos, densidad mínima de los halos, núcleo², -
float4 _VolLucesPos[16];   // posición en el mundo y alcance
float4 _VolLucesColor[16]; // color lineal × intensidad
float4 _VolLucesDir[16];   // dirección del foco y coseno de su semiángulo exterior (−1 si es puntual)

TEXTURE3D(_VolRuidoTex);
SAMPLER(sampler_VolRuidoTex);
TEXTURE2D(_VolVisTex);  // visibilidad de cada luz con halo (texel i, 0): visible, sin saber

// Prueba de visibilidad de las lámparas: una superficie tapa el aire de la lámpara si está delante de ella, vista
// desde la cámara, a más de kVolMargen (m; lo que no llega, como la caperuza y el cristal del propio farol, no cuenta)
// y a menos del alcance de la luz (más lejos, el recorte por la profundidad ya deja el halo en cero).
static const int kVolMuestrasLampara = 256;
static const int kVolGruposLampara = 16;
static const float2 kVolMargen = float2(0.3, 0.6);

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

// Densidad de la bruma baja (sin ruido) a una altura: la misma forma, con sus propios valores.
float VolDensidadBaja(float y)
{
    return _VolBaja.x * exp(-max(y - _VolBaja.y, 0.0) * _VolBaja.z);
}

// Jirones: ruido de valor que se repite, estirado en horizontal y arrastrado por el viento. Multiplica la densidad.
float VolRuidoFactor(float3 p)
{
    float3 q = p * _VolRuido.y * float3(1.0, 1.7, 1.0) + _VolRuidoDesp.xyz;
    float n = SAMPLE_TEXTURE3D_LOD(_VolRuidoTex, sampler_VolRuidoTex, q, 0).r;
    return max(0.0, 1.0 + _VolRuido.x * (n * 2.0 - 1.0) * 1.8);
}

float VolDensidad(float3 p)
{
    return VolDensidadAltura(p.y) * VolRuidoFactor(p);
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

// Cuánto tapa la escena un punto q del entorno de una lámpara (x: 0 = nada, 1 = todo) y si q está en pantalla (y): se
// mira la profundidad de la escena por el píxel de q y se compara con la de q a lo largo de ese mismo rayo.
float2 VolTapaLampara(float3 q, float alcance)
{
    float4 cs = mul(_VolVP, float4(q, 1.0));
    if (cs.w <= 1e-5) return float2(0.0, 0.0);      // detrás de la cámara (perspectiva)
    float2 ndc = cs.xy / cs.w;
    #if UNITY_UV_STARTS_AT_TOP
        ndc.y = -ndc.y;
    #endif
    float2 uv = ndc * 0.5 + 0.5;
    if (any(uv < 0.0) || any(uv > 1.0)) return float2(0.0, 0.0);
    // Los cuatro píxeles de alrededor con pesos bilineales: el canto de un objeto entra y sale sin saltos de píxel.
    float2 s = uv * _VolTamano.xy - 0.5;
    int2 b = int2(floor(s));
    float2 f = s - float2(b);
    float tapa = 0.0;
    [unroll]
    for (int k = 0; k < 4; k++)
    {
        int2 o = int2(k & 1, k >> 1);
        int2 px = clamp(b + o, int2(0, 0), int2(_VolTamano.xy) - 1);
        float3 origen, dir;
        float tEscena;
        VolRayo((float2(px) + 0.5) / _VolTamano.xy, LoadSceneDepth(uint2(px)), origen, dir, tEscena);
        float delante = dot(q - origen, dir) - tEscena;   // > 0: la superficie está entre la cámara y q
        float peso = (o.x == 1 ? f.x : 1.0 - f.x) * (o.y == 1 ? f.y : 1.0 - f.y);
        tapa += peso * smoothstep(kVolMargen.x, kVolMargen.y, delante) * (1.0 - smoothstep(alcance * 0.8, alcance, delante));
    }
    float2 borde = min(uv, 1.0 - uv) * _VolTamano.xy;
    return float2(tapa, smoothstep(0.0, 2.0, min(borde.x, borde.y)));
}

// Visibilidad de una lámpara (pasada «Lamparas», una vez por luz y fotograma): 256 puntos en espiral dentro de un disco
// de 1,4 núcleos alrededor de ella, perpendicular a la mirada. Una pared delante los tapa todos; un poste fino, unos
// pocos; el peso de cada punto es menor del 0,6 %. El disco usa siempre las mismas posiciones al moverse la cámara.
// x = fracción visible, y = fracción que no se sabe (fuera de la pantalla o detrás de la cámara).
float2 VolVisibilidadLampara(float4 luz, int grupo)
{
    float4 cs = mul(_VolVP, float4(luz.xyz, 1.0));
    if (cs.w <= 1e-5) return float2(0.0, 1.0 / kVolGruposLampara);
    float3 cerca = ComputeWorldSpacePosition(ComputeNormalizedDeviceCoordinatesWithZ(luz.xyz, _VolVP).xy,
        UNITY_NEAR_CLIP_VALUE, _VolInvVP);
    float3 dir = normalize(luz.xyz - cerca);
    float3 der = normalize(cross(abs(dir.y) < 0.99 ? float3(0.0, 1.0, 0.0) : float3(1.0, 0.0, 0.0), dir));
    float3 arr = cross(dir, der);
    float radio = 1.4 * sqrt(_VolHalo.z);
    float visible = 0.0, fuera = 0.0;
    [loop]
    for (int k = grupo; k < kVolMuestrasLampara; k += kVolGruposLampara)
    {
        float r = sqrt((k + 0.5) / kVolMuestrasLampara);
        float s, c;
        sincos(k * 2.39996323, s, c);
        float peso = 1.0 - 0.6 * r * r;
        float2 tapa = VolTapaLampara(luz.xyz + (der * c + arr * s) * (r * radio), luz.w);
        visible += peso * tapa.y * (1.0 - tapa.x);
        fuera += peso * (1.0 - tapa.y);
    }
    // El peso 1 − 0,6 r² tiene media 0,7 en los 256 radios estratificados.
    // La suma de las dieciséis filas da las fracciones visible y fuera de pantalla.
    return float2(visible, fuera) / (kVolMuestrasLampara * 0.7);
}

// Normal de la escena (hacia la cámara) en un píxel completo, con los dos vecinos de profundidad más parecida.
float3 VolNormal(int2 px, float3 superficie, float3 dirRayo)
{
    float3 ejes[2];
    [unroll]
    for (int e = 0; e < 2; e++)
    {
        int2 paso = e == 0 ? int2(1, 0) : int2(0, 1);
        float3 v[2];
        [unroll]
        for (int l = 0; l < 2; l++)
        {
            int2 q = clamp(px + paso * (l * 2 - 1), int2(0, 0), int2(_VolTamano.xy) - 1);
            float3 o, d;
            float t;
            VolRayo((float2(q) + 0.5) / _VolTamano.xy, LoadSceneDepth(uint2(q)), o, d, t);
            v[l] = o + d * t - superficie;
        }
        ejes[e] = dot(v[0], v[0]) < dot(v[1], v[1]) && dot(v[0], v[0]) > 1e-10 ? -v[0] : v[1];
    }
    float3 n = cross(ejes[0], ejes[1]);
    n /= max(length(n), 1e-8);
    return dot(n, dirRayo) > 0.0 ? -n : n;
}

// Halo de las luces locales, sin pasos: integral exacta a lo largo del rayo de un núcleo
// 1/(d² + c²) - 1/(R² + c²) que vale 0 en el alcance R de la luz. El tramo acaba en la superficie de la escena (no
// suma el aire de detrás de una pared) y se multiplica por la visibilidad de la lámpara (_VolVisTex): el aire de
// delante de una pared no recibe la luz de un farol que está detrás. De una lámpara fuera de la pantalla no se sabe quién
// la tapa: se apaga donde queda detrás del plano de la superficie que cierra el rayo.
float3 VolHalos(float3 origen, float3 dir, float tFin, float tEscena, int2 completo)
{
    float3 superficie = origen + dir * tEscena;
    float3 normal = 0.0;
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
        // Intersección del rayo con el cono exterior del foco. t=0 es el punto más próximo a la lámpara.
        // Además del cono cuadrático, se exige que la muestra esté delante del cristal.
        float4 eje = _VolLucesDir[i];
        if (eje.w >= 0.0)
        {
            float avance = dot(dir, eje.xyz);
            float altura = dot(dir * tp - hacia, eje.xyz);
            if (avance > 1e-5) a = max(a, -altura / avance);
            else if (avance < -1e-5) b = min(b, -altura / avance);
            else if (altura <= 0.0) continue;
            float cos2 = eje.w * eje.w;
            float A = avance * avance - cos2, B = altura * avance, C = altura * altura - cos2 * h2;
            if (abs(A) < 1e-5)
            {
                if (B > 1e-6) a = max(a, -C / (2.0 * B));
                else if (B < -1e-6) b = min(b, -C / (2.0 * B));
                else if (C < 0.0) continue;
            }
            else
            {
                float discriminante = B * B - A * C;
                if (discriminante < 0.0) { if (A < 0.0) continue; }
                else
                {
                    float centro = -B / A, mitadCono = sqrt(discriminante) / abs(A);
                    if (A < 0.0) { a = max(a, centro - mitadCono); b = min(b, centro + mitadCono); }
                    else if (avance > 0.0) a = max(a, centro + mitadCono);
                    else b = min(b, centro - mitadCono);
                }
            }
        }
        if (b <= a) continue;
        float2 vis = LOAD_TEXTURE2D(_VolVisTex, int2(i, 0)).rg;
        float visible = vis.x;
        if (vis.y > 1e-3)
        {
            if (dot(normal, normal) < 0.5) normal = VolNormal(completo, superficie, dir);
            visible += vis.y * smoothstep(-0.5, -0.1, dot(normal, luz.xyz - superficie));
        }
        if (visible <= 1e-3) continue;
        float hc = sqrt(h2 + nucleo2);
        float integral = (atan(b / hc) - atan(a / hc)) / hc - (b - a) / (r2 + nucleo2);
        float densidad = max(VolDensidadAltura(luz.y) + VolDensidadBaja(luz.y), _VolHalo.y);
        suma += _VolLucesColor[i].rgb * (max(integral, 0.0) * densidad * visible);
    }
    return suma * _VolHalo.x;
}

// Bruma baja (río, hondonadas): capa fina pegada al suelo, sin pasos. El espesor óptico a lo largo del rayo es
// exacto para una densidad exponencial con la altura; la luz que recibe se toma en dos puntos (el más bajo del
// tramo, donde es más densa, y el medio) con la sombra del sol, así que sobre el suelo en sombra la bruma también
// está a la sombra y la escena no pierde contraste. Los jirones, con el ruido en el punto más bajo.
// Suma a «luz» y «transmitancia» lo que hay delante de la superficie, como si la capa fuese lo último del rayo.
void VolBrumaBaja(float3 origen, float3 dir, float tEscena, float3 sol, float3 cielo, inout float3 luz, inout float transmitancia)
{
    float tA = 0.0;
    float tB = min(tEscena, _VolPasos.w);
    float techo = _VolBaja.w;
    if (abs(dir.y) > 1e-5)
    {
        float tTecho = (techo - origen.y) / dir.y;
        if (dir.y < 0.0) tA = max(tA, tTecho);
        else tB = min(tB, tTecho);
    }
    else if (origen.y > techo)
    {
        tB = 0.0;
    }
    float largo = tB - tA;
    if (largo <= 1e-3) return;

    float yA = (origen.y + dir.y * tA - _VolBaja.y) * _VolBaja.z;
    float yB = (origen.y + dir.y * tB - _VolBaja.y) * _VolBaja.z;
    float bajo = min(yA, yB);
    float alto = max(yA, yB);
    float tramoConstante = saturate(-bajo / max(alto - bajo, 1e-5));
    float u = max(bajo, 0.0);
    float k = max(alto, 0.0) - u;
    float mediaExponencial = exp(-u) * (k < 1e-3 ? 1.0 - 0.5 * k : (1.0 - exp(-k)) / k);
    float mediaDensidad = lerp(mediaExponencial, 1.0, tramoConstante);
    // Si el rayo es casi horizontal, ninguno de sus extremos concentra la bruma. Pasamos
    // continuamente por el centro del tramo para que el ruido y la sombra coincidan en el horizonte.
    float desnivel = max(yA, 0.0) - max(yB, 0.0);
    float pesoFinal = smoothstep(-1.0, 1.0, desnivel);
    float tBajo = lerp(tA, tB - min(0.2, 0.5 * largo), pesoFinal);
    float3 pBajo = origen + dir * tBajo;
    float3 pMedio = origen + dir * (0.5 * (tA + tB));
    float tau = _VolBaja.x * largo * mediaDensidad * VolRuidoFactor(pBajo);
    float3 fuente;
    if (_VolBrumaDifusa > 0.5)
    {
        // Cerca del agua predomina la luz difusa. Dar más peso a una sola muestra de sombra dibujaba
        // franjas duras sobre la corriente. Cinco muestras del entorno conservan la sombra de las orillas.
        float radio = 0.60 + 0.5 / _VolBaja.z;
        float3 desplazamiento = float3(radio, 0.0, radio * 0.45);
        float3 cruzado = float3(-desplazamiento.z, 0.0, desplazamiento.x);
        float visible = 0.2 * (VolSolVisible(pMedio) + VolSolVisible(pBajo + desplazamiento)
            + VolSolVisible(pBajo - desplazamiento) + VolSolVisible(pBajo + cruzado) + VolSolVisible(pBajo - cruzado));
        fuente = sol * (0.10 + 0.14 * visible) + cielo * lerp(0.35, 1.0, visible);
    }
    else
    {
        float visible = VolSolVisible(pBajo) * 0.65 + VolSolVisible(pMedio) * 0.35;
        fuente = sol * visible + cielo * lerp(_VolCielo.w, 1.0, visible);
    }
    float tBaja = exp(-tau);
    luz += transmitancia * fuente * (1.0 - tBaja);
    transmitancia *= tBaja;
}

// Integra la bruma a lo largo de un rayo. Devuelve la luz recogida (rgb) y la transmitancia (a).
float4 VolIntegra(float3 origen, float3 dir, float tEscena, uint2 pixel, int2 completo)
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
    float3 sol = _VolSol.rgb * VolFase(dot(dir, _VolSolDir.xyz), _VolSol.w);
    float3 cielo = _VolCielo.rgb;
    if (largo > 1e-3 && _VolCapa.x > 0.0)
    {
        int pasos = (int)_VolPasos.x;
        float dt = largo * _VolPasos.y;
        float tramado = VolTramado(pixel);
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
    }
    if (_VolBaja.x > 0.0) VolBrumaBaja(origen, dir, tEscena, sol, cielo, luz, transmitancia);
    // Lo jugable se sigue leyendo: la bruma no tapa más que la opacidad máxima.
    float opacidad = 1.0 - transmitancia;
    if (opacidad > _VolRuido.w)
    {
        luz *= _VolRuido.w / opacidad;
        transmitancia = 1.0 - _VolRuido.w;
    }

    luz += VolHalos(origen, dir, min(tEscena, _VolPasos.w), tEscena, completo) * lerp(1.0, transmitancia, 0.5);
    return float4(luz, transmitancia);
}

#endif
