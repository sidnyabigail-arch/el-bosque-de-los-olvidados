using System.Collections.Generic;
using UnityEngine;

namespace ElBosque.Vfx
{
    /// <summary>
    /// Cómo es cada efecto: sus capas (un sistema de partículas cada una, como mucho tres = tres llamadas de dibujo), montadas por
    /// código. Cada efecto tiene una capa principal que informa (se conserva con movimiento reducido) y capas subordinadas que
    /// adornan. Los colores están medidos en las pinturas de concepto (Art/Regions/conceptos-v1/01-valdara.png y
    /// 07-corazon-blanco-v2.png) y en los materiales de la Corteza; van en sRGB, como se ven en el Inspector.
    ///
    /// Para añadir un efecto: una clave al final de <see cref="VfxKey"/>, un «case» en <see cref="Build"/> con su método, su tope
    /// en <see cref="PoolCap"/>, y su tira en la galería (tools/pendiente/vfx/galeria).
    /// </summary>
    public static class VfxLibrary
    {
        public static readonly int KeyCount = System.Enum.GetValues(typeof(VfxKey)).Length;

        // --- Paleta (sRGB) ---
        // Golpe: crema cálido (luz de los faroles de Valdara #F2C343 aclarada) y miel.
        static readonly Color Crema = Hex(0xFFF4D8), CremaClaro = Hex(0xFFF8EA), Miel = Hex(0xF2C14E), MielClaro = Hex(0xFFE3A3);
        // El eco del zarpazo, paja pálida: el oro saturado queda para la resonancia, para que no se confundan.
        static readonly Color Paja = Hex(0xEBCB8F);
        // Resonancia y arraigo: el hilo dorado del Corazón Blanco (núcleo #FDE8B1, oro #EBA54F).
        static readonly Color Oro = Hex(0xF5C55A), OroNucleo = Hex(0xFFE9B0);
        // Polvo: gris cálido del humo y del empedrado de Valdara (#DABFAC, #DFBCA5), algo apagado.
        // Medido en pantalla: #D8CCBE salía casi blanco sobre la hierba en sombra de Valdara; se baja a medio tono.
        static readonly Color Polvo = Hex(0xC2B19E), PolvoCalido = Hex(0xB39E88), PolvoTierra = Hex(0xA38A72);
        static readonly Color Tierra = Hex(0x6E5443), TierraClara = Hex(0x8A6A52);
        // Corteza: placas (#6A564A) y madera fresca (Corteza Astilla, #C4B0A3 → algo más cálida).
        // Valores separados a propósito: placa oscura (se lee sobre la piedra clara del Corazón) y madera fresca clara (sobre la
        // hierba en sombra de Valdara); medido en las tiras de las dos galerías.
        static readonly Color Placa = Hex(0x5F4B3F), PlacaClara = Hex(0x7E6656), MaderaFresca = Hex(0xDDBE94), MaderaPolvo = Hex(0xB59A80);
        // Corrección: raíz blanca hueso con lila (raíces del Corazón #DEBBA7 a la luz del atardecer; sombra #8C7069).
        static readonly Color Hueso = Hex(0xF0EAE0), Lila = Hex(0xC9B3E6), LilaClaro = Hex(0xE8DFF2);
        // Daño del gato.
        static readonly Color Dolor = Hex(0xEE6A55), BlancoCalido = Hex(0xFFF1EC);

        /// <summary>Cuántos a la vez como mucho de cada clave (el siguiente reutiliza el más antiguo).</summary>
        public static int PoolCap(VfxKey key)
        {
            switch (key)
            {
                case VfxKey.PolvoPaso:
                case VfxKey.PolvoCarrera:
                    return 6;
                case VfxKey.GolpeLigero:
                case VfxKey.EstelaGolpe1:
                case VfxKey.EstelaGolpe2:
                case VfxKey.CortezaAstillas:
                case VfxKey.CortezaRaizSale:
                    return 3;
                default:
                    return 2;
            }
        }

        /// <summary>
        /// Efectos que comunican juego (golpes, arcos, avisos, pulso, daño, recoger, derrota): salen siempre, aunque se pase el tope
        /// de partículas. Los demás (polvo y astillas) solo adornan y se omiten si no hay sitio.
        /// </summary>
        public static bool Essential(VfxKey key)
        {
            switch (key)
            {
                case VfxKey.PolvoPaso:
                case VfxKey.PolvoCarrera:
                case VfxKey.PolvoFrenada:
                case VfxKey.PolvoEsquiva:
                case VfxKey.PolvoAterrizaje:
                case VfxKey.CortezaAstillas:
                    return false;
                default:
                    return true;
            }
        }

        /// <summary>Monta un efecto nuevo colgado de <paramref name="parent"/> (fuera de las reservas solo lo hace la galería).</summary>
        public static VfxInstance Build(VfxKey key, Transform parent, VfxAssets assets)
        {
            var b = new Builder(key, parent, assets);
            switch (key)
            {
                case VfxKey.GolpeLigero: GolpeLigero(b); break;
                case VfxKey.GolpeRemate: GolpeRemate(b); break;
                case VfxKey.EstelaGolpe1: Estela(b, false, 0.78f, 8f, false); break;
                case VfxKey.EstelaGolpe2: Estela(b, true, 0.78f, -8f, false); break;
                case VfxKey.EstelaRemate: Estela(b, false, 0.95f, 5f, true); break;
                case VfxKey.PolvoPaso: PolvoPaso(b); break;
                case VfxKey.PolvoCarrera: PolvoCarrera(b); break;
                case VfxKey.PolvoFrenada: PolvoFrenada(b); break;
                case VfxKey.PolvoEsquiva: PolvoEsquiva(b); break;
                case VfxKey.PolvoAterrizaje: PolvoAterrizaje(b); break;
                case VfxKey.PulsoResonancia: PulsoResonancia(b); break;
                case VfxKey.PulsoInterrumpe: PulsoInterrumpe(b); break;
                case VfxKey.GatoHerido: GatoHerido(b); break;
                case VfxKey.Recoger: Recoger(b); break;
                case VfxKey.CortezaAviso: CortezaAviso(b); break;
                case VfxKey.CortezaRaizSale: CortezaRaizSale(b); break;
                case VfxKey.CortezaAstillas: CortezaAstillas(b); break;
                case VfxKey.CortezaDerrota: CortezaDerrota(b); break;
                case VfxKey.CortezaAvisoBarrido: CortezaAvisoBarrido(b); break;
            }
            return b.Finish();
        }

        // =====================================================================================================================
        // Golpes
        // =====================================================================================================================

        // Golpe 1 y 2 sobre madera: el fotograma 0 es el más fuerte (una estrella crema entera, que se queda quieta durante la
        // parada de golpe porque las partículas siguen el tiempo escalado), y después sus puntas adelgazan y se comen en 0,13 s.
        // Rayas cortas alrededor y un polvillo de madera que sale hacia donde va el golpe.
        static void GolpeLigero(Builder b)
        {
            // El polvillo primero: se dibuja debajo del destello.
            ParticleSystem polvo = b.Layer("Polvillo", false, VfxShape.Voluta, 0.05f, 3);
            b.Burst(polvo, 3);
            var m = polvo.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.3f, 0.42f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.6f, 1.2f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.16f, 0.22f);
            m.startRotation = new ParticleSystem.MinMaxCurve(-0.3f, 0.3f);
            m.startColor = new ParticleSystem.MinMaxGradient(MaderaPolvo, PolvoCalido);
            b.Cone(polvo, 50f, 0.05f, new Vector3(-20f, 0f, 0f));
            b.Drag(polvo, 5f);
            b.Cells(polvo, VfxShape.Voluta, VfxShape.Voluta2);
            b.SizeOverLife(polvo, Curve(0f, 0.6f, 0.4f, 1f, 1f, 1.2f));
            b.Look(polvo, Curve(0f, 0f, 0.35f, 0.05f, 1f, 1f), 0.05f, 1f, 0f, 0.5f);

            ParticleSystem destello = b.Layer("Destello", true, VfxShape.Estallido, 0.05f, 1);
            b.Burst(destello, 1);
            m = destello.main;
            m.startLifetime = 0.11f;
            m.startSize = new ParticleSystem.MinMaxCurve(0.46f, 0.54f);
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.startColor = Crema;
            b.SizeOverLife(destello, Curve(0f, 0.85f, 0.35f, 1.1f, 1f, 1.18f));
            // Desde el primer fotograma lleva un agujero pequeño, que a los 30 ms ya deja ver el punto del golpe.
            b.Look(destello, Curve(0f, 0.12f, 0.3f, 0.38f, 1f, 1f), 0f, 0f, 0.45f, 0.6f);

            ParticleSystem rayas = b.Layer("Rayas", false, VfxShape.Trazo, 0.05f, 6);
            b.Burst(rayas, 6);
            m = rayas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.09f, 0.15f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(5f, 8f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.07f, 0.09f);
            m.startColor = Crema;
            b.Sphere(rayas, 0.14f);
            b.Drag(rayas, 14f);
            b.Stretch(rayas, 3f, 0.02f);
            b.Look(rayas, Curve(0f, 0f, 1f, 1f), 0f, 0f, 0.5f, 0.6f);
        }

        // Remate: estrella más grande que se sostiene más, un aro de choque miel que se abre y más rayas, más largas.
        static void GolpeRemate(Builder b)
        {
            ParticleSystem destello = b.Layer("Destello", true, VfxShape.Estallido, 0.05f, 1);
            b.Burst(destello, 1);
            var m = destello.main;
            m.startLifetime = 0.16f;
            m.startSize = 0.78f;
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.startColor = CremaClaro;
            b.SizeOverLife(destello, Curve(0f, 0.8f, 0.3f, 1.12f, 1f, 1.2f));
            b.Look(destello, Curve(0f, 0.1f, 0.25f, 0.32f, 1f, 1f), 0f, 0f, 0.45f, 0.6f);

            ParticleSystem onda = b.Layer("Onda", true, VfxShape.Anillo, 0.05f, 1);
            b.Burst(onda, 1);
            m = onda.main;
            m.startLifetime = 0.22f;
            m.startSize = 1.05f;
            m.startColor = new Color(CremaClaro.r, CremaClaro.g, CremaClaro.b, 0.9f);
            b.SizeOverLife(onda, Curve(0f, 0.22f, 0.45f, 0.85f, 1f, 1f));
            b.Look(onda, Curve(0f, 0.1f, 0.4f, 0.5f, 1f, 1f), 0f, 0f, 0.6f, 0.6f);

            ParticleSystem rayas = b.Layer("Rayas", false, VfxShape.Trazo, 0.05f, 9);
            b.Burst(rayas, 9);
            m = rayas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.12f, 0.2f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(7f, 11f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.08f, 0.1f);
            m.startColor = Crema;
            b.Sphere(rayas, 0.18f);
            b.Drag(rayas, 14f);
            b.Stretch(rayas, 3f, 0.025f);
            b.Look(rayas, Curve(0f, 0f, 1f, 1f), 0f, 0f, 0.5f, 0.6f);
        }

        // Zarpazo: una cinta curva delante del gato (radio exterior «size» m, a la altura de la pata) que aparece entera, gira un
        // poco en el sentido del golpe frenando y se come desde la cola: queda la cabeza, donde está la pata. «leftward» = de
        // derecha a izquierda; «roll» inclina el plano del arco (grados). El remate lleva un eco miel detrás y motas que salen.
        static void Estela(Builder b, bool leftward, float size, float roll, bool remate)
        {
            float sweep = leftward ? -1f : 1f;
            // Tumbado del todo, atacando hacia la cámara el arco se veía de canto (una raya bajo el gato): se inclina un 45 %
            // hacia ella. De lado apenas cambia; de frente pasa a leerse como una media luna.
            b.CameraTilt = 0.45f;
            ParticleSystem arco = b.Layer("Arco", true, VfxShape.Trazo, 0.05f, 1);
            b.Burst(arco, 1);
            var m = arco.main;
            m.startLifetime = remate ? 0.22f : 0.17f;
            m.startSize = size;
            m.startColor = Crema;
            b.Arc(arco, leftward, -18f * sweep, roll);
            b.SpinY(arco, Curve(0f, 9f * sweep, 0.45f, 1.5f * sweep, 1f, 0f));
            b.SizeOverLife(arco, Curve(0f, 0.94f, 1f, 1.04f));
            b.Look(arco, Curve(0f, 0f, 0.3f, 0.06f, 1f, 1f), 0f, 0f, 0.35f);

            ParticleSystem eco = b.Layer("Eco", false, VfxShape.Trazo, 0.05f, 1);
            b.Burst(eco, 1, 0.02f);
            m = eco.main;
            m.startLifetime = remate ? 0.2f : 0.14f;
            m.startSize = size * 0.88f;
            m.startColor = new Color(Paja.r, Paja.g, Paja.b, 0.8f);
            b.Arc(eco, leftward, -34f * sweep, roll);
            b.SpinY(eco, Curve(0f, 8f * sweep, 0.5f, 1f * sweep, 1f, 0f));
            b.Look(eco, Curve(0f, 0.08f, 0.25f, 0.2f, 1f, 1f), 0f, 0f, 0.6f);

            if (!remate) return;
            ParticleSystem motas = b.Layer("Motas", false, VfxShape.Brillo, 0.08f, 5);
            m = motas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.22f, 0.34f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.8f, 1.6f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.05f, 0.08f);
            m.startColor = MielClaro;
            var em = motas.emission;
            em.rateOverTime = 60f;
            var sh = motas.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Circle;
            sh.radius = size * 0.82f;
            sh.radiusThickness = 0f;
            sh.arc = 100f;
            sh.rotation = new Vector3(90f, leftward ? 140f : -40f, 0f);
            b.Drag(motas, 4f);
            b.Look(motas, Curve(0f, 0f, 0.4f, 0.25f, 1f, 1f), 0f, 0f, 0.7f);
        }

        // =====================================================================================================================
        // Polvo: volutas grises cálidas con luz arriba, sombra lila y borde oscuro, que crecen, se rompen a trozos y desaparecen.
        // =====================================================================================================================

        static ParticleSystem Volutas(Builder b, string name, bool informs, int count, float duration)
        {
            ParticleSystem ps = b.Layer(name, informs, VfxShape.Voluta, duration, count);
            var m = ps.main;
            m.startRotation = new ParticleSystem.MinMaxCurve(-0.25f, 0.25f);
            m.startColor = new ParticleSystem.MinMaxGradient(Polvo, PolvoCalido);
            b.Cells(ps, VfxShape.Voluta, VfxShape.Voluta2);
            b.Flip(ps, 0.5f);
            b.SizeOverLife(ps, Curve(0f, 0.55f, 0.35f, 1f, 1f, 1.18f));
            b.Look(ps, Curve(0f, 0f, 0.4f, 0.06f, 1f, 1f), 0.06f, 1f, 0f, 0.3f);
            return ps;
        }

        static void PolvoPaso(Builder b)
        {
            ParticleSystem a = Volutas(b, "Polvo", true, 1, 0.05f);
            b.Burst(a, 1);
            var m = a.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.38f, 0.46f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.2f, 0.35f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.2f, 0.25f);
            b.Cone(a, 20f, 0.02f, new Vector3(-60f, 180f, 0f));
            b.Drag(a, 3f);

            ParticleSystem c = Volutas(b, "Polvo lateral", false, 2, 0.05f);
            b.Burst(c, 2, 0.03f);
            m = c.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.3f, 0.4f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.25f, 0.45f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.12f, 0.16f);
            b.Cone(c, 70f, 0.04f, new Vector3(-80f, 180f, 0f));
            b.Drag(c, 4f);
        }

        static void PolvoCarrera(Builder b)
        {
            ParticleSystem a = Volutas(b, "Polvo", true, 2, 0.05f);
            b.Burst(a, 2);
            var m = a.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.45f, 0.58f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.6f, 1.0f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.25f, 0.32f);
            b.Cone(a, 22f, 0.03f, new Vector3(-35f, 180f, 0f));
            b.Drag(a, 4f);

            ParticleSystem c = Volutas(b, "Polvo de cola", false, 2, 0.05f);
            b.Burst(c, 2, 0.04f);
            m = c.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.45f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.3f, 0.6f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.15f, 0.2f);
            b.Cone(c, 45f, 0.05f, new Vector3(-50f, 180f, 0f));
            b.Drag(c, 4f);

            ParticleSystem piedras = b.Layer("Piedrecitas", false, VfxShape.Terron, 0.05f, 3);
            b.Burst(piedras, 3);
            m = piedras.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.3f, 0.4f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(1.2f, 1.9f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.05f, 0.07f);
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.gravityModifier = 0.55f;
            m.startColor = new ParticleSystem.MinMaxGradient(Tierra, TierraClara);
            b.Cone(piedras, 25f, 0.03f, new Vector3(-50f, 180f, 0f));
            b.Look(piedras, Curve(0f, 0f, 0.7f, 0f, 1f, 1f), 0f, 1f, 0f, 0.3f);
        }

        // Frenada: forward = hacia donde iba. El polvo sale por delante de los pies, a ras de suelo, con un rizo de viento.
        static void PolvoFrenada(Builder b)
        {
            ParticleSystem a = Volutas(b, "Polvo", true, 4, 0.08f);
            b.Burst(a, 4);
            var m = a.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.5f, 0.62f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.9f, 1.5f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.22f, 0.32f);
            b.Cone(a, 30f, 0.12f, new Vector3(-12f, 0f, 0f));
            b.Drag(a, 4.5f);

            ParticleSystem rizo = b.Layer("Rizo", false, VfxShape.Remolino, 0.05f, 1);
            b.Burst(rizo, 1, 0.04f);
            m = rizo.main;
            m.startLifetime = 0.42f;
            m.startSpeed = 0.6f;
            m.startSize = 0.32f;
            m.startColor = Polvo;
            b.Cone(rizo, 5f, 0.01f, new Vector3(-25f, 0f, 0f));
            b.Drag(rizo, 3f);
            b.SizeOverLife(rizo, Curve(0f, 0.6f, 0.4f, 1f, 1f, 1.1f));
            b.Look(rizo, Curve(0f, 0f, 0.35f, 0.05f, 1f, 1f), 0f, 1f, 0f, 0.3f);

            ParticleSystem piedras = b.Layer("Piedrecitas", false, VfxShape.Terron, 0.05f, 4);
            b.Burst(piedras, 4);
            m = piedras.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.32f, 0.42f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(1.4f, 2.2f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.05f, 0.07f);
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.gravityModifier = 0.6f;
            m.startColor = new ParticleSystem.MinMaxGradient(Tierra, TierraClara);
            b.Cone(piedras, 28f, 0.06f, new Vector3(-30f, 0f, 0f));
            b.Look(piedras, Curve(0f, 0f, 0.7f, 0f, 1f, 1f), 0f, 1f, 0f, 0.3f);
        }

        // Esquiva: forward = sentido de la esquiva. Polvo en el sitio de salida, empujado hacia atrás, y tres rayas de velocidad.
        static void PolvoEsquiva(Builder b)
        {
            ParticleSystem a = Volutas(b, "Polvo", true, 3, 0.05f);
            b.Burst(a, 3);
            var m = a.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.48f, 0.6f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.8f, 1.3f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.26f, 0.36f);
            b.Cone(a, 40f, 0.06f, new Vector3(-15f, 180f, 0f));
            b.Drag(a, 4.5f);

            ParticleSystem rayas = b.Layer("Rayas", false, VfxShape.Trazo, 0.05f, 3);
            b.Burst(rayas, 3, 0.02f);
            m = rayas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.16f, 0.22f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(3.5f, 4.5f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.06f, 0.08f);
            m.startColor = new Color(1f, 0.98f, 0.94f, 0.85f);
            var sh = rayas.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Box;
            sh.scale = new Vector3(0.3f, 0.35f, 0.01f);
            sh.position = new Vector3(0f, 0.25f, 0f);
            b.Drag(rayas, 12f);
            b.Stretch(rayas, 5f, 0.05f);
            b.Look(rayas, Curve(0f, 0f, 1f, 1f), 0f, 0f, 0.3f, 0.3f);

            ParticleSystem c = Volutas(b, "Polvo tardío", false, 2, 0.05f);
            b.Burst(c, 2, 0.08f);
            m = c.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.45f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.3f, 0.6f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.17f, 0.22f);
            b.Cone(c, 60f, 0.08f, new Vector3(-30f, 180f, 0f));
            b.Drag(c, 4f);
        }

        // Aterrizaje: un aro bajo de volutas que se abre y un aro de choque en el suelo.
        static void PolvoAterrizaje(Builder b)
        {
            ParticleSystem a = Volutas(b, "Polvo", true, 7, 0.05f);
            b.Burst(a, 7);
            var m = a.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.45f, 0.58f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(1.0f, 1.4f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.2f, 0.3f);
            var sh = a.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Circle;
            sh.radius = 0.12f;
            sh.radiusThickness = 0f;
            sh.rotation = new Vector3(90f, 0f, 0f);
            sh.randomDirectionAmount = 0f;
            b.Drag(a, 5.5f);

            ParticleSystem aro = b.Layer("Aro", false, VfxShape.Anillo, 0.05f, 1);
            b.Burst(aro, 1);
            m = aro.main;
            m.startLifetime = 0.26f;
            m.startSize = 0.95f;
            m.startColor = new Color(Polvo.r, Polvo.g, Polvo.b, 0.7f);
            b.Ground(aro);
            b.SizeOverLife(aro, Curve(0f, 0.3f, 0.6f, 0.9f, 1f, 1f));
            b.Look(aro, Curve(0f, 0f, 0.5f, 0.35f, 1f, 1f), 0f, 1f, 0f, 0.15f);
        }

        // =====================================================================================================================
        // Resonancia (oro miel, el lenguaje del hilo dorado: cinta luminosa con cuentas)
        // =====================================================================================================================

        // Pulso: position = los pies del gato. El aro se abre hasta 2,5 m en 0,35 s (como ResonancePulse.ringSeconds), adelgazando,
        // y se rompe en trazos; doce cuentas viajan con él; la campanilla destella a la altura del cuello.
        static void PulsoResonancia(Builder b)
        {
            b.Peak = 0.35f;
            ParticleSystem aro = b.Layer("Aro", true, VfxShape.Anillo, 0.05f, 1);
            b.Burst(aro, 1);
            var m = aro.main;
            m.startLifetime = 0.62f;
            m.startSize = 2.5f / 0.41f;           // el aro del atlas está al 41 % del tamaño de la partícula
            m.startColor = Oro;
            b.Ground(aro);
            b.SizeOverLife(aro, Curve(0f, 0.08f, 0.2f, 0.62f, 0.565f, 1f, 1f, 1.02f));
            b.Look(aro, Curve(0f, 0f, 0.565f, 0.66f, 0.8f, 0.78f, 1f, 1f), 0f, 0f, 0.75f, 0.15f);
            b.Fade(aro, 0.75f);

            ParticleSystem cuentas = b.Layer("Cuentas", false, VfxShape.Brillo, 0.05f, 12);
            b.Burst(cuentas, 12);
            m = cuentas.main;
            m.startLifetime = 0.62f;
            m.startSize = new ParticleSystem.MinMaxCurve(0.09f, 0.12f);
            m.startColor = OroNucleo;
            var sh = cuentas.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Circle;
            sh.radius = 0.2f;
            sh.radiusThickness = 0f;
            sh.arcMode = ParticleSystemShapeMultiModeValue.BurstSpread;
            sh.arcSpread = 1f / 12f;
            sh.rotation = new Vector3(90f, 0f, 0f);
            sh.position = new Vector3(0f, 0.06f, 0f);
            var vel = cuentas.velocityOverLifetime;
            vel.enabled = true;
            vel.space = ParticleSystemSimulationSpace.Local;
            // Velocidad que sigue al aro (su radio: 0,2 → 1,55 → 2,5 m a los 0 → 0,124 → 0,35 s).
            vel.radial = new ParticleSystem.MinMaxCurve(1f, Curve(0f, 14f, 0.2f, 7.2f, 0.565f, 0.3f, 1f, 0f));
            b.Look(cuentas, Curve(0f, 0f, 0.45f, 0.24f, 1f, 1f), 0f, 0f, 0.8f, 0.2f);

            ParticleSystem campana = b.Layer("Campanilla", true, VfxShape.Disco, 0.05f, 1);
            b.Burst(campana, 1);
            m = campana.main;
            m.startLifetime = 0.28f;
            m.startSize = 0.65f;
            m.startColor = new Color(Oro.r, Oro.g, Oro.b, 0.45f);
            sh = campana.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Sphere;
            sh.radius = 0.001f;
            sh.position = new Vector3(0f, 0.45f, 0f);
            b.SizeOverLife(campana, Curve(0f, 0.5f, 0.3f, 1f, 1f, 1.1f));
            b.Look(campana, Curve(0f, 0f, 0.5f, 0.15f, 1f, 1f), 1f, 0f, 1f, 0.4f);
        }

        // Interrupción: position = el centro del enemigo. Un cerco miel se cierra sobre él (0,12 s), destella una chispa y quedan
        // cuatro estrellitas dando vueltas sobre la cabeza mientras dura el aturdimiento (0,8 s).
        static void PulsoInterrumpe(Builder b)
        {
            b.Peak = 0.12f;
            ParticleSystem cerco = b.Layer("Cerco", true, VfxShape.Anillo, 0.05f, 1);
            b.Burst(cerco, 1);
            var m = cerco.main;
            m.startLifetime = 0.34f;
            m.startSize = 1.5f;
            m.startColor = Oro;
            b.SizeOverLife(cerco, Curve(0f, 1f, 0.35f, 0.42f, 1f, 0.36f));
            b.Look(cerco, Curve(0f, 0.25f, 0.35f, 0.4f, 0.55f, 0.5f, 1f, 1f), 0f, 0f, 0.7f, 0.6f);

            ParticleSystem chispa = b.Layer("Chispa", true, VfxShape.Chispa, 0.05f, 1);
            b.Burst(chispa, 1, 0.1f);
            m = chispa.main;
            m.startLifetime = 0.24f;
            m.startSize = 0.6f;
            m.startColor = OroNucleo;
            b.SizeOverLife(chispa, Curve(0f, 0.5f, 0.25f, 1.05f, 1f, 0.8f));
            b.Look(chispa, Curve(0f, 0f, 0.4f, 0.05f, 1f, 1f), 0f, 0f, 0.6f, 0.7f);

            ParticleSystem estrellas = b.Layer("Estrellitas", false, VfxShape.Chispa, 0.05f, 4);
            b.Burst(estrellas, 4, 0.12f);
            m = estrellas.main;
            m.startLifetime = 0.8f;
            m.startSize = new ParticleSystem.MinMaxCurve(0.15f, 0.19f);
            m.startColor = Miel;
            var sh = estrellas.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Circle;
            sh.radius = 0.3f;
            sh.radiusThickness = 0f;
            sh.arcMode = ParticleSystemShapeMultiModeValue.BurstSpread;
            sh.arcSpread = 0.25f;
            sh.rotation = new Vector3(90f, 0f, 0f);
            sh.position = new Vector3(0f, 0.55f, 0f);
            var vel = estrellas.velocityOverLifetime;
            vel.enabled = true;
            vel.space = ParticleSystemSimulationSpace.Local;
            vel.orbitalY = new ParticleSystem.MinMaxCurve(6f);
            b.SizeOverLife(estrellas, Curve(0f, 0f, 0.12f, 1.2f, 0.3f, 0.85f, 0.5f, 1.1f, 0.7f, 0.85f, 1f, 0.6f));
            b.Look(estrellas, Curve(0f, 0f, 0.75f, 0f, 1f, 1f), 0f, 0f, 0.6f, 0.6f);
        }

        // =====================================================================================================================
        // El gato
        // =====================================================================================================================

        // Daño: position = el pecho del gato. Estrella blanca cálida, rayas de dolor coral y esquirlas de raíz blanca (lo que le dio).
        static void GatoHerido(Builder b)
        {
            ParticleSystem destello = b.Layer("Destello", true, VfxShape.Estallido, 0.05f, 1);
            b.Burst(destello, 1);
            var m = destello.main;
            m.startLifetime = 0.14f;
            m.startSize = 0.6f;
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.startColor = BlancoCalido;
            b.SizeOverLife(destello, Curve(0f, 0.8f, 0.35f, 1.1f, 1f, 1.15f));
            b.Look(destello, Curve(0f, 0.1f, 0.3f, 0.35f, 1f, 1f), 0f, 0f, 0.25f, 0.5f);

            ParticleSystem rayas = b.Layer("Rayas de dolor", true, VfxShape.Trazo, 0.05f, 5);
            b.Burst(rayas, 5);
            m = rayas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.14f, 0.2f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(4f, 6f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.08f, 0.1f);
            m.startColor = Dolor;
            var sh = rayas.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Circle;
            sh.radius = 0.16f;
            sh.radiusThickness = 0f;
            sh.arcMode = ParticleSystemShapeMultiModeValue.BurstSpread;
            sh.arcSpread = 0.2f;
            b.FaceCameraShape(rayas);
            b.Drag(rayas, 12f);
            b.Stretch(rayas, 2.6f, 0.03f);
            b.Look(rayas, Curve(0f, 0f, 1f, 1f), 0f, 0f, 0.1f, 0.5f);

            ParticleSystem esquirlas = b.Layer("Esquirlas", false, VfxShape.Esquirla, 0.05f, 4);
            b.Burst(esquirlas, 4);
            m = esquirlas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.3f, 0.4f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(1.6f, 2.4f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.09f, 0.12f);
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.gravityModifier = 0.7f;
            m.startColor = Hueso;
            b.Sphere(esquirlas, 0.05f);
            b.Spin(esquirlas, 8f);
            b.Look(esquirlas, Curve(0f, 0f, 0.65f, 0f, 1f, 1f), 0f, 1f, 0f, 0.4f);
        }

        // Recoger: position = donde estaba la pieza. Un aro miel en el suelo, tres destellos escalonados y motas que suben.
        static void Recoger(Builder b)
        {
            b.Peak = 0.08f;
            ParticleSystem aro = b.Layer("Aro", true, VfxShape.Anillo, 0.05f, 1);
            b.Burst(aro, 1);
            var m = aro.main;
            m.startLifetime = 0.36f;
            m.startSize = 1.1f;
            m.startColor = Oro;
            b.Ground(aro);
            b.SizeOverLife(aro, Curve(0f, 0.3f, 0.5f, 0.9f, 1f, 1f));
            b.Look(aro, Curve(0f, 0f, 0.5f, 0.4f, 1f, 1f), 0f, 0f, 0.75f, 0.12f);

            ParticleSystem destellos = b.Layer("Destellos", true, VfxShape.Chispa, 0.2f, 3);
            var em = destellos.emission;
            em.SetBursts(new[] { new ParticleSystem.Burst(0f, 1), new ParticleSystem.Burst(0.08f, 1), new ParticleSystem.Burst(0.16f, 1) });   // duración 0,2
            m = destellos.main;
            m.startLifetime = 0.3f;
            m.startSize = new ParticleSystem.MinMaxCurve(0.18f, 0.26f);
            m.startColor = OroNucleo;
            var sh = destellos.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Sphere;
            sh.radius = 0.16f;
            sh.position = new Vector3(0f, 0.2f, 0f);
            b.SizeOverLife(destellos, Curve(0f, 0f, 0.2f, 1.15f, 0.5f, 0.9f, 1f, 0.5f));
            b.Look(destellos, Curve(0f, 0f, 0.6f, 0.1f, 1f, 1f), 0f, 0f, 0.7f, 0.3f);

            ParticleSystem motas = b.Layer("Motas", false, VfxShape.Brillo, 0.15f, 6);
            em = motas.emission;
            em.SetBursts(new[] { new ParticleSystem.Burst(0f, 3), new ParticleSystem.Burst(0.1f, 3) });
            m = motas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.55f, 0.75f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.5f, 0.9f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.05f, 0.075f);
            m.startColor = MielClaro;
            b.Cone(motas, 25f, 0.15f, new Vector3(-90f, 0f, 0f));
            b.Drag(motas, 1.5f);
            b.Look(motas, Curve(0f, 0f, 0.4f, 0.24f, 1f, 1f), 0f, 0f, 0.75f, 0.3f);
        }

        // =====================================================================================================================
        // La Corteza (corrección: raíz blanca hueso con lila; bordes duplicados)
        // =====================================================================================================================

        // Aviso del golpe de raíces: position = el centro de la franja que daña, en el suelo (Corteza.cs: de 0 a 1,6 m por delante
        // de ella y 0,45 m a cada lado, así que unos 0,8–0,9 m por delante de sus pies), forward = su frente. Un rayado lila tenue y un borde hueso que se encienden, y
        // un segundo borde, el «eco», que empieza un 50 % más grande y se cierra sobre el primero justo al golpear (0,8 s): el
        // borde duplicado del guion (§14.3) hace de reloj. Con Play(..., seconds) se ajusta a otra ventana.
        static void CortezaAviso(Builder b) => Aviso(b, VfxShape.Franja, new Vector3(0.9f / 0.88f, 1.6f / 0.88f, 1f), new Vector3(0f, 0.035f, 0f), 0.8f);

        // Aviso del barrido (Cortezas de la noche): position = sus pies, forward = su frente; el abanico de ±112° y 1,48 m de radio
        // alrededor de ella, 0,9 s.
        static void CortezaAvisoBarrido(Builder b) => Aviso(b, VfxShape.Abanico, new Vector3(1.48f / 0.45f, 1.48f / 0.45f, 1f), new Vector3(0f, 0.035f, 0f), 0.9f);

        static void Aviso(Builder b, VfxShape shape, Vector3 size, Vector3 centre, float windup)
        {
            b.Peak = windup;
            float life = windup + 0.07f;
            float hit = windup / life;

            ParticleSystem zona = b.Layer("Zona", true, shape, 0.05f, 1);
            b.Burst(zona, 1);
            var m = zona.main;
            m.startLifetime = life;
            m.startColor = LilaClaro;
            b.Decal(zona, size, centre);
            b.Alpha(zona, 0f, 0f, 0.15f, 0.25f, hit * 0.7f, 0.32f, hit * 0.85f, 0.5f, hit, 0.65f, 1f, 0f);
            b.Look(zona, Curve(0f, 0f, hit, 0f, 1f, 1f), 0f, 0f, 0.35f, 0.1f);

            ParticleSystem borde = b.Layer("Borde", true, shape, 0.05f, 1);
            b.Burst(borde, 1);
            m = borde.main;
            m.startLifetime = life;
            m.startColor = Hueso;
            b.Decal(borde, size, centre);
            b.Alpha(borde, 0f, 0f, 0.1f, 0.55f, hit * 0.8f, 0.75f, hit, 1f, 1f, 0f);
            b.Look(borde, Curve(0f, 0.2f, hit, 0.18f, 1f, 1f), 0f, 0f, 0.3f, 0.1f);

            ParticleSystem eco = b.Layer("Eco", true, shape, 0.05f, 1);
            b.Burst(eco, 1);
            m = eco.main;
            m.startLifetime = life;
            m.startColor = Lila;
            b.Decal(eco, size, centre);
            b.SizeOverLife(eco, new AnimationCurve(new Keyframe(0f, 1.5f, 0f, -0.2f), new Keyframe(hit, 1f, -1.6f, 0f), new Keyframe(1f, 1f)));
            b.Alpha(eco, 0f, 0f, 0.25f, 0.45f, hit, 0.95f, 1f, 0f);
            b.Look(eco, Curve(0f, 0.22f, hit, 0.18f, 1f, 1f), 0f, 0f, 0.5f, 0.1f);
        }

        // Las raíces rompen el suelo: position = el centro de la franja (o de la raíz, con scale menor), forward = el frente de la
        // Corteza. Terrones que saltan y caen, polvo de tierra que sube y esquirlas blancas de raíz.
        static void CortezaRaizSale(Builder b)
        {
            ParticleSystem terrones = b.Layer("Terrones", true, VfxShape.Terron, 0.05f, 10);
            b.Burst(terrones, 10);
            var m = terrones.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.5f, 0.7f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(1.8f, 3f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.1f, 0.17f);
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.gravityModifier = 0.85f;
            m.startColor = new ParticleSystem.MinMaxGradient(Tierra, TierraClara);
            b.BoxUp(terrones, new Vector3(0.6f, 0.02f, 1.3f), 25f);
            b.Spin(terrones, 7f);
            b.Look(terrones, Curve(0f, 0f, 0.75f, 0f, 1f, 1f), 0f, 1f, 0f, 0.3f);

            ParticleSystem polvo = Volutas(b, "Polvo", false, 6, 0.05f);
            b.Burst(polvo, 6);
            m = polvo.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.5f, 0.65f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.8f, 1.3f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.34f, 0.48f);
            m.startColor = new ParticleSystem.MinMaxGradient(PolvoTierra, PolvoCalido);
            b.BoxUp(polvo, new Vector3(0.5f, 0.02f, 1.2f), 35f);
            b.Drag(polvo, 3f);

            ParticleSystem esquirlas = b.Layer("Esquirlas", false, VfxShape.Esquirla, 0.05f, 6);
            b.Burst(esquirlas, 6);
            m = esquirlas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.45f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(2.8f, 3.8f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.1f, 0.15f);
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.gravityModifier = 0.9f;
            m.startColor = Hueso;
            b.BoxUp(esquirlas, new Vector3(0.4f, 0.02f, 1.1f), 15f);
            b.Spin(esquirlas, 9f);
            b.Look(esquirlas, Curve(0f, 0f, 0.7f, 0f, 1f, 1f), 0f, 1f, 0f, 0.3f);
        }

        // Astillas: position = el punto del golpe sobre la Corteza, forward = el sentido del golpe (del gato hacia ella). Placas de
        // corteza parda y astillas de madera fresca que salen en cono, giran y caen; un poco de polvo de madera.
        static void CortezaAstillas(Builder b)
        {
            ParticleSystem placas = b.Layer("Placas", false, VfxShape.Placa, 0.05f, 4);
            b.Burst(placas, 4);
            var m = placas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.5f, 0.65f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(2f, 3.2f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.11f, 0.16f);
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.gravityModifier = 1f;
            m.startColor = new ParticleSystem.MinMaxGradient(Placa, PlacaClara);
            b.Cone(placas, 50f, 0.05f, new Vector3(-25f, 0f, 0f));
            b.Spin(placas, 10f);
            b.Look(placas, Curve(0f, 0f, 0.7f, 0f, 1f, 1f), 0f, 1f, 0f, 0.5f);

            ParticleSystem astillas = b.Layer("Astillas", true, VfxShape.Astilla, 0.05f, 4);
            b.Burst(astillas, 4);
            m = astillas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.4f, 0.5f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(2.5f, 4f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.17f, 0.25f);
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.gravityModifier = 0.8f;
            m.startColor = MaderaFresca;
            b.Cone(astillas, 55f, 0.05f, new Vector3(-30f, 0f, 0f));
            b.Spin(astillas, 12f);
            b.Look(astillas, Curve(0f, 0f, 0.7f, 0f, 1f, 1f), 0f, 1f, 0f, 0.5f);

            ParticleSystem polvo = Volutas(b, "Polvillo", false, 2, 0.05f);
            b.Burst(polvo, 2);
            m = polvo.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.45f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.4f, 0.7f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.12f, 0.16f);
            m.startColor = new ParticleSystem.MinMaxGradient(MaderaPolvo, PolvoCalido);
            b.Cone(polvo, 50f, 0.04f, new Vector3(-10f, 0f, 0f));
            b.Drag(polvo, 4f);
        }

        // Derrota: position = el centro del cuerpo de la Corteza (0,6 m sobre sus pies), forward = su frente. El sello (0,62 m de
        // alto y 0,27 por delante en el modelo) parpadea y se apaga en 0,9 s; después caen placas a tandas mientras se desmonta y
        // sale polvo de la base (0,6 m más abajo), también cuando se hunde (4,2 s).
        static void CortezaDerrota(Builder b)
        {
            ParticleSystem sello = b.Layer("Sello", true, VfxShape.Disco, 0.05f, 1);
            b.Burst(sello, 1);
            var m = sello.main;
            m.startLifetime = 0.95f;
            m.startSize = 0.95f;
            m.startColor = new Color(LilaClaro.r, LilaClaro.g, LilaClaro.b, 0.75f);
            var sh = sello.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Sphere;
            sh.radius = 0.001f;
            sh.position = new Vector3(0f, 0.02f, 0.27f);
            b.Alpha(sello, 0f, 1f, 0.12f, 0.35f, 0.22f, 1f, 0.36f, 0.25f, 0.48f, 0.9f, 0.62f, 0.2f, 0.74f, 0.7f, 1f, 0f);
            b.SizeOverLife(sello, Curve(0f, 1f, 0.75f, 0.7f, 1f, 0.3f));
            b.Look(sello, Curve(0f, 0f, 0.75f, 0.2f, 1f, 0.6f), 1f, 0f, 1f, 0.5f);

            ParticleSystem placas = b.Layer("Placas", false, VfxShape.Placa, 2.6f, 11);
            var em = placas.emission;
            em.SetBursts(new[] { new ParticleSystem.Burst(0.9f, 3), new ParticleSystem.Burst(1.3f, 3), new ParticleSystem.Burst(1.8f, 3), new ParticleSystem.Burst(2.4f, 2) });
            m = placas.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.6f, 0.8f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.6f, 1.4f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.12f, 0.19f);
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            m.gravityModifier = 0.9f;
            m.startColor = new ParticleSystem.MinMaxGradient(Placa, PlacaClara);
            sh = placas.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Sphere;
            sh.radius = 0.32f;
            sh.position = new Vector3(0f, -0.05f, 0f);
            b.Spin(placas, 6f);
            b.Look(placas, Curve(0f, 0f, 0.7f, 0f, 1f, 1f), 0f, 1f, 0f, 0.4f);

            ParticleSystem polvo = Volutas(b, "Polvo", false, 10, 4.3f);
            em = polvo.emission;
            em.SetBursts(new[] { new ParticleSystem.Burst(1f, 3), new ParticleSystem.Burst(2f, 3), new ParticleSystem.Burst(4.2f, 4) });
            m = polvo.main;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.8f, 1f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.4f, 0.7f);
            m.startSize = new ParticleSystem.MinMaxCurve(0.3f, 0.42f);
            m.startColor = new ParticleSystem.MinMaxGradient(PolvoTierra, PolvoCalido);
            sh = polvo.shape;
            sh.enabled = true;
            sh.shapeType = ParticleSystemShapeType.Circle;
            sh.radius = 0.35f;
            sh.radiusThickness = 0f;
            sh.rotation = new Vector3(90f, 0f, 0f);
            sh.position = new Vector3(0f, -0.58f, 0f);
            b.Drag(polvo, 2.5f);
        }

        // =====================================================================================================================
        // Ayudas
        // =====================================================================================================================

        static Color Hex(int rgb) => new Color(((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f, 1f);

        /// <summary>
        /// Curva por pares (tiempo, valor), recta entre claves: no se pasa de los valores dados (con tangentes suaves, una erosión
        /// que sube de golpe al final bajaba antes por debajo de 0 y rellenaba la forma entera). Para suavizar, más claves.
        /// </summary>
        internal static AnimationCurve Curve(params float[] timeValue)
        {
            int n = timeValue.Length / 2;
            var keys = new Keyframe[n];
            for (int i = 0; i < n; i++)
            {
                float t = timeValue[i * 2], v = timeValue[i * 2 + 1];
                float inT = i > 0 ? (v - timeValue[i * 2 - 1]) / Mathf.Max(1e-4f, t - timeValue[i * 2 - 2]) : 0f;
                float outT = i < n - 1 ? (timeValue[i * 2 + 3] - v) / Mathf.Max(1e-4f, timeValue[i * 2 + 2] - t) : 0f;
                if (i == 0) inT = outT;
                if (i == n - 1) outT = inT;
                keys[i] = new Keyframe(t, v, inT, outT);
            }
            return new AnimationCurve(keys);
        }

        /// <summary>Monta las capas de un efecto con los ajustes comunes y lo cierra en un <see cref="VfxInstance"/>.</summary>
        internal sealed class Builder
        {
            static readonly List<ParticleSystemVertexStream> Streams = new List<ParticleSystemVertexStream>
            {
                ParticleSystemVertexStream.Position,
                ParticleSystemVertexStream.Color,
                ParticleSystemVertexStream.UV,
                ParticleSystemVertexStream.Custom1XYZW,
                ParticleSystemVertexStream.Custom2X,
            };

            readonly VfxKey key;
            readonly GameObject root;
            readonly VfxAssets assets;
            readonly List<ParticleSystem> systems = new List<ParticleSystem>();
            readonly List<bool> informs = new List<bool>();

            /// <summary>Segundo del momento fuerte (para encajarlo en una ventana de juego con Play(..., seconds)).</summary>
            public float Peak;
            public bool Loops;
            public bool Flat = true;
            /// <summary>0–1: inclina el plano del efecto hacia la cámara (ver VfxInstance.CameraTilt).</summary>
            public float CameraTilt;

            internal Builder(VfxKey key, Transform parent, VfxAssets assets)
            {
                this.key = key;
                this.assets = assets;
                root = new GameObject(key.ToString());
                root.transform.SetParent(parent, false);
            }

            /// <summary>
            /// Una capa: un sistema de partículas que no se lanza solo, en espacio de mundo, escalado por la raíz, con el material
            /// compartido y la celda <paramref name="shape"/> del atlas. <paramref name="informs"/> = se conserva con movimiento
            /// reducido. Las capas se dibujan en el orden en que se crean.
            /// </summary>
            internal ParticleSystem Layer(string name, bool informs, VfxShape shape, float duration, int maxParticles)
            {
                var go = new GameObject(name);
                go.transform.SetParent(root.transform, false);
                var ps = go.AddComponent<ParticleSystem>();
                ps.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear);

                var main = ps.main;
                main.playOnAwake = false;
                main.loop = false;
                main.duration = Mathf.Max(0.05f, duration);
                main.simulationSpace = ParticleSystemSimulationSpace.World;
                main.scalingMode = ParticleSystemScalingMode.Hierarchy;
                main.maxParticles = maxParticles;
                main.startSpeed = 0f;
                main.gravityModifier = 0f;
                main.cullingMode = ParticleSystemCullingMode.AlwaysSimulate;
                main.stopAction = ParticleSystemStopAction.None;
                main.startColor = Color.white;

                var em = ps.emission;
                em.enabled = true;
                em.rateOverTime = 0f;
                var sh = ps.shape;
                sh.enabled = false;

                var tsa = ps.textureSheetAnimation;
                tsa.enabled = true;
                tsa.mode = ParticleSystemAnimationMode.Grid;
                tsa.numTilesX = VfxAtlas.Cells;
                tsa.numTilesY = VfxAtlas.Cells;
                tsa.animation = ParticleSystemAnimationType.WholeSheet;
                tsa.timeMode = ParticleSystemAnimationTimeMode.Lifetime;
                tsa.frameOverTime = new ParticleSystem.MinMaxCurve(0f);
                // Por código startFrame va normalizado (0 = primera celda, 1 = última), no en fotogramas como en el Inspector.
                tsa.startFrame = new ParticleSystem.MinMaxCurve(Frame(shape));
                tsa.cycleCount = 1;

                var r = go.GetComponent<ParticleSystemRenderer>();
                r.sharedMaterial = assets.Material;
                r.renderMode = ParticleSystemRenderMode.Billboard;
                r.alignment = ParticleSystemRenderSpace.View;
                r.SetActiveVertexStreams(Streams);
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
                r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
                r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
                r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                r.sortMode = ParticleSystemSortMode.None;
                r.minParticleSize = 0f;
                r.maxParticleSize = 4f;
                r.sortingOrder = 10 + systems.Count;

                systems.Add(ps);
                this.informs.Add(informs);
                return ps;
            }

            static float Frame(VfxShape shape) => ((int)shape + 0.5f) / (VfxAtlas.Cells * VfxAtlas.Cells);

            internal void Burst(ParticleSystem ps, int count, float time = 0f)
            {
                // Una ráfaga después de la duración del sistema no sale nunca: se alarga la duración si hace falta.
                var m = ps.main;
                if (m.duration < time + 0.05f) m.duration = time + 0.05f;
                var em = ps.emission;
                em.SetBursts(new[] { new ParticleSystem.Burst(time, (short)count) });
            }

            /// <summary>Elige al azar una celda entre dos consecutivas (p. ej. las dos volutas).</summary>
            internal void Cells(ParticleSystem ps, VfxShape first, VfxShape last)
            {
                var tsa = ps.textureSheetAnimation;
                tsa.startFrame = new ParticleSystem.MinMaxCurve((int)first / (float)(VfxAtlas.Cells * VfxAtlas.Cells), ((int)last + 0.98f) / (VfxAtlas.Cells * VfxAtlas.Cells));
            }

            /// <summary>Volteo horizontal al azar (variedad sin otra celda).</summary>
            internal void Flip(ParticleSystem ps, float chance)
            {
                var r = ps.GetComponent<ParticleSystemRenderer>();
                r.flip = new Vector3(chance, 0f, 0f);
            }

            internal void Sphere(ParticleSystem ps, float radius)
            {
                var sh = ps.shape;
                sh.enabled = true;
                sh.shapeType = ParticleSystemShapeType.Sphere;
                sh.radius = radius;
            }

            /// <summary>Cono; con rotation (0,0,0) apunta a forward, (-90,0,0) hacia arriba, (x,180,0) hacia atrás.</summary>
            internal void Cone(ParticleSystem ps, float angle, float radius, Vector3 rotation)
            {
                var sh = ps.shape;
                sh.enabled = true;
                sh.shapeType = ParticleSystemShapeType.Cone;
                sh.angle = angle;
                sh.radius = radius;
                sh.radiusThickness = 1f;
                sh.rotation = rotation;
            }

            /// <summary>Caja tumbada en el suelo (ancho, alto, largo en forward) que lanza hacia arriba con un cono de «spread» grados.</summary>
            internal void BoxUp(ParticleSystem ps, Vector3 size, float spread)
            {
                var sh = ps.shape;
                sh.enabled = true;
                sh.shapeType = ParticleSystemShapeType.Box;
                sh.scale = new Vector3(size.x, size.z, Mathf.Max(0.01f, size.y));
                sh.rotation = new Vector3(-90f, 0f, 0f);
                sh.randomDirectionAmount = Mathf.Clamp01(spread / 90f);
            }

            /// <summary>Emisor circular de cara a la cámara de juego (azimut 45°, elevación 35°): las rayas salen en el plano de la pantalla.</summary>
            internal void FaceCameraShape(ParticleSystem ps)
            {
                var sh = ps.shape;
                // El emisor vive en el espacio de la raíz (que gira con forward); la cámara no. Se deja de cara al eje forward-arriba,
                // que desde la isométrica se ve abierto.
                sh.rotation = new Vector3(-35f, 0f, 0f);
            }

            internal void Drag(ParticleSystem ps, float drag)
            {
                var lim = ps.limitVelocityOverLifetime;
                lim.enabled = true;
                lim.limit = 100f;
                lim.drag = drag;
                lim.multiplyDragByParticleSize = false;
                lim.multiplyDragByParticleVelocity = false;
            }

            internal void Spin(ParticleSystem ps, float radiansPerSecond)
            {
                var rot = ps.rotationOverLifetime;
                rot.enabled = true;
                rot.z = new ParticleSystem.MinMaxCurve(-radiansPerSecond, radiansPerSecond);
            }

            /// <summary>Raya estirada a lo largo de su velocidad.</summary>
            internal void Stretch(ParticleSystem ps, float lengthScale, float velocityScale)
            {
                var r = ps.GetComponent<ParticleSystemRenderer>();
                r.renderMode = ParticleSystemRenderMode.Stretch;
                r.lengthScale = lengthScale;
                r.velocityScale = velocityScale;
                r.cameraVelocityScale = 0f;
            }

            /// <summary>Tumbada en el suelo (cuadrado horizontal, sin seguir el giro de la raíz).</summary>
            internal void Ground(ParticleSystem ps)
            {
                var r = ps.GetComponent<ParticleSystemRenderer>();
                r.renderMode = ParticleSystemRenderMode.HorizontalBillboard;
                var sh = ps.shape;
                sh.enabled = true;
                sh.shapeType = ParticleSystemShapeType.Sphere;
                sh.radius = 0.001f;
                sh.position = new Vector3(0f, 0.03f, 0f);
            }

            /// <summary>
            /// Calco en el suelo que gira con forward: el cuadrado del atlas tumbado (arriba de la celda = forward), con tamaño
            /// (ancho, largo) en metros y su centro en <paramref name="centre"/> (espacio de la raíz).
            /// </summary>
            internal void Decal(ParticleSystem ps, Vector3 size, Vector3 centre)
            {
                var r = ps.GetComponent<ParticleSystemRenderer>();
                r.renderMode = ParticleSystemRenderMode.Billboard;
                r.alignment = ParticleSystemRenderSpace.Local;
                var m = ps.main;
                m.startSize3D = true;
                m.startSizeX = size.x;
                m.startSizeY = size.y;
                m.startSizeZ = 1f;
                m.startRotation3D = true;
                // -90: el giro de las partículas va al revés que el de un Transform; así arriba de la celda = forward.
                m.startRotationX = -90f * Mathf.Deg2Rad;
                m.startRotationY = 0f;
                m.startRotationZ = 0f;
                var sh = ps.shape;
                sh.enabled = true;
                sh.shapeType = ParticleSystemShapeType.Sphere;
                sh.radius = 0.0001f;
                sh.position = centre;
            }

            /// <summary>
            /// Arco del zarpazo: la malla curva (de VfxMeshes) tumbada delante de la raíz, alineada con ella; <paramref name="yaw"/>
            /// la gira hacia atrás en el sentido del golpe y <paramref name="roll"/> inclina su plano.
            /// </summary>
            internal void Arc(ParticleSystem ps, bool leftward, float yaw, float roll)
            {
                var r = ps.GetComponent<ParticleSystemRenderer>();
                r.renderMode = ParticleSystemRenderMode.Mesh;
                r.mesh = leftward ? assets.ArcLeft : assets.ArcRight;
                r.alignment = ParticleSystemRenderSpace.Local;
                var m = ps.main;
                m.startRotation3D = true;
                m.startRotationX = 0f;
                m.startRotationY = yaw * Mathf.Deg2Rad;
                m.startRotationZ = roll * Mathf.Deg2Rad;
            }

            /// <summary>Giro alrededor de la vertical a lo largo de la vida (rad/s), para los arcos.</summary>
            internal void SpinY(ParticleSystem ps, AnimationCurve radiansPerSecond)
            {
                var rot = ps.rotationOverLifetime;
                rot.enabled = true;
                rot.separateAxes = true;
                rot.x = new ParticleSystem.MinMaxCurve(0f);
                rot.y = new ParticleSystem.MinMaxCurve(1f, radiansPerSecond);
                rot.z = new ParticleSystem.MinMaxCurve(0f);
            }

            internal void SizeOverLife(ParticleSystem ps, AnimationCurve curve)
            {
                var sol = ps.sizeOverLifetime;
                sol.enabled = true;
                sol.size = new ParticleSystem.MinMaxCurve(1f, curve);
            }

            /// <summary>Opaco hasta <paramref name="holdUntil"/> (parte de la vida) y transparente al final.</summary>
            internal void Fade(ParticleSystem ps, float holdUntil) => Alpha(ps, 0f, 1f, holdUntil, 1f, 1f, 0f);

            /// <summary>Opacidad a lo largo de la vida por pares (tiempo, alfa); el color lo pone startColor.</summary>
            internal void Alpha(ParticleSystem ps, params float[] timeAlpha)
            {
                var keys = new GradientAlphaKey[Mathf.Min(8, timeAlpha.Length / 2)];
                for (int i = 0; i < keys.Length; i++) keys[i] = new GradientAlphaKey(timeAlpha[i * 2 + 1], timeAlpha[i * 2]);
                var g = new Gradient();
                g.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) }, keys);
                var col = ps.colorOverLifetime;
                col.enabled = true;
                col.color = new ParticleSystem.MinMaxGradient(g);
            }

            /// <summary>
            /// Aspecto por partícula (Custom1, ver VfxDibujo.shader): erosión a lo largo de la vida, suavidad del contorno, cuerpo
            /// (dos tonos y borde), suma (aditivo) y metros que se acerca a la cámara en profundidad (para no quedar dentro de lo
            /// que golpea ni cortarse con el suelo).
            /// </summary>
            internal void Look(ParticleSystem ps, AnimationCurve erosion, float soft, float solid, float additive, float bias = 0f)
            {
                var cd = ps.customData;
                cd.enabled = true;
                cd.SetMode(ParticleSystemCustomData.Custom1, ParticleSystemCustomDataMode.Vector);
                cd.SetVectorComponentCount(ParticleSystemCustomData.Custom1, 4);
                cd.SetVector(ParticleSystemCustomData.Custom1, 0, new ParticleSystem.MinMaxCurve(1f, erosion));
                cd.SetVector(ParticleSystemCustomData.Custom1, 1, new ParticleSystem.MinMaxCurve(soft));
                cd.SetVector(ParticleSystemCustomData.Custom1, 2, new ParticleSystem.MinMaxCurve(solid));
                cd.SetVector(ParticleSystemCustomData.Custom1, 3, new ParticleSystem.MinMaxCurve(additive));
                // Custom2.x: metros hacia la cámara, solo en profundidad (ver VfxDibujo.shader).
                cd.SetMode(ParticleSystemCustomData.Custom2, ParticleSystemCustomDataMode.Vector);
                cd.SetVectorComponentCount(ParticleSystemCustomData.Custom2, 1);
                cd.SetVector(ParticleSystemCustomData.Custom2, 0, new ParticleSystem.MinMaxCurve(bias));
            }

            internal VfxInstance Finish()
            {
                float length = 0f;
                foreach (ParticleSystem ps in systems)
                {
                    var main = ps.main;
                    float speed = Mathf.Max(0.05f, main.simulationSpeed);
                    length = Mathf.Max(length, (main.duration + main.startLifetime.constantMax + main.startDelay.constantMax) / speed);
                }
                return new VfxInstance(key, root, systems.ToArray(), informs.ToArray(), length, Peak, Loops, Flat, CameraTilt);
            }
        }
    }
}
