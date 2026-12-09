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
        static bool continuous, simulateCameraFault;
        protected override string OutputFolder => folder;
        protected override string Title => "El invernadero";
        public static void Run(string output,bool afterConduit=false)
        {
            folder = output;
            continuous = afterConduit; simulateCameraFault=false;
            Directory.CreateDirectory(output);
            Launch<GardenGreenhouseTest>();
        }
        public static void RunCameraFailure(string output)
        {
            folder=output; continuous=false; simulateCameraFault=true;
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
        IEnumerator Read(string id)
        {
            yield return Use(Spot(id));
            if (blocked) yield break;
            yield return WaitFor(()=>Inspecting,4);
            if (!Check(Inspecting,"La inscripción se puede leer en INS · "+id)) {blocked=true; yield break;}
            yield return Wait(.9f);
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
            yield return WaitFor(()=>!Circuit.Crossing && Circuit.Inside==entering && director.IsCameraSafe && !Motor.IsLocked,6);
            if (!Check(entering ? Interior : !Circuit.Inside && !Motor.IsLocked,"Cruce de umbral · "+id)) blocked=true;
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
                if (Motor.transform.position.z>6)
                    yield return Route("Bajar de la terraza",P(1.8f,9.18f),P(1.8f,7.08f),P(3.05f,4.55f),P(4.3f,.95f),P(3.65f,-3.05f),P(.6f,-5.1f));
                else yield return Route("Del arco sur al ramal oeste",P(-1.65f,-10.4f),P(-1.15f,-6.4f));
                yield return Route("Rodear la fuente hacia el invernadero",P(-2.12f,-4.76f),P(-4.2f,-2.6f),P(-4.49f,.24f),P(-5.12f,1.62f));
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
            yield return Photo("01-antesala");
            yield return Use(Spot(Glass.West));
            if (blocked) yield break;
            Check(Glass.PositionOf(Glass.West)==1,"El primer espejo conserva su posición discreta");
            yield return Passage(Glass.Exit,false);
            if (blocked) yield break;
            yield return Reload("Fuera del invernadero con un espejo dirigido");
            if (blocked) yield break;
            Check(Glass.PositionOf(Glass.West)==1,"El ajuste permanece al salir y cargar");
            yield return Passage(Glass.Entrance,true);
            if (blocked) yield break;
            yield return Use(Spot(Glass.East));
            if (blocked) yield break;
            yield return Wait(.65f);
            Check(!Circuit.ArchiveLit && !GameState.Reached(Glass.Lit),"Desviar un haz a la otra pared deja el cilindro apagado");
            yield return Use(Spot(Glass.East));
            yield return Use(Spot(Glass.Selector));
            if (blocked) yield break;
            yield return Wait(.7f);
            Check(!Circuit.ArchiveLit && !GameState.Reached(Glass.Lit),"Acertar por tanteo conserva la lectura del desgaste");
            yield return Read(Glass.Wear);
            if (blocked) yield break;
            yield return WaitFor(()=>GameState.Reached(Glass.Lit),2);
            if (!Check(Circuit.ArchiveLit && GameState.Reached(Glass.Lit) && !Glass.Open,"Los haces y el desgaste dan acceso al registro, la reja sigue cerrada")) yield break;
            yield return Photo("02-circuito-iluminado");
            yield return Read(Glass.Record);
            if (blocked) yield break;
            yield return Wait(1.3f);
            if (!Check(Glass.Open && !Glass.Finished && !GateBlocks(),"Al leer la conversación se abre el paso al altar")) yield break;
            yield return Read(Glass.Altar);
            if (blocked) yield break;
            yield return Reload("El sello del altar");
            if (blocked) yield break;
            Check(Circuit.ArchiveLit && Glass.Finished && Glass.Open && Circuit.Inside,"La recarga devuelve al altar dentro de la sala abierta");
            yield return Read(Glass.Record);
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
