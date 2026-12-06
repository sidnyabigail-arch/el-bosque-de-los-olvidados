Shader "ElBosque/Clima/Precipitación regional"
{
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent+20" "RenderType" = "Transparent" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            float4 _Rectangulo; // XZ mínimo y recíproco de la extensión del mapa.
            float4 _Foco;       // Centro de la caja móvil y segundos de juego.
            float4 _Ajuste;     // Nieve, densidad y amplitud del movimiento.
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "Precipitacion"
            Tags { "LightMode" = "UniversalForward" }
            Cull Off
            ZWrite Off
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag

            TEXTURE2D(_Carta);
            SAMPLER(sampler_Carta);
            struct Semilla { float3 azar : POSITION; float2 esquina : TEXCOORD0; float4 mezcla : COLOR; };
            struct Trazo { float4 posicion : SV_POSITION; float2 uv : TEXCOORD0; half4 tinte : TEXCOORD1; half copo : TEXCOORD2; };
            float Altura(float2 sitio)
            {
                float2 uv = (sitio - _Rectangulo.xy) * _Rectangulo.zw;
                return SAMPLE_TEXTURE2D_LOD(_Carta, sampler_Carta, uv, 0).r * 128.0 - 60.0;
            }
            float Cubierta(float2 sitio)
            {
                // El centro de una celda puede estar fuera aunque un borde de teja cruce la gota.
                // Dilatar un téxel en X/Z sella esos bordes; el canal crudo conserva el punto de impacto.
                float2 uv = (sitio - _Rectangulo.xy) * _Rectangulo.zw;
                float techo = 0;
                [unroll] for (int z = -1; z <= 1; z++)
                    [unroll] for (int x = -1; x <= 1; x++)
                        techo = max(techo, SAMPLE_TEXTURE2D_LOD(_Carta, sampler_Carta, uv + float2(x,z) / 1024.0, 0).r);
                return techo * 128.0 - 60.0 + .065;
            }
            float2 EnCaja(float2 sitio)
            {
                return _Foco.xz + (frac((sitio - _Foco.xz) / 32.0 + .5) - .5) * 32.0;
            }

            Trazo Vert(Semilla v)
            {
                Trazo o = (Trazo)0;
                if (v.mezcla.g > _Ajuste.y) { o.posicion = float4(2, 2, 2, 1); return o; }

                float t = _Foco.w;
                bool nieve = _Ajuste.x > .5;
                float2 viento = float2(.8, .6); // Suroeste a noreste, como en Dibujo.
                float2 base = v.azar.xz * 32.0;
                float velocidad = nieve ? lerp(.72, 1.24, v.mezcla.r) : lerp(8.6, 12.5, v.mezcla.r);
                float y = _Foco.y - 4.0 + 16.0 * frac(v.azar.y - (t * velocidad + _Foco.y - 4.0) / 16.0);
                // La integral de la ráfaga oscila suavemente sin arrastrar las semillas al mover la cámara.
                float oleada = dot(base, viento) * .33 - t * 1.5;
                float avance = nieve ? (.62 * t + .24 * sin(oleada)) * _Ajuste.z : t * 1.15;
                float2 sitio = EnCaja(base + viento * avance);
                if (nieve) sitio += float2(cos(t * 1.12 + v.azar.y * 30), sin(t + v.mezcla.r * 19)) * .23 * _Ajuste.z;

                float3 derecha = UNITY_MATRIX_I_V._m00_m10_m20;
                float3 arriba = UNITY_MATRIX_I_V._m01_m11_m21;
                float3 centro = float3(sitio.x, y, sitio.y);
                float2 radio;
                half3 color;
                float opacidad;
                if (nieve)
                {
                    float fase = v.azar.y * 38.7;
                    float giro = fase + t * lerp(.54,1.65,v.mezcla.r) * _Ajuste.z;
                    float inclina = fase * .53 + t * (.65 + 1.38*v.mezcla.b) * _Ajuste.z + .33*sin(t*1.24+fase);
                    float sg,cg,si,ci; sincos(giro,sg,cg); sincos(inclina,si,ci);
                    derecha = float3(cg,0,sg); arriba = float3(-sg*ci,si,cg*ci);
                    float agregada=step(.84,v.mezcla.b);
                    float tamano=lerp(.026,.069,v.mezcla.r) + agregada*.020;
                    radio=float2(tamano,tamano*(.85+.17*v.azar.x));
                    centro.xz+=float2(sin(giro*1.4),cos(giro*1.24))*(.085+.10*v.mezcla.r)*_Ajuste.z;
                    centro.y+=.10*sin(giro*2.1)*_Ajuste.z;
                    color=lerp(half3(.65,.76,.87),half3(1.02,1.04,1.02),.28+.68*abs(si));
                    opacidad=lerp(.64,.87,v.mezcla.b);
                    o.copo = 1.0 + floor(v.mezcla.b * 3.999);
                }
                else if (v.mezcla.b < .21)
                {
                    // La base queda quieta. Las gotas que escurren nacen en el lado exterior del alero,
                    // nunca se siembran dentro del cuarto que cubre el techo.
                    sitio = EnCaja(base);
                    float suelo = Altura(sitio);
                    float alero = max(max(Altura(sitio + float2(.29,0)), Altura(sitio - float2(.29,0))),
                                      max(Altura(sitio + float2(0,.29)), Altura(sitio - float2(0,.29))));
                    float edad = frac(t * lerp(.95, 1.72, v.mezcla.r) + v.azar.y);
                    centro = float3(sitio.x, suelo + .022, sitio.y);
                    bool gotera = alero > suelo + .85 && v.mezcla.r > .28;
                    if (gotera)
                    {
                        centro.y += (1.0 - edad * edad) * (min(alero - suelo, 7.0) - .12);
                        radio = float2(.012, .065);
                        opacidad = .55 * smoothstep(.02,.13,edad);
                    }
                    else
                    {
                        // Rebote corto en pareja sobre las tablas y piedras.
                        centro.xz += viento * ((v.mezcla.r - .5) * edad * .18);
                        centro.y += .29 * edad * (1.0 - edad);
                        radio = float2(.020, .035) * (1.0 - .58 * edad);
                        opacidad = .57 * (1.0 - smoothstep(.24,.85,edad));
                    }
                    color = half3(.57,.68,.69);
                }
                else
                {
                    radio = float2(lerp(.006, .013, v.mezcla.b), lerp(.095,.21,v.mezcla.r));
                    arriba = normalize(float3(-.8 * 1.15, velocidad, -.6 * 1.15));
                    derecha = normalize(cross(UNITY_MATRIX_I_V._m02_m12_m22, arriba));
                    color = half3(.55,.67,.68);
                    opacidad = lerp(.25,.42,v.mezcla.b);
                }
                float cota = nieve || v.mezcla.b >= .21 ? Cubierta(centro.xz) : Altura(centro.xz);
                float alturaTrazo = abs(arriba.y * radio.y) + abs(derecha.y * radio.x);
                opacidad *= smoothstep(cota - .006, cota + .050, centro.y - alturaTrazo);
                float2 borde = abs(centro.xz - _Foco.xz);
                opacidad *= 1.0 - smoothstep(13.0, 15.9, max(borde.x,borde.y));
                opacidad *= smoothstep(.30,.95,distance(centro,GetCameraPositionWS()));
                float3 posicion = centro + derecha * (radio.x * v.esquina.x) + arriba * (radio.y * v.esquina.y);
                o.posicion = TransformWorldToHClip(posicion);
                o.uv = v.esquina;
                o.tinte = half4(color,opacidad);
                return o;
            }
            float Placa(float2 p,float r,float borde)
            {
                float d=max(abs(p.x),dot(abs(p),float2(.5,.866)));
                return 1-smoothstep(r-borde,r+borde,d);
            }
            float Rama(float2 p, float borde)
            {
                // Plegado a un sector de sesenta grados: nervio central, dos ramas y un núcleo hexagonal.
                float angulo=atan2(p.y,p.x);
                float a=abs(frac(angulo*0.95492966+.5)-.5)*1.04719755;
                float2 q=length(p)*float2(cos(a),sin(a));
                float brazo=1-smoothstep(.060-borde,.060+borde,q.y+max(0.,q.x-.84)*1.8);
                float ramita=abs(q.y - (q.x-.43)*.67);
                float ramita2=abs(q.y - (q.x-.63)*.71);
                float ramas=(1-smoothstep(.037-borde,.037+borde,min(ramita,ramita2)))*smoothstep(.40,.47,q.x)*(1-smoothstep(.73,.84,q.x));
                return max(Placa(p,.19,borde),max(brazo,ramas));
            }
            half4 Frag(Trazo i) : SV_Target
            {
                if(i.copo>.5)
                {
                    float2 p=i.uv;
                    float borde=clamp(max(fwidth(p.x),fwidth(p.y))*.46,.012,.26);
                    float cobertura, luz;
                    if(i.copo<1.5){
                        cobertura=Placa(p,.72,borde); luz=.77+.19*Placa(p,.54,borde)+.09*step(0,p.y+.52*p.x);
                    } else if(i.copo<3.5){
                        cobertura=Rama(p,borde); luz=.88+.14*Placa(p,.25,borde);
                    } else {
                        float2 a=(p+float2(.18,-.03))*1.35;
                        float2 b=(p-float2(.27,.16))*1.93;
                        float2 girado=float2(.87*b.x-.49*b.y,.49*b.x+.87*b.y);
                        float ramificado=Rama(a,borde), segundo=Rama(girado,borde);
                        cobertura=max(ramificado,segundo*.86);
                        luz=.80+.13*ramificado+.10*segundo+.05*Placa(girado,.30,borde);
                    }
                    return half4(i.tinte.rgb*luz,cobertura*i.tinte.a);
                }
                float d = dot(i.uv,i.uv);
                half alfa = (1.0h - smoothstep(.16h, 1.0h, d)) * i.tinte.a;
                return half4(i.tinte.rgb, alfa);
            }
            ENDHLSL
        }

        Pass
        {
            Name "Altura"
            Tags { "LightMode" = "MapaDePrecipitacion" }
            Cull Off
            ZWrite Off
            ZTest Always
            Blend One One
            BlendOp Max
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex VertMapa
            #pragma fragment FragMapa
            struct Celda { float4 posicion : SV_POSITION; float altura : TEXCOORD0; };
            Celda VertMapa(float3 posicion : POSITION)
            {
                Celda o;
                float3 mundo = TransformObjectToWorld(posicion);
                float2 xy = ((mundo.xz - _Rectangulo.xy) * _Rectangulo.zw) * 2.0 - 1.0;
                #if UNITY_UV_STARTS_AT_TOP
                    xy.y = -xy.y;
                #endif
                o.posicion = float4(xy, .5, 1);
                o.altura = (mundo.y + 60.0) / 128.0;
                return o;
            }
            float FragMapa(Celda i) : SV_Target { return i.altura; }
            ENDHLSL
        }
    }
}
