Shader "Hidden/ElBosque/DibujoFantasma"
{
    Properties
    {
        _GhostOpacity ("Opacidad", Range(0, 1)) = 0.3
        [HideInInspector] _EsPersonaje ("Personaje", Float) = 0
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
        // Hojas, pétalos y telas del Jardín Último: láminas de una cara que se ven por los dos lados.
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Caras que se descartan", Float) = 2
    }

    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        HLSLINCLUDE
        #include "DibujoComun.hlsl"
        ENDHLSL

        UsePass "ElBosque/Dibujo/SHADOWCASTER"
        Pass
        {
            Name "Profundidad fantasma"
            Tags { "LightMode"="ElBosqueGhostDepth" }
            Cull [_Cull]
            ColorMask R
            ZWrite On
            ZTest LEqual
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            float4 Vert(float4 p : POSITION) : SV_POSITION { return TransformWorldToHClip(WindyWorld(p.xyz)); }
            float Frag(float4 p : SV_POSITION) : SV_Target
            {
                float fondo = LoadSceneDepth(uint2(p.xy));
                #if UNITY_REVERSED_Z
                clip(p.z - fondo);
                #else
                clip(fondo - p.z);
                #endif
                float raw = p.z;
                if (unity_OrthoParams.w < 0.5) return LinearEyeDepth(raw, _ZBufferParams);
                #if UNITY_REVERSED_Z
                raw = 1.0 - raw;
                #endif
                return lerp(_ProjectionParams.y, _ProjectionParams.z, raw);
            }
            ENDHLSL
        }
        Pass
        {
            Name "Color fantasma"
            Tags { "LightMode"="ElBosqueGhostColor" }
            Cull [_Cull]
            ZWrite Off
            ZTest Equal
            Blend SrcAlpha OneMinusSrcAlpha, Zero One
            Stencil { Ref 1 Comp NotEqual Pass Replace }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _LIGHT_COOKIES
            #pragma multi_compile_fog
            #define ELBOSQUE_FANTASMA 1
            #include "DibujoColor.hlsl"
            ENDHLSL
        }
    }
}
