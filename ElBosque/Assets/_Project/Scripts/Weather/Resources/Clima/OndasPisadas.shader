Shader "ElBosque/Clima/Ondas de las pisadas"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+4" "RenderType"="Transparent" }
        Pass
        {
            Name "Agua desplazada"
            Cull Off ZWrite Off ZTest LEqual Offset -1,-1
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            float4 _Apoyos[6], _Normales[6], _Avances[6], _Formas[6];
            float _RelojPisadas;

            struct Salida
            {
                float4 posicion : SV_POSITION;
                float2 uv : TEXCOORD0;
                float4 onda : TEXCOORD1; // edad normalizada, humedad, charco, giro
                float3 mundo : TEXCOORD2;
                float3 normal : TEXCOORD3;
                float gota : TEXCOORD4;
            };

            Salida Vert(float3 esquina : POSITION, float2 pieza : TEXCOORD0)
            {
                Salida o = (Salida)0;
                int ranura = (int)pieza.x;
                float4 apoyo = _Apoyos[ranura], n = _Normales[ranura], avance = _Avances[ranura], forma = _Formas[ranura];
                float edad = _RelojPisadas - apoyo.w;
                if (avance.w <= 0 || edad >= avance.w || pieza.y > forma.z) return o;
                float t = saturate(edad / avance.w);
                float3 costado = cross(n.xyz, avance.xyz);
                float3 mundo = apoyo.xyz + n.xyz * lerp(.018,.030,forma.y);
                o.uv = esquina.xy;
                o.onda = float4(t,n.w,forma.y,forma.w);
                o.normal = n.xyz;
                o.gota = forma.z == 0 ? -1 : pieza.y;
                if (pieza.y < .5)
                {
                    float ancho = lerp(.81,1.0,forma.y);
                    mundo += (costado * esquina.x * ancho + avance.xyz * esquina.y) * forma.x;
                }
                else
                {
                    float variacion = frac(forma.w * .43 + pieza.y * .618);
                    float giro = forma.w + pieza.y * 2.4;
                    float3 radial = cos(giro)*costado + sin(giro)*avance.xyz;
                    float salida = lerp(.60,.90,variacion) * lerp(.84,1.62,forma.y) * lerp(.75,1.1,n.w);
                    float3 lateral = radial * (.22 + variacion*.37 + .25*forma.y) - avance.xyz*.22;
                    // La gota nace en la pata y termina al volver a tocar el plano inclinado.
                    float altura = edad*(salida - 4.9*edad);
                    if (altura < 0) return (Salida)0;
                    mundo += radial * .025 + lateral * edad + n.xyz * altura;
                    float3 velocidad = lateral + n.xyz*(salida - 9.8*edad);
                    float3 vista = GetWorldSpaceNormalizeViewDir(mundo);
                    float3 derecha = cross(vista,velocidad);
                    if (dot(derecha,derecha) < .0001) derecha = UNITY_MATRIX_V[0].xyz;
                    derecha = normalize(derecha);
                    float3 eje = normalize(cross(derecha,vista));
                    float radio = lerp(.013,.022,variacion) * lerp(.85,1.24,forma.y);
                    mundo += radio * (derecha*esquina.x + eje*esquina.y*(1.15+.42*length(velocidad)));
                }
                o.mundo = mundo;
                o.posicion = TransformWorldToHClip(mundo);
                return o;
            }

            float Banda(float d, float ancho)
            {
                float borde = max(fwidth(d)*.75,.006);
                return 1-smoothstep(max(0.0,ancho-borde),ancho+borde,abs(d));
            }

            half4 Frag(Salida i) : SV_Target
            {
                Light sol = GetMainLight();
                float3 cielo = clamp(SampleSH(i.normal) + sol.color*.30, .22, 1.3);
                half3 cresta = cielo * half3(.79,.97,1.04) + half3(.12,.18,.20);
                half3 valle = half3(.025,.062,.068);
                if (i.gota > .5)
                {
                    float distancia = length(i.uv);
                    float silueta = 1-smoothstep(.75,1.0,distancia);
                    float brillo = 1-smoothstep(.08,.58,length(i.uv-float2(-.22,.26)));
                    half3 color = lerp(lerp(valle,cresta,.46),cresta,brillo);
                    return half4(color, silueta * (.58+.35*brillo) * smoothstep(.035,.32,i.onda.y));
                }

                // El hueco entre tablas y el borde de un peldaño interrumpen la película.
                float soporte = 1;
                // El perfil móvil prescinde de la textura de profundidad. Conserva allí el plano de contacto.
                if (_CameraDepthTexture_TexelSize.z > 4)
                {
                    float2 uvPantalla = GetNormalizedScreenSpaceUV(i.posicion);
                    float profundidad = SampleSceneDepth(uvPantalla);
                    #if !UNITY_REVERSED_Z
                        profundidad = lerp(UNITY_NEAR_CLIP_VALUE,1,profundidad);
                    #endif
                    float3 fondo = ComputeWorldSpacePosition(uvPantalla,profundidad,UNITY_MATRIX_I_VP);
                    soporte = 1-smoothstep(.068,.125,abs(dot(i.mundo-fondo,i.normal)));
                }

                float t = i.onda.x, charco = i.onda.z;
                float2 uv = i.uv;
                float angulo = atan2(uv.y,uv.x);
                float irregularidad = .025*sin(3*angulo+i.onda.w) + .018*sin(5*angulo-i.onda.w);
                float radio = length(uv) * (1 + irregularidad*lerp(1.65,.65,charco));
                float frente = .105 + .81*(1 - (1-t)*(1-t));
                float d = radio-frente;
                float costilla = Banda(d,.041);
                float surco = Banda(d+.072,.057);
                float eco = step(-.5,i.gota) * charco * smoothstep(.12,.30,t) * Banda(d+.215,.027);
                // Al inclinarse la superficie, una parte de la cresta recibe la luz y la opuesta se oscurece.
                float lado = .5 + .5*cos(angulo + .7 + .25*sin(i.onda.w));
                float reflejo = costilla * (.38 + .62*lado) + .48*eco;
                float sombra = surco * (.32+.26*(1-lado));
                // En una película somera el borde se rompe en dos lenguas cerca de la pata.
                // Al aumentar la profundidad vuelve a propagarse alrededor del apoyo entero.
                float lenguas = .66*cos(2*angulo+i.onda.w) + .38*sin(3*angulo-i.onda.w);
                float continuidad = lerp(.12+.88*smoothstep(-.66,.45,lenguas), 1, charco);
                float suma = reflejo+sombra;
                half3 color = lerp(valle,cresta,reflejo/max(.001,suma));
                float final = 1-smoothstep(.32,1,t);
                float fuerza = smoothstep(.012,.38,i.onda.y) * lerp(.84,.98,charco);
                return half4(color, saturate(suma * continuidad * final * fuerza * soporte));
            }
            ENDHLSL
        }
    }
}
