// Película de lluvia sobre la geometría superior de los tablones, escaleras y suelo de isla.
// La escena opaca ya contiene el color pintado de cada cara, sus faroles, sombras y vetas.
Shader "ElBosque/Pantano/Suelo mojado"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-15" "RenderType"="Transparent" }
        Pass
        {
            Name "Lluvia sobre las pasarelas"
            Cull Back ZWrite Off ZTest LEqual Offset -1,-1
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "ReflejoComun.hlsl"
            #include "ReflejoPantalla.hlsl"

            TEXTURE2D(_CubiertasPantano);
            SAMPLER(sampler_CubiertasPantano);
            float4 _MapaCubiertas;

            struct Datos { float4 clip : SV_POSITION; float3 mundo : TEXCOORD0; float3 normal : TEXCOORD1; float2 veta : TEXCOORD2; };
            Datos Vert(float3 p : POSITION, float3 normal : NORMAL, float2 veta : TEXCOORD0)
            {
                Datos o;
                o.mundo = TransformObjectToWorld(p);
                o.clip = TransformWorldToHClip(o.mundo);
                o.normal = TransformObjectToWorldNormal(normal);
                o.veta = veta;
                return o;
            }

            float Ruido(float2 p)
            {
                float2 celda = floor(p);
                float2 f = frac(p); f = f*f*(3-2*f);
                float4 h = frac(sin(dot(celda, float2(127.1,311.7)) + float4(0,127.1,311.7,438.8))*43758.5453);
                return lerp(lerp(h.x,h.y,f.x),lerp(h.z,h.w,f.x),f.y);
            }

            half4 Frag(Datos i) : SV_Target
            {
                float2 xz = i.mundo.xz;
                float2 atlas = (xz - _MapaCubiertas.xy) * _MapaCubiertas.zw;
                float cubierta = SAMPLE_TEXTURE2D_LOD(_CubiertasPantano, sampler_CubiertasPantano, atlas, 0).r * 128 - 60;
                float expuesto = 1 - smoothstep(.13, .42, cubierta - i.mundo.y);
                float mojado = ElBosqueMojado() * expuesto;
                clip(mojado - .002);
                float madera = saturate(dot(i.veta,i.veta));
                float2 grano = float2(dot(xz, i.veta),dot(xz,float2(-i.veta.y,i.veta.x)));
                float cuenca = lerp(Ruido(xz * 2.3), Ruido(grano * float2(2.1,10.5)), madera);
                float gotas = Ruido(xz * 17.7);
                float pelicula = saturate(mojado * 1.8 + .44 * (cuenca-.5) + .16*(gotas-.5));
                float lustre = smoothstep(.78-.64*mojado, .97-.63*mojado, cuenca*.72 + .28*Ruido(xz*.79));
                float2 uv = GetNormalizedScreenSpaceUV(i.clip);
                half3 seco = SampleSceneColor(uv);
                half3 base = seco * lerp(half3(1,1,1), half3(.53,.61,.67), pelicula);
                float3 n = normalize(i.normal);
                float3 v = GetWorldSpaceNormalizeViewDir(i.mundo);
                float fresnel = pow(1-saturate(dot(n,v)),2);
                // Microrelieve estático de la película; el agua estancada en los tres charcos sí propaga anillos.
                n = normalize(n + float3(.014*(cuenca-.5),0,.016*(gotas-.5)));
                half3 cielo = max(half3(.10,.15,.19), SampleSH(n)) * half3(.68,.80,.91);
                float reflejo = (.14 + .43*fresnel)*(.42 + lustre*.58);
                half4 entorno = half4(0,0,0,0);
                if (_ElBosqueReflejos.z > 0 && lustre > .06)
                    entorno = ReflejoPantalla(i.mundo + n*.026, reflect(-v,n));
                half3 espejo = lerp(cielo, entorno.rgb, entorno.a);
                float fuerza = saturate(reflejo + entorno.a*.34*lustre);
                half3 color = lerp(base, espejo, pelicula*fuerza);
                return half4(color, saturate(mojado*1.18));
            }
            ENDHLSL
        }
    }
}
