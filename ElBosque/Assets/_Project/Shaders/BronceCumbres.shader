// Bronce de las campanas de Cumbres. El cielo de montaña produce una banda ancha en el metal;
// la luz directa y dos reflejos de las laderas modelan el labio y el perfil al rodearlo.
Shader "ElBosque/Cumbres/Bronce de campana"
{
    Properties
    {
        _BaseColor ("Color", Color) = (1, 1, 1, 1)
        _Fundicion ("Contraste de las campanas fundidas",Range(0,1))=0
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
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "Bronce"
            Tags { "LightMode"="UniversalForwardOnly" }
            Cull [_Cull]
            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            half _Fundicion;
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
        CBUFFER_END
            struct A {float4 vertex:POSITION; half3 normal:NORMAL;};
            struct V {float4 clip:SV_POSITION; float3 world:TEXCOORD0; half3 normal:TEXCOORD1; float altura:TEXCOORD2; half fog:TEXCOORD3;};
            V Vert(A v)
            {
                V o; o.world=TransformObjectToWorld(v.vertex.xyz);o.clip=TransformWorldToHClip(o.world);
                o.normal=TransformObjectToWorldNormal(v.normal);o.altura=v.vertex.y;
                o.fog=ComputeFogFactor(o.clip.z);return o;
            }
            half4 Frag(V i):SV_Target
            {
                half3 n=normalize(i.normal),v=GetWorldSpaceNormalizeViewDir(i.world);
                half3 r=reflect(-v,n);
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    Light l=GetMainLight(ComputeScreenPos(TransformWorldToHClip(i.world)));
                #else
                    Light l=GetMainLight(TransformWorldToShadowCoord(i.world));
                #endif
                half luz=smoothstep(-.43h,.78h,dot(n,l.direction));
                half vis=lerp(.20h,1.0h,l.shadowAttenuation);
                half3 base=_BaseColor.rgb;
                half3 refuerzo=lerp(base,half3(1,.80,.45),.61h);
                half3 color=base*(.31h+(.16h+.46h*luz)*vis)*l.color;
                // Horizonte ocre, pinar y claro de cielo azul grisáceo. Son lóbulos en una dirección
                // mundial, de manera que la pintura del metal acompaña a la cámara real.
                half cielo=smoothstep(-.17h,.74h,r.y);
                half horizonte=1.0h-smoothstep(.035h,.36h,abs(r.y-.17h));
                half ventana=dot(r,normalize(half3(-.73h,.32h,-.61h)));
                half claro=smoothstep(.72h,.985h,ventana);
                half flanco=smoothstep(.85h,.995h,dot(r,normalize(half3(.84h,.23h,.51h))));
                half3 sol=pow(saturate(dot(normalize(l.direction+v),n)),28.h)*l.color;
                half lomo=1-saturate(dot(n,v)); lomo=lomo*lomo;
                color+=base*cielo*half3(.19,.20,.28)+refuerzo*(.08h*horizonte+.51h*claro+.18h*flanco+.08h*lomo);
                color+=refuerzo*sol*.58h*vis;
                // En un vaso torneado los dos reflejos verticales recorren la falda
                // y se doblan en cada moldura. Se orientan respecto al cielo, no a la cámara.
                half bandaX=dot(r,normalize(half3(-.12h,.14h,-.98h)));
                half reflejo=smoothstep(.39h,.93h,bandaX);
                half vetaDeSol=smoothstep(.89h,.988h,bandaX);
                half perfil=saturate(dot(n,v)); 
                half sombraFlanco=smoothstep(.02h,.83h,perfil);
                half3 cobre=base*(half3(.26h,.17h,.095h)+
                      half3(.43h,.36h,.21h)*(luz*.43h+sombraFlanco*.57h));
                half3 fundicion=cobre+reflejo*half3(.32h,.147h,.033h)+
                    vetaDeSol*half3(.87h,.58h,.19h)*(.72h+.28h*vis);
                fundicion+=refuerzo*sol*.60h*vis + flanco*half3(.22h,.124h,.044h);
                color=lerp(color,fundicion,_Fundicion);
                // El torno deja un punteado radial sobre la fundición, filtrado por ancho de píxel.
                float vuelta=i.altura*132.0;
                half torno=sin(vuelta)*saturate(1.0-fwidth(vuelta)*.34)*.013h;
                color=color*(1.0h+torno)+_EmissionColor.rgb;
                return half4(MixFog(color,i.fog),1);
            }
            ENDHLSL
        }
        UsePass "ElBosque/Dibujo/ShadowCaster"
        UsePass "ElBosque/Dibujo/DepthOnly"
        UsePass "ElBosque/Dibujo/DepthNormals"
    }
}
