#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Resonance;
using ElBosque.UI;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace ElBosque.DevTools
{
    /// <summary>Partida situada en la entrega del recibo. Desde allí los trayectos, diálogos y objetos se manejan con mando.</summary>
    public sealed class MemoriaCompartidaTest : RecorridoConMandoTest
    {
        static string folder;
        static bool segundaRuta, terminarEnBiblioteca, continuarEnPatio;
        protected override string OutputFolder => folder;
        readonly HashSet<string> indicaciones = new HashSet<string>();
        protected override string Title => "La plaza y la decisión de Lira";

        public static void Run(string output, bool alternativa = false, bool hastaCeremonia = false, bool desdePartida = false)
        {
            folder = output;
            continuarEnPatio = desdePartida;
            segundaRuta = alternativa;
            terminarEnBiblioteca = hastaCeremonia;
            Directory.CreateDirectory(folder);
            Launch<MemoriaCompartidaTest>();
        }

        protected override IEnumerator AvisoDeAcceso(IInteractable target)
        {
            if(!(target is WitnessInspection witness) || !Same(Interactor.Current,target)
                || Interactor.CurrentAvailability!=Availability.Blocked || !indicaciones.Add(witness.PersistentId)) yield break;
            string reason=Interactor.BlockedReason;
            var hint=FindAnyObjectByType<HudView>().Root.Q<Label>("promptReason");
            // Travel conserva el stick entre pasos. Soltarlo al enfocar el mueble evita
            // que el gato siga de largo mientras el plano de conversación devuelve el HUD.
            yield return Hold(Vector2.zero,.06f);
            yield return WaitFor(()=>!Cutscene.AnyPlaying,2f);
            yield return WaitFor(()=>hint!=null && !hint.ClassListContains("hidden") && hint.text==reason,.6f);
            if(hint==null||hint.ClassListContains("hidden")||hint.text!=reason)
                Log("Durante el aviso: foco "+Describe(Interactor.Current)+" · "+Interactor.CurrentAvailability+
                    " · HUD "+PromptText()+" · motivo visible "+hint?.text+" · plano "+Cutscene.AnyPlaying+
                    " · entrada "+Reader.Context+" · posición "+Motor.transform.position);
            Check(hint!=null && !hint.ClassListContains("hidden") && hint.text==reason && !string.IsNullOrWhiteSpace(reason),
                  "Si falta rodear la mesa, el HUD explica el acceso desde aquí · "+reason);
        }

        IEnumerator Compare(string witness,string title,string clue,string choice, bool exerciseError=false)
        {
            var stationId="valdara.testigos."+title;
            var witnessFlag="plaza_voz_"+witness.ToLowerInvariant();
            var proofFlag="plaza_prueba_"+witness.ToLowerInvariant();
            spoken.Clear();
            yield return Use(Npc("Testigo_"+witness));
            if(blocked)yield break;
            yield return Lines();
            if(!Check(GameState.Reached(witnessFlag),"Testimonio de "+witness+" oído antes del cotejo")){blocked=true;yield break;}
            Check(string.Join(" ",spoken).ToLowerInvariant().Contains(clue),
                  "El testigo da una pista reconocible antes de examinar su objeto · "+clue);
            var objeto=Spot(stationId) as WitnessInspection;
            if(title=="mapa" && !Check(objeto && Motor.IsSpaceFree(objeto.ActorPosition),
                "Hay sitio ante el mapa de Mora tras escuchar su testimonio")){blocked=true;yield break;}
            yield return Use(objeto);
            if(blocked)yield break;
            yield return WaitFor(()=>director.ActiveInspection==objeto && Inspecting,3);
            if(!Check(director.ActiveInspection==objeto && Inspecting,"Inspección del objeto de "+witness+" · "+objeto.Title)){blocked=true;yield break;}
            if(exerciseError)
            {
                yield return Photo("02-comparar-"+title);
                yield return Press(GamepadButton.South);
                Check(!GameState.Reached(proofFlag) && Inspecting,"Una comparación equivocada permite volver a examinar la prueba");
                yield return Press(GamepadButton.East);
                yield return WaitFor(()=>!director.ActiveInspection && Reader.IsGameplay,4);
                Check(!GameState.Reached(proofFlag) && GameState.Reached(witnessFlag),"Cancelar conserva lo que dijo el testigo");
                yield return Use(Spot(stationId));
                if(blocked)yield break;
                yield return WaitFor(()=>Inspecting,4);
            }
            var hud = FindAnyObjectByType<HudView>().Root;
            var controls = hud.Q<Label>("bookControls");
            string Etiqueta()
            {
                var text=controls?.text??"";
                int startOfControls=text.IndexOf("   ·   ←",System.StringComparison.Ordinal);
                return startOfControls<0 ? "" : text.Substring(0,startOfControls).Trim();
            }
            string initial=title=="cierre"?"Anverso":title=="mapa"?"Muela del molino":"Aceite · rueda";
            yield return WaitFor(()=>Etiqueta()==initial,1.2f);
            Check(Etiqueta()==initial,"La inspección comienza señalando la primera opción · "+Etiqueta());
            var piece = Spot(stationId).GetComponentsInChildren<Transform>().FirstOrDefault(part=>part.name=="Señalador de cobre" || part.name=="Cierre giratorio");
            Vector3 initialPosition = piece ? piece.position : Vector3.zero;
            Quaternion initialRotation = piece ? piece.rotation : Quaternion.identity;
            Check(controls != null && !controls.ClassListContains("hidden") && controls.text.Contains("Señalar") && controls.text.Contains("Volver"),
                "El mando muestra cómo girar o seleccionar y cómo volver");
            for(int i=0; i<3 && controls!=null && Etiqueta()!=choice; i++)
            { yield return Press(GamepadButton.DpadRight); yield return Wait(.20f); }
            if (!Check(controls!=null && Etiqueta()==choice,
                "Se puede elegir a partir de la pista y del rótulo visible · "+(controls?.text??"sin rótulo"))) {blocked=true;yield break;}
            bool colocada=piece && (title=="cierre"
                ? Mathf.Abs(Mathf.DeltaAngle(piece.localEulerAngles.y,180f))<3
                : Mathf.Abs(piece.localPosition.x)<.02f);
            Check(colocada && (Vector3.Distance(initialPosition,piece.position)>.06f || Quaternion.Angle(initialRotation,piece.rotation)>30f),
                "La selección física coincide con la opción visible · "+(title=="cierre"?"reverso del herraje":"marca central del tablero"));
            yield return Photo("02-seleccion-"+title);
            yield return Press(GamepadButton.South);
            yield return WaitFor(()=>!director.ActiveInspection && Reader.IsGameplay,4);
            if(!Check(GameState.Reached(proofFlag),"Objeto y testimonio de "+witness+" contrastados"))blocked=true;
        }

        static bool SolarSinCasa()
        {
            var sector=GameObject.Find("Mundo/Sector de Pip")?.GetComponent<SectorVariant>();
            if (!sector || !sector.IsAffected || NightSequence.Current!=NightSequence.Step.Dawn) return false;
            var casa=sector.transform.Find("Casa de Pip");
            var explanada=sector.transform.Find("Explanada");
            return casa && !casa.gameObject.activeInHierarchy && explanada && explanada.gameObject.activeInHierarchy;
        }

        void PreparePriorChapter()
        {
            // Solo hitos anteriores a C04.03. La entrega del recibo, los testimonios y la decisión se juegan.
            foreach(string flag in new[]{"bienvenida_valdara","llegada_plaza","mora_entrada","brumo_conocido","prueba_cinta_preservada",
                "amanecer","brumo_mapa","pip_desplazado","molino_restaurado","lira_espera","lira_placa","biblioteca_cotejada",
                "biblioteca_concluida","registro_refugios"})
                GameState.SetFlag(flag);
            foreach(var film in FindObjectsByType<Cutscene>(FindObjectsInactive.Include))
                if(film.PlayWhen=="bienvenida_valdara" || film.PlayWhen=="prueba_cinta_preservada")film.Resolve();
            GameState.SetValue("noche/paso",(int)NightSequence.Step.Dawn);
            GameState.TryConsume("valdara.encuentro_noche");
            GameState.TryConsume("valdara.molino.puerta");
            GameState.TryConsume("valdara.molino.copia_placa");
            var catalog=Resources.FindObjectsOfTypeAll<GameDatabase>().First(x=>x.FindEvidence("envio_refugio"));
            Notebook.Record(catalog.FindEvidence("cinta_pip"),"Caja de testigos de Brumo");
            Notebook.Record(catalog.FindEvidence("envio_refugio"),"Caja de testigos de Lira");
            var ribbon=Resources.FindObjectsOfTypeAll<ItemDefinition>().FirstOrDefault(x=>x.Id=="cinta");
            if(ribbon && Inventory.Count(ribbon)==0) Inventory.Add(ribbon,1);
            GameSettings.SetShowObjective(true);
        }

        bool OneWitness(string name, Vector3 near)
        {
            var residents = FindObjectsByType<Talker>().Where(t=>t.enabled && t.DisplayName==name && t.Conversation).ToArray();
            var companion = name=="Brumo" ? GameObject.Find("Brumo junto al atril") : null;
            var positions = residents.Select(t=>t.transform.position).ToList();
            if (companion && companion.GetComponentInChildren<Animator>()) positions.Add(companion.transform.position);
            return Check(positions.Count==1 && Vector3.Distance(positions[0],near)<12,
                $"{name} en un solo puesto · "+string.Join(", ",positions.Select(point=>point.ToString())));
        }

        IEnumerator VerCortoDelSolar(bool omitir)
        {
            var vision = FindObjectsByType<Cutscene>(FindObjectsInactive.Exclude)
                .FirstOrDefault(f => f.PersistentId == PlazaTestigos.HouseFilm);
            if (!Check(vision && vision.IsPlaying && Motor.IsLocked, "La mesa inicia el corto del solar al reunir las tres marcas"))
            { blocked = true; yield break; }
            var overlay = FindAnyObjectByType<HudView>().Root.Q("corto");
            var casa = GameObject.Find("Contorno de la casa de Pip");
            yield return WaitFor(() => vision.CurrentTime >= 1f, 3f);
            bool EnPlano(LineRenderer line)
            {
                for (int i=0; i<line.positionCount; i++)
                {
                    var screen = View.WorldToViewportPoint(line.transform.TransformPoint(line.GetPosition(i)));
                    if (screen.z <= 0 || screen.x < .05f || screen.x > .95f || screen.y < .12f || screen.y > .88f) return false;
                }
                return true;
            }
            var trazos=casa.GetComponentsInChildren<LineRenderer>();
            Check(trazos.Any(l=>l.name=="Cumbrera") && trazos.Any(l=>l.name=="Puerta cerrada") &&
                  trazos.Any(l=>l.name=="Marco de la ventana") && trazos.All(EnPlano),
                  "El tejado, la ventana y la puerta entran completos en el plano del solar");
            var ventana = trazos.First(l => l.name == "Marco de la ventana");
            var puerta = trazos.First(l => l.name == "Puerta cerrada");
            Check(trazos.First(l => l.name == "Cumbrera").enabled &&
                  ventana.enabled == GameSettings.ReducedMotion && puerta.enabled == GameSettings.ReducedMotion,
                  "El tejado entra con Mora; movimiento reducido presenta el dibujo completo");
            if (omitir)
            {
                yield return Press(GamepadButton.East);
                yield return WaitFor(() => !vision.IsPlaying, 2f);
                Check(!vision.IsPlaying, "Cancelar omite el corto antes del segundo subtítulo");
            }
            else
            {
                foreach (var line in vision.Steps.Where(s => s.kind == CutsceneStepKind.Line))
                {
                    bool Visible() => overlay != null && overlay.Query<Label>().ToList().Any(l => l.text == line.text && l.resolvedStyle.display == DisplayStyle.Flex)
                        && overlay.Query<Label>().ToList().Any(l => l.text == line.speaker);
                    yield return WaitFor(Visible, 6f);
                    if (!Check(Visible(), line.speaker + " · " + line.text)) { blocked = true; yield break; }
                    if (line.speaker == "Brumo" && !GameSettings.ReducedMotion)
                    {
                        yield return Wait(.3f);
                        Check(ventana.enabled && !puerta.enabled, "Brumo dibuja la ventana antes de que Lira recuerde la puerta");
                    }
                }
                yield return WaitFor(() => !vision.IsPlaying, 9f);
            }
            yield return Frames(1);
            Check(trazos.All(line => line.enabled), "El solar conserva todos los trazos durante el paseo");
            Check(vision.HasPlayed && !vision.IsPlaying && Reader.IsGameplay && !Motor.IsLocked,
                  "El corto devuelve la cámara y el mando junto al solar");
        }

        protected override IEnumerator Checks()
        {
            Bind();
            if (!continuarEnPatio)
            {
                var cobertizo = FindAnyObjectByType<ObjetoAusenteCorto>();
                var bloqueo = cobertizo ? cobertizo.GetComponentsInChildren<BoxCollider>().FirstOrDefault(c=>c.name=="Cobertizo (bloqueo)") : null;
                if (!Check(bloqueo && bloqueo.enabled,"El cobertizo del este tiene colisión antes del primer anochecer")) yield break;
                PreparePriorChapter();
                yield return Frames(8);
                var arranque = Npc("Mora_Placa");
                if (!arranque) { Stop("Falta Mora en el patio antes de la entrega"); yield break; }
                Teleport(arranque.transform.position+Vector3.left*.85f,90);
                yield return Reload("Punto inicial de C04.02 tras la primera noche, antes de la entrega");
                if (blocked) yield break;
                cobertizo = FindAnyObjectByType<ObjetoAusenteCorto>();
                bloqueo = cobertizo ? cobertizo.GetComponentsInChildren<BoxCollider>(true).FirstOrDefault(c=>c.name=="Cobertizo (bloqueo)") : null;
                if (!Check(bloqueo && !bloqueo.enabled && !GameState.HasFlag(ObjetoAusenteCorto.EvidenceFlag) &&
                    !Notebook.Places.Any(p=>p.Name=="Este de Valdara" && p.Note.Contains("cobertizo")),
                    "Al cargar el amanecer sin ver el cobertizo, desaparece su colisión sin añadir una pista al cuaderno")) yield break;
            }
            var patio = Npc("Mora_Placa");
            if (!Check(patio && Flat(Motor.transform.position-patio.transform.position).magnitude < 5f &&
                       Notebook.Entries.Any(e=>e.Evidence.Id=="envio_refugio"),
                       "El gato está en el patio de Mora con el recibo del refugio")) yield break;
            if(!Check(SolarSinCasa(),"El solar está en su variante de amanecer, sin la casa física de Pip")) yield break;
            Vector3 puestoPatio=patio.transform.position;
            yield return Wait(.65f);
            Log("La entrega comienza en el patio de Mora.");
            if(!Check(!GameState.Reached("refugio_entregado") && !GameState.Reached("memoria_compartida") &&
                !GameState.Reached("protagonista_registrado"),"La entrega y ambas misiones están por jugar"))yield break;
            yield return Use(patio); if(blocked)yield break;
            yield return Lines();
            Check(GameState.Reached("refugio_entregado") && !FindAnyObjectByType<EndCardView>().IsOpen,
                "Mora recibe el recibo y se puede salir hacia la plaza sin pantalla final");
            yield return WaitFor(()=>Reader.IsGameplay && !Cutscene.AnyPlaying && !Cinematics.Playing &&
                Objective().ToLowerInvariant().Contains("plaza"),3);
            Check(Objective().ToLowerInvariant().Contains("plaza"),"La guía conduce desde el patio a la plaza · "+Objective());
            yield return WaitFor(()=>!patio || Vector3.Distance(puestoPatio,patio.transform.position)>1f,5);
            Check(patio && Vector3.Distance(puestoPatio,patio.transform.position)>1f,
                "Mora ha caminado más de un metro desde donde entregamos el recibo");
            yield return Photo("01-mora-sale-del-patio");

            yield return Route("Patio, puente de piedra y borde oriental de la plaza",
                P(-16.6f,50),P(-14,52.4f),P(-10,53.8f),P(-4,54.2f),P(3,53.6f),P(6,52.4f),P(11,48.3f),
                P(14,45.6f),P(18.2f,45.6f),P(22.4f,45.6f),P(23.6f,44.2f),P(24.6f,41),P(24.8f,36),P(24.2f,30),
                P(21.5f,24.6f),P(16.8f,22),P(13.4f,16.8f),P(10,11),P(6.3f,6.6f),P(7,1),P(9,-.8f),P(14,-2.2f),P(18.5f,-3.2f),P(23,-3.4f));
            if(blocked)yield break;
            var tray=Spot("valdara.testigos.cinta");
            yield return Use(tray); if(blocked)yield break;
            Check(GameState.Reached("plaza_cinta_expuesta"),"La cinta y el recibo abren el contraste");
            yield return WaitFor(()=>Npc("Testigo_Mora") && Npc("Testigo_Brumo") && Npc("Testigo_Lira"),35);
            Check(GameState.Reached("plaza_mora_llego") && Npc("Testigo_Mora"),"Mora ha llegado al solar con su propio diálogo");
            int enLlegada=FindObjectsByType<Talker>().Count(t=>t.enabled && t.DisplayName=="Mora" && t.Conversation);
            Log("Instantes de llegada, Mora presente en "+enLlegada+" puesto(s) en el primer cuadro");
            yield return null;
            OneWitness("Mora",tray.transform.position);
            OneWitness("Brumo",tray.transform.position);
            OneWitness("Lira",tray.transform.position);
            yield return Photo("02-testigos-en-el-solar");
            var mora=("Mora","mapa","farol","Paso del farol");
            var brumo=("Brumo","cierre","por detrás","Reverso de la bisagra");
            var lira=("Lira","paquete","harina y sal","Harina y sal · casa");
            var order=segundaRuta ? new[]{mora,brumo,lira} : new[]{brumo,lira,mora};
            for(int i=0;i<order.Length;i++)
            {
                var (who,title,clue,choice)=order[i];
                yield return Compare(who,title,clue,choice,i==0);
                if(blocked) yield break;
                if(i!=0) continue;
                yield return Reload("Primer testimonio, "+title+" contrastado");
                if(blocked) yield break;
                Check(order.All(w=>GameState.Reached("plaza_prueba_"+w.Item1.ToLowerInvariant())==(w.Item1==who))
                    && !GameState.Reached("memoria_compartida"),
                    "Recargar tras comenzar por "+who+" respeta la primera prueba y deja dos testimonios pendientes");
            }
            tray=Spot("valdara.testigos.cinta");
            yield return Use(tray); if(blocked)yield break;
            yield return VerCortoDelSolar(segundaRuta);
            if (blocked) yield break;
            yield return WaitFor(()=>GameObject.Find("Contorno de la casa de Pip"),2f);
            var outline=GameObject.Find("Contorno de la casa de Pip");
            bool drawn=outline && outline.GetComponentsInChildren<LineRenderer>().Any(r=>r.enabled && r.positionCount>1);
            Check(drawn && Reader.IsGameplay && !Motor.IsLocked,"El contorno dibujado deja el mando al jugador");
            if(!drawn){ yield return Photo("error-contorno"); yield break; }
            float time=Time.time;
            Vector3 before=Motor.transform.position;
            float side=before.x>=tray.transform.position.x ? 1 : -1;
            yield return Travel(tray.transform.position+P(side*1.3f,1.05f),.32f);
            if(blocked) yield break;
            yield return Travel(outline.transform.position+Vector3.back*1.7f,.32f);
            if(blocked) yield break;
            Check(Flat(Motor.transform.position-before).magnitude>1f && Reader.IsGameplay && outline.activeInHierarchy,
                "El gato rodea la mesa y llega caminando al umbral mientras la casa es visible");
            yield return Wait(.43f);
            Check(SolarSinCasa(),"Durante la aparición solo se dibuja el contorno sobre la explanada");
            yield return Photo("03-casa-de-pip");
            Check(!outline.GetComponentsInChildren<Collider>().Any(c=>c.enabled && !c.isTrigger),"El contorno carece de paso o colisión nuevos");
            if (segundaRuta)
            {
                yield return Reload("Paseo por el contorno de la casa de Pip");
                if (blocked) yield break;
                Check(GameState.IsConsumed(PlazaTestigos.HouseFilm) && !Cutscene.AnyPlaying && !PlazaTestigos.VisionVisible &&
                      !GameObject.Find("Contorno de la casa de Pip") && Notebook.Places.Count(p=>p.Name=="Solar de Pip")==1,
                      "Cargar durante el paseo conserva la memoria sin repetir el corto ni duplicar el apunte");
            }
            yield return WaitFor(()=>GameState.Reached("memoria_compartida"),14);
            yield return Frames(3);
            if(!Check(GameState.Reached("memoria_compartida") && (!outline || !outline.activeInHierarchy),
                "La casa se desvanece y queda la restauración colectiva · "+(Time.time-time).ToString("F2")+" s observados"))yield break;
            Check(GameState.Reached("arraigos_comunitarios") && !GameState.Reached("red_arraigos_compartidos"),
                  "Los tres testimonios permiten preparar arraigos; el vínculo con la red aún espera al gato");
            yield return WaitFor(()=>Reader.IsGameplay && Objective().Contains("Lira") && Notebook.Objective.Contains("puente"),3);
            Check(Objective().Contains("Lira") && Notebook.Objective.Contains("puente"),
                  "Al desvanecerse la casa, la guía nombra a Lira y el cuaderno guarda el puente del árbol · "+Objective()+" · "+Notebook.Objective);
            yield return Route("Solar de Pip, puente de la biblioteca y escalera del árbol",
                P(23,-3.4f),P(18.5f,-3.2f),P(14,-2.2f),P(9,-.8f),P(7,1),P(6.3f,6.6f),P(3.7f,7),P(0,7),
                P(-6.3f,6.6f),P(-9.6f,12),P(-12.6f,17.5f),P(-14.6f,23),P(-18.2f,25.1f),P(-22.6f,26.4f),
                P(-26.4f,27.2f),P(-30,29),P(-33.2f,30.7f),P(-37,31.4f),P(-41.5f,33.2f),
                P(-44.72f,35.28f),P(-42.81f,37.19f),P(-41.58f,38.42f));
            if(blocked)yield break;
            yield return Photo("04-entrada-de-la-biblioteca");
            yield return EnterLibrary();if(blocked)yield break;
            yield return Ritual();
        }

        IEnumerator EnterLibrary()
        {
            yield return Use(Spot("valdara.biblioteca.entrada")); if(blocked)yield break;
            yield return WaitFor(()=>director.Zone && director.Zone.ZoneId=="valdara.biblioteca.archivo" && !Motor.IsLocked,6);
            if(!Check(director.Target==CameraDirector.Mode.Ter && !Motor.IsLocked,"La puerta del árbol devuelve exploración en TER"))blocked=true;
        }

        IEnumerator Ritual()
        {
            var lira=Npc("Lira_DosCopias");
            if(!lira){Stop("Lira no está de vuelta en la biblioteca");yield break;}
            OneWitness("Lira",lira.transform.position);OneWitness("Brumo",lira.transform.position);
            yield return Use(lira);if(blocked)yield break;
            yield return Choose("registro_precio");if(blocked)yield break;
            yield return Lines();
            Check(talk.ShowingChoices && !GameState.Reached("protagonista_registrado"),"Se puede preguntar por el precio y seguir eligiendo");
            yield return Choose("registro_testigos");if(blocked)yield break;
            yield return Lines();
            Check(talk.CanLeave,"El menú ofrece una salida explícita antes de preparar");
            yield return Press(GamepadButton.East);yield return Wait(.25f);
            Check(!talk.IsRunning && !GameState.Reached("ceremonia_preparada") && !GameState.Reached("protagonista_registrado"),"Posponer la propuesta devuelve el mando");
            yield return Use(Spot("valdara.biblioteca.salida"));if(blocked)yield break;
            yield return WaitFor(()=>Motor.transform.position.y>-10 && !Motor.IsLocked,5);
            Check(Motor.transform.position.y>-10 && !GameState.Reached("ceremonia_preparada"),"Se puede salir al claro y explorar con la propuesta pendiente");
            yield return EnterLibrary();if(blocked)yield break;
            yield return Use(Npc("Lira_DosCopias"));if(blocked)yield break;
            yield return Choose("registro_preparar");if(blocked)yield break;
            yield return Lines();
            if(!Check(GameState.Reached("ceremonia_preparada") && !GameState.Reached("protagonista_registrado"),"Preparar el acto deja pendiente la firma"))yield break;
            yield return Use(Spot("valdara.registro.nota"));if(blocked)yield break;
            yield return Lines();
            Check(talk.ShowingChoices && talk.CanLeave,"La anotación ofrece alternativas y permite retirarse");
            yield return Photo("05-anotacion-propia");
            yield return Press(GamepadButton.East);yield return Wait(.25f);
            Check(!GameState.Reached("ceremonia_nota_casa") && !GameState.Reached("ceremonia_nota_cinta"),"Cancelar la anotación conserva la hoja en blanco");
            yield return Use(Spot("valdara.registro.nota"));if(blocked)yield break;
            string selected=segundaRuta?"cinta":"casa";
            string other=segundaRuta?"casa":"cinta";
            string writtenFlag="ceremonia_nota_"+selected;
            yield return Choose("nota_"+selected);if(blocked)yield break;
            yield return Lines();
            if(!Check(GameState.Reached(writtenFlag) && !GameState.Reached("ceremonia_nota_"+other),"El cuaderno conserva solo la anotación que eligió el gato"))yield break;
            yield return Use(Spot("valdara.registro.soporte"));if(blocked)yield break;
            yield return Lines();
            if(!Check(GameState.Reached("ceremonia_soporte_tocado") && !GameState.Reached("protagonista_registrado"),"Tocar el soporte tampoco compromete al gato"))yield break;
            yield return Use(Spot("valdara.registro.campanilla"));if(blocked)yield break;
            yield return Choose("registro_aplazar");if(blocked)yield break;
            yield return Lines();
            yield return Reload("Ceremonia aplazada con el soporte preparado"); if(blocked)yield break;
            Check(GameState.Reached("ceremonia_soporte_tocado") && GameState.Reached(writtenFlag)
                && !GameState.Reached("protagonista_registrado") && !GameState.Reached("red_arraigos_compartidos"),"Aplazar y cargar preserva el soporte, la nota y la decisión pendiente");
            var loadedToast=FindAnyObjectByType<HudView>().Root.Q<Label>("toast");
            yield return WaitFor(()=>loadedToast==null || loadedToast.ClassListContains("hidden"),5);
            string bag=Bag();
            string[] before=Notebook.Entries.Select(e=>e.Evidence.Id).ToArray();
            yield return Use(Spot("valdara.registro.campanilla"));if(blocked)yield break;
            yield return Lines();
            Check(talk.ShowingChoices && talk.Choices[talk.Selected].target=="registro_aplazar",
                  "Al volver a la campanilla, la opción enfocada permite pensarlo otra vez");
            yield return Photo("06-consentimiento");
            yield return Choose("registro_firmar");if(blocked)yield break;
            yield return Wait(.35f);
            yield return Photo("07-registro");
            yield return Lines();
            yield return WaitFor(()=>GameState.Reached("protagonista_registrado"),5);
            Check(GameState.Reached("protagonista_registrado") && Bag()==bag
                && before.All(id=>Notebook.Entries.Any(e=>e.Evidence.Id==id)), "La firma preserva inventario y pruebas previas durante el olvido");
            Check(GameState.Reached("red_arraigos_compartidos"),"La firma del gato abre la red de arraigos compartidos");
            Check(Notebook.Entries.Count(e=>e.Evidence.Id=="cuaderno_enlazado")==1,"El cuaderno enlazado queda registrado una sola vez");
            var summary=FindAnyObjectByType<EndCardView>();
            yield return WaitFor(()=>summary.IsOpen,4);
            if(summary.IsOpen)yield return Press(GamepadButton.South);
            yield return Wait(.35f);
            Check(!talk.IsRunning && Reader.IsGameplay && !Motor.IsLocked,"El final devuelve la exploración");
            yield return Use(Spot("valdara.registro.cuaderno_"+selected)); if(blocked)yield break;
            yield return WaitFor(()=>director.Reading && director.Reading.Settled,5);
            Check(director.Reading && director.Reading.Settled && director.Reading.SpreadCount==1,
                  "El gato abre el pliego físico de su propia anotación desde la campanilla");
            Check(Notebook.Places.Any(place=>place.Note.Contains(segundaRuta?"dos puntadas":"puerta de la casa") && place.Note.Contains("lápiz")),
                  "El cuaderno conserva la misma anotación y dónde dejó el lápiz");
            yield return Wait(.85f);
            yield return Photo("08-anotacion-en-el-atril");
            yield return Press(GamepadButton.East);
            yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe,4);
            yield return Use(Spot("valdara.registro.soporte")); if(blocked)yield break;
            var toast=FindAnyObjectByType<HudView>().Root.Q<Label>("toast");
            Check(toast!=null && !toast.ClassListContains("hidden") && toast.text.Contains("responden al mismo toque")
                && Notebook.Entries.Count(e=>e.Evidence.Id=="cuaderno_enlazado")==1,"El soporte responde al toque y el cuaderno conserva una sola prueba");
            yield return Reload("Ceremonia terminada");if(blocked)yield break;
            Check(GameState.Reached("protagonista_registrado") && GameState.Reached("red_arraigos_compartidos") && Notebook.Entries.Count(e=>e.Evidence.Id=="cuaderno_enlazado")==1
                && !FindAnyObjectByType<EndCardView>().IsOpen,"Cargar el final conserva el vínculo sin repetir la ceremonia ni el resumen");
            OneWitness("Brumo",Npc("Lira_DosCopias").transform.position);
            if (terminarEnBiblioteca) yield break;
            yield return Use(Spot("valdara.biblioteca.salida")); if(blocked)yield break;
            yield return WaitFor(()=>Motor.transform.position.y>-10 && !Motor.IsLocked && GameState.IsConsumed("ceremonia/testigo_regresa"),5);
            var brumoPorche=FindObjectsByType<Talker>().FirstOrDefault(t=>t.DisplayName=="Brumo" && t.Conversation && t.transform.position.y>-10);
            Check(brumoPorche && !GameObject.Find("Brumo junto al atril"),"Al volver a Valdara se encuentra un solo Brumo, de regreso en su porche");
            if(brumoPorche) OneWitness("Brumo",brumoPorche.transform.position);
            Log("Fin del recorrido de ambas misiones.");
        }
    }
}
#endif
