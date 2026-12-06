// Desenfoque de maqueta (frente D del plan «Luz viva»). Lo dibuja FocusBlurFeature en cuatro pases:
//   0 Reducción   imagen completa → media resolución: color y círculo de confusión (CoC) de cada bloque de 2×2;
//   1 Discos      campo lejano y campo cercano, premultiplicados por su cobertura (dos salidas);
//   2 Filtro      tienda 3×3 sobre las dos capas;
//   3 Composición resolución completa: nítido, capa lejana según el CoC de cada píxel y capa cercana encima.
// El CoC va en píxeles de media resolución, con signo: positivo detrás del foco, negativo delante, 0 en la franja nítida.
// La profundidad de vista sale de las filas z y w de la proyección de GPU (_DesenfoqueProyeccion), así que vale igual
// en ortográfica (ISO), en perspectiva (TER, INS) y con la matriz mezclada de las transiciones.
Shader "Hidden/ElBosque/Desenfoque"
{
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" }
        ZWrite Off
        ZTest Always
        Cull Off
        Blend Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"

        TEXTURE2D_X_FLOAT(_DesenfoqueProfundidad);
        TEXTURE2D(_DesenfoqueLejos);
        TEXTURE2D(_DesenfoqueCerca);

        // (m22, m23, m32, m33) de la proyección de GPU.
        float4 _DesenfoqueProyeccion;
        // (profundidad donde empieza, 1 / rampa en metros, radio máximo en píxeles de media resolución, 0).
        float4 _DesenfoqueLejosParams;
        float4 _DesenfoqueCercaParams;
        // (1 / ancho medio, 1 / alto medio, 1 / ancho completo, 1 / alto completo) y los tamaños en píxeles.
        float4 _DesenfoqueTexel;
        float4 _DesenfoqueTamano;
        // (umbral HDR, ganancia, 0, 0) de los puntos brillantes.
        float4 _DesenfoqueBrillos;
        // Núcleo de discos: xy en el disco unidad, z = distancia al centro. El centro va primero.
        float4 _DesenfoqueNucleo[64];
        float _DesenfoqueMuestras;

        // Tope del color HDR que entra en el desenfoque: evita que un valor desbocado llene un disco entero.
        #define DESENFOQUE_TOPE 64.0
        #define DESENFOQUE_ESCALA_HDR 3.0

        // Profundidad a lo largo de la vista, en metros, de un valor del búfer de profundidad.
        float ProfundidadDeVista(float raw)
        {
        #if UNITY_REVERSED_Z
            float z = raw;
        #else
            float z = lerp(UNITY_NEAR_CLIP_VALUE, 1.0, raw);
        #endif
            float4 p = _DesenfoqueProyeccion;
            // z_ndc = (m22·zv + m23) / (m32·zv + m33)  →  zv = (m23 − z·m33) / (z·m32 − m22); la vista mira hacia −z.
            return (z * p.w - p.y) / (z * p.z - p.x);
        }

        // CoC con signo de una profundidad. La rampa es suave (smoothstep): el desenfoque empieza sin escalón.
        float CirculoDeConfusion(float profundidad)
        {
            float lejos = smoothstep(0.0, 1.0, (profundidad - _DesenfoqueLejosParams.x) * _DesenfoqueLejosParams.y) * _DesenfoqueLejosParams.z;
            float cerca = smoothstep(0.0, 1.0, (_DesenfoqueCercaParams.x - profundidad) * _DesenfoqueCercaParams.y) * _DesenfoqueCercaParams.z;
            return lejos - cerca;
        }

        float CocEnPixel(int2 p)
        {
            return CirculoDeConfusion(ProfundidadDeVista(LOAD_TEXTURE2D_X(_DesenfoqueProfundidad, p).r));
        }

        // Comprimir antes de promediar limita cuánto invade un vidrio HDR su marco o un reflejo las juntas.
        // La misma escala en los tres canales conserva el tono. Se recupera el HDR justo antes de Bloom.
        float3 ComprimirColor(float3 c)
        {
            return c / (DESENFOQUE_ESCALA_HDR + Max3(c.r, c.g, c.b));
        }

        float3 RecuperarColor(float3 c)
        {
            return DESENFOQUE_ESCALA_HDR * c / max(1e-5, 1.0 - Max3(c.r, c.g, c.b));
        }

        // Convertir una vez por disco el intervalo HDR del perfil al mismo espacio que las muestras.
        float2 IntervaloDeBrillo()
        {
            float umbral = _DesenfoqueBrillos.x;
            float inicio = umbral / (DESENFOQUE_ESCALA_HDR + umbral);
            float fin = (umbral + 2.0) / (DESENFOQUE_ESCALA_HDR + umbral + 2.0);
            return float2(inicio, rcp(max(fin - inicio, 1e-5)));
        }

        float PesoDeBrillo(float3 c, float2 intervalo)
        {
            return 1.0 + _DesenfoqueBrillos.y * saturate((Max3(c.r, c.g, c.b) - intervalo.x) * intervalo.y);
        }

        struct Capas
        {
            float4 lejos : SV_Target0;
            float4 cerca : SV_Target1;
        };
        ENDHLSL

        Pass
        {
            Name "Reduccion"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            float4 Frag(Varyings input) : SV_Target
            {
                int2 base = int2(input.positionCS.xy) * 2;
                int2 tope = int2(_DesenfoqueTamano.xy) - 1;
                int2 p0 = min(base, tope);
                int2 p1 = min(base + int2(1, 0), tope);
                int2 p2 = min(base + int2(0, 1), tope);
                int2 p3 = min(base + int2(1, 1), tope);

                float3 c0 = ComprimirColor(clamp(LOAD_TEXTURE2D_X(_BlitTexture, p0).rgb, 0.0, DESENFOQUE_TOPE));
                float3 c1 = ComprimirColor(clamp(LOAD_TEXTURE2D_X(_BlitTexture, p1).rgb, 0.0, DESENFOQUE_TOPE));
                float3 c2 = ComprimirColor(clamp(LOAD_TEXTURE2D_X(_BlitTexture, p2).rgb, 0.0, DESENFOQUE_TOPE));
                float3 c3 = ComprimirColor(clamp(LOAD_TEXTURE2D_X(_BlitTexture, p3).rgb, 0.0, DESENFOQUE_TOPE));
                float4 k = float4(CocEnPixel(p0), CocEnPixel(p1), CocEnPixel(p2), CocEnPixel(p3));

                // El bloque toma el CoC de mayor tamaño; su color, la media de los píxeles del mismo lado del foco. Así
                // un bloque partido entre el gato (nítido) y el fondo (borroso) no lleva el color del gato al fondo.
                float lejos = max(max(k.x, k.y), max(k.z, k.w));
                float cerca = min(min(k.x, k.y), min(k.z, k.w));
                float coc = -cerca > lejos ? cerca : lejos;
                float4 w = coc > 0.0 ? step(0.5 * coc, k) : (coc < 0.0 ? step(k, 0.5 * coc) : float4(1.0, 1.0, 1.0, 1.0));
                float3 color = (c0 * w.x + c1 * w.y + c2 * w.z + c3 * w.w) / max(dot(w, 1.0), 1.0);
                return float4(max(color, 0.0), coc);
            }
            ENDHLSL
        }

        Pass
        {
            Name "Discos"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            Capas Frag(Varyings input)
            {
                float2 uv = input.texcoord;
                float2 texel = _DesenfoqueTexel.xy;
                int n = (int)_DesenfoqueMuestras;
                float2 intervaloBrillo = IntervaloDeBrillo();
                float4 centro = SAMPLE_TEXTURE2D_X_LOD(_BlitTexture, sampler_PointClamp, uv, 0);

                Capas o;
                o.lejos = 0.0;
                o.cerca = 0.0;

                // Campo lejano: el núcleo se escala al CoC del centro. Cada muestra cuenta con el menor de los dos CoC
                // (lo nítido y lo cercano no se reparten sobre el fondo) y solo si ese radio llega hasta el centro.
                // Lectura bilineal donde los texeles vecinos tienen el mismo CoC (fondo continuo: suave, sin bloques) y
                // puntual en los bordes de profundidad: la bilineal mezclaría allí un texel nítido con uno del fondo antes
                // de comparar sus CoC y dejaría un rastro del color del sujeto en el fondo (revisión de Codex, 2026-11-29).
                float r = centro.a;
                UNITY_BRANCH
                if (r > 0.25)
                {
                    float4 suma = 0.0;
                    UNITY_LOOP
                    for (int i = 0; i < n; i++)
                    {
                        float3 nk = _DesenfoqueNucleo[i].xyz;
                        float2 at = uv + nk.xy * (r * texel);
                        float4 s = SAMPLE_TEXTURE2D_X_LOD(_BlitTexture, sampler_LinearClamp, at, 0);
                        float4 sp = SAMPLE_TEXTURE2D_X_LOD(_BlitTexture, sampler_PointClamp, at, 0);
                        s = abs(s.a - sp.a) < 0.25 ? s : sp;
                        float w = saturate(min(r, s.a) - nk.z * r + 1.0) * PesoDeBrillo(s.rgb, intervaloBrillo);
                        suma += float4(s.rgb, 1.0) * w;
                    }
                    float presencia = smoothstep(0.25, 1.0, r);
                    o.lejos = float4(suma.rgb / max(suma.a, 1e-4) * presencia, presencia);
                }

                // Campo cercano: lo de delante se reparte por su propio radio y tapa lo que hay detrás. La cobertura es la
                // parte del disco de ese radio que llenan muestras cercanas: 1 dentro de un objeto, ~0,5 en su borde.
                float rc = _DesenfoqueCercaParams.z;
                UNITY_BRANCH
                if (rc > 0.25)
                {
                    float4 suma = 0.0;
                    float cubre = 0.0;
                    float radios = 0.0;
                    UNITY_LOOP
                    for (int i = 0; i < n; i++)
                    {
                        float3 nk = _DesenfoqueNucleo[i].xyz;
                        float4 s = SAMPLE_TEXTURE2D_X_LOD(_BlitTexture, sampler_LinearClamp, uv + nk.xy * (rc * texel), 0);
                        float cs = -s.a;
                        float w = saturate(cs - nk.z * rc + 1.0) * saturate(cs * 2.0 - 1.0);
                        suma += float4(s.rgb, 1.0) * (w * PesoDeBrillo(s.rgb, intervaloBrillo));
                        cubre += w;
                        radios += w * cs;
                    }
                    UNITY_BRANCH
                    if (cubre > 1e-3)
                    {
                        float media = radios / cubre;
                        float esperado = 0.0;
                        UNITY_LOOP
                        for (int j = 0; j < n; j++)
                            esperado += saturate(media - _DesenfoqueNucleo[j].z * rc + 1.0);
                        float alfa = saturate(cubre / max(esperado, 1.0));
                        o.cerca = float4(suma.rgb / max(suma.a, 1e-4) * alfa, alfa);
                    }
                }
                return o;
            }
            ENDHLSL
        }

        Pass
        {
            Name "Filtro"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            Capas Frag(Varyings input)
            {
                // Cuatro lecturas bilineales en las diagonales a medio texel = tienda 3×3. En capas premultiplicadas, lo
                // que no tiene cobertura (alfa 0) no tiñe a sus vecinos.
                float2 uv = input.texcoord;
                float2 t = _DesenfoqueTexel.xy * 0.5;
                Capas o;
                o.lejos = 0.25 * (SAMPLE_TEXTURE2D_LOD(_DesenfoqueLejos, sampler_LinearClamp, uv + float2(-t.x, -t.y), 0)
                                + SAMPLE_TEXTURE2D_LOD(_DesenfoqueLejos, sampler_LinearClamp, uv + float2(t.x, -t.y), 0)
                                + SAMPLE_TEXTURE2D_LOD(_DesenfoqueLejos, sampler_LinearClamp, uv + float2(-t.x, t.y), 0)
                                + SAMPLE_TEXTURE2D_LOD(_DesenfoqueLejos, sampler_LinearClamp, uv + float2(t.x, t.y), 0));
                o.cerca = 0.25 * (SAMPLE_TEXTURE2D_LOD(_DesenfoqueCerca, sampler_LinearClamp, uv + float2(-t.x, -t.y), 0)
                                + SAMPLE_TEXTURE2D_LOD(_DesenfoqueCerca, sampler_LinearClamp, uv + float2(t.x, -t.y), 0)
                                + SAMPLE_TEXTURE2D_LOD(_DesenfoqueCerca, sampler_LinearClamp, uv + float2(-t.x, t.y), 0)
                                + SAMPLE_TEXTURE2D_LOD(_DesenfoqueCerca, sampler_LinearClamp, uv + float2(t.x, t.y), 0));
                return o;
            }
            ENDHLSL
        }

        Pass
        {
            Name "Composicion"

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            float4 Frag(Varyings input) : SV_Target
            {
                int2 p = int2(input.positionCS.xy);
                float4 nitido = LOAD_TEXTURE2D_X(_BlitTexture, p);
                float coc = CocEnPixel(p);
                float2 uv = input.texcoord;
                float4 lejos = SAMPLE_TEXTURE2D_LOD(_DesenfoqueLejos, sampler_LinearClamp, uv, 0);
                float4 cerca = SAMPLE_TEXTURE2D_LOD(_DesenfoqueCerca, sampler_LinearClamp, uv, 0);

                // Capa lejana solo donde este píxel está detrás del foco y la capa tiene algo: los píxeles nítidos se
                // quedan con su propio color y su contorno.
                float mezcla = smoothstep(0.25, 1.0, coc) * saturate(lejos.a * 8.0);
                if (mezcla == 0.0 && cerca.a == 0.0) return nitido;
                float3 color = lerp(ComprimirColor(max(nitido.rgb, 0.0)), lejos.rgb / max(lejos.a, 1e-4), mezcla);
                // Capa cercana encima de todo (premultiplicada).
                color = color * (1.0 - cerca.a) + cerca.rgb;
                return float4(RecuperarColor(color), nitido.a);
            }
            ENDHLSL
        }
    }
    Fallback Off
}
