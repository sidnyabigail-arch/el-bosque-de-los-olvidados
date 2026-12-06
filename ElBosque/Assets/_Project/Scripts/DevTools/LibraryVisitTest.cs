#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;

namespace ElBosque.DevTools
{
    /// <summary>Visita de C04 con el mando virtual. La vista seccionada es una cámara de revisión de la planta.</summary>
    public class LibraryVisitTest : LibraryApproachTest
    {
        static string folder;
        protected override string Title => "Visita de la biblioteca";
        public static void Run(string output)
        {
            folder=output;
            Directory.CreateDirectory(output);
            Launch<LibraryVisitTest>();
        }

        IEnumerator Photograph(string title)
        {
            ScreenCapture.CaptureScreenshot(Path.Combine(folder,title+".png"));
            yield return Frames(4);
        }

        IEnumerator Go(Vector3 dest)
        {
            for (int i=0; i<150; i++)
            {
                Vector3 delta=Vector3.ProjectOnPlane(dest-Motor.transform.position,Vector3.up);
                if (delta.magnitude<.13f) break;
                yield return Hold(StickFor(delta)*(delta.magnitude<.45f?.55f:1f),.08f,false,false);
            }
            yield return Hold(Vector2.zero,.14f);
        }

        protected override IEnumerator Checks()
        {
            GameState.TryConsume("bienvenida_valdara");
            foreach (var film in FindObjectsByType<Cutscene>(FindObjectsInactive.Include))
                if (film.PlayWhen=="bienvenida_valdara") film.Resolve();
            var entrances=FindObjectsByType<LibraryPassage>();
            var enter=entrances.First(p=>p.PersistentId.EndsWith("entrada"));
            var exit=entrances.First(p=>p.PersistentId.EndsWith("salida"));
            var room=exit.transform.parent;
            var director=View.GetComponent<CameraDirector>();
            yield return WalkLibraryEntrance(folder,enter);
            yield return Wait(2.1f);
            bool inside=director.Zone != null && director.Zone.ZoneId=="valdara.biblioteca.archivo" && director.Target==CameraDirector.Mode.Ter;
            Expect(inside && !Motor.IsLocked,"La puerta lleva al interior en TER y devuelve el mando");
            if (!inside) yield break;
            yield return Photograph("04-llegada-TER");
            // El paseo arquitectónico revisa también la mesa en su estado de misión accesible.
            GameState.SetFlag("lira_espera");
            GameState.SetFlag("lira_placa");
            GameState.TryConsume("valdara.biblioteca.copia_aislada");
            yield return Frames(3);
            var stations=room.GetComponentsInChildren<InspectionPoint>();
            Expect(stations.Length==5 && room.Find("Puesto de Lira"),"Cinco estaciones de lectura y el puesto de Lira");
            foreach (var read in stations)
            {
                yield return Go(room.position);
                if (read.ActorPosition.y-room.position.y>.3f)
                    yield return Go(read.ActorPosition-read.ActorForward*.99f);
                yield return Go(read.ActorPosition);
                float distance=Vector3.ProjectOnPlane(read.ActorPosition-Motor.transform.position,Vector3.up).magnitude;
                Motor.FaceTowards(read.ActorForward);
                yield return Wait(.32f);
                bool offered=ReferenceEquals(Interactor.Current,read);
                Expect(distance<.43f && offered,$"{read.Title}, llegada a pie {distance:F2} m, foco {Describe(Interactor.Current)}");
                if (!offered) continue;
                yield return Press(GamepadButton.South);
                yield return Wait(2.15f);
                Expect(director.ActiveInspection==read,"Inspección de "+read.Title);
                yield return Photograph("05-"+read.PersistentId.Split('.').Last());
                yield return Press(GamepadButton.East);
                yield return Wait(.9f);
            }
            yield return Go(room.position);
            yield return Photograph("06-pasillo-TER");
            yield return Section(room);
            Vector3 doorstep=room.TransformPoint(new Vector3(0,0,-3.15f));
            yield return Go(doorstep); Motor.FaceTowards(-room.forward);yield return Wait(.45f);
            Expect(ReferenceEquals(Interactor.Current,exit),"Salida accesible al regresar andando");
            if (ReferenceEquals(Interactor.Current,exit)) yield return Press(GamepadButton.South);
            yield return Wait(2.2f);
            Expect((Motor.transform.position-enter.transform.position).magnitude<1.6f && !Motor.IsLocked,"Regreso al descansillo exterior");
            yield return Photograph("08-regreso");
        }

        IEnumerator Section(Transform room)
        {
            var hidden=new List<Renderer>();
            var testCamera=new GameObject("Cámara de revisión de la planta").AddComponent<Camera>();
            try
            {
                foreach (Transform t in room)
                {
                    bool shell=t.name.StartsWith("Corteza interior") || t.name.StartsWith("Pilar de madera")
                        || t.name.StartsWith("Rama de la bóveda") || t.name.StartsWith("Farol de lectura")
                        || t.name.StartsWith("Glicinas");
                    if (t.name!="Bóveda de madera" && !(shell && t.localPosition.z<-.8f)) continue;
                    foreach (var r in t.GetComponentsInChildren<Renderer>()) if (r.enabled) { r.enabled=false;hidden.Add(r); }
                }
                var hud=FindAnyObjectByType<ElBosque.UI.HudView>();
                var doc=hud.GetComponent<UnityEngine.UIElements.UIDocument>();
                var ui=doc.rootVisualElement;
                ui.style.visibility=UnityEngine.UIElements.Visibility.Hidden;
                testCamera.CopyFrom(View); testCamera.depth=View.depth+5;
                testCamera.clearFlags=CameraClearFlags.SolidColor;testCamera.backgroundColor=new Color(.13f,.085f,.065f);
                testCamera.transform.position=room.TransformPoint(new Vector3(.1f,10.6f,-14.1f));
                testCamera.transform.LookAt(room.TransformPoint(new Vector3(0,.93f,.3f)));
                testCamera.orthographic=true;testCamera.orthographicSize=4.75f;
                testCamera.nearClipPlane=.04f;testCamera.farClipPlane=29;
                testCamera.ResetProjectionMatrix();
                yield return Frames(6);
                yield return Photograph("07-planta-en-seccion");
            }
            finally
            {
                var hud=FindAnyObjectByType<ElBosque.UI.HudView>();
                if(hud) hud.GetComponent<UnityEngine.UIElements.UIDocument>().rootVisualElement.style.visibility=UnityEngine.UIElements.StyleKeyword.Null;
                foreach(var r in hidden) if (r) r.enabled=true;
                Destroy(testCamera.gameObject);
            }
        }
    }
}
#endif
