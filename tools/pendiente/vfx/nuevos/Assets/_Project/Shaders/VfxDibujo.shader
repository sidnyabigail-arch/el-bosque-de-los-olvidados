// Partículas de los efectos del juego (Scripts/Vfx): formas grandes con borde limpio, como dibujadas, en vez de nubes difusas.
// Un solo material para todos los efectos (atlas de formas generado por código en VfxAtlas.cs; cada capa elige su celda con el
// módulo Texture Sheet Animation), así las capas que coinciden en pantalla pueden dibujarse juntas.
//
// Atlas: A = campo de la forma (0,5 en su contorno, 1 en su centro, 0 lejos), R = luz (1) y sombra (0) dentro de la forma,
// G = pincelada (variación suave alrededor de 1).
// Datos por partícula (Custom1 del sistema, en TEXCOORD0.zw y TEXCOORD1.xy):
//   x  erosión: 0 = la forma entera, 1 = comida hasta desaparecer; se come desde el contorno, con el borde que trae el campo;
//   y  suavidad del contorno: 0 = un píxel, 1 = degradado de todo el campo (resplandores con la celda Disco);
//   z  cuerpo: 0 = color plano (luces), 1 = dos tonos y borde oscuro (polvo, astillas, tierra);
//   w  suma: 0 = mezcla normal, 1 = aditiva (alfa premultiplicado: las dos con la misma mezcla y el mismo material).
// Y Custom2.x (TEXCOORD1.z): metros que se acerca a la cámara solo en profundidad (en ortográfica no se mueve en pantalla). Así
// el destello de un golpe no queda medio dentro del cuerpo golpeado y el polvo no se corta con el suelo en el que nace.
// Transparente sin escribir profundidad: no recibe el contorno a tinta de Bordes.shader ni la oclusión de pantalla.
// Escena sin tonemapper que gradúa en LDR: las capas aditivas suman, así que sus colores van bastante por debajo de 1.
Shader "ElBosque/Vfx/Dibujo"
{
    Properties
    {
        [NoScaleOffset] _MainTex ("Atlas de formas", 2D) = "white" {}
        _Shade ("Sombra: multiplica el color (rgb)", Vector) = (0.66, 0.6, 0.74, 0)
        _Rim ("Borde: multiplica el color", Range(0, 1)) = 0.5
        _RimWidth ("Borde: ancho en el campo", Range(0, 0.3)) = 0.05
        _Grain ("Pincelada interior", Range(0, 1)) = 0.5
        [Toggle] _VertexSRGB ("Color de vértice en sRGB", Float) = 0
    }

    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" "PreviewType" = "Plane" }

        Pass
        {
            Name "VfxDibujo"
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            ZTest LEqual
            Cull Off

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);

            CBUFFER_START(UnityPerMaterial)
                float4 _Shade;
                float _Rim;
                float _RimWidth;
                float _Grain;
                float _VertexSRGB;
            CBUFFER_END

            struct Attributes
            {
                float3 positionOS : POSITION;
                half4 color : COLOR;
                float4 uv0 : TEXCOORD0;
                float3 uv1 : TEXCOORD1;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                half4 color : COLOR;
                float4 uv : TEXCOORD0;
                float2 extra : TEXCOORD1;
            };

            half3 SrgbALineal(half3 c)
            {
                return lerp(c / 12.92h, pow(abs((c + 0.055h) / 1.055h), 2.4h), step(0.04045h, c));
            }

            Varyings Vert(Attributes v)
            {
                Varyings o;
                float3 positionWS = TransformObjectToWorld(v.positionOS);
                positionWS += GetWorldSpaceNormalizeViewDir(positionWS) * v.uv1.z;
                o.positionCS = TransformWorldToHClip(positionWS);
                o.color = v.color;
                o.uv = v.uv0;
                o.extra = v.uv1.xy;
                return o;
            }

            half4 Frag(Varyings i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv.xy);
                float field = t.a;
                float erosion = i.uv.z;
                float soft = i.uv.w;
                float solid = saturate(i.extra.x);
                float add = saturate(i.extra.y);

                // Contorno: umbral sobre el campo; el ancho de la transición es un píxel (fwidth) salvo que se pida más suave.
                float th = 0.5 + 0.5 * erosion;
                float w = max(fwidth(field) * 0.75, soft * 0.5) + 1e-4;
                float a = smoothstep(th - w, th + w, field);

                half3 col = i.color.rgb;
                col = lerp(col, SrgbALineal(col), _VertexSRGB);
                // Dos tonos: la parte en sombra de la forma se oscurece hacia el lila de las sombras del escenario.
                col = lerp(col, lerp(col * _Shade.rgb, col, t.r), solid);
                // Pincelada dentro de la forma.
                col *= lerp(1.0, t.g, _Grain * solid);
                // Borde pintado: una banda más oscura justo dentro del contorno, de al menos píxel y medio (como el contorno a tinta
                // del escenario), también cuando la partícula se ve pequeña.
                float rimW = max(_RimWidth, fwidth(field) * 1.6);
                float inner = smoothstep(th + rimW - w, th + rimW + w, field);
                col = lerp(col, col * _Rim, (1.0 - inner) * solid);

                a *= i.color.a;
                return half4(col * a, a * (1.0 - add));
            }
            ENDHLSL
        }
    }
}
