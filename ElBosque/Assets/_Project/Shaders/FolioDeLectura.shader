Shader "ElBosque/Folio de lectura"
{
    Properties
    {
        _MainTex("Tinta",2D)="white"{}
        _Back("Reverso",2D)="white"{}
        _Side("Mano",Float)=1
        _Cover("Tapa",Float)=0
        _Archive("Registro activo",Float)=0
        _Fold("Curvatura de la hoja",Float)=0
        _Selected("Renglón señalado",Float)=-1
        _Found("Renglón anotado",Float)=-1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+800" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="ElBosqueFolio" }
            Cull Off ZWrite Off ZTest Always
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct In { float4 vertex:POSITION; float2 uv:TEXCOORD0; };
            struct Out { float4 pos:SV_POSITION; float2 uv:TEXCOORD0; };
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            TEXTURE2D(_Back); SAMPLER(sampler_Back);
            CBUFFER_START(UnityPerMaterial)
            float _Side, _Cover, _Selected, _Found, _Archive, _Fold;
            CBUFFER_END
            Out vert(In v) { Out o; o.pos=TransformObjectToHClip(v.vertex.xyz); o.uv=v.uv; return o; }
            half4 frag(Out i, FRONT_FACE_TYPE facing:FRONT_FACE_SEMANTIC):SV_Target
            {
                float2 uv=i.uv;
                bool front=IS_FRONT_VFACE(facing,true,false)==(_Side>0);
                half3 c=front?SAMPLE_TEXTURE2D(_MainTex,sampler_MainTex,uv).rgb:
                    SAMPLE_TEXTURE2D(_Back,sampler_Back,float2(1-uv.x,uv.y)).rgb;
                float edge=min(min(uv.x,1-uv.x),min(uv.y,1-uv.y));
                if (_Cover>.5) return half4(lerp(lerp(half3(.089,.037,.029),half3(.035,.095,.075),_Archive),half3(.43,.25,.10),saturate(1-abs(edge-.011)*295)),1);
                float spine=(_Side>0)?uv.x:1-uv.x;
                c*=(.80+.20*smoothstep(0,.11,spine))*(1-_Fold*lerp(.08,.29,spine));
                float y=(1-uv.y)*840;
                float band=step(.104,uv.x)*step(uv.x,.90);
                if (_Selected>=0) c*=1-.17*band*step(319+160*_Selected,y)*step(y,449+160*_Selected);
                // Dos marcas marginales guían la mirada al mismo renglón en ambas copias.
                float marker = abs(y-(375+160*_Selected));
                if (_Selected>=0 && uv.x>.069 && uv.x<.100 && marker < (1-(uv.x-.069)/.031)*12) c=half3(.24,.06,.035);
                if (_Found>=0 && y>435+160*_Found && y<440+160*_Found && band>.5) c=half3(.15,.23,.12);
                return half4(c,1);
            }
            ENDHLSL
        }
    }
}
