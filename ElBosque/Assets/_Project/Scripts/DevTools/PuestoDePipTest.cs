#if UNITY_EDITOR
using System;
using System.Collections;
using System.IO;
using System.Linq;
using ElBosque.Core;
using ElBosque.Interaction;
using ElBosque.Mission;
using UnityEngine;
using UnityEngine.InputSystem.LowLevel;
using Puesto = ElBosque.Mission.PuestoDePip;

namespace ElBosque.DevTools
{
    public sealed class PuestoDePipTest : RecorridoConMandoTest
    {
        protected override string Title => "Los dos puestos de Pip";
        static string carpeta;
        const string Nota = "El puesto de flores de Pip";
        protected override string OutputFolder => carpeta;
        public static void Run(string salida)
        {
            carpeta = salida;
            Directory.CreateDirectory(carpeta);
            Launch<PuestoDePipTest>();
        }

        const string Charla = "pip_puesto.charlar";
        const string Reparar = "pip_puesto.reparar";
        static string Sitio(int numero) => "pip_puesto.lugar_" + numero;

        Transform[] Visibles(string nombre)
        {
            var montaje = FindAnyObjectByType<PuestoDePipMontaje>();
            return montaje ? montaje.GetComponentsInChildren<Transform>().Where(t => t.name == nombre).ToArray() : Array.Empty<Transform>();
        }

        bool Mostrador(bool roto)
        {
            var mesas = Visibles("Mostrador de madera");
            return mesas.Length == 1 && mesas[0].GetComponent<Renderer>() &&
                Mathf.Abs(Mathf.DeltaAngle(0, mesas[0].localEulerAngles.z) - (roto ? -12f : 0f)) < .1f;
        }

        bool Montado(int lugar)
        {
            var puestos = Visibles("Puesto de flores de Pip");
            return puestos.Length == 1 && puestos[0].Find("Ramo de Pip") &&
                Vector3.Distance(puestos[0].position, PuestoDePipArte.Lugares[lugar-1].posicion) < .1f &&
                Visibles("Marca para el puesto de Pip").Length == 0;
        }

        IEnumerator Accion(PersistentInteractable target, string respuesta = null)
        {
            if(!target){Stop("Falta la estación");yield break;}
            // Aproximación situada por estación: la acción y la lectura usan el mando.
            bool reached=false;
            foreach(float distance in new[]{.85f,.68f,1f})
            {
                for(int i=0;i<12;i++)
                {
                    float yaw=i*30f;
                    var candidate=target.InteractionPoint-Quaternion.Euler(0,yaw,0)*Vector3.forward*distance;
                    if(!Physics.Raycast(candidate+Vector3.up*.5f,Vector3.down,out var ground,2.4f,~0,QueryTriggerInteraction.Ignore)
                        || ground.normal.y<.75f || !Motor.IsSpaceFree(ground.point+Vector3.up*.025f))continue;
                    Teleport(ground.point+Vector3.up*.025f,yaw);
                    yield return Wait(.33f);
                    if(director.IsCameraSafe && Reader.IsGameplay && Same(Interactor.Current,target) && Interactor.CurrentAvailability==Availability.Ready){reached=true;break;}
                }
                if(reached)break;
            }
            if(!reached){Stop("Foco "+target.PersistentId+" · "+Describe(Interactor.Current));yield break;}
            Check(true,"Foco con mando · "+target.PersistentId+" · "+target.Prompt);
            bool ejecutada=false;
            void Ejecutar(IInteractable objeto){if(Same(objeto,target))ejecutada=true;}
            Interactor.Interacted+=Ejecutar;
            try
            {
                float limite=Time.time+target.HoldSeconds+2f;
                var apretado=new GamepadState().WithButton(GamepadButton.South);
                do
                {
                    UnityEngine.InputSystem.InputSystem.QueueStateEvent(Pad,apretado);
                    yield return null;
                }while(!ejecutada && Time.time<limite);
                UnityEngine.InputSystem.InputSystem.QueueStateEvent(Pad,new GamepadState());
                yield return null;
            }
            finally{Interactor.Interacted-=Ejecutar;}
            if(!ejecutada)
            {
                Stop("El mando no completó "+target.PersistentId+" · "+Reader.Context+" · "+
                    Describe(Interactor.Current)+" · progreso "+Interactor.HoldProgress);
                yield break;
            }
            yield return Wait(.2f);
            if(talk.IsRunning) yield return Lines();
            if (respuesta != null)
            {
                if (!talk.ShowingChoices || talk.Choices.Count != 2 ||
                    talk.Choices[0].text != "Te ayudo" || talk.Choices[1].text != "Vuelvo más tarde")
                { Stop("Faltan las dos respuestas a la oferta de Pip"); yield break; }
                for (int i=0; i<2 && talk.Choices[talk.Selected].text!=respuesta; i++)
                    yield return Press(GamepadButton.DpadDown);
                if (talk.Choices[talk.Selected].text != respuesta)
                { Stop("El mando no seleccionó " + respuesta); yield break; }
                yield return Press(GamepadButton.South);
                yield return Lines();
            }
            yield return Wait(.35f);
        }
        IEnumerator Cargar(string path)
        {
            var old=FindAnyObjectByType<SaveSystem>();
            var db=Resources.FindObjectsOfTypeAll<GameDatabase>().First(x=>x.name=="GameDatabase");
            if(!File.Exists(path)){Stop("No existe la partida "+path);yield break;}
            if(!SaveSystem.LoadFile(path,"Valdara",db)){Stop("Carga fallida "+path);yield break;}
            yield return WaitFor(()=>!old,30);
            if(old){Stop("No se descargó la escena previa");yield break;}
            yield return Frames(12);Bind();
            yield return WaitFor(()=>director.IsCameraSafe && Reader.IsGameplay,10);
        }
        IEnumerator Rama(bool devuelta,int lugar)
        {
            string rama=devuelta?"devuelta":"anudada";
            yield return Cargar(Path.Combine(Environment.GetEnvironmentVariable("PIP_SEMILLAS"),rama+".json"));
            if(blocked)yield break;
            bool Cintas()=>GameState.Reached("subbosque.cinta_devuelta")==devuelta &&
                GameState.Reached("subbosque.cinta_anudada")!=devuelta;
            if(!Check(Puesto.Actual==Puesto.Paso.Ofrecer && Cintas(),"Partida del rescate · "+rama)){blocked=true;yield break;}
            var rincon = Spot(Charla);
            if (!rincon || !Mostrador(true)) { Stop("Falta Pip o el mostrador roto en Valdara"); yield break; }
            var pip = rincon.transform.parent;
            var altillo = pip.position;
            var guardado = FindAnyObjectByType<SaveSystem>();
            int anteriores = guardado.SavesWritten;
            if (!devuelta)
            {
                var contenidoPrevio = guardado.HasSave ? File.ReadAllText(guardado.FilePath) : null;
                yield return Accion(rincon, "Vuelvo más tarde");
                if (blocked) yield break;
                var contenidoActual = guardado.HasSave ? File.ReadAllText(guardado.FilePath) : null;
                if (!Check(Puesto.Actual == Puesto.Paso.Ofrecer && !talk.IsRunning &&
                    guardado.SavesWritten == anteriores && !guardado.SavePending && contenidoPrevio == contenidoActual &&
                    !Notebook.Places.Any(p => p.Name == Nota), "Aplazar deja la oferta abierta sin nota ni escritura"))
                { blocked = true; yield break; }
            }
            yield return Accion(rincon, "Te ayudo");
            if (blocked) yield break;
            yield return Autoguardado(guardado, anteriores, rama, "oferta", Puesto.Paso.Reparar);
            if (blocked) yield break;
            anteriores = guardado.SavesWritten;
            yield return Accion(Spot(Reparar));
            if (blocked) yield break;
            yield return Autoguardado(guardado, anteriores, rama, "reparacion", Puesto.Paso.Elegir);
            if (blocked) yield break;
            bool DosMarcas() => Visibles("Marca para el puesto de Pip").Length == 2 &&
                Enumerable.Range(1,2).All(n => Spot(Sitio(n)) && Spot(Sitio(n)).GetAvailability(Interactor,out _) == Availability.Ready);
            if (!Mostrador(false) || !DosMarcas()) { Stop("La reparación debe enderezar la mesa y ofrecer dos marcas"); yield break; }
            Check(true, "Mostrador enderezado y ambas marcas visibles y disponibles");
            anteriores = guardado.SavesWritten;
            yield return Accion(Spot(Sitio(lugar)));
            if (blocked) yield break;
            yield return Wait(.6f);
            if (!Montado(lugar) || Vector3.Distance(pip.position, altillo) >= .05f)
            { Stop("El michi debe colocar el ramo en el puesto elegido mientras Pip espera en el altillo"); yield break; }
            yield return Autoguardado(guardado, anteriores, rama, "eleccion", Puesto.Paso.Cerrar);
            if (blocked) yield break;
            yield return Cargar(Archivo(rama,"eleccion"));
            if (blocked) yield break;
            if (!Montado(lugar) || Puesto.LugarElegido != lugar || Puesto.Actual != Puesto.Paso.Cerrar || !Cintas())
            { Stop("La elección y su geometría no se restauran antes del cierre"); yield break; }
            Check(true, "Un solo puesto y ramo en el lugar elegido al cargar");
            spoken.Clear();
            guardado = FindAnyObjectByType<SaveSystem>();
            anteriores = guardado.SavesWritten;
            yield return Accion(Spot(Charla));
            if (blocked) yield break;
            Check(spoken.Any(line => line.Contains(devuelta ? "muñeca" : "poste del pozo")), "Pip reconoce el destino original de la cinta");
            yield return Autoguardado(guardado, anteriores, rama, "cierre", Puesto.Paso.Terminado);
            if (blocked) yield break;
            yield return Cargar(Archivo(rama,"cierre"));
            if (blocked) yield break;
            Check(Puesto.Actual == Puesto.Paso.Terminado && Puesto.LugarElegido == lugar && Cintas() &&
                Montado(lugar) && Notebook.Places.Count(p => p.Name == Nota) == 1,
                "Tras cargar se conservan el cierre, el puesto único, la cinta y una única nota");
        }

        string Archivo(string rama, string paso) => Path.Combine(OutputFolder, rama + "-" + paso + ".json");
        IEnumerator Autoguardado(SaveSystem save, int antes, string rama, string nombre, Puesto.Paso esperado)
        {
            yield return WaitFor(() => save.SavesWritten > antes && !save.SavePending && save.HasSave, 12f);
            if (save.SavesWritten <= antes || save.SavePending || !save.HasSave || Puesto.Actual != esperado)
            { Stop("No se confirmó el autoguardado de "+nombre+" en "+rama); yield break; }
            File.Copy(save.FilePath, Archivo(rama,nombre), true);
            Check(true, "Autoguardado real tras " + nombre + " · " + rama);
        }
        protected override IEnumerator Checks()
        {
            Directory.CreateDirectory(OutputFolder);Bind();
            if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("PIP_SEMILLAS")) ||
                string.IsNullOrEmpty(Environment.GetEnvironmentVariable("XDG_CONFIG_HOME")))
            { Stop("Faltan la carpeta de semillas o el perfil privado"); yield break; }
            Log("Prueba focalizada. Se sitúa al gato en suelo cercano a cada estación y se acciona con mando; no mide trayectos entre ellas.");
            if(!Check(Path.GetFullPath(FindAnyObjectByType<SaveSystem>().FilePath).StartsWith(Path.GetFullPath(Environment.GetEnvironmentVariable("XDG_CONFIG_HOME"))+"/"),"Ranura privada"))yield break;
            yield return Rama(false,1);if(!blocked)yield return Rama(true,2);
        }
    }
}
#endif
