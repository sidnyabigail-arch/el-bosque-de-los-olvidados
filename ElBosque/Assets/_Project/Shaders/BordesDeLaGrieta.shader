Shader "ElBosque/Conservador/Losas levantadas por la grieta"
{
    Properties
    {
        _Longitud ("Largo en metros", Float)=6
        _Frente ("Distancia abierta", Float)=-1
        _Cierre ("Distancia ya fría", Float)=-1
        _Presencia ("Presencia de la grieta", Range(0,1))=1
        _Radio ("Radio de la grieta", Float)=.45
        _Serena ("Movimiento reducido", Range(0,1))=0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry+2" "RenderPipeline"="UniversalPipeline" "DisableBatching"="True" }
        Pass
        {
            Name "Dovelas con costura de savia"
            Tags { "LightMode"="UniversalForwardOnly" }
            Cull Back
            ZWrite On
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "SeccionDelCauce.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float _Longitud, _Frente, _Cierre, _Presencia, _Radio, _Serena;
            CBUFFER_END
            struct Entrada
            {
                float3 p:POSITION; float3 n:NORMAL; half4 tono:COLOR;
                float2 veta:TEXCOORD0; float4 gozne:TEXCOORD1; float2 rompe:TEXCOORD2;
            };
            struct Salida
            {
                float4 pos:SV_POSITION; half3 color:COLOR; half visible:TEXCOORD0; half fog:TEXCOORD1;
            };

            float3 Rotar(float3 v,float3 eje,float seno,float coseno)
            {
                return v*coseno+cross(eje,v)*seno+eje*dot(eje,v)*(1.-coseno);
            }

            Salida Vert(Entrada v)
            {
                Salida o;
                float z=v.rompe.y;
                float llega=smoothstep(z-.18,z+.09,_Frente);
                float enfria=1.-smoothstep(z-.10,z+.17,_Cierre);
                float alzada=llega*enfria*saturate(_Presencia)*smoothstep(z-.10,z+.10,_Longitud)
                             *step(0.,_Frente)*step(_Cierre,_Frente);
                float a=v.rompe.x*alzada;
                float sn,cs; sincos(a,sn,cs);
                float3 eje=float3(v.gozne.z,0.,v.gozne.w);
                float3 bisagra=float3(v.gozne.x,0.,v.gozne.y);
                float3 p=bisagra+Rotar(v.p-bisagra,eje,sn,cs);
                // La misma orilla que usa el daño del cauce. El gozne y sus vértices viajan como una pieza rígida.
                float2 seccion=SeccionDelCauce(z,_Longitud,_Radio);
                p.x+=seccion.x+sign(bisagra.x)*(seccion.y-.45);
                p.y-=lerp(.115,.029,alzada);
                float3 n=TransformObjectToWorldNormal(Rotar(v.n,eje,sn,cs));
                Light sol=GetMainLight();
                half luzDirecta=saturate(dot(n,sol.direction));
                half3 luz=max(half3(.34,.32,.38),SampleSH(n))+.67*sol.color*smoothstep(-.14,.91,luzDirecta);
                half brasa=v.veta.x*smoothstep(.07,.6,alzada);
                half3 color=v.tono.rgb*luz+half3(1.74,.42,.062)*brasa;
                o.pos=TransformObjectToHClip(p);
                o.color=color;
                o.visible=alzada;
                o.fog=ComputeFogFactor(o.pos.z);
                return o;
            }

            half4 Frag(Salida i):SV_Target
            {
                clip(i.visible-.012h);
                return half4(MixFog(i.color,i.fog),1.);
            }
            ENDHLSL
        }
    }
}
