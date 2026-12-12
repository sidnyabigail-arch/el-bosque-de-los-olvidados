using System.Collections;
using System.Linq;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using Act = ElBosque.Mission.VillageCrisisStation.Action;

namespace ElBosque.Mission
{
    public sealed partial class VillageCrisis
    {
        const string EchoHeard = "valdara_casa_frase_repetida";
        public const string Ready = "valdara_reparto_confirmado", BrumoSeen = "valdara_brumo_en_plaza",
                            EchoExamined = "valdara_brumo_registro", HouseEmpty = "valdara_casa_evacuada",
                            Network = "valdara_red_sincronizada",
                            BrumoStay = "valdara_brumo_pide_quedarse";
        const string LampSlot = "valdara_plan_farol", UpgradeSlot = "valdara_plan_ayuda", SawPlan = "valdara_reparto_visto",
                     SawUpgrade = "valdara_ayuda_elegida";
        public const string RepairedLamp = "valdara_abrazadera_del_farol";
        bool NeedsLampRepair => !Has(RepairedLamp) && !Has(Ready);
        static bool EchoCanAskToStay => Has(HouseEmpty) && !Has(BrumoStay) && !Has(Pipe(0)) && !Has(Pipe(1));
        static bool AllSupports => Has(Support(0)) && Has(Support(1)) && Has(Support(2));
        [SerializeField]
        Transform workshopLamp, workshopClamp;
        [SerializeField]
        Light workshopGlow;
        [SerializeField]
        Transform workshopFlame;
        const float CrookedAngle = 40f;
        float clampAngle;
        public float ClampAngle => clampAngle;
        public static string Lamp(int i) => "valdara_lampara_acceso_" + i;
        public static string Moved(int i) => "valdara_evacuados_acceso_" + i;
        public static string Safe(int i) => "valdara_corteza_desarmada_" + i;
        public static string Pipe(int i) => "valdara_casa_conducto_" + i;
        public static string Support(int i) => "valdara_soporte_sector_" + i;
        static readonly string[] Crossings = { "el puente de entrada del sur", "el puente de piedra del nordeste" };
        static readonly string[] Gifts = { "recorrido rápido", "reservas", "ayuda de Timo" };
        static readonly string[] Sectors = { "oeste", "noreste", "sureste" };
        static readonly string[] Testimonies = { "Cambio", "Memoria", "Despedida" };
        static readonly string[] SectorVoices = {
            "Mora|Pude dibujar un nuevo camino. Permitamos que esta plaza también pueda cambiar.",
            "Lira|Mi registro guarda los nombres de quienes están aquí. Ninguna copia puede sustituirlos.",
            "Brumo|Puedo guardar la figura de mi casa y abrirle la puerta a quien se marcha."
        };
        public static bool BothRoads => Has(Moved(0)) && Has(Moved(1));
        public static bool BothPipes => Has(Pipe(0)) && Has(Pipe(1));
        static readonly string[] TestimonyIds = { "testimonio_cambio", "testimonio_memoria", "testimonio_despedida" };
        public static int Plan => Mathf.Clamp(Mathf.RoundToInt(GameState.GetValue(LampSlot, 0)), 0, 1);
        public static int Upgrade => Mathf.Clamp(Mathf.RoundToInt(GameState.GetValue(UpgradeSlot, 0)), 0, 2);
        public CatMotor Cat => cat;
        [SerializeField]
        Transform[] lamps, lampThreats, escorts, shelters, roomSteps, hallRefugees, previewRoute, sectorPosts;
        [SerializeField]
        Transform previewWalker, echoFigure, refugeDoor, evacuationMora;
        [SerializeField]
        GameObject[] lampFlames, sectorLights, sectorTraces;
        [SerializeField]
        GameObject houseDisplay, previewBoard;
        [SerializeField]
        Corteza[] enemies;
        [SerializeField]
        VillageCrisisConduit[] conduits;
        Vector3[] escortOrigins, escortGoals;
        Vector3 previewOrigin;
        Health hearts;
        int fight = -1, walkingEscort = -1, preview = -1, vulnerableSector = -1;
        float previewMix, escortMix, sectorTime, hazardTime, nextFootstep;
        bool secondCall;
        bool crossing;
        public bool InCellar => roomSteps != null && Vector3.Distance(cat.transform.position, roomSteps[3].position) < 11;
        bool InHall => Vector3.Distance(cat.transform.position, roomSteps[1].position) < 9;
        void PrepareDefence()
        {
            hearts = cat.GetComponent<Health>();
            hearts.Died += RetryDefence;
            clampAngle = NeedsLampRepair ? CrookedAngle : 0;
            if (workshopClamp)
                workshopClamp.localRotation = Quaternion.Euler(0, 0, clampAngle);
            previewOrigin = previewWalker.position;
            escortOrigins = escorts.Select(t => t.position).ToArray();
            escortGoals = shelters.Select(t => t.position).ToArray();
        }
        void OnDisable()
        {
            if (hearts)
                hearts.Died -= RetryDefence;
            if (fight >= 0 && director)
                director.CombatActive = false;
        }
        static bool DefenceGuide(out string text, out string id)
        {
            if (!Has(Ready))
            {
                var next = !Has(SawPlan)        ? Act.LampPlan
                           : !Has(RepairedLamp) ? Act.RepairLamp
                           : !Has(SawUpgrade)   ? Act.Upgrade
                                                : Act.Defend;
                id = Id(next);
                text = next == Act.RepairLamp ? "El farol de la mesa pierde luz a cada latido. Su abrazadera está torcida. " +
                                                "¿Puedo volver a sujetar la mecha?"
                                              : "En la mesa de la plaza puedo repartir la primera lámpara, elegir ayuda y ver la " +
                                                "ruta antes de confirmar.";
            }
            else if (!BothRoads)
            {
                int i = Has(Moved(Plan)) ? 1 - Plan : Plan;
                id = Id(!Has(Lamp(i)) ? Act.BridgeLamp : Act.Escort, i);
                text = "Falta sostener " + Crossings[i] + ". " +
                       (!Has(Lamp(i))   ? "El farol de la cabecera contiene las raíces."
                        : !Has(Safe(i)) ? "Desarma la Corteza mientras la lámpara protege a los vecinos."
                                        : "El grupo espera mi señal junto a la lámpara.");
            }
            else if (!Has(BrumoSeen))
            {
                id = Id(Act.WitnessBrumo);
                text = "Brumo está reparando el banco de la plaza. Dentro de la casa comunal también se oye su martillo.";
            }
            else if (!Has(EchoExamined))
            {
                id = Id(Act.EnterHall);
                text = "En la casa comunal, al norte del pozo, se oye otra vez la misma frase. ¿Qué trabajo quedó grabado?";
            }
            else if (!Has(HouseEmpty))
            {
                id = Id(Act.DismissRefugees);
                text = "Encontré raíces detrás del umbral del sótano. Ayudaré primero a salir a las personas del vestíbulo.";
            }
            else if (!BothPipes)
            {
                id = Id(Act.EnterCellar);
                text = "El eco repite el trabajo de Brumo. En la sala inferior hay dos conductos. Abre la raíz con la zarpa y " +
                       "afloja " + "la abrazadera con la campanilla.";
            }
            else if (!AllSupports)
            {
                int i = Enumerable.Range(0, 3).First(k => !Has(Support(k)));
                id = Id(Act.Support, i);
                text = "Los tres soportes rodean la plaza. El testimonio de " + Testimonies[i] + " espera en el sector " +
                       Sectors[i] + ".";
            }
            else if (!Has(Well))
            {
                id = Id(Act.Transfer);
                text = "Las tres conexiones dan luz. Junto al pozo, Nara y Timo pueden transferir la carga a la red.";
            }
            else
            {
                id = ToUnderground;
                text = "La red sostiene la plaza. El pozo permite descender al Subbosque y volver a Valdara.";
            }
            return true;
        }
        string DefencePrompt(Act act,
                             int i) => act switch { Act.LampPlan => "Repartir la primera lámpara",
                                                    Act.Upgrade => "Elegir una mejora para los accesos",
                                                    Act.Defend => "Revisar y confirmar la defensa",
                                                    Act.RepairLamp => "Enderezar la abrazadera torcida del farol",
                                                    Act.BridgeLamp => "Encender la lámpara en " + Crossings[i],
                                                    Act.Escort => "Dar la señal a los vecinos",
                                                    Act.WitnessBrumo => "Ver trabajar al verdadero Brumo",
                                                    Act.EnterHall => "Entrar en la casa comunal",
                                                    Act.LeaveHall => "Volver a la plaza",
                                                    Act.InspectEcho => EchoCanAskToStay
                                                        ? "Escuchar la petición del eco"
                                                        : "Escuchar la frase que repite la casa",
                                                    Act.DismissRefugees => "Acompañar a los refugiados hasta la salida",
                                                    Act.EnterCellar => "Descender a los dos conductos",
                                                    Act.LeaveCellar => "Volver al vestíbulo",
                                                    Act.Support => "Ofrecer " + Testimonies[i] + " al soporte " + Sectors[i],
                                                    Act.Transfer => "Comprobar la carga del pozo",
                                                    _ => "" };
        bool DefenceAvailable(Act act, int i)
        {
            if (!Has(Defence))
                return false;
            return act switch { Act.LampPlan or Act.Upgrade => !Has(Ready),
                                Act.RepairLamp => NeedsLampRepair && Has(SawPlan),
                                Act.Defend => !Has(Ready) && Has(SawPlan) && Has(RepairedLamp) && Has(SawUpgrade),
                                Act.BridgeLamp => Has(Ready) && !Has(Lamp(i)),
                                Act.Escort => Has(Lamp(i)) && Has(Safe(i)) && !Has(Moved(i)) && walkingEscort < 0,
                                Act.WitnessBrumo => BothRoads && !Has(BrumoSeen),
                                Act.EnterHall => Has(BrumoSeen),
                                Act.LeaveHall => true,
                                Act.InspectEcho => (Has(BrumoSeen) && !Has(EchoHeard)) ||
                                                   EchoCanAskToStay,
                                Act.DismissRefugees => Has(EchoExamined) && !Has(HouseEmpty),
                                Act.EnterCellar => Has(HouseEmpty),
                                Act.LeaveCellar => true,
                                Act.Support => BothPipes && Has(TestimonyIds[i]) && !Has(Support(i)),
                                Act.Transfer => Has(Network) && !Has(Well),
                                _ => false };
        }
        void UseDefence(Act act, int i)
        {
            switch (act)
            {
            case Act.LampPlan:
                Ask("Timo",
                    new[] {
                        "La primera lámpara deja preparada una descarga en un acceso. En el otro habrá que encender el farol con " +
                        "la Corteza todavía entera. Observa por dónde camina el vecino."
                    },
                    new[] { "Preparar el puente sur", "Preparar el puente nordeste" },
                    c =>
                    {
                        if (c < 0)
                            return;
                        GameState.SetValue(LampSlot, c);
                        preview = c;
                        previewMix = 0;
                        Mark(SawPlan, "Ensayo de la ruta de la lámpara");
                    });
                break;
            case Act.RepairLamp:
                GameAudio.PlayAt(SoundKeys.Lever, workshopClamp.position);
                Notebook.NotePlace("El farol de la mesa", "Cuando llegó la alteración, el farol perdió luz y su abrazadera se " +
                                                          "torció. La enderecé y la mecha volvió a arder firme.");
                Messages.Show("La abrazadera encaja con un clic. La llama vuelve a mantenerse derecha.");
                Mark(RepairedLamp, "Abrazadera del farol enderezada");
                break;
            case Act.Upgrade:
                Ask("Brumo",
                    new[] {
                        "Se puede cambiar de idea antes de dar la señal. Un recorrido rápido acorta la evacuación; las reservas " +
                        "reponen un corazón al encender cada farol; Timo descarga una vez en el acceso sin preparar."
                    },
                    new[] { "Recorrido rápido", "Reservas de aceite y caldos", "Una descarga de Timo" },
                    c =>
                    {
                        if (c < 0)
                            return;
                        GameState.SetValue(UpgradeSlot, c);
                        Mark(SawUpgrade, "Elección de ayuda");
                    });
                break;
            case Act.Defend:
                Ask("Nara",
                    new[] { "La primera lámpara quedará en " + Crossings[Plan] + ". El otro acceso queda expuesto. Llevamos " +
                            Gifts[Upgrade] + ". Los vecinos esperan hasta que des la señal." },
                    new[] { "Confirmar el reparto y empezar la evacuación" },
                    c =>
                    {
                        if (c == 0)
                            Mark(Ready, "Preparación confirmada");
                    });
                break;
            case Act.BridgeLamp:
                GameAudio.PlayAt(SoundKeys.Lever, lamps[i].position);
                if (i == Plan || Upgrade == 2)
                    enemies[i].Health.TakeHit(
                        new Hit { Source = cat.gameObject, Amount = 2,
                                  Direction = (enemies[i].transform.position - lamps[i].position).normalized });
                if (Upgrade == 1 || Has("ancla/eleccion/valdara.ancla_deposito"))
                    hearts.Restore(Mathf.Min(hearts.Max, hearts.Current + 1), 0);
                Mark(Lamp(i), "Lámpara de contención encendida");
                break;
            case Act.Escort:
                walkingEscort = i;
                escortMix = 0;
                secondCall = false;
                nextFootstep = 0;
                evacuationMora.gameObject.SetActive(true);
                evacuationMora.GetComponent<NpcAnimator>().SetMoving(true);
                SayAt(5, escorts[i].position);
                Messages.Show("Mora: «Seguid mi farol hasta el refugio». Maestra: «Ciro, por aquí».");
                break;
            case Act.WitnessBrumo:
                Speak("Brumo",
                      new[] { "La reparación aguantará. Cada golpe es para sostener una casa en la que vive alguien.",
                              "Tú|Veo cómo sujeta la tabla con una mano. Dentro de la casa comunal suena ese mismo martillo." },
                      () =>
                      {
                          Notebook.NotePlace("Brumo en la plaza",
                                             "Vi al verdadero Brumo quedarse en la plaza para reparar el banco.");
                          Mark(BrumoSeen, "El verdadero Brumo");
                      });
                break;
            case Act.EnterHall:
                StartCoroutine(CrossHouse(1));
                break;
            case Act.LeaveHall:
                StartCoroutine(CrossHouse(0));
                break;
            case Act.EnterCellar:
                StartCoroutine(CrossHouse(3));
                break;
            case Act.LeaveCellar:
                StartCoroutine(CrossHouse(2));
                break;
            case Act.InspectEcho:
                if (EchoCanAskToStay)
                {
                    HearEchoRequest();
                    break;
                }
                Speak("Eco de Brumo",
                      new[] { "Cada golpe es para sostener una casa en la que vive alguien.",
                              "Eco de Brumo|Cada golpe es para sostener una casa en la que vive alguien.",
                              "Tú|Es la misma frase que oí en la plaza, hasta la pausa. ¿Por qué la repite sin tomar otra tabla?" },
                      () =>
                      {
                          Notebook.NotePlace(
                              "La voz de la casa comunal",
                              "Oí de nuevo la frase de Brumo. El martillo repite el golpe aunque la tabla ya esté clavada.");
                          Mark(EchoHeard, "La frase del eco");
                      });
                break;
            case Act.DismissRefugees:
                StartCoroutine(EmptyVestibule());
                break;
            case Act.Support:
                Ask("Red de emergencia",
                    new[] { "El soporte " + Sectors[i] + " conserva un hueco para " + Testimonies[i] +
                            ". El cambio afecta al sector cuando todos han dejado libre el paso." },
                    new[] { "Conectar el testimonio de " + Testimonies[i] },
                    c =>
                    {
                        if (c != 0)
                            return;
                        Speak("Red de emergencia", new[] { SectorVoices[i] },
                              () =>
                              {
                                  GameState.SetFlag(Support(i));
                                  if (AllSupports)
                                      Mark(Network, "Los tres soportes sostienen la plaza");
                                  else
                                      Mark(Support(i), "Soporte " + Sectors[i]);
                              });
                    });
                break;
            case Act.Transfer:
                Ask("Timo",
                    new[] {
                        "Las tres conexiones se mantienen encendidas. Si compartimos la carga, Nara podrá separarse del pozo y " +
                        "el torno abrirá la bajada. Puedes regresar a la plaza antes de decidir."
                    },
                    new[] { "Confirmar la transferencia a la red" },
                    c =>
                    {
                        if (c == 0)
                            Speak("Nara",
                                  new[] {
                                      "Ya no estoy sosteniendo esto sola. Ahora podemos llegar a quien no nos dejaba cambiarlo."
                                  },
                                  () => Mark(Well, "El pozo queda estable"));
                    });
                break;
            }
        }
        IEnumerator CrossHouse(int step)
        {
            crossing = true;
            cat.Lock(this);
            try
            {
                for (float t = 0; t < 1; t += Time.unscaledDeltaTime / .23f)
                {
                    director.OverlayFade = Mathf.SmoothStep(0, 1, t);
                    yield return null;
                }
                var spot = roomSteps[step];
                cat.Teleport(spot.position, spot.rotation);
                yield return ElBosque.Interaction.TravelArrival.Settle(cat, director, spot, 3f);
                for (float t = 0; t < 1; t += Time.unscaledDeltaTime / .23f)
                {
                    director.OverlayFade = 1 - Mathf.SmoothStep(0, 1, t);
                    yield return null;
                }
            }
            finally
            {
                director.OverlayFade = 0;
                cat.Unlock(this);
                crossing = false;
            }
        }
        IEnumerator EmptyVestibule()
        {
            crossing = true;
            try
            {
                Messages.Show("La salida da a la plaza. Los refugiados dejan despejada la puerta del sótano.");
                var starts = hallRefugees.Select(t => t.position).ToArray();
                for (float t = 0; t < 1; t += Time.deltaTime * .38f)
                {
                    for (int j = 0; j < hallRefugees.Length; j++)
                        hallRefugees[j].position = Vector3.Lerp(starts[j], refugeDoor.position, t);
                    yield return null;
                }
                Mark(HouseEmpty, "La casa comunal queda evacuada");
            }
            finally
            {
                crossing = false;
            }
            if (EchoCanAskToStay)
                HearEchoRequest();
        }
        void HearEchoRequest()
        {
            Speak("Eco de Brumo",
                  new[] { "Déjame quedarme. Todavía puedo clavar esta tabla.",
                          "Tú|Te escucho. Voy a soltar los conductos que tiran de la casa." },
                  () =>
                  {
                      Notebook.NotePlace("La petición del eco de Brumo",
                                         "Cuando salió la última persona, el eco me pidió que lo dejara quedarse. Brumo seguía trabajando en la plaza.");
                      Mark(BrumoStay, "El eco pide permanecer");
                  });
        }
        public void ClearedPipe(int i)
        {
            Mark(Pipe(i), "Conducto de la casa desconectado");
            if (BothPipes)
                Notebook.NotePlace(
                    "El eco de trabajo de Brumo",
                    "Desconecté los dos conductos que incorporaban otra casa. El eco seguía su último trabajo; en la " +
                        "plaza Brumo reparaba la casa de los vivos.");
        }
        void RefreshDefence()
        {
            bool ready = Has(Ready);
            previewBoard.SetActive(Has(Defence) && !ready);
            if (workshopLamp)
                workshopLamp.gameObject.SetActive(Has(Defence) && !ready);
            realBrumo.gameObject.SetActive(BothRoads);
            previewWalker.gameObject.SetActive(Has(Defence) && !Has(Ready));
            evacuationMora.gameObject.SetActive(walkingEscort >= 0);
            bool abrirCasa = Has(BrumoSeen);
            if (abrirCasa && !houseDisplay.GetComponent<InteriorKit>())
            {
                var casa = houseDisplay.transform;
                var kit = InteriorKit.Load(casa, "CasaComunal_v1");
                CasaComunal.Montar(casa.Find("El vestíbulo"), kit);
                CasaComunal.Montar(casa.Find("El sótano"), kit);
            }
            houseDisplay.SetActive(abrirCasa);
            echoFigure.gameObject.SetActive(!BothPipes);
            if (Has(DayFault) && !Has("subbosque_autoridad_distribuida") && !Has(HeartJourney.Restored) &&
                daylight.Current != TimeOfDay.Phase.Night)
                daylight.TransitionTo(TimeOfDay.Phase.Night);
            foreach (var person in hallRefugees)
                person.gameObject.SetActive(!Has(HouseEmpty));
            for (int i = 0; i < 2; i++)
            {
                lamps[i].gameObject.SetActive(ready);
                lampFlames[i].SetActive(Has(Lamp(i)));
                lampThreats[i].gameObject.SetActive(ready && !Has(Lamp(i)));
                escorts[i].gameObject.SetActive(ready && !Has(Moved(i)));
                shelters[i].gameObject.SetActive(Has(Moved(i)));
                enemies[i].gameObject.SetActive(ready && !Has(Safe(i)));
                conduits[i].Draw();
            }
            for (int i = 0; i < 3; i++)
            {
                sectorPosts[i].gameObject.SetActive(BothPipes);
                sectorLights[i].SetActive(Has(Support(i)));
                sectorTraces[i].SetActive(BothPipes && !Has(Support(i)));
            }
        }
        void TickDefence()
        {
            if (!Has(Defence))
                return;
            if (workshopLamp && workshopLamp.gameObject.activeInHierarchy)
            {
                clampAngle = Mathf.MoveTowards(clampAngle, NeedsLampRepair ? CrookedAngle : 0, Time.deltaTime * 98f);
                workshopClamp.localRotation = Quaternion.Euler(0, 0, clampAngle);
                float height = NeedsLampRepair ? .50f + .38f * (.5f + .5f * Mathf.Cos(Time.time * 2f)) : 1;
                workshopGlow.intensity = 3 * height;
                workshopFlame.localScale = new Vector3(1, height, 1);
            }
            if (preview >= 0)
            {
                previewMix += Time.deltaTime * .19f;
                float t = Mathf.PingPong(previewMix, 1);
                previewWalker.position = Vector3.Lerp(previewOrigin, previewRoute[preview].position, t);
                if (previewMix >= 2)
                {
                    preview = -1;
                    previewWalker.position = previewOrigin;
                }
            }
            if (walkingEscort >= 0)
            {
                int i = walkingEscort;
                escortMix += Time.deltaTime * (Upgrade == 0 || Has("ancla/eleccion/valdara.ancla_atajo") ? .36f : .22f);
                escorts[i].position = Vector3.Lerp(escortOrigins[i], escortGoals[i], Mathf.Clamp01(escortMix));
                Vector3 direction = (escortGoals[i] - escortOrigins[i]).normalized;
                evacuationMora.SetPositionAndRotation(escorts[i].position + direction * .82f, Quaternion.LookRotation(direction));
                if (Time.time >= nextFootstep)
                {
                    nextFootstep = Time.time + .41f;
                    GameAudio.PlayAt(SoundKeys.StepWood, escorts[i].position, 0, .6f);
                }
                if (escortMix > .54f && !secondCall)
                {
                    secondCall = true;
                    SayAt(4, escorts[i].position);
                    Messages.Show("Ciro: «Ya veo el refugio».");
                }
                if (escortMix >= 1)
                {
                    walkingEscort = -1;
                    evacuationMora.GetComponent<NpcAnimator>().ClearMoving();
                    Mark(Moved(i), "Los vecinos alcanzan el refugio del puente");
                }
            }
            if (!Has(Ready))
                return;
            for (int i = 0; i < lampThreats.Length; i++)
            {
                if (Has(Lamp(i)))
                    continue;
                var end = lamps[i].position;
                var from = enemies[i].transform.position;
                float t = Mathf.Repeat(Time.time * .35f + i * .37f, 1);
                var p = Vector3.Lerp(from, end, Mathf.SmoothStep(0, 1, t));
                p.y = end.y + .035f;
                lampThreats[i].SetPositionAndRotation(
                    p, Quaternion.Euler(0, Mathf.Atan2(end.x - from.x, end.z - from.z) * Mathf.Rad2Deg, 0));
            }
            if (fight >= 0)
            {
                int i = fight;
                if (enemies[i].IsDisarmed)
                {
                    EndFight();
                    Mark(Safe(i), "La Corteza dejó libre el acceso");
                }
                else if (Vector3.Distance(cat.transform.position, lamps[i].position) > 13)
                {
                    EndFight();
                    enemies[i].ReturnHome();
                }
            }
            else if (director.IsCameraSafe && !Busy && !director.CombatActive && director.Target == CameraDirector.Mode.Iso)
                for (int i = 0; i < 2; i++)
                    if (!Has(Safe(i)) && Vector3.Distance(cat.transform.position, lamps[i].position) < 6)
                    {
                        fight = i;
                        enemies[i].Prepare(cat.transform);
                        enemies[i].Activate();
                        director.CombatActive = true;
                        break;
                    }
            if (InCellar && !BothPipes && Has(HouseEmpty))
            {
                hazardTime += Time.deltaTime;
                if (hazardTime > 3.4f && vulnerableSector < 0)
                {
                    vulnerableSector = Vector3.Distance(cat.transform.position, conduits[0].transform.position) <
                                               Vector3.Distance(cat.transform.position, conduits[1].transform.position)
                                           ? 0
                                           : 1;
                    sectorTime = 0;
                    conduits[vulnerableSector].ShowWarning(true);
                }
                if (vulnerableSector >= 0)
                {
                    sectorTime += Time.deltaTime;
                    if (sectorTime > .95f)
                    {
                        var pipe = conduits[vulnerableSector];
                        if (!Has(Pipe(vulnerableSector)) &&
                            Vector3.Distance(cat.transform.position, pipe.transform.position) < 1.5f)
                            hearts.TakeHit(new Hit { Source = pipe.gameObject, Amount = 1,
                                                     Direction = (cat.transform.position - pipe.transform.position).normalized });
                        pipe.ShowWarning(false);
                        vulnerableSector = -1;
                        hazardTime = 0;
                    }
                }
            }
            else if (vulnerableSector >= 0)
            {
                conduits[vulnerableSector].ShowWarning(false);
                vulnerableSector = -1;
                hazardTime = 0;
            }
        }
        void EndFight()
        {
            fight = -1;
            director.CombatActive = false;
        }
        void RetryDefence()
        {
            if (fight < 0 && !InCellar)
                return;
            if (fight >= 0)
            {
                var enemy = enemies[fight];
                EndFight();
                enemy.ResetToStart();
            }
            hearts.Restore();
            var safe = InCellar ? roomSteps[2] : previewWalker;
            cat.Teleport(safe.position, safe.rotation);
            Messages.Show("Los vecinos esperan bajo techo. Tu reparto y los accesos que ya sostuviste siguen guardados.");
        }
    }
}
