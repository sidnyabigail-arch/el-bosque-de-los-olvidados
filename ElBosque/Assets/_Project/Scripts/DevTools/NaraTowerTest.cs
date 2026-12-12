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
        static bool desdeSaludo;
        protected override string OutputFolder => folder;
        protected override string Title => "La mesa de Nara y el corredor del pacto";
        public static void Run(string path)
        {
            desdeSaludo=false;folder=path;Directory.CreateDirectory(path);Launch<NaraTowerTest>();
        }
        public static void RunCampaign(string path)
        {
            desdeSaludo=true;folder=path;Directory.CreateDirectory(path);Launch<NaraTowerTest>();
        }
        IEnumerator CargarAutoguardado(string etiqueta)
        {
            var save=FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(()=>!save.SavePending && save.LastLabel==etiqueta,8);
            if(!Check(save.LastLabel==etiqueta && save.HasSave && save.Load(),"Autoguardado y carga · "+etiqueta))
            { blocked=true; yield break; }
            yield return Frames(12);
            Bind();
            yield return WaitFor(()=>director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked,6);
            if(!Check(director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked,"Control recuperado · "+etiqueta))
                blocked=true;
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
            if(desdeSaludo)
            {
                var save=FindAnyObjectByType<SaveSystem>();
                if(!Check(save && save.HasSave && save.Load(),"Cargar la partida de campaña de la mesa"))yield break;
                yield return Frames(12);
            }
            Bind();
            yield return WaitFor(()=>director.IsCameraSafe && Reader.IsGameplay && !Motor.IsLocked,6);
            var room=FindAnyObjectByType<NaraTower>().transform;
            var database=UnityEditor.AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
            var photo=database.FindEvidence("foto_alma_nara");
            Check(photo && photo.Illustration==UnityEditor.AssetDatabase.LoadAssetAtPath<Texture2D>(
                "Assets/_Project/Art/Comic/Apertura/p3_6.png"),"La fotografía del cuaderno usa la viñeta del sobre");
            var childPortrait=room.GetComponentsInChildren<Transform>().Single(t=>t.name=="La torre de la carta");
            var laterPortrait=room.GetComponentsInChildren<Transform>().Single(t=>t.name=="Alma ante la jamba");
            Check(childPortrait.GetComponent<Renderer>().sharedMaterial.GetTexture("_BaseMap")==photo.Illustration &&
                  laterPortrait.GetComponent<Renderer>().sharedMaterial.GetTexture("_BaseMap")!=photo.Illustration &&
                  laterPortrait.GetComponent<Renderer>().sharedMaterial.GetTexture("_BaseMap"),"Dos fotografías distintas de Alma, incluida la del sobre");
            var tablePhoto=room.GetComponentsInChildren<MeshFilter>(true).Single(f=>f.name=="Fotografía de la carta");
            Check(childPortrait.GetComponent<MeshFilter>().sharedMesh.uv.All(uv=>uv.x>0 && uv.y>0 && uv.x<1 && uv.y<1) &&
                  tablePhoto.sharedMesh.uv.Contains(Vector2.zero) && tablePhoto.sharedMesh.uv.Contains(Vector2.one),
                  "Solo el retrato de la pared encuadra el papel sepia");
            if(desdeSaludo)
            {
                if(!Check(ControlsInRoom("cumbres.Vestíbulo") && Notebook.Has(photo) &&
                    GameState.HasFlag("cumbres.nara.saludo") && !GameState.HasFlag("cumbres.nara.dos_tazas") &&
                    GameState.HasFlag(CumbresRecorrido.Puerta) && GameState.HasFlag(FloodedVillage.Key) &&
                    Bag().Split(',').Count(e=>e.Trim()==FloodedVillage.Key+"=1")==1,
                    "El saludo y la llave del Barquero llegan con la partida"))yield break;
            }
            else
            {
                Check(Station(TowerAction.Enter).GetAvailability(Interactor,out _)==Availability.Blocked,"El atrio espera la firma de la campanilla");
                foreach(var flag in new[]{"cumbres_llegada",CumbresRecorrido.Puerta,"testimonio_memoria","testimonio_cambio"})
                    GameState.SetFlag(flag);
                // Esta partida comienza frente al pórtico ya autorizado. Las campanas se prueban en el recorrido exterior.
                Notebook.Record(photo,"Traída en el sobre de Alma");
                foreach(string id in new[]{"carta_nara","croquis_casa_alma","testimonio_memoria","testimonio_cambio"}) Notebook.Record(database.FindEvidence(id),"Fuente de la partida de prueba");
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
            }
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
            yield return Press(GamepadButton.North);
            yield return Wait(.9f);
            if(!Check(GameState.HasFlag("cumbres.nara.plano_cotejado"),"La campanilla coteja la carta y ambos testimonios en el plano"))yield break;
            yield return UseStation(TowerAction.Lantern);
            if(blocked || !Check(GameState.HasFlag(NaraTower.Farewell) && Notebook.Has(database.FindEvidence(NaraTower.Farewell)),
                    "La placa de Despedida conserva su procedencia"))yield break;
            yield return Route("Del taller a la galería",room.TransformPoint(new Vector3(3.10f,.04f,.14f)),
                               room.TransformPoint(new Vector3(4.6f,.04f,.14f)));
            yield return Wait(.8f);
            if(talk.IsRunning){yield return Lines();yield return Wait(1);}
            yield return Travel(room.TransformPoint(new Vector3(5.15f,.04f,.10f)),.12f);
            yield return WaitFor(()=>director.Target==ElBosque.Cameras.CameraDirector.Mode.Iso && director.IsCameraSafe,4);
            if(!Check(!blocked && director.Target==ElBosque.Cameras.CameraDirector.Mode.Iso && director.IsCameraSafe,
                      "El paso desde el taller recupera ISO antes de la galería"))yield break;
            yield return Route("El rellano protegido",room.TransformPoint(new Vector3(6.90f,.04f,.10f)));
            if(talk.IsRunning){yield return Lines();yield return Wait(1);}
            if(blocked) yield break;
            yield return Use(Station(TowerAction.Gallery));
            if(!talk.ShowingChoices){ yield return Lines(); if(!talk.ShowingChoices) yield return Use(Station(TowerAction.Gallery)); }
            foreach(string topic in new[]{"alma","oficio","sendero",""})
            {
                yield return Choose(topic);
                if(blocked) yield break;
                yield return Lines();
            }
            yield return WaitFor(()=>director.IsCameraSafe && !director.CinematicActive,5);
            const string gallery="cumbres.Galería";
            yield return CheckRoomControl(gallery, room.right, "entre las señales y el rellano de Nara");
            yield return ReloadRoom(gallery, "En mitad de la galería con Nara");
            if(blocked)yield break;
            room=FindAnyObjectByType<NaraTower>().transform;
            yield return CheckRoomControl(gallery, room.right, "después de cargar en la galería");
            if(blocked)yield break;
            var lockStation=Station(TowerAction.Key);
            if(desdeSaludo)
            {
                if(!Check(lockStation.GetAvailability(Interactor,out _)==Availability.Ready,
                    "La cerradura reconoce la llave traída desde la Aldea"))yield break;
            }
            else
            {
                Check(lockStation.GetAvailability(Interactor,out string hint)==Availability.Blocked && hint.Contains("Barquero"),
                      "La cerradura identifica al Barquero cuando falta la llave");
                GameState.SetFlag("sumergida_llave_del_camino");
            }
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
            var villageSupport=room.Find("Apoyos de Valdara visibles desde el mirador/Apoyo de Valdara 1");
            var angle=villageSupport.localRotation;
            float motion=0;
            for(int frame=0;frame<30;frame++){ yield return null; motion=Mathf.Max(motion,Quaternion.Angle(angle,villageSupport.localRotation)); }
            Check(motion>.2f,"El apoyo de Valdara oscila mientras el gato está en el mirador");
            yield return Photo("03-mirador");
            yield return desdeSaludo ? CargarAutoguardado("Al otro lado del sendero") : Reload("Mirador después de cruzar");
            if(blocked)yield break;
            room=FindAnyObjectByType<NaraTower>().transform;
            Check(room.InverseTransformPoint(Motor.transform.position).x>12 && GameState.HasFlag(NaraTower.Open),"Carga en el exterior con el corredor abierto");
            yield return Route("Volver a pie al lado de Nara",room.TransformPoint(new Vector3(13f,.04f,0)),room.TransformPoint(new Vector3(9.0f,.04f,0)));
            yield return UseStation(TowerAction.Return);
            if(blocked)yield break;
            Check(GameState.HasFlag(NaraTower.Returned) && !GameState.HasFlag("sendero.al_otro_lado"),"Se regresa físicamente y Nara reconoce la travesía");
            Check(Spot("cumbres.paso_a_valdara").GetAvailability(Interactor,out _)==Availability.Ready,"Se abre el regreso voluntario a Valdara");
            if(desdeSaludo)
            {
                yield return CargarAutoguardado("De vuelta en el umbral");
                if(blocked)yield break;
                Check(GameState.HasFlag(NaraTower.Returned) && GameState.HasFlag(NaraTower.Farewell) &&
                    GameState.HasFlag(NaraTower.Open) && !GameState.HasFlag("sendero.al_otro_lado") &&
                    Spot("cumbres.paso_a_valdara").GetAvailability(Interactor,out _)==Availability.Ready,
                    "El umbral conserva Despedida y el regreso a Valdara tras cargar");
                yield break;
            }
            var saveFinal=FindAnyObjectByType<SaveSystem>();
            saveFinal.RequestSave("De vuelta del mirador con Nara");
            yield return Wait(.3f);
            File.Copy(saveFinal.FilePath,Path.Combine(OutputFolder,"despues-del-mirador.json"),true);
        }
    }
}
#endif
