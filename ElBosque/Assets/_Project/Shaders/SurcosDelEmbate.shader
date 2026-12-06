Shader "ElBosque/Conservador/Surcos del embate"
{
    Properties
    {
        [HDR] _BaseColor ("Savia", Color) = (1, .63, .12, 1)
        _Radio ("Radio de contacto", Float) = .67
        _Longitud ("Recorrido en metros", Float) = 5
        _Carga ("Tensión del aviso", Float) = 0
        _Frente ("Posición de la falda en metros", Float) = -1
        _Recogida ("Recogida del manto", Range(0,1)) = 0
        _Fibra ("Cara de la fibra", Float) = 0
        _Serena ("Movimiento reducido", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+2" "RenderPipeline"="UniversalPipeline" "DisableBatching"="True" }
        Pass
        {
            Name "Surcos de la falda"
            Blend SrcAlpha OneMinusSrcAlpha
            Cull Off
            ZWrite Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float _Radio, _Longitud, _Carga, _Frente, _Recogida, _Fibra, _Serena;
            CBUFFER_END
            struct Entrada { float2 uv : TEXCOORD0; };
            struct Salida { float4 pos : SV_POSITION; float2 p : TEXCOORD0; };

            Salida Vert(Entrada v)
            {
                Salida o;
                // Ambas geometrías se expresan desde el pie original, con Z hacia el extremo anunciado.
                float2 piso = float2((v.uv.x * 2.-1.) * (_Radio+.24),
                                      lerp(-_Radio-.11, _Longitud+_Radio+.11, v.uv.y));
                float3 p = float3(piso.x, 0., piso.y);
                o.p = piso;
                if (_Fibra != 0.)
                {
                    float lado = _Fibra;
                    float t = v.uv.y;
                    float cola = min(_Frente + .04, lado < 0. ? 3.85 : 2.85);
                    float onda = sin(5.8*t + .70*_Frente + lado);
                    float abre = sin(3.14159*t);
                    float ancho = (.13 + .038*abre) * (1.-t*t) * (.80+.20*abre);
                    float x = lado*(.43+.46*abre+.22*t)+.13*onda*abre;
                    float y = .61 - .28*t + (lado<0. ? .47 : .22)*abre + .12*onda*abre;
                    // El filo gira como una lámina de corteza; sus extremos se afinan durante la recogida.
                    p = float3(x+(v.uv.x*2.-1.)*ancho, y+(v.uv.x*2.-1.)*ancho*(.55+onda),
                               _Frente-.15-t*cola);
                    p.y *= 1.-.58*_Recogida;
                    o.p = v.uv;
                }
                o.pos = TransformObjectToHClip(p);
                return o;
            }

            float Borde(float d, float ancho, float aa)
            {
                return 1.-smoothstep(ancho, ancho+aa, abs(d));
            }

            half4 Frag(Salida i) : SV_Target
            {
                float2 p=i.p;
                float recogida = 1.-smoothstep(.04,1.,_Recogida);
                half3 miel = lerp(_BaseColor.rgb, half3(1.,.90,.70), .39);
                if (_Fibra != 0.)
                {
                    float filo = saturate(1. - abs(p.x-.31-.09*sin(8.*p.y))*4.);
                    float brillo = saturate(1.-p.y)*(.40 + .6*filo);
                    float largo = smoothstep(.20,.82,_Frente);
                    half3 cuerpo = lerp(half3(.25,.115,.23), half3(.92,.65,.50), p.x);
                    return half4(lerp(cuerpo,miel*(1.22+.93*brillo),filo),
                                 (.90-.43*p.y)*smoothstep(0.,.07,p.y)*(1.-smoothstep(.74,1.,p.y))*largo*recogida);
                }
                float z = p.y;
                float fin = clamp(z, 0., _Longitud);
                float lateral = length(float2(p.x, z-fin));
                float aa = clamp(max(fwidth(p.x),fwidth(z))*.75,.008,.060);
                float lado = sign(p.x);
                float grano = .015*sin(10.3*z + lado) + .009*sin(24.*z-.5*lado);
                float borde = lateral - _Radio + grano;
                // El contorno completo se entiende desde que se fija el ataque; la savia indica el sentido.
                float lacre = Borde(borde,.054,aa);
                float veta = Borde(borde+.012,.019,aa);
                float avance = saturate((z+_Radio)/(_Longitud+2.*_Radio));
                float carga = lerp(smoothstep(avance-.08,avance+.055,_Carga*1.15),_Carga,_Serena);
                float paso = _Frente<0. ? 0. : 1.-smoothstep(_Frente-.24,_Frente+.08,z);
                float centro = 1.-smoothstep(_Radio-.05,_Radio+.06,lateral);
                float relieve = .08 + .06 * saturate(1.-lateral/_Radio);
                // Pequeños cortes oblicuos bifurcan el surco en la cara interior; no cruzan la salida lateral.
                float ciclo = frac(z*1.29+lado*.23);
                float semilla = (_Radio - abs(p.x)) - (.025 + .23*ciclo*ciclo);
                float barba = Borde(semilla,.016,aa)*smoothstep(.12,.26,ciclo)*(1.-smoothstep(.75,1.,ciclo));
                float interior = smoothstep(-.03,.16,z)*(1.-smoothstep(_Longitud-.16,_Longitud+.04,z));
                float tallo = barba*interior;
                float surco = max(lacre,.64*tallo);
                float oro = saturate(veta*(.38+.62*carga)+.70*tallo*carga);
                // A la espalda ya pasó el cuerpo. Quedan dos arañazos oscuros en las losas.
                float marca = abs(p.x)-(.29+.064*sin(z*3.2+lado));
                float raspado = Borde(marca,.030,aa)*paso*interior;
                float tinta = max(surco*(1.-.64*paso), .58*raspado);
                float alpha = max(tinta, centro*relieve*(1.-paso)) * recogida;
                half3 umbria = half3(.118,.048,.077);
                half3 color = lerp(umbria, miel*(1.10+.42*carga), oro*(1.-.77*paso));
                return half4(color, alpha);
            }
            ENDHLSL
        }
    }
}
