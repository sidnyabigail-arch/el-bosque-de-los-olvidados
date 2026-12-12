#ifndef ELBOSQUE_DIBUJO_COMUN
#define ELBOSQUE_DIBUJO_COMUN
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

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
            half _EscarchaFloral;
            half _PerfilDeNieve;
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
            half _EsPersonaje;
        CBUFFER_END

        // El viento sopla del suroeste al noreste.
        static const float2 WindDirection = float2(0.8, 0.6);

        // Viento: cuánto se aparta un vértice, en metros del mundo (no crece con la escala del objeto). La
        // altura y el radio se miden en el espacio del objeto, así el reparto sigue igual en árboles grandes
        // y pequeños; por encima del techo o fuera del radio no se mueve nada (jardineras de las fachadas,
        // libros y emblemas que comparten material con las flores). Una ráfaga larga cruza el mundo a favor
        // del viento y mueve cada objeto entero; encima, un vaivén propio y un temblor de hojas por vértice.
        float PesoDelViento(float3 positionOS)
        {
            float rise = saturate((positionOS.y - _WindStart) / max(_WindHeight - _WindStart, 0.001));
            float weight = rise * rise * (3.0 - 2.0 * rise);
            weight *= 1.0 - smoothstep(_WindCeiling - 0.15, _WindCeiling, positionOS.y);
            weight *= 1.0 - smoothstep(_WindRadius - 0.15, _WindRadius, length(positionOS.xz));

            return weight;
        }

        float3 WindOffset(float3 positionOS, float3 positionWS)
        {
            if (_WindStrength <= 0.0) return 0;
            float weight = PesoDelViento(positionOS);
            float t = _Time.y;
            float4x4 m = GetObjectToWorldMatrix();
            float2 origin = float2(m._m03, m._m23);
            float along = dot(origin, WindDirection);
            // Ráfaga de unos 19 m que avanza a 4,5 m/s, dentro de una marejada lenta de 70 m.
            float gust = 0.5 + 0.5 * sin(along * 0.33 - t * 1.5);
            float swell = 0.5 + 0.5 * sin(along * 0.09 - t * 0.45 + 1.7);
            float sway = (0.2 + 0.8 * gust) * (0.5 + 0.5 * swell);
            float bob = sin(t * 2.4 + dot(origin, float2(1.3, 0.7)));
            float3 flutter = sin(dot(positionWS, float3(2.7, 1.9, 3.1)) + t * float3(5.3, 4.1, 6.2) + float3(0.0, 1.9, 3.7));

            float3 offset = float3(WindDirection.x, 0.0, WindDirection.y) * (sway + 0.12 * bob);
            offset += flutter * float3(0.2, 0.08, 0.2) * (0.4 + 0.6 * gust);
            return offset * (_WindStrength * weight);
        }

        // Posición en el mundo ya mecida por el viento.
        float3 WindyWorld(float3 positionOS)
        {
            float3 positionWS = TransformObjectToWorld(positionOS);
            return positionWS + WindOffset(positionOS, positionWS);
        }
#endif
