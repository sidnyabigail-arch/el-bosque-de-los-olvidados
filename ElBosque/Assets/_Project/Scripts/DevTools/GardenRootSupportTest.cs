#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    public sealed class GardenRootSupportTest : RecorridoConMandoTest
    {
        static string folder;
        static bool reverse, continuous;
        protected override string OutputFolder => folder;
        protected override string Title => "Las piedras de la terraza";
        public static void Run(string output, bool eastFirst = false,bool afterMap = false)
        {
            folder = output;
            reverse = eastFirst;
            continuous = afterMap;
            Directory.CreateDirectory(folder);
            Launch<GardenRootSupportTest>();
        }
        protected override IEnumerator Checks()
        {
            Bind();
            var stations = FindObjectsByType<GardenRootSupport>(FindObjectsInactive.Include);
            if (!Check(stations.Length == 3 && stations.All(s => s.GetAvailability(Interactor, out _) == Availability.Hidden),
                    "La partida situada anterior al cotejo de la tiza oculta las tres interacciones")) yield break;
            if (continuous)
            {
                if (!Check(GameState.HasFlag(GardenPassage.Started) && !GameState.Reached(GardenFountainLoop.Observed),
                    "El viaje por el mapa activó la expedición y todavía no se ha observado la fuente")) yield break;
            }
            else GameState.SetFlag(GardenPassage.Started);
            yield return Route("Del arco a la losa", P(-1.65f,-8.5f), P(.30f,-5.3f), P(0f,-4.45f));
            if (blocked) yield break;
            var loop = FindAnyObjectByType<GardenFountainLoop>();
            yield return Use(loop);
            yield return WaitFor(() => GameState.HasFlag(GardenFountainLoop.Observed), 12);
            var chalk = FindObjectsByType<MeshFilter>(FindObjectsInactive.Include).First(f => f.name == "Marca de tiza del gato");
            var original = chalk.sharedMesh;
            yield return Use(loop);
            yield return WaitFor(() => Cutscene.AnyPlaying, 4);
            if (!Check(Cutscene.AnyPlaying && loop.ChalkVisible, "El corto enfoca la huella recién dibujada")) yield break;
            yield return Wait(.7f);
            var drawn = chalk.sharedMesh.GetIndexCount(0);
            if (!GameSettings.ReducedMotion)
                Check(drawn > 0 && drawn < original.GetIndexCount(0), "La tiza traza la huella poco a poco sobre la losa");
            yield return Press(GamepadButton.East);
            yield return WaitFor(() => !Cutscene.AnyPlaying && Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked, 1.5f);
            Check(chalk.sharedMesh == original, "Omitir deja en la losa la huella completa");
            if (!Check(!Cutscene.AnyPlaying && Reader.IsGameplay && !Motor.IsLocked && GameState.IsConsumed(GardenFountainLoop.ChalkFilm),
                "Omitir el plano devuelve el mando antes del final natural y conserva la huella")) yield break;
            yield return WaitFor(() => loop.CanCompare, 12);
            yield return Use(loop);
            if (blocked || !Check(GameState.HasFlag(GardenFountainLoop.Confirmed) && loop.ChalkVisible,
                "La huella del gato sigue en la losa al repetirse el agua")) yield break;
            var path = GameObject.Find("Mundo/Fuente/La luz que repite/Flores hacia la terraza");
            var bulbs = path.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            var beds = Enumerable.Range(1,4).Select(i => bulbs.SingleOrDefault(b => b.name == "Corolas del camino "+i)).ToArray();
            var trail = bulbs.Where(b => b.name == "Corolas bajas hacia el siguiente macizo").ToArray();
            if (!Check(beds.All(b => b && b.enabled && b.gameObject.activeInHierarchy) && trail.Length == 4 &&
                trail.All(b => b.enabled && b.gameObject.activeInHierarchy), "Cuatro macizos y cuatro corolas bajas visibles después del cotejo")) yield break;
            var ordered = beds.Concat(trail).ToArray();
            float[] peak = new float[ordered.Length];
            float[] floor = Enumerable.Repeat(100f,ordered.Length).ToArray();
            int cycle = loop.Cycles;
            while (loop.Cycles <= cycle + 1)
            {
                for (int i=0; i<ordered.Length; i++)
                {
                    float weight=ordered[i].GetBlendShapeWeight(0);
                    peak[i]=Mathf.Max(peak[i],weight);
                    floor[i]=Mathf.Min(floor[i],weight);
                }
                yield return null;
            }
            Check(peak.Take(4).All(p => p > 98f) && floor.Take(4).All(p => p < 2f),
                "Los cuatro macizos abren y cierran en el ciclo de la fuente");
            bool reduced=ElBosque.Vfx.Vfx.ReducedMotion;
            Check(Enumerable.Range(4,4).All(i=>reduced ? Mathf.Abs(peak[i]-82f)<1 && Mathf.Abs(floor[i]-82f)<1 :
                peak[i]>98f && Mathf.Abs(floor[i]-55f)<2), reduced ?
                "Las cuatro corolas bajas conservan la apertura de movimiento reducido" :
                "Las cuatro corolas bajas señalan los recodos con su propio pulso");
            yield return Route("Desde la huella se bordea la fuente hasta la escalinata",
                P(.6f,-5.1f), P(3.65f,-3.05f), P(4.3f,.95f), P(3.05f,4.55f), P(1.80f,7.08f), P(1.80f,9.18f));
            if (blocked) yield break;
            yield return Photo("01-la-terraza-desde-las-flores");
            var ids = reverse ? new[]{"jardin.ciclo.gotas","jardin.ciclo.sol","jardin.ciclo.corola"} :
                                new[]{"jardin.ciclo.corola","jardin.ciclo.gotas","jardin.ciclo.sol"};
            for(int i=0; i<ids.Length; i++)
            {
                var station = Spot(ids[i]);
                var skin = station.GetComponent<SkinnedMeshRenderer>();
                Check(station.HoldSeconds > .3f && skin.GetBlendShapeWeight(0) == 0f, "Las raíces cubren la estela · " + ids[i]);
                yield return Use(station); // El toque corto se suelta antes de completar el gesto.
                if(blocked) yield break;
                Check(!GameState.HasFlag(ids[i]+".abierto"), "Soltar a tiempo deja las raíces en su sitio · " + ids[i]);
                if(i==0) yield return Photo("02-raices-enredadas");
                yield return HoldState(new GamepadState().WithButton(GamepadButton.South), .75f);
                yield return WaitFor(()=>skin.GetBlendShapeWeight(0)>99.9f,3);
                if(!Check(GameState.HasFlag(ids[i]+".abierto") && skin.GetBlendShapeWeight(0)>99.9f && !GameState.HasFlag(ids[i]),
                    "Apertura sin acreditar la lectura · "+ids[i])) yield break;
                yield return Photo("03-relieve-"+ids[i].Split('.').Last());
                Check(ValdaraGuide.Garden().Target == ids[i], "La guía respeta el orden elegido al apartar raíces");
                if(i==0)
                {
                    yield return Reload("Raíces apartadas, relieve sin leer");
                    if(blocked) yield break;
                    station=Spot(ids[i]);
                    Check(Reader.LastDevice == Player.InputDeviceKind.Gamepad, "Al cargar, el primer mensaje conserva el botón del mando");
                    Check(station.HoldSeconds==0 && station.GetComponent<SkinnedMeshRenderer>().GetBlendShapeWeight(0)>99.9f,
                        "La partida conserva el hueco abierto y el relieve pendiente");
                }
                yield return Use(station);
                if(blocked) yield break;
                Check(GameState.HasFlag(ids[i]) && GameState.HasFlag(GardenRootSupport.Complete)==(i==2),
                    "Lectura " + (i+1) + "/3 · " + ids[i]);
            }
            yield return Use(Spot(ids[2]));
            if(blocked) yield break;
            Check(Notebook.Places.Count(p=>p.Name.StartsWith("Estela de"))==3, "Releer no duplica una nota del cuaderno");
            Check(ValdaraGuide.Garden().Target==GardenFawnInvestigation.Fawn && GardenFawnInvestigation.Available,
                "La investigación de la fuente se ofrece después de las tres lecturas");
            yield return Photo("04-el-encargo-de-la-fuente");
        }
    }
}
#endif
