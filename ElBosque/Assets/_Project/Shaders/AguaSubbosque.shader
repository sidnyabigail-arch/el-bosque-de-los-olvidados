Shader "ElBosque/Subbosque/Agua de los manantiales"
{
    Properties
    {
        [Enum(Lago,0,Cauce,1,Cascada,2,Pilon,3,Espuma,4,Chorro,5)] _Modo ("Superficie", Float) = 0
        _Velocidad ("Ritmo del agua", Range(0,2)) = 0.42
        _Fondo ("Sombra del agua", Color) = (0.08,0.19,0.23,1)
        _Agua ("Cuerpo", Color) = (0.16,0.35,0.40,1)
        _Luz ("Reflejo", Color) = (0.45,0.68,0.76,1)
        _Espuma ("Espuma", Color) = (0.76,0.87,0.89,1)
        _Impacto ("Impacto del chorro en el mundo", Vector) = (0,0,0,0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Cull Off
        Pass
        {
            Name "Agua"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Luz/ReflejoComun.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Fondo, _Agua, _Luz, _Espuma;
                float4 _Impacto;
                float _Modo, _Velocidad;
            CBUFFER_END
            struct Attributes { float4 positionOS:POSITION; float3 normalOS:NORMAL; float2 uv:TEXCOORD0; };
            struct Varyings
            {
                float4 positionCS:SV_POSITION;
                float3 world:TEXCOORD0;
                float3 normal:TEXCOORD1;
                float4 shadowCoord:TEXCOORD2;
                float2 uv:TEXCOORD3;
                half fog:TEXCOORD4;
            };
            Varyings Vert(Attributes v)
            {
                Varyings o;
                VertexPositionInputs p=GetVertexPositionInputs(v.positionOS.xyz);
                if(_Modo>4.5)
                {
                    float2 delta=p.positionWS.xz-_Impacto.xz;
                    float radius=length(delta);
                    // Movimiento local de las gotas. La boca y el punto de caída permanecen fijos.
                    float splash=smoothstep(.115,.165,radius)*(1-smoothstep(.20,.26,radius))
                        *(1-smoothstep(.17,.23,p.positionWS.y-_Impacto.y));
                    float phase=dot(delta,float2(28,-19))+_Time.y*_Velocidad*6.1;
                    p.positionWS.y+=splash*(.011*sin(phase)+.004*cos(phase*1.5));
                    p.positionCS=TransformWorldToHClip(p.positionWS);
                }
                o.world=p.positionWS;
                o.positionCS=p.positionCS;
                o.normal=TransformObjectToWorldNormal(v.normalOS);
                o.shadowCoord=GetShadowCoord(p);
                o.uv=v.uv;
                o.fog=ComputeFogFactor(o.positionCS.z);
                return o;
            }

            float waterHash(float2 p)
            {
                float3 q=frac(float3(p.xyx)*.1031);
                q+=dot(q,q.yzx+33.33);
                return frac((q.x+q.y)*q.z);
            }

            // Cuando un píxel cubre varias celdas, conservar el valor medio.
            float waterNoise(float2 p)
            {
                float2 cell=floor(p),u=frac(p);
                u=u*u*(3-2*u);
                float nearRow=lerp(waterHash(cell),waterHash(cell+float2(1,0)),u.x);
                float farRow=lerp(waterHash(cell+float2(0,1)),waterHash(cell+1),u.x);
                float2 footprint=fwidth(p);
                return lerp(lerp(nearRow,farRow,u.y),.5,smoothstep(.36,1.4,max(footprint.x,footprint.y)));
            }

            half3 stillWater(float2 p,float t)
            {
                float2 axis=float2(p.x*.83-p.y*.55,p.x*.55+p.y*.83);
                float darkPools=waterNoise(axis*float2(.66,1.3)-float2(t*.18,0));
                float drift=axis.x-t*.32;
                float warp=waterNoise(float2(drift*.85,axis.y*1.7)+7.4)-.5;
                float waves=waterNoise(float2(drift*2.2,axis.y*9.0+warp*1.90))*.66
                    +waterNoise(float2(drift*4.0,axis.y*14.5+warp*2.6)+12.7)*.34;
                half3 body=lerp(_Fondo.rgb,_Agua.rgb,.24+.56*darkPools);
                return lerp(body,_Luz.rgb,.41*smoothstep(.63,.81,waves));
            }

            half3 basin(float2 p,float t)
            {
                half3 color=stillWater(p,t);
                float2 offset=p-_Impacto.xz;
                float radius=length(offset);
                float2 direction=offset/max(radius,.01);
                float breakup=waterNoise(direction*2.45+offset*2.1+float2(9.3,t*.15));
                float phase=radius/.45-t*.82+.12*(breakup-.5);
                float footprint=max(fwidth(phase),.012);
                float gap=abs(frac(phase+.5)-.5);
                float ring=1-smoothstep(.045,.068+footprint,gap);
                ring*=1-smoothstep(.20,.65,footprint);
                float fade=(1-smoothstep(.29,.93,radius))*smoothstep(.045,.16,radius);
                float arcs=ring*fade*smoothstep(.29,.70,breakup);
                color=lerp(color,_Luz.rgb,.74*arcs);
                float spray=waterNoise(offset*18-float2(t*.80,t*.45));
                // Sólo el punto de impacto. Un núcleo claro y pequeños arcos que se abren y rompen.
                float core=1-smoothstep(.018,.077,radius);
                float lip=1-smoothstep(.014,.041+fwidth(radius),
                    abs(radius-(.080+.020*sin(t*2.5+direction.x*3.2))));
                float spots=smoothstep(.42,.66,spray)*(.72+.28*breakup);
                float foam=saturate(.74*core+.83*lip*spots);
                return lerp(color,_Espuma.rgb,foam);
            }

            half3 falls(float3 p,float t)
            {
                float crossStream=p.x*.94-p.z*.33;
                float downstream=-p.y*.89-p.z*.44;
                float travel=downstream-t*1.12;
                // Los hilos se ensanchan y se rompen mientras bajan; conservan continuidad en los descansos.
                float bend=waterNoise(float2(crossStream*2.3,travel*1.4)+4.8)-.5;
                float threads=waterNoise(float2(crossStream*16+bend*1.35,travel*1.65));
                float streak=waterNoise(float2(crossStream*8.0+bend*.72,travel*2.1)+15.4);
                float froth=smoothstep(.53,.84,.66*threads+.34*streak);
                half3 body=lerp(_Agua.rgb,_Luz.rgb,.19+.49*streak);
                return lerp(body,_Espuma.rgb,froth*.88);
            }

            half4 Frag(Varyings i):SV_Target
            {
                float t=_Time.y*_Velocidad;
                half3 color;
                if(_Modo<1.5)
                {
                    float2 coord=_Modo>.5?float2(i.uv.y,i.uv.x):i.world.xz;
                    color=stillWater(coord,t);
                }
                else if(_Modo<2.5)color=falls(i.world,t);
                else if(_Modo<3.5)color=basin(i.world.xz,t);
                else if(_Modo<4.5)
                {
                    float beads=waterNoise(float2(i.world.x*13,(-i.world.y-.44*i.world.z-t*.91)*4.6));
                    color=lerp(_Agua.rgb,_Espuma.rgb,.25+.72*smoothstep(.19,.76,beads));
                }
                else
                {
                    // Espuma a trozos y reflejos longitudinales de la vena corta del pilón.
                    float2 course=normalize(float2(-.2646,-1.0239));
                    float2 at=i.world.xz-_Impacto.xz;
                    float along=dot(at,course)-t*.56;
                    float across=dot(at,float2(-course.y,course.x));
                    float warp=waterNoise(float2(across*9.7,along*2.7))-.5;
                    float thread=waterNoise(float2(across*56.0+warp*.9,along*4.1));
                    float flashes=waterNoise(float2(across*16.2,along*7.3)+6.8);
                    half3 view=GetWorldSpaceNormalizeViewDir(i.world);
                    half edge=1-abs(dot(normalize(i.normal),view));
                    color=lerp(_Agua.rgb,_Luz.rgb,.27h+.40h*thread+.21h*edge*edge);
                    color=lerp(color,_Espuma.rgb,.84h*smoothstep(.38,.70,thread)*smoothstep(.43,.74,flashes));
                    float nearSplash=(1-smoothstep(.065,.145,i.world.y-_Impacto.y))
                        *(1-smoothstep(.20,.26,length(at)));
                    color=lerp(color,_Espuma.rgb,.84h*nearSplash);
                }
                Light light=GetMainLight(i.shadowCoord);
                half incidence=abs(dot(normalize(i.normal),light.direction));
                half3 lit=ElBosqueTonoDeSombra(SampleSH(half3(0,1,0))) + light.color*(.15h+.32h*incidence)*light.shadowAttenuation*ElBosqueSombraDeNubes(i.world);
                color*=lerp(half3(1,1,1),clamp(lit,.40h,1.14h),_Modo>4.5?.18h:.49h);
                color = ReflejoBrillo(color, i.world, normalize(i.normal), light, saturate(i.normal.y));
                return half4(MixFog(color,i.fog),1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
}
