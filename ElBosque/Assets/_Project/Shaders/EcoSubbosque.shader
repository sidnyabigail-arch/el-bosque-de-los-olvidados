Shader "ElBosque/Subbosque/Memoria entre paredes"
{
    Properties
    {
        _Mist ("Violeta",Color) = (.52,.36,.87,.36)
        _Edge ("Luz de recuerdo",Color) = (.76,.62,1,.38)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-70" "RenderType"="Transparent" }
        Pass
        {
            ZWrite Off Cull Back
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Mist;
                half4 _Edge;
            CBUFFER_END
            struct Input {float3 positionOS:POSITION;float3 normalOS:NORMAL;};
            struct Output
            {
                float4 pos:SV_POSITION;
                float3 local:TEXCOORD0;
                float3 world:TEXCOORD1;
                half3 normal:TEXCOORD2;
            };
            Output Vert(Input i)
            {
                Output o;
                o.world=TransformObjectToWorld(i.positionOS);
                o.pos=TransformWorldToHClip(o.world);
                o.local=i.positionOS;
                o.normal=TransformObjectToWorldNormal(i.normalOS);
                return o;
            }
            half4 Frag(Output i):SV_Target
            {
                float slow=_Time.y*.28;
                float veins=sin(dot(i.local,float3(4.3,6.7,2.4))+slow+
                    .69*sin(dot(i.local,float3(5.5,-3.2,4.1))-slow*.61));
                float veil=smoothstep(.12,.91,veins);
                float foot=1-smoothstep(.02,1.35,i.local.y);
                float grazing=pow(1-abs(dot(normalize(i.normal),normalize(GetWorldSpaceViewDir(i.world)))),2);
                half3 light=lerp(_Mist.rgb,_Edge.rgb,saturate(.09+.41*grazing+.26*foot+.12*veil));
                light*=1+.36*foot+.15*veil;
                return half4(light,saturate(_Mist.a*(.59+.63*foot+.25*veil)+grazing*_Edge.a));
            }
            ENDHLSL
        }
    }
}
