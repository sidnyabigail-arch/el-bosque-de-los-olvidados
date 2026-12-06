Shader "ElBosque/Ambiente/Alas del jardín"
{
    Properties { _Atlas ("Pigmentos de las alas y hojas", 2D) = "white" {} }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="AlphaTest+5" "RenderType"="Opaque" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_Atlas); SAMPLER(sampler_Atlas);
        CBUFFER_START(UnityPerMaterial)
            float4 _EstadoAlas, _GatoAlas;
        CBUFFER_END
        struct Entrada
        {
            float3 local : POSITION;
            float2 uv : TEXCOORD0;
            float4 a : TEXCOORD1;
            float4 b : TEXCOORD2;
            float4 c : TEXCOORD3;
            float4 datos : TEXCOORD4;
        };
        struct Salida
        {
            float4 pos : SV_POSITION;
            float2 uv : TEXCOORD0;
            float3 mundo : TEXCOORD1;
            float niebla : TEXCOORD2;
        };
        float2 Girar(float2 p, float a)
        {
            float sn,cs; sincos(a,sn,cs);
            return float2(cs*p.x-sn*p.y,sn*p.x+cs*p.y);
        }

        // Cada tramo nace y muere en una flor real. La curva lateral y su tangente se
        // calculan con los mismos parámetros para que el tórax mire siempre hacia donde vuela.
        float3 Vuelo(Entrada i, float t, float3 modelo)
        {
            float semilla = i.a.w, amplitud = _EstadoAlas.w;
            float ciclo = t * i.datos.z + semilla * 12.73;
            float u = frac(ciclo);
            float visita = floor(ciclo/3);
            int tramo = (int)fmod(floor(ciclo),3.0);
            float3 salida = tramo==0 ? i.a.xyz : (tramo==1 ? i.b.xyz : i.c.xyz);
            float3 llegada = tramo==0 ? i.b.xyz : (tramo==1 ? i.c.xyz : i.a.xyz);
            float3 previo = tramo==0 ? i.c.xyz : (tramo==1 ? i.a.xyz : i.b.xyz);
            float3 rumbo = llegada - salida;
            float2 avance = rumbo.xz / max(.01,length(rumbo.xz));
            float2 lado = float2(avance.y, -avance.x);
            float reposo = .14 + .12 * (.5+.5*sin(i.datos.w+tramo*1.7+visita*.91));
            float eta = saturate((u-reposo)/(1-reposo));
            float s = eta*eta*(3-2*eta);
            float arco = sin(s*PI), fase = i.datos.w;
            float curvatura = (.34 + .35*semilla) * sin(fase+tramo*2.123+visita*.83);
            float holgura = .11 * amplitud;
            float ondeo = sin(s*6.0+fase+tramo+visita*.63);
            float3 p = lerp(salida,llegada,s);
            p.xz += lado * arco * (curvatura + holgura*ondeo);
            p.y += arco * (.30 + .42*semilla + .11*sin(s*10.0+fase)*amplitud);
            float2 tangente = rumbo.xz + lado * (PI*cos(s*PI)*(curvatura+holgura*ondeo)
                                                  + arco*holgura*6.0*cos(s*6.0+fase+tramo+visita*.63));
            float2 anterior = salida.xz - previo.xz;
            float orientacion = atan2(tangente.x,tangente.y);
            float entrada = atan2(anterior.x,anterior.y);
            float giro = atan2(sin(orientacion-entrada),cos(orientacion-entrada));
            float guiada = entrada+giro*smoothstep(0,reposo,u);
            float3 mundo = TransformObjectToWorld(p);
            float2 peligro = mundo.xz - _GatoAlas.xz;
            float alarma = 1-smoothstep(.28,2.1,distance(mundo,_GatoAlas.xyz));
            float2 fuga = peligro / max(length(peligro),.04);
            float2 direccion = float2(sin(guiada),cos(guiada));
            direccion = normalize(direccion + fuga*(1.48*alarma)+float2(.001,0));
            mundo.xz += fuga*(1.05*alarma);
            mundo.y += .72*alarma;
            float activo = max(alarma,smoothstep(.03,.23,eta)*(1-smoothstep(.80,1,eta)));
            float vueloBatido = .55+.45*sin(12.0*s + fase); // breves planeos entre los batidos
            float batido = sin(t*(23+10*semilla) + fase + .44*sin(2*t+fase));
            float angulo = lerp(1.15+.12*sin(t*2+fase), .30 + batido*(.19+.61*vueloBatido)*amplitud, activo);
            if (i.uv.y > .50)
            {
                float dorsal = i.uv.y>.75 ? 1 : .86;
                float2 ala = Girar(float2(abs(modelo.x),modelo.y),angulo*dorsal);
                modelo.x = sign(modelo.x)*ala.x;
                modelo.y = ala.y;
            }
            modelo.xy = Girar(modelo.xy, (curvatura*arco*.53+.14*sin(s*8+fase)*arco)*amplitud);
            modelo.zy = Girar(modelo.zy, .28*cos(s*PI)*activo);
            mundo.xz += float2(direccion.y,-direccion.x)*modelo.x + direccion*modelo.z;
            mundo.y += modelo.y;
            return mundo;
        }

        // Las luna y las esfinges acuden al farol encendido. El rumbo es la tangente a su elipse,
        // que se abre, sube y cambia de radio al acercarse al cristal.
        float3 Polilla(Entrada i, float t, float3 modelo)
        {
            float fase=i.datos.w, sem=i.a.w, amplitud=_EstadoAlas.w;
            float signo=sem<.5?-1:1;
            float giro=signo*t*(1.18+.69*sem)+fase;
            float radio=.36+.22*sem+.11*cos(giro*.63+fase);
            float3 centro=TransformObjectToWorld(i.a.xyz);
            float2 elipse=float2(cos(giro),sin(giro)*.78);
            centro.xz+=elipse*radio;
            centro.y+=.16*sin(1.7*giro+fase)+.085*cos(.72*giro);
            float2 rumbo=normalize(signo*(radio*float2(-sin(giro),.78*cos(giro))-.0693*sin(giro*.63+fase)*elipse));
            if(i.uv.y>.5)
            {
                float ala=.38+amplitud*(.32+.25*cos(giro*.67+fase))*sin(t*(31+10*sem)+fase);
                float2 doblada=Girar(float2(abs(modelo.x),modelo.y),ala*(i.uv.y>.75?1:.75));
                modelo.xy=float2(sign(modelo.x)*doblada.x,doblada.y);
            }
            modelo.xy=Girar(modelo.xy,-signo*(.19+.12*cos(giro))*amplitud);
            modelo.zy=Girar(modelo.zy,signo*.17*cos(1.7*giro+fase));
            centro.xz+=float2(rumbo.y,-rumbo.x)*modelo.x+rumbo*modelo.z;
            centro.y+=modelo.y;
            return centro;
        }

        float3 Petalo(Entrada i, float t, float3 modelo)
        {
            float sem = i.a.w, fase = i.datos.w;
            float giro = t*(.85+sem*.80)+fase;
            float caida = frac(t*(.135+.09*sem)+sem);
            modelo.xy = Girar(modelo.xy, giro + .55*sin(giro*1.4+fase));
            modelo.xz = Girar(modelo.xz, fase+.70*giro);
            modelo.yz = Girar(modelo.yz, .5*sin(giro+fase));
            float3 p = TransformObjectToWorld(i.a.xyz);
            p.xz += float2(sin(t*.72+fase)*.27 + caida*.56,cos(t*.64+fase)*.22+caida*.25);
            p.y += 1.82*(1-caida);
            // La hoja entra y aterriza reduciendo la silueta únicamente en los extremos.
            return p + modelo*(smoothstep(0,.06,caida)*(1-smoothstep(.91,1,caida)));
        }

        Salida Vert(Entrada i)
        {
            Salida o;
            bool oculto = (i.c.w==1 && _EstadoAlas.z>.5) || (i.c.w>=2 && _EstadoAlas.z<.5)
                || (i.c.w==3 && _GatoAlas.w<.5);
            if (i.b.w>_EstadoAlas.y || oculto)
            { o.pos=float4(2,2,2,1);o.uv=0;o.mundo=0;o.niebla=0;return o; }
            o.mundo=i.datos.x<.5?Vuelo(i,_EstadoAlas.x,i.local):
                (i.datos.x>1.5?Polilla(i,_EstadoAlas.x,i.local):Petalo(i,_EstadoAlas.x,i.local));
            o.uv=i.uv;o.pos=TransformWorldToHClip(o.mundo);o.niebla=ComputeFogFactor(o.pos.z);
            return o;
        }
        ENDHLSL
        Pass
        {
            Name "Alas articuladas"
            Tags { "LightMode"="UniversalForward" }
            Cull Off ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            half4 Frag(Salida i):SV_Target
            {
                half3 color = SAMPLE_TEXTURE2D(_Atlas,sampler_Atlas,i.uv).rgb;
                float3 n = normalize(cross(ddy(i.mundo),ddx(i.mundo)));
                Light luz = GetMainLight(TransformWorldToShadowCoord(i.mundo));
                half cara = .70h + .30h*abs(dot(n,luz.direction));
                half3 entorno = max(SampleSH(half3(0,1,0)),half3(.19,.19,.22));
                half3 luzPintada = min(half3(1.25,1.25,1.25),.29h+entorno*.49h+luz.color*(.26h+.46h*luz.shadowAttenuation)*cara);
                return half4(MixFog(color*luzPintada,i.niebla),1);
            }
            ENDHLSL
        }

        // El contorno, la bruma y el foco tienen que leer exactamente la misma ala que el pase de color.
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            Cull Off ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Profundidad
            float Profundidad(Salida i) : SV_Target { return i.pos.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormals" }
            Cull Off ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Normal
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            half4 Normal(Salida i) : SV_Target
            {
                float3 n = SafeNormalize(cross(ddy(i.mundo), ddx(i.mundo)));
                #if defined(_GBUFFER_NORMALS_OCT)
                    float2 oct = saturate(PackNormalOctQuadEncode(n) * .5 + .5);
                    return half4(PackFloat2To888(oct), 0);
                #else
                    return half4(n, 0);
                #endif
            }
            ENDHLSL
        }
    }
}
