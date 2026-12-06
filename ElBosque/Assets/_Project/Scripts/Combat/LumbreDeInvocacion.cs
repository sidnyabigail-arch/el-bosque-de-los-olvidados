using System.Collections.Generic;
using ElBosque.Core;
using ElBosque.Vfx;
using UnityEngine;

namespace ElBosque.Combat
{
    /// <summary>Savia en la palma, polvo de piedra y luz rasante que viaja por las siete bocas.</summary>
    internal sealed class LumbreDeInvocacion
    {
        readonly Vector3[] bocas = new Vector3[7];
        readonly ParticleSystem palma, candela, polvo, astillas, brasas;
        readonly ParticleSystem[] capas;
        readonly Light luz;
        readonly ParticleSystemRenderer agujas;
        readonly LineRenderer[] hebras = new LineRenderer[3];
        readonly MaterialPropertyBlock tinteHebras = new MaterialPropertyBlock();
        const int PuntosPorHebra = 12;
        Vector3 origen;
        Color savia, nucleo, tierra;
        int siguienteBoca, siguienteCaida, bocaEnReposo;
        float proximaBrasa;
        uint semilla;
        bool activa, palmaEncendida, contactoEmitido, baja, reducida;

        internal LumbreDeInvocacion(Transform padre, Material materialPolvo, Material materialHilo)
        {
            // La biblioteca comparte el atlas y el material con el resto del combate.
            var b = new VfxLibrary.Builder(VfxKey.CortezaRaizSale, padre, VfxAssets.Shared);
            var sinErosion = AnimationCurve.Linear(0f, 0f, 1f, 0f);
            polvo = b.Layer("Polvo de la fractura", false, VfxShape.Voluta, 1f, 48);
            // Un ciclo de dieciséis dibujos por nube; el propio sistema de partículas interpola su tamaño.
            var hoja = polvo.textureSheetAnimation;
            hoja.numTilesX = hoja.numTilesY = 4;
            hoja.startFrame = 0f;
            hoja.frameOverTime = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 0f, 1f, .999f));
            var nube = polvo.GetComponent<ParticleSystemRenderer>();
            nube.sharedMaterial = materialPolvo;
            nube.SetActiveVertexStreams(new List<ParticleSystemVertexStream> {
                ParticleSystemVertexStream.Position, ParticleSystemVertexStream.Color, ParticleSystemVertexStream.UV });
            nube.flip = new Vector3(.5f, 0f, 0f);
            b.SizeOverLife(polvo, AnimationCurve.EaseInOut(0f, .62f, 1f, 1.48f));
            b.Alpha(polvo, 0f, .92f, .16f, 1f, .61f, .78f, 1f, 0f);
            var deriva = polvo.limitVelocityOverLifetime;
            deriva.enabled = true;
            deriva.limit = .55f;
            deriva.dampen = .32f;

            // El resplandor se proyecta sobre el piso. Los demás sistemas ocupan posiciones en el aire.
            candela = b.Layer("Savia bajo los adoquines", true, VfxShape.Disco, 1f, 20);
            candela.GetComponent<ParticleSystemRenderer>().renderMode = ParticleSystemRenderMode.HorizontalBillboard;
            b.Look(candela, sinErosion, 1f, 0f, .93f, .008f);
            b.SizeOverLife(candela, AnimationCurve.EaseInOut(0f, .66f, 1f, 1.12f));
            b.Alpha(candela, 0f, .75f, .12f, 1f, .47f, .85f, 1f, 0f);

            astillas = b.Layer("Agujas de savia", false, VfxShape.Esquirla, 1f, 52);
            b.Look(astillas, sinErosion, .10f, .12f, .63f);
            b.Fade(astillas, .47f);
            var inercia = astillas.main;
            inercia.gravityModifier = .64f;
            agujas = astillas.GetComponent<ParticleSystemRenderer>();
            agujas.renderMode = ParticleSystemRenderMode.Stretch;
            agujas.lengthScale = 1f;
            agujas.velocityScale = .028f;

            agujas.trailMaterial = materialHilo;
            var trazas = astillas.trails;
            trazas.enabled = true;
            trazas.ratio = .56f;
            trazas.lifetime = .46f;
            trazas.minVertexDistance = .032f;
            trazas.worldSpace = true;
            trazas.dieWithParticles = true;
            trazas.sizeAffectsWidth = true;
            trazas.widthOverTrail = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, .68f, 1f, .035f));

            brasas = b.Layer("Rescoldo en las raíces", false, VfxShape.Brillo, 1f, 32);
            b.Look(brasas, sinErosion, .52f, 0f, .86f);
            b.Alpha(brasas, 0f, .30f, .16f, 1f, .36f, .92f, 1f, 0f);

            palma = b.Layer("Núcleo en la palma", true, VfxShape.Brillo, 1f, 1);
            b.Look(palma, sinErosion, .76f, 0f, .85f, .018f);
            var local = palma.main;
            local.simulationSpace = ParticleSystemSimulationSpace.Local;
            Transform grupo = palma.transform.parent;
            grupo.name = "Luz y partículas de la invocación";
            var portador = new GameObject("Luz rasante de la savia");
            portador.transform.SetParent(grupo, false);
            luz = portador.AddComponent<Light>();
            luz.type = LightType.Point;
            luz.shadows = LightShadows.None;
            luz.bounceIntensity = 0f;
            luz.enabled = false;
            for (int i = 0; i < hebras.Length; i++)
            {
                var objeto = new GameObject("Filamento de la palma " + (i + 1));
                objeto.transform.SetParent(grupo, false);
                var linea = objeto.AddComponent<LineRenderer>();
                linea.sharedMaterial = materialHilo;
                linea.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                linea.receiveShadows = false;
                linea.positionCount = PuntosPorHebra;
                linea.useWorldSpace = true;
                linea.startColor = new Color(1f, 1f, 1f, .06f);
                linea.endColor = Color.white;
                linea.startWidth = .018f;
                linea.endWidth = .074f;
                linea.enabled = false;
                hebras[i] = linea;
            }
            capas = new[] { polvo, candela, astillas, brasas, palma };
            foreach (var ps in capas)
            {
                var main = ps.main;
                main.loop = true;
                if (ps != palma) main.scalingMode = ParticleSystemScalingMode.Shape;
                var emision = ps.emission;
                emision.enabled = false;
                ps.useAutoRandomSeed = false;
                ps.randomSeed = 1793u + (uint)ps.main.maxParticles;
            }
        }

        void Despertar(Color tono)
        {
            if (activa) return;
            activa = true;
            baja = GameSettings.GraphicsQuality == GameSettings.GraphicsLevel.Low;
            reducida = ElBosque.Vfx.Vfx.ReducedMotion;
            savia = tono;
            nucleo = Color.Lerp(tono, Color.white, .47f);
            tierra = Color.Lerp(new Color(.87f, .81f, .77f), tono, .11f);
            luz.color = tono;
            tinteHebras.SetColor("_Color", tono);
            tinteHebras.SetFloat("_Hebra", 1f);
            foreach (var linea in hebras) linea.SetPropertyBlock(tinteHebras);
            agujas.SetPropertyBlock(tinteHebras);
            var trazas = astillas.trails;
            trazas.enabled = !baja && !reducida;
            foreach (var ps in capas)
                if (ps.gameObject.activeInHierarchy) ps.Play(false);
        }

        internal void Cargar(Vector3 palmaMundo, float progreso01, Color tono)
        {
            Despertar(tono);
            float carga = Mathf.SmoothStep(0f, 1f, progreso01);
            palma.transform.position = palmaMundo;
            palma.transform.localScale = Vector3.one * Mathf.Lerp(.12f, .55f, carga);
            if (!palmaEncendida && palma.gameObject.activeInHierarchy)
            {
                Emitir(palma, Vector3.zero, Vector3.zero, 1f, 30f, nucleo);
                palmaEncendida = true;
            }
            // Tres filamentos asimétricos se contraen hacia la mano mientras baja; el contacto los extingue.
            for (int i = 0; i < hebras.Length; i++)
            {
                var linea = hebras[i];
                linea.enabled = !reducida && (!baja || i == 0) && carga > .035f;
                if (!linea.enabled) continue;
                float radio = (.19f + .17f * i) * Mathf.Sin(Mathf.PI * carga) + .09f;
                linea.widthMultiplier = Mathf.SmoothStep(.2f, 1f, carga);
                for (int j = 0; j < PuntosPorHebra; j++)
                {
                    float u = 1f - (float)j / (PuntosPorHebra - 1);
                    float giro = 2.4f * i + u * (2.5f + .3f * i) - carga * 2.1f;
                    var arco = new Vector3(Mathf.Cos(giro) * radio, .22f + .37f * carga,
                        Mathf.Sin(giro) * radio);
                    linea.SetPosition(j, palmaMundo + arco * u);
                }
            }
            Iluminar(palmaMundo, .20f + .95f * carga, 1.65f);
        }

        internal void Iniciar(Color tono, Vector3 palmaSuelo, Vector3[] bocasMundo)
        {
            Despertar(tono);
            foreach (var linea in hebras) linea.enabled = false;
            palma.Clear(false);
            palmaEncendida = false;
            origen = palmaSuelo;
            System.Array.Copy(bocasMundo, bocas, bocas.Length);
            semilla = 0x47a72bu;
            siguienteBoca = siguienteCaida = 0;
            bocaEnReposo = 0;
            proximaBrasa = 0f;
            contactoEmitido = false;
        }

        internal void Animar(float desdePalma, float desdePrimerBrote, float avance, float retirada01)
        {
            if (!activa || desdePalma < 0f) return;
            if (!contactoEmitido)
            {
                contactoEmitido = true;
                Emitir(candela, origen + Vector3.up * .041f, Vector3.zero, 2.1f, .53f, savia);
                Emitir(brasas, origen + Vector3.up * .09f, Vector3.zero, .76f, .28f, nucleo);
                if (!reducida) Estallar(origen, true);
            }
            while (siguienteBoca < bocas.Length)
            {
                float edad = desdePrimerBrote - avance * ((siguienteBoca + .5f) / bocas.Length);
                if (edad < 0f) break;
                Vector3 punto = bocas[siguienteBoca++];
                if (edad > .28f) continue;
                Emitir(candela, punto + Vector3.up * .042f, Vector3.zero,
                    reducida ? 1.2f : 1.65f, .61f, savia);
                if (!reducida) Estallar(punto, false);
            }

            // El polvo secundario nace junto al borde exterior cuando los adoquines golpean de vuelta.
            while (!reducida && siguienteCaida < bocas.Length)
            {
                float edad = desdePrimerBrote - avance * ((siguienteCaida + .5f) / bocas.Length);
                if (edad < .32f) break;
                int i = siguienteCaida++;
                if (edad > .52f || (baja && i % 2 == 1)) continue;
                Vector3 costado = Vector3.Cross(Vector3.up, (bocas[bocas.Length - 1] - origen).normalized);
                if (i % 2 == 1) costado = -costado;
                Emitir(polvo, bocas[i] + costado * .40f + Vector3.up * .10f, costado * .62f + Vector3.up * .16f,
                    .46f + .15f * Azar(), .44f, new Color(.74f,.62f,.55f,.77f));
            }
            // Tras el frente sólo queda calor bajo las raíces y alguna mota que sube entre ellas.
            if (siguienteBoca == bocas.Length && desdePrimerBrote >= proximaBrasa && retirada01 < .65f)
            {
                proximaBrasa = desdePrimerBrote + (baja ? .17f : .115f);
                bocaEnReposo = (bocaEnReposo + 3) % bocas.Length;
                Vector3 punto = bocas[bocaEnReposo];
                Color tibio = savia;
                tibio.a = .43f * (1f - retirada01);
                Emitir(candela, punto + Vector3.up * .039f, Vector3.zero, 1.33f, 1.05f, tibio);
                if (!reducida)
                {
                    Vector3 lateral = Radial();
                    Emitir(brasas, punto + lateral * .20f + Vector3.up * (.17f + Azar() * .55f),
                        Vector3.up * (.50f + Azar() * .33f) + lateral * .16f, .10f + Azar() * .10f, .70f, nucleo);
                }
            }
            float frente = Mathf.Clamp01(desdePrimerBrote / Mathf.Max(.01f, avance));
            float avisoDesdePalma = Mathf.Max(.01f, desdePalma - desdePrimerBrote);
            float aviso01 = Mathf.Clamp01(desdePalma / avisoDesdePalma);
            // Una sola luz recorre primero la junta y luego la hilera. Se atenúa en el relevo.
            float posicionLuz = desdePrimerBrote < 0f ? aviso01 : frente;
            Vector3 luzMundo = Vector3.Lerp(origen, bocas[bocas.Length - 1], posicionLuz);
            float golpePalma = 4.2f * Mathf.Exp(-desdePalma * 7.4f);
            float onda = desdePrimerBrote < 0f ? 1.7f * Mathf.Sin(Mathf.PI * aviso01) :
                Mathf.SmoothStep(0f, 1f, desdePrimerBrote / .09f) *
                (.39f + 3.05f * Mathf.Exp(-Mathf.Max(0f, desdePrimerBrote - avance) * 3.6f));
            Iluminar(luzMundo + Vector3.up * .48f, (golpePalma + onda) * (1f - retirada01), 2.55f);
        }

        void Estallar(Vector3 punto, bool enPalma)
        {
            int numero = baja ? 2 : enPalma ? 6 : 5;
            for (int i = 0; i < numero; i++)
            {
                Vector3 hacia = Radial();
                Vector3 pie = punto + hacia * (.10f + Azar() * .17f) + Vector3.up * (.12f + Azar() * .08f);
                Color tono = Color.Lerp(tierra, nucleo, Azar() * .32f);
                tono.a = .90f;
                if (i < (baja ? 1 : 3))
                    Emitir(polvo, pie, hacia * (1.15f + Azar() * .8f) + Vector3.up * (.48f + Azar() * .5f),
                        (i == 0 ? 1.46f : .86f) + Azar() * .32f, .49f + Azar() * .32f, tono);
                Vector3 salto = hacia * (1.12f + Azar() * 1.35f) + Vector3.up * (2.10f + Azar() * 1.8f);
                Emitir(astillas, pie, salto, .105f + Azar() * .145f, .31f + Azar() * .28f, Color.Lerp(savia, nucleo, Azar()));
            }
            if (!baja) Emitir(brasas, punto + Vector3.up * .14f, Vector3.up * .61f, .27f, .42f, nucleo);
        }

        void Iluminar(Vector3 punto, float intensidad, float alcance)
        {
            luz.transform.position = punto;
            luz.range = alcance;
            luz.intensity = intensidad * (reducida ? .66f : 1f);
            luz.enabled = !baja && intensidad > .045f;
        }

        Vector3 Radial()
        {
            float angulo = Azar() * 2f * Mathf.PI;
            return new Vector3(Mathf.Cos(angulo), 0f, Mathf.Sin(angulo));
        }

        float Azar()
        {
            semilla = unchecked(1664525u * semilla + 1013904223u);
            return (semilla >> 8) * (1f / 16777216f);
        }

        static void Emitir(ParticleSystem sistema, Vector3 punto, Vector3 velocidad, float tamano, float vida, Color color)
        {
            var particula = new ParticleSystem.EmitParams
            {
                position = punto, velocity = velocidad, startSize = tamano, startLifetime = vida, startColor = color
            };
            sistema.Emit(particula, 1);
        }

        internal void Cancelar()
        {
            foreach (var linea in hebras) linea.enabled = false;
            foreach (var ps in capas) ps.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);
            luz.enabled = false;
            activa = false;
            contactoEmitido = false;
            palmaEncendida = false;
        }
    }
}
