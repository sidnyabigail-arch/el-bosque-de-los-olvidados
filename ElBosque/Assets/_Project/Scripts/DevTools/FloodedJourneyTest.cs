#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using Q=ElBosque.Mission.FloodedVillage;

namespace ElBosque.DevTools
{
    public sealed class FloodedJourneyTest : RecorridoConMandoTest
    {
        static string output, route;
        protected override string Title=>"Aldea Sumergida · "+route;
        protected override string OutputFolder=>output;
        public static void Run(string folder,string chapter)
        {
            output=folder;route=chapter;Directory.CreateDirectory(output);Launch<FloodedJourneyTest>();
        }

        IEnumerator PumpGarden(bool skip)
        {
            var station=Spot("sumergida.bomba");
            yield return Use(station);
            if(blocked) yield break;
            var pump=station.GetComponent<FloodedGardenPump>();
            var grip=new GamepadState().WithButton(GamepadButton.South);
            yield return HoldState(grip,1.1f,false);
            if(!pump || Q.H(Q.Pump)) { Stop("El agarre solo no debe resolver la bomba"); yield break; }
            yield return HoldState(new GamepadState {leftStick=Vector2.up}.WithButton(GamepadButton.South),.65f,false);
            if(!Check(pump.Primed,"El émbolo aspira agua al subir")) { blocked=true;yield break; }
            yield return HoldState(new GamepadState {leftStick=Vector2.down}.WithButton(GamepadButton.South),.65f,false);
            if(!Check(pump.Draining && !Q.H(Q.Pump),"La descarga por la purga es visible y permite reintentar")) { blocked=true;yield break; }
            yield return HoldState(new GamepadState {leftStick=Vector2.left}.WithButton(GamepadButton.South),.23f,false);
            if(!Check(pump.ToGarden,"La maneta selecciona el surco del huerto")) { blocked=true;yield break; }
            yield return HoldState(new GamepadState {leftStick=Vector2.up}.WithButton(GamepadButton.South),.65f);
            if(!Check(pump.Primed && !Motor.IsLocked,"Se puede soltar el agarre con el cilindro lleno")) {blocked=true;yield break;}
            yield return HoldState(grip,.15f,false);
            yield return HoldState(new GamepadState {leftStick=Vector2.down}.WithButton(GamepadButton.South),.65f);
            yield return WaitFor(()=>Cutscene.AnyPlaying,5f);
            if(!Check(Q.H(Q.Pump) && Cutscene.AnyPlaying,"El agua del huerto activa la reparación y el corto")) {blocked=true;yield break;}
            var film=pump.GetComponent<Cutscene>();
            // El corto limita su avance a 100 ms por frame. Las lecturas de GPU de la
            // captura no deben contar como segundos de corto ni adelantar la pulsación.
            if(skip)
            {
                for(int i=0;i<900 && film.IsPlaying && film.CurrentTime<1.02f;i++) yield return null;
                if(!Check(film.ShowingSteps && film.CurrentTime>=.65f,"El corto ya acepta omisión")) {blocked=true; yield break;}
                yield return Press(GamepadButton.East);
                if(!Check(!film.ShowingSteps,"B inicia la salida anticipada del corto")) {blocked=true;yield break;}
            }
            for(int i=0;i<1500 && (film.IsPlaying || !Reader.IsGameplay || Motor.IsLocked);i++) yield return null;
            if(!Check(film.HasPlayed && !film.IsPlaying && Reader.IsGameplay && !Motor.IsLocked,
                (skip?"Omisión":"Final del corto")+" · mando "+Reader.Context+" · bloqueo "+Motor.IsLocked+" · tiempo "+film.CurrentTime)) blocked=true;
        }

        IEnumerator AimDate(int date)
        {
            var station=Spot("sumergida.selector");
            yield return Use(station);
            if(blocked) yield break;
            var direction=date==0?Vector2.up:new Vector2(date==1?1:-1,-1).normalized;
            var grip=new GamepadState{leftStick=direction}.WithButton(GamepadButton.South);
            yield return HoldState(grip,.55f);
            yield return Wait(.45f);
            if(!Check(FindAnyObjectByType<Q>().DateIndex==date && !Motor.IsLocked,"La aguja encaja en "+Q.Dates[date]))
                blocked=true;
        }

        IEnumerator Read(string id)
        {
            var spot=Spot(id) as InspectionPoint;
            yield return Use(spot);
            if(blocked)yield break;
            yield return WaitFor(()=>Inspecting,5);
            if (!Check(Inspecting,"INS desde la posición física · "+id)) { blocked=true; yield break; }
            yield return Wait(1.25f);yield return Photo(id);
            yield return Press(GamepadButton.East);
            yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe,5);
            if(!Check(!director.ActiveInspection && Reader.IsGameplay && spot.WasRead,
                "Registro archivado · "+id))blocked=true;
        }

        IEnumerator StampChart(string id)
        {
            var stamp = Spot(id);
            // Entrar por el mismo frente que al leer, acercándose a la prensa.
            yield return Travel(stamp.InteractionPoint - stamp.transform.forward * .26f, .07f, stamp, false);
            if (blocked) yield break;
            yield return Use(stamp);
        }

        IEnumerator ReloadCheckpoint(string label)
        {
            var saves=FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(()=>!saves.SavePending && saves.LastLabel==label,8);
            if (!Check(saves.LastLabel==label && saves.HasSave && saves.Load(),"Autoguardado y carga · "+label))
            {
                blocked=true;
                yield break;
            }
            yield return Frames(12);
            Bind();
            yield return WaitFor(()=>director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked,6);
            if (!Check(SceneManager.GetActiveScene().name=="AldeaSumergida" &&
                director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked,"Control recuperado al cargar · "+label))
                blocked=true;
        }

        IEnumerator RefugeRegister()
        {
            if (!Check(Q.H(Q.Pump) && Q.H(Q.Part) && Q.H(Q.Refuge) && !Q.H(Q.Register),
                "El refugio está anclado antes de leer el registro")) { blocked=true; yield break; }
            var chapter=FindAnyObjectByType<Q>();
            if (!Check(chapter.GuideTarget()==Q.Register,"La guía apunta al registro del manantial"))
            {
                blocked=true;
                yield break;
            }
            var previousPosition=Motor.transform.position;
            yield return Read(Q.Register);
            if (blocked) yield break;
            if (!Check(Vector3.Distance(previousPosition,Motor.transform.position)<3.5f,
                "El gato sigue en la terraza después de leer")) { blocked=true; yield break; }
            yield return ReloadCheckpoint(Q.RegisterCheckpoint);
            if (!blocked) Check(Q.H(Q.Pump) && Q.H(Q.Refuge) && Q.H(Q.Part) && Q.H(Q.Register),
                "Bomba, ancla y documento sobreviven al guardado");
        }

        IEnumerator Journey(string id,string destination)
        {
            yield return Use(Spot(id));if(blocked)yield break;
            yield return WaitFor(()=>SceneManager.GetActiveScene().name==destination,18);
            if(!Check(SceneManager.GetActiveScene().name==destination,"Viaje a "+destination)){blocked=true;yield break;}
            Bind();yield return WaitFor(()=>!Motor.IsLocked && Reader.IsGameplay,8);
        }

        IEnumerator PierToGate(bool backwards)
        {
            var walk=new[]{P(-1.95f,-13),P(-.4f,-12.2f),P(-.3f,-10.3f),P(-.5f,-8.7f),P(-.7f,-6.8f),
                P(-.8f,-5.6f),P(.2f,-3.4f),P(.75f,-2.75f),P(-.65f,-1.5f),P(-1.42f,-.55f),
                P(-.37f,1.24f),P(.5f,2.2f),P(2.1f,3.5f),P(3.8f,4.2f),P(5.2f,3.8f),P(6.4f,4.3f),
                P(7.7f,4.45f),P(7.7f,3.3f),P(7.6f,1),P(7.3f,-.3f),P(7.2f,-.8f),P(7.25f,-2f),P(7.12f,-3.2f),P(7.4f,-4.2f)};
            yield return Route("Las pasarelas del recinto",backwards?walk.Reverse().ToArray():walk);
        }

        IEnumerator PierToRefuge(bool backwards)
        {
            var path=new[]{P(-4.8f,-13.3f),P(-6.5f,-12.4f),P(-7.4f,-11.22f),P(-8.6f,-9.8f),P(-10.5f,-7.7f),P(-12.5f,-5.7f),
                P(-14.2f,-4.1f),P(-15.7f,-1.2f),P(-15.3f,1.3f),P(-14.1f,3.9f),P(-13.1f,5.3f),P(-12.6f,6.3f),P(-10.8f,6.8f)};
            yield return Route("Senda seca hasta el manantial",backwards?path.Reverse().ToArray():path);
        }

        protected override IEnumerator Checks()
        {
            Bind();string scene=SceneManager.GetActiveScene().name;
            if(route=="muestra")
            {
                Check(scene=="AldeaSumergida" && !Q.H(Q.Entered) && Path.GetFileName(FindAnyObjectByType<SaveSystem>().FilePath)=="sumergida_guardado.json",
                    "La vista directa conserva el archivo local independiente");
                Check(!Spot("sumergida.manivela") && !Spot(Q.MapOld), "El paseo local conserva sus pasarelas sin los objetivos de la campaña");
                Check(Spot(Q.FromValdara) && Spot(Q.FromValdara).GetAvailability(Interactor,out _)==Availability.Hidden,"La muestra directa no abre la campaña");
                yield break;
            }
            if(route=="embarque" || route=="orilla")
            {
                if (!Check(scene=="Valdara" && Q.H("testimonio_memoria") && Q.H("testimonio_cambio"),"Recorrido desde una partida real con las dos firmas"))yield break;

                if(director.Zone==null || director.Zone.ZoneId!="valdara.biblioteca.archivo"){Stop("Empieza en la sala de rutas tras hablar con Lira.");yield break;}
                yield return Read(FloodedChart.Chart);if(blocked)yield break;
                yield return Use(Spot("valdara.biblioteca.salida"));yield return Wait(1.4f);
                var outside=Spot("valdara.biblioteca.entrada");
                if(!outside){Stop("Falta el umbral del árbol");yield break;}
                var threshold=outside.transform;
                yield return Route("Escalones de la biblioteca",threshold.TransformPoint(new Vector3(0,0,-2.75f)),threshold.TransformPoint(new Vector3(0,0,-5.45f)));
                yield return Photo("primera-boya-desde-la-puerta");
                yield return Route("Hasta la cabecera del puente",P(-41.5f,33.2f),P(-37f,31.4f),P(-33.8f,30.8f));
                yield return Photo("boya-desde-el-puente");
                yield return Route("Orilla sin cruzar el puente",P(-34.1f,29.6f),P(-34.4f,27.8f),P(-35.1f,25.5f));
                if(blocked)yield break;
                yield return Photo("orilla-y-tres-boyas");
                if (route=="orilla")
                {
                    var boarding=Spot(Q.DockInValdara);
                    Check(boarding && boarding.GetAvailability(Interactor,out _)==Availability.Ready,"El embarque se ofrece en la orilla tras leer la carta");
                    yield break;
                }
                yield return Journey(Q.DockInValdara,"AldeaSumergida");
                if(blocked)yield break;
                Check(Q.H(Q.Entered) && !Q.H(Q.MapOld),"El muelle recibe al gato antes de leer ninguno de los planos");
                yield return Photo("desembarco");yield return Journey(Q.FromValdara,"Valdara");
                if(blocked)yield break;
                Check(Flat(Motor.transform.position-new Vector3(-35.75f,0,25f)).magnitude < .50f,"Regreso a la orilla desde donde se ve el cartel");
                yield return Journey(Q.DockInValdara,"AldeaSumergida");
                if(!blocked)yield return Reload("Llegada al muelle de la Aldea");
                yield break;
            }
            if(scene!="AldeaSumergida" || !Q.H(Q.Entered)){Stop("Se requiere el checkpoint de llegada de la campaña.");yield break;}
            if (route == "ponton-regreso")
            {
                if (!Check(Q.H(Q.Order(0)) && Q.H(Q.Order(1)) && !Q.H(Q.Order(2)) && !Q.H(Q.Freed),
                    "Semilla jugada: dos cabos libres y el tercero tenso")) yield break;
                var passage = Spot(Q.FromValdara) as RegionPassage;
                if (!Check(passage && passage.HoldSeconds == 0f, "Viaje normal antes del rescate")) yield break;
                yield return Route("Registrar el tercer borde y volver al segundo pontón",
                    P(-1.85f,-15.72f), P(-1.85f,-14.48f), P(-2.2f,-14.48f), P(-1.85f,-15.72f));
                if (blocked || !Check((int)GameState.GetValue("sumergida/borde_seco",0)==2,
                    "El último borde registrado es el que enfoca la barca")) yield break;
                yield return Travel(P(.12f,-15.72f),.2f);
                if (blocked) yield break;
                yield return WaitFor(()=>Same(Interactor.Current,passage) && passage.HoldSeconds>0f,10);
                if (!Check(Same(Interactor.Current,passage) && Interactor.CurrentAvailability==Availability.Ready &&
                    passage.HoldSeconds>0f, "La devolución enfoca el embarque con confirmación mantenida")) yield break;
                yield return Press(GamepadButton.South);
                yield return Wait(1f);
                if (!Check(SceneManager.GetActiveScene().name=="AldeaSumergida" &&
                    !Interactor.IsActing && !Motor.IsLocked && Q.H(Q.Order(1)) && !Q.H(Q.Order(2)),
                    "La pulsación para trepar conserva el control y los cabos en la Aldea")) yield break;
                yield return Travel(P(-3.25f,-14.48f),.12f);
                yield return Travel(P(-2.2f,-14.48f),.12f);
                if (blocked || !Check(passage.HoldSeconds==0f,
                    "Alejarse y regresar voluntariamente recupera la pulsación normal")) yield break;
                yield return Travel(P(-1.85f,-15.72f),.13f);
                yield return Travel(P(.12f,-15.72f),.18f);
                yield return WaitFor(()=>Same(Interactor.Current,passage) && passage.HoldSeconds>0f,10);
                if (blocked || !Check(Same(Interactor.Current,passage) && passage.HoldSeconds>0f,
                    "Un nuevo rescate vuelve a proteger el borde")) yield break;
                yield return HoldState(new GamepadState().WithButton(GamepadButton.South),.9f);
                yield return WaitFor(()=>SceneManager.GetActiveScene().name=="Valdara",18);
                Check(SceneManager.GetActiveScene().name=="Valdara","Mantener permite el regreso voluntario");
                yield break;
            }
            if (route == "plaza-nutria")
            {
                var guest=Spot("sumergida.habitante");
                if(!Check(guest && guest.GetComponentInChildren<SkinnedMeshRenderer>() && Q.H(Q.Part) && !Q.H(Q.Pump),
                    "La nutria y su pieza están presentes antes de reparar la bomba")) yield break;
                yield return Use(guest); if(blocked)yield break;
                if(!Check(talk.IsRunning,"La nutria inicia su conversación frente al gato"))yield break;
                yield return Lines();
                if(!Check(spoken.Any(s=>s.Contains("bomba")) && !Q.H(Q.Refuge),"Encargo escuchado con la reparación pendiente"))yield break;
                yield return Route("Bajar por los escalones del huerto",P(-10.7f,9.8f),P(-10.7f,7.6f),P(-10.7f,7.2f));
                yield return PumpGarden(true);if(blocked)yield break;
                yield return Route("Volver a la nutria",P(-10.7f,7.2f),P(-10.7f,7.6f),P(-10.7f,9.8f),P(-10.7f,10.2f));
                yield return Use(guest);if(blocked)yield break;
                yield return Lines();
                yield return ReloadCheckpoint("Refugio del manantial");
                Check(Q.H(Q.Refuge) && !Q.H(Q.Register),"Reanudación con el testimonio y el registro por leer");
                yield break;
            }
            if (route == "plaza-barquero")
            {
                var heron=GameObject.Find("Barquero sin Nombre");
                if(!Check(heron && heron.GetComponentInChildren<SkinnedMeshRenderer>() && Q.H(Q.Proof) && !Q.H(Q.BeforeBoat),
                    "La garza espera al gato y los tres amarres siguen intactos"))yield break;
                yield return Use(Spot("sumergida.encuentro_barquero"));if(blocked)yield break;
                Check(talk.IsRunning,"La garza responde a A en el borde seco");
                yield return Lines();
                yield return ReloadCheckpoint("Antes del Barquero · borde seco del embarcadero");
                Check(Q.H(Q.BeforeBoat) && !Q.H(Q.Order(0)) && !Q.H(Q.Freed),"Reanudación con los nudos pendientes");
                yield break;
            }
            if (route == "plaza-muelle")
            {
                if(!Check(!Q.H(Q.MapOld) && !Q.H(Q.MapMatched),"Muelle anterior al cotejo de planos")) yield break;
                yield return Read(Q.MapOld); if(blocked)yield break;
                yield return Reload("Plano antiguo leído en el muelle");
                Check(Q.H(Q.MapOld) && !Q.H(Q.MapNow),"Reanudación con el plano presente aún por leer");
                yield break;
            }
            if(route=="refugio")
            {
                yield return RefugeRegister();
                yield break;
            }
            if(route=="planos")
            {
                yield return Read(Q.MapOld);yield return Read(Q.MapNow);
                var chapter=FindAnyObjectByType<Q>();
                Check(chapter.GuideTarget()=="sumergida.manivela","La ayuda conduce al torno antes de revelar la solución");
                yield return StampChart("sumergida.marca_calle");
                if (blocked || !Check(!Q.H(Q.MapMatched),"Equivocarse de plano permite otra lectura")) yield break;
                yield return Read(Q.MapOld);
                if (blocked) yield break;
                yield return Read(Q.MapNow);
                if (blocked) yield break;
                yield return PierToGate(false);if(blocked)yield break;
                yield return Use(Spot("sumergida.manivela"));yield return Wait(1.5f);
                Check(chapter.GuideTarget()==Q.MapTable && Spot(Q.MapTable).GetAvailability(Interactor,out _)==Availability.Hidden,
                    "La guía vuelve al centro de los dos planos sin señalar una respuesta");
                var visible=Spot("sumergida.pieza");
                Check(Q.H(Q.Low) && visible && visible.GetAvailability(Interactor,out _)==Availability.Blocked,
                    "Bajar permite comparar la marca, pero aún falta identificar cuál plano coincide");
                yield return Use(Spot("sumergida.manivela"));yield return Wait(1.5f);
                Check(!Q.H(Q.Low)&&!Spot("sumergida.pieza"),"Subir vuelve a tapar la pieza desde el mismo rellano");
                yield return Use(Spot("sumergida.manivela"));yield return Wait(1.5f);
                yield return PierToGate(true);if(blocked)yield break;
                yield return StampChart("sumergida.marca_pasarela");if(blocked)yield break;
                Check(Q.H(Q.MapMatched),"Las marcas del recinto permiten reconocer la pasarela del presente");
                yield return Reload("El nivel bajo y el plano contrastado");
                Check(Q.H(Q.Low)&&Q.H(Q.MapMatched),"Se conservan el nivel elegido y la identificación del plano");
                yield return PierToGate(false);if(blocked)yield break;
                var descent=Spot("sumergida.pieza");
                if(!Check(descent && descent.Prompt.StartsWith("Bajar por la escala") && Motor.transform.position.y>1f,
                    "Al cargar, la escala se ofrece desde el rellano"))yield break;
                yield return Use(descent);if(blocked)yield break;
                yield return WaitFor(()=>!Motor.IsBusy && Motor.transform.position.y<.74f,2);
                if(!Check(!Motor.IsBusy && Motor.transform.position.y<.74f && Motor.transform.position.y>.55f &&
                    !Q.H(Q.Part) && descent.Prompt.StartsWith("Recoger"),"Bajar deja la pieza en el cajón hasta recogerla a mano"))yield break;
                yield return Photo("cajon-estanco");
                yield return Reload("Al pie de la escala, antes de recoger la pieza");if(blocked)yield break;
                var part=Spot("sumergida.pieza");
                if(!Check(part && part.Prompt.StartsWith("Recoger") && part.GetAvailability(Interactor,out _)==Availability.Ready &&
                    !Q.H(Q.Part),"La carga al pie de la escala conserva el acceso a la pieza"))yield break;
                yield return Use(part);if(blocked)yield break;
                if(!Check(Q.H(Q.Part) && !Spot("sumergida.pieza"),"Se recoge una sola pieza de ancla"))yield break;
                var ladder=FindObjectsByType<ContextualStep>().First(s=>s.Prompt.StartsWith("Volver al rellano"));
                yield return Use(ladder);if(blocked)yield break;
                yield return Wait(.7f);
                if(!Check(Motor.transform.position.y>1f && Flat(Motor.transform.position-P(7.16f,-4.69f)).magnitude<.35f,
                    "La escala devuelve al gato desde el fondo hasta el rellano seco"))yield break;
                yield return PierToGate(true);if(blocked)yield break;
                yield return PierToRefuge(false);if(blocked)yield break;
                yield return PumpGarden(false);if(blocked)yield break;
                yield return Route("Escalones del huerto",P(-10.7f,7.2f),P(-10.7f,7.6f),P(-10.7f,9.8f),P(-10.7f,10.2f));
                yield return Use(Spot("sumergida.habitante"));if(blocked)yield break;
                yield return Lines();
                yield return RefugeRegister();
                yield break;
            }
            if(route=="barquero")
            {
                if(!Q.H(Q.Proof)){Stop("Falta el testimonio del relojero para bajar al Barquero");yield break;}
                if(!Q.H(Q.BeforeBoat))
                {
                    // Una carga puede dejar a los pies de la puerta exterior de la terraza.
                    if(director.Zone && director.Zone.ZoneId=="sumergida.casa_relojero")
                    {
                        yield return Use(Spot("sumergida.salida_terraza"));if(blocked)yield break;
                        yield return WaitFor(()=>!Motor.IsLocked && director.IsCameraSafe && Motor.transform.position.x<20f,6);
                        if(!Check(Motor.transform.position.x<20f,"Desde el taller se vuelve a la terraza del relojero"))yield break;
                    }
                    yield return Route("Deshacer la pasarela alta",P(7.9f,6.8f),P(7.3f,5.3f),P(7.1f,4.8f),P(6.4f,4.3f),
                        P(5.2f,3.8f),P(3.8f,4.2f),P(2.1f,3.5f),P(.4f,2.2f),P(-.4f,1.3f),P(-1.4f,-.5f),
                        P(-.5f,-1.7f),P(.6f,-3.2f),P(-.7f,-5.1f),P(-.9f,-6.5f),P(-.5f,-8.2f),P(-.2f,-11.6f),P(-.3f,-12.6f),P(.3f,-14.1f),P(.9f,-13.9f));
                    yield return Use(Spot("sumergida.encuentro_barquero"));if(blocked)yield break;
                    if(talk.IsRunning)yield return Lines();
                    yield return WaitFor(()=>FindAnyObjectByType<SaveSystem>().LastLabel?.Contains("Antes del Barquero")==true,4);
                    Check(Q.H(Q.BeforeBoat) && !Q.H(Q.Freed),"Checkpoint antes de tocar un solo nudo");
                }
                var q=FindAnyObjectByType<Q>();
                if(!Q.H(Q.Order(0)))
                {
                    var health=Motor.GetComponent<Health>();
                    bool previousReduced=Vfx.Vfx.ReducedMotion;
                    try
                    {
                        Vfx.Vfx.ReducedMotion=true;
                        var platform=GameObject.Find("Plataforma del Barquero 1").transform;
                        var warning=platform.Find("Cuña de aviso del tirón 1");
                        for(int miss=0;miss<health.Max;miss++)
                        {
                            int before=health.Current;
                            yield return Travel(platform.position+Vector3.forward*.36f,.18f);
                            if(blocked)yield break;
                            yield return WaitFor(()=>warning.gameObject.activeInHierarchy && q.AlarmTime<2.15f,8);
                            Check(warning.gameObject.activeInHierarchy,"La marca del tirón avisa con movimiento reducido");
                            if(miss==0)yield return Photo("aviso-tiron-movimiento-reducido");
                            int edgeIndex=(int)GameState.GetValue("sumergida/borde_seco",0);
                            var edge=GameObject.Find("Borde seco "+(edgeIndex+1)).transform;
                            yield return WaitFor(()=>Flat(Motor.transform.position-edge.position).magnitude<.28f,8);
                            Check(health.Current==Mathf.Max(1,before-1) && health.IsAlive && !Q.H(Q.Order(0)),
                                "El tirón devuelve al último borde seco y conserva al menos una vida");
                        }
                    }
                    finally { Vfx.Vfx.ReducedMotion=previousReduced; }
                }
                for(int i=0;i<3;i++)
                {
                    if(Q.H(Q.Order(i)))continue;
                    var pulse = Motor.GetComponent<ElBosque.Resonance.ResonancePulse>();
                    // Si la campanilla aún no estará lista al cerrar la orden, esperar
                    // desde el peldaño liberado antes de entrar en el siguiente tirón.
                    if (pulse.CooldownRemaining > 5.05f - q.AlarmTime)
                        yield return WaitFor(() => pulse.CooldownRemaining <= 0f, pulse.Cooldown);
                    var deck=GameObject.Find("Plataforma del Barquero "+(i+1)).transform;
                    if (i == 2)
                    {
                        // La baranda del muelle cruza la diagonal entre los dos
                        // peldaños. Bajar por la banda norte antes de cambiar de pontón.
                        float crossingZ = deck.position.z + .46f;
                        yield return Travel(P(Motor.transform.position.x, crossingZ), .085f);
                        if (blocked) yield break;
                        yield return Travel(P(deck.position.x, crossingZ), .085f);
                        if (blocked) yield break;
                    }
                    yield return Travel(deck.position+Vector3.forward*.36f,.18f);if(blocked)yield break;
                    yield return WaitFor(()=>q.AlarmTime>1.70f && q.AlarmTime<2.46f,8f);
                    yield return Photo("orden-"+(i+1));
                    for(int attempt=0;attempt<4&&!Q.H("sumergida_esquiva_"+i);attempt++)
                    {
                        yield return WaitFor(()=>q.AlarmTime>2.42f && q.AlarmTime<2.51f,7);
                        yield return HoldState(new GamepadState{leftStick=StickFor(Vector3.left)}.WithButton(GamepadButton.East),.07f);
                        yield return WaitFor(() => !Motor.IsLocked && q.AlarmTime >= 2.50f, .60f);
                        if(!Q.H("sumergida_esquiva_"+i))yield return Travel(deck.position+Vector3.forward*.30f,.2f);
                    }
                    if(!Check(Q.H("sumergida_esquiva_"+i),"Esquiva física del tirón "+(i+1)))yield break;
                    var step=FindObjectsByType<ContextualStep>().First(o=>o.Prompt=="Trepar al peldaño "+(i+1));
                    // Volver de frente al mismo borde antes del siguiente tirón. El tanteo
                    // circular de Use puede terminar detrás del peldaño o en otro ciclo.
                    bool Focused() => Same(Interactor.Current, step) && Interactor.CurrentAvailability == Availability.Ready;
                    float started = Time.time;
                    while (!Focused() && Time.time - started < 1.25f && q.AlarmTime < 4.40f)
                    {
                        var feet = Motor.transform.position;
                        var toward = Flat(step.InteractionPoint - feet);
                        if (toward.magnitude < .24f) break;
                        yield return Hold(StickFor(toward), .04f, false, false);
                        metres += Flat(Motor.transform.position - feet).magnitude;
                    }
                    yield return Hold(Vector2.zero, .04f);
                    yield return WaitFor(() => Focused() && PromptText() == step.Prompt, .18f);
                    if (!Check(Focused() && PromptText() == step.Prompt && q.AlarmTime < 4.50f,
                        $"Acción visible · {step.Prompt} · fase {q.AlarmTime:F2} · {Describe(Interactor.Current)}")) yield break;
                    yield return Press(GamepadButton.South);
                    yield return WaitFor(() => !Motor.IsBusy && Motor.transform.position.y >= deck.position.y + .18f, .65f);
                    if (!Check(!Motor.IsBusy && Motor.transform.position.y >= deck.position.y + .18f &&
                        q.AlarmTime >= 2.55f && q.AlarmTime <= 5.05f,
                        $"En el peldaño {i+1} a tiempo para el pulso · fase {q.AlarmTime:F2}")) yield break;
                    yield return WaitFor(() => pulse.CooldownRemaining <= 0f, pulse.Cooldown);
                    if (!Check(pulse.CooldownRemaining <= 0f && q.AlarmTime >= 2.55f && q.AlarmTime <= 5.05f,
                        $"Campanilla lista para el nudo {i+1} · fase {q.AlarmTime:F2}")) yield break;
                    yield return Press(GamepadButton.North);
                    if(!Check(Q.H(Q.Order(i)),"El pulso libera un único nudo desde lo alto"))yield break;
                    var lines=FindObjectsByType<LineRenderer>(FindObjectsInactive.Include).Where(l=>l.name.StartsWith("Cuerda de la orden ")).ToArray();
                    Check(lines.Length==3 && lines.Count(l=>l.enabled)==2-i,"Sólo se suelta la cuerda cortada");
                    yield return Photo("despues-del-nudo-"+(i+1));
                }
                if(!Q.H(Q.Key))
                {
                    yield return Use(Spot("sumergida.aceptar_llave"));
                    yield return Choose("refugio");yield return Lines();
                    Check(Q.H(Q.Freed)&&!Q.H(Q.Key)&&!Bag().Contains(Q.Key+"="),"Se puede volver al refugio sin aceptar la llave");
                    yield return PierToRefuge(false);if(blocked)yield break;
                    yield return Route("Escalera para regresar al refugio",P(-10.7f,7.2f),P(-10.7f,7.6f),P(-10.7f,9.8f),P(-10.7f,10.2f));
                    yield return Use(Spot("sumergida.descanso"));
                    yield return Reload("El Barquero espera al regreso del refugio");
                    yield return Route("Dejar el refugio para elegir destino",P(-10.7f,9.8f),P(-10.7f,7.6f),P(-10.8f,6.8f));
                    yield return PierToRefuge(true);if(blocked)yield break;
                    yield return Route("Volver a la proa",P(-3.4f,-13.7f),P(-1.4f,-14.1f),P(.4f,-13.95f),P(1.2f,-13.68f));
                    yield return Use(Spot("sumergida.aceptar_llave"));yield return Choose("llave");yield return Lines();
                    Check(Q.H(Q.Key)&&Q.H(Q.Freed)&&Bag().Split(',').Any(i=>i.Trim()==Q.Key+"=1"),
                        "El Barquero entrega un único objeto al elegir el último camino");
                    yield return Reload("Llave del último camino");
                    Check(Bag().Split(',').Any(i=>i.Trim()==Q.Key+"=1") && Spot("sumergida.aceptar_llave").GetAvailability(Interactor,out _)==Availability.Hidden,
                        "La llave persiste y el guardián no repite la entrega");
                }
                var grip=Spot("sumergida.agarre");
                // Desde la proa, seguir el muelle y encarar la escala desde el norte.
                // Las ocho posiciones de Use prueban el espacio a la altura de partida.
                yield return Travel(P(.08f,-13.95f),.09f);
                yield return Travel(P(.08f,-14.25f),.07f,grip,false);
                yield return Use(grip);if(blocked)yield break;
                yield return Wait(.65f);
                var lowEdge=GameObject.Find("Borde seco 3").transform;
                if(!Check(!Q.H(Q.Ascended) && !Interactor.IsActing && !Motor.IsLocked &&
                    Vector3.Distance(Motor.transform.position,lowEdge.position)<.30f,
                    "Soltar el primer agarre devuelve al borde bajo"))yield break;
                // El toque anterior soltó el asidero. Vuelve a pie y no pulses
                // hasta que el agarre vuelva a estar enfocado y visible en el HUD.
                yield return Travel(grip.InteractionPoint,.18f,grip,false);
                yield return WaitFor(()=>Same(Interactor.Current,grip) &&
                    Interactor.CurrentAvailability==Availability.Ready && PromptText()==grip.Prompt,1.5f);
                if(!Check(Same(Interactor.Current,grip) && Interactor.CurrentAvailability==Availability.Ready &&
                    PromptText()==grip.Prompt && Flat(Motor.transform.position-grip.InteractionPoint).magnitude<=1.35f,
                    "El mando recupera el agarre a pie con el aviso visible"))yield break;
                yield return HoldState(new GamepadState().WithButton(GamepadButton.South),1.85f);
                if(!Check(Q.H(Q.Ascended) && Motor.transform.position.y>1.90f,
                    "Mantener completa el primer ascenso"))yield break;
                if (!Check(grip.GetAvailability(Interactor,out _)==Availability.Hidden,
                    "El agarre inferior deja libre la placa en el rellano")) yield break;
                yield return Read(Q.Plaque);if(blocked)yield break;
                yield return Photo("placa-del-camino");
                yield return ReloadCheckpoint(Q.PlaqueCheckpoint);if(blocked)yield break;
                if (!Check(Q.H(Q.Ascended) && Q.H(Q.Plaque) && Q.H(Q.Key) && Motor.transform.position.y>1.90f,
                    "La carga conserva el ascenso y la placa sobre el embarcadero")) yield break;
                yield return PierToRefuge(false);if(blocked)yield break;
                yield return Route("Terraza de la carta",P(-10.7f,7.2f),P(-10.7f,7.6f),P(-10.7f,9.8f),P(-10.7f,10.2f));
                if(blocked)yield break;
                var compareRoute=Spot("sumergida.cotejo_ruta");
                if(!Check(compareRoute && compareRoute.GetAvailability(Interactor,out _)==Availability.Hidden,
                    "La carpeta deja leer la carta antes de ofrecer el cotejo"))yield break;
                yield return Read(Q.Letter);if(blocked)yield break;
                yield return ReloadCheckpoint(Q.LetterCheckpoint);if(blocked)yield break;
                compareRoute=Spot("sumergida.cotejo_ruta");
                if (!Check(Q.H(Q.Letter) && Q.H(Q.Plaque) && !Q.H(Q.ToMountains) && compareRoute &&
                    compareRoute.GetAvailability(Interactor,out _)==Availability.Ready,
                    "La carta y la placa permiten cotejar tras volver al refugio")) yield break;
                yield return Use(compareRoute);if(blocked)yield break;
                if(!Check(Q.H(Q.ToMountains),"La placa y la carta cotejadas abren el camino"))yield break;
                yield return ReloadCheckpoint(Q.RouteCheckpoint);if(blocked)yield break;
                Check(Q.H(Q.ToMountains)&&Notebook.Entries.Count(e=>e.Evidence.Id==Q.ToMountains)==1,"El camino de las Cumbres se prepara con una sola prueba");
                yield break;
            }
            if(route=="cumbres")
            {
                if(!Check(Q.H(Q.ToMountains)&&Bag().Split(',').Any(i=>i.Trim()==Q.Key+"=1"),"La partida trae la llave y la placa cotejada"))
                    yield break;
                yield return Route("Bajar la terraza",P(-10.7f,9.8f),P(-10.7f,7.6f),P(-10.8f,6.8f));
                yield return PierToRefuge(true);if(blocked)yield break;
                yield return PierToGate(false);if(blocked)yield break;
                yield return Route("Subir por la casa del relojero",P(7.1f,-3),P(7.2f,-.7f),P(7.6f,1),P(7.7f,3.3f),P(7.7f,4.6f),P(7.3f,5.3f),P(7.9f,6.8f),P(8.65f,7.0f),P(9.0f,8.0f));
                yield return Route("Subida al techo de la compuerta",P(9.06f,8.42f),P(10.40f,8.61f),P(10.60f,6.90f),P(9.25f,2.00f),P(9.40f,0.45f),P(9.57f,-0.25f));
                yield return Route("Escalera del risco hasta la última señal",P(11.50f,-1.37f),P(11.43f,-0.88f),P(11.29f,0.19f),P(10.86f,1.13f),P(11.71f,2.10f),P(12.50f,3.12f),P(13.00f,3.95f),P(13.71f,4.89f),P(14.46f,6.01f),P(15.20f,6.99f),P(15.95f,7.97f));
                if(blocked)yield break;
                yield return Photo("salida-durante-la-partida");
                yield return Journey(Q.ToSummit,"CumbresEco");if(blocked)yield break;
                Check(Q.H("cumbres_llegada"),"La llegada de campaña desembarca al pie de la Torre");
                yield return Reload("Primera llegada a las Cumbres del Eco");if(blocked)yield break;
                Check(SceneManager.GetActiveScene().name=="CumbresEco" && Q.H("cumbres_llegada") &&
                    Q.H(Q.ToMountains) && Bag().Split(',').Count(i=>i.Trim()==Q.Key+"=1")==1,
                    "La carga en Cumbres conserva la llave y la ruta cotejada");
                yield break;
            }
            if(route=="reloj" || route=="reloj-taller")
            {
                if(route=="reloj")
                {
                yield return Route("Bajar la terraza",P(-10.7f,9.8f),P(-10.7f,7.6f),P(-10.8f,6.8f));
                yield return PierToRefuge(true);if(blocked)yield break;
                yield return PierToGate(false);if(blocked)yield break;
                yield return Route("Subir a casa del relojero",P(7.1f,-3),P(7.2f,-.7f),P(7.6f,1),P(7.7f,3.3f),P(7.7f,4.6f),P(7.3f,5.3f),P(7.9f,6.8f));
                if(blocked)yield break;
                yield return Use(Spot("sumergida.puerta_frontal"));if(blocked)yield break;
                yield return WaitFor(()=>!Motor.IsLocked && director.IsCameraSafe && Q.H(Q.Front),6);
                if (!Check(director.Zone && director.Zone.ZoneId=="sumergida.casa_relojero" && director.Target==CameraDirector.Mode.Ter,
                    "La entrada frontal conduce al taller TER"))yield break;
                yield return Use(Spot("sumergida.salida_costado"));if(blocked)yield break;
                yield return WaitFor(()=>!Motor.IsLocked && director.IsCameraSafe && Motor.transform.position.x<20f,6);
                if(!Check(Motor.transform.position.x<20f,"El costado desemboca en la pasarela exterior"))yield break;
                yield return Use(Spot("sumergida.puerta_costado"));if(blocked)yield break;
                yield return WaitFor(()=>!Motor.IsLocked && director.IsCameraSafe && Q.H(Q.Side),6);
                if (!Check(Q.H(Q.Front) && Q.H(Q.Side) && director.Zone && director.Zone.ZoneId=="sumergida.casa_relojero",
                    "Ambos accesos quedan abiertos desde sus propias plataformas"))yield break;
                }
                if(!Check(Q.H(Q.Front) && Q.H(Q.Side),"La familia dejó abiertos ambos accesos"))yield break;
                var room=GameObject.Find("Interior de la casa del relojero").transform;
                for(int i=0;i<2;i++)
                {
                    yield return Use(Spot(Q.Trace(i)));if(blocked)yield break;
                    if(!Check(Q.Known(i) && room.InverseTransformPoint(Motor.transform.position).y<.32f,
                        "Vestigio reconocido desde la planta baja · "+Q.TraceNames[i]))yield break;
                }
                foreach(float z in new[]{-.70f,-.46f,-.19f,.08f,.35f,.80f})
                {
                    yield return Travel(room.TransformPoint(new Vector3(-1.53f,.05f,z)),.14f);
                    if (blocked) yield break;
                }
                if (!Check(room.InverseTransformPoint(Motor.transform.position).y>.50f,
                    "La escalera a pie lleva al nivel de lectura"))yield break;
                var lake=FindAnyObjectByType<Q>();
                yield return Use(Spot(Q.Trace(2)));if(blocked)yield break;
                if(!Check(Q.Known(2) && room.InverseTransformPoint(Motor.transform.position).y>.50f,
                    "El sello roto se reconoce desde el rellano"))yield break;
                var compare=Spot("sumergida.cotejo_reloj");
                Check(compare.GetAvailability(Interactor,out _)==Availability.Blocked,"Antes de leer tres fechas el cotejo explica qué falta");
                yield return AimDate(1);if(blocked)yield break;
                yield return Reload("Segundo registro seleccionado sin leer");
                lake=FindAnyObjectByType<Q>();
                Check(lake.DateIndex==1 && !Q.H(Q.Date(1)),"Tras cargar, el selector conserva la fecha sin marcarla como leída");
                yield return AimDate(0);if(blocked)yield break;
                for (int i = 0; i < 3; i++)
                {
                    if (i > 0) yield return AimDate(i);
                    if (blocked) yield break;
                    string id = Q.Date(i);
                    yield return WaitFor(() => Spot(id), 2);
                    var page = Spot(id);
                    if (!Check(page && lake.DateIndex == i, "El selector presenta " + Q.Dates[i])) yield break;
                    // TurnRecord activa el pliego al mínimo de luz. Esperar a que retire el tinte
                    // de cada material antes de documentar la placa y sus muescas.
                    var surfaces = page.GetComponentsInChildren<Renderer>();
                    var tint = new MaterialPropertyBlock();
                    bool Visible()
                    {
                        if (surfaces.Length == 0) return false;
                        foreach (var surface in surfaces)
                        {
                            if (!surface || !surface.enabled || !surface.gameObject.activeInHierarchy) return false;
                            int count = surface.sharedMaterials.Length;
                            for (int slot = 0; slot < count; slot++)
                            {
                                surface.GetPropertyBlock(tint, slot);
                                if (tint.HasColor("_BaseColor")) return false;
                            }
                        }
                        return true;
                    }
                    yield return WaitFor(Visible, 2);
                    if (!Check(Visible(), "Pliego sin fundido en TER · " + Q.Dates[i])) yield break;
                    yield return Photo("escritorio-TER-" + (i + 1));
                    yield return Read(id);
                    if (blocked) yield break;
                }
                yield return Use(Spot("sumergida.cotejo_reloj"));if(blocked)yield break;
                yield return Lines();if(blocked)yield break;
                if (!Check(!talk.IsRunning && spoken.Any(line=>line.Contains("mis hijos",System.StringComparison.OrdinalIgnoreCase)),
                    "Se escucha el testimonio del relojero antes de guardar"))yield break;
                yield return ReloadCheckpoint(Q.ClockCheckpoint);
                if (!blocked) Check(Q.H(Q.Front) && Q.H(Q.Side) && Q.H(Q.Register) &&
                    Enumerable.Range(0,3).All(i=>Q.H(Q.Date(i))) && Q.H(Q.Proof) &&
                    Notebook.Entries.Count(e=>e.Evidence.Id==Q.Proof)==1,"Prueba única de retención al cargar");
            }
        }
    }
}
#endif
