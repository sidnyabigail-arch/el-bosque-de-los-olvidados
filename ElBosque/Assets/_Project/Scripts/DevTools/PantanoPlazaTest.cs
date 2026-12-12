#if UNITY_EDITOR && BOSQUE_PRUEBAS_PLAZA
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.SceneManagement;
using Q = ElBosque.Mission.SwampInvestigation;

namespace ElBosque.DevTools
{
    public sealed class PantanoPlazaTest : RecorridoConMandoTest
    {
        static string folder;
        protected override string Title => "TP de Pantano · caseta y laboratorio";
        protected override string OutputFolder => folder;
        public static void Run(string salida)
        {
            folder = salida;
            Directory.CreateDirectory(folder);
            Launch<PantanoPlazaTest>();
        }

        IEnumerator Voces(Q pantano)
        {
            var ruta = pantano.CompanionWalk;
            var farol = Motor.transform.Find("Mecha encendida de la expedición");
            if (!Check(ruta.Count > 0 && pantano.Companion && pantano.AtTheHut &&
                Vector3.Distance(pantano.Companion.position,ruta[ruta.Count-1].position) < .15f &&
                Q.Has(Q.Lamp) && farol && farol.gameObject.activeInHierarchy && Q.Has(Q.Rations) &&
                !Q.Has(Q.TimoVoice) && !Q.Has(Q.Echo), "Timo y la mecha en la caseta antes de identificar ambas voces"))
            { blocked = true; yield break; }
            yield return Use(Spot("pantano.voz.timo"));
            if (blocked || !Check(Q.Has(Q.TimoVoice) && !Q.Has(Q.Echo), "El gesto identifica solo la voz presente"))
            { blocked = true; yield break; }
            yield return Use(Spot("pantano.voz.caseta"));
            if (blocked) yield break;
            yield return SwampJourneyTest.TraceTheWindow(pantano, (p,r) => Travel(p,r), Check);
            if (blocked || !Check(Q.Voices && !Q.Has(Q.Spare), "La lámpara identifica la voz de la caseta; la bobina sigue pendiente"))
                blocked = true;
        }

        IEnumerator Laboratorio(Q pantano)
        {
            var entrada = Spot(Q.LaboratoryEntry);
            if (!Check(entrada && Q.Has(Q.Off) && !Q.Has(Q.Master) && !pantano.InLaboratory &&
                Vector3.Distance(Motor.transform.position,entrada.InteractionPoint)<1.8f,
                "Coro descargado, cerrojo al alcance y bobina pendiente")) { blocked = true; yield break; }
            yield return Use(entrada);
            if (blocked) yield break;
            yield return WaitFor(() => pantano.InLaboratory && director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked, 8);
            if (!Check(pantano.InLaboratory && !Q.Has(Q.Master), "Se cruzó el umbral por el picaporte")) { blocked = true; yield break; }
            yield return Use(Spot(Q.LaboratoryMaster));
            if (blocked || !Check(Q.Has(Q.Master) && !Q.Has(Q.Memory), "El gato extrajo la bobina; falta el cotejo con Lira"))
                blocked = true;
        }

        protected override IEnumerator Checks()
        {
            Bind();
            if (!Check(PlazaTestRoutes.Active && !PlazaTestRoutes.AwayFromPlaza &&
                SceneManager.GetActiveScene().name == "Valdara", "Salida desde la plaza privada")) yield break;
            for (int i=0;i<2;i++)
            {
                float inicio = Time.realtimeSinceStartup;
                PlazaTestRoutes.Travel(1,i);
                yield return WaitFor(() => SceneManager.GetActiveScene().name=="PantanoOlvido" && FindAnyObjectByType<CatMotor>(), 10);
                if (!Check(SceneManager.GetActiveScene().name=="PantanoOlvido" && PlazaTestRoutes.AwayFromPlaza,
                    "Viaje al Pantano por el cargador de los puestos")) yield break;
                yield return Frames(4);
                Bind();
                yield return WaitFor(() => director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked, 8);
                var pantano = FindAnyObjectByType<Q>();
                var save = FindAnyObjectByType<SaveSystem>();
                var nombre = i==0 ? "PantanoOlvido" : "PantanoOlvido-Laboratorio";
                var plantilla = Path.Combine(Application.dataPath,"../PruebasPlaza/Partidas",nombre+".json");
                if (!Check(pantano && pantano.isActiveAndEnabled && save && save.HasSave &&
                    File.ReadAllBytes(save.FilePath).SequenceEqual(File.ReadAllBytes(plantilla)), "Expedición activa con el slot de "+nombre)) yield break;
                var notes = Notebook.Entries.Select(entry => entry.Evidence.Id).ToArray();
                if (!Check(GameState.HasFlag("testimonio_cambio") && GameState.HasFlag("firma_nara_cotejada") &&
                    new[] { "testimonio_cambio", "carta_nara", "cinta_pip", "cuaderno_enlazado" }.All(notes.Contains),
                    "La visita conserva Cambio y el expediente que permite continuar por Valdara hacia la Aldea")) yield break;
                yield return i==0 ? Voces(pantano) : Laboratorio(pantano);
                if (blocked) yield break;
                int antes = save.SavesWritten;
                save.RequestSave("Verificación de "+nombre, string.Empty);
                yield return WaitFor(() => save.SavesWritten > antes,6);
                if (!Check(save.SavesWritten > antes, "Avance escrito en el slot privado")) yield break;
                File.Copy(save.FilePath,Path.Combine(folder,nombre+"-resultado.json"),true);
                Log(nombre+" · "+(Time.realtimeSinceStartup-inicio).ToString("F1")+" s reales desde el TP");
                PlazaTestRoutes.ReturnToPlaza();
                yield return WaitFor(() => SceneManager.GetActiveScene().name=="Valdara" && FindAnyObjectByType<CatMotor>(),10);
                if (!Check(SceneManager.GetActiveScene().name=="Valdara" && !PlazaTestRoutes.AwayFromPlaza,
                    "Regreso al puesto de la plaza")) yield break;
                yield return Frames(4);
                Bind();
            }
        }
    }
}
#endif
