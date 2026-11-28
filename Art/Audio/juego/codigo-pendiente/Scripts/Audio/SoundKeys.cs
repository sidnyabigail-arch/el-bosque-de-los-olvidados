namespace ElBosque.Audio
{
    /// <summary>
    /// Claves de los sonidos del juego. Cada clave es el nombre de un archivo de <c>Assets/_Project/Audio/Juego/</c>
    /// sin extensión ni sufijo de variante: <c>paso_madera_01.wav</c> … <c>_05</c> son variantes de «paso_madera».
    /// La biblioteca de origen y de dónde sale cada sonido están en <c>Art/Audio/juego/LEEME.md</c>.
    /// Una clave sin archivo no es un error: se avisa una vez y no suena (<see cref="AudioService"/>).
    /// </summary>
    public static class SoundKeys
    {
        // ---------- Campanilla y red (§14.4) ----------
        /// <summary>Motivo de la campanilla: cada pulso de resonancia. Siempre igual (sin variación de tono).</summary>
        public const string BellRing = "campanilla_toque";
        /// <summary>Respuesta de la red: solo cuando el pulso encuentra una conexión válida (y en la caja de testigos y el arraigo).</summary>
        public const string BellAnswer = "campanilla_respuesta";
        /// <summary>Algo vibra pero no contesta (el ancla del molino con los símbolos sin ordenar).</summary>
        public const string BellNoAnswer = "campanilla_sin_respuesta";
        /// <summary>Segundos entre el toque y la respuesta: la red contesta cuando el motivo ha terminado.</summary>
        public const float AnswerDelay = 0.38f;

        // ---------- Gato ----------
        public const string StepEarth = "paso_tierra";
        public const string StepWood = "paso_madera";
        public const string StepStone = "paso_piedra";
        /// <summary>Impulso al empezar un paso contextual (subir a un borde). Al llegar suenan dos pasos.</summary>
        public const string CatHop = "gato_impulso";
        public const string CatDodge = "gato_esquiva";
        public const string CatSwing = "gato_zarpazo";
        public const string CatHurt = "gato_dano";

        // ---------- Combate ----------
        /// <summary>El zarpazo alcanza algo que no es una Corteza (la raíz de práctica).</summary>
        public const string HitLands = "golpe_acierta";
        public const string CortezaEmerge = "corteza_emerge";
        public const string CortezaWindup = "corteza_aviso";
        public const string CortezaStrike = "corteza_golpe";
        public const string CortezaHurt = "corteza_recibe";
        public const string CortezaStunned = "corteza_aturdida";
        public const string CortezaFall = "corteza_cae";
        public const string ObjectBreak = "objeto_rompe";

        // ---------- Interacción ----------
        public const string DoorOpen = "puerta_abrir";
        public const string DoorClose = "puerta_cerrar";
        public const string Lever = "palanca";
        public const string GateSlide = "verja_baja";
        public const string Pickup = "recoger";
        /// <summary>Reparación de martillo (verbo «Reparar»).</summary>
        public const string Repair = "reparar";
        /// <summary>Colgar, colocar o devolver algo (las demás reparaciones contextuales).</summary>
        public const string Place = "colocar";
        public const string DialClick = "dial_clic";
        public const string LockOpen = "cerradura_abre";
        /// <summary>Bucle mientras la caja avanza por su carril (<see cref="GameAudio.Sustain"/>).</summary>
        public const string PushLoop = "empujar";
        public const string PushStop = "empujar_tope";
        /// <summary>Alguien llama a una puerta (la noche; el golpe al cerrar el diario del molino).</summary>
        public const string Knock = "golpes_puerta";
        /// <summary>La casa que se pliega en la noche (C02.04): crujido grave, sin golpe final.</summary>
        public const string HouseFolds = "casa_se_pliega";

        // ---------- Evidencia y cuaderno ----------
        public const string EvidenceNoted = "evidencia_anotada";
        public const string NotebookOpen = "cuaderno_abrir";
        public const string NotebookClose = "cuaderno_cerrar";
        public const string NotebookPage = "cuaderno_hoja";

        // ---------- Interfaz ----------
        public const string UiAdvance = "ui_avanzar";
        public const string UiMove = "ui_mover";
        public const string UiConfirm = "ui_confirmar";
        public const string UiCancel = "ui_cancelar";
        /// <summary>Se pulsa interactuar sobre algo que aún no se puede usar (el indicador ya dice por qué).</summary>
        public const string UiBlocked = "ui_bloqueado";

        // ---------- Mundo ----------
        public const string BirdsFlee = "aves_aleteo";

        // ---------- Ambientes en bucle ----------
        public const string AmbForestDay = "amb_bosque_dia";
        public const string AmbForestNight = "amb_bosque_noche";
        public const string AmbVillage = "amb_aldea";
        public const string AmbRiver = "amb_rio";
        public const string AmbMillWheel = "amb_molino";
        public const string AmbWind = "amb_viento";
    }
}
