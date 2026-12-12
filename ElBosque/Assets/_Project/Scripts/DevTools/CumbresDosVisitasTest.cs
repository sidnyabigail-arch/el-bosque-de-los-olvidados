#if UNITY_EDITOR && BOSQUE_PRUEBAS_PLAZA
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Regiones.Cumbres;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace ElBosque.DevTools
{
    public sealed class CumbresDosVisitasTest : CumbresArrivalTest
    {
        static string output;
        protected override string Title => "Dos entradas a las Cumbres";
        protected override string OutputFolder => output;
        public new static void Run(string salida)
        {
            output=salida;
            Directory.CreateDirectory(output);
            Launch<CumbresDosVisitasTest>();
        }
        protected override IEnumerator Checks()
        {
            Bind();
            if(!Check(SceneManager.GetActiveScene().name=="Valdara" && PlazaTestRoutes.Active && !PlazaTestRoutes.AwayFromPlaza,
                     "Desde la plaza de pruebas")) yield break;
            for(int i=0;i<2;i++)
            {
                PlazaTestRoutes.Travel(3,i);
                yield return WaitFor(()=>SceneManager.GetActiveScene().name=="CumbresEco",30);
                yield return Frames(15);Bind();
                yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe,6);
                if(!Check(SceneManager.GetActiveScene().name=="CumbresEco"&&PlazaTestRoutes.AwayFromPlaza,"Viaje de pruebas a Cumbres "+i))yield break;
                if(i==0)
                {
                    var mesa=Spot("cumbres.torre.Table.0");
                    Check(GameState.HasFlag("cumbres.nara.saludo")&&!GameState.HasFlag("cumbres.nara.dos_tazas")&&
                        mesa && mesa.Prompt.Contains("Poner"),"Nara espera la campanilla y la foto, junto a la mesa en TER");
                    yield return Use(mesa);
                    if(blocked)yield break;
                    yield return Frames(3);
                    Check(talk.IsRunning && GameState.HasFlag("cumbres.nara.dos_tazas"),"La interacción abre el reencuentro y pone los objetos en la mesa");
                    yield return Lines();
                    Check(spoken.Count>0 && Notebook.Places.Any(p=>p.Name=="Las dos tazas"),"Líneas de Nara y nota de las dos tazas");
                }
                else
                {
                    var bajo=FindObjectsByType<CumbresPunto>().FirstOrDefault(p=>p.Accion==AccionCumbres.Atril && p.Indice==0);
                    Check(bajo && Enumerable.Range(0,3).All(k=>!GameState.HasFlag(CumbresRecorrido.ClaveCampana(k))),"Primer atril pendiente, los tres signos aún por tocar");
                    yield return Use(bajo);if(blocked)yield break;
                    yield return Interpretar(0);if(blocked)yield break;
                    Check(GameState.HasFlag(CumbresRecorrido.ClaveCampana(0))&&!GameState.HasFlag(CumbresRecorrido.ClaveCampana(1))&&!GameState.HasFlag(CumbresRecorrido.ClaveCampana(2)),"El mando hace sonar el primer campanario y conserva los otros dos pendientes");
                }
                PlazaTestRoutes.ReturnToPlaza();
                yield return WaitFor(()=>SceneManager.GetActiveScene().name=="Valdara",30);
                yield return Frames(15);Bind();
                if(!Check(SceneManager.GetActiveScene().name=="Valdara"&&!PlazaTestRoutes.AwayFromPlaza,"Vuelve a la plaza"))yield break;
            }
        }
    }
}
#endif
