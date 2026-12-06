Shader "ElBosque/Clima/Manto de nieve"
{
    Properties
    {
        [HideInInspector] _Senda ("Trazado y cota del sendero", 2D) = "black" {}
        [HideInInspector] _Carta ("Altura de cubiertas y suelo", 2D) = "black" {}
        [HideInInspector] _Huellas ("Compresión de las patas", 2D) = "black" {}
        [HideInInspector] _Deposito ("Nieve depositada", Float) = 0
        [HideInInspector] _EdadAtlas ("Edad de las pisadas", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="AlphaTest+25" "RenderType"="TransparentCutout" }
        HLSLINCLUDE
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_Carta); SAMPLER(sampler_Carta);
            TEXTURE2D(_Senda); SAMPLER(sampler_Senda);
            TEXTURE2D(_Huellas); SAMPLER(sampler_Huellas);
            float4 _Rectangulo, _VentanaHuellas;
            float _Deposito, _EdadAtlas;
            struct Entrada
            {
                float4 posicion : POSITION;
                float3 normal : NORMAL;
                float2 borde : TEXCOORD0;
                half4 perfil : COLOR; // Capacidad de depósito, cota del anillo, vuelo lateral y costado.
            };
            struct Salida
            {
                float4 clip : SV_POSITION;
                float3 sitio : TEXCOORD0;
                half3 normal : TEXCOORD1;
                half4 forma : TEXCOORD2; // Espesor total, altura sobre la base, lateral y niebla.
                float3 base : TEXCOORD3;
                half transito : TEXCOORD4;
            };
            float Azar(float2 v)
            {
                float3 p = frac(v.xyx * float3(.1031,.1030,.0973));
                p += dot(p,p.yzx + 33.33);
                return frac((p.x+p.y)*p.z);
            }
            float Mota(float2 p)
            {
                float2 i=floor(p), f=frac(p); f=f*f*(3-2*f);
                return lerp(lerp(Azar(i),Azar(i+float2(1,0)),f.x),lerp(Azar(i+float2(0,1)),Azar(i+1),f.x),f.y);
            }
            float Marca(float2 xz)
            {
                float2 uv = (xz - _VentanaHuellas.xy) * _VentanaHuellas.z;
                if (_EdadAtlas >= 1 || !all(uv>0) || !all(uv<1)) return 0;
                half2 sello = SAMPLE_TEXTURE2D_LOD(_Huellas,sampler_Huellas,uv,0).rg;
                return sello.g * smoothstep(0,.96,sello.r-_EdadAtlas);
            }
            Salida Vert(Entrada v)
            {
                Salida o;
                float3 base = TransformObjectToWorld(v.posicion.xyz);
                float2 uv = (base.xz - _Rectangulo.xy)*_Rectangulo.zw;
                float obstaculo = SAMPLE_TEXTURE2D_LOD(_Carta,sampler_Carta,uv,0).r*128.0-60.0;
                float expuesto = 1-smoothstep(.13,.38,obstaculo-base.y);
                // La ladera a barlovento se cubre antes; las caras de piedra muy inclinadas quedan limpias.
                float sotavento = SAMPLE_TEXTURE2D_LOD(_Carta,sampler_Carta,uv-float2(.8,.6)*.57*_Rectangulo.zw,0).r*128.0-60.0-base.y;
                float abrigo = smoothstep(.07,.54,sotavento)*(1-smoothstep(1.12,2.30,sotavento));
                float2 tramo = SAMPLE_TEXTURE2D_LOD(_Senda,sampler_Senda,uv,0).rg;
                o.transito = tramo.r * (1-smoothstep(.20,.57,abs(base.y-(tramo.g*32-8))));
                float espesor = (1-.46*o.transito)*(.174+.035*abrigo) * _Deposito * saturate((v.perfil.r-.12)*1.12) * expuesto;
                float altura = espesor*lerp(-.045,1.,v.perfil.g);
                o.sitio = base + float3(v.borde.x*espesor*.49*v.perfil.b, altura, v.borde.y*espesor*.49*v.perfil.b);
                o.base=base;
                o.normal=normalize(lerp(v.normal,normalize(float3(v.borde.x,.04,v.borde.y)+float3(0,.0001,0)),v.perfil.a));
                o.clip = TransformWorldToHClip(o.sitio);
                o.forma = half4(espesor,altura,v.perfil.a,ComputeFogFactor(o.clip.z));
                return o;
            }
            struct Superficie { half4 color:SV_Target; float profundidad:SV_Depth; };
            Superficie SuperficieDeNieve(Salida i, bool normales)
            {
                Superficie o;
                float2 xz=i.base.xz;
                float grano=Mota(xz*20);
                float espesor=i.forma.x;
                float2 uv=(xz-_Rectangulo.xy)*_Rectangulo.zw;
                // Interpolar visibilidad (en vez de mezclar los metros del techo con los del sendero)
                // suaviza el borde de nieve bajo ramas sin que se cuele nieve bajo la cubierta.
                float ruidoBorde = Mota(xz*4.6);
                float2 texel = uv*1024-.5 + float2(ruidoBorde-.5,grano-.5)*.62;
                float2 a = (floor(texel)+.5)/1024, f=frac(texel);
                float4 altura = float4(SAMPLE_TEXTURE2D_LOD(_Carta,sampler_Carta,a,0).r,
                    SAMPLE_TEXTURE2D_LOD(_Carta,sampler_Carta,a+float2(1./1024,0),0).r,
                    SAMPLE_TEXTURE2D_LOD(_Carta,sampler_Carta,a+float2(0,1./1024),0).r,
                    SAMPLE_TEXTURE2D_LOD(_Carta,sampler_Carta,a+1./1024,0).r)*128-60;
                float4 cielo=1-smoothstep(.10,.27,altura-i.base.y);
                float expuesto=lerp(lerp(cielo.x,cielo.y,f.x),lerp(cielo.z,cielo.w,f.x),f.y);
                float cobertura=smoothstep(.0005,.035,espesor - (1-_Deposito)*(.017+.039*Mota(xz*2.2)));
                // Viento y tránsito rompen la continuidad. Las zonas finas conservan el pigmento
                // del suelo, mientras los costados de los peñascos conservan su volumen.
                float islas = Mota(xz*1.16 + float2(1.4,3.2))*.70 + ruidoBorde*.30;
                float costra = smoothstep(.013,.072,espesor + (islas-.57)*.080);
                float terrones = saturate(.21+.76*smoothstep(.23,.77,islas));
                float opacidad = cobertura*expuesto*lerp(.31,1,costra)*lerp(1,terrones*.75,i.transito);
                clip(opacidad - .085);
                // Resolver la intersección con el hueco de la pata desde la cámara evita que la pisada se deslice
                // al mirar en rasante. La profundidad final se escribe en la misma posición del rayo de vista.
                float3 vista=GetWorldSpaceNormalizeViewDir(i.sitio);
                float2 porMetro=vista.xz/max(vista.y,.32);
                float maximo=espesor*.67*(1-i.forma.z);
                float marca=Marca(xz);
                float2 fondo=xz-porMetro*(marca*maximo);
                marca=(marca+Marca(fondo))*.5;
                float hundimiento=marca*maximo;
                float3 sitio=i.sitio-vista*(hundimiento/max(vista.y,.32));
                float3 n=normalize(i.normal);
                float2 vientos=normalize(float2(.8,.6));
                float onda=dot(xz,vientos)*7.8+2.2*Mota(xz*1.45);
                float3 cara=normalize(cross(ddy(sitio),ddx(sitio))); if(dot(cara,n)<0)cara=-cara;
                n=normalize(lerp(n,cara,saturate(.18+.62*marca)) + float3(vientos.x,0,vientos.y)*(.045*cos(onda)*(1-i.forma.z)));
                float4 clipEspacio=TransformWorldToHClip(sitio);
                o.profundidad=clipEspacio.z/clipEspacio.w;
                #if defined(SHADER_API_GLCORE) || defined(SHADER_API_GLES3) || defined(SHADER_API_GLES)
                    o.profundidad=o.profundidad*.5+.5;
                #endif
                if (normales)
                {
                    #if defined(_GBUFFER_NORMALS_OCT)
                        float2 octogonal = PackNormalOctQuadEncode(n);
                        o.color=half4(PackFloat2To888(saturate(octogonal*.5+.5)),0);
                    #else
                        o.color=half4(n,0);
                    #endif
                    return o;
                }
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    Light sol=GetMainLight(ComputeScreenPos(TransformWorldToHClip(sitio)));
                #else
                    Light sol=GetMainLight(TransformWorldToShadowCoord(sitio));
                #endif
                float luz=saturate(dot(n,sol.direction)) * sol.shadowAttenuation;
                float fibra=.95+.035*sin(onda)+.055*grano;
                // El cielo abierto enfría las cornisas y las huellas al abrigo del sol.
                half3 ambiente=lerp(half3(.105,.18,.32),half3(.27,.39,.59),saturate(n.y));
                half3 nieve=lerp(ambiente,half3(.91,.934,.94),luz)*fibra;
                // Costados protegidos y almohadillas compactadas reciben menos luz difusa.
                nieve*=lerp(1,.78,i.forma.z)*lerp(half3(1,1,1),half3(.62,.72,.84),marca);
                o.color=half4(MixFog(nieve,i.forma.w),saturate(opacidad*(1-.34*marca)));
                return o;
            }
            Superficie Frag(Salida i) { return SuperficieDeNieve(i, false); }
            Superficie Normales(Salida i) { return SuperficieDeNieve(i, true); }
        ENDHLSL
        Pass
        {
            Name "Nieve"
            Tags { "LightMode"="UniversalForwardOnly" }
            Cull Off ZWrite On ZTest LEqual
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            ENDHLSL
        }
        Pass
        {
            Name "Sello"
            Tags { "LightMode"="ImprimirHuellas" }
            Cull Off ZTest Always ZWrite Off Blend Off
            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex VertSello
            #pragma fragment FragSello
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct EntradaSello { float3 sitio:POSITION; float2 uv:TEXCOORD0; };
            struct SalidaSello { float4 clip:SV_POSITION; float2 uv:TEXCOORD0; half vida:TEXCOORD1; };
            SalidaSello VertSello(EntradaSello v)
            {
                SalidaSello o;
                o.clip=float4(v.sitio.xy,0.5,1);
                #if UNITY_UV_STARTS_AT_TOP
                    o.clip.y = -o.clip.y;
                #endif
                o.vida=v.sitio.z; o.uv=v.uv; return o;
            }
            float Almohadilla(float2 p, float2 centro, float2 radio)
            {
                return 1.0-smoothstep(.72,1.05,length((p-centro)/radio));
            }
            half4 FragSello(SalidaSello i):SV_Target
            {
                float2 uv=i.uv;
                float talon = max(Almohadilla(uv,float2(-.16,-.29),float2(.34,.33)),
                                  Almohadilla(uv,float2(.16,-.29),float2(.34,.33)));
                float dedos = max(Almohadilla(float2(abs(uv.x),uv.y),float2(.55,.21),float2(.19,.22)),
                                  Almohadilla(float2(abs(uv.x),uv.y),float2(.21,.49),float2(.18,.24)));
                float compresion = max(talon,dedos);
                clip(compresion-.015);
                return half4(i.vida,compresion,0,1);
            }
            ENDHLSL
        }
        // El entintado de la región toma sus siluetas de la profundidad y las normales opacas.
        // Todas las pasadas usan el mismo casquete y las mismas cavidades de pata que el color visible.
        Pass
        {
            Name "Nieve en profundidad y normales"
            Tags { "LightMode"="DepthNormalsOnly" }
            Cull Off ZTest LEqual ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Normales
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            ENDHLSL
        }
        Pass
        {
            Name "Profundidad de la nieve"
            Tags { "LightMode"="DepthOnly" }
            Cull Off ZTest LEqual ZWrite On ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Normales
            ENDHLSL
        }
    }
}
