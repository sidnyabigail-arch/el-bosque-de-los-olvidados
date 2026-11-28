// Hilos de luz del Corazón Blanco: los hilos dorados de la campana de Nara al pretil y las estelas moradas que
// serpentean entre los troncos del bosque. Se dibujan con un LineRenderer orientado a quien mira (alineación
// View), en modo Tile: la u corre en metros a lo largo del hilo y la v cruza la cinta de 0 a 1.
// Aditivo: un núcleo fino y claro, un halo que cae hacia los bordes de la cinta y unas cuentas de luz que
// avanzan a lo largo del hilo (las «chispas» de los hilos y los «puntos de luz» de las estelas de la pintura).
// El color del vértice (degradado del LineRenderer) apaga las puntas. Con _Metric, el núcleo y el halo se miden en metros
// (con un mínimo en píxeles): un hilo fino sigue siendo fino visto a medio metro, en vez de llenar media pantalla.
Shader "ElBosque/Corazon/Hilo"
{
    Properties
    {
        [HDR] _Color ("Color", Color) = (1, 0.75, 0.35, 1)
        _Core ("Ancho del núcleo (parte de la cinta)", Range(0.02, 1)) = 0.25
        _CoreBoost ("Brillo del núcleo", Range(0, 4)) = 1.4
        _Power ("Caída del halo", Range(0.5, 6)) = 2
        _HaloAmount ("Brillo del halo", Range(0, 2)) = 0.5
        _BeadSpacing ("Separación de las cuentas (m)", Float) = 0.6
        _BeadSize ("Largo de cada cuenta (parte de la separación)", Range(0.01, 0.5)) = 0.12
        _BeadSpeed ("Avance de las cuentas (m/s)", Float) = 0.25
        _BeadBoost ("Brillo de las cuentas", Range(0, 6)) = 2
        _Shimmer ("Vaivén del brillo", Range(0, 1)) = 0.25
        // Perfil en metros (los hilos dorados): el núcleo y el halo miden lo mismo de cerca y de lejos, con un mínimo en píxeles
        // para que de lejos sigan leyéndose; con 0, el perfil va en partes de la cinta (las estelas, de ancho variable).
        [Toggle] _Metric ("Perfil en metros", Float) = 0
        _HalfWidth ("Medio ancho de la cinta (m)", Float) = 0.08
        _CoreRadius ("Radio del núcleo (m)", Float) = 0.012
        _HaloRadius ("Radio del halo (m)", Float) = 0.03
        _MinCorePx ("Radio mínimo del núcleo (px)", Float) = 0.8
        _MinHaloPx ("Radio mínimo del halo (px)", Float) = 2.5
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent+10" "IgnoreProjector" = "True" }

        Pass
        {
            Name "Hilo"
            Tags { "LightMode" = "UniversalForward" }
            Blend One One
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                half _Core;
                half _CoreBoost;
                half _Power;
                half _HaloAmount;
                float _BeadSpacing;
                half _BeadSize;
                float _BeadSpeed;
                half _BeadBoost;
                half _Shimmer;
                half _Metric;
                float _HalfWidth;
                float _CoreRadius;
                float _HaloRadius;
                float _MinCorePx;
                float _MinHaloPx;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half4 color : COLOR;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.uv = input.uv;
                output.color = input.color;
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                // 0 en el eje de la cinta, 1 en su borde.
                half across = saturate(abs(input.uv.y - 0.5h) * 2.0h);
                half halo = pow(1.0h - across, _Power) * _HaloAmount;
                half core = smoothstep(_Core, 0.0h, across) * _CoreBoost;
                if (_Metric > 0.5h)
                {
                    // Metros por píxel a lo ancho de la cinta (la v la cruza de 0 a 1 en dos medios anchos) y distancia al eje.
                    float mpp = max(fwidth(input.uv.y) * 2.0 * _HalfWidth, 1e-5);
                    float dist = across * _HalfWidth;
                    float coreR = max(_CoreRadius, _MinCorePx * mpp);
                    float haloR = max(_HaloRadius, _MinHaloPx * mpp);
                    // De lejos, el mínimo en píxeles ensancha el núcleo: se apaga en proporción para no engordar la línea.
                    float c = saturate(1.0 - dist / coreR);
                    core = (half)(c * c * (3.0 - 2.0 * c) * _CoreBoost * sqrt(_CoreRadius / coreR));
                    halo = (half)(exp(-2.2 * dist / haloR) * _HaloAmount * saturate((1.0 - across) * 4.0));
                }

                // Cuentas que avanzan a lo largo del hilo (u en metros).
                float s = input.uv.x / max(_BeadSpacing, 0.01) - _Time.y * _BeadSpeed / max(_BeadSpacing, 0.01);
                half d = abs(frac(s) - 0.5h) * 2.0h;               // 1 en el centro de una cuenta
                half bead = smoothstep(1.0h - _BeadSize * 2.0h, 1.0h, d);
                bead *= (_Metric > 0.5h ? saturate(core / max(_CoreBoost, 0.01h)) : smoothstep(0.75h, 0.0h, across)) * _BeadBoost;

                // Vaivén lento del brillo a lo largo del hilo, para que no se vea quieto.
                half shimmer = 1.0h + _Shimmer * sin(input.uv.x * 2.3 + _Time.y * 1.7);

                half glow = (halo + core) * shimmer + bead;
                return half4(_Color.rgb * input.color.rgb * glow * input.color.a, 0);
            }
            ENDHLSL
        }
    }
}
