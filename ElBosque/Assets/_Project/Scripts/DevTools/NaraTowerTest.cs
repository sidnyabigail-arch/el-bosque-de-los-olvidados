#if UNITY_EDITOR
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Regiones.Cumbres;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    public sealed class NaraTowerTest : RecorridoConMandoTest
    {
        static string folder;
        protected override string OutputFolder => folder;
        protected override string Title => "La mesa de Nara y el corredor del pacto";
        public static void Run(string path)
        {
            folder=path;Directory.CreateDirectory(path);Launch<NaraTowerTest>();
        }
        TowerStation Station(TowerAction verb,int number=0) =>
            (TowerStation)Spot("cumbres.torre."+verb+"."+number);
        IEnumerator UseStation(TowerAction action,int index=0)
        {
            yield return Use(Station(action,index));
            if(blocked) yield break;
            if(talk.IsRunning)
            {
                yield return Lines();
                yield return WaitFor(()=>!director.CinematicActive && director.IsCameraSafe,4);
            }
        }
        protected override IEnumerator Checks()
        {
            Bind();
            var tower=FindAnyObjectByType<NaraTower>();
            var room=tower.transform;
            var database=UnityEditor.AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
            var photo=database.FindEvidence("foto_alma_nara");
            Check(photo && photo.Illustration==UnityEditor.AssetDatabase.LoadAssetAtPath<Texture2D>(
                "Assets/_Project/Art/Comic/Apertura/p3_6.png"),"La fotografía del cuaderno usa la viñeta del sobre");
            Check(Station(TowerAction.Enter).GetAvailability(Interactor,out _)==Availability.Blocked,"El atrio espera la firma de la campanilla");
            foreach(var flag in new[]{"cumbres_llegada",CumbresRecorrido.Puerta,"testimonio_memoria","testimonio_cambio"})
                GameState.SetFlag(flag);
            // Esta partida comienza frente al pórtico ya autorizado. Las campanas se prueban en el recorrido exterior.
            Notebook.Record(photo,"Traída en el sobre de Alma");
            var door=Station(TowerAction.Enter);
            Motor.Teleport(door.InteractionPoint+new Vector3(-.15f,-.53f,-.49f),Quaternion.identity);
            yield return Wait(.6f);
            yield return UseStation(TowerAction.Enter);
            yield return WaitFor(()=>Motor.transform.position.x>95 && director.IsCameraSafe && !Motor.IsLocked,5);
            if(blocked || !Check(Motor.transform.position.x>95 && !Motor.IsLocked,"Se entra desde el pórtico con control en el taller"))yield break;
            Check(Station(TowerAction.Table).GetAvailability(Interactor,out _)==Availability.Blocked,"La mesa espera las dos pruebas de la estancia");
            yield return Photo("01-vestibulo");
            yield return UseStation(TowerAction.FamilyPhoto);
            yield return UseStation(TowerAction.Pantry);
            if(blocked) yield break;
            yield return UseStation(TowerAction.Table);
            if(blocked || !Check(GameState.HasFlag("cumbres.nara.saludo") && !GameState.HasFlag("cumbres.nara.dos_tazas"),
                    "El saludo permite levantarse antes de poner las pruebas"))yield break;
            yield return Reload("Saludo en la mesa");
            if(blocked)yield break;
            room=FindAnyObjectByType<NaraTower>().transform;
            Check(Station(TowerAction.Table).Prompt.Contains("Poner"),"Al volver la mesa pide poner los objetos");
            yield return UseStation(TowerAction.Table);
            yield return Wait(2.3f);
            if(blocked || !Check(GameState.HasFlag("cumbres.nara.dos_tazas"),"El jugador coloca las pruebas y escucha la respuesta de Nara"))yield break;
            Check(Notebook.Places.Any(n=>n.Name=="Las dos tazas"),"El encuentro queda en el cuaderno");
            yield return Photo("02-mesa");
            yield return UseStation(TowerAction.Plaque,1);
            yield return UseStation(TowerAction.Slot,0);
            Check(!GameState.HasFlag("cumbres.nara.tablilla.0"),"La inscripción equivocada conserva la tablilla");
            yield return UseStation(TowerAction.Slot,1);
            foreach(int i in new[]{0,2})
            {
                yield return UseStation(TowerAction.Plaque,i);yield return UseStation(TowerAction.Slot,i);
            }
            if(blocked)yield break;
            yield return UseStation(TowerAction.Lantern);
            if(blocked || !Check(GameState.HasFlag(NaraTower.Farewell) && Notebook.Has(database.FindEvidence(NaraTower.Farewell)),
                    "La placa de Despedida conserva su procedencia"))yield break;
            yield return Route("Del taller a la galería",room.TransformPoint(new Vector3(3.10f,.04f,.14f)),
                               room.TransformPoint(new Vector3(4.6f,.04f,.14f)));
            yield return Wait(.8f);
            if(talk.IsRunning){yield return Lines();yield return Wait(1);}
            yield return Route("El rellano protegido",room.TransformPoint(new Vector3(6.90f,.04f,.10f)));
            if(talk.IsRunning){yield return Lines();yield return Wait(1);}
            if(blocked) yield break;
            var lockStation=Station(TowerAction.Key);
            Check(lockStation.GetAvailability(Interactor,out string hint)==Availability.Blocked && hint.Contains("Barquero"),
                  "La cerradura identifica al Barquero cuando falta la llave");
            GameState.SetFlag("sumergida_llave_del_camino");
            yield return UseStation(TowerAction.Key);
            for(int i=0;i<3;i++) yield return UseStation(TowerAction.Socket,i);
            if(blocked) yield break;
            yield return UseStation(TowerAction.Bell);
            yield return Press(GamepadButton.North);
            yield return Wait(2.3f);
            if(!Check(GameState.HasFlag(NaraTower.Open),"La llave y los tres testimonios responden al pulso del mando")) yield break;
            yield return Route("Cruzar andando hasta el mirador",room.TransformPoint(new Vector3(12.9f,.04f,0)),room.TransformPoint(new Vector3(15.9f,.04f,0)));
            yield return UseStation(TowerAction.Lookout);
            if(blocked||!Check(GameState.HasFlag("sendero.al_otro_lado"),"La posición física registra el lado exterior"))yield break;
            yield return Photo("03-mirador");
            yield return Reload("Mirador después de cruzar");
            if(blocked)yield break;
            room=FindAnyObjectByType<NaraTower>().transform;
            Check(room.InverseTransformPoint(Motor.transform.position).x>12 && GameState.HasFlag(NaraTower.Open),"Carga en el exterior con el corredor abierto");
            yield return Route("Volver a pie al lado de Nara",room.TransformPoint(new Vector3(13f,.04f,0)),room.TransformPoint(new Vector3(9.0f,.04f,0)));
            yield return UseStation(TowerAction.Return);
            if(blocked)yield break;
            Check(GameState.HasFlag(NaraTower.Returned) && !GameState.HasFlag("sendero.al_otro_lado"),"Se regresa físicamente y Nara reconoce la travesía");
            Check(Spot("cumbres.paso_a_valdara").GetAvailability(Interactor,out _)==Availability.Ready,"Se abre el regreso voluntario a Valdara");
            var save=FindAnyObjectByType<SaveSystem>();
            save.RequestSave("De vuelta del mirador con Nara");
            yield return Wait(.3f);
            File.Copy(save.FilePath,Path.Combine(OutputFolder,"despues-del-mirador.json"),true);
        }
    }
}
#endif
