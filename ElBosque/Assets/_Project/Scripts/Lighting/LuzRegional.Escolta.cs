using ElBosque.Core;
using ElBosque.Mission;
using UnityEngine;

namespace ElBosque.Lighting
{
    /// <summary>
    /// Atenuación local y reversible de las luces de la aldea mientras Pip guía al gato de noche (C02.04): el farol de su mano
    /// tiene que ser lo que se sigue. Se deduce de dos hitos del guardado, sin estado propio: está activa entre «desde» (se
    /// atiende su llamada) y «hasta» (llega a su puerta), así que cargar en mitad de la escolta la reproduce y salir de ella
    /// la restaura. Los faroles de la retirada de C02.05 (después de «hasta») no se tocan y siguen guiando.
    /// En las regiones que no tienen esos hitos el factor vale siempre 1 y no cambia nada.
    /// </summary>
    public sealed partial class LuzRegional
    {
        [Header("Atenuación local de la escolta")]
        [SerializeField] string atenuarDesde = "pip_llamada_atendida";
        [SerializeField] string atenuarHasta = "pip_en_puerta";
        [SerializeField, Range(.15f, 1f)] float minimoAtenuado = .38f;
        [SerializeField, Min(.1f)] float segundosDeAtenuacion = 1.6f;

        float factorEscolta = -1f;
        bool enEscolta;
        Light farolPip;
        float intensidadPip, alcancePip;
        bool pipAjustado;
        ScriptedWalk pasoPip;
        Vector3 cristalPrevio, piesPrevios;
        bool conMuestra;
        const float Intervalo = .045f, VidaMota = .34f;
        const int MaximoMotas = 8;
        readonly Vector3[] motas = new Vector3[MaximoMotas];
        readonly Vector3[] derivaMotas = new Vector3[MaximoMotas];
        readonly float[] edades = new float[MaximoMotas];
        int cantidadMotas;
        float desdeMota;

        /// <summary>1 = sin atenuar; <see cref="minimoAtenuado"/> = lo más bajo. Es un fundido suave también con movimiento reducido.</summary>
        float FactorEscolta(float dt)
        {
            enEscolta = !string.IsNullOrEmpty(atenuarDesde) && GameState.HasFlag(atenuarDesde)
                && (string.IsNullOrEmpty(atenuarHasta) || !GameState.HasFlag(atenuarHasta));
            float objetivo = enEscolta ? minimoAtenuado : 1f;
            if (factorEscolta < 0f) factorEscolta = objetivo;
            else factorEscolta = Mathf.MoveTowards(factorEscolta, objetivo, dt * (1f - minimoAtenuado) / segundosDeAtenuacion);
            return factorEscolta;
        }

        void LocalizarFarolDeMano()
        {
            // ConfiguraLucesLocales registra también las luces inactivas. Excluir la copia de la
            // escena de la cabaña y el farol del gancho, que no los mueve el recorrido de Pip.
            foreach (Light l in otrasLuces)
            {
                if (!l || l.name != "Cristal") continue;
                Transform farol = l.transform.parent;
                if (!farol || farol.name != "Farol de mano" || !farol.parent || farol.parent.name != "RightHand") continue;
                pasoPip = l.GetComponentInParent<ScriptedWalk>(true);
                if (!pasoPip || pasoPip.name != "Pip") continue;
                farolPip = l;
                intensidadPip = l.intensity;
                alcancePip = l.range;
                return;
            }
        }

        // Las partidas con el modelo anterior conservan en la escena 1,4 y 2,8 m.
        // Igualar en la guía los mínimos actuales de InstallHandLantern y devolver los originales.
        void AjustarLuzDeMano(float guia)
        {
            if (!farolPip || (guia <= 0f && !pipAjustado)) return;
            farolPip.intensity = Mathf.Lerp(intensidadPip, Mathf.Max(intensidadPip, 2.1f), guia);
            farolPip.range = Mathf.Lerp(alcancePip, Mathf.Max(alcancePip, 3.4f), guia);
            pipAjustado = guia > 0f;
        }

        void LimpiarEstela()
        {
            cantidadMotas = 0;
            desdeMota = 0f;
            conMuestra = false;
        }

        void DibujarFarolDeMano(float noche, bool reducido, float dt)
        {
            if (!farolPip || !farolPip.isActiveAndEnabled || farolPip.intensity <= 0f)
            {
                LimpiarEstela();
                return;
            }
            AjustarLuzDeMano(Mathf.InverseLerp(1f, minimoAtenuado, factorEscolta) * noche);
            Vector3 cristal = farolPip.transform.position;
            // La mano conserva su punto de orientación incluso quieta o con movimiento reducido.
            Disco(cristal, .56f, new Color(1f,.46f,.13f,.30f * noche));
            Disco(cristal, .22f, new Color(1f,.87f,.58f,.96f * noche));
            if (reducido || !enEscolta || !pasoPip || !pasoPip.isActiveAndEnabled || !pasoPip.IsMoving || dt <= 0f || dt > .2f)
            {
                LimpiarEstela();
                return;
            }

            // Decidir si avanza por los pies, no por el balanceo de la mano durante una pausa.
            Vector3 pies = pasoPip.transform.position;
            Vector3 avance = pies - piesPrevios;
            avance.y = 0f;
            float salto = .08f + 3f * dt;
            if (conMuestra && (avance.sqrMagnitude < 1e-8f || avance.sqrMagnitude > salto * salto
                || (cristal - cristalPrevio).sqrMagnitude > .64f)) LimpiarEstela();
            if (conMuestra)
            {
                int vivas = 0;
                for (int i = 0; i < cantidadMotas; i++)
                {
                    float edad = edades[i] + dt;
                    if (edad >= VidaMota) continue;
                    motas[vivas] = motas[i];
                    derivaMotas[vivas] = derivaMotas[i];
                    edades[vivas++] = edad;
                }
                cantidadMotas = vivas;
                // Distribuir las muestras entre dos posiciones reales, incluso a baja tasa de cuadros.
                float intervalo = Nivel == Calidad.Baja ? Intervalo * 2f : Intervalo;
                desdeMota += dt;
                while (desdeMota >= intervalo)
                {
                    desdeMota -= intervalo;
                    if (cantidadMotas >= MaximoMotas) continue;
                    motas[cantidadMotas] = Vector3.Lerp(cristalPrevio, cristal, 1f - desdeMota / dt);
                    // Nacen en el cristal. Un leve ascenso y la inercia opuesta al paso
                    // mantienen las chispas fuera del baño ámbar al oscilar la mano.
                    derivaMotas[cantidadMotas] = Vector3.up * .32f - avance.normalized * .34f;
                    edades[cantidadMotas++] = desdeMota;
                }
                for (int i = 0; i < cantidadMotas; i++)
                {
                    float t = edades[i] / VidaMota;
                    float fuerza = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(.43f, 1f, t));
                    Color chispa = Color.Lerp(new Color(1f, .94f, .76f), new Color(.78f, .66f, 1f),
                        Mathf.SmoothStep(0f, 1f, t * 2.6f));
                    chispa.a = .98f * fuerza * noche;
                    Disco(motas[i] + derivaMotas[i] * t, Mathf.Lerp(.16f, .088f, t * t), chispa);
                }
            }
            cristalPrevio = cristal;
            piesPrevios = pies;
            conMuestra = true;
        }
    }
}
