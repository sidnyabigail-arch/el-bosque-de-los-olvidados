using System;
using System.Collections;
using System.Linq;
using ElBosque.Audio;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.Regions.Archive
{
    public sealed class ArchiveExpedition : MonoBehaviour
    {
        public const string Started = "subbosque_descenso_iniciado", HomeGate = "valdara.pozo_hacia_subbosque",
                            Well = "subbosque.desde_pozo";
        public const string ReturnMarked = "subbosque.regreso_fijado", ShortcutOpen = "subbosque.atajo_abierto",
                            ToMarket = "subbosque.atajo_al_mercado", ToTerrace = "subbosque.atajo_a_terraza";
        public const string Door = "subbosque.refugio_abierto", Food = "subbosque.entregas_fechadas",
                            NewWitness = "subbosque.relato_pip_elio";
        public const string Ribbon = "subbosque.cinta_en_soporte", Guiding = "subbosque.escolta_en_marcha",
                            FamilyAtWell = "subbosque.familia_en_retorno";
        public const string Rescued = "subbosque_pip_elio_rescatados", RibbonGiven = "subbosque.cinta_devuelta",
                            RibbonTied = "subbosque.cinta_anudada";
        public const string Emulsion = "subbosque.foto_emulsion", Cut = "subbosque.foto_sin_raiz",
                            Photo = "subbosque.foto_contrastada";
        public const string Evacuation = "subbosque.archivo_evacuacion", Repair = "subbosque.archivo_reparacion",
                            Goodbye = "subbosque.archivo_despedida", Order = "subbosque.orden_retencion";
        public const string Tool = "subbosque.herramienta_reparada", Nara = "subbosque.registro_de_nara",
                            Read = "subbosque.filtro_identificado";
        public const string BrumoRecall = "subbosque.brumo_recuerda_a_pip", MoraRecall = "subbosque.mora_recuerda_a_elio";
        public const string Authority = "subbosque_autoridad_distribuida";
        public static readonly string[] Testimonies = { "testimonio_memoria", "testimonio_cambio", "testimonio_despedida" };
        public static bool Has(string key) => GameState.Reached(key);
        public static bool Evidence(string id) => Notebook.Entries.Any(e => e.Evidence && e.Evidence.Id == id);
        public static string Inserted(int index) => "subbosque.lector." + Testimonies[index];
        public static bool AllPlates => Has(Evacuation) && Has(Repair) && Has(Goodbye);
        public static bool AllSlides => Enumerable.Range(0, 3).All(i => Has(Inserted(i)));
        public static bool BothCrossings => Has(ToMarket) && Has(ToTerrace);
        public static bool RibbonProof => Evidence("cinta_pip") || Has("prueba_cinta_preservada");

        [SerializeField]
        CatMotor cat;
        [SerializeField]
        CameraDirector cameraDirector;
        [SerializeField]
        GameObject stage, villageHome;
        [SerializeField]
        Examinable[] gallery;
        [SerializeField]
        Transform doorLeaf, repeatLayer, pip, elio, ribbonAtLatch, ribbonAtWell, townWrist;
        [SerializeField] Transform loftLanding, cabinLanding;
        public Transform[] EscortSupports => escort;
        public Transform Child => pip;
        public Transform Adult => elio;
        public int EscortStep => step;
        [SerializeField]
        NpcAnimator pipRig, elioRig;
        [SerializeField]
        Transform[] escort;
        [SerializeField]
        int marketStep;
        [SerializeField]
        Transform market, terrace;
        [SerializeField]
        Transform[] reliefs, figures, leaves;
        [SerializeField] Transform photoLayers, toolJaw;
        [SerializeField] Transform[] piecesInReader;
        float layerSpread, fittedTool;
        int showing = -1;
        float since;
        public void Project(ArchiveAction action)
        {
            if (action != ArchiveAction.OldEvacuation && action != ArchiveAction.OldRepair &&
                action != ArchiveAction.OldFarewell)
                return;
            showing = action == ArchiveAction.OldEvacuation ? 0 : action == ArchiveAction.OldRepair ? 1 : 2;
            since = Time.time;
        }
        void AnimateReliefs()
        {
            if (reliefs == null || reliefs.Length != 3)
                return;
            for (int i = 0; i < reliefs.Length; i++)
            {
                float t = Mathf.Clamp01((Time.time - since) / 4);
                bool lit = showing == i && t < 1;
                if (reliefs[i].gameObject.activeSelf != lit)
                    reliefs[i].gameObject.SetActive(lit);
                if (!lit)
                    continue;
                float ease = Mathf.SmoothStep(0, 1, t);
                figures[i].localPosition = i == 1 ? new Vector3(-.065f, .019f * Mathf.Sin(t * Mathf.PI), 0)
                                                  : Vector3.right *Mathf.Lerp(-.14f, .13f, ease);
                leaves[i].localRotation = i == 1 ? Quaternion.Euler(0, 0, Mathf.Lerp(-18, 0, ease))
                                                 : Quaternion.Euler(0, Mathf.Lerp(0, -78, Mathf.Clamp01(t * 3)), 0);
            }
        }
        [SerializeField]
        EvidenceDefinition familyRecord, photoRecord, operations, confrontation, mandate;
        [SerializeField]
        DialogueRunner dialogue;
        [SerializeField]
        DialogueAsset reunion, protectedRecord, temporaryHome;
        [SerializeField] DialogueAsset adjacentRoom, brumoMemory, moraMemory;
        [SerializeField] AudioSource residentVoice;
        public void HearNeighbour()
        {
            if (residentVoice && residentVoice.clip)
            {
                residentVoice.volume = .8f * GameAudio.EffectsVolume;
                residentVoice.Play();
            }
            dialogue.Begin(adjacentRoom, "Voz del cuarto contiguo");
        }
        public void Remember(ArchiveAction action)
        {
            bool brumo = action == ArchiveAction.RememberBrumo;
            dialogue.Begin(brumo ? brumoMemory : moraMemory, brumo ? "Brumo" : "Mora");
        }
        int step;
        float doorTravel;
        Vector3 closedDoor;
        bool waiting, lastFollowing, traversing;
        public bool Waiting => waiting;
        public bool Crossing => traversing;
        public string EscortPrompt => Has(FamilyAtWell) ? "Esperar en el umbral de regreso"
                                      : waiting         ? "Continuar con Pip y Elio"
                                                        : "Pedir a la familia que espere";

        IEnumerator Start()
        {
            yield return null;
            if (gameObject.scene.name == "Valdara")
            {
                if (villageHome)
                    villageHome.SetActive(Has(Rescued));
                if (townWrist) townWrist.gameObject.SetActive(Has(RibbonGiven));
                yield break;
            }
            bool active = Has(Started);
            stage.SetActive(active);
            foreach (var exhibit in gallery)
                if (exhibit)
                    exhibit.enabled = !active;
            if (!active)
            {
                enabled = false;
                yield break;
            }
            closedDoor = doorLeaf.localPosition;
            pip.gameObject.SetActive(Has(Door) && !Has(Rescued));
            elio.gameObject.SetActive(Has(Door) && !Has(Rescued));
            doorTravel = Has(Door) ? 1 : 0;
            step = Mathf.Clamp((int)GameState.GetValue("subbosque/escolta_paso", 0), 0, escort.Length - 1);
            SnapActors(step);
            waiting = GameState.GetValue("subbosque/escolta_espera", 0) > 0;
            Refresh();
        }

        public static string Objective =>
            !Has(ReturnMarked) ? "¿Dónde vuelven a encontrarse las marcas del pozo y la luz del mercado?"
            : !BothCrossings   ? "Abre el umbral del mercado y prueba sus dos sentidos antes de entrar al refugio."
            : !Has(Door)       ? "¿Coinciden la cinta de Pip y el trazado del molino con el soporte de la galería oriental?"
            : !Has(Food) || !Has(NewWitness)
                ? "Contrasta las entregas recientes y lo que vivieron Pip y Elio con la cinta de la primera noche."
            : !Has(Ribbon)  ? "Coloca la cinta en el soporte de salida y acompaña a la familia."
            : !Has(Rescued) ? "Guía a la familia por la galería segura, el atajo del mercado y la señal del pozo."
            : !Has(Photo)   ? "Compara la fotografía que pulsa con la raíz con la foto de Alma y Nara."
            : !Has(Order) ? "¿Qué hacía antes el guardián? Tres placas antiguas y una orden reciente conservan los cambios."
            : !Has(Nara)  ? "¿Qué falló cuando Nara alcanzó la barrera? Su herramienta espera en el taller."
            : !Has(Authority) ? "Lleva Memoria, Cambio y Despedida al lector y contrasta la orden de la comunidad."
                              : "Vuelve al pozo para asistir a la asamblea de Valdara.";
        public void Mark(string flag, string text)
        {
            GameState.SetFlag(flag);
            Messages.Show(text);
            Refresh();
        }
        public void SpeakAtHome() => dialogue.Begin(temporaryHome, "Elio");
        public void ChangeFloor(bool up)
        {
            Transform destination = up ? loftLanding : cabinLanding;
            if (!destination || traversing) return;
            StartCoroutine(ReachLoft(destination));
        }
        IEnumerator ReachLoft(Transform destination)
        {
            traversing = true;
            try { yield return TravelArrival.Cross(cat, cameraDirector, destination, this); }
            finally { traversing = false; }
        }
        void Refresh()
        {
            if (gameObject.scene.name == "Subbosque")
                Notebook.SetObjective(Objective);
        }

        public void CloseRead(ArchiveAction action)
        {
            if (action == ArchiveAction.Records)
            {
                Notebook.NotePlace("Entregas recientes del refugio", "Las firmas y fechas en las entregas de agua y aceite son posteriores a la primera noche. La cinta sitúa a Pip en Valdara; estos registros documentan a los vivos en la galería.");
                Mark(Food, "El envoltorio, la fecha reciente y las firmas quedaron en el cuaderno.");
            }
            if (action == ArchiveAction.Emulsion)
            {
                Notebook.NotePlace("Emulsión alimentada por la raíz", "En la casa archivada el contorno del gato pulsa en la capa más reciente del papel.");
                Mark(Emulsion, "El ritmo de la emulsión coincide con el de la raíz. La foto exterior mantiene su imagen.");
            }
            if (action == ArchiveAction.Photo)
            {
                Notebook.Record(photoRecord, "Emulsión desconectada, fotografía exterior y anotación de la ceremonia");
                Mark(Photo, "Las capas muestran que la imagen fue actualizada después de tu registro.");
            }
            if (action is ArchiveAction.OldEvacuation or ArchiveAction.OldRepair or ArchiveAction.OldFarewell)
            {
                int i = action == ArchiveAction.OldEvacuation ? 0 : action == ArchiveAction.OldRepair ? 1 : 2;
                Notebook.NotePlace(new[] { "Placa de la evacuación", "Placa de la reparación", "Placa de la despedida" }[i],
                                   new[] { "El guardián abrió el paso al refugio.", "El guardián sostuvo el arco mientras los vecinos lo reparaban.", "La familia obtuvo permiso para marcharse." }[i]);
                Mark(new[] { Evacuation, Repair, Goodbye }[i],
                     new[] {
                         "Se oyen los pasos del traslado. El relieve marca la salida del refugio.",
                             "La escena muestra el arco sostenido mientras los vecinos lo reparan.",
                             "La familia cruza el umbral y la orden antigua permite su salida."
                     }[i]);
            }
            if (action == ArchiveAction.Order)
            {
                Notebook.Record(operations, "Tres relieves históricos y la orden posterior sellada en el archivo");
                Mark(Order, "La orden reciente sustituye el permiso de salida por retención y corrección.");
            }
            if (action == ArchiveAction.Filter)
                Mark(Read, "La orden de emergencia seguía activa. El filtro ocultaba al árbol los testimonios de la aldea.");
        }
        public void TellFamily()
        {
            dialogue.Begin(reunion, "Pip");
        }
        public void NaraRecording()
        {
            dialogue.Begin(protectedRecord, "Nara");
        }
        public void SealMandate()
        {
            Notebook.Record(mandate, "Lector de los tres testimonios y red comunitaria sostenida");
            Mark(Authority,
                 "El lector espera la decisión de las comunidades. Podemos llevar la lectura a la asamblea de Valdara.");
        }
        public void EndRescue(bool give)
        {
            GameState.SetFlag(give ? RibbonGiven : RibbonTied);
            Notebook.Record(familyRecord, "Cinta de la primera noche, entregas del refugio y relato de Pip y Elio");
            Mark(Rescued, give ? "Pip recibe su cinta. Elio espera junto a él para volver al refugio de viajeros."
                               : "Pip anuda la cinta en el poste. Elio se reúne con él para volver al refugio de viajeros.");
        }
        public void ToggleWait()
        {
            waiting = !waiting;
            GameState.SetValue("subbosque/escolta_espera", waiting ? 1 : 0);
            Messages.Show(waiting ? "Elio se queda con Pip en la losa segura. Puedes volver y pedirles continuar."
                                  : "Pip y Elio se preparan para seguir contigo.");
        }
        Vector3 Position(int i, bool child) => escort[i].position + escort[i].right * (child ? -.20f : .20f);
        void SnapActors(int i)
        {
            pip.SetPositionAndRotation(Position(i, true), escort[i].rotation);
            elio.SetPositionAndRotation(Position(i, false), escort[i].rotation);
        }
        bool Move(Transform actor, NpcAnimator rig, Vector3 toward)
        {
            Vector3 delta = toward - actor.position;
            if (delta.sqrMagnitude < .008f)
                return true;
            Vector3 flat = Vector3.ProjectOnPlane(delta, Vector3.up);
            if (flat.sqrMagnitude > .0001f)
                actor.rotation =
                    Quaternion.RotateTowards(actor.rotation, Quaternion.LookRotation(flat), Time.deltaTime * 230);
            actor.position =
                Vector3.MoveTowards(actor.position, toward, (rig ? rig.LimitSpeed(1.8f) : 1.8f) * Time.deltaTime);
            return false;
        }
        public void Cross(bool towardMarket)
        {
            if (!traversing)
                StartCoroutine(CrossArchive(towardMarket));
        }
        IEnumerator CrossArchive(bool toMarket)
        {
            traversing = true;
            cat.Lock(this);
            try
            {
                for (float t = 0; t < .22f; t += Time.unscaledDeltaTime)
                {
                    cameraDirector.OverlayFade = Mathf.SmoothStep(0, 1, t / .22f);
                    yield return null;
                }
                Transform arrival = toMarket ? market : terrace;
                cat.Teleport(arrival.position, arrival.rotation);
                yield return TravelArrival.Settle(cat, cameraDirector, arrival);
                if (toMarket && Has(Ribbon) && !waiting && step == marketStep - 1)
                {
                    step = marketStep;
                    SnapActors(step);
                    GameState.SetValue("subbosque/escolta_paso", step);
                }
                Mark(toMarket ? ToMarket : ToTerrace, toMarket ? "Has salido junto a la luz del mercado."
                                                               : "Al otro lado reconoces el mismo signo de retorno.");
                for (float t = 0; t < .22f; t += Time.unscaledDeltaTime)
                {
                    cameraDirector.OverlayFade = 1 - Mathf.SmoothStep(0, 1, t / .22f);
                    yield return null;
                }
            }
            finally
            {
                cat.Unlock(this);
                cameraDirector.OverlayFade = 0;
                traversing = false;
            }
        }
        void Update()
        {
            if (!stage || !stage.activeSelf || !pip || Time.timeScale == 0)
                return;
            AnimateReliefs();
            if (ribbonAtLatch) ribbonAtLatch.gameObject.SetActive(Has(Ribbon) && !Has(Rescued));
            if (ribbonAtWell) ribbonAtWell.gameObject.SetActive(Has(RibbonTied));
            if (Has(NewWitness) && !Has("subbosque.relato_anotado"))
            {
                GameState.SetFlag("subbosque.relato_anotado");
                Notebook.NotePlace(
                    "Relato del refugio",
                    "Pip y Elio recuerdan una llegada y una entrega recientes, posteriores a la primera noche.");
                Refresh();
            }
            if (Has(Nara) && !Notebook.Has(confrontation))
            {
                Notebook.Record(confrontation, "Registro protegido reparado en el taller de Nara");
                Refresh();
            }
            doorTravel = Mathf.MoveTowards(doorTravel, Has(Door) ? 1 : 0, Time.deltaTime * 1.3f);
            doorLeaf.localPosition = closedDoor + Vector3.right * Mathf.SmoothStep(0, 1.0f, doorTravel);
            if (repeatLayer)
            {
                bool connected=!Has(Cut);
                repeatLayer.gameObject.SetActive(connected);
                if (connected) repeatLayer.localScale=Vector3.one*(1+.08f*Mathf.Sin(Time.time*2.4f));
                layerSpread=Mathf.MoveTowards(layerSpread,connected?0:1,Time.deltaTime*1.5f);
                photoLayers.localPosition=Vector3.right*Mathf.SmoothStep(0,.18f,layerSpread);
            }
            if (pip.gameObject.activeSelf != (Has(Door) && !Has(Rescued)))
            {
                pip.gameObject.SetActive(Has(Door) && !Has(Rescued));
                elio.gameObject.SetActive(Has(Door) && !Has(Rescued));
            }
            if (toolJaw)
            {
                fittedTool=Mathf.MoveTowards(fittedTool,Has(Tool)?1:0,Time.deltaTime*1.4f);
                toolJaw.localPosition=Vector3.Lerp(new Vector3(.22f,.69f,-.11f),new Vector3(.045f,.75f,-.04f),Mathf.SmoothStep(0,1,fittedTool));
                toolJaw.localRotation=Quaternion.Euler(0,Mathf.Lerp(-36,0,fittedTool),0);
            }
            for (int i=0;i<piecesInReader.Length;i++)
            {
                bool inserted=Has(Inserted(i));
                if(piecesInReader[i].gameObject.activeSelf!=inserted) piecesInReader[i].gameObject.SetActive(inserted);
            }
            bool canWalk = Has(Ribbon) && !Has(FamilyAtWell) && !waiting && !dialogue.IsRunning && !traversing &&
                           step + 1 < escort.Length && step + 1 != marketStep;
            bool close = Vector3.Distance(cat.transform.position, pip.position) < 4.4f &&
                         Vector3.Distance(cat.transform.position, elio.position) < 4.4f;
            bool follow = canWalk && close;
            if (follow)
            {
                bool a = Move(pip, pipRig, Position(step + 1, true)), b = Move(elio, elioRig, Position(step + 1, false));
                if (a && b)
                {
                    step++;
                    GameState.SetValue("subbosque/escolta_paso", step);
                    if (step == marketStep - 1)
                        Messages.Show("Pip y Elio esperan a tu lado. Cruza con ellos por el atajo hacia el mercado.");
                    if (step == escort.Length - 1)
                        Mark(FamilyAtWell, "Estamos junto al pozo. Pip mira la cinta antes de volver.");
                }
            }
            if (lastFollowing && !follow && canWalk && !close)
                Messages.Show("La familia espera donde os separasteis. Acércate para continuar.");
            lastFollowing = follow;
            pipRig?.SetMoving(follow);
            elioRig?.SetMoving(follow);
        }
    }
}
