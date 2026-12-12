#if UNITY_EDITOR
using System;
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Regiones.Cumbres;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;

namespace ElBosque.DevTools
{
    // Ejecutar en la partida de campaña recién cargada en CumbresEco.
    public class CumbresArrivalTest : RecorridoConMandoTest
    {
        [Serializable] class Punto { public Vector3 mundo = default; }
        [Serializable] class Ruta { public string id = ""; public Punto[] puntos = null; }
        [Serializable] class Plano { public Ruta[] rutas = null; }

        static string folder;
        static bool desdeAtril;
        protected override string OutputFolder => folder;
        protected override string Title => "De la Aldea al vestíbulo de la torre";
        public static void Run(string path)
        {
            desdeAtril=false;
            folder = path;
            Directory.CreateDirectory(path);
            Launch<CumbresArrivalTest>();
        }

        public static void RunTresCampanas(string salida)
        {
            folder=salida;
            desdeAtril=true;
            Directory.CreateDirectory(salida);
            Launch<CumbresArrivalTest>();
        }

        CumbresPunto Mando(AccionCumbres accion, int indice = 0) =>
            FindObjectsByType<CumbresPunto>().Single(p => p.Accion == accion && p.Indice == indice);

        protected IEnumerator Interpretar(int indice)
        {
            var ruta=FindAnyObjectByType<CumbresRecorrido>();
            var obstaculo=FindObjectsByType<CumbresBarrera>().Single(b=>b.Id==new[]{"rastrillo","cadenas","discos"}[indice]).Obstaculos[0];
            Vector3 centroAntes=obstaculo.bounds.center;
            Quaternion giroAntes=obstaculo.transform.rotation;
            if(!Check(!GameState.HasFlag(CumbresRecorrido.ClaveCampana(indice)) && Reader.Context==ElBosque.Player.InputContext.Inspection,
                "El atril muestra los signos y espera a que elijas la cuerda")){blocked=true;yield break;}
            // En la grada media el selector ya señala la espiral correcta; muévelo antes de provocar el error.
            if(indice==1)yield return Press(GamepadButton.DpadRight);
            yield return Press(GamepadButton.South);
            Check(ruta.PasoMusical==0 && !GameState.HasFlag(CumbresRecorrido.ClaveCampana(indice)) &&
                Vector3.Distance(centroAntes,obstaculo.bounds.center)<.01f,"Un toque equivocado deja el paso cerrado");
            int[][] frases={new[]{0,1,2},new[]{2,1,0},new[]{0,1,2,3}};
            foreach(int nota in frases[indice])
            {
                for(int n=0;n<4 && ruta.CuerdaSeleccionada!=nota;n++)yield return Press(GamepadButton.DpadRight);
                if(!Check(ruta.CuerdaSeleccionada==nota,"La cruceta selecciona la cuerda "+(nota+1))){blocked=true;yield break;}
                yield return Press(GamepadButton.South);
            }
            if(indice==0)
            {
                yield return WaitFor(()=>Cutscene.AnyPlaying,1);
                Check(Cutscene.AnyPlaying,"El eco abre el plano del rastrillo");
            }
            yield return WaitFor(()=>Reader.IsGameplay && !Cutscene.AnyPlaying,8);
            yield return Wait(.85f);
            Check(Vector3.Distance(centroAntes,obstaculo.bounds.center)>.5f ||
                Quaternion.Angle(giroAntes,obstaculo.transform.rotation)>25f,"La pieza y su collider dejan libre el vano");
        }

        IEnumerator Campana(int indice)
        {
            if (blocked) yield break;
            yield return Use(Mando(AccionCumbres.Atril, indice));
            if (blocked) yield break;
            yield return Interpretar(indice);
            if (blocked) yield break;
            if (!Check(Enumerable.Range(0, 3).All(i =>
                GameState.HasFlag(CumbresRecorrido.ClaveCampana(i)) == (i <= indice)),
                "El atril incorpora solo su signo · " + (indice + 1)))
            {
                blocked = true;
                yield break;
            }
            yield return Wait(.8f);
            yield return Photo("campanario-" + (indice + 1));
        }

        protected override IEnumerator Checks()
        {
            // El mando virtual ya está en reposo y los dispositivos físicos están silenciados.
            var saves = FindAnyObjectByType<SaveSystem>();
            var puerta=Spot("cumbres.torre.Enter.0");
            if(desdeAtril)
            {
                Bind();
                yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe,6);
                if(!Check(SceneManager.GetActiveScene().name=="CumbresEco" && !GameState.HasFlag(CumbresRecorrido.Raices) &&
                    !Enumerable.Range(0,3).Any(n=>GameState.HasFlag(CumbresRecorrido.ClaveCampana(n))),
                    "La visita de pruebas comienza ante el primer atril sin signos aprendidos"))yield break;
            }
            else
            {
                if (!Check(saves && saves.HasSave && saves.Load(), "Cargar la llegada con el mando en reposo")) yield break;
                yield return Frames(12);
                Bind();
                yield return WaitFor(() => Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked, 6);
                if (!Check(SceneManager.GetActiveScene().name == "CumbresEco" &&
                    GameState.HasFlag("cumbres_llegada") && GameState.HasFlag("testimonio_cambio") &&
                    GameState.HasFlag("testimonio_memoria") && FloodedVillage.H(FloodedVillage.Ascended) &&
                    FloodedVillage.H(FloodedVillage.Plaque) && FloodedVillage.H(FloodedVillage.Letter) &&
                    FloodedVillage.H(FloodedVillage.ToMountains) && FloodedVillage.H(FloodedVillage.Key) &&
                    Bag().Split(',').Count(i => i.Trim() == FloodedVillage.Key + "=1") == 1 &&
                    Notebook.Entries.Count(e => e.Evidence.Id == FloodedVillage.ToMountains) == 1,
                    "Campaña de la Aldea con la llave y una sola prueba cotejada")) yield break;

                var inicio = new Vector3(.3035f, .04f, -14.4098f);
                puerta=Spot("cumbres.torre.Enter.0");
                var retorno = Spot(FloodedVillage.FromVillage);
                if (!Check(Vector3.Distance(Motor.transform.position, inicio) < .40f && retorno &&
                    retorno.GetAvailability(Interactor, out _) == Availability.Ready &&
                    Reader.IsGameplay && !Motor.IsLocked, "Llegada al pie de la escalera con regreso disponible")) yield break;
                if (!Check(puerta && puerta.GetAvailability(Interactor, out _) == Availability.Blocked &&
                    !GameState.HasFlag(CumbresRecorrido.Raices) && !GameState.HasFlag(CumbresRecorrido.Atajo) &&
                    !Enumerable.Range(0, 3).Any(i => GameState.HasFlag(CumbresRecorrido.ClaveCampana(i))),
                    "La primera visita comienza sin signos y con el pórtico cerrado")) yield break;
                yield return Photo("llegada-aldea");

            }
            var path = Path.Combine(Application.dataPath, "../../Art/CumbresEco/plano-datos.json");
            var plano = JsonUtility.FromJson<Plano>(File.ReadAllText(path));
            Vector3[] Tramo(string id) => plano.rutas.Single(r => r.id == id).puntos.Select(p => p.mundo).ToArray();
            if(!desdeAtril)yield return Route("Primera grada", Tramo("r01").Skip(3).Concat(Tramo("r02")).Concat(Tramo("r03")).ToArray());
            yield return Campana(0);
            if (blocked) yield break;
            yield return Route("Rastrillo y anilla", Tramo("r04").Concat(Tramo("r05")).Concat(Tramo("r12").Skip(1).Take(2)).ToArray());
            if (blocked) yield break;
            yield return Press(GamepadButton.North);
            yield return WaitFor(() => GameState.HasFlag(CumbresRecorrido.Raices), 3);
            if (!Check(GameState.HasFlag(CumbresRecorrido.Raices), "La campanilla recoge las raíces")) yield break;
            yield return Route("Segunda grada", Tramo("r12").Take(2).Reverse().Concat(Tramo("r06")).Concat(Tramo("r07").Take(3)).ToArray());
            yield return Campana(1);
            if (blocked) yield break;
            yield return Route("Cornisa y grada alta", Tramo("r07").Skip(3).Concat(Tramo("r08")).Concat(Tramo("r09")).ToArray());
            yield return Campana(2);
            if (blocked) yield break;
            if(desdeAtril)
            {
                Check(GameState.HasFlag(CumbresRecorrido.Raices) && Enumerable.Range(0,3).All(n=>GameState.HasFlag(CumbresRecorrido.ClaveCampana(n))),
                    "Tres partituras interpretadas y anilla sujeta desde el primer atril");
                yield break;
            }
            yield return Route("Regreso al puente alto", Tramo("r09").Reverse().Skip(1).Concat(Tramo("r08").Reverse().Skip(1).Take(1))
                .Concat(Tramo("r10")).Concat(Tramo("r11").Take(4)).ToArray());
            if (blocked) yield break;
            yield return Use(Mando(AccionCumbres.Palanca));
            if (blocked || !Check(GameState.HasFlag(CumbresRecorrido.Atajo), "El retorno queda abierto desde la meseta")) yield break;
            yield return Route("Mecanismo del oficio", Tramo("r11").Skip(4).Append(P(24.9066f, 30.7451f)).ToArray());
            if (blocked) yield break;
            for (int i = 0; i < 3; i++)
            {
                yield return Use(Mando(AccionCumbres.Disco, i));
                if (blocked) yield break;
            }
            if (!Check(FindAnyObjectByType<CumbresRecorrido>().CombinacionCorrecta &&
                !GameState.HasFlag(CumbresRecorrido.Puerta), "Los discos esperan la firma del gato")) yield break;
            yield return Press(GamepadButton.North);
            yield return WaitFor(() => GameState.HasFlag(CumbresRecorrido.Puerta), 3);
            if (!Check(GameState.HasFlag(CumbresRecorrido.Puerta) &&
                puerta.GetAvailability(Interactor, out _) == Availability.Ready, "El pulso habilita el picaporte")) yield break;
            yield return Route("Quicio", P(23.89f, 29.26f), P(23.09f, 29.68f));
            yield return Use(puerta);
            if (blocked) yield break;
            var sala = FindAnyObjectByType<NaraTower>().transform;
            bool Dentro() => director.Zone && director.Zone.ZoneId == "cumbres.Vestíbulo" &&
                director.Target == CameraDirector.Mode.Ter && director.IsCameraSafe && !Motor.IsLocked &&
                Reader.IsGameplay && Vector3.Distance(sala.InverseTransformPoint(Motor.transform.position),
                    new Vector3(0, .04f, -2.40f)) < .55f;
            yield return WaitFor(Dentro, 6);
            if (!Check(Dentro(), "Entrada por el pórtico al vestíbulo TER con control")) yield break;
            yield return Photo("vestibulo");

            var mesa = Spot("cumbres.torre.Table.0");
            if (!Check(mesa && mesa.GetAvailability(Interactor, out _) == Availability.Blocked,
                "La mesa espera el retrato y la despensa")) yield break;
            yield return Use(Spot("cumbres.torre.FamilyPhoto.0"));
            yield return Use(Spot("cumbres.torre.Pantry.0"));
            if (blocked) yield break;
            saves = FindAnyObjectByType<SaveSystem>();
            int escritos = saves.SavesWritten;
            yield return Use(mesa);
            if (blocked) yield break;
            yield return Lines();
            const string etiqueta = "El saludo de Nara";
            yield return WaitFor(() => saves.SavesWritten > escritos && !saves.SavePending && saves.LastLabel == etiqueta, 10);
            if (!Check(saves.SavesWritten > escritos && saves.LastLabel == etiqueta && saves.Load(),
                "Autoguardado y carga del saludo de Nara")) yield break;
            yield return Frames(12);
            Bind();
            yield return WaitFor(() => Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked, 6);
            mesa = Spot("cumbres.torre.Table.0");
            Check(ControlsInRoom("cumbres.Vestíbulo") && GameState.HasFlag("cumbres.nara.saludo") &&
                GameState.HasFlag(CumbresRecorrido.Puerta) && mesa && mesa.Prompt.Contains("Poner") &&
                FloodedVillage.H(FloodedVillage.ToMountains), "La partida retoma la conversación en la mesa de Nara");
        }
    }
}
#endif
