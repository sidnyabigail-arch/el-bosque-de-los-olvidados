#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Resonance;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;

namespace ElBosque.DevTools
{
    public sealed class GardenGuardianTest : RecorridoConMandoTest
    {
        static string folder;
        static bool situated, returnJourney;
        protected override string OutputFolder => folder;
        protected override string Title => "Las sujeciones y el testimonio de Cambio";
        GardenGuardian Encounter => FindAnyObjectByType<GardenGuardian>();
        GardenBinding[] Bindings => FindObjectsByType<GardenBinding>().OrderBy(b=>b.transform.position.x).ToArray();

        public static void Run(string output, bool afterAltar = false, bool returnToValdara = false)
        {
            folder=output;
            situated = !afterAltar;
            returnJourney = returnToValdara;
            Directory.CreateDirectory(output);
            Launch<GardenGuardianTest>();
        }

        IEnumerator CutAndRing(GardenBinding binding)
        {
            Vector3 knot = binding.transform.position;
            Vector3 foot = knot - binding.transform.forward * .64f;
            yield return Travel(foot,.22f);
            if (blocked) yield break;
            var combat = Motor.GetComponent<CatCombat>();
            for(int attempt=0;attempt<3 && binding.IsAlive;attempt++)
            {
                var aim = StickFor(Flat(knot - Motor.transform.position));
                yield return HoldState(new GamepadState { leftStick = aim }.WithButton(GamepadButton.West), .12f);
                yield return Wait(.65f);
            }
            if (!Check(binding.CanRelease && !binding.Freed,"El golpe despeja la raíz sin liberar el relieve · "+binding.name)) {blocked=true;yield break;}
            var pulse=Motor.GetComponent<ResonancePulse>();
            yield return WaitFor(()=>Encounter.Window && pulse.CooldownRemaining<=0 && !combat.BlocksPulse,14);
            yield return Press(GamepadButton.North);
            yield return WaitFor(()=>binding.Freed,1);
            if (!Check(binding.Freed,"El relieve responde al pulso en la ventana de descanso · "+binding.name)) blocked=true;
        }

        protected override IEnumerator Checks()
        {
            Bind();
            if (!Check(Encounter && Bindings.Length==3,"Están la Guardiana y los tres nudos")) yield break;
            if (situated)
            {
                if (!Check(!GardenGreenhouse.Finished && Spot(GardenGuardian.Stag).GetAvailability(Interactor,out _)==Availability.Hidden,
                    "Las astas no inician combate antes de acceder al altar")) yield break;
                foreach(string flag in new[]{GardenPassage.Started,GardenFountainLoop.Confirmed,GardenFawnInvestigation.Gate,
                    GardenFawnInvestigation.Classified,GardenFawnInvestigation.Conduit,GardenGreenhouse.Record,GardenGreenhouse.Altar}) GameState.SetFlag(flag);
                foreach(var old in FindObjectsByType<GardenRootSupport>())
                {
                    GameState.SetFlag(old.PersistentId+".abierto");
                    GameState.SetFlag(old.PersistentId);
                }
                if (returnJourney) GameState.SetFlag("nara_rutas_leidas");
                // Punto de partida junto al exterior del invernadero; toda la terraza se recorre a pie.
                Motor.Teleport(new Vector3(-5.35f,.05f,1.84f),Quaternion.Euler(0,140,0));
                yield return Frames(4);
            }
            if (!Check(GardenGreenhouse.Finished && !Encounter.InEncounter && !Encounter.AllFree &&
                Spot(GardenGuardian.Shrine).GetAvailability(Interactor,out _)==Availability.Hidden,
                "La salida está a salvo y el santuario espera el consentimiento")) yield break;
            yield return Route("Camino desde la fachada a la escalinata",
                P(-4.49f,.24f),P(-4.2f,-2.6f),P(-2.12f,-4.76f),P(.6f,-5.1f),
                P(3.65f,-3.05f),P(4.3f,.95f),P(3.05f,4.55f),P(1.80f,7.08f),P(1.80f,9.18f));
            if (blocked) yield break;
            yield return Use(Spot(GardenGuardian.Stag));
            if (blocked || !Check(Encounter.InEncounter && director.Target==CameraDirector.Mode.Iso && director.IsCameraSafe,
                "La Guardiana espera a que el gato se acerque en ISO estable")) yield break;
            Check(FindObjectsByType<GardenRootSupport>().All(s=>s.GetAvailability(Interactor,out _)==Availability.Hidden),
                "Durante el combate cada nudo deja de ofrecer la antigua investigación");
            yield return Wait(2.3f);
            var catHealth=Motor.GetComponent<Health>();
            int hearts=catHealth.Current;
            if (!Check(Encounter.Window && hearts>0,"El primer nudo permite practicar en reposo")) yield break;
            var bindings=Bindings;
            yield return CutAndRing(bindings[2]);
            if (blocked) yield break;
            Check(Encounter.BindingsLeft == 2 && !Encounter.MarkedByRoot(Motor.transform.position),
                "El primer surco permite aprender la esquiva sin hojas de la última raíz");
            yield return Photo("01-primer-surco");
            int rolls=Motor.GetComponent<CatCombat>().DodgesStarted;
            yield return HoldState(new GamepadState{leftStick=StickFor(Vector3.left)}.WithButton(GamepadButton.East),.20f);
            yield return Wait(.6f);
            Check(Motor.GetComponent<CatCombat>().DodgesStarted>rolls && catHealth.Current==hearts,
                "El mando permite esquivar la primera carga y conservar los corazones");
            yield return Route("Retirada por la escalinata",P(2.2f,9.55f),P(1.8f,8.6f),P(1.8f,6.25f));
            if (blocked || !Check(!Encounter.InEncounter && bindings[2].Freed,"La retirada conserva la primera sujeción")) yield break;
            Check(FindObjectsByType<GardenRootSupport>().All(s=>s.GetAvailability(Interactor,out _)==Availability.Ready && s.HoldSeconds==0),
                "Al retirarse vuelven las relecturas y las tres estelas siguen investigadas");
            yield return Reload("Una sujeción libre al pie de la terraza");
            if (blocked || !Check(Bindings[2].Freed && !Encounter.InEncounter,"Cargar vuelve a la terraza segura con el nudo libre")) yield break;
            yield return Route("Volver a la terraza",P(1.8f,9.18f));
            yield return Use(Spot(GardenGuardian.Stag));
            if (blocked) yield break;
            yield return CutAndRing(Bindings[0]);
            if (blocked) yield break;
            var center = GardenRootWarnings.Center;
            var stem = Flat(Bindings[1].transform.position-center).normalized*2.4f;
            Vector3 right = Quaternion.Euler(0,GardenRootWarnings.BranchAngle,0)*stem;
            Vector3 left = Quaternion.Euler(0,-GardenRootWarnings.BranchAngle,0)*stem;
            bool firstRight = Encounter.MarkedByRoot(center+right);
            Check(Encounter.BindingsLeft==1 && Encounter.MarkedByRoot(center+stem)
                && firstRight != Encounter.MarkedByRoot(center+left) && !Encounter.MarkedByRoot(center)
                && !Encounter.MarkedByRoot(center-stem), "La última estela señala dos hojas y deja libre el sector opuesto");
            Check(GardenGuardian.CurrentObjective.Contains("Queda una sujeción"), "La guía y las muescas cuentan solo las sujeciones que quedan");
            int beforeCharge = Motor.GetComponent<Health>().HitsTaken;
            yield return Photo("01b-ultima-raiz");
            yield return WaitFor(()=>Encounter.Window,4);
            Check(Motor.GetComponent<Health>().HitsTaken == beforeCharge+1,
                "Quedarse en el surco marcado descuenta un único impacto en la fase final");
            Check(Encounter.Window && !Encounter.MarkedByRoot(center+stem), "Los sectores se apagan durante el descanso");
            yield return WaitFor(()=>!Encounter.Window,7);
            Check(Encounter.MarkedByRoot(center+stem) && firstRight!=Encounter.MarkedByRoot(center+right)
                && firstRight==Encounter.MarkedByRoot(center+left), "La segunda embestida cambia de lado sin perder la referencia de la estela");
            yield return Travel(center - stem, .3f);
            if (blocked) yield break;
            yield return WaitFor(() => Encounter.Window, 4);
            if (!Check(Encounter.InEncounter && Encounter.Window && catHealth.Current > 0,
                "El gato sale del surco y espera el descanso antes del último nudo")) yield break;
            yield return CutAndRing(Bindings[1]);
            if (blocked || !Check(Encounter.AllFree && !director.CombatActive && !GameState.HasFlag(GardenGuardian.Consent),
                "Se sueltan las tres raíces. La Guardiana vive y todavía puede dar su consentimiento")) yield break;
            yield return Use(Spot(GardenGuardian.Stag));
            if (blocked || !Check(GameState.HasFlag(GardenGuardian.Consent),"Se escucha la petición de la Guardiana")) yield break;
            if (!Check(talk.IsRunning && talk.DefaultSpeaker=="Guardiana","La petición abre la conversación de la Guardiana con su propio plano")) yield break;
            yield return Photo("02-guardiana-libre");
            yield return Lines();
            yield return WaitFor(()=>!talk.IsRunning && director.IsCameraSafe && !director.CinematicActive,5);
            if (!Check(!talk.IsRunning && !director.CinematicActive,"Al cerrar el diálogo vuelve el mando en la terraza")) yield break;
            yield return Route("Desde la terraza hasta los cristales",P(2.8f,12.2f),P(1.8f,9.18f),P(1.8f,7.08f),
                P(3.05f,4.55f),P(4.3f,.95f),P(3.65f,-3.05f),P(2.0f,-5.7f),P(2.1f,-8.2f));
            if (blocked) yield break;
            yield return Use(Spot(GardenGuardian.Shrine));
            if (blocked) yield break;
            var hold=new GamepadState().WithButton(GamepadButton.North);
            if (GameSettings.ToggleResonance)
            {
                yield return Press(GamepadButton.North);
                yield return Wait(.50f);
                yield return Press(GamepadButton.North);
            }
            else yield return HoldState(hold,.74f);
            yield return Wait(.28f);
            if (!Check(!GameState.HasFlag(GardenGuardian.Change),"Un pulso interrumpido deja el sello pendiente")) yield break;
            if (GameSettings.ToggleResonance) yield return Press(GamepadButton.North);
            else yield return HoldState(hold,2.15f);
            yield return WaitFor(()=>GameState.HasFlag(GardenGuardian.Change),4);
            if (!Check(GameState.HasFlag(GardenGuardian.Change),"El sostén completo abre el santuario de Cambio")) yield break;
            if (!Check(Cutscene.AnyPlaying,"El testimonio inicia el corto de la última vuelta")) yield break;
            yield return Wait(.80f);
            if (situated)
            {
                yield return Press(GamepadButton.East);
                yield return WaitFor(()=>!Cutscene.AnyPlaying,3);
                if (!Check(!Cutscene.AnyPlaying,"Omitir con el mando cierra la proyección en el estado final")) yield break;
            }
            else
            {
                yield return Photo("03a-ultima-vuelta");
                yield return WaitFor(()=>!Cutscene.AnyPlaying,7);
                if (!Check(!Cutscene.AnyPlaying,"El agua y el brote completan la última vuelta sin omitirla")) yield break;
            }
            var loop=FindAnyObjectByType<GardenFountainLoop>();
            var echo=GameObject.Find("Mundo/Fuente/Cervatilla de la fuente");
            var figure=echo.transform.Find("Cervatilla");
            var lamps=echo.GetComponentsInChildren<Light>(true);
            Check(!loop.enabled && !figure.gameObject.activeInHierarchy && lamps.All(l=>!l.isActiveAndEnabled),
                "La fuente termina su última vuelta y apaga su grabación");
            yield return Photo("03-santuario-de-cambio");
            yield return Reload("El testimonio de Cambio");
            if (blocked) yield break;
            yield return WaitFor(()=>!FindAnyObjectByType<GardenFountainLoop>().enabled,6);
            Check(!GardenFawnInvestigation.TryLibraryGuide(out _,out _),
                "Con Cambio ya en el cuaderno la antigua pista de Lira cede el turno a la expedición");
            Check(Encounter.AllFree && GameState.HasFlag(GardenGuardian.Consent) &&
                Notebook.Entries.Count(e=>e.Evidence.Id==GardenGuardian.Change)==1 && !FindAnyObjectByType<GardenFountainLoop>().enabled,
                "La carga conserva el jardín liberado y una sola prueba de Cambio");
            if (returnJourney) yield return ReturnToValdara();
        }

        IEnumerator ReturnToValdara()
        {
            var guide = ValdaraGuide.Garden();
            if (!Check(guide.Target == GardenPassage.Sign && guide.Text.Contains("poste junto al arco"),
                "Con Cambio, la guía indica el poste de regreso a Valdara")) yield break;

            int hearts = Motor.GetComponent<Health>().Current;
            string bag = Bag();
            yield return Route("Del santuario al poste de Valdara",
                P(1.55f,-7.45f), P(-1.65f,-8.8f), P(-1.65f,-10.4f), P(-1.6f,-14.25f));
            if (blocked) yield break;
            yield return Photo("04-poste-de-regreso");
            yield return Use(Spot(GardenPassage.Sign));
            if (blocked) yield break;
            yield return WaitFor(() => SceneManager.GetActiveScene().name == "Valdara", 30);
            if (!Check(SceneManager.GetActiveScene().name == "Valdara",
                "El poste lleva a Valdara")) yield break;
            yield return Frames(6);
            Bind();
            yield return WaitFor(() => Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked, 8);

            var arch = Spot(GardenPassage.Map);
            if (!Check(arch && Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked &&
                Flat(Motor.transform.position - arch.transform.position).magnitude < 1.4f,
                "El regreso devuelve el mando bajo el arco de Lira")) yield break;
            var save = FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(() => save.SavesWritten > 0, 8);
            if (!Check(save.HasSave && save.SavesWritten > 0 && File.ReadAllText(save.FilePath).Contains("Llegada · Valdara"),
                "El punto de llegada queda guardado en Valdara")) yield break;
            yield return Photo("05-arco-de-lira");
            yield return Reload("Regreso del santuario de Cambio");
            if (blocked) yield break;
            Check(SceneManager.GetActiveScene().name == "Valdara" &&
                GameState.HasFlag(GardenGuardian.Change) &&
                Notebook.Entries.Count(e => e.Evidence.Id == GardenGuardian.Change) == 1 &&
                Bag() == bag && Motor.GetComponent<Health>().Current == hearts,
                "Recargar en Valdara conserva Cambio, el inventario y los corazones");

            var next = ValdaraGuide.Current(position: Motor.transform.position);
            bool knowsNext = SwampInvestigation.TryVillageGuide(false, out _, out var expeditionTarget);
            Check(knowsNext && next.Target == expeditionTarget && Spot(next.Target),
                "Tras volver con Cambio, Valdara señala el siguiente destino de la expedición");
        }
    }
}
#endif
