// Vidrio soplado sobre el cultivo del taller de Nara. El frente deja ver las plantas
// y recoge la luz ámbar de las dos linternas suspendidas en el eje de la nave.
Shader "ElBosque/Cumbres/Vidrio del invernadero"
{
    Properties
    {
        _Tinte("Vidrio miel",Color)=(.99,.66,.15,1)
        _Translucidez("Densidad del vidrio",Range(0,1))=.48
    }
    SubShader
    {
        Tags {"RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent"}
        Pass
        {
            Name "Vidrio"
            Tags {"LightMode"="UniversalForwardOnly"}
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Tinte;
                half _Translucidez;
            CBUFFER_END
            struct A { float4 vertex:POSITION;half3 normal:NORMAL; };
            struct V { float4 pos:SV_POSITION;float3 mundo:TEXCOORD0;half3 n:TEXCOORD1;float3 local:TEXCOORD2;half fog:TEXCOORD3; };
            V Vert(A v)
            {
                V o;o.local=v.vertex.xyz;o.mundo=TransformObjectToWorld(o.local);
                o.pos=TransformWorldToHClip(o.mundo);o.n=TransformObjectToWorldNormal(v.normal);
                o.fog=ComputeFogFactor(o.pos.z);return o;
            }
            half4 Frag(V i):SV_Target
            {
                half3 n=normalize(i.n);half3 vista=GetWorldSpaceNormalizeViewDir(i.mundo);
                half angulo=abs(dot(vista,n));
                half sesgo=1-angulo;
                float3 a=(i.local-float3(.92,2.93,0))*float3(.75,.81,.49);
                float3 b=(i.local-float3(-.92,2.93,0))*float3(.75,.81,.49);
                half lamparas=saturate(exp2(-dot(a,a)*1.23)+exp2(-dot(b,b)*1.23));
                half veta=sin(dot(i.local,half3(4.5,2.1,1.6)))*.025;
                half3 r=reflect(-vista,n);
                half alto=smoothstep(-.18h,.87h,r.y);
                half brillo=smoothstep(.78h,.985h,dot(r,normalize(half3(-.62,.66,-.41))));
                half3 mezcla=lerp(_Tinte.rgb*half3(.62,.62,.76),_Tinte.rgb*half3(1.56,1.27,.81),lamparas);
                mezcla+=half3(.16,.129,.073)*(alto*.40+brillo*.85);
                // Arriba, los paños reciben la luz de cultivo y el cielo. A la
                // altura de las hojas y del pasamanos el vidrio es casi claro.
                half altura=smoothstep(1.03h,3.53h,i.local.y);
                half juntoALuz=smoothstep(.24h,.93h,lamparas);
                half capa=lerp(.105h,.66h,altura)+.078h*juntoALuz;
                half densidad=saturate((_Translucidez+.16h*lamparas+.045h*sesgo+veta)*capa);
                mezcla=lerp(half3(.54h,.45h,.30h),mezcla,.63h+.37h*altura);
                return half4(MixFog(mezcla,i.fog),densidad);
            }
            ENDHLSL
        }
    }
}
