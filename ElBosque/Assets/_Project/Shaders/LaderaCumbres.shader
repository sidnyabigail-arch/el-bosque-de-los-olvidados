Shader "ElBosque/Cumbres/Ladera pintada"
{
    Properties
    {
        [NoScaleOffset] _GrassMap ("Hierbas de la cornisa", 2D) = "white" {}
        [NoScaleOffset] _MapaSenda ("Distancia a los dos caminos de tierra", 2D) = "black" {}
        [NoScaleOffset] _Grava ("Calzada erosionada", 2D) = "white" {}
        [NoScaleOffset] _StoneMap ("Vetas del risco", 2D) = "white" {}
        _GrassTint ("Hierba bajo el sol", Color) = (.77,.72,.56,1)
        _StoneTint ("Esquisto", Color) = (.63,.62,.69,1)
        _ShadeColor ("Sombra de montaña", Color) = (.63,.60,.65,1)
        _GrassScale ("Repeticiones de hierba por metro", Float) = .49
        _StoneScale ("Repeticiones de veta por metro", Float) = .39
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Cull Back
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _GrassTint;
            half4 _StoneTint;
            half4 _ShadeColor;
            float _GrassScale;
            float _StoneScale;
        CBUFFER_END
        struct Atributos { float4 posicion:POSITION; float3 normal:NORMAL; };
        ENDHLSL

        Pass
        {
            Name "Ladera"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vertice
            #pragma fragment Fragmento
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_MapaSenda); SAMPLER(sampler_MapaSenda);
            TEXTURE2D(_Grava); SAMPLER(sampler_Grava);
            TEXTURE2D(_GrassMap); SAMPLER(sampler_GrassMap);
            TEXTURE2D(_StoneMap); SAMPLER(sampler_StoneMap);
            struct Interpolado
            {
                float4 posicionCS:SV_POSITION;
                float3 mundo:TEXCOORD0;
                half3 normal:TEXCOORD1;
                half niebla:TEXCOORD2;
                #if defined(_ADDITIONAL_LIGHTS_VERTEX)
                half3 puntuales:TEXCOORD3;
                #endif
            };
            Interpolado Vertice(Atributos v)
            {
                Interpolado o;
                o.mundo=TransformObjectToWorld(v.posicion.xyz);
                o.posicionCS=TransformWorldToHClip(o.mundo);
                o.normal=TransformObjectToWorldNormal(v.normal);
                o.niebla=ComputeFogFactor(o.posicionCS.z);
                #if defined(_ADDITIONAL_LIGHTS_VERTEX)
                o.puntuales=VertexLighting(o.mundo,o.normal);
                #endif
                return o;
            }
            float Azar(float2 celda)
            {
                float3 t=frac(celda.xyx*float3(.1031,.1030,.0973));
                t+=dot(t,t.yzx+33.33);
                return frac((t.x+t.y)*t.z);
            }
            float Manchas(float2 punto)
            {
                float2 i=floor(punto), f=frac(punto);
                f=f*f*(3-2*f);
                return lerp(lerp(Azar(i),Azar(i+float2(1,0)),f.x),
                            lerp(Azar(i+float2(0,1)),Azar(i+1),f.x),f.y);
            }
            half4 Fragmento(Interpolado i):SV_Target
            {
                float3 n=normalize(i.normal);
                float2 xz=i.mundo.xz;
                float mancha=Manchas(xz*.122+float2(17.2,3.5));
                float veta=Manchas(xz*.41+float2(-6.8,12.7));
                float reparto=1.94*(1-saturate(n.y))+.88*(mancha-.48)+.29*(veta-.5);
                half roca=smoothstep(.02,.37,reparto);

                // Una escala en metros para toda la sierra. La veta se envuelve en los cortados sin cambiar
                // de eje de golpe; para la hierba basta la proyección superior de los rellanos expuestos.
                float2 deriva=float2(veta-.5,mancha-.5)*.24;
                half3 prado=SAMPLE_TEXTURE2D(_GrassMap,sampler_GrassMap,xz*_GrassScale+deriva).rgb*_GrassTint.rgb;
                prado*=lerp(half3(.93,.96,.89),half3(1.06,1.035,.98),mancha);
                float3 pesos=abs(n);pesos*=pesos;pesos*=pesos;
                pesos/=max(pesos.x+pesos.y+pesos.z,.001);
                float3 p=i.mundo*_StoneScale;
                half3 piedra=SAMPLE_TEXTURE2D(_StoneMap,sampler_StoneMap,p.zy+deriva).rgb*pesos.x
                            +SAMPLE_TEXTURE2D(_StoneMap,sampler_StoneMap,p.xz+deriva).rgb*pesos.y
                            +SAMPLE_TEXTURE2D(_StoneMap,sampler_StoneMap,p.xy+deriva).rgb*pesos.z;
                half3 base=lerp(prado,piedra*_StoneTint.rgb,roca);
                float2 plano=(xz-float2(-8,-24))/float2(38,25);
                float distancia=SAMPLE_TEXTURE2D(_MapaSenda,sampler_MapaSenda,saturate(plano)).r;
                distancia *= all(plano >= 0) && all(plano <= 1) ? 1.0 : 0.0;
                // El arcén va del tomillo a piedra expuesta y después a polvo y losas. La
                // misma proyección mundial atraviesa las divisiones entre mallas del terreno.
                float erosion=Manchas(xz*3.2+deriva*1.2)*.17+veta*.19-.15;
                half arcen=smoothstep(.05,.51,distancia+erosion)*smoothstep(.49,.90,n.y);
                half rodadura=smoothstep(.15,.71,distancia+erosion)*arcen;
                half3 grava=SAMPLE_TEXTURE2D(_Grava,sampler_Grava,xz*.385+deriva*.26).rgb;
                half3 tierra=grava*lerp(half3(.92,.84,.75),half3(1.02,.99,1.01),mancha);
                base=lerp(base,lerp(prado,tierra,.58h),arcen);
                base=lerp(base,tierra,rodadura);
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                float4 sombra=ComputeScreenPos(TransformWorldToHClip(i.mundo));
                #else
                float4 sombra=TransformWorldToShadowCoord(i.mundo);
                #endif
                Light sol=GetMainLight(sombra);
                half cara=dot(n,sol.direction);
                half penumbra=lerp(.18h,1.h,sol.shadowAttenuation);
                half iluminado=smoothstep(-.40h,.50h,cara)*penumbra;
                half3 ambiente=SampleSH(normalize(n*.5+float3(0,.6,0)));
                half3 luz=lerp(_ShadeColor.rgb,half3(1,1,1),iluminado)*sol.color+ambiente*.45h;
                #if defined(_ADDITIONAL_LIGHTS_VERTEX)
                luz+=i.puntuales*.80h;
                #elif defined(_ADDITIONAL_LIGHTS)
                InputData inputData=(InputData)0;
                inputData.positionWS=i.mundo;
                inputData.normalizedScreenSpaceUV=GetNormalizedScreenSpaceUV(i.posicionCS);
                uint cuantas=GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(cuantas)
                    Light l=GetAdditionalLight(lightIndex,i.mundo,half4(1,1,1,1));
                    half hacia=lerp(.30h,1.h,smoothstep(-.2h,.6h,dot(n,l.direction)));
                    luz+=l.color*saturate(l.distanceAttenuation)*l.shadowAttenuation*hacia*.80h;
                LIGHT_LOOP_END
                #endif
                return half4(MixFog(base*luz,i.niebla),1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma vertex Sombra
            #pragma fragment Silueta
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            float3 _LightPosition;
            float4 Sombra(Atributos v):SV_POSITION
            {
                float3 p=TransformObjectToWorld(v.posicion.xyz);
                float3 n=TransformObjectToWorldNormal(v.normal);
                #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                float3 dir=normalize(_LightPosition-p);
                #else
                float3 dir=_LightDirection;
                #endif
                return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(p,n,dir)));
            }
            half4 Silueta():SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma vertex Profundidad
            #pragma fragment Profunda
            float4 Profundidad(Atributos v):SV_POSITION {return TransformObjectToHClip(v.posicion.xyz);}
            half Profunda():SV_Target {return 0;}
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormalsOnly" }
            ZWrite On
            HLSLPROGRAM
            #pragma vertex NormalVert
            #pragma fragment NormalFrag
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Packing.hlsl"
            struct NormalInterpolada {float4 pos:SV_POSITION;half3 normal:TEXCOORD0;};
            NormalInterpolada NormalVert(Atributos v)
            {
                NormalInterpolada o;o.pos=TransformObjectToHClip(v.posicion.xyz);
                o.normal=TransformObjectToWorldNormal(v.normal);return o;
            }
            half4 NormalFrag(NormalInterpolada i):SV_Target
            {
                half3 n=NormalizeNormalPerPixel(i.normal);
                #if defined(_GBUFFER_NORMALS_OCT)
                float2 oct=PackNormalOctQuadEncode(n);
                return half4(PackFloat2To888(saturate(oct*.5+.5)),0);
                #else
                return half4(n,0);
                #endif
            }
            ENDHLSL
        }
    }
}
