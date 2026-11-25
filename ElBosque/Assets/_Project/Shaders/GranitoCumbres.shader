Shader "ElBosque/Cumbres/Granito con liquen"
{
    Properties
    {
        _Liquen ("Costra de liquen en umbrales y repisas", Range(0,1)) = .58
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
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "Piedra"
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
            float _Liquen;
        CBUFFER_END
            struct A {float4 vertex:POSITION; half3 normal:NORMAL;};
            struct V {float4 clip:SV_POSITION; float3 world:TEXCOORD0; half3 normal:TEXCOORD1; float altura:TEXCOORD2; half fog:TEXCOORD3;};
            V Vert(A v)
            {
                V o; o.world=TransformObjectToWorld(v.vertex.xyz);o.clip=TransformWorldToHClip(o.world);
                o.normal=TransformObjectToWorldNormal(v.normal);o.altura=v.vertex.y;
                o.fog=ComputeFogFactor(o.clip.z);return o;
            }
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            float Azar(float2 p)
            {
                float3 q=frac(p.xyx*float3(.1031,.0973,.11369));
                q+=dot(q,q.yzx+19.19);
                return frac((q.x+q.y)*q.z);
            }
            float Campo(float2 p)
            {
                float2 g=floor(p),f=frac(p);
                f=f*f*(3-2*f);
                return lerp(lerp(Azar(g),Azar(g+float2(1,0)),f.x),
                            lerp(Azar(g+float2(0,1)),Azar(g+1),f.x),f.y);
            }
            half4 Frag(V i):SV_Target
            {
                half3 n=normalize(i.normal);
                float3 p=i.world*_MapScale;
                float3 pesos=abs(n);pesos*=pesos;pesos/=max(.001,pesos.x+pesos.y+pesos.z);
                half3 pigmento=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,p.zy).rgb*pesos.x
                             +SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,p.xz).rgb*pesos.y
                             +SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,p.xy).rgb*pesos.z;
                // La patina sigue la inclinación de la esquistosidad y trepa un poco por las caras húmedas.
                // Las tres escalas se cruzan, para que las rocas contiguas no repitan franjas.
                float2 eje=i.world.xz+float2(.34*i.world.y,-.16*i.world.y);
                float manchas=Campo(eje*1.12+float2(14.6,4.3));
                float poro=Campo(eje*6.4+float2(5.1,i.world.y*.35));
                float hojas=Campo(eje*18+13.6);
                half musgo=_Liquen*smoothstep(.69,.83,.66*manchas+.22*poro+.12*hojas+.20*n.y);
                half halo=_Liquen*smoothstep(.63,.78,.67*manchas+.24*poro+.09*hojas+.17*n.y);
                half3 base=_BaseColor.rgb*lerp(half3(1,1,1),pigmento,.65);
                base*=lerp(half3(.94,.94,.99),half3(1.07,1.045,.99),manchas);
                half3 grisCalido=base*half3(1.11,1.045,.86);
                half3 costra=base*lerp(half3(.97,1.03,.58),half3(1.53,1.32,.72),poro);
                base=lerp(lerp(base,grisCalido,.70*halo),costra,musgo);
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    Light l=GetMainLight(ComputeScreenPos(TransformWorldToHClip(i.world)));
                #else
                    Light l=GetMainLight(TransformWorldToShadowCoord(i.world));
                #endif
                half hacia=smoothstep(-.54,.75,dot(n,l.direction));
                half iluminado=hacia*lerp(.13,1.,l.shadowAttenuation);
                half3 sombra=lerp(half3(.47,.49,.57),half3(.63,.67,.79),saturate(n.y+.2));
                half3 cielo=SampleSH(normalize(n*.62+half3(0,.7,0)));
                half3 color=base*(lerp(sombra,l.color,iluminado)+cielo*.31)+_EmissionColor.rgb;
                return half4(MixFog(color,i.fog),1);
            }
            ENDHLSL
        }
        UsePass "ElBosque/Dibujo/ShadowCaster"
        UsePass "ElBosque/Dibujo/DepthOnly"
        UsePass "ElBosque/Dibujo/DepthNormals"
    }
}
