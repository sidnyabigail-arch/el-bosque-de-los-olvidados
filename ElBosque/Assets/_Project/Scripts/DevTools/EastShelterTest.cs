#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Mission;
using UnityEngine;
using Q = ElBosque.Mission.EastShelterRepair;

namespace ElBosque.DevTools
{
    public sealed class EastShelterTest : RecorridoConMandoTest
    {
        static string folder;
        protected override string OutputFolder => folder;
        protected override string Title => "Reparación del solar después del pacto";
        public static void Run(string output)
        {
            folder = output;
            Directory.CreateDirectory(folder);
            Launch<EastShelterTest>();
        }

        IEnumerator ReloadAt(string flag)
        {
            var save = FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(() => !save.SavePending && File.Exists(save.FilePath) &&
                 File.ReadAllText(save.FilePath).Contains("\"" + flag + "\""), 9);
            if (!Check(!save.SavePending && save.Load(), "Cargar el punto de reparación del perfil privado")) {blocked=true; yield break;}
            yield return WaitFor(() => !save, 20);
            yield return Frames(13);
            Bind();
            if (!Check(GameState.Reached(flag), "El avance del solar sobrevivió a la carga · " + flag)) blocked = true;
        }

        protected override IEnumerator Checks()
        {
            Bind();
            string seed = System.Environment.GetEnvironmentVariable("BOSQUE_EPILOGO_SEMILLA");
            if (!Check(File.Exists(seed), "Partida de la visita a Alma disponible")) yield break;
            var old = FindAnyObjectByType<SaveSystem>();
            var db = Resources.FindObjectsOfTypeAll<GameDatabase>().First(x => x.name == "GameDatabase");
            if (!Check(SaveSystem.LoadFile(seed,"Valdara",db), "Cargar la partida del epílogo con su historia anterior")) yield break;
            yield return WaitFor(() => !old,25);
            yield return Frames(14);
            Bind();
            var shelter = FindAnyObjectByType<Q>();
            if (!Check(shelter && Spot(Q.SurveySpot) && GameState.Reached(HeartJourney.Ended) && !GameState.Reached(Q.Repaired),
                "El pacto y el paseo libre abren la obra en los cimientos vacíos")) yield break;
            // La visita situada empieza en el acceso público del patio. El resto de la obra se recorre con el stick.
            Teleport(P(18.7f,-3.5f)+Vector3.up*.05f,85);
            yield return Route("Entrar por el arco de la calle de Pip",P(19.9f,-3.55f),P(21.1f,-3.45f));
            yield return Use(Spot(Q.SurveySpot));
            if (blocked) yield break;
            yield return Use(Spot(Q.TimberSpot));
            if (blocked || !Check(GameState.Reached(Q.Carried) && !GameState.Reached(Q.Seated),
                "Recoger la viga deja pendiente llevarla al cimiento")) yield break;
            yield return ReloadAt(Q.Carried);
            if (blocked) yield break;
            var carried = Motor.transform.Find("Viga con espiga");
            if (!Check(carried && carried.GetComponent<Renderer>().enabled,"La viga vuelve al hombro al cargar")) yield break;
            var socket=Spot(Q.SurveySpot);
            yield return Travel(socket.InteractionPoint,.42f);
            yield return WaitFor(()=>GameState.Reached(Q.Seated),3);
            if (blocked || !Check(GameState.Reached(Q.Seated),"La espiga encaja al acercarla a pie")) yield break;
            var rope=Spot(Q.RopeSpot);
            var stake=FindAnyObjectByType<Q>().transform.Find("Estaca de amarre");
            yield return Travel(rope.InteractionPoint+Vector3.back*.48f,.2f);
            yield return Use(rope);
            if (blocked) yield break;
            yield return Travel(stake.position,.14f);
            yield return WaitFor(()=>GameState.Reached(Q.Repaired),3);
            if (blocked || !Check(GameState.Reached(Q.Repaired) && Spot(Q.BenchSpot),"La cuerda tensa levanta el alero y habilita el banco")) yield break;
            yield return ReloadAt(Q.Repaired);
            if (blocked) yield break;
            var health = Motor.GetComponent<Health>();
            health.Restore(health.Max-1,0);
            yield return Use(Spot(Q.BenchSpot));
            if (blocked) yield break;
            Check(health.Current==health.Max && GameState.Reached(HeartJourney.Ended) && FindAnyObjectByType<Q>().transform.Find("Cubierta de tejas recuperadas").localRotation==Quaternion.identity,
                "El banco devuelve salud bajo la cubierta reparada y el paseo libre continúa");
        }
    }
}
#endif
