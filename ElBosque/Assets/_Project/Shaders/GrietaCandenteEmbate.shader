Shader "ElBosque/Conservador/Grieta candente del embate"
{
    Properties
    {
        _Longitud ("Largo en metros", Float) = 6
        _Frente ("Último punto abierto", Float) = -1
        _Cierre ("Comienzo del tramo caliente", Float) = -1
        _Presencia ("Presencia de la grieta", Range(0,1)) = 1
        _Radio ("Alcance de la quemadura", Float) = .45
        _Serena ("Movimiento reducido", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+3" "RenderPipeline"="UniversalPipeline" "DisableBatching"="True" }
        Pass
        {
            Name "Savia entre piedra quemada"
            Blend SrcAlpha OneMinusSrcAlpha
            Cull Off
            ZWrite Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float _Longitud, _Frente, _Cierre, _Presencia, _Radio, _Serena;
            CBUFFER_END
            struct Entrada { float2 uv : TEXCOORD0; };
            struct Salida { float4 pos : SV_POSITION; float2 p : TEXCOORD0; };

            Salida Vert(Entrada v)
            {
                Salida o;
                // El quad conserva el inicio en el mundo. Las UV se convierten a metros de adoquín.
                float margen=_Radio+.83;
                o.p=float2((v.uv.x*2.-1.)*margen,lerp(-margen,_Longitud+margen,v.uv.y));
                o.pos=TransformObjectToHClip(float3(o.p.x,0.,o.p.y));
                return o;
            }

            float Diente(float x) { return abs(frac(x)-.5)*2.; }

            float2 Semilla(float2 celda)
            {
                float3 n=frac(celda.xyx*float3(.1031,.11369,.13787));
                n+=dot(n,n.yzx+19.19);
                return frac((n.xx+n.yz)*n.zy);
            }

            // Distancia a la junta de la placa más cercana y claridad de su faceta.
            float2 Placas(float2 p)
            {
                float2 baseCelda=floor(p), f=frac(p);
                float a=8., b=8., cara=0.;
                [unroll] for(int y=-1;y<=1;y++)
                {
                    [unroll] for(int x=-1;x<=1;x++)
                    {
                        float2 k=float2(x,y);
                        float2 s=Semilla(baseCelda+k);
                        float2 r=k+.20+.60*s-f;
                        float d=dot(r,r);
                        if(d<a) { b=a; a=d; cara=.67*s.x+.19*r.x+.16*r.y; }
                        else b=min(b,d);
                    }
                }
                return float2(sqrt(b)-sqrt(a),saturate(cara));
            }

            #include "SeccionDelCauce.hlsl"

            half4 Frag(Salida i) : SV_Target
            {
                float2 p=i.p;
                float aa=clamp(max(fwidth(p.x),fwidth(p.y))*.70,.006,.045);
                float frente=clamp(_Frente,0.,_Longitud);
                float zFijo=clamp(p.y,0.,frente);
                float2 seccion=SeccionDelCauce(zFijo,_Longitud,_Radio);
                float xMundo=p.x;
                p.x-=seccion.x;
                float r=length(float2(p.x,p.y-zFijo));
                float lado=p.x<0. ? -1. : 1.;
                float z=p.y, absx=abs(p.x);
                // Los dientes mueven hasta 36 mm el labio: el límite naranja coincide con la cápsula de daño.
                float bordeRoto=.036*(Diente(2.23*z+lado*.61)-.5)*2.*.63
                              +.036*(Diente(6.49*z-lado*.36)-.5)*2.*.37;
                float borde=r-seccion.y+bordeRoto;
                float periodo=z*1.32+lado*.39;
                float sem=Semilla(float2(floor(periodo),lado)).x;
                float ramal=absx-seccion.y;
                float bifurca=frac(periodo)-(.18+.56*ramal+.18*Diente(4.7*ramal+sem));
                float longitudRama=.18+.20*sem;
                float ramas=(1.-smoothstep(.010,.018+aa,abs(bifurca)))*smoothstep(.015,.068,ramal)
                            *(1.-smoothstep(longitudRama-.06,longitudRama,ramal))
                            *smoothstep(.03,.17,z)*(1.-smoothstep(frente-.20,frente,z));
                clip(min(_Frente+.0001,_Presencia-.002));
                clip(max(.32-borde,ramas-.012));
                float2 placa=Placas(float2(p.x*3.05+.47*Diente(z*1.15),z*1.94+.67*p.x));
                float veta=1.-smoothstep(.034,.14+aa,placa.x);
                float anchoPiedra=.025+.093*placa.y+.025*Diente(z*3.51-lado*.33);
                // Dovelas arrancadas de su junta: trozos angulosos de anchura y orientación distintas.
                float za = z*1.44 + .31*lado + .13*Diente(z*.67);
                float tirada=Semilla(float2(floor(za),3.4*lado)).y;
                float flanco=frac(za)-(.35+.23*tirada);
                float lasca=saturate(1.-abs(flanco)*(flanco<0. ? 3.1 : 6.4));
                float cuerno=lasca*(.065+.17*tirada)*smoothstep(.08,.25,z)*(1.-smoothstep(frente-.30,frente,z));
                anchoPiedra+=cuerno;
                float cubierta=1.-smoothstep(anchoPiedra-.009,anchoPiedra+aa,borde);
                float juntaExterior=(1.-smoothstep(.037,.10,placa.x))*smoothstep(-.02,.045,borde);
                float pared=smoothstep(-.14,-.028,borde);
                float lapiz=1.-smoothstep(.012,.024+aa,abs(borde-.012));
                // El borde alto recibe luz fría del día. La pared partida recibe luz desde la savia por debajo.
                half3 canto=lerp(half3(.055,.028,.046),half3(.29,.18,.17),placa.y);
                canto+=half3(.18,.125,.092)*smoothstep(.035,.20,cuerno)*saturate(.55+flanco*5.);
                canto*=lerp(1.,.30,juntaExterior);
                canto+=half3(.12,.08,.07)*(1.-smoothstep(.006,.018+aa,abs(borde-anchoPiedra+.023)))*placa.y;
                float grieta=1.-smoothstep(-.010,aa,borde);
                half3 fria=lerp(canto,half3(.039,.019,.036)+half3(.052,.035,.041)*placa.y,grieta);
                fria*=1.-.45*veta*grieta;
                float cierre=clamp(_Cierre,0.,frente);
                float activo=clamp(z,cierre,frente);
                float2 vivo=SeccionDelCauce(activo,_Longitud,_Radio);
                float rVivo=length(float2(xMundo-vivo.x,z-activo));
                // Al pasar el cierre se conserva roca carbonizada, incluida la punta circular de la última brasa.
                float calor=(1.-smoothstep(-.025,.012+aa,rVivo-vivo.y+bordeRoto))*step(_Cierre,_Frente);
                float reloj=_Time.y*(1.-saturate(_Serena));
                float eje=.135*(Diente(z*.69+.06*sin(z*1.11))-.5)*2. + .063*sin(3.92*z);
                float ancho=.14+.059*sin(4.72*z+.33*sin(2.38*z));
                float corriente=1.-smoothstep(ancho*.45,ancho*1.75+aa,abs(p.x-eje));
                float interior=saturate(-borde/.27);
                float remanso=.5+.5*sin(4.14*z-1.08*reloj+2.43*p.x+1.48*sin(3.*p.x-.88*z));
                // Las costras rojas y sus juntas incandescentes dividen un lecho ondulado de savia.
                float costra=smoothstep(.22,.51,placa.x)*smoothstep(.18,.49,placa.y);
                float brasa=saturate(.19+.50*corriente+.19*remanso+veta*.41-costra*(.53-.24*corriente));
                brasa*=.67+.33*interior;
                half3 lecho=lerp(half3(.39,.022,.012),half3(1.25,.18,.017),smoothstep(.13,.55,brasa));
                lecho=lerp(lecho,half3(1.64,.54,.065),smoothstep(.47,.83,brasa));
                lecho=lerp(lecho,half3(2.12,1.33,.42),smoothstep(.81,1.,brasa)*(.28+.50*veta));
                // Algunas placas quedaron suspendidas sobre el líquido. El frente de cada faceta recoge luz abajo.
                // La franja de orilla sostiene más fragmentos; el centro se abre en pozas de anchuras distintas.
                float umbral=.11+.24*corriente + .13*interior - .25*placa.y;
                float placaFlotante=smoothstep(umbral,umbral+.075,placa.x)
                                    *smoothstep(.12,.34,placa.y+.22*pared)*(1.-.34*corriente);
                half3 caraTostada=lerp(half3(.073,.022,.029),half3(.32,.082,.038),placa.y);
                caraTostada+=half3(.64,.14,.018)*(1.-smoothstep(umbral+.04,umbral+.16,placa.x));
                lecho=lerp(lecho,caraTostada,placaFlotante*.92);
                lecho*=1.-.50*pared;
                float caraCaliente=(1.-smoothstep(.005,.024+aa,abs(borde+.042+.067*placa.y)))
                                 *(.12+.88*smoothstep(.15,.65,placa.y+lado*.07));
                lecho+=half3(1.05,.28,.034)*caraCaliente;
                half3 color=lerp(fria,lecho,calor*grieta);
                color+=half3(.36,.07,.012)*lapiz*calor;
                color=lerp(half3(.073,.038,.057),color,cubierta);
                // Los ramales exteriores son líneas oscuras de fractura, fuera de la superficie que quema.
                float alpha=max(cubierta*(.65+.35*max(grieta,calor)),.62*ramas)*_Presencia;
                return half4(color, alpha);
            }
            ENDHLSL
        }
    }
}
