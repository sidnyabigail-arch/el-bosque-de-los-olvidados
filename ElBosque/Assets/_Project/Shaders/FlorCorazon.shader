// Flores de la copa del árbol del Corazón Blanco: el sombreado de Dibujo.shader (sus pases de color, sombras y
// profundidad, tal cual con UsePass) y un pase de normales propio que escribe la profundidad y una normal NULA.
// Por qué: cada almohadilla son dos capas de hojas en estrella sueltas, con huecos, y un faldón colgando: vista desde
// el norte o desde debajo de la copa, cada hoja tiene otras a menos de 0,35 m por delante y por detrás. La oclusión
// ambiental de pantalla (SSAO de PC_Renderer, «después de lo opaco», intensidad 1,2 y radio 0,35, la de todas las
// regiones) lo toma como rincones y deja las almohadillas casi negras y moteadas (medido el 2026-11-25: las mismas
// vistas sin SSAO salen en su lila y su dorado; volver la normal hacia quien mira no bastaba). La SSAO de URP pesa
// cada muestra por dot(muestra, normal): con la normal a cero, la oclusión de estos píxeles es cero. La profundidad
// sí se escribe, así que el contorno de pantalla (Bordes.shader) sigue perfilando la copa y sus hojas siguen tapando
// a lo de detrás. En la pintura las almohadillas no tienen esa suciedad: su sombra es lila, y va en el color.
Shader "ElBosque/Corazon/Flor"
{
    Properties
    {
        _BaseColor ("Color", Color) = (1, 1, 1, 1)
        _BaseMap ("Textura", 2D) = "white" {}
        _MapScale ("Repeticiones por metro", Float) = 1
        [Toggle] _MapObjectSpace ("Textura pegada al objeto (piezas que se mueven)", Float) = 0
        [Toggle] _TileShuffle ("Romper la repetición (suelos sin juntas)", Float) = 0
        _ShadeColor ("Tono de la sombra", Color) = (0.55, 0.5, 0.68, 1)
        _ShadeThreshold ("Centro del paso a la sombra", Range(-1, 1)) = 0.05
        _LightWrap ("Rampa entre sombra y luz", Range(0, 1)) = 0.45
        _ShadeSoftness ("Suavidad extra de la rampa", Range(0, 0.5)) = 0.015
        _HighlightBoost ("Luz en las caras de frente al sol", Range(0, 0.5)) = 0
        _PatchStrength ("Manchas grandes (hierba)", Range(0, 1)) = 0
        _PatchDark ("Tinte de la mancha oscura", Color) = (0.8, 0.9, 0.82, 1)
        _PatchLight ("Tinte de la mancha clara", Color) = (1.12, 1.07, 0.8, 1)
        [HDR] _EmissionColor ("Emisión", Color) = (0, 0, 0, 0)
        _WindStrength ("Viento: balanceo (m del mundo)", Float) = 0
        _WindStart ("Viento: altura donde empieza (objeto)", Float) = 0
        _WindHeight ("Viento: altura del balanceo pleno (objeto)", Float) = 1
        _WindCeiling ("Viento: altura donde deja de mover (objeto)", Float) = 1000
        _WindRadius ("Viento: radio desde el pie (objeto)", Float) = 1000
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Caras que se descartan", Float) = 0
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }

        UsePass "ElBosque/Dibujo/DIBUJO"
        UsePass "ElBosque/Dibujo/SHADOWCASTER"
        UsePass "ElBosque/Dibujo/DEPTHONLY"

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }
            ZWrite On
            Cull [_Cull]

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            // El mismo bloque de material que Dibujo.shader (así el SRP Batcher junta los pases).
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float _MapScale;
                float _MapObjectSpace;
                float _TileShuffle;
                half4 _ShadeColor;
                half _ShadeThreshold;
                half _LightWrap;
                half _ShadeSoftness;
                half _HighlightBoost;
                half _PatchStrength;
                half4 _PatchDark;
                half4 _PatchLight;
                half4 _EmissionColor;
                float _WindStrength;
                float _WindStart;
                float _WindHeight;
                float _WindCeiling;
                float _WindRadius;
                float _GhostOpacity;
            CBUFFER_END

            // El viento de Dibujo.shader, copiado tal cual: las normales tienen que caer donde caen las hojas mecidas.
            static const float2 WindDirection = float2(0.8, 0.6);

            float3 WindOffset(float3 positionOS, float3 positionWS)
            {
                if (_WindStrength <= 0.0) return 0;
                float rise = saturate((positionOS.y - _WindStart) / max(_WindHeight - _WindStart, 0.001));
                float weight = rise * rise * (3.0 - 2.0 * rise);
                weight *= 1.0 - smoothstep(_WindCeiling - 0.15, _WindCeiling, positionOS.y);
                weight *= 1.0 - smoothstep(_WindRadius - 0.15, _WindRadius, length(positionOS.xz));

                float t = _Time.y;
                float4x4 m = GetObjectToWorldMatrix();
                float2 origin = float2(m._m03, m._m23);
                float along = dot(origin, WindDirection);
                float gust = 0.5 + 0.5 * sin(along * 0.33 - t * 1.5);
                float swell = 0.5 + 0.5 * sin(along * 0.09 - t * 0.45 + 1.7);
                float sway = (0.2 + 0.8 * gust) * (0.5 + 0.5 * swell);
                float bob = sin(t * 2.4 + dot(origin, float2(1.3, 0.7)));
                float3 flutter = sin(dot(positionWS, float3(2.7, 1.9, 3.1)) + t * float3(5.3, 4.1, 6.2) + float3(0.0, 1.9, 3.7));

                float3 offset = float3(WindDirection.x, 0.0, WindDirection.y) * (sway + 0.12 * bob);
                offset += flutter * float3(0.2, 0.08, 0.2) * (0.4 + 0.6 * gust);
                return offset * (_WindStrength * weight);
            }

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 normalWS : TEXCOORD0;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                float3 positionWS = TransformObjectToWorld(input.positionOS.xyz);
                positionWS += WindOffset(input.positionOS.xyz, positionWS);
                output.positionCS = TransformWorldToHClip(positionWS);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                return output;
            }

            // Normal nula: la SSAO no oscurece la copa (ver arriba). La profundidad la escribe el rasterizador.
            half4 Frag(Varyings input) : SV_Target
            {
                return half4(0, 0, 0, 0);
            }
            ENDHLSL
        }
    }
}
