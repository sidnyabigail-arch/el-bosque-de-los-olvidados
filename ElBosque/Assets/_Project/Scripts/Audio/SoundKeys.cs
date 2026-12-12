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
        public const string StepWet = "paso_mojado";
        public const string StepSnow = "paso_nieve";
        /// <summary>Impulso al empezar un paso contextual (subir a un borde). Al llegar suenan dos pasos.</summary>
        public const string CatHop = "gato_impulso";
        public const string CatDodge = "gato_esquiva";
        public const string CatSwing = "gato_zarpazo";
        public const string CatHurt = "gato_dano";
        // Claves preparadas para la cadena de golpes (combate, 2026-11-26). Aún sin archivo: hasta que lo tengan, CatCombat pone
        // la de reserva que se indica (no avisa de que faltan).
        /// <summary>El remate: zarpazo doble con todo el peso. Reserva: gato_zarpazo.</summary>
        public const string CatSwingHeavy = "gato_zarpazo_remate";
        /// <summary>El remate conecta: golpe seco y grave, además del sonido propio de lo golpeado. Reserva: objeto_rompe, bajo.</summary>
        public const string HitHeavy = "golpe_remate";

        // ---------- Combate ----------
        /// <summary>El zarpazo alcanza algo que no es una Corteza (la raíz de práctica).</summary>
        public const string HitLands = "golpe_acierta";
        public const string CortezaEmerge = "corteza_emerge";
        public const string CortezaWindup = "corteza_aviso";
        public const string CortezaStrike = "corteza_golpe";
        public const string CortezaHurt = "corteza_recibe";
        public const string CortezaStunned = "corteza_aturdida";
        public const string CortezaFall = "corteza_cae";
        // Claves preparadas para el ataque de raíces, el barrido y la derrota de la Corteza (v4). Aún sin archivo: hasta que
        // lo tengan, CortezaSounds pone la de reserva que se indica (no avisa de que faltan).
        /// <summary>Brotan las raíces del ataque. Reserva: corteza_golpe.</summary>
        public const string CortezaRoots = "corteza_raices";
        /// <summary>El brazo de raíz barre por delante (Cortezas de la noche). Reserva: corteza_golpe.</summary>
        public const string CortezaSweep = "corteza_barrido";
        /// <summary>El sello de una Corteza vencida parpadea y se apaga. Reserva: corteza_aturdida, bajo.</summary>
        public const string CortezaSealOff = "corteza_sello_apaga";
        /// <summary>Los restos de una Corteza vencida se hunden en la tierra. Reserva: corteza_emerge, bajo.</summary>
        public const string CortezaSink = "corteza_se_hunde";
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
        public const string DialWater = "dial_gota";
        public const string DialWheel = "dial_rueda";
        public const string DialHouse = "dial_casa";
        public const string LockOpen = "cerradura_abre";
        /// <summary>Bucle mientras la caja avanza por su carril (<see cref="GameAudio.Sustain"/>).</summary>
        public const string PushLoop = "empujar";
        public const string PushStop = "empujar_tope";
        /// <summary>Alguien llama a una puerta (la noche; el golpe al cerrar el diario del molino).</summary>
        public const string Knock = "golpes_puerta";
        /// <summary>Llamada de Pip en el porche, con el timbre oído al despertar.</summary>
        public const string PipKnock = "llamada_pip";
        /// <summary>El golpe en la viga alta del molino al cerrar el diario (C03.03): grave, hueco y de un solo disparo; no es el de Pip.</summary>
        public const string MillBeamKnock = "golpe_viga_molino";
        /// <summary>El agua que arranca en la toma y baja por el canal hasta las palas (C03.04), unos 8 s.</summary>
        public const string MillRaceFall = "caida_canal_molino";
        /// <summary>El cilindro de la Guardiana (invernadero del Jardín) da su única vuelta: trinquete, zumbido de latón y tres púas, ≈1,15 s.</summary>
        public const string GlassCylinder = "cilindro_guardiana";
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
        /// <summary>Aleteo de una bandada que sale volando (<c>FleeOnApproach</c>): una vez por bandada, alcance corto.</summary>
        public const string BirdsFlee = "aves_aleteo";
        /// <summary>Reclamo de alarma («tsip») al echar a volar, con el aleteo; solo de día (de noche no se oye ningún pájaro).</summary>
        public const string BirdAlarm = "ave_alarma";
        /// <summary>Frases sueltas de pájaros (<see cref="AmbientScatter"/>): solo con el fondo de día, nunca de noche.</summary>
        public const string BirdPhrase = "ave_frase";
        /// <summary>Cacareo de una gallina: se llama desde cada gallina con <see cref="GameAudio.PlayAt(string, UnityEngine.Vector3, float)"/>. Alcance corto.</summary>
        public const string HenCluck = "gallina_cacareo";

        // ---------- Ambientes en bucle ----------
        public const string AmbForestDay = "amb_bosque_dia";
        public const string AmbForestNight = "amb_bosque_noche";
        /// <summary>Grillos: capa de noche que va y viene (<see cref="CricketLayer"/>), no un fondo.</summary>
        public const string AmbCrickets = "amb_grillos";
        public const string AmbVillage = "amb_aldea";
        public const string AmbRiver = "amb_rio";
        public const string AmbMillWheel = "amb_molino";
        public const string AmbWind = "amb_viento";
    }
}
