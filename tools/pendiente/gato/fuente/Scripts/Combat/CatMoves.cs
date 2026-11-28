using ElBosque.Vfx;

namespace ElBosque.Combat
{
    /// <summary>
    /// Tabla única de los movimientos del gato (H01, H04, H05, H07; §10.3 y §10.7): la cadena de tres golpes, la esquiva,
    /// recibir daño, la derrota, el apuntado suave, la locomoción y los clips que pide cada movimiento. CatCombat, CatMotor,
    /// CatAnimation y el constructor del Animator (CharacterImport) leen de aquí; nada de esto está en las escenas.
    ///
    /// Tiempos en segundos desde que empieza el movimiento, alineados a los dibujos de 30 por segundo de los clips (f3 =
    /// 0,100 s). Cambios respecto a los parámetros de partida de §10.3, que el guion da para ajustar:
    /// - Golpe: 0,40 s en vez de 0,38 (12 dibujos justos); ventana activa 0,10–0,167 (f3–f5) en vez de 0,10–0,18.
    /// - Esquiva: 0,367 s (11 dibujos) en vez de 0,35; invulnerable 0,00–0,233 en vez de 0,10–0,22: protege desde la
    ///   pulsación (el arranque es inmediato) y termina igual que la ventana del guion; la frenada final y la recuperación
    ///   (0,35 s) son vulnerables.
    /// - Cadena: tres golpes (golpe, revés, remate); cada uno con su avance hacia el objetivo. Tras el remate la cadena
    ///   vuelve a empezar: no hay bucle sin pausa, porque el remate tiene la recuperación más larga.
    /// - Locomoción: arranque, paso a la carrera y frenada con aceleraciones distintas (antes 20 y 28 m/s² para todo).
    /// - Remate: quita 2 (2026-11-26). Con la Corteza a 5 (Corteza.Hits) la cadena entera quita 4 y hace falta un segundo ciclo.
    /// </summary>
    public static class CatMoves
    {
        /// <summary>Dibujos por segundo de los clips del gato (Art/scripts/gato_animaciones.py).</summary>
        public const float ClipFps = 30f;

        public enum Hand { Right, Left, Both }

        /// <summary>Un golpe de la cadena.</summary>
        public sealed class Attack
        {
            /// <summary>Nombre corto (registro, pruebas): golpe, revés, remate.</summary>
            public string Name;
            /// <summary>Estado del Animator (ver <see cref="Clips"/>).</summary>
            public string State;
            public float Duration;
            public float ActiveStart;
            public float ActiveEnd;
            /// <summary>Desde aquí una pulsación queda guardada para el golpe siguiente (antes se ignora).</summary>
            public float ChainOpen;
            /// <summary>El golpe siguiente no empieza antes. Sin golpe siguiente, igual a la duración.</summary>
            public float CancelAt;
            /// <summary>Desde aquí mover el stick corta el final de la recuperación (no la esquiva: §10.7).</summary>
            public float MoveCancelAt;
            /// <summary>Metros de avance hacia el objetivo (o al frente si no hay), entre LungeStart y LungeEnd.</summary>
            public float Lunge;
            public float LungeStart;
            public float LungeEnd;
            /// <summary>Caja del golpe: alcance por delante y media anchura.</summary>
            public float Reach;
            public float HalfWidth;
            public int Damage;
            /// <summary>Metros que retrocede lo golpeado.</summary>
            public float Knockback;
            /// <summary>Parada de golpe, en segundos reales, solo si conecta.</summary>
            public float HitStop;
            /// <summary>Trauma de cámara (0–1) si conecta; la sacudida es su cuadrado.</summary>
            public float Trauma;
            public Hand Hand;
            public VfxKey Trail;
            public VfxKey Impact;
            public float ImpactScale;
            /// <summary>Al aire o no, el remate aplasta el suelo: polvo de aterrizaje al empezar la ventana activa.</summary>
            public bool GroundSlam;
        }

        /// <summary>Golpe, revés y remate. El índice es el paso de la cadena.</summary>
        public static readonly Attack[] Chain =
        {
            new Attack
            {
                Name = "golpe", State = "Golpe", Duration = F(12), ActiveStart = F(3), ActiveEnd = F(5), ChainOpen = F(3), CancelAt = F(7),
                MoveCancelAt = F(9), Lunge = 0.25f, LungeStart = 0f, LungeEnd = F(3), Reach = 0.80f, HalfWidth = 0.40f, Damage = 1,
                Knockback = 0.10f, HitStop = 0.05f, Trauma = 0.25f, Hand = Hand.Right, Trail = VfxKey.EstelaGolpe1, Impact = VfxKey.GolpeLigero,
                ImpactScale = 1f,
            },
            new Attack
            {
                Name = "revés", State = "Reves", Duration = F(12), ActiveStart = F(3), ActiveEnd = F(5), ChainOpen = F(3), CancelAt = F(7),
                MoveCancelAt = F(9), Lunge = 0.22f, LungeStart = 0f, LungeEnd = F(3), Reach = 0.85f, HalfWidth = 0.45f, Damage = 1,
                Knockback = 0.14f, HitStop = 0.06f, Trauma = 0.30f, Hand = Hand.Left, Trail = VfxKey.EstelaGolpe2, Impact = VfxKey.GolpeLigero,
                ImpactScale = 1.15f,
            },
            new Attack
            {
                Name = "remate", State = "Remate", Duration = F(20), ActiveStart = F(6), ActiveEnd = F(8), ChainOpen = F(20), CancelAt = F(20),
                MoveCancelAt = F(16), Lunge = 0.45f, LungeStart = F(1), LungeEnd = F(6), Reach = 0.95f, HalfWidth = 0.50f, Damage = 2,
                Knockback = 0.45f, HitStop = 0.10f, Trauma = 0.55f, Hand = Hand.Both, Trail = VfxKey.EstelaRemate, Impact = VfxKey.GolpeRemate,
                ImpactScale = 1f, GroundSlam = true,
            },
        };

        /// <summary>Segundos tras acabar un golpe en los que pulsar todavía sigue la cadena (la memoria de 0,12 s de §10.7).</summary>
        public const float ChainGrace = 0.12f;

        /// <summary>Apuntado suave: al empezar cada golpe se orienta al objetivo más cercano dentro de este cono.</summary>
        public static class Assist
        {
            /// <summary>Metros hasta la superficie del objetivo.</summary>
            public const float Range = 1.9f;
            /// <summary>Grados a cada lado de la dirección pedida (o del frente, sin stick).</summary>
            public const float HalfAngle = 70f;
            /// <summary>Grados por segundo al girarse hacia el objetivo durante la preparación.</summary>
            public const float TurnRate = 1800f;
            /// <summary>El avance se detiene con el centro del gato a esta distancia de la superficie del objetivo.</summary>
            public const float ContactGap = 0.42f;
        }

        /// <summary>Esquiva (H05).</summary>
        public static class Dodge
        {
            public const float Distance = 1.2f;
            public static readonly float Duration = F(11);
            public const float InvulnerableStart = 0f;
            public static readonly float InvulnerableEnd = F(7);
            /// <summary>Después del desplazamiento: se puede caminar y golpear, no esquivar otra vez.</summary>
            public const float Recovery = 0.35f;
            /// <summary>Memoria de la pulsación (§10.7).</summary>
            public const float Buffer = 0.12f;
            /// <summary>Exponente de la salida: 1 − (1 − t)^n. Mayor = arranque más brusco y frenada más larga.</summary>
            public const float EaseOut = 2.2f;
            /// <summary>Fracción del desplazamiento en la que levanta el polvo de la frenada.</summary>
            public const float BrakeDustAt = 0.75f;
            public const string ForwardState = "Esquiva";
            public const string BackwardState = "EsquivaAtras";
        }

        /// <summary>El gato recibe un golpe (§10.7: señal visual, sonido y protección breve; la protección es la de Health).</summary>
        public static class Hurt
        {
            public const float Knockback = 0.35f;
            public const float KnockbackSeconds = 0.15f;
            /// <summary>Sin poder actuar (sí se guarda la pulsación de esquiva de los últimos 0,12 s).</summary>
            public const float HitStun = 0.30f;
            public const float HitStop = 0.08f;
            public const string State = "Impacto";
        }

        /// <summary>Derrota y reintento (§12.4): cae, se funde a negro, vuelve al punto de control con todo restaurado.</summary>
        public static class Defeat
        {
            public const float HitStop = 0.14f;
            /// <summary>Segundos (de juego) desde el golpe final hasta que empieza el fundido.</summary>
            public const float FadeOutAt = 0.9f;
            public const float FadeOutSeconds = 0.45f;
            /// <summary>En negro: aquí se recoloca y se restaura todo.</summary>
            public const float HoldBlack = 0.25f;
            public const float FadeInSeconds = 0.45f;
            public const string State = "Derrota";
        }

        /// <summary>Pulso de resonancia (H07): radio y enfriamiento siguen en ResonancePulse (§10.3: 2,5 m y 4 s).</summary>
        public static class Pulse
        {
            /// <summary>Memoria de la pulsación si llega en medio de un golpe o de una esquiva.</summary>
            public const float Buffer = 0.12f;
        }

        /// <summary>Locomoción (H01). Marcha y carrera (2,2 y 3,8 m/s) siguen en CatMotor, serializadas.</summary>
        public static class Locomotion
        {
            /// <summary>m/s² al arrancar hasta la marcha: 2,2 m/s en 0,14 s.</summary>
            public const float StartAcceleration = 16f;
            /// <summary>m/s² de la marcha a la carrera: 0,29 s, lo bastante para que la mezcla de los dos ciclos se vea.</summary>
            public const float RunAcceleration = 5.5f;
            /// <summary>m/s² al parar desde la marcha: 0,10 s, precisión en interiores.</summary>
            public const float StopDeceleration = 22f;
            /// <summary>m/s² al frenar desde la carrera: 0,22 s y unos 0,42 m de frenada.</summary>
            public const float RunBrake = 17f;
            /// <summary>Grados por segundo del cuerpo al girar, parado o al paso.</summary>
            public const float WalkTurnRate = 900f;
            /// <summary>A la carrera el giro es un arco, no un trompo.</summary>
            public const float RunTurnRate = 480f;
            /// <summary>Radianes por segundo que gira la dirección del desplazamiento al paso y a la carrera.</summary>
            public const float WalkHeadingRate = 20f;
            public const float RunHeadingRate = 8f;
            /// <summary>A la carrera, un giro cerrado frena: velocidad que queda con 135° o más entre cuerpo y stick.</summary>
            public const float SharpTurnSpeed = 0.55f;
            /// <summary>Media vuelta corriendo: pivota en el sitio (clip «Giro»).</summary>
            public const float PivotMinSpeed = 3.0f;
            public const float PivotAngle = 135f;
            public static readonly float PivotSeconds = F(7);
            public const float PivotBrake = 30f;
            /// <summary>Sale del pivote ya andando en la dirección nueva.</summary>
            public const float PivotExitSpeed = 1.6f;
            public const string PivotState = "Giro";
            /// <summary>La media vuelta hacia la derecha: el clip «Giro» (animado hacia la izquierda) en espejo.</summary>
            public const string PivotRightState = "GiroDerecha";
            /// <summary>Soltar el stick por encima de esta velocidad es una frenada (clip «Frenada», polvo).</summary>
            public const float BrakeEventSpeed = 3.0f;
            public const string BrakeState = "Frenada";
            public static readonly float BrakeSeconds = F(9);
            /// <summary>Arrancar a correr desde parado (clip «ArranqueCarrera»).</summary>
            public const string RunStartState = "ArranqueCarrera";
            public static readonly float RunStartSeconds = F(6);
            /// <summary>Girando en el sitio, el Animator recibe esta velocidad para que los pies den pasitos (sin clip «Giro»).</summary>
            public const float TurnStepSpeed = 1.1f;
            /// <summary>Inclinación del cuerpo (grados por m/s² de aceleración, y topes).</summary>
            public const float PitchPerAccel = 0.45f;
            public const float MaxPitchForward = 6f;
            public const float MaxPitchBack = 9f;
            public const float RollPerAccel = 0.38f;
            public const float MaxRoll = 10f;
            /// <summary>Segundos de suavizado de la inclinación.</summary>
            public const float LeanSmoothing = 0.07f;
        }

        // ---------- Contrato de clips ----------

        /// <summary>
        /// Lo que pide un estado del Animator: el clip definitivo (que se anima en Blender con estos tiempos) y el sustituto
        /// de los clips actuales que se usa mientras no llega. CharacterImport.BuildCatController monta cada estado con el
        /// clip definitivo si el FBX lo trae y, si no, con el sustituto a su velocidad y, si se indica, en espejo.
        /// </summary>
        public sealed class ClipSpec
        {
            public string State;
            public string Clip;
            public int Frames;
            /// <summary>Dibujo del contacto (golpes), del primer apoyo (ciclos) o −1.</summary>
            public int ContactFrame;
            public bool Loop;
            public string Substitute;
            public float SubstituteSpeed = 1f;
            public bool SubstituteMirror;
            /// <summary>Lo que el agente de Blender necesita saber (raíz en el sitio, poses, apoyos).</summary>
            public string Notes;
        }

        public static readonly ClipSpec[] Clips =
        {
            new ClipSpec { State = "Golpe", Clip = "Ataque", Frames = 12, ContactFrame = 3, Substitute = "Ataque", SubstituteSpeed = 0.1333f / F(3),
                Notes = "zarpazo de la derecha, de fuera adentro; f0–f2 preparación (brazo atrás, peso atrás), f3–f5 golpe (activo), f5–f12 vuelta; acaba con el brazo cruzado delante (de ahí sale el revés). En el sitio: el avance de 0,25 m lo pone el código entre f0 y f3." },
            new ClipSpec { State = "Reves", Clip = "Ataque2", Frames = 12, ContactFrame = 3, Substitute = "Ataque", SubstituteSpeed = 0.1333f / F(3), SubstituteMirror = true,
                Notes = "revés de la izquierda, desde la pose final del golpe; f3–f5 activo; giro de cadera contrario al golpe; en el sitio (avance 0,22 m entre f0 y f3)." },
            new ClipSpec { State = "Remate", Clip = "Ataque3", Frames = 20, ContactFrame = 6, Substitute = "Ataque", SubstituteSpeed = 0.1333f / F(6),
                Notes = "las dos zarpas desde arriba con el peso del cuerpo; f0–f5 sube (anticipación clara), f6–f8 golpe contra el suelo por delante (activo), f8–f16 agachado (recuperación que se lee), f16–f20 se incorpora. En el sitio (avance 0,45 m entre f1 y f6)." },
            new ClipSpec { State = "Esquiva", Clip = "Esquiva", Frames = 11, ContactFrame = -1, Substitute = "Esquiva", SubstituteSpeed = (11f / ClipFps) / F(11),
                Notes = "voltereta o impulso hacia delante, en la dirección del desplazamiento; f0 ya en movimiento (arranque inmediato), f0–f7 invulnerable, f8–f11 frena y se pone de pie. En el sitio: los 1,2 m los pone el código (salida brusca y frenada: 1 − (1 − t)^2,2)." },
            new ClipSpec { State = "EsquivaAtras", Clip = "EsquivaAtras", Frames = 11, ContactFrame = -1, Substitute = "Impacto", SubstituteSpeed = (9f / ClipFps) / F(11),
                Notes = "sin stick: salto atrás mirando al enemigo, mismos tiempos que Esquiva; en el sitio (1,2 m hacia atrás los pone el código)." },
            new ClipSpec { State = "Impacto", Clip = "Impacto", Frames = 9, ContactFrame = 1, Substitute = "Impacto",
                Notes = "recibe un golpe de frente: f1 la pose más fuerte (que se vea en la parada de golpe de 0,08 s), f9 de vuelta al reposo. En el sitio (el retroceso de 0,35 m lo pone el código en 0,15 s)." },
            new ClipSpec { State = "Derrota", Clip = "Derrota", Frames = 24, ContactFrame = -1, Substitute = "Dormir",
                Notes = "cae de rodillas y se desploma de lado; sin bucle: el último dibujo se sostiene hasta el fundido (1,35 s). En el sitio." },
            new ClipSpec { State = "Giro", Clip = "Giro", Frames = 7, ContactFrame = -1, Substitute = "Caminar", SubstituteSpeed = 2f,
                Notes = "media vuelta corriendo: planta el pie de fuera, cabeza y hombros por delante; la raíz la gira el código 180° de forma lineal entre f0 y f7. En el sitio." },
            new ClipSpec { State = "Frenada", Clip = "Frenada", Frames = 9, ContactFrame = -1, Substitute = "Reposo",
                Notes = "frenada desde la carrera: f0–f5 derrapa echado atrás con los pies por delante, f5–f9 se endereza al reposo. En el sitio (frena el código: 3,8 → 0 m/s en 0,22 s)." },
            new ClipSpec { State = "ArranqueCarrera", Clip = "ArranqueCarrera", Frames = 6, ContactFrame = -1, Substitute = "Correr", SubstituteSpeed = 1.3f,
                Notes = "de parado a la carrera: impulso con el cuerpo muy inclinado; acaba en la pose del f0 de Correr para mezclar sin salto. En el sitio." },
            new ClipSpec { State = "Caminar", Clip = "Caminar", Frames = 8, ContactFrame = 0, Loop = true, Substitute = "Caminar",
                Notes = "ciclo de marcha que no resbala a 2,2 m/s: apoya el pie izquierdo en f0 y el derecho en f4; el pie de apoyo retrocede 0,293 m por paso respecto a la raíz (2 × recorrido del pie / duración = 2,2; lo mide CharacterImport.NaturalSpeed). Con las piernas del chibi, pasos cortos y rápidos. En el sitio. El de gato_chibi.py no resbala a 0,75 m/s." },
            new ClipSpec { State = "Correr", Clip = "Correr", Frames = 8, ContactFrame = 0, Loop = true, Substitute = "Correr",
                Notes = "ciclo de carrera que no resbala a 3,8 m/s, con vuelo: apoya el izquierdo en f0 y el derecho en f4; 0,507 m por paso. En el sitio." },
        };

        public static ClipSpec ClipFor(string state)
        {
            foreach (ClipSpec spec in Clips)
                if (spec.State == state) return spec;
            return null;
        }

        /// <summary>Segundos de <paramref name="frames"/> dibujos a 30 por segundo.</summary>
        public static float F(float frames) => frames / ClipFps;
    }
}
