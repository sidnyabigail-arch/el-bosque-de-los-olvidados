// Ejecutar desde Inicio con cortezas_porche.sh continuo. Solo se conduce mediante mando.
using System;
using System.IO;
using ElBosque.Combat;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using ElBosque.Core;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.Dialogue;
using ElBosque.Cameras;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using ElBosque.Interaction;
using ElBosque.Resonance;
using ElBosque.UI;

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().path != "Assets/_Project/Scenes/Inicio.unity")
    throw new InvalidOperationException("Arrancar en Inicio, en Play sin pausar.");
if (UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include).Length != 0)
    throw new InvalidOperationException("Ya hay una ranura de partida cargada en esta sesión.");
// El lanzador genera esta copia en una toma privada y conserva allí la semilla y el informe.
const string dir = "__TOMA_PRIVADA_CORTEZAS__";
if (!Path.IsPathRooted(dir) || !Directory.Exists(dir) || File.Exists(Path.Combine(dir,"guardado.json")))
    throw new InvalidOperationException("Usa tools/campana/cortezas_porche.sh con una toma nueva.");
string Seed() => Path.Combine(dir,"semilla.json");
string Slot() => Path.Combine(dir,"guardado.json");
string log = Path.Combine(dir, "recorrido.txt");
var flags = BindingFlags.NonPublic | BindingFlags.Instance;
var fileName = typeof(SaveSystem).GetField("fileName", flags);
var standalone = typeof(SaveSystem).GetField("standaloneFile", flags);
var db = AssetDatabase.LoadAssetAtPath<GameDatabase>("Assets/_Project/Data/GameDatabase.asset");
if (!db || fileName == null || standalone == null || !File.Exists(Seed())) throw new InvalidOperationException("Faltan la semilla, la base de datos o los campos de ranura.");
Gamepad pad = null;
var muted = new List<InputDevice>();
UnityEngine.Events.UnityAction<Scene, LoadSceneMode> onLoad = null;
Action<PlayModeStateChange> onExit = null;
void Finish()
{
    SceneManager.sceneLoaded -= onLoad;
    EditorApplication.playModeStateChanged -= onExit;
    if (pad != null && pad.added) InputSystem.RemoveDevice(pad);
    foreach (var d in muted) if (d.added) InputSystem.EnableDevice(d);
}
void Record(string line) => File.AppendAllText(log, line + "\n");
IEnumerator Sequence(SaveSystem save)
{
    yield return null;
    if(save.FilePath!=Slot() || NightSequence.Current!=NightSequence.Step.Fight || !GameState.HasFlag("noche_combate") ||
       GameState.IsConsumed("valdara.encuentro_noche")) throw new InvalidOperationException("Se esperaba el combate pendiente en la ranura privada");
    var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    var combat=cat.GetComponent<CatCombat>();
    var pulse=cat.GetComponent<ResonancePulse>();
    var enc=UnityEngine.Object.FindObjectsByType<EncounterController>().Single(e=>e.PersistentId=="valdara.encuentro_noche");
    var enemies=(Corteza[])typeof(EncounterController).GetField("enemies",flags).GetValue(enc);
    var threat=typeof(EncounterController).GetProperty("AmenazaNocturna",flags);
    var exposed=typeof(Corteza).GetProperty("SelloExpuesto",flags);
    var inReach=typeof(Corteza).GetMethod("AlAlcanceDelZarpazo",flags);
    var night=UnityEngine.Object.FindAnyObjectByType<NightSequence>();
    var fold=(Cutscene)typeof(NightSequence).GetField("foldCutscene",flags).GetValue(night);
    if(enemies.Length!=2 || enemies.Any(e=>e.IsDisarmed) || !fold || fold.HasPlayed)
        throw new InvalidOperationException("La pareja o el pliegue ya están resueltos");
    var box=enc.GetComponent<BoxCollider>();
    var origin=cat.transform.position;
    int hits=combat.SwingsConnected, pulses=pulse.PulsesFired, retries=enc.Retries, teleports=0;
    void Moved(){if(enc.Current!=EncounterController.State.Completed)teleports++;}
    void Neutral() => InputSystem.QueueStateEvent(pad,new GamepadState());
    Vector2 Stick(Vector3 delta) => new Vector2(Vector3.Dot(delta,cat.WorldDirection(Vector2.right)),Vector3.Dot(delta,cat.WorldDirection(Vector2.up))).normalized;
    IEnumerator Walk(Vector3 delta,float seconds)
    {
        Vector2 stick=Stick(delta);
        InputSystem.QueueStateEvent(pad,new GamepadState {leftStick=stick});
        yield return new WaitForSeconds(seconds);
    }
    IEnumerator Press(GamepadButton button,Vector2 stick=default)
    {
        InputSystem.QueueStateEvent(pad,new GamepadState {leftStick=stick}.WithButton(button));
        yield return null; yield return null;
        Neutral(); yield return null;
    }
    cat.Teleported+=Moved;
    try
    {
        Record("Entrada natural · gato="+origin+" · encuentro="+enc.Current);
        float deadline=Time.realtimeSinceStartup+15;
        while(enc.Current!=EncounterController.State.Active && Time.realtimeSinceStartup<deadline)
        {
            Vector3 delta=Vector3.ProjectOnPlane(box.transform.TransformPoint(box.center)-cat.transform.position,Vector3.up);
            if(enc.Current==EncounterController.State.Idle && delta.magnitude>.25f) yield return Walk(delta,.08f);
            else { Neutral(); yield return null; }
        }
        Neutral();
        if(enc.Current!=EncounterController.State.Active) throw new InvalidOperationException("No se activó el combate andando · gato="+cat.transform.position);
        Record("Combate activo · gato="+cat.transform.position);
        var states=new Corteza.State[2];
        deadline=Time.realtimeSinceStartup+150;
        while(enc.Current!=EncounterController.State.Completed && Time.realtimeSinceStartup<deadline)
        {
            if(teleports>0 || retries!=enc.Retries || enc.Current!=EncounterController.State.Active)
                throw new InvalidOperationException("Se interrumpió el intento continuo · estado="+enc.Current+" · recolocaciones="+teleports);
            for(int i=0;i<2;i++) if(states[i]!=enemies[i].Current)
            {
                states[i]=enemies[i].Current;
                if(states[i]==Corteza.State.Windup || states[i]==Corteza.State.Disarmed)
                    Record($"Defensa {i+1} · {states[i]} · muescas {enemies[i].Health.Current} · gato={cat.transform.position}");
            }
            var enemy=(Corteza)threat.GetValue(enc);
            if(!enemy) {yield return null;continue;}
            var offset=Vector3.ProjectOnPlane(enemy.transform.position-cat.transform.position,Vector3.up);
            if((bool)exposed.GetValue(enemy) && (bool)inReach.Invoke(enemy,new object[]{cat.transform.position}))
            {
                Neutral(); yield return new WaitForSeconds(.09f);
                yield return Press(GamepadButton.West); yield return new WaitForSeconds(.14f);
            }
            else if(enemy.Current==Corteza.State.Windup || enemy.Current==Corteza.State.Strike)
            {
                if(enemy.Current==Corteza.State.Windup && pulse.CooldownRemaining<=0f && offset.magnitude<pulse.Radius && !(combat.IsAttacking || combat.IsDodging || combat.IsHurt) && !cat.IsBusy)
                {
                    yield return Press(GamepadButton.North);
                }
                else if(offset.magnitude<2.15f)
                {
                    yield return Walk(-offset,.075f);
                    if(enemy.Current==Corteza.State.Windup && enemy.WindupDuration-enemy.StateTime<.17f &&
                        offset.magnitude<1.65f && !combat.IsDodging)
                        yield return Press(GamepadButton.East,Stick(-offset));
                }
                else {Neutral();yield return null;}
            }
            else if(offset.magnitude>.88f) yield return Walk(offset,.09f);
            else {Neutral();yield return new WaitForSeconds(.07f);}
        }
        Neutral();
        if(enc.Current!=EncounterController.State.Completed || !enemies.All(e=>e.IsDisarmed) ||
            combat.SwingsConnected<=hits || teleports!=0 || retries!=enc.Retries)
            throw new InvalidOperationException($"Falta victoria continua · encuentro={enc.Current} · muescas={enemies[0].Health.Current}/{enemies[1].Health.Current} · zarpazos={combat.SwingsConnected-hits} · pulsos={pulse.PulsesFired-pulses} · recolocaciones={teleports}");
        Record($"Dos defensas desarmadas · zarpazos conectados={combat.SwingsConnected-hits} · pulsos={pulse.PulsesFired-pulses} · reintentos={enc.Retries-retries} · recolocaciones={teleports}");
        deadline=Time.realtimeSinceStartup+5;
        while(!fold.IsPlaying && Time.realtimeSinceStartup<deadline) yield return null;
        if(!fold.IsPlaying || !GameState.IsConsumed(enc.PersistentId)) throw new InvalidOperationException("No se observó el inicio del corto de la casa tras la victoria");
        Record("FIN · combate continuo desde la entrada y pliegue en curso");
    }
    finally {cat.Teleported-=Moved;Neutral();}
    Finish();
}

IEnumerator Guard(IEnumerator operation)
{
    var stack = new Stack<IEnumerator>();
    stack.Push(operation);
    while (stack.Count > 0)
    {
        object current = null;
        bool more = false;
        try
        {
            more = stack.Peek().MoveNext();
            if (more) current = stack.Peek().Current;
        }
        catch (Exception e)
        {
            while(stack.Count>0)(stack.Pop() as IDisposable)?.Dispose();
            File.WriteAllText(Path.Combine(dir,"combate.txt"),CombatLog.Dump(false));
            Record("FALLO · " + e);
            Finish();
            yield break;
        }
        if (!more) { stack.Pop(); continue; }
        if (current is IEnumerator nested) stack.Push(nested);
        else yield return current;
    }
}
onExit = state => { if (state == PlayModeStateChange.ExitingPlayMode) { Record("FALLO · Play interrumpido"); Finish(); } };
onLoad = (scene, mode) =>
{
    var saves = UnityEngine.Object.FindObjectsByType<SaveSystem>(FindObjectsInactive.Include);
    foreach (var s in saves) { fileName.SetValue(s,Slot()); standalone.SetValue(s,Slot()); }
    if (scene.name != "Valdara" || saves.Length != 1 || saves[0].FilePath != Slot())
    {
        Record("FALLO · Escena o ranura inesperada");
        EditorApplication.isPlaying = false;
        return;
    }
    saves[0].StartCoroutine(Guard(Sequence(saves[0])));
};
try
{
    foreach (var d in InputSystem.devices.ToArray())
        if (d.enabled) { muted.Add(d); InputSystem.DisableDevice(d); }
    pad = InputSystem.AddDevice<Gamepad>("Combate continuo del porche");
    SceneManager.sceneLoaded += onLoad;
    EditorApplication.playModeStateChanged += onExit;
    if (!SaveSystem.LoadFile(Seed(), "Valdara", db)) throw new InvalidOperationException("No pudo cargarse la semilla");
}
catch { Finish(); throw; }
return dir;
