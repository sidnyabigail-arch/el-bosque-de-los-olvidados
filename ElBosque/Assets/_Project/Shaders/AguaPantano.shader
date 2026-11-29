// Agua mate del Pantano. Las pinceladas tienen un tamaño fijo en el mundo; la veladura
// se proyecta desde el plano de pasarelas y dibuja debajo de cada pilote y cada farol.
Shader "ElBosque/Pantano/AguaPintada"
{
    Properties
    {
        _MetersPerUnit ("Metros por unidad de dibujo", Float) = 1
        _BrushMap ("Pinceladas del remanso", 2D) = "white" {}
        _BanksMap ("Sombras y reflejos de la orilla", 2D) = "black" {}
        _BaseColor ("Papel", Color) = (1, 1, 1, 1)
        _ShadowInk ("Sombra de ciprés", Color) = (.105, .19, .215, 1)
        _LampInk ("Reflejo de farol", Color) = (.78, .55, .29, 1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry+10" "RenderType"="Opaque" }
        // El contorno del juego y la oclusión deben ver la superficie del agua.
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
        Pass
        {
            Name "Remanso"
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            ZWrite On
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Luz/ReflejoComun.hlsl"
            TEXTURE2D(_BrushMap); SAMPLER(sampler_BrushMap);
            TEXTURE2D(_BanksMap); SAMPLER(sampler_BanksMap);
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor, _ShadowInk, _LampInk;
                float _MetersPerUnit;
            CBUFFER_END
            struct Varyings {
                float4 positionCS : SV_POSITION;
                float3 world : TEXCOORD0;
                half fog : TEXCOORD1;
            };
            Varyings Vert(float4 positionOS : POSITION)
            {
                Varyings o;
                o.world = TransformObjectToWorld(positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.world);
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }
            half4 Frag(Varyings i) : SV_Target
            {
                float2 p = i.world.xz / _MetersPerUnit;
                float t = _Time.y;
                float wave = sin(p.y * 10 + t * 1.3) + .4 * sin(p.y * 19 - t + p.x);
                float2 uv = p / float2(2.35, 3.25);
                uv.x += .018 * wave + .011 * sin(t * .23 + p.y);
                half3 strokes = SAMPLE_TEXTURE2D(_BrushMap, sampler_BrushMap, uv).rgb;
                half3 second = SAMPLE_TEXTURE2D(_BrushMap, sampler_BrushMap, p / float2(5.1, 6.7) + float2(.24, .53)).rgb;
                half3 ink = lerp(strokes, second, .19) * _BaseColor.rgb;
                float2 site = (p + float2(.046 * wave, .009 * sin(t + p.x))) / 64 + .5;
                half3 banks = SAMPLE_TEXTURE2D(_BanksMap, sampler_BanksMap, site).rgb;
                // Desagua en primer plano: allí el cielo refleja más luz que bajo los cipreses.
                half reach = saturate((-p.y - 1.5) / 9.0);
                ink *= lerp(half3(.89,.91,.94),half3(1.19,1.15,1.10),reach);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.world));
                ink = lerp(ink, ElBosqueTonoDeSombra(_ShadowInk.rgb), saturate(banks.r * .88 + (1 - sun.shadowAttenuation * ElBosqueSombraDeNubes(i.world)) * .52));
                ink = lerp(ink, _LampInk.rgb, banks.g * (.69 + .15 * wave));
                half3 crest = half3(.35,.58,.61);
                ink = lerp(ink, crest, banks.b * (.75 + .13 * wave));
                ink = ReflejoBrillo(ink, i.world, float3(0,1,0), sun, .74);
                return half4(MixFog(ink, i.fog), 1);
            }
            ENDHLSL
        }
    }
}
