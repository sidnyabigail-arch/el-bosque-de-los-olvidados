using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Resonance;
using UnityEngine;

namespace ElBosque.Mission
{
    /// <summary>Próxima acción conocida y lugares que la admiten. Las dos fichas son alternativas reales.</summary>
    internal readonly struct ValdaraGuide
    {
        public readonly string Text;
        public readonly string Target;
        public readonly string Alternative;
        /// <summary>
        /// Paso exacto. El objetivo (Text) dice la pregunta o el deseo; el mundo da la dirección; este paso solo aparece en
        /// el HUD tras un rato sin avanzar (ObjectiveNotice) y el cuaderno lo guarda. Vacío en el tutorial del sendero.
        /// </summary>
        public readonly string Step;

        internal const string ClaroDelMojon = "valdara.encuentro_corteza";
        internal const string StoneBridge = "Puente de piedra (D)";
        internal const string LibraryBridge = "Puente de la biblioteca (B)";
        internal const string LibraryBridgeToPlaza = "Cabecera del puente del libro hacia la plaza";
        internal const float LibraryDeckHalfLength = 3.6f;
        internal const string MillFootbridge = "Pasarela (variantes)";
        internal const string MillNorthLamp = "Farol del camino norte del molino";
        internal const string LibraryStairs = "Pie de la escalera del árbol";

        ValdaraGuide(string text, string target = null, string alternative = null, string step = null)
        {
            Text = text;
            Target = target;
            Alternative = alternative;
            Step = step;
        }

        static ValdaraGuide Ask(string question, string step, string target = null, string alternative = null) =>
            new ValdaraGuide(question, target, alternative, step);

        /// <summary>Lo que guarda el cuaderno: la pregunta y, debajo, el paso exacto.</summary>
        public string ForNotebook => string.IsNullOrEmpty(Step) ? Text : Text + "\n" + Step;

        public static ValdaraGuide Flooded(FloodedVillage lake) =>
            new ValdaraGuide(lake.Goal(), lake.GuideTarget());

        public static ValdaraGuide Protection()
        {
            if (AnchorNetwork.HasChoice)
                return new ValdaraGuide("Descansa en la cabaña de Brumo.", "valdara.cama");
            if (!GameState.Reached("valdara.fragmento_corteza"))
                return Ask("¿Qué podría encajar en el soporte de Mora?", "Recoge el fragmento que quedó junto al mojón.", "valdara.fragmento_corteza");
            return Ask("Esta noche solo podrás proteger un lugar. ¿Cuál?", "Lleva el fragmento al soporte de bronce junto al pozo.", SoporteDeLaPlaza.Id);
        }

        public static ValdaraGuide RegionalObjective() => new ValdaraGuide(Notebook.Objective);

        public static ValdaraGuide Swamp(SwampInvestigation swamp) =>
            swamp && SwampInvestigation.Has(SwampInvestigation.Started)
                ? new ValdaraGuide(swamp.LocalQuestion, swamp.LocalTarget) : default;

        public static ValdaraGuide Garden() => GameState.HasFlag(GardenPassage.Started)
            ? new ValdaraGuide(GardenFountainLoop.GuideText, GardenFawnInvestigation.Available ? GardenFawnInvestigation.GuideTarget :
                GameState.HasFlag(GardenFountainLoop.Confirmed) ? GardenRootSupport.GuideTarget : GardenFountainLoop.StationId)
            : default;

        // Eje del cauce del sector del molino en SandboxBuilder.Terreno.River, de oeste a este (x,z).
        // El río gira hacia el norte junto a D: en su entrada, la plaza y el molino comparten la misma z.
        static readonly Vector2[] RioDelMolino =
        {
            new Vector2(-27f,34.6f), new Vector2(-23f,38.6f), new Vector2(-18f,40.8f),
            new Vector2(-13f,41.15f), new Vector2(-8f,41.3f), new Vector2(10f,41.3f),
            new Vector2(15.5f,41.8f), new Vector2(17.6f,43.4f), new Vector2(18.2f,45.6f),
            new Vector2(18.4f,47.6f), new Vector2(18.9f,49.6f), new Vector2(20.2f,52.6f),
            new Vector2(23.5f,56f), new Vector2(30f,60f)
        };

        // El tablero B de Valdara está girado 27,4 grados y se prolonga 0,30 m tras cada cabecera.
        static readonly Quaternion GiroInversoB = Quaternion.Euler(0f, -27.4f, 0f);
        static bool EnTableroB(Vector3 pies)
        {
            Vector3 local = GiroInversoB * (pies - new Vector3(-30f, 0f, 29f));
            return Mathf.Abs(local.x) <= LibraryDeckHalfLength && Mathf.Abs(local.z) <= .85f;
        }

        static bool EnTableroC(Vector3 p) => Mathf.Abs(p.x + 18f) <= .72f && Mathf.Abs(p.z - 40.8f) <= 3.7f;
        static bool EnTableroD(Vector3 p) => Mathf.Abs(p.z - 45.6f) <= 1.15f && Mathf.Abs(p.x - 18.2f) <= 3.9f;
        static bool PasarelaAbierta => GameState.HasFlag("ancla/eleccion/valdara.ancla_atajo") || GameState.Reached(RecuperarPasarela.Hito);
        static bool EnOrillaDelArbol(Vector3 p) => p.x < -30f && p.z > Mathf.Max(12f,29f + (p.x + 30f) * 2f);

        static bool EnRiberaDelMolino(Vector3 p)
        {
            // Hasta pisar la segunda orilla se sigue indicando el cruce, también si se da media vuelta.
            // C lleva el tablero de 7,4 m en z. D, el tablero de 7,8 m en x.
            if (EnTableroC(p) || EnTableroD(p)) return false;
            // El límite físico que separa el claro del árbol del recinto del molino.
            float lindeOeste = Mathf.Lerp(-24.9f,-27f,Mathf.InverseLerp(36.7f,47.5f,p.z));
            if (p.x < lindeOeste) return false;
            for (int i = 1; i < RioDelMolino.Length; i++)
            {
                Vector2 anterior = RioDelMolino[i - 1], siguiente = RioDelMolino[i];
                if (p.x > siguiente.x) continue;
                float t = Mathf.InverseLerp(anterior.x,siguiente.x,p.x);
                return p.z > Mathf.Lerp(anterior.y,siguiente.y,t);
            }
            return false;
        }

        // Una sola pregunta; el camino desde donde esté el gato queda para la pista retardada y el cuaderno.
        const string PreguntaDeLaPlaca = "¿Qué sabrá Lira de la marca del molino?";

        static ValdaraGuide LlevarPlacaALira(Vector3? posicion)
        {
            ValdaraGuide Paso(string paso, string destino) => Ask(PreguntaDeLaPlaca, paso, destino);
            if (!(posicion is Vector3 p))
                return Paso("Lira está en la biblioteca del árbol.", "valdara.biblioteca.entrada");
            if (EnOrillaDelArbol(p))
                return p.z < 35.2f
                    ? Paso("Rodea la barandilla y sube por la escalera del árbol.", LibraryStairs)
                    : Paso("Entra en la biblioteca del árbol.", "valdara.biblioteca.entrada");
            if (EnTableroC(p))
                return Paso("Termina de cruzar la pasarela hacia la plaza.", "valdara.ficha_pasarela");
            if (EnTableroD(p))
                return Paso("Cruza el puente de piedra hacia el depósito.", "valdara.ficha_deposito");
            if (EnRiberaDelMolino(p))
            {
                // Desde el patio C queda al sur. Si ya salió por el camino norte, sigue hacia D.
                if (PasarelaAbierta && p.x < -10.5f)
                    return Paso("Vuelve a la plaza por la pasarela de la rueda.", MillFootbridge);
                if (p.x < -5f)
                    return Paso("Rodea el molino por el farol del camino norte.", MillNorthLamp);
                return Paso("Sigue el canal y cruza el puente de piedra.", StoneBridge);
            }
            if (p.x > 8f && p.z > 22f)
                return Paso("Baja del depósito a la plaza por el camino este.", "Llegada a la plaza");
            return Paso("Sigue el letrero «Biblioteca» y cruza el puente del árbol.", LibraryBridge);
        }

        internal const string EstriboDelMolino = "Estribo de latón del pasillo";
        internal static bool PendientePalanca =>
            (GameState.Reached("valdara.molino.puerta") || GameState.Reached("valdara.molino.puerta.umbral_abierto"))
            && !GameState.Reached("valdara.molino.palanca");

        // El viaje al Jardín ya no sale del plano de la sala sino del arco de raíces del claro (GardenPassage.Map).
        // Devuelve los estados de la campaña que llevan al Jardín, en el mismo orden de prioridad de siempre.
        static bool TryGardenArch(out string question, out string step)
        {
            question = step = null;
            if (GardenFawnInvestigation.Available)
            {
                if (!GameState.HasFlag(GardenRootSupport.Reported)) return false;
                question = "¿Qué espera la cervatilla en la fuente?";
                step = "Vuelve al Jardín por el arco de raíces bajo el árbol de Lira.";
                return true;
            }
            if (GameState.HasFlag("jardin_fuente_compartida"))
            {
                question = "¿Qué guarda aún la terraza del Jardín?";
                step = "Vuelve al Jardín por el arco de raíces bajo el árbol de Lira y sigue las flores hasta la terraza. " +
                       "Tu cuaderno conserva la pista del Pantano.";
                return true;
            }
            if (GameState.HasFlag(GardenFountainLoop.Confirmed) || !GameState.HasFlag("nara_rutas_leidas")) return false;
            question = "¿Adónde señala la flor dorada del plano de Lira?";
            step = "Cruza el arco de raíces bajo el árbol de Lira para viajar al Jardín.";
            return true;
        }

        // Dentro de la biblioteca el paso es salir; lejos de su árbol, cruzar el puente; junto a él, el arco.
        static ValdaraGuide ToGardenArch(string question, string step, bool inLibrary, Vector3? position)
        {
            if (inLibrary)
                return Ask(question, "Sal por la puerta: el plano de Lira señala el arco bajo su árbol.", "valdara.biblioteca.salida");
            if (position is Vector3 at && (at.x > -29f || at.z < 15f))
                return Ask(question, "Sal por el noroeste de la plaza y cruza el puente hacia el árbol de Lira.", LibraryBridge);
            return Ask(question, step ?? "Cruza el arco de raíces bajo el árbol de Lira.", GardenPassage.Map);
        }

        public static ValdaraGuide Current(bool combat = false, bool atPipDoor = false, bool inLibrary = false, Vector3? position = null)
        {
            if (EiraWellReunion.Awaiting && !combat && !inLibrary && position is Vector3 here && EiraWellReunion.NearWell(here))
                return Ask("¿Qué camino siguió Eira para volver?", "Acércate al lado suroeste del pozo. Eira te ha guardado sitio junto al mapa.", EiraWellReunion.Well);
            if (HeartJourney.TryGuide(out string heart, out string heartTarget))
                return new ValdaraGuide(heart, heartTarget);
            if (VillageCrisis.TryGuide(out string crisis,out string point)) return new ValdaraGuide(crisis,point);
            if (SwampInvestigation.TryVillageGuide(inLibrary, out string expedition, out string stop, out string expeditionStep))
                return Ask(expedition, expeditionStep, stop);
            if (CeremonyStation.TryGuide(inLibrary, out string text, out string destination))
            {
                if (GameState.HasFlag(CeremonyStation.Registered))
                {
                    bool hasFawnGuide = GardenFawnInvestigation.TryLibraryGuide(out var report, out var place);
                    if (hasFawnGuide && GardenFawnInvestigation.ReturnsToGarden)
                        return ToGardenArch(report, null, inLibrary, position);
                    if (hasFawnGuide && inLibrary) return new ValdaraGuide(report, place);
                    if (!hasFawnGuide && TryGardenArch(out string archQuestion, out string archStep))
                        return ToGardenArch(archQuestion, archStep, inLibrary, position);
                    if (inLibrary)
                    {
                        if (GardenFawnInvestigation.Available)
                            return new ValdaraGuide("Muéstrale a Lira los tres relieves que dibujaste en la terraza.", "Lira_DosCopias");
                        if (GameState.HasFlag(GardenFountainLoop.Confirmed))
                            return new ValdaraGuide("Cuéntale a Lira qué pasó con la marca de tiza en la fuente.", "Lira_DosCopias");
                        if (GameState.HasFlag("firma_nara_cotejada"))
                            return Ask("La letra y la firma coinciden. ¿Qué más dice la nota?", "Habla con Lira en su puesto.", "Lira_DosCopias");
                        if (GameState.HasFlag("nara_nota_ofrecida"))
                            return Ask("¿Escribió tu abuela la nota del armario?", "La carta y la nota están en la carpeta de la mesa, junto al ramo.", "valdara.biblioteca.firma_nara");
                        return Ask("¿Qué sabe Lira de tu abuela?", "Habla con Lira en su puesto. Tu anotación sigue en el atril.", "Lira_DosCopias");
                    }
                    text = hasFawnGuide ? report : "¿Qué más dejó escrito Nara?";
                    destination = "valdara.biblioteca.entrada";
                }
                if (destination == "valdara.biblioteca.entrada" && position is Vector3 at)
                {
                    if (at.x > -29f || at.z < 15f)
                        return Ask(text, "Sal por el noroeste de la plaza y cruza el puente hacia la biblioteca de Lira.", LibraryBridge);
                    if (at.x < -33f && at.z < 35.2f)
                        return Ask(text, "Rodea la barandilla y sube por el centro de la escalera del árbol.", LibraryStairs);
                    return Ask(text, "Entra en la biblioteca del árbol.", destination);
                }
                return new ValdaraGuide(text, destination);
            }
            if (PlazaTestigos.Guide(out text, out destination))
            {
                if (inLibrary) return new ValdaraGuide("Sal de la biblioteca y lleva la cinta al solar de Pip.", "valdara.biblioteca.salida");
                if (destination == "valdara.testigos.cinta" && position is Vector3 at && at.z > 44f && at.x < 20f && at.x > -24f)
                    return new ValdaraGuide("Rodea el molino por detrás. Cruza el puente de piedra y baja a la plaza con Mora.", StoneBridge);
                return new ValdaraGuide(text, destination);
            }
            if (GameState.Reached(ArchiveDrawer.Sealed))
                return inLibrary ? Ask("¿Recuerda Mora adónde iban esos víveres?", "Sal de la biblioteca. Mora está en el patio del molino.", "valdara.biblioteca.salida")
                    : Ask("¿Recuerda Mora adónde iban esos víveres?", "Mora está en el patio del molino. Enséñale el registro de refugios.", "Mora_Placa");
            if (GameState.Reached(ArchiveDrawer.Mission))
            {
                const string envio = "¿Adónde fue el envío de Elio?";
                if (!inLibrary) return Ask(envio, "Vuelve a la biblioteca del árbol.", "valdara.biblioteca.entrada");
                if (GameState.Reached(ArchiveDrawer.Marked))
                    return Ask("¿Cómo evitar que esta ficha cambie también?", "Guárdala en la caja de testigos del archivo.", "valdara.biblioteca.fijar");
                if (ArchiveDrawer.Selected >= 0)
                    return Ask("¿De qué estante salió esta ficha?", "Marca su estante. Puedes volver a compararla en la mesa.", ArchiveDrawer.Card(ArchiveDrawer.Selected));
                if (ArchiveDrawer.AllCards)
                    return Ask("¿Cuál de las tres fichas es la de la cinta de Pip?", "Compara sus sellos con la cinta en la mesa.", "valdara.biblioteca.copias");
                for (int i = 0; i < 3; i++)
                    if (!GameState.Reached(ArchiveDrawer.Card(i))) return Ask(envio, "Saca tres fichas de los cajones del archivo.", ArchiveDrawer.Card(i));
            }
            if (GameState.HasFlag("biblioteca_cotejada"))
                return Ask("La copia vieja dice otra cosa. ¿Qué sabe Lira de Elio?", "Lira está junto a su armario.", "Lira");
            if (GameState.Reached("valdara.biblioteca.copia_aislada"))
                return Ask("¿Sigue el nombre en la copia vieja?", "Abre las dos copias en la mesa y señala lo que cambia.", "valdara.biblioteca.copias");
            if (GameState.HasFlag("lira_placa"))
                return Ask("¿Sigue el nombre en la copia vieja?", "La copia vieja está en el armario del fondo.", "valdara.biblioteca.copia_aislada");
            if (GameState.HasFlag("lira_espera"))
                return inLibrary ? Ask(PreguntaDeLaPlaca, "Lira está junto a su armario.", "Lira")
                    : LlevarPlacaALira(position);
            if (GameState.HasFlag("molino_restaurado"))
                return GameState.Reached("valdara.molino.copia_placa")
                    ? Ask("¿Qué dirá Mora de la copia de la placa?", "Sigue las marcas de sol hasta el patio. Mora está allí.", "Mora_Placa")
                    : Ask("¿Qué dirá Mora de la copia de la placa?", "La copia pequeña está junto al soporte, en el cuarto del molino.", "valdara.molino.copia_placa");
            if (PendientePalanca)
            {
                if (RouteProgress.EstriboAlTope)
                {
                    if (position is Vector3 pies && RouteProgress.SobreCajaDelMolino(pies))
                        return Ask("¿Cómo abro la puerta del fondo?", "Acciona la palanca para abrir el cuarto de mantenimiento.", "valdara.molino.palanca");
                    return Ask("¿Cómo abro la puerta del fondo?", "Sube por el estribo de latón que da al pasillo.", EstriboDelMolino);
                }
                // En el vestíbulo la pista retardada es el brillo del pomo (PalancaPista); el paso
                // exacto solo queda en el cuaderno.
                return Ask("¿Cómo abro la puerta del fondo?", "Empuja la caja por el carril hasta el tope, bajo la palanca.", "valdara.molino.caja");
            }
            if (GameState.HasFlag("brumo_mapa"))
            {
                if (combat) return new ValdaraGuide("Haz sonar la campanilla cuando se encienda el sello y desarma la Corteza del canal.", "Corteza");
                if (!GameState.Reached("valdara.molino.palanca"))
                {
                    const string molino = "¿Qué une el molino del norte con la casa de Pip?";
                    // En la orilla de la plaza, la elección de anoche determina el acceso.
                    // Si ya tomó el camino de la cascada, puede seguir por el puente de piedra.
                    if (position is Vector3 orilla && !EnRiberaDelMolino(orilla))
                    {
                        bool pasarela = PasarelaAbierta;
                        // La biblioteca queda en una isla distinta. Desde su orilla el primer destino
                        // físico es B; apuntar directo a la ficha o a la plaza corta el cauce.
                        if (EnOrillaDelArbol(orilla))
                            return Ask(molino, "Vuelve por el puente del árbol hasta la orilla de la plaza.", LibraryBridge);
                        if (!pasarela && orilla.x < -6f && orilla.z > 15f)
                            return Ask(molino, "Vuelve a la plaza. Por su camino este llegarás al puente de piedra junto al depósito.", "Llegada a la plaza");
                        if (pasarela && !(orilla.x > 8f && orilla.z > 30f))
                        {
                            if (orilla.x < -23f && orilla.z > 24f)
                                return Ask(molino, "El letrero «Biblioteca» lleva al árbol. Vuelve al cruce y sigue el letrero «Molino».", "valdara.ficha_pasarela");
                            return Ask(molino, "Sigue el letrero «Molino» en la bifurcación. Su pasarela cruza el río hacia el molino.", "valdara.ficha_pasarela");
                        }
                        return Ask(molino, "Cruza el puente de piedra junto a la cascada. Sigue el canal hasta la puerta del molino.", StoneBridge);
                    }
                    return Ask(molino, "Sigue las placas hasta el patio del molino. La raíz pasa bajo su puerta.", "valdara.molino.puerta");
                }
                if (!GameState.Reached("valdara.molino.diario"))
                    return Ask("¿Qué sabía la molinera?", "Su diario está en el cuarto del fondo, junto al farol.", "valdara.molino.diario");
                if (!GameState.Reached("valdara.molino.pieza"))
                    return Ask("El soporte del molino está roto. ¿Con qué repararlo?", "Hay una pieza junto a la entrada del cuarto.", "valdara.molino.pieza");
                if (!GameState.Reached("valdara.molino.placa"))
                    return Ask("Al soporte le falta su placa testigo.", "Está en el estante bajo, frente a la entrada del cuarto.", "valdara.molino.placa");
                if (!GameState.Reached("valdara.molino.soporte"))
                    return Ask("El soporte del molino está roto. ¿Con qué repararlo?", "Encaja la pieza en la muesca rota del soporte.", "valdara.molino.soporte");
                if (!GameState.Reached("valdara.molino.ranura_placa"))
                    return Ask("Al soporte le falta su placa testigo.", "Colócala en el atril junto al soporte.", "valdara.molino.ranura_placa");
                if (!GameState.Reached("valdara.molino.simbolos"))
                    return Ask("¿Qué alimenta el molino, qué mueve y a quién llega?", "Gira los tres discos del muro en el orden del diagrama del diario.", "valdara.molino.simbolo_1", "valdara.molino.simbolo_3");
                return Ask("El molino ya puede volver a sonar.", "Haz sonar la campanilla junto al soporte.", "valdara.molino.soporte");
            }
            if (GameState.HasFlag("amanecer"))
            {
                // C02.06: la escena principal es con Mora y su mapa. La losa del solar es una prueba opcional: la flecha
                // apunta a la más cercana de las dos mientras no se haya leído.
                if (!GameState.HasFlag("mora_explanada"))
                    return Ask("Encuentra una prueba de dónde está la casa.",
                        "Mora guarda el mapa del pueblo en su mesa de la plaza. En el solar del este quedó una marca.",
                        "Mora", GameState.Reached("valdara.marca_explanada") ? null : "valdara.marca_explanada");
                const string firma = "¿Reconocerá Brumo la cinta de Pip?";
                if (position is Vector3 tablero && EnTableroB(tablero))
                    return Ask(firma, "Termina de cruzar el puente del letrero «Biblioteca» hacia la plaza. Luego busca el puesto de rayas.", LibraryBridgeToPlaza);
                if (position is Vector3 ribera && EnOrillaDelArbol(ribera))
                    return Ask(firma, "Vuelve por el puente del letrero «Biblioteca». Brumo espera junto al puesto de rayas.", LibraryBridge);
                return Ask(firma, "Brumo está en el porche de su cabaña, pasado el puesto de rayas, al oeste del pozo.", "Brumo");
            }
            if (GameState.HasFlag("pip_desplazado")) return new ValdaraGuide(NightSequence.RetreatObjective, NightSequence.RetreatPointName);
            if (GameState.HasFlag("noche_combate"))
            {
                // Las defensas ya cayeron. El corto del pliegue espera a que la cámara de combate quede libre.
                if (GameState.Reached("valdara.encuentro_noche")) return default;
                return combat ? new ValdaraGuide("Desarma las dos Cortezas.", "Corteza")
                    : new ValdaraGuide("Vuelve al empedrado frente al porche de Pip para desarmar sus defensas.");
            }
            // C01.05 → C02.01: tras ver deshacerse el cobertizo, la pregunta es para Brumo hasta que responde.
            if (GameState.HasFlag("contradiccion_objeto_este") && !GameState.HasFlag("brumo_cobertizo")
                && !AnchorNetwork.HasChoice && !GameState.HasFlag(NightSequence.WakeFlag))
                return Ask("Habla con Brumo sobre lo que viste.",
                    "Brumo está en el porche de su cabaña, pasado el puesto de rayas, al oeste del pozo.", "Brumo");
            // Desde v2.2 la cinta hace caer la tarde antes de elegir. La elección tiene prioridad sobre
            // el aviso de la cerradura, para que el jugador entienda qué debe proteger antes de dormir.
            if (GameState.HasFlag("prueba_cinta_preservada") && !GameState.HasFlag("noche") && !AnchorNetwork.HasChoice)
                return Protection(); // registrar la cinta (C02.02) ya ocurrió: lo que falta es el fragmento y el soporte, no «terminar el registro»
            if (GameState.HasFlag("prueba_cinta_preservada") && !AnchorNetwork.HasChoice)
                return Protection();
            if (AnchorNetwork.HasChoice && !GameState.HasFlag(NightSequence.WakeFlag))
                return new ValdaraGuide("Descansa en la cabaña de Brumo.", "valdara.cama");
            if (GameState.HasFlag(NightSequence.WakeFlag) && !GameState.HasFlag(NightSequence.HelpFlag))
                return new ValdaraGuide("Habla con Pip en la puerta de la cabaña. Ha oído golpes y necesita ayuda.", "Pip");
            if (GameState.HasFlag(NightSequence.WakeFlag) && !GameState.Reached(NightSequence.DoorFlag))
                return new ValdaraGuide("Sigue a Pip hacia el este. Su farol te marca el camino.", "Pip");
            if (GameState.HasFlag("noche") && GameState.Reached("valdara.cerradura_pip"))
                return new ValdaraGuide("Advierte a Pip de lo que has visto.", "Pip");
            if (GameState.HasFlag("noche"))
                return new ValdaraGuide(atPipDoor ? "Examina la cerradura de la casa de Pip." : "Sigue a Pip hasta su puerta y examina la cerradura.",
                    "valdara.cerradura_pip");
            if (GameState.Reached("valdara.pip_farol"))
                return new ValdaraGuide("Pon la cinta de Pip en la caja del porche y toca la campanilla.", "valdara.caja_testigos.cinta");
            if (GameState.HasFlag("brumo_conocido"))
            {
                if (!GameState.HasFlag("pip_en_cabana"))
                    return new ValdaraGuide("Espera a Pip en el porche de Brumo.", "Brumo");
                return new ValdaraGuide("Cuelga el farol junto a la puerta.", "valdara.gancho_farol");
            }
            if (GameState.Reached("valdara.carrete_devuelto") && !GameState.HasFlag("pip_en_cabana"))
                return new ValdaraGuide("Sigue a Pip por el camino del puesto de rayas, al oeste del pozo.", "Brumo");
            if (GameState.HasFlag("pip_en_cabana"))
                return new ValdaraGuide("Pasa el puesto de rayas, al oeste del pozo, y habla con Brumo en el porche.", "Brumo");
            if (GameState.Reached("valdara.carrete"))
                return new ValdaraGuide("Devuelve a Pip su carrete.", "valdara.carrete_devuelto");
            if (GameState.HasFlag("pip_carrete_caido") && !GameState.HasFlag("plaza_cruzada"))
                return new ValdaraGuide("Recoge el carrete de Pip junto al charco.", "valdara.carrete");
            if (GameState.HasFlag("llegada_plaza") || GameState.HasFlag("plaza_cruzada"))
                return new ValdaraGuide("Busca a Brumo al oeste de la plaza.", "Brumo");
            if (GameState.Reached("valdara.puente_arroyo"))
                return new ValdaraGuide("Cruza el arco y entra en la plaza.", "Llegada a la plaza");
            if (!GameState.HasFlag("mora_entrada"))
                return new ValdaraGuide("Sigue el sendero y habla con Mora en el puente.", "Mora");
            if (!GameState.Reached(ClaroDelMojon))
            {
                if (combat) return new ValdaraGuide("Desarma la Corteza del mojón.", "Corteza");
                if (GameState.Reached("valdara.corteza_sale_del_mojon"))
                    return new ValdaraGuide("Vuelve al claro. La Corteza sigue defendiendo el mojón.", ClaroDelMojon);
            }
            if (GameState.Reached(ClaroDelMojon) && !GameState.Reached("valdara.fragmento_corteza"))
                return new ValdaraGuide("La Corteza dejó algo junto al mojón. Recoge el fragmento.", "valdara.fragmento_corteza");
            bool first = GameState.Reached("valdara.tabla_1");
            bool second = GameState.Reached("valdara.tabla_2");
            if (first && second) return new ValdaraGuide("Repara el puente con las dos tablas.", "valdara.puente_arroyo");
            if (first) return new ValdaraGuide("Recoge la tabla del claro del mojón, camino atrás.", "valdara.tabla_2");
            if (second) return new ValdaraGuide("Recoge la tabla junto a la piedra blanca que señaló Mora en el puente.", "valdara.tabla_1");
            return new ValdaraGuide("Busca las tablas junto a la piedra blanca del puente y en el claro del mojón.", "valdara.tabla_1", "valdara.tabla_2");
        }
    }
}
