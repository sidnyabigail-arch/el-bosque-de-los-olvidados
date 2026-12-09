#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Regions.Archive;
using UnityEngine;
using UnityEngine.SceneManagement;
using Q = ElBosque.Regions.Archive.ArchiveExpedition;

namespace ElBosque.DevTools
{
    public sealed class ArchiveJourneyTest : RecorridoConMandoTest
    {
        static string folder;
        static bool surrender;
        protected override string Title => "Subbosque · del pozo al lector";
        protected override string OutputFolder => folder;
        public static void Run(string path, bool giveRibbon)
        {
            folder = path;
            surrender = giveRibbon;
            Directory.CreateDirectory(path);
            Launch<ArchiveJourneyTest>();
        }
        bool Ready(string id) => Spot(id) && Spot(id).GetAvailability(Interactor,out _) == Availability.Ready;
        IEnumerator Act(string id)
        {
            if(blocked) yield break;
            var point=Spot(id);
            yield return WaitFor(()=>Ready(id),3);
            if(!Check(point && Ready(id), "Acción disponible · "+id)){blocked=true;yield break;}
            point.Interact(Interactor);
            yield return Frames(2);
            if(talk.IsRunning) yield return Lines();
        }
        IEnumerator Read(string id)
        {
            if(blocked) yield break;
            var p=Spot(id) as ArchiveReading;
            if(!Check(p && Ready(id),"Lectura disponible · "+id)){blocked=true;yield break;}
            // En esta batería las distancias entre galerías se omiten. La cámara INS, el tiempo de lectura y el cierre son del juego.
            Motor.Teleport(p.ActorPosition+Vector3.up*.025f, Quaternion.LookRotation(Flat(p.SubjectPosition-p.ActorPosition)));
            yield return WaitFor(()=>director.CanInspect,3);
            p.Interact(Interactor);
            yield return WaitFor(()=>director.ActiveInspection==p && director.IsCameraSafe,5);
            if(!Check(director.ActiveInspection==p,"INS encuadra "+id)){blocked=true;yield break;}
            yield return Wait(1.35f);
            director.CloseInspection();
            yield return WaitFor(()=>director.CanInspect,3);
            Check(p.WasRead,"Se conservó la lectura · "+id);
        }
        protected override IEnumerator Checks()
        {
            Bind();
            if(SceneManager.GetActiveScene().name=="Subbosque" && !Q.Has(Q.Started))
            {
                yield return Frames(3);
                Check(Path.GetFileName(FindAnyObjectByType<SaveSystem>().FilePath)=="subbosque_guardado.json","Abrir la región directamente usa un guardado local");
                Check(!Ready(Q.Well) && !Ready("subbosque.fijar_regreso"),"La muestra permanece aislada de la campaña");
                Check(FindObjectsByType<Examinable>().Count(p=>p.enabled)>=10,"Los diez indicios originales siguen disponibles");
                yield break;
            }
            var archive=FindAnyObjectByType<Q>();
            if(!Check(SceneManager.GetActiveScene().name=="Subbosque" && archive && Q.Has(Q.Started),"Partida activa que llegó al Subbosque")) yield break;
            yield return Frames(3);
            if(!Check(Ready(Q.Well) && !Ready("subbosque.reparar_entrada"),"Puede regresar sin abrir el atajo ni el refugio")) yield break;
            yield return Act("subbosque.fijar_regreso");
            yield return Act("subbosque.abrir_atajo");
            yield return Act("subbosque.atajo_mercado");
            yield return WaitFor(()=>!archive.Crossing,4);
            Check(!Q.BothCrossings,"Un cruce no registra la vuelta");
            yield return Act("subbosque.atajo_terraza");
            yield return WaitFor(()=>!archive.Crossing,4);
            if(!Check(Q.BothCrossings,"El atajo conduce en ambos sentidos")) yield break;
            yield return Act("subbosque.reparar_entrada");
            yield return Frames(3);
            if(!Check(archive.Child.gameObject.activeInHierarchy && archive.Adult.gameObject.activeInHierarchy,"Pip y Elio aparecen físicamente en el refugio"))yield break;
            yield return Act("subbosque.voz_cuarto_contiguo");
            Check(spoken.Any(s=>s.Contains("agua de hoy")), "El subtítulo distingue una voz viva y reciente del cuarto contiguo");
            yield return Read("subbosque.leer_entregas");
            Check(!Ready("subbosque.cinta_salida"),"Las entregas no sustituyen el relato de la familia");
            yield return Act("subbosque.vivencia_pip_elio");
            Check(spoken.Any(s=>s.Contains("ya no habría nadie buscándonos")) && Q.Has(Q.NewWitness),"Pip conserva su línea del reencuentro");
            yield return Act("subbosque.cinta_salida");
            yield return Act("subbosque.esperar_familia");
            if (!surrender)
            {
                yield return Reload("Subbosque · la familia espera en la galería");
                archive=FindAnyObjectByType<Q>();
                if (!Check(archive.Waiting && archive.EscortStep == 0 && Q.Has(Q.Ribbon), "Cargar conserva el punto seguro y la espera de la familia")) yield break;
            }
            var supports=archive.EscortSupports;
            Vector3 initial=archive.Child.position;
            Motor.Teleport(supports[1].position,supports[1].rotation);
            yield return Wait(.6f);
            Check(archive.Waiting && Vector3.Distance(initial,archive.Child.position)<.06f,"La espera conserva a la familia en su apoyo");
            Motor.Teleport(supports[0].position,supports[0].rotation);
            yield return Act("subbosque.esperar_familia");
            for(int i=1;i<supports.Length;i++)
            {
                if(blocked) yield break;
                if(i==4)
                {
                    yield return Act("subbosque.atajo_terraza");
                    yield return WaitFor(()=>!archive.Crossing,4);
                }
                else
                {
                    yield return Travel(supports[i].position,.43f);
                    yield return WaitFor(()=>archive.EscortStep>=i,8);
                }
                if(!Check(archive.EscortStep>=i,"Pip y Elio alcanzaron con el jugador el apoyo "+i)) yield break;
                if(i==1)
                {
                    Motor.Teleport(supports[supports.Length-1].position,supports[0].rotation);
                    Vector3 last=archive.Child.position;
                    yield return Wait(.5f);
                    Check(Vector3.Distance(last,archive.Child.position)<.06f && !Q.Has(Q.Rescued),"El grupo espera si el jugador abandona el camino");
                    Motor.Teleport(supports[1].position,supports[1].rotation);
                }
            }
            var ribbonChoice = Spot(surrender ? "subbosque.devolver_cinta" : "subbosque.anudar_cinta");
            yield return Use(ribbonChoice);
            yield return Frames(3);
            if(!Check(Q.Has(Q.Rescued) && Q.Has(surrender?Q.RibbonGiven:Q.RibbonTied) && !archive.Child.gameObject.activeSelf,
                      "La familia sale hacia Valdara; la cinta queda en el destino elegido"))yield break;
            yield return Read(Q.Emulsion);
            yield return Act("subbosque.cortar_foto");
            yield return Read(Q.Photo);
            yield return Read(Q.Goodbye);
            yield return Read(Q.Evacuation);
            Check(!Ready(Q.Order),"Dos de los tres relieves aún no permiten cotejar la orden");
            yield return Read(Q.Repair);
            yield return Read(Q.Order);
            yield return Act("subbosque.reparar_mordaza");
            yield return Act("subbosque.oir_registro");
            Check(Q.Evidence(Q.Nara) && spoken.Any(s=>s=="No te pertenecen."),"La herramienta conserva la fuente de Nara y su objeción literal");
            foreach(string id in Q.Testimonies.Reverse()) yield return Act("subbosque.colocar_"+id);
            yield return Read(Q.Read);
            yield return Act("subbosque.copia_asamblea");
            Check(Q.Has(Q.Authority) && Q.Evidence(Q.Authority) && !Q.Has("corazon_partida_acordada"),"El lector abre la asamblea, la partida al Corazón espera su consentimiento");
            var save=FindAnyObjectByType<SaveSystem>();
            save.RequestSave("Subbosque · familia y comparaciones");
            yield return WaitFor(()=>!save.SavePending && File.Exists(save.FilePath),4);
            if(File.Exists(save.FilePath))File.Copy(save.FilePath,Path.Combine(folder,"subbosque-completo.json"),true);
            yield return Act(Q.Well);
            yield return WaitFor(()=>SceneManager.GetActiveScene().name=="Valdara",15);
            if(!Check(SceneManager.GetActiveScene().name=="Valdara","El pozo desemboca en Valdara")) yield break;
            Bind();
            yield return WaitFor(()=>!Motor.IsLocked && director.IsCameraSafe,5);
            var well=Spot(Q.HomeGate);
            Check(well && (well.InteractionPoint-Motor.transform.position).magnitude<3f,"El regreso termina junto al extremo real del pozo");
            var family=Spot("subbosque.familia_en_valdara");
            if(!Check(family && Ready("subbosque.subir_altillo"),"Pip y Elio ocupan el dormitorio del refugio tras el rescate"))yield break;
            yield return Act("subbosque.subir_altillo");
            yield return WaitFor(()=>!Motor.IsLocked,4);
            Check((Motor.transform.position-family.InteractionPoint).magnitude<4,"Los peldaños conducen al altillo amueblado");
            yield return Act("subbosque.familia_en_valdara");
            Check(spoken.Any(s=>s.Contains("provisional")) && Q.Has("subbosque.familia_alojada"),"Elio explica el alojamiento hasta poder reparar su casa");
            yield return Act("subbosque.bajar_altillo");
            yield return WaitFor(()=>!Motor.IsLocked,4);
            var hut=GameObject.Find("Mundo/Cabaña de Brumo");
            Check(hut && hut.transform.Find("Cama").gameObject.activeInHierarchy && (hut.transform.position-Motor.transform.position).magnitude<3,"Al volver, la cama del gato continúa accesible");
            Check(!Ready("subbosque.testigo_mora"), "Mora aún no ha recuperado toda la escena del solar");
            yield return Act("subbosque.testigo_brumo");
            yield return Act("subbosque.testigo_mora");
            Check(Q.Has(Q.BrumoRecall) && Q.Has(Q.MoraRecall), "Brumo y Mora recuperaron sus recuerdos en dos conversaciones situadas");
            save=FindAnyObjectByType<SaveSystem>();save.RequestSave("Regreso del Subbosque · asamblea pendiente");
            yield return WaitFor(()=>!save.SavePending && File.Exists(save.FilePath),4);
            if(File.Exists(save.FilePath))File.Copy(save.FilePath,Path.Combine(folder,"comunidades.json"),true);
        }
    }
}
#endif
