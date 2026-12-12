#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using Glass = ElBosque.Mission.GardenGreenhouse;

namespace ElBosque.DevTools
{
    public sealed class GardenGreenhouseTest : RecorridoConMandoTest
    {
        static string folder;
        static bool continuous, simulateCameraFault, mirrorOnly;
        protected override string OutputFolder => folder;
        protected override string Title => "El invernadero";
        public static void Run(string output, bool afterConduit = false, bool stopAfterMirror = false)
        {
            folder = output;
            continuous = afterConduit || stopAfterMirror;
            mirrorOnly = stopAfterMirror;
            simulateCameraFault = false;
            Directory.CreateDirectory(output);
            Launch<GardenGreenhouseTest>();
        }
        public static void RunCameraFailure(string output)
        {
            folder=output; continuous=false; simulateCameraFault=true; mirrorOnly=false;
            Directory.CreateDirectory(output); Launch<GardenGreenhouseTest>();
        }
        Glass Circuit => FindAnyObjectByType<Glass>();
        bool GateBlocks()
        {
            Vector3 lower = Circuit.transform.TransformPoint(new Vector3(0,.23f,3));
            return Physics.CheckCapsule(lower,lower+Vector3.up*.43f,.17f,~0,QueryTriggerInteraction.Ignore);
        }
        bool Interior => Circuit && Circuit.Inside && director.Zone && director.Zone.ZoneId == Glass.Zone &&
            director.Target == CameraDirector.Mode.Ter && director.IsCameraSafe && !Circuit.Crossing;
        GardenGlassFeedback Feedback => FindAnyObjectByType<GardenGlassFeedback>();
        IEnumerator Read(string id,string photo=null,float gestureAt=0,System.Func<bool> atGesture=null,string gestureCheck=null)
        {
            yield return Use(Spot(id));
            if (blocked) yield break;
            yield return WaitFor(()=>Inspecting,4);
            if (!Check(Inspecting,"La inscripción se puede leer en INS · "+id)) {blocked=true; yield break;}
            if (gestureAt>0)
            {
                // A medio gesto (el giro del cilindro, el destello del desgaste): toma y comprobación.
                yield return Wait(gestureAt);
                if (photo!=null) yield return Photo(photo+"-gesto");
                if (atGesture!=null) Check(atGesture(),gestureCheck);
                yield return Wait(Mathf.Max(.1f,.9f-gestureAt));
            }
            else yield return Wait(.9f);
            if (photo!=null) yield return Photo(photo);
            yield return Press(GamepadButton.East);
            yield return WaitFor(()=>!director.ActiveInspection && director.IsCameraSafe,4);
            if (!Check(GameState.Reached(id),"Lectura persistente · "+id)) blocked=true;
        }
        IEnumerator Passage(string id,bool entering)
        {
            var threshold = Spot(id);
            if (entering && threshold)
            {
                // El motor sube la rampa físicamente. A la altura del sendero la rampa
                // parece un obstáculo al tanteo horizontal que usa Use para muebles.
                Vector3 step = threshold.InteractionPoint - threshold.transform.forward * .56f;
                yield return Travel(step,.20f,threshold,false);
                if (blocked) yield break;
            }
            yield return Use(threshold);
            if (blocked) yield break;
            // El asentamiento del umbral tiene una salvaguarda en tiempo real. En batch pueden
            // pasar decenas de segundos simulados antes del final de esa salvaguarda.
            double deadline = Time.realtimeSinceStartupAsDouble + TravelArrival.MaximumWait + 6;
            bool ready() => !Circuit.Crossing && !Motor.IsLocked && director.IsCameraSafe &&
                (entering ? Interior : !Circuit.Inside);
            while(!ready() && Time.realtimeSinceStartupAsDouble < deadline) yield return null;
            if (!Check(ready(),$"Cruce de umbral · {id} · interior={Circuit.Inside}, paso={Circuit.Crossing}, " +
                $"cámara={director.Target}/{director.Zone?.ZoneId}, segura={director.IsCameraSafe}, bloqueado={Motor.IsLocked}")) blocked=true;
        }
        static LineRenderer Signal(Transform room,string name) => room.Find(name)?.GetComponent<LineRenderer>();
        static bool Drawn(LineRenderer line) => line && line.enabled && line.gameObject.activeInHierarchy &&
            line.positionCount>1 && line.widthMultiplier>0 && line.sharedMaterial && line.sharedMaterial.shader.isSupported;
        static bool Hits(LineRenderer beam,Transform point) => Drawn(beam) &&
            Vector3.Distance(beam.transform.TransformPoint(beam.GetPosition(beam.positionCount-1)),point.position)<.01f;

        IEnumerator UnlitMirror()
        {
            var room=Circuit.transform;
            var index=Signal(room,"Salida del segundo espejo");
            var wall=Signal(room,"Incidencia en el vidrio");
            var first=Signal(room,"Conducto iluminado reflectedWest");
            var second=Signal(room,"Conducto iluminado reflectedEast");
            if (!index || !wall || !first || !second) { Stop("Faltan los indicadores del circuito de espejos"); yield break; }
            int initial=Glass.PositionOf(Glass.East);
            Vector3 dir=index.transform.forward, hit=wall.transform.position;
            yield return Use(Spot(Glass.East));
            if (blocked) yield break;
            yield return Wait(.21f);
            Check(Glass.PositionOf(Glass.East)==(initial+1)%3 && Drawn(index) && !index.loop &&
                Vector3.Angle(dir,index.transform.forward)>30,
                "Sin alimentación también gira la punta del indicador del espejo del cilindro");
            Check(!second.enabled && Drawn(wall) && Hits(first,wall.transform) &&
                Vector3.Distance(hit,wall.transform.position)<.01f && !Circuit.ArchiveLit,
                "El segundo espejo sin luz no emite un haz ni desplaza la incidencia del primero");
            yield return Photo("01b-espejo-sin-luz");
            // Completar una vuelta con el mando. La ruta de campaña retoma sus posiciones originales.
            yield return Use(Spot(Glass.East));
            yield return Use(Spot(Glass.East));
            if (blocked) yield break;
            yield return Wait(.35f);
            Check(Glass.PositionOf(Glass.East)==initial && Vector3.Angle(dir,index.transform.forward)<.5f &&
                !GameState.Reached(Glass.Lit),"La vuelta de prueba devuelve el espejo a la muesca inicial");
        }

        IEnumerator DirectBeam()
        {
            // Recuperar las referencias de la escena recién cargada, nunca las de la primera entrada.
            var room=Circuit.transform;
            var index=Signal(room,"Salida del segundo espejo");
            var wall=Signal(room,"Incidencia en el vidrio");
            var second=Signal(room,"Conducto iluminado reflectedEast");
            var toSelector=Signal(room,"Conducto al índice estacional");
            var season=Signal(room,"Estación señalada");
            var lens=room.Find("Lente encendida");
            if (!index || !wall || !second || !toSelector || !season || !lens)
            { Stop("No se recuperaron las señales de los espejos al cargar"); yield break; }
            Vector3 miss=wall.transform.position;
            Check(Drawn(index) && index.loop && Drawn(wall) && Hits(second,wall.transform) &&
                !lens.gameObject.activeInHierarchy && !toSelector.enabled,
                "Al recargar, la luz ya atraviesa el segundo espejo y termina en el vidrio");
            yield return Use(Spot(Glass.East));
            if (blocked) yield break;
            yield return Wait(.65f);
            Check(Drawn(wall) && Hits(second,wall.transform) && Vector3.Distance(miss,wall.transform.position)>1f &&
                !lens.gameObject.activeInHierarchy && !toSelector.enabled,
                "Al girar, el segundo haz y su punto de incidencia cambian juntos a otro paño del vidrio");
            Check(!Circuit.ArchiveLit && !GameState.Reached(Glass.Lit),"Desviar un haz a la otra pared deja el cilindro apagado");
            yield return Photo("01c-espejo-con-luz");
            yield return Use(Spot(Glass.East));
            if (blocked) yield break;
            yield return Wait(.21f);
            Check(!wall.enabled && lens.gameObject.activeInHierarchy && Hits(second,lens) && Drawn(toSelector) &&
                Drawn(season) && season.loop && Hits(toSelector,season.transform) && !Circuit.ArchiveLit,
                "El reflejo alcanza el receptor y continúa a la estación elegida, sin adelantar el archivo");
            Vector3 previous=season.transform.position;
            yield return Use(Spot(Glass.Selector));
            if (blocked) yield break;
            yield return Wait(.7f);
            Check(Glass.PositionOf(Glass.Selector)==1 && Vector3.Distance(previous,season.transform.position)>.15f &&
                Hits(toSelector,season.transform),"El último tramo acompaña a la aguja al cambiar de estación");
        }

        IEnumerator CrossRegion(string passage, string scene)
        {
            yield return Use(Spot(passage));
            if (blocked) yield break;
            yield return WaitFor(() => SceneManager.GetActiveScene().name == scene, 30);
            if (SceneManager.GetActiveScene().name != scene)
            {
                Stop("El viaje no llegó a " + scene);
                yield break;
            }
            yield return Frames(5);
            Bind();
            yield return WaitFor(() => Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked, 8);
            if (!Check(Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked,
                "El viaje con el primer espejo orientado devuelve el mando en " + scene)) blocked = true;
        }

        IEnumerator ReturnWithMirror()
        {
            yield return Route("Del invernadero al poste de regreso", P(-4.49f,.24f), P(-4.2f,-2.6f),
                P(-2.12f,-4.76f), P(-1.15f,-6.4f), P(-1.65f,-10.4f), P(-1.6f,-14.25f));
            if (blocked) yield break;
            yield return CrossRegion(GardenPassage.Sign, "Valdara");
            if (blocked) yield break;
            yield return Reload("En Valdara con el primer espejo orientado");
            if (blocked) yield break;
            var guide = ValdaraGuide.Current(position: Motor.transform.position);
            if (!Check(guide.Target == GardenPassage.Map && guide.Text.Contains("invernadero") &&
                GameState.HasFlag(GardenFawnInvestigation.ToldLira) && Glass.PositionOf(Glass.West) == 1,
                "La partida de Valdara recuerda el espejo y dirige al arco sin repetir la visita a Lira"))
            {
                blocked = true;
                yield break;
            }
            yield return CrossRegion(GardenPassage.Map, GardenPassage.Garden);
            if (blocked) yield break;
            if (!Check(Circuit && !Circuit.Inside && Glass.PositionOf(Glass.West) == 1 &&
                !GameState.Reached(Glass.Lit) && !Glass.Open && !Glass.Finished &&
                ValdaraGuide.Garden().Target == Glass.Entrance && Notebook.Objective == Glass.GuideText &&
                !Notebook.Objective.Contains("contarle"),
                "Al volver al Jardín se conserva el espejo y el cuaderno indica el invernadero sin adelantar el circuito"))
            {
                blocked = true;
                yield break;
            }
            yield return ApproachGreenhouse();
        }

        IEnumerator ApproachGreenhouse()
        {
            if (Motor.transform.position.z > 6)
                yield return Route("Bajar de la terraza", P(1.8f,9.18f), P(1.8f,7.08f), P(3.05f,4.55f),
                    P(4.3f,.95f), P(3.65f,-3.05f), P(.6f,-5.1f));
            else
                yield return Route("Del arco sur al ramal oeste", P(-1.65f,-10.4f), P(-1.15f,-6.4f));
            if (blocked) yield break;
            yield return Route("Rodear la fuente hacia el invernadero", P(-2.12f,-4.76f), P(-4.2f,-2.6f),
                P(-4.49f,.24f), P(-5.12f,1.62f));
        }

        protected override IEnumerator Checks()
        {
            if(simulateCameraFault)
            {
                Bind();
                var marker=typeof(CameraDirector).GetField("transitioning",
                    System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic);
                if(!Check(marker!=null,"Disponible el estado de transición para simular que la cámara no termina"))yield break;
                bool before=(bool)marker.GetValue(director);
                bool enabled=director.enabled;
                try
                {
                    director.enabled=false;marker.SetValue(director,true);
                    Circuit.Pass(true);
                    if(!Check(Circuit.Crossing && Motor.IsLocked,"El umbral retiene al gato durante el fundido"))yield break;
                    yield return WaitFor(()=>!Circuit.Crossing,5.2f);
                    Check(!Circuit.Crossing && !Motor.IsLocked,"Una cámara que no termina su transición devuelve el mando tras la espera acotada");
                    Check(director.IsCameraSafe && !Circuit.Inside && director.Target==CameraDirector.Mode.Iso && Reader.IsGameplay,
                          "La llegada exterior recupera la cámara ISO y el control de exploración");
                }
                finally{marker.SetValue(director,before);director.enabled=enabled;}
                Vector3 startPosition=Motor.transform.position;
                foreach(var way in new[]{Vector3.forward,Vector3.left,Vector3.right,Vector3.back})
                {
                    if(!Motor.IsSpaceFree(startPosition+way*.38f)) continue;
                    yield return Hold(StickFor(way),.3f);
                    if(Flat(Motor.transform.position-startPosition).magnitude>.12f) break;
                }
                Check(Flat(Motor.transform.position-startPosition).magnitude>.12f,"El stick desplaza al gato desde la llegada recuperada");
                yield break;
            }
            if (!Check(SceneManager.GetActiveScene().name==GardenPassage.Garden,"El ensayo se inicia en JardinUltimo")) yield break;
            Bind();
            bool talked=GameState.HasFlag(GardenFawnInvestigation.ToldLira);
            if (continuous)
            {
                if (!Check(Circuit && Glass.Available && !GameState.Reached(Glass.Lit),
                    "Regreso al invernadero desde el conducto investigado")) yield break;
                if (mirrorOnly && !Check(talked && !Glass.Open && !Glass.Finished &&
                    Glass.PositionOf(Glass.West) == 0 && Glass.PositionOf(Glass.East) == 0 &&
                    Glass.PositionOf(Glass.Selector) == 0,
                    "Lira conoce el conducto y las monturas siguen en su posición inicial")) yield break;
                yield return ApproachGreenhouse();
                if(blocked) yield break;
            }
            else
            {
                if (!Check(Circuit && !Glass.Available && !GameState.Reached(Glass.Lit),"Escena instalada, partida situada anterior al conducto")) yield break;
                Check(Spot(Glass.Entrance).GetAvailability(Interactor,out _) == Availability.Hidden,"La puerta no adelanta el hallazgo de las raíces");
                foreach (string key in new[]{GardenPassage.Started,GardenFountainLoop.Confirmed,GardenRootSupport.Complete,
                    GardenFawnInvestigation.Classified,GardenFawnInvestigation.Conduit}) GameState.SetFlag(key);
                Check(!talked && GardenFawnInvestigation.GuideTarget==Glass.Entrance,"Se puede seguir la pista antes de hablar con Lira");
                Motor.Teleport(new Vector3(-5.12f,.04f,1.62f),Quaternion.Euler(0,-40,0));
                yield return Frames(6);
            }
            yield return Passage(Glass.Entrance,true);
            if (blocked) yield break;
            Check(!Circuit.ArchiveLit && !Glass.Open && GateBlocks() && Spot(Glass.Record).GetAvailability(Interactor,out _)==Availability.Hidden,
                "La reja y el registro empiezan cerrados");
            if (!mirrorOnly)
            {
                yield return Photo("01-antesala");
                yield return UnlitMirror();
                if (blocked) yield break;
            }
            yield return Use(Spot(Glass.West));
            if (blocked) yield break;
            Check(Glass.PositionOf(Glass.West)==1,"El primer espejo conserva su posición discreta");
            yield return Passage(Glass.Exit,false);
            if (blocked) yield break;
            yield return Reload("Fuera del invernadero con un espejo dirigido");
            if (blocked) yield break;
            Check(Glass.PositionOf(Glass.West)==1,"El ajuste permanece al salir y cargar");
            if (continuous && talked)
            {
                yield return ReturnWithMirror();
                if (blocked) yield break;
            }
            yield return Passage(Glass.Entrance,true);
            if (blocked) yield break;
            if (mirrorOnly)
            {
                Check(Interior && Glass.PositionOf(Glass.West) == 1 && !Circuit.ArchiveLit &&
                    !Glass.Open && GateBlocks() && GameState.HasFlag(GardenFawnInvestigation.ToldLira),
                    "El regreso desde Valdara conserva el espejo, la reja cerrada y la conversación con Lira");
                yield return Photo("01-regreso-con-el-espejo-orientado");
                yield break;
            }
            yield return DirectBeam();
            if (blocked) yield break;
            Check(!Circuit.ArchiveLit && !GameState.Reached(Glass.Lit),"Acertar por tanteo conserva la lectura del desgaste");
            Check(Glass.GuideTarget == Glass.Wear && Glass.GuideText.Contains("placa"),
                "Con el haz en el selector, la guía señala la placa que falta inspeccionar");
            yield return Read(Glass.Wear,"ins-desgaste",.35f,()=>Feedback && Feedback.Glinting,"El parche pulido destella al examinar el desgaste");
            if (blocked) yield break;
            yield return WaitFor(()=>GameState.Reached(Glass.Lit),2);
            if (!Check(Circuit.ArchiveLit && GameState.Reached(Glass.Lit) && !Glass.Open,"Los haces y el desgaste dan acceso al registro, la reja sigue cerrada")) yield break;
            yield return Photo("02-circuito-iluminado");
            yield return Read(Glass.Record,"ins-cilindro",.45f,()=>Feedback && Feedback.Turning,"El cilindro da su vuelta al examinarlo");
            if (blocked) yield break;
            yield return Wait(1.3f);
            if (!Check(Glass.Open && !Glass.Finished && !GateBlocks(),"Al leer la conversación se abre el paso al altar")) yield break;
            yield return Photo("02b-reja-abierta");
            yield return Read(Glass.Altar,"ins-altar");
            if (blocked) yield break;
            yield return Reload("El sello del altar");
            if (blocked) yield break;
            Check(Circuit.ArchiveLit && Glass.Finished && Glass.Open && Circuit.Inside,"La recarga devuelve al altar dentro de la sala abierta");
            // Movimiento reducido: la misma lectura no gira el cilindro ni destella el parche (queda el sonido, que informa).
            bool reducedBefore=ElBosque.Vfx.Vfx.ReducedMotion;
            ElBosque.Vfx.Vfx.ReducedMotion=true;
            yield return Read(Glass.Record,null,.45f,()=>Feedback && !Feedback.Turning,"Con movimiento reducido el cilindro no gira");
            ElBosque.Vfx.Vfx.ReducedMotion=reducedBefore;
            if (blocked) yield break;
            Check(Notebook.Entries.Count(e=>e.Evidence.Id=="jardin_peticion_guardiana")==1,"Releer conserva una sola prueba con procedencia");
            yield return Photo("03-registro-y-altar");
            yield return Passage(Glass.Exit,false);
            Check(!blocked && Glass.Finished && GameState.HasFlag(GardenFawnInvestigation.ToldLira)==talked,
                "Salida libre con el testimonio sin alterar la visita a Lira");
        }
    }
}
#endif
