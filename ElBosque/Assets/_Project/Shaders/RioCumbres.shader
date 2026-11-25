// Las tres tintas de Pinceladas del deshielo comparten un azulejo repetible.
// Los metros de flujo son continuos incluso alrededor del canto del salto.
Shader "ElBosque/Cumbres/Río de deshielo"
{
    Properties
    {
        [NoScaleOffset] _Brushes ("Reflejos, filamentos y remolinos", 2D) = "black" {}
        _Deep ("Poza bajo piedra", Color) = (.215,.358,.438,1)
        _Pool ("Deshielo a la luz", Color) = (.30,.54,.62,1)
        _Glint ("Reflejo cortado", Color) = (.64,.79,.83,1)
        _Chute ("Cortina azul", Color) = (.41,.61,.73,1)
        _White ("Espuma nacarada", Color) = (.90,.93,.99,1)
        _Current ("Corriente de la poza en metros por segundo", Float) = .24
        _Torrent ("Corriente del salto en metros por segundo", Float) = 1.43
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Cull Off
        Pass
        {
            Name "Deshielo"
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Deep, _Pool, _Glint, _Chute, _White;
                float _Current, _Torrent;
            CBUFFER_END
            TEXTURE2D(_Brushes); SAMPLER(sampler_Brushes);
            struct A { float4 p:POSITION; float2 flow:TEXCOORD1; float4 section:TEXCOORD2; };
            struct V
            {
                float4 clip:SV_POSITION;
                float3 world:TEXCOORD0;
                float2 flow:TEXCOORD1;
                float4 section:TEXCOORD2;
                half fog:TEXCOORD3;
            };
            V vert(A a)
            {
                V o; o.world=TransformObjectToWorld(a.p.xyz);
                o.clip=TransformWorldToHClip(o.world);
                o.flow=a.flow; o.section=a.section; o.fog=ComputeFogFactor(o.clip.z);
                return o;
            }
            // El reflejo de cada orilla se alarga en los recodos. Las coordenadas
            // longitudinales siempre avanzan en metros hacia la desembocadura.
            half4 frag(V v):SV_Target
            {
                float s=v.flow.x, u=v.flow.y*2, across=u*v.section.x*.5;
                float edge=abs(u), time=_Time.y;
                float fall=saturate(v.section.z), rim=saturate(v.section.w);
                float distanceFromJet=max(v.section.y,0);
                float drift=s-time*_Current;
                float twist=.15*sin(.97*s+.45*sin(.62*s))+.065*sin(.98*drift+u);
                float2 poolUV=float2(across*.62+twist,(drift+.12*sin(2.2*across+.47*s))*.55);
                half wave=SAMPLE_TEXTURE2D(_Brushes,sampler_Brushes,poolUV).r;
                half returnWave=SAMPLE_TEXTURE2D(_Brushes,sampler_Brushes,
                                     float2(-across*.92-.08*sin(.8*s),.41*s-.072*time+.35)).r;
                half reflections=saturate(.5+.22*sin(3.2*across+.6*drift)
                                      +.13*cos(.81*s+.8*across)+.15*sin(1.8*drift+across*.9));
                half shallows=smoothstep(.15,.97,edge)*.37;
                half3 water=lerp(_Deep.rgb,_Pool.rgb,saturate(.28+reflections*.57+shallows));
                // Reflejos del cielo con puntas blancas por grupos; entre ellos quedan remansos verdes legibles.
                half largos=SAMPLE_TEXTURE2D(_Brushes,sampler_Brushes,float2(across*.32+.23+.063*sin(drift*1.9),drift*.46+.71)).r;
                half reflejo=smoothstep(.035,.53,wave+.42*returnWave+.78*largos);
                water=lerp(water,_Glint.rgb,reflejo*.9);
                water=lerp(water,_White.rgb,smoothstep(.32,.90,max(wave,largos))* .75);

                // Frente arrugado en turquesa, azul de sombra y hebras nacaradas.
                // Algunas hebras ocupan todo el salto; otras desaparecen a mitad de la cortina.
                float run=s-time*_Torrent;
                float filaments=across+.045*sin(6*u+.60*s)+.014*sin(1.36*run+12*u);
                half threads=SAMPLE_TEXTURE2D(_Brushes,sampler_Brushes,
                                    float2(filaments*.75,(run+.07*sin(2*across))*.46)).g;
                half thin=SAMPLE_TEXTURE2D(_Brushes,sampler_Brushes,
                                    float2(.34+filaments*1.70,.65*(s-.77*time))).g;
                half rib=.5+.5*cos(11*filaments+1.22*sin(4.4*filaments+1.5)+.35*sin(1.37*s));
                // Los grupos anchos de agua aceleran por la roca. Reflejan el cielo y
                // alternan con surcos profundos; las hebras finas rompen el contorno de cada grupo.
                float ondas=across*2.64+.235*sin(4.6*across+.31*s)+.084*sin(1.4*run+u*5.3)+.10*cos(2.2*across-1.6);
                float banda=abs(frac(ondas)-.50);
                float surco=1-smoothstep(.17,.44,banda);
                float ancho=.086+.031*sin(1.45*run+7.2*u)+.040*threads;
                float cinta=1-smoothstep(ancho,ancho+.15,banda);
                half3 curtain=lerp(_Deep.rgb,_Chute.rgb,.40+.38*rib+.16*surco);
                curtain=lerp(curtain,_Glint.rgb,.58*surco+.23*threads);
                curtain=lerp(curtain,_White.rgb,saturate(.59*cinta+.65*threads+.23*thin));
                water=lerp(water,curtain,fall);
                water=lerp(water,_White.rgb,rim*(.70+.26*rib));

                // Medio anillo quebrado, aguas abajo del impacto. Dos frentes se separan
                // despacio y se disuelven en las pinceladas horizontales del remanso.
                float r=length(float2(across*.86,distanceFromJet*1.07+.11*sin(4.7*across+.43*drift)));
                float pulse=frac(r*2.05-time*.49+.074*sin(6*across+.6*time));
                float delta=abs(pulse-.48);
                float aa=max(.025,fwidth(r)*1.40);
                float arc=(1-smoothstep(.052,.105+aa,delta))
                          *smoothstep(-.38,.51,sin(5.4*across+1.27*r+.41*time)+.52*sin(1.6*r+11.7*across));
                half froth=SAMPLE_TEXTURE2D(_Brushes,sampler_Brushes,
                                      poolUV*1.54+float2(.22,-.12)).b;
                float patch=(1-smoothstep(.42,1.82,r))*(1-fall);
                // El pie no dibuja círculos completos: junto a cada lengua se acumula una
                // nube irregular de burbujas y en el remanso sólo avanzan segmentos disueltos.
                float frente=distanceFromJet+.11*sin(8.6*across+.65*time)+.068*cos(4.4*across-1.4*time);
                float burst=(1-smoothstep(.10,.52,frente))*(1-.36*edge)*(.64+.31*froth+.14*sin(13.1*across-.4*time));
                float side=sin(s*.85+3.07*u+time*.29);
                float collar=(1-smoothstep(.014,.13,(1-edge)*v.section.x*.5))
                              *(.34+.66*smoothstep(-.72,.40,side))*(1-.86*fall);
                float espumaDePie=fall*(1-smoothstep(.03,.23,distanceFromJet))*(.34+.64*froth);
                float foam=patch*(.62*arc+.81*froth+1.04*burst)+collar*(.46+.70*wave)+espumaDePie;
                water=lerp(water,_White.rgb,saturate(foam));

                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    float4 shadowUV=ComputeScreenPos(TransformWorldToHClip(v.world));
                #else
                    float4 shadowUV=TransformWorldToShadowCoord(v.world);
                #endif
                Light sun=GetMainLight(shadowUV);
                // La luz del cielo sigue iluminando el agua bajo ambos arcos.
                water*=lerp(half3(.78,.85,.95),half3(1.03,1.025,1.03),sun.shadowAttenuation);
                return half4(MixFog(water,v.fog),1);
            }
            ENDHLSL
        }
        UsePass "ElBosque/Cumbres/Ladera pintada/DepthOnly"
        UsePass "ElBosque/Cumbres/Ladera pintada/DepthNormals"
    }
}
