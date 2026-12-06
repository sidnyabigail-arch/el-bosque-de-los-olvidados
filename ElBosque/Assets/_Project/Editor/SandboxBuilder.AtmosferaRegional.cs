using ElBosque.Core;
using ElBosque.Rendering;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ElBosque.EditorTools
{
    public static partial class SandboxBuilder
    {
        static partial void AplicarAtmosferaRegional(VolumeProfile perfil, string region, TimeOfDay.Phase fase)
        {
            bool noche = fase == TimeOfDay.Phase.Night, alba = fase == TimeOfDay.Phase.Dawn;
            var foco = Effect<FocusBlur>(perfil);
            foco.intensity.Override(region == "CumbresEco" ? .7f : 1f);
            // En tercera persona el tramo por el que se camina debe conservar sus detalles.
            foco.terNearSharp.Override(1.5f);
            foco.terFarSharp.Override(6f);
            foco.terNearRamp.Override(2f);
            foco.terFarRamp.Override(8f);
            foco.terNearRadius.Override(.10f);
            foco.terFarRadius.Override(.16f);

            bool pantano = region == "PantanoOlvido";
            foco.isoNearRadius.Override(region switch
            {
                "Valdara" => RadioCercanoValdara,
                "JardinUltimo" => .24f,
                _ => noche ? .7f : pantano ? .42f : .55f
            });
            foco.isoFarSharp.Override(noche ? 2f : pantano ? 3.6f : 3f);
            if (pantano) foco.isoFarRamp.Override(5f);
            foco.isoFarRadius.Override(region switch
            {
                "PantanoOlvido" => .48f, "Subbosque" => .6f, "CumbresEco" => .4f,
                _ => noche ? .7f : alba ? .6f : .5f
            });
            bool puntosDeLuz = noche || region == "PantanoOlvido" || region == "Subbosque";
            // El resplandor óptico ya lo compone Bloom. El disco reparte el color HDR con peso uniforme.
            foco.highlightBoost.Override(0f);
            foco.highlightThreshold.Override(puntosDeLuz ? 1f : 1.2f);

            // La segunda capa ocupa la cota del agua o del valle. La primera recoge los haces entre ramas.
            var v = Effect<VolumetricLight>(perfil);
            if (region == "Valdara")
            {
                BrumaDeValdara(v, noche, alba);
                return; // Cada fase tiene su propia gradación en PerfilDeVolumenRegional.
            }
            (float densidad, float suelo, float cota, float caida, float sol, float local, Color tinte) = region switch
            {
                "JardinUltimo" => (.0038f, 0f, 0f, .3f, 1.30f, .13f, new Color(1f, .86f, .64f)),
                "AldeaSumergida" => (.005f, .008f, -.45f, .23f, 1.25f, .19f, new Color(.65f, .93f, .93f)),
                "PantanoOlvido" => (.003f, .023f, -.28f, .27f, .52f, .46f, new Color(.72f, .84f, .78f)),
                "Subbosque" => (.003f, .009f, -.45f, .24f, 1.35f, .48f, new Color(.76f, .86f, .92f)),
                "CumbresEco" => (0f, .040f, -1.4f, .32f, .95f, .18f, new Color(.72f, .85f, 1f)),
                "CorazonBlanco" => (.0035f, .007f, -.38f, .21f, 1.25f, .06f, new Color(.99f, .94f, 1f)),
                _ => (noche ? .0018f : .0034f, alba ? .017f : 0f, -.4f, .16f, noche ? .36f : 1.1f,
                      noche ? .23f : .22f, alba ? new Color(1f, .84f, .72f) : Color.white)
            };
            v.intensity.Override(1f);
            v.density.Override(densidad);
            v.baseHeight.Override(0f);
            v.heightFalloff.Override(2.2f);
            v.maxOpacity.Override(region == "PantanoOlvido" ? .23f : .14f);
            v.groundFogDensity.Override(suelo);
            v.groundFogHeight.Override(cota);
            v.groundFogFalloff.Override(caida);
            v.sunStrength.Override(sol);
            v.sunTint.Override(tinte);
            v.ambientStrength.Override(noche ? .035f : .075f);
            v.ambientTint.Override(tinte);
            v.ambientInShadow.Override(0f);
            v.localLightStrength.Override(local);
            v.localLightDensity.Override(noche ? .014f : .027f);
            v.localLightCore.Override(.48f);

            if (region == "CumbresEco")
            {
                // El aire sobre las terrazas está limpio. El cauce recoge la luz fría del cielo entre las paredes.
                v.groundFogDiffuse.Override(true);
                v.ambientStrength.Override(.62f);
            }
            if (region == "CorazonBlanco")
            {
                var bloom = Effect<Bloom>(perfil);
                bloom.tint.Override(new Color(.98f, .95f, 1f));
                bloom.intensity.Override(.45f);
                bloom.threshold.Override(1.12f);
                var tonos = Effect<ShadowsMidtonesHighlights>(perfil);
                tonos.shadows.Override(new Vector4(.93f, .93f, 1.07f, 0));
                tonos.highlights.Override(new Vector4(1f, .99f, 1.03f, 0));
            }
            if (region == "AldeaSumergida")
            {
                var bloom = Effect<Bloom>(perfil);
                bloom.threshold.Override(1.12f);
                bloom.intensity.Override(.48f);
            }
            if (region == "JardinUltimo")
            {
                var bloom = Effect<Bloom>(perfil);
                bloom.threshold.Override(1.05f);
                bloom.intensity.Override(.62f);
            }
            (float exposicion, float contraste) = region switch
            {
                "JardinUltimo" => (-.04f, 22f),
                "AldeaSumergida" => (.07f, 24f),
                "PantanoOlvido" => (.16f, 18f),
                "Subbosque" => (.06f, 21f),
                "CumbresEco" => (-.36f, 45f),
                _ => (.09f, 18f)
            };
            var color = Effect<ColorAdjustments>(perfil);
            color.postExposure.Override(exposicion);
            color.contrast.Override(contraste);
        }

        static void BrumaDeValdara(VolumetricLight v, bool noche, bool alba)
        {
            // Luz del sol en una capa baja: la sombra de las casas y ramas separa los haces de tarde.
            // Al alba y de noche, la segunda capa está a la cota de la lámina del río.
            Color tinte = noche ? new Color(.80f, .89f, 1f) : alba ? new Color(1f, .86f, .81f) : new Color(1f, .90f, .75f);
            v.intensity.Override(1f);
            v.density.Override(noche ? .0011f : alba ? .0025f : .0031f);
            v.baseHeight.Override(0f);
            v.heightFalloff.Override(noche ? 2.2f : alba ? 2.1f : 1.65f);
            v.maxOpacity.Override(noche ? .14f : alba ? .18f : .075f);
            v.groundFogDensity.Override(noche ? .22f : alba ? .38f : .03f);
            v.groundFogHeight.Override(WaterLevel);
            v.groundFogDiffuse.Override(true);
            v.groundFogFalloff.Override(noche ? .16f : alba ? .22f : .16f);
            v.sunStrength.Override(noche ? .65f : alba ? 1.25f : 1.6f);
            v.sunTint.Override(tinte);
            v.anisotropy.Override(noche ? .09f : alba ? .14f : .10f);
            v.ambientStrength.Override(noche ? .24f : alba ? .14f : .06f);
            v.ambientTint.Override(noche ? new Color(.82f, .87f, 1f) : tinte);
            v.ambientInShadow.Override(noche ? .18f : alba ? .08f : .015f);
            v.noiseStrength.Override(noche || alba ? .45f : .25f);
            v.noiseSize.Override(noche || alba ? 6.5f : 11f);
            v.localLightStrength.Override(noche ? .44f : .14f);
            v.localLightDensity.Override(noche ? .020f : .014f);
            v.localLightCore.Override(noche ? .39f : .44f);
            v.localLightRange.Override(noche ? 2.2f : 1.55f);
        }
    }
}
