// La segunda capa comparte geometría con el agua. Se dibuja entre el lago transparente y las partículas,
// cuando ya existen el color y la profundidad opacos. Con intensidad cero no se envía ninguna malla.
Shader "ElBosque/Luz/Reflejo y charco"
{
    Properties { _BrilloLocal ("Reflejo de los faroles", Range(0, 2)) = 0.78 }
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
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Luz/ReflejoComun.hlsl"
            #include "Luz/ReflejoPantalla.hlsl"
            TEXTURE2D(_ElBosqueEspejo); SAMPLER(sampler_ElBosqueEspejo);
            float4x4 _ElBosqueMatrizEspejo;
            float _ElBosqueUsaEspejo, _ElBosqueCotaEspejo;
            // x = intensidad local, y = distorsión, z = charco, w = solo con lluvia.
            float4 _CaracterAgua;
            float _BrilloLocal;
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
            // Las fuentes puntuales no tienen una superficie que la cámara de espejo pueda ver.
            // El destello se forma donde la normal de la onda devuelve al ojo la luz de esa fuente.
            half3 DestellosLocales(Datos i, float3 vista, float3 normal)
            {
                half3 suma = 0;
                #if defined(_ADDITIONAL_LIGHTS)
                InputData inputData = (InputData)0;
                inputData.positionWS = i.mundo;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.clip);
                uint cantidad = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(cantidad)
                    Light luz = GetAdditionalLight(lightIndex, i.mundo, half4(1,1,1,1));
                    half3 medio = SafeNormalize(luz.direction + vista);
                    half reflejo = pow(saturate(dot(normal, medio)), 75.0h);
                    suma += luz.color * (reflejo * saturate(luz.distanceAttenuation) * luz.shadowAttenuation);
                LIGHT_LOOP_END
                #endif
                return min(suma * _BrilloLocal, half3(2.4h,2.4h,2.4h));
            }
            half4 Frag(Datos i) : SV_Target
            {
                float3 n = normalize(i.normal);
                // Sólo las superficies de agua orientadas hacia arriba reflejan la orilla.
                float horizontal = smoothstep(.43, .88, n.y);
                clip(horizontal - .001);
                float t = _ElBosqueReflejos.w;
                float2 ondas = ReflejoOndas(i.mundo.xz, t) * _CaracterAgua.y;
                float mojado = ElBosqueMojado();
                if (mojado > .001) ondas += .23 * mojado * ReflejoAnillos(i.mundo.xz * 2.1, t);
                float3 normal = normalize(n + float3(ondas.x, 0, ondas.y));
                float3 vista = GetWorldSpaceNormalizeViewDir(i.mundo);
                float3 dir = reflect(-vista, normal);
                half4 escena = 0;
                if (_ElBosqueUsaEspejo > .5 && abs(i.mundo.y - _ElBosqueCotaEspejo) < .22)
                {
                    float4 p = mul(_ElBosqueMatrizEspejo, float4(i.mundo,1));
                    float2 uv = p.xy / p.w * .5 + .5 + ondas * .018;
                    float2 borde = min(uv, 1 - uv);
                    escena = half4(SAMPLE_TEXTURE2D(_ElBosqueEspejo,sampler_ElBosqueEspejo,saturate(uv)).rgb,
                                   smoothstep(0, .025, min(borde.x,borde.y)) * step(.001, p.w));
                }
                else if (_ElBosqueReflejos.z > 0)
                    escena = ReflejoPantalla(i.mundo + n * .025, dir);
                half3 brillo = _ElBosqueReflejos.z > 0 ? DestellosLocales(i, vista, normalize(n + float3(ondas.x * 2.8, 0, ondas.y * 2.8))) : 0;
                float peso = _CaracterAgua.x * horizontal * (.68 + .32 * pow(1 - saturate(dot(vista,n)), 2));
                if (_CaracterAgua.z > .5)
                {
                    float2 q = i.uv * 2 - 1;
                    float orilla = length(q) + .09 * sin(4*q.x + 8*q.y) + .055*cos(9*q.x - 3*q.y);
                    float mascara = (1-smoothstep(.69,.91,orilla)) * lerp(1,mojado,_CaracterAgua.w);
                    half3 cielo = SampleSH(normal) * half3(.48,.62,.66);
                    return half4(lerp(cielo,escena.rgb,escena.a) + brillo, peso * mascara * _ElBosqueReflejos.x);
                }
                half cobertura = max(escena.a, saturate(Max3(brillo.r, brillo.g, brillo.b)));
                return half4((escena.rgb * escena.a + brillo) / max(.001h, cobertura),
                             cobertura * peso * _ElBosqueReflejos.x);
            }
            ENDHLSL
        }
    }
}
