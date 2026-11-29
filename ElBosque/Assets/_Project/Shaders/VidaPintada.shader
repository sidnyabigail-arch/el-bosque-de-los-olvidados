Shader "ElBosque/Vida pintada"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+3" "RenderType"="Transparent" }
        Pass
        {
            Name "Vida"
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            Cull Off ZWrite Off ZTest LEqual
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Luz/LuzComun.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float4 _VidaEstado; // Reloj escalado, densidad, noche, amplitud de aleteo.
                float4 _VidaGato;
                float4 _VidaFarol; // Farol encendido, casa de Pip presente.
            CBUFFER_END

            // Coincide con VidaAmbiental.Especie.
            #define MARIPOSA 0
            #define POLEN 1
            #define LUCIERNAGA 2
            #define POLILLA 3
            #define HUMO 4
            #define LIBELULA 5
            #define FATUO 6
            #define ESPORA 7
            #define GOTA 8
            #define PEZ 9
            #define BURBUJA 10
            #define AVE 11
            #define PETALO 12

            struct Atributos
            {
                float3 centro : POSITION;
                float2 uv : TEXCOORD0;
                float4 figura : TEXCOORD1; // Especie, semilla, orden para densidad, horario.
                float2 escala : TEXCOORD2; // Tamaño y desfase dentro del grupo.
            };
            struct Interpolados
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float4 aspecto : TEXCOORD1; // Especie, semilla, opacidad y fase.
                float3 mundo : TEXCOORD2;
                float niebla : TEXCOORD3;
            };

            Interpolados Vert(Atributos i)
            {
                Interpolados o;
                int especie = (int)i.figura.x;
                float sem = i.figura.y, t = _VidaEstado.x, fase = 6.28318 * sem;
                float3 p = TransformObjectToWorld(i.centro);
                float2 esquina = 2 * i.uv - 1;
                float2 forma = esquina * i.escala.x;
                float alpha = i.figura.z <= _VidaEstado.y ? 1 : 0;
                int horario = (int)i.figura.w;
                if (horario == 1) alpha *= 1 - _VidaEstado.z;
                if (horario == 2 || horario == 3) alpha *= _VidaEstado.z;
                if (horario == 3) alpha *= _VidaFarol.x;
                if (horario == 4) alpha *= _VidaFarol.y;
                float3 der = UNITY_MATRIX_V[0].xyz;
                float3 arriba = UNITY_MATRIX_V[1].xyz;
                if (especie == MARIPOSA || especie == POLILLA || especie == LIBELULA)
                {
                    float vuelta = t * (especie == POLILLA ? 1.85 : 0.82) + fase;
                    float radio = especie == POLILLA ? 0.34 : 0.62;
                    p += float3(cos(vuelta) * radio, sin(2.2 * vuelta) * 0.15, sin(vuelta * 1.17) * radio);
                    if (especie == MARIPOSA)
                    {
                        float2 alGato = p.xz - _VidaGato.xz;
                        float d = length(alGato);
                        float huida = 1 - smoothstep(0.2, 2.1, distance(p, _VidaGato.xyz));
                        p.xz += alGato / max(d, 0.07) * huida * 1.04;
                        p.y += huida * 0.53;
                    }
                    float ala = 0.68 + 0.32 * cos(t * (especie == POLILLA ? 13 : 9) + fase * 3);
                    forma.x *= lerp(0.86, ala, _VidaEstado.w);
                    forma.y += abs(forma.x) * (1 - ala) * 0.5;
                    forma.y += forma.x * (0.26 * sin(vuelta) + 0.18 * sin(fase));
                }
                else if (especie == HUMO || especie == GOTA || especie == BURBUJA || especie == PETALO)
                {
                    float ciclo = frac(t * (especie == GOTA ? 0.7 : especie == HUMO ? 0.185 : 0.29) + i.escala.y);
                    alpha *= smoothstep(0, 0.14, ciclo) * (1 - smoothstep(0.73, 1, ciclo));
                    if (especie == HUMO)
                    {
                        p += float3(0.59 * ciclo * ciclo, ciclo * 2.05, 0.36 * ciclo * ciclo);
                        p.x += 0.1 * sin(fase + ciclo * 6) * ciclo;
                        forma *= 0.32 + 0.95 * ciclo;
                        alpha *= 0.36;
                    }
                    else if (especie == GOTA) { p.y += 1.6 * (1 - ciclo * ciclo); forma *= float2(0.34, 1); }
                    else if (especie == BURBUJA) { p.y += ciclo * 0.38; p.x += sin(ciclo * 4 + fase) * 0.04; }
                    else
                    {
                        p += float3(sin(t * 0.8 + fase) * 0.22, 1.65 * (1 - ciclo), 0.36 * ciclo);
                        forma.x *= 0.48 + 0.5 * abs(sin(t + fase));
                        forma.y += forma.x * 0.65 * sin(t + fase);
                    }
                }
                else if (especie == PEZ || especie == AVE)
                {
                    // Los miembros de un banco comparten el giro; el desfase individual es pequeño.
                    float a = t * (especie == AVE ? 0.29 : 0.72) + i.escala.y * 0.52;
                    if (especie == PEZ)
                    {
                        p.xz += float2(cos(a) * 0.75, sin(a) * 0.47);
                        float2 rumbo = normalize(float2(-sin(a) * 0.75, cos(a) * 0.47));
                        der = float3(rumbo.x,0,rumbo.y);
                        // La pequeña altura del lomo conserva su perfil cuando se mira el lago a pie.
                        arriba = normalize(float3(-rumbo.y,0.43,rumbo.x));
                        forma.y += 0.15 * forma.x * sin(t * 6 + fase);
                    }
                    else
                    {
                        p += float3(cos(a) * 5.5, 0.6 * sin(a) + 0.23 * sin(3*a), sin(a) * 2.9);
                        forma.y += abs(forma.x) * (0.29 * sin(t * 3.1 + fase) + 0.1);
                        forma.y += forma.x * 0.29 * cos(a);
                    }
                }
                else
                {
                    float v = especie == FATUO ? 0.43 : especie == LUCIERNAGA ? 0.85 : 0.39;
                    p += float3(sin(t * v + fase), 0.52 * sin(t * v * 0.73 + fase), cos(t * v * 1.22 + fase)) *
                         (especie == POLEN ? 0.32 : 0.44);
                    alpha *= 0.7 + 0.3 * sin(t * v * 2 + fase);
                }

                // Un grupo apagado degenera sus cuatro vértices antes del rasterizado.
                p += (forma.x * der + forma.y * arriba) * (alpha > 0 ? 1 : 0);
                o.mundo = p;
                o.pos = TransformWorldToHClip(p);
                o.niebla = ComputeFogFactor(o.pos.z);
                o.uv = esquina;
                o.aspecto = float4(i.figura.x, sem, alpha, fase);
                return o;
            }

            half Ovalo(float2 p, float2 centro, float2 radio)
            {
                return 1 - smoothstep(0.83, 1.03, length((p - centro) / radio));
            }

            half4 Frag(Interpolados i) : SV_Target
            {
                int especie = (int)i.aspecto.x;
                float2 p = i.uv, sim = float2(abs(p.x), p.y);
                half alpha = i.aspecto.z;
                half3 color = 1;
                if (especie == MARIPOSA || especie == POLILLA)
                {
                    float2 perfil = float2(sim.x, sim.y - 0.42 * sim.x);
                    half ala = max(Ovalo(perfil, float2(0.48,0.13), float2(0.46,0.47)),
                                   Ovalo(perfil, float2(0.29,-0.39), float2(0.29,0.32)));
                    half nervio = saturate(0.22 + 1.32 * ala - 0.45 * smoothstep(0.64,0.86,sim.x));
                    half lunar = Ovalo(perfil, float2(0.62,0.22), float2(0.095,0.14));
                    half cuerpo = Ovalo(p, float2(0,0.02), float2(0.085,0.53));
                    half3 anverso = especie == POLILLA ? half3(0.79,0.67,0.45) :
                        lerp(half3(0.95,0.44,0.075), half3(0.99,0.76,0.24), i.aspecto.y);
                    color = lerp(half3(0.18,0.087,0.043), anverso, nervio);
                    color = lerp(color, half3(0.98,0.88,0.61), lunar);
                    color = lerp(color, half3(0.12,0.074,0.045), cuerpo);
                    alpha *= max(ala, cuerpo);
                }
                else if (especie == LIBELULA)
                {
                    float2 perfil = float2(sim.x, sim.y - 0.33 * sim.x);
                    half alas = max(Ovalo(perfil, float2(0.45,0.01), float2(0.46,0.17)),
                                    Ovalo(perfil, float2(0.41,-0.26), float2(0.41,0.13)));
                    half tronco = Ovalo(p, float2(0,-0.08), float2(0.077,0.75));
                    color = lerp(half3(0.63,0.88,0.78), half3(0.06,0.31,0.28), tronco);
                    alpha *= max(alas * 0.64, tronco);
                }
                else if (especie == AVE)
                {
                    half ala = 1 - smoothstep(0.06,0.17, abs(p.y - (0.26 * sin(sim.x * 3.65) - 0.08)));
                    alpha *= ala * (1 - smoothstep(0.68,0.99,sim.x));
                    color = half3(0.10,0.14,0.19);
                }
                else if (especie == PEZ)
                {
                    half cola = (1 - smoothstep(0.06,0.13,abs(p.y) - 0.71 * max(0,-p.x - 0.46))) *
                                (1 - smoothstep(0.82,0.96,-p.x)) * step(p.x,-0.45);
                    half lomo = Ovalo(p, float2(0.08,0), float2(0.67,0.23));
                    color = lerp(half3(0.072,0.20,0.22), half3(0.30,0.52,0.49), smoothstep(-0.16,0.26,p.y));
                    alpha *= max(cola,lomo) * 0.79;
                }
                else if (especie == HUMO)
                {
                    float r = length(p) + 0.11 * sin(3.8*p.x + i.aspecto.w) * cos(4*p.y);
                    color = half3(0.64,0.60,0.55);
                    alpha *= 1 - smoothstep(0.22,1,r);
                }
                else if (especie == BURBUJA)
                {
                    float r = length(p);
                    half borde = (1 - smoothstep(0.07,0.23,abs(r - 0.68))) * 0.47;
                    half brillo = Ovalo(p, float2(-0.28,0.43), float2(0.16,0.10));
                    alpha *= max(borde, brillo);
                    color = half3(0.56,0.83,0.78);
                }
                else if (especie == PETALO)
                {
                    alpha *= Ovalo(float2(p.x + 0.26*p.y,p.y), 0, float2(0.55,0.89));
                    color = lerp(half3(0.83,0.52,0.65), half3(1,0.92,0.91), p.y * 0.5 + 0.5);
                }
                else
                {
                    float d = length(p);
                    half halo = (1 - smoothstep(0,1,d));
                    alpha *= saturate(halo * halo + 0.7 * (1 - smoothstep(0.12,0.33,d)));
                    color = half3(1.28,1.00,0.47);
                    if (especie == POLEN)
                    {
                        #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                        float4 coord = ComputeScreenPos(TransformWorldToHClip(i.mundo));
                        #else
                        float4 coord = TransformWorldToShadowCoord(i.mundo);
                        #endif
                        Light sol = GetMainLight(coord);
                        alpha *= smoothstep(0.15h,0.86h, sol.shadowAttenuation * ElBosqueSombraDeNubes(i.mundo));
                        color *= sol.color;
                    }
                    else if (especie == LUCIERNAGA) color = half3(1.5,1.36,0.36);
                    else if (especie == FATUO) color = half3(0.26,1.15,0.86);
                    else if (especie == ESPORA) color = half3(0.54,0.79,0.72);
                    else if (especie == GOTA) color = half3(0.57,0.77,0.91);
                }
                return half4(MixFog(color, i.niebla), saturate(alpha));
            }
            ENDHLSL
        }
    }
}
