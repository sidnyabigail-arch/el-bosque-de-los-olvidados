// Ensayo de la primera noche. Véase cortezas_porche.sh para ejecutarlo en Inicio.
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

if (!EditorApplication.isPlaying || EditorApplication.isPaused || SceneManager.GetActiveScene().name != "Inicio")
    throw new InvalidOperationException("Arrancar en Inicio, en Play sin pausar.");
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
IEnumerator DesdeDespertar(CatMotor cat)
{
    var pip=GameObject.Find("Mundo/Sector de Pip/Pip").GetComponent<Talker>();
    var door=UnityEngine.Object.FindObjectsByType<Door>().Single(x=>x.PersistentId=="valdara.casa.puerta");
    var point=UnityEngine.Object.FindObjectsByType<InspectionPoint>().Single(x=>x.PersistentId=="valdara.cerradura_pip");
    var inter=cat.GetComponent<Interactor>();
    var talk=UnityEngine.Object.FindAnyObjectByType<DialogueRunner>();
    var director=Camera.main.GetComponent<CameraDirector>();
    IEnumerator Hold(GamepadState state,float seconds)
    {
        InputSystem.QueueStateEvent(pad,state);
        yield return new WaitForSeconds(seconds);
    }
    IEnumerator Press(GamepadButton button)
    {
        yield return Hold(new GamepadState(),.15f);
        yield return Hold(new GamepadState().WithButton(button),.12f);
        yield return Hold(new GamepadState(),.12f);
    }
    GamepadState Toward(Vector3 delta,float strength)
    {
        var stick=new Vector2(Vector3.Dot(delta,cat.WorldDirection(Vector2.right)),Vector3.Dot(delta,cat.WorldDirection(Vector2.up))).normalized;
        return new GamepadState {leftStick=stick*strength};
    }
    IEnumerator Use(Interactable target)
    {
        float end=Time.realtimeSinceStartup+12;
        while((!object.ReferenceEquals(inter.Current,target) || inter.CurrentAvailability!=Availability.Ready) && Time.realtimeSinceStartup<end)
            yield return Hold(Toward(target.InteractionPoint-cat.transform.position,.66f),.07f);
        yield return Hold(new GamepadState(),.12f);
        if(!object.ReferenceEquals(inter.Current,target) || inter.CurrentAvailability!=Availability.Ready)
            throw new InvalidOperationException("Sin foco en "+target.Prompt+" · "+inter.Current?.Prompt);
        yield return Press(GamepadButton.South);
    }
    IEnumerator Close()
    {
        float end=Time.realtimeSinceStartup+6;
        while(!talk.IsRunning && Time.realtimeSinceStartup<end) yield return null;
        if(!talk.IsRunning) throw new InvalidOperationException("Falta la charla de Pip");
        for(int i=0;i<24 && talk.IsRunning;i++)
            yield return Press(talk.ShowingChoices && talk.CanLeave ? GamepadButton.East : GamepadButton.South);
        if(talk.IsRunning) throw new InvalidOperationException("Sigue abierta la charla de Pip");
    }
    Record("Despertar · gato="+cat.transform.position+" · Pip="+pip.transform.position);
    yield return Hold(new GamepadState(),1f);
    if(!door.IsOpen) { yield return Use(door); yield return Hold(new GamepadState(),.55f); }
    if(!door.IsOpen) throw new InvalidOperationException("La puerta sigue cerrada");
    Record("Puerta de la cabaña abierta");
    yield return Use(pip);
    yield return Close();
    if(!GameState.HasFlag(NightSequence.HelpFlag))
        throw new InvalidOperationException("La charla terminó sin aceptar la escolta");
    Record("Escolta aceptada");
    float nextSample=0f;
    float limit=Time.realtimeSinceStartup+100;
    while(!GameState.HasFlag(NightSequence.DoorFlag) && Time.realtimeSinceStartup<limit)
    {
        var delta=Vector3.ProjectOnPlane(pip.transform.position-cat.transform.position,Vector3.up);
        if(Time.realtimeSinceStartup>nextSample)
        {
            Record("Escolta · gato="+cat.transform.position+" · Pip="+pip.transform.position+" · distancia="+delta.magnitude);
            nextSample=Time.realtimeSinceStartup+10f;
        }
        yield return Hold(delta.magnitude>1.2f ? Toward(delta,1f) : new GamepadState(),.10f);
    }
    yield return Hold(new GamepadState(),.2f);
    if(!GameState.HasFlag(NightSequence.DoorFlag)) throw new InvalidOperationException("Pip no llegó al porche");
    Record("Pip en su puerta");
    yield return Use(point);
    yield return Hold(new GamepadState(),1.5f);
    if(director.ActiveInspection!=point) throw new InvalidOperationException("No se abrió la cerradura de Pip");
    yield return Press(GamepadButton.East);
    yield return Close();
    limit=Time.realtimeSinceStartup+6;
    while(NightSequence.Current!=NightSequence.Step.Fight && Time.realtimeSinceStartup<limit) yield return null;
    if(!point.WasRead || !GameState.HasFlag("noche_combate") || NightSequence.Current!=NightSequence.Step.Fight)
        throw new InvalidOperationException("La lectura y el diálogo no activaron el combate");
    Record("Entrada auténtica · escolta, cerradura y combate comprobados mediante mando");
}

IEnumerator Sequence(SaveSystem save)
{
    yield return null;
    if(save.FilePath!=Slot()) throw new InvalidOperationException("Ranura ajena");
    var cat=UnityEngine.Object.FindAnyObjectByType<CatMotor>();
    if(NightSequence.Current==NightSequence.Step.Night && GameState.HasFlag(NightSequence.WakeFlag))
        yield return DesdeDespertar(cat);
    if(!GameState.HasFlag("noche_combate") || NightSequence.Current!=NightSequence.Step.Fight)
        throw new InvalidOperationException("Fase o ranura inesperada");
    var enc=UnityEngine.Object.FindObjectsByType<EncounterController>().Single(e=>e.PersistentId=="valdara.encuentro_noche");
    var pair=(Corteza[])typeof(EncounterController).GetField("enemies",flags).GetValue(enc);
    var head=typeof(Corteza).GetProperty("PuntoSobreElSello",flags);
    var owner=typeof(EncounterController).GetProperty("AmenazaNocturna",flags);
    var volume=enc.GetComponent<BoxCollider>();
    var cam=Camera.main;
    if(pair.Length!=2 || !cam || !cat) throw new InvalidOperationException("Faltan las dos defensas, cámara o gato");
    bool Place(Vector3 near)
    {
        if(!Physics.Raycast(near+Vector3.up*2,Vector3.down,out var hit,5f,~0,QueryTriggerInteraction.Ignore)) return false;
        var floor=hit.point + Vector3.up*.04f;
        if(hit.normal.y<.7f || hit.collider.GetComponentInParent<Corteza>() || !cat.IsSpaceFree(floor)) return false;
        cat.Teleport(floor,cat.transform.rotation);
        return true;
    }
    if(!Place(volume.transform.TransformPoint(volume.center))) throw new InvalidOperationException("Centro de combate sin apoyo libre");
    var ui=UnityEngine.Object.FindAnyObjectByType<HudView>().GetComponent<UIDocument>().rootVisualElement;
    var row=new VisualElement[2];
    var flag=new VisualElement[2];
    var checkedOn=new bool[2];
    var checkedOff=new bool[2];
    var pendingOff=new bool[2];
    var previousWarning=new bool[2];
    int badHud=0;
    bool VisibleUI(VisualElement element)
    {
        if(element==null || element.panel==null || element.worldBound.width<=0 || element.worldBound.height<=0) return false;
        for(var e=element;e!=null;e=e.parent)
            if(e.resolvedStyle.display==DisplayStyle.None || e.resolvedStyle.visibility==Visibility.Hidden || e.resolvedStyle.opacity<=.01f) return false;
        return ui.worldBound.Overlaps(element.worldBound);
    }
    void ReadHud()
    {
        bool both=true;
        string detail="";
        for(int i=0;i<2;i++)
        {
            var enemy=pair[i];
            bool warning=enemy.Current==Corteza.State.Windup;
            if(warning && !previousWarning[i]) {checkedOn[i]=false;checkedOff[i]=false;}
            if(!warning && previousWarning[i])
            {
                if(!checkedOn[i]) throw new InvalidOperationException("Aviso terminado sin verificar el banderín "+(i+1));
                pendingOff[i]=true;
            }
            previousWarning[i]=warning;
            row[i]??=ui.Q<VisualElement>("sujecion-"+(i+1));
            flag[i]??=row[i]?.Q<VisualElement>("aviso-corteza-"+(i+1));
            Vector3 anchor=(Vector3)head.GetValue(enemy)+cam.transform.up*.34f;
            var view=cam.WorldToViewportPoint(anchor);
            bool expected=enemy.isActiveAndEnabled && !enemy.IsDisarmed && view.z>0 && view.x>=0 && view.x<=1 && view.y>=0 && view.y<=1;
            if(expected && !warning)
            {
                var ray=cam.ViewportPointToRay(view);
                expected=!Physics.Linecast(ray.origin,anchor,out var hit,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore) ||
                    hit.transform.IsChildOf(enemy.transform);
            }
            bool shown=VisibleUI(row[i]), marked=VisibleUI(flag[i]);
            bool ok=row[i]!=null && flag[i]!=null && object.ReferenceEquals(flag[i].parent,row[i]) &&
                shown==expected && marked==(warning && expected);
            both &= ok;
            detail+=$" · fila{i+1}={shown}/{expected} banderín={marked} fase={enemy.Current}";
            if(ok && warning && marked && !checkedOn[i])
            {
                checkedOn[i]=true; Record("HUD · aviso visible "+(i+1)+" · frame="+Time.frameCount);
            }
            if(ok && pendingOff[i] && !warning && !marked)
            {
                checkedOff[i]=true;pendingOff[i]=false;Record("HUD · retirado "+(i+1)+" · frame="+Time.frameCount);
            }
        }
        badHud=both ? 0 : badHud+1;
        if(badHud>2) throw new InvalidOperationException("HUD desajustado durante tres fotogramas"+detail);
    }
    if(File.Exists(Path.Combine(dir,"fijo")))
    {
        float DistanceXZ(Vector3 p,Vector3 q) => Vector3.ProjectOnPlane(p-q,Vector3.up).magnitude;
        var fixedSpot=new Vector3(31.79f,.02f,-1.29f);
        var attackerSpot=new Vector3(30.31f,.08f,-1.30f);
        var guardSpot=new Vector3(30.99f,.08f,-1.30f);
        float limit=Time.realtimeSinceStartup+18f;
        while(!(enc.Current==EncounterController.State.Active && pair.All(e=>!e.Emerging && e.Current==Corteza.State.Approach)) &&
            Time.realtimeSinceStartup<limit) yield return new WaitForEndOfFrame();
        var acting=(Corteza)owner.GetValue(enc);
        if(!acting || !pair.All(e=>!e.Emerging && e.Current==Corteza.State.Approach))
            throw new InvalidOperationException("Falta una pareja activa y en aproximación");
        var guard=pair.Single(e=>e!=acting);
        int index=Array.IndexOf(pair,acting);
        int retries=enc.Retries;
        var first=acting.GetComponent<CharacterController>();
        var second=guard.GetComponent<CharacterController>();
        if(!first.enabled || !second.enabled) throw new InvalidOperationException("Una cápsula está desactivada");
        first.enabled=false;
        second.enabled=false;
        try
        {
            acting.transform.position=attackerSpot;
            guard.transform.position=guardSpot;
            cat.Teleport(fixedSpot,cat.transform.rotation);
        }
        finally {first.enabled=true;second.enabled=true;Physics.SyncTransforms();}
        Record($"Preparación única · gato={cat.transform.position} · atacante={acting.transform.position} · guardia={guard.transform.position}");
        bool stuck=false, escaped=false;
        float start=Time.time, stillSince=-1f;
        Vector3 origin=Vector3.zero,guardOrigin=Vector3.zero;
        limit=Time.realtimeSinceStartup+24f;
        while(Time.realtimeSinceStartup<limit)
        {
            yield return new WaitForEndOfFrame();
            if(enc.Retries!=retries || enc.Current!=EncounterController.State.Active || (Corteza)owner.GetValue(enc)!=acting)
                throw new InvalidOperationException("Derrota, salida del encuentro o cambio de atacante durante la prueba fija");
            ReadHud();
            if(!escaped && (DistanceXZ(cat.transform.position,fixedSpot)>.035f || Mathf.Abs(cat.transform.position.y-fixedSpot.y)>.12f))
                throw new InvalidOperationException("El gato se desplazó del punto fijo: "+cat.transform.position);
            if(acting.Current==Corteza.State.Windup && !escaped)
            {
                if(!stuck) throw new InvalidOperationException("Aviso directo sin observar antes el atasco");
                escaped=true;
                Record($"Sale del atasco · {Time.time-start:F2} s · distancia={DistanceXZ(acting.transform.position,cat.transform.position):F3} · gato={cat.transform.position} · atacante={acting.transform.position}");
            }
            if(escaped && checkedOn[index] && checkedOff[index] && badHud==0)
            {
                Record("FIN · misma atacante sale del atasco con gato quieto y retira su banderín");
                Finish(); yield break;
            }
            if(stuck || escaped) continue;
            bool geometry=acting.Current==Corteza.State.Approach && guard.Current==Corteza.State.Approach &&
                DistanceXZ(acting.transform.position,attackerSpot)<.20f && DistanceXZ(guard.transform.position,guardSpot)<.20f &&
                DistanceXZ(acting.transform.position,cat.transform.position)>1.30f &&
                DistanceXZ(acting.transform.position,guard.transform.position)<.78f;
            if(!geometry) {stillSince=-1;continue;}
            if(stillSince<0 || DistanceXZ(acting.transform.position,origin)>.04f || DistanceXZ(guard.transform.position,guardOrigin)>.04f)
            {
                stillSince=Time.time; origin=acting.transform.position; guardOrigin=guard.transform.position;
            }
            if(Time.time-stillSince>=.45f)
            {
                stuck=true; Record($"Atasco observado · {Time.time-stillSince:F2} s · gato={cat.transform.position} · atacante={acting.transform.position} · guardia={guard.transform.position}");
            }
        }
        throw new TimeoutException($"Turno fijo agotado · atasco={stuck} · salida={escaped} · gato={cat.transform.position} · atacante={acting.transform.position} · guardia={guard.transform.position}");
    }
    bool together=false, separated=false;
    void Capture(string name,Corteza acting,Vector3 delta)
    {
        var image=ScreenCapture.CaptureScreenshotAsTexture();
        if(!image) throw new IOException("Sin imagen de Game");
        try
        {
            File.WriteAllBytes(Path.Combine(dir,name+".png"),image.EncodeToPNG());
            Record($"Captura · {name}.png · frame={Time.frameCount} · {acting.name} · delta={delta} · {image.width}x{image.height}");
        }
        finally { UnityEngine.Object.Destroy(image); }
    }
    var captured=new HashSet<Corteza>();
    var passed=new HashSet<Corteza>();
    Corteza previous=null, waitingRelease=null;
    int consecutive=0, side=0;
    float nextBait=0f;
    int trial=0;
    float[] angles={0f,45f,-45f,85f,-85f};
    bool sampled=false; float nearest=float.PositiveInfinity;
    float end=Time.realtimeSinceStartup+85;
    while(Time.realtimeSinceStartup<end)
    {
        yield return new WaitForEndOfFrame();
        if(enc.Current!=EncounterController.State.Active) {previous=null; consecutive=0; waitingRelease=null; continue;}
        var active=(Corteza)owner.GetValue(enc);
        if(!active) continue;
        ReadHud();
        var other=pair.Single(e=>e!=active);
        var seal=enc.transform.Find("Señales de la defensa del porche/Sello de la Corteza que avanza");
        if(!seal || !seal.gameObject.activeInHierarchy) continue;
        var diamond=seal.Find("Rombo");
        var link=seal.Find("Trazo hacia la atacante");
        if(!link || !diamond) throw new InvalidOperationException("Falta la variante de legibilidad");
        if(waitingRelease && (waitingRelease!=active || active.Current!=Corteza.State.Windup))
        {
            if(link.gameObject.activeInHierarchy || diamond.localPosition.sqrMagnitude>.0001f)
                throw new InvalidOperationException("El indicador persiste al terminar el aviso");
            passed.Add(waitingRelease);
            Record("OK · aviso y retirada · "+waitingRelease.name+" #"+waitingRelease.GetEntityId());
            waitingRelease=null;
            
        }
        if(passed.Count==2 && separated && together && checkedOff.All(value=>value) && badHud==0)
        {
            Record("FIN · ambos turnos y sus banderines comprobados"); Finish(); yield break;
        }
        if(active!=previous || active.Current!=Corteza.State.Windup) {consecutive=0;side=0;}
        if(active!=previous) trial=0;
        if(active!=previous || (active.Current==Corteza.State.Approach && Time.time>=nextBait))
        {
            // Atraer a la atacante hacia el flanco en guardia. Solo se recoloca al gato.
            var away=Vector3.ProjectOnPlane(other.transform.position-active.transform.position,Vector3.up).normalized;
            bool placed=false;
            for(int j=0;j<angles.Length;j++)
            {
                float angle=angles[(trial+j)%angles.Length];
                var baitDirection=Quaternion.Euler(0,angle,0)*away;
                var spot=separated ? other.transform.position+baitDirection*1.35f : active.transform.position-baitDirection*1.1f;
                if(Place(spot)) {placed=true; break;}
            }
            nextBait=Time.time+5f;
            trial++;
            Record("Turno · "+active.name+" #"+active.GetEntityId()+" · señuelo colocado="+placed+" · gato="+cat.transform.position+" · atacante="+active.transform.position+" · guardia="+other.transform.position);
        }
        if(active!=previous || active.Current!=Corteza.State.Windup) sampled=false;
        previous=active;
        if(active.Current!=Corteza.State.Windup) continue;
        var a=(Vector3)head.GetValue(active);
        var b=(Vector3)head.GetValue(other);
        var delta=cam.transform.InverseTransformDirection(a-b);
        float ratio=Mathf.Max(Mathf.Abs(delta.x)/.72f,Mathf.Abs(delta.y)/.55f);
        if(!sampled || ratio<nearest-.1f)
        {
            Record("Medida de aviso · "+active.name+" · separación cámara="+delta+" · proporción del umbral="+ratio.ToString("F2")+" · gato="+cat.transform.position+" · guardia="+other.transform.position);
            nearest=Mathf.Min(nearest,ratio); sampled=true;
        }
        bool near=Mathf.Abs(delta.x)<=.72f && Mathf.Abs(delta.y)<=.55f;
        if(!near && !link.gameObject.activeInHierarchy)
        {
            if(diamond.localPosition.sqrMagnitude>.0001f || Vector3.Distance(diamond.position,a)>.025f)
                throw new InvalidOperationException("El rombo separado no está centrado");
            bool Visible(Vector3 world) { var v=cam.WorldToViewportPoint(world); return v.z>0 && v.x>0 && v.x<1 && v.y>0 && v.y<1; }
            if(!separated && Visible(a) && Visible(b)) {Capture("aviso-separado",active,delta); separated=true;}
            continue;
        }
        if(!link.gameObject.activeInHierarchy || Vector3.Distance(seal.position,a)>.025f)
            throw new InvalidOperationException("Trazo ausente o sobre otra cabeza: "+delta);
        var offset=diamond.localPosition;
        int now=offset.x<0?-1:1;
        if((side!=0 && side!=now) || Mathf.Abs(Mathf.Abs(offset.x)-.34f)>.01f || Mathf.Abs(offset.y-.42f)>.01f)
            throw new InvalidOperationException("Posición o lado inestable: "+offset);
        if(consecutive==0 && !near) continue;
        if(consecutive==0 && now!=(delta.x<0?-1:1)) throw new InvalidOperationException("Rombo hacia la otra defensa");
        var stroke=link.Find("Trazo").GetComponent<LineRenderer>();
        Vector3 start=stroke.transform.TransformPoint(stroke.GetPosition(0));
        Vector3 tip=stroke.transform.TransformPoint(stroke.GetPosition(1));
        if(!stroke.enabled || stroke.positionCount!=2 || Vector3.Distance(start,a)>.025f ||
            Vector3.Distance(tip,diamond.TransformPoint(Vector3.down*.14f))>.025f)
            throw new InvalidOperationException("El trazo renderizado no une la atacante con el rombo");
        var point=cam.WorldToViewportPoint(diamond.position);
        if(point.z<=0 || point.x<=0 || point.x>=1 || point.y<=0 || point.y>=1)
            throw new InvalidOperationException("Rombo fuera de cámara");
        if(near && captured.Add(active))
        {
            Capture(together ? "aviso-junto-relevo" : "aviso-junto",active,delta);
            together=true;
        }
        side=now;
        if(++consecutive==2)
        {
            Record("Solapamiento · "+active.name+" #"+active.GetEntityId()+" · delta cámara="+delta+" · rombo="+offset+" · pantalla="+cam.WorldToScreenPoint(diamond.position));
            waitingRelease=active;
        }
    }
    throw new TimeoutException("Sin observar aviso solapado y retirada en las dos guardianas. Turnos comprobados="+passed.Count+"; estado="+enc.Current);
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
    pad = InputSystem.AddDevice<Gamepad>("Lectura del porche");
    SceneManager.sceneLoaded += onLoad;
    EditorApplication.playModeStateChanged += onExit;
    if (!SaveSystem.LoadFile(Seed(), "Valdara", db)) throw new InvalidOperationException("No pudo cargarse la semilla");
}
catch { Finish(); throw; }
return dir;
