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

        IEnumerator Read(string id)
        {
            var spot=Spot(id) as InspectionPoint;
            yield return Use(spot);
            if(blocked)yield break;
            yield return WaitFor(()=>Inspecting,5);
            Check(Inspecting,"INS desde la posición física · "+id);
            yield return Wait(1.25f);yield return Photo(id);
            yield return Press(GamepadButton.East);
            yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe,5);
            if(!Check(Q.H(id),"Registro archivado · "+id))blocked=true;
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
            if(route=="planos")
            {
                yield return Read(Q.MapOld);yield return Read(Q.MapNow);
                var chapter=FindAnyObjectByType<Q>();
                Check(chapter.GuideTarget()=="sumergida.manivela","La ayuda conduce al torno antes de revelar la solución");
                yield return Use(Spot("sumergida.marca_calle")); Check(!Q.H(Q.MapMatched),"Equivocarse de plano permite otra lectura");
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
                yield return Use(Spot("sumergida.marca_pasarela"));Check(Q.H(Q.MapMatched),"Las marcas del recinto permiten reconocer la pasarela del presente");
                yield return Reload("El nivel bajo y el plano contrastado");
                Check(Q.H(Q.Low)&&Q.H(Q.MapMatched),"Se conservan el nivel elegido y la identificación del plano");
                yield return PierToGate(false);if(blocked)yield break;
                yield return Use(Spot("sumergida.pieza"));yield return Photo("cajon-estanco");
                var ladder=FindObjectsByType<ContextualStep>().First(s=>s.Prompt.StartsWith("Volver al rellano"));
                yield return Use(ladder);yield return Wait(.7f);Check(Motor.transform.position.y>1f,"El peldaño rescata al gato por la escala seca");
                yield return PierToGate(true);if(blocked)yield break;
                yield return PierToRefuge(false);if(blocked)yield break;
                var pump=Spot("sumergida.bomba");yield return Use(pump);if(blocked)yield break;
                yield return HoldState(new GamepadState().WithButton(GamepadButton.South),1.1f);
                Check(Q.H(Q.Pump),"Mantener repara la bomba");
                yield return Route("Escalones del huerto",P(-10.7f,7.2f),P(-10.7f,7.6f),P(-10.7f,9.8f),P(-10.7f,10.2f));
                yield return Use(Spot("sumergida.habitante"));yield return Lines();
                yield return Read(Q.Register);yield return Reload("Refugio con pieza y registro");
                Check(Q.H(Q.Pump)&&Q.H(Q.Refuge)&&Q.H(Q.Part)&&Q.H(Q.Register),"Bomba, ancla y documento sobreviven al guardado");yield break;
            }
            if(route=="barquero")
            {
                yield return Use(Spot("sumergida.salida_terraza"));yield return Wait(.9f);
                yield return Route("Deshacer la pasarela alta",P(7.9f,6.8f),P(7.3f,5.3f),P(7.1f,4.8f),P(6.4f,4.3f),
                    P(5.2f,3.8f),P(3.8f,4.2f),P(2.1f,3.5f),P(.4f,2.2f),P(-.4f,1.3f),P(-1.4f,-.5f),
                    P(-.5f,-1.7f),P(.6f,-3.2f),P(-.7f,-5.1f),P(-.9f,-6.5f),P(-.5f,-8.2f),P(-.2f,-11.6f),P(-.3f,-12.6f),P(.3f,-14.1f),P(.9f,-13.9f));
                yield return Use(Spot("sumergida.encuentro_barquero"));if(blocked)yield break;
                yield return WaitFor(()=>FindAnyObjectByType<SaveSystem>().LastLabel.Contains("Antes del Barquero"),4);
                Check(Q.H(Q.BeforeBoat) && !Q.H(Q.Freed),"Checkpoint antes de tocar un solo nudo");
                var q=FindAnyObjectByType<Q>();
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
                for(int i=0;i<3;i++)
                {
                    var deck=GameObject.Find("Plataforma del Barquero "+(i+1)).transform;
                    yield return Travel(deck.position+Vector3.forward*.36f,.18f);if(blocked)yield break;
                    yield return WaitFor(()=>q.AlarmTime>1.70f && q.AlarmTime<2.46f,8f);
                    yield return Photo("orden-"+(i+1));
                    for(int attempt=0;attempt<4&&!Q.H("sumergida_esquiva_"+i);attempt++)
                    {
                        yield return WaitFor(()=>q.AlarmTime>2.42f && q.AlarmTime<2.51f,7);
                        yield return HoldState(new GamepadState{leftStick=StickFor(Vector3.left)}.WithButton(GamepadButton.East),.07f);
                        yield return Wait(.48f);
                        if(!Q.H("sumergida_esquiva_"+i))yield return Travel(deck.position+Vector3.forward*.30f,.2f);
                    }
                    if(!Check(Q.H("sumergida_esquiva_"+i),"Esquiva física del tirón "+(i+1)))yield break;
                    var step=FindObjectsByType<ContextualStep>().First(o=>o.Prompt=="Trepar al peldaño "+(i+1));
                    yield return Use(step);yield return Wait(.67f);
                    yield return WaitFor(()=>q.AlarmTime>2.7f && q.AlarmTime<4.4f,7);
                    yield return Press(GamepadButton.North);yield return Wait(.72f);
                    if(!Check(Q.H(Q.Order(i)),"El pulso libera un único nudo desde lo alto"))yield break;
                    var lines=FindObjectsByType<LineRenderer>(FindObjectsInactive.Include).Where(l=>l.name.StartsWith("Cuerda de la orden ")).ToArray();
                    Check(lines.Length==3 && lines.Count(l=>l.enabled)==2-i,"Sólo se suelta la cuerda cortada");
                    yield return Photo("despues-del-nudo-"+(i+1));
                }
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
                var grip=Spot("sumergida.agarre");
                yield return Use(grip);yield return Wait(.65f);
                Check(!Q.H(Q.Ascended)&&Motor.transform.position.y<1.25f,"Soltar el primer agarre devuelve al borde bajo");
                yield return Use(grip);yield return HoldState(new GamepadState().WithButton(GamepadButton.South),1.85f);
                if(!Check(Q.H(Q.Ascended),"Mantener completa el primer ascenso"))yield break;
                yield return Read(Q.Plaque);yield return Photo("placa-del-camino");
                yield return PierToRefuge(false);if(blocked)yield break;
                yield return Route("Terraza de la carta",P(-10.7f,7.2f),P(-10.7f,7.6f),P(-10.7f,9.8f),P(-10.7f,10.2f));
                yield return Read(Q.Letter);yield return Use(Spot("sumergida.cotejo_ruta"));yield return Reload("Placa y carta de Nara cotejadas");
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
                yield return Reload("Primera llegada a las Cumbres del Eco");
                yield break;
            }
            if(route=="reloj")
            {
                yield return Route("Bajar la terraza",P(-10.7f,9.8f),P(-10.7f,7.6f),P(-10.8f,6.8f));
                yield return PierToRefuge(true);if(blocked)yield break;
                yield return PierToGate(false);if(blocked)yield break;
                yield return Route("Subir a casa del relojero",P(7.1f,-3),P(7.2f,-.7f),P(7.6f,1),P(7.7f,3.3f),P(7.7f,4.6f),P(7.3f,5.3f),P(7.9f,6.8f));
                yield return Use(Spot("sumergida.puerta_frontal"));yield return Wait(1);
                Check(director.Zone && director.Zone.ZoneId=="sumergida.casa_relojero","La entrada frontal conduce al taller TER");
                yield return Use(Spot("sumergida.salida_costado"));yield return Wait(1);yield return Use(Spot("sumergida.puerta_costado"));yield return Wait(1);
                Check(Q.H(Q.Front)&&Q.H(Q.Side),"Ambos accesos quedan abiertos desde sus propias plataformas");
                var stairs=GameObject.Find("Interior de la casa del relojero").transform;
                foreach(float z in new[]{-.70f,-.46f,-.19f,.08f,.35f,.80f})yield return Travel(stairs.TransformPoint(new Vector3(-1.53f,.05f,z)),.14f);
                var lake=FindAnyObjectByType<Q>();
                var compare=Spot("sumergida.cotejo_reloj");
                Check(compare.GetAvailability(Interactor,out _)==Availability.Blocked,"Antes de leer tres fechas el cotejo explica qué falta");
                yield return Use(Spot("sumergida.selector"));yield return Wait(.45f);
                yield return Reload("Segundo registro seleccionado sin leer");
                lake=FindAnyObjectByType<Q>();
                Check(lake.DateIndex==1 && !Q.H(Q.Date(1)),"Tras cargar, el selector conserva la fecha sin marcarla como leída");
                yield return Use(Spot("sumergida.selector"));yield return Wait(.42f);
                yield return Use(Spot("sumergida.selector"));yield return Wait(.42f);
                for(int i=0;i<3;i++)
                {
                    yield return Photo("escritorio-TER-"+(i+1));
                    yield return Read(Q.Date(i));if(blocked)yield break;
                    if (i!=2)
                    {
                        yield return Use(Spot("sumergida.selector"));
                        int siguiente=i+1;
                        yield return WaitFor(()=>Spot(Q.Date(siguiente)),2);
                    }
                }
                yield return Use(Spot("sumergida.cotejo_reloj"));yield return Lines();
                yield return Reload("Tres fechas cotejadas");
                Check(Q.H(Q.Proof) && Notebook.Entries.Count(e=>e.Evidence.Id==Q.Proof)==1,"Prueba única de retención al cargar");
            }
        }
    }
}
#endif
