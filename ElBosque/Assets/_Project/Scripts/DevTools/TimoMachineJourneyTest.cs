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
using Q = ElBosque.Mission.TimoMachineQuest;
using S = ElBosque.Mission.TimoMachineQuest.Step;

namespace ElBosque.DevTools
{
    public sealed class TimoMachineJourneyTest : RecorridoConMandoTest
    {
        protected override string Title => "La máquina del mañana";
        protected override string OutputFolder => Environment.GetEnvironmentVariable("ENSAYO_RUTA");
        public static void Run() => Launch<TimoMachineJourneyTest>();
        [Serializable] class Slot { public string scene,label; public string[] flags,placeNames,placeNotes; }
        static Slot Read(string path) => JsonUtility.FromJson<Slot>(File.ReadAllText(path));
        TimoMachineWorkshop Detail(S step) => FindObjectsByType<TimoMachineWorkshop>().FirstOrDefault(x=>x.Step==step);
        IEnumerator LoadBase(string key)
        {
            var path = Environment.GetEnvironmentVariable(key);
            var slot = Read(path);
            var old = FindAnyObjectByType<SaveSystem>();
            var db = Resources.FindObjectsOfTypeAll<GameDatabase>().First(x=>x.name=="GameDatabase");
            if (!Check(slot.scene=="Valdara" && !slot.flags.Any(f=>f.StartsWith("timo.maquina.")) &&
                SaveSystem.LoadFile(path,"Valdara",db),"Cargar "+key+" · "+slot.label)) {blocked=true;yield break;}
            yield return WaitFor(()=>!old,25);
            yield return Frames(15); Bind();
            yield return WaitFor(()=>Reader.IsGameplay && director.IsCameraSafe && !Motor.IsLocked,12);
        }
        IEnumerator Act(S step)
        {
            Interactable target = step switch {
                S.Start or S.Pulse => FindAnyObjectByType<PuebloVivoTimoAparato>(),
                S.Study or S.Finish => FindAnyObjectByType<TimoConversacionMaquina>(),
                S.Repair => Detail(S.BrokenPart), S.Isolate => Detail(S.Order), _ => Detail(step) };
            if (!target || !Check(target.Prompt==Q.Prompt(step),"Verbo de "+step+" · "+target?.Prompt)) {Stop("Falta acceso a "+step);yield break;}
            yield return Use(target);
            if(blocked) yield break;
            if(target.HoldSeconds>0) yield return HoldState(new GamepadState().WithButton(GamepadButton.South),target.HoldSeconds+.3f);
            if (talk.IsRunning) yield return Lines();
            yield return WaitFor(()=>Q.Done(step),4);
            if(!Check(Q.Done(step),"Aplicado con mando · "+step)) blocked=true;
        }
        IEnumerator Checkpoint(bool late)
        {
            var save = FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(()=>!save.SavePending && File.Exists(save.FilePath) &&
                Read(save.FilePath).flags.Contains("timo.maquina.eje_reparado"),8);
            var slot=Read(save.FilePath);
            bool good=slot.flags.Contains("timo.maquina.eje_reparado") && slot.flags.Contains("timo.maquina.aislada") &&
                slot.flags.Contains("timo.maquina.simulacion_antigua")==late && slot.placeNames.Contains("El pasador nuevo");
            if(!Check(good,"Autoguardado del taller · "+slot.label)) {blocked=true;yield break;}
            File.Copy(save.FilePath,Path.Combine(OutputFolder,late?"tardia-tareas.json":"temprana-tareas.json"),true);
            if(!Check(save.Load(),"Carga por el SaveSystem de la ranura escrita por la misión")) {blocked=true;yield break;}
            yield return WaitFor(()=>!save,25);yield return Frames(15);Bind();
            if(!Check(Q.Can(S.Pulse) && Q.Postgame==late && !Q.Rewarded,"Vuelve el mismo taller listo para la prueba")) blocked=true;
        }
        IEnumerator Branch(bool late)
        {
            yield return LoadBase(late?"TIMO_TARDIA":"TIMO_FIRMA"); if(blocked)yield break;
            if(!Check(GameState.Reached("firma_nara_cotejada") && Q.Postgame==late,"Firma de Nara y variante inicial del guardado")) {blocked=true;yield break;}
            // Una sola aproximación situada por rama; acciones y desplazamientos locales usan el mando.
            Teleport(P(17.6f,23.9f)+Vector3.up*.035f,18); yield return Wait(.6f);
            spoken.Clear(); yield return Act(S.Start); if(blocked)yield break;
            Check(spoken.Any(s=>s.Contains(late?"BOBINA DESCONECTADA":"ORDEN PENDIENTE")),"Texto de apertura de la transmisión");
            var pin=Detail(S.BrokenPart).transform.Find("Extremo partido");
            var terminal=Detail(S.Order).transform.Find("Terminal de la raíz");
            var door=Detail(S.ShiftedDoor).transform.Find("Pestillo descentrado de la hoja");
            var oldPin=pin.localPosition;var oldTerminal=terminal.localPosition;var oldDoor=door.localPosition;
            Check(Detail(S.BrokenPart).transform.Find("Cubo del eje del vehículo").gameObject.activeInHierarchy==late,"Eje de vehículo solo en la simulación antigua");
            foreach(var step in late?new[]{S.Order,S.ShiftedDoor,S.BrokenPart,S.Study,S.Isolate,S.Repair}:new[]{S.BrokenPart,S.Order,S.ShiftedDoor,S.Study,S.Repair,S.Isolate})
            { yield return Act(step);if(blocked)yield break; }
            Check(Vector3.Distance(pin.localPosition,oldPin)>.02f && Vector3.Distance(terminal.localPosition,oldTerminal)>.08f,"Pasador y terminal han cambiado físicamente");
            yield return Checkpoint(late);if(blocked)yield break;
            spoken.Clear();yield return Act(S.Pulse);if(blocked)yield break;
            Check(spoken.Any(s=>s.Contains(late?"PRUEBA DE RUTA":"ORDEN RECHAZADA")),"Desenlace propio de la grabación");
            Check(Vector3.Distance(Detail(S.ShiftedDoor).transform.Find("Pestillo descentrado de la hoja").localPosition,oldDoor)>.03f,"El pestillo se alinea tras la prueba");
            yield return Act(S.Finish);if(blocked)yield break;
            var save=FindAnyObjectByType<SaveSystem>();
            yield return WaitFor(()=>Read(save.FilePath).flags.Contains("timo.maquina.mantenimiento"),6);
            var final=Read(save.FilePath);
            Check(Q.Rewarded && final.flags.Contains("timo.maquina.mantenimiento") && final.placeNotes.Any(s=>s.Contains("gancho") && s.Contains("lámpara")),"Recompensa y sus indicaciones conservadas en la ranura");
            File.Copy(save.FilePath,Path.Combine(OutputFolder,late?"tardia-final.json":"temprana-final.json"),true);
        }
        protected override IEnumerator Checks()
        {
            Bind();
            string privateProfile = Path.GetFullPath(Path.Combine(OutputFolder,"perfil")) + Path.DirectorySeparatorChar;
            if(!Check(Path.GetFullPath(FindAnyObjectByType<SaveSystem>().FilePath).StartsWith(privateProfile,StringComparison.Ordinal),
                      "Ranura bajo el perfil privado de esta ronda")) yield break;
            yield return LoadBase("TIMO_ANTES");if(blocked)yield break;
            Check(!Q.Can(S.Start) && FindAnyObjectByType<PuebloVivoTimoAparato>().Prompt!=Q.Prompt(S.Start),"Antes de cotejar la firma el aparato conserva su acción de campaña");
            yield return Branch(false);if(!blocked) yield return Branch(true);
            if(!blocked) yield return TimoMaintenanceCheck.Run((ok,msg)=>Check(ok,msg));
        }
    }
}
#endif
