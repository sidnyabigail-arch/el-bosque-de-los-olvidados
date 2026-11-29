// La segunda capa comparte geometría con el agua. Se dibuja entre el lago transparente y las partículas,
// cuando ya existen el color y la profundidad opacos. Con intensidad cero no se envía ninguna malla.
Shader "ElBosque/Luz/Reflejo y charco"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent-8" }
        Pass
        {
            Cull Off ZWrite Off Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Luz/ReflejoComun.hlsl"
            #include "Luz/ReflejoPantalla.hlsl"
            TEXTURE2D(_ElBosqueEspejo); SAMPLER(sampler_ElBosqueEspejo);
            float4x4 _ElBosqueMatrizEspejo;
            float _ElBosqueUsaEspejo;
            // x = intensidad local, y = distorsión, z = charco, w = solo con lluvia.
            float4 _CaracterAgua;
            struct Datos { float4 clip : SV_POSITION; float3 mundo : TEXCOORD0; float3 normal : TEXCOORD1; float2 uv : TEXCOORD2; };
            Datos Vert(float4 p : POSITION, float3 normal : NORMAL, float2 uv : TEXCOORD0)
            {
                Datos v;
                v.mundo = TransformObjectToWorld(p.xyz);
                v.clip = TransformWorldToHClip(v.mundo);
                v.normal = TransformObjectToWorldNormal(normal);
                v.uv = uv;
                return v;
            }
            half4 Frag(Datos i) : SV_Target
            {
                float3 n = normalize(i.normal);
                // Sólo las superficies de agua orientadas hacia arriba reflejan la orilla.
                float horizontal = smoothstep(.43, .88, n.y);
                clip(horizontal - .001);
                float t = _Time.y * _ElBosqueReflejos.y;
                float2 ondas = ReflejoOndas(i.mundo.xz, t) * _CaracterAgua.y;
                float mojado = ElBosqueMojado();
                if (mojado > .001) ondas += .23 * mojado * ReflejoAnillos(i.mundo.xz * 2.1, t);
                float3 normal = normalize(n + float3(ondas.x, 0, ondas.y));
                float3 vista = GetWorldSpaceNormalizeViewDir(i.mundo);
                float3 dir = reflect(-vista, normal);
                half4 escena = 0;
                if (_ElBosqueUsaEspejo > .5)
                {
                    float4 p = mul(_ElBosqueMatrizEspejo, float4(i.mundo,1));
                    float2 uv = p.xy / p.w * .5 + .5 + ondas * .018;
                    float2 borde = min(uv, 1 - uv);
                    escena = half4(SAMPLE_TEXTURE2D(_ElBosqueEspejo,sampler_ElBosqueEspejo,saturate(uv)).rgb,
                                   smoothstep(0, .025, min(borde.x,borde.y)) * step(.001, p.w));
                }
                else if (_ElBosqueReflejos.z > 0)
                    escena = ReflejoPantalla(i.mundo + n * .025, dir);
                float peso = _CaracterAgua.x * horizontal * (.68 + .32 * pow(1 - saturate(dot(vista,n)), 2));
                if (_CaracterAgua.z > .5)
                {
                    float2 q = i.uv * 2 - 1;
                    float orilla = length(q) + .09 * sin(4*q.x + 8*q.y) + .055*cos(9*q.x - 3*q.y);
                    float mascara = (1-smoothstep(.69,.91,orilla)) * lerp(1,mojado,_CaracterAgua.w);
                    half3 cielo = SampleSH(normal) * half3(.48,.62,.66);
                    return half4(lerp(cielo,escena.rgb,escena.a), peso * mascara * _ElBosqueReflejos.x);
                }
                return half4(escena.rgb, escena.a * peso * _ElBosqueReflejos.x);
            }
            ENDHLSL
        }
    }
}
