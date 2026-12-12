float _ElBosqueNieveEnFlores;
#ifdef CUMBRES_NIEVE_ALTURA
            TEXTURE2D(_ElBosqueAlturasNevadas);
            SAMPLER(sampler_ElBosqueAlturasNevadas);
            float4 _ElBosqueRectNieve;
#endif
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            #include "Luz/LuzComun.hlsl"

            #ifdef ELBOSQUE_FANTASMA
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            TEXTURE2D_X(_ElBosqueDistanciaFantasma);
            float _ElBosqueOutlinePixels;
            float _ElBosqueUmbralFantasma;
            half4 _ElBosqueTintaFantasma;
            #include "SiluetaComun.hlsl"
            float2 _ElBosqueContactoFantasma; // Radio en metros e intensidad del SSAO de PC.

            half ContactoFantasma(float2 uv, float3 positionWS, float3 normalWS)
            {
                UNITY_BRANCH if (_ElBosqueContactoFantasma.y <= 0) return 1;
                float3 viewPos = TransformWorldToView(positionWS);
                float3 viewNormal = TransformWorldToViewDir(normalWS, true);
                float radio = _ElBosqueContactoFantasma.x;
                float2 escala = 0.5 * abs(float2(UNITY_MATRIX_P._m00, UNITY_MATRIX_P._m11));
                float distancia = -viewPos.z;
                float perspectiva = lerp(distancia, 1.0, unity_OrthoParams.w);
                float2 radiosUV = radio * escala / max(perspectiva, 0.001);
                // Ocho muestras en dos anillos alrededor del punto. Solo las caras que realmente
                // sobresalen del plano local y están dentro del radio pueden oscurecerlo.
                const float2 disco[8] = {float2(.24,0),float2(-.24,0),float2(0,.24),float2(0,-.24),
                    float2(.47,.47),float2(-.47,.47),float2(.47,-.47),float2(-.47,-.47)};
                float oclusion = 0;
                [unroll] for (int i = 0; i < 8; i++)
                {
                    float2 deltaUV = radiosUV * disco[i];
                    float vecino = SAMPLE_TEXTURE2D_X_LOD(_ElBosqueDistanciaFantasma,sampler_PointClamp,uv + deltaUV,0).r;
                    if (vecino <= 0) continue;
                    float diferencia = distancia - vecino;
                    float2 deltaXY = disco[i] * radio;
                    #if UNITY_UV_STARTS_AT_TOP
                    deltaXY.y = -deltaXY.y;
                    #endif
                    // En perspectiva dos rayos con la misma profundidad no son paralelos.
                    if (unity_OrthoParams.w < 0.5) deltaXY = deltaXY * (vecino / distancia) - viewPos.xy * (diferencia / distancia);
                    float3 haciaVecino = float3(deltaXY,diferencia);
                    float longitud2 = dot(haciaVecino,haciaVecino);
                    float altura = dot(viewNormal,haciaVecino) - .009;
                    oclusion += saturate(altura * rsqrt(max(.0001,longitud2))) * saturate(1 - longitud2 / max(.0001,radio*radio));
                }
                return 1 - saturate(oclusion * (.42 * _ElBosqueContactoFantasma.y));
            }
            #endif

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                // Con viento: la luz y las sombras usan la posición mecida; la textura, la de reposo.
                float3 positionWS : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                half fog : TEXCOORD2;
                // Posición del objeto en metros (escala aplicada) y su normal, para texturas que se mueven con él.
                float3 positionMS : TEXCOORD3;
                float3 normalOS : TEXCOORD4;
                float3 restWS : TEXCOORD5;
                half hoja : TEXCOORD6;
            };

            TEXTURE2D(_BaseMap);

            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.restWS = TransformObjectToWorld(input.positionOS.xyz);
                output.positionWS = output.restWS + WindOffset(input.positionOS.xyz, output.restWS);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.fog = ComputeFogFactor(output.positionCS.z);
                float4x4 m = GetObjectToWorldMatrix();
                float3 scale = float3(length(m._m00_m10_m20), length(m._m01_m11_m21), length(m._m02_m12_m22));
                output.positionMS = input.positionOS.xyz * scale;
                output.normalOS = input.normalOS;
                output.hoja = _WindStrength > 0 ? PesoDelViento(input.positionOS.xyz) : 0;
                return output;
            }

            float Hash21(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }

            float ValueNoise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(Hash21(i), Hash21(i + float2(1, 0)), f.x), lerp(Hash21(i + float2(0, 1)), Hash21(i + float2(1, 1)), f.x), f.y);
            }

            #ifdef CUMBRES_NIEVE_ALTURA
            // Distancia vertical a la superficie que intercepta la precipitación. Las ramas bajo
            // otras copas guardan verde; en las tejas, el borde de un faldón deja ver la arcilla.
            half3 NieveEnAltura(Varyings v, float3 n, half3 fondo, half iluminada, half3 luzEscena)
            {
                float2 uv = (v.restWS.xz - _ElBosqueRectNieve.xy) * _ElBosqueRectNieve.zw;
                UNITY_BRANCH if (_ElBosqueNieveEnFlores <= .002 || _ElBosqueRectNieve.z <= 0) return fondo;
                bool enCarta = all(uv >= 0) && all(uv <= 1);
                // Los siete pinos del mirador exterior comparten los pigmentos de acícula,
                // pero se dibujan fuera del mapa cenital de la expedición.
                UNITY_BRANCH if (!enCarta && _PerfilDeNieve < 1.5h) return fondo;
                float3 cara = normalize(cross(ddy(v.restWS), ddx(v.restWS)));
                if (dot(cara, GetWorldSpaceNormalizeViewDir(v.positionWS)) < 0) cara = -cara;
                // Los haces de acículas se dibujan por ambos lados. El envés y los cortes verticales
                // no retienen nieve aunque su normal de vértice se haya suavizado hacia arriba.
                half copa = step(1.5h, _PerfilDeNieve);
                float pendiente = lerp(cara.y, max(0, n.y), .20) * smoothstep(.02, .24, cara.y);
                float abrigo = 1;
                UNITY_BRANCH if (enCarta)
                {
                    float techo = SAMPLE_TEXTURE2D_LOD(_ElBosqueAlturasNevadas, sampler_ElBosqueAlturasNevadas, uv, 0).r * 128 - 60;
                    abrigo = 1 - smoothstep(lerp(.22,.38,copa),lerp(.58,1.36,copa),techo-v.restWS.y);
                }
                float2 veta = float2(dot(v.restWS.xz,float2(.80,.60)),dot(v.restWS.xz,float2(-.60,.80)));
                float campo = ValueNoise(veta * lerp(float2(1.55,3.0),float2(2.1,1.2),copa));
                float grano = ValueNoise(veta * 7.5 + v.restWS.y * .57);
                float carga = _ElBosqueNieveEnFlores * abrigo;
                float perfil = carga * (.49 + .54*pendiente) + .22*(campo-.5) + .08*(grano-.5);
                perfil -= lerp(.48,.55,copa) + .34*(1-pendiente);
                half huella = smoothstep(-.07,.065,perfil) * smoothstep(.08,.42,pendiente) * abrigo * smoothstep(.01,.14,carga);
                UNITY_BRANCH if (copa < .5h)
                {
                    // A barlovento, una caída respecto al plano del faldón delata
                    // un alero o una cumbrera expuesta. La distancia varía en metros.
                    float irregular = .68 * campo + .32 * grano;
                    float2 paso = -float2(.80,.60) * lerp(.24,.56,irregular);
                    float2 uvBorde = uv + paso * _ElBosqueRectNieve.zw;
                    float vecino = SAMPLE_TEXTURE2D_LOD(_ElBosqueAlturasNevadas,
                        sampler_ElBosqueAlturasNevadas,saturate(uvBorde),0).r * 128 - 60;
                    float plano = v.restWS.y - dot(cara.xz,paso) / max(.24,cara.y);
                    float borde = smoothstep(.20,.65,plano-vecino) * smoothstep(.26,.69,irregular);
                    huella *= 1 - .94 * borde;

                    // La luz de escena conserva las fases y los faroles. El límite
                    // recorta solo el exceso de intensidad y mantiene su color.
                    half espesor = saturate(.40*smoothstep(.025,.17,perfil) + .60*irregular - .40*borde);
                    half3 sombraTeja = lerp(half3(.24,.39,.57),half3(.46,.59,.73),espesor);
                    half3 luzTeja = lerp(half3(.58,.70,.81),half3(.76,.82,.87),espesor);
                    half pico = max(luzEscena.r,max(luzEscena.g,luzEscena.b));
                    half3 capaTeja = lerp(sombraTeja,luzTeja,iluminada) *
                        (luzEscena * min(1.0h,1.12h / max(.001h,pico)));
                    return lerp(fondo,capaTeja,huella * .98h);
                }
                // El borde inferior de la almohadilla recibe cielo reflejado. La cresta recibe
                // la luz principal; al fundirse la nieve reaparecen las juntas y grupos de agujas.
                half cresta = smoothstep(.025,.17,perfil);
                half3 sombra = lerp(half3(.24,.32,.47),half3(.48,.59,.72),cresta);
                half3 sol = lerp(half3(.65,.72,.81),half3(.92,.93,.90),cresta);
                half3 capa = lerp(sombra,sol,iluminada) * luzEscena * (.95+.05*grano);
                return lerp(fondo,capa,huella * lerp(.98,.93,copa));
            }
            #endif

            // Textura pintada, filtrada y con mipmaps. El mip sale de la posición (continua), no de la UV, que
            // salta al cambiar de eje y entre desplazamientos: así no aparecen líneas en esos cortes.
            half3 SampleMap(float2 uv, float2 dx, float2 dy)
            {
                return SAMPLE_TEXTURE2D_GRAD(_BaseMap, sampler_TrilinearRepeat, uv, dx, dy).rgb;
            }

            half3 Albedo(Varyings input)
            {
                // Proyección desde el eje dominante (sin mezcla de ejes: la textura no se emborrona).
                float3 p = lerp(input.restWS, input.positionMS, _MapObjectSpace) * _MapScale;
                float3 dpdx = ddx(p), dpdy = ddy(p);
                float3 n = abs(lerp(input.normalWS, input.normalOS, _MapObjectSpace));
                bool top = n.y >= n.x && n.y >= n.z;
                bool side = !top && n.x >= n.z;
                float2 uv = top ? p.xz : (side ? p.zy : p.xy);
                float2 dx = top ? dpdx.xz : (side ? dpdx.zy : dpdx.xy);
                float2 dy = top ? dpdy.xz : (side ? dpdy.zy : dpdy.xy);

                half3 albedo;
                if (_TileShuffle > 0.5)
                {
                    // Suelos sin juntas (hierba, tierra): un ruido suave elige entre ocho desplazamientos de la
                    // textura y funde dos vecinos, sin costuras (técnica 3 de Íñigo Quílez). Deja de verse la
                    // repetición de cada baldosa.
                    float k = ValueNoise(uv * 0.35) * 8.0;
                    float i = floor(k);
                    half3 a = SampleMap(uv + sin(float2(3.0, 7.0) * i), dx, dy);
                    half3 b = SampleMap(uv + sin(float2(3.0, 7.0) * (i + 1.0)), dx, dy);
                    half3 d = a - b;
                    albedo = lerp(a, b, smoothstep(0.2, 0.8, frac(k) - 0.1 * (d.r + d.g + d.b)));
                }
                else
                {
                    albedo = SampleMap(uv, dx, dy);
                }
                albedo *= _BaseColor.rgb;

                // Hierba: manchas grandes y suaves (más oscuras y verdes o más claras y doradas) y ráfagas de
                // viento que cruzan el prado como franjas doradas, del suroeste al noreste.
                if (_PatchStrength > 0.0)
                {
                    float2 w = input.restWS.xz;
                    float patch = ValueNoise(w * 0.16) * 0.65 + ValueNoise(w * 0.5 + 17.3) * 0.35;
                    patch = smoothstep(0.28, 0.74, patch);
                    albedo *= lerp(half3(1, 1, 1), lerp(_PatchDark.rgb, _PatchLight.rgb, patch), _PatchStrength);

                    float wave = sin(dot(w, WindDirection) * 0.42 - _Time.y * 1.1 + ValueNoise(w * 0.21 + 5.1) * 4.0) * 0.75
                        + sin(dot(w, float2(-0.6, 0.8)) * 0.23 + _Time.y * 0.37) * 0.25;
                    float gust = smoothstep(0.45, 0.95, wave) * (0.55 + 0.45 * ValueNoise(w * 1.3 + 9.7));
                    albedo *= lerp(half3(1, 1, 1), _PatchLight.rgb, gust * 0.45 * _PatchStrength);
                }
                return albedo;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float3 normal = normalize(input.normalWS);
                Light mainLight = GetMainLight(TransformWorldToShadowCoord(input.positionWS));
                #if defined(_LIGHT_COOKIES)
                mainLight.color *= SampleMainLightCookie(input.positionWS);
                #endif
                half facing = dot(normal, mainLight.direction);
                // Rampa suave entre sombra y luz (no un escalón) y sombra proyectada con su borde suave.
                half wrap = max(_LightWrap + _ShadeSoftness, 0.001h);
                half shadow = mainLight.shadowAttenuation * ElBosqueSombraDeNubes(input.positionWS);
                half lit = smoothstep(_ShadeThreshold - wrap, _ShadeThreshold + wrap, facing) * shadow;

                // Cielo y rebote del suelo según la normal, a medias con el relleno plano de arriba; el sol pasa
                // de la sombra malva al blanco, algo más claro en las caras que lo miran de lleno.
                half3 ambient = SampleSH(normalize(normal * 0.5 + float3(0.0, 0.6, 0.0)));
                half glow = 1.0h + _HighlightBoost * smoothstep(0.45h, 0.95h, facing) * shadow;
                half3 light = lerp(ElBosqueTonoDeSombra(_ShadeColor.rgb), half3(glow, glow, glow), lit) * mainLight.color + ambient * 0.45h;

                half3 vista = GetWorldSpaceNormalizeViewDir(input.positionWS);
                half3 albedo = Albedo(input);
                half escarcha = _EscarchaFloral * _ElBosqueNieveEnFlores * smoothstep(-.18h,.82h,normal.y);
                albedo = lerp(albedo, half3(.66h,.73h,.78h), escarcha);
                half mojado = ElBosqueMojado();
                // Hierba, tierra sin juntas y vegetación conservan su acabado mate. El pigmento de
                // las juntas sigue visible dentro del brillo de cada losa, teja o veta.
                half acabado = (_WindStrength <= 0 && _TileShuffle < 0.5 && _PatchStrength <= 0)
                    ? _ElBosqueRespuestaMaterial.x * (1.0h - _EsPersonaje) : 0;
                acabado *= lerp(0.28h, 1.0h, smoothstep(0.024h, 0.38h, dot(albedo, half3(0.24h, 0.64h, 0.12h))));
                half ribete = _ElBosqueRespuestaMaterial.z * _EsPersonaje;
                half3 reflejo = mainLight.color * shadow * (acabado * ElBosqueBrillo(normal, vista, mainLight.direction, mojado)
                    + ribete * ElBosqueLuzDeBorde(normal, vista, mainLight.direction));

                // En modelos que comparten material con madera o flores, la transmisión sigue
                // solo a los vértices de la copa y al pigmento verde de la hoja.
                half pigmento = (albedo.g - max(albedo.b * 0.86h, albedo.r * 0.74h)) / max(0.035h, Max3(albedo.r, albedo.g, albedo.b));
                half trasluz = smoothstep(-0.10h, 0.78h, -dot(vista, mainLight.direction)) * (1.0h - smoothstep(-0.45h, 0.72h, facing));
                half hoja = _ElBosqueRespuestaMaterial.y * input.hoja * smoothstep(-0.025h, 0.3h, pigmento);
                reflejo += mainLight.color * half3(0.42h, 0.51h, 0.10h) * (shadow * trasluz * hoja);

                // Faroles: caída suave con la distancia y paso suave entre cara iluminada y sombra.
                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                #if defined(_ADDITIONAL_LIGHTS)
                uint lightCount = GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(lightCount)
                    Light extra = GetAdditionalLight(lightIndex, input.positionWS, half4(1, 1, 1, 1));
                    half towards = smoothstep(-0.2h, 0.6h, dot(normal, extra.direction)) * 0.7h + 0.3h;
                    reflejo += extra.color * saturate(extra.distanceAttenuation) * extra.shadowAttenuation
                        * (acabado * ElBosqueBrillo(normal, vista, extra.direction, mojado)
                         + ribete * ElBosqueLuzDeBorde(normal, vista, extra.direction));
                    light += extra.color * saturate(extra.distanceAttenuation) * extra.shadowAttenuation * towards * 0.8h;
                LIGHT_LOOP_END
                #endif

                half3 color = albedo * light + _EmissionColor.rgb + reflejo;
                // Las caras superiores ya reciben la película de agua regional. Las caras
                // verticales recogen humedad y un reflejo ancho, sin oscurecer dos veces el suelo.
                half humedad = ElBosqueMojado() * (1.0h - smoothstep(0.15h, 0.55h, normal.y)) * smoothstep(-0.85h, -0.3h, normal.y);
                if (humedad > 0)
                {
                    half3 h = SafeNormalize(mainLight.direction + GetWorldSpaceNormalizeViewDir(input.positionWS));
                    half brillo = pow(saturate(dot(normal, h)), 12.0h) * shadow;
                    color = color * (1.0h - 0.09h * humedad) + mainLight.color * (0.09h * brillo * humedad);
                }
                #ifdef CUMBRES_NIEVE_ALTURA
                color = NieveEnAltura(input,normal,color,lit,light);
                #endif
                color = MixFog(color, input.fog);
                #ifdef ELBOSQUE_FANTASMA
                float2 uvPantalla = GetNormalizedScreenSpaceUV(input.positionCS);
                float profundidad = MetrosDesdeCamara(input.positionCS.z);
                color *= ContactoFantasma(uvPantalla, input.positionWS, normal);
                float umbral = _ElBosqueUmbralFantasma * (unity_OrthoParams.w > 0.5 ? 1.0 : max(1.0, profundidad * 0.25));
                float arista;
                if (EsSilueta(uvPantalla, profundidad, normal, umbral, arista))
                    color = lerp(color, _ElBosqueTintaFantasma.rgb, _ElBosqueTintaFantasma.a);
                return half4(color, _GhostOpacity);
                #else
                return half4(color, 1);
                #endif
            }
