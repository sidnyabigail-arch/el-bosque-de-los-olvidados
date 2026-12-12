using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ElBosque.Cameras;
using ElBosque.Combat;
using ElBosque.Core;
using ElBosque.Dialogue;
using ElBosque.Interaction;
using ElBosque.Mission;
using ElBosque.Player;
using ElBosque.UI;
using ElBosque.Regions.Archive;
using UnityEngine;
using UnityEngine.SceneManagement;

[assembly: UnityEngine.Scripting.AlwaysLinkAssembly]
public sealed class ObservadorDeCampana : MonoBehaviour
{
    [Serializable]
    public class Contacto { public string id,name; public bool ready; public float x,y,z,distance; }
    [Serializable]
    public class Rival { public string name,state,pattern; public float x,y,z,distance,stateTime; public int hearts; }
    [Serializable]
    public class Aviso { public string patron; public Vector3 origen, rumbo; public float hastaImpacto; }
    [Serializable]
    public class Grieta { public Vector3 inicio,fin; }
    [Serializable]
    public class Frame
    {
        public int tick,hearts,maxHearts,selected;
        public float x,y,z,yaw,cameraYaw,targetX,targetZ;
        public string scene,mode,context,targetId,target,availability,reason,objective,guideTarget,speaker,line;
        public bool combat,cutscene,dialogue,locked;
        public string[] choices;
        public bool lateObserver=true, climbing, tied, fightingSeal, breach, cut, arena;
        public int step, knots;
        public Vector3 footing, falseFooting, knot, seal, center, support;
        public bool hasSupport, brokenSupport;
        public string zone, place;
        public int bookTab=-1;
        public bool recoveringName, houseWindow, houseCups, restored, ended, doorOpen;
        public Vector3 across;
        public bool tracks,escortCross,cellar;
        public List<Aviso> avisos=new List<Aviso>();
        public List<Grieta> grietas=new List<Grieta>();
        public Vector3[] photoPath,shopPath;
        public Vector3[] pipes;
        public string archiveAction;
        public Vector3 escortPoint;
        public int escortStep;
        public bool escorting;
        public List<Contacto> contacts = new List<Contacto>();
        public List<Rival> enemies = new List<Rival>();
    }

    static readonly Type guideType = typeof(CatMotor).Assembly.GetType("ElBosque.Mission.ValdaraGuide");
    static readonly System.Reflection.MethodInfo guideCurrent = guideType?.GetMethod("Current");
    static readonly System.Reflection.FieldInfo guideText = guideType?.GetField("Text");
    static readonly System.Reflection.FieldInfo guideTarget = guideType?.GetField("Target");
    string destination;
    float nextWrite,nextSearch;
    CatMotor cat;
    PlayerInputReader input;
    Interactor interact;
    CameraDirector view;
    DialogueRunner talk;
    Health health;
    VillageCrisis crisis;
    VillageCrisisConduit[] conduits=Array.Empty<VillageCrisisConduit>();
    ArchiveExpedition archive;
    NotebookView book;
    HeartClearing[] clearings=Array.Empty<HeartClearing>();
    AtaquesConservador[] attacks=Array.Empty<AtaquesConservador>();
    EmbateConservador charge;
    MeshRenderer[] cracks=Array.Empty<MeshRenderer>();
    MaterialPropertyBlock properties;
    static readonly System.Reflection.FieldInfo warningMark=typeof(AtaquesConservador).GetField("grupo",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
    static readonly System.Reflection.FieldInfo rushDirection=typeof(EmbateConservador).GetField("direccion",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
    EnsayoConservador keeper;
    SelloDelConservador seal;
    Corteza[] rivals = Array.Empty<Corteza>();
    Interactable[] stations = Array.Empty<Interactable>();

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Open()
    {
        var destination = Environment.GetEnvironmentVariable("BOSQUE_OBSERVAR_RUTA");
        if (string.IsNullOrWhiteSpace(destination) || !Path.IsPathRooted(destination)) return;
        var watcher = new GameObject("Observador local de pruebas").AddComponent<ObservadorDeCampana>();
        watcher.destination = destination;
        DontDestroyOnLoad(watcher.gameObject);
    }

    static string Id(IInteractable item)
    {
        return item is PersistentInteractable persistent ? persistent.PersistentId :
            item is Component component ? component.name : "";
    }

    static readonly (string flag,string id)[] sequence=new (string flag,string id)[]{
            (ArchiveExpedition.ReturnMarked,"fijar_regreso"),(ArchiveExpedition.ShortcutOpen,"abrir_atajo"),
            (ArchiveExpedition.ToMarket,"atajo_mercado"),(ArchiveExpedition.ToTerrace,"atajo_terraza"),
            (ArchiveExpedition.LatchRead,"reparar_entrada"),(ArchiveExpedition.FeedRestored,"derivacion_refugio"),
            (ArchiveExpedition.Door,"reparar_entrada"),(ArchiveExpedition.Food,"leer_entregas"),
            (ArchiveExpedition.NewWitness,"vivencia_pip_elio"),(ArchiveExpedition.Ribbon,"cinta_salida"),
            (ArchiveExpedition.FamilyAtWell,"escort"),(ArchiveExpedition.Rescued,"cinta"),
            (ArchiveExpedition.Emulsion,"foto_emulsion"),(ArchiveExpedition.Cut,"cortar_foto"),
            (ArchiveExpedition.Photo,"foto_contrastada"),(ArchiveExpedition.Evacuation,"archivo_evacuacion"),
            (ArchiveExpedition.Repair,"archivo_reparacion"),(ArchiveExpedition.Goodbye,"archivo_despedida"),
            (ArchiveExpedition.Order,"orden_retencion"),(ArchiveExpedition.Tool,"reparar_mordaza"),
            (ArchiveExpedition.Nara,"oir_registro"),(ArchiveExpedition.Inserted(0),"colocar_testimonio_memoria"),
            (ArchiveExpedition.Inserted(1),"colocar_testimonio_cambio"),(ArchiveExpedition.Inserted(2),"colocar_testimonio_despedida"),
            (ArchiveExpedition.Read,"filtro_identificado"),(ArchiveExpedition.ReaderReady,"copia_asamblea")
        };
    static string NextArchive()
    {
        foreach(var row in sequence)if(!ArchiveExpedition.Has(row.flag))return row.id;
        return "desde_pozo";
    }

    void LateUpdate()
    {
        float now = Time.realtimeSinceStartup;
        if (now < nextWrite) return;
        nextWrite = now + .12f;
        if (now >= nextSearch)
        {
            nextSearch = now + 2f;
            cat = FindAnyObjectByType<CatMotor>();
            view = Camera.main ? Camera.main.GetComponent<CameraDirector>() : null;
            talk = FindAnyObjectByType<DialogueRunner>();
            if (cat)
            {
                input = cat.GetComponent<PlayerInputReader>();
                interact = cat.GetComponent<Interactor>();
                health = cat.GetComponent<Health>();
                stations = FindObjectsByType<Interactable>();
                rivals = FindObjectsByType<Corteza>();
                crisis=FindAnyObjectByType<VillageCrisis>();
                conduits=FindObjectsByType<VillageCrisisConduit>();
                archive=FindAnyObjectByType<ArchiveExpedition>();
                book=FindAnyObjectByType<NotebookView>();
                clearings=FindObjectsByType<HeartClearing>();
                keeper = FindObjectsByType<EnsayoConservador>().FirstOrDefault(k=>k.Campana);
                attacks=keeper?FindObjectsByType<AtaquesConservador>():Array.Empty<AtaquesConservador>();
                charge=keeper?keeper.GetComponentInChildren<EmbateConservador>(true):null;
                cracks=charge?charge.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.name=="Grieta candente del Embate").ToArray():Array.Empty<MeshRenderer>();
                properties??=new MaterialPropertyBlock();
                seal = keeper ? keeper.GetComponentInChildren<SelloDelConservador>(true) : null;
            }
        }
        var frame = new Frame {
            scene = SceneManager.GetActiveScene().name, tick = Time.frameCount,
            cameraYaw = Camera.main ? Camera.main.transform.eulerAngles.y : 0,
            context = input ? input.Context.ToString() : "", mode = view ? view.Target.ToString() : "",
            combat = view && view.CombatActive, cutscene = Cutscene.AnyPlaying, locked = cat && cat.IsLocked,
            dialogue = talk && talk.IsRunning, speaker = talk ? talk.Speaker : "", line = talk ? talk.CurrentLine?.text : "",
            selected = talk && talk.ShowingChoices ? talk.Selected : -1,
            choices = talk && talk.ShowingChoices ? talk.Choices.Select(item=>item.text).ToArray() : Array.Empty<string>(),
            objective = Notebook.Objective, hearts = health ? health.Current : 0, maxHearts = health ? health.Max : 0
        };
        if (cat)
        {
            if(frame.scene=="Subbosque" && archive) {
                frame.archiveAction=NextArchive();
                var house=archive.PhotoHouse;
                if(house)frame.photoPath=new[]{house.TransformPoint(2.65f,.05f,-.85f),house.TransformPoint(1.95f,.05f,-.85f),
                    house.TransformPoint(.65f,.05f,-.85f),house.TransformPoint(-.24f,.05f,.08f)};
                var shop=archive.Workshop;
                if(shop)frame.shopPath=new[]{shop.TransformPoint(-.018f,.04f,-2.08f),shop.TransformPoint(-.018f,.04f,-1.12f),shop.TransformPoint(-.018f,.04f,-.22f)};
                if(frame.archiveAction=="escort") {
                    int i=archive.EscortStep+1;
                    if(i>=0 && i<archive.EscortSupports.Length){
                        frame.escorting=true;frame.escortStep=i;frame.escortPoint=archive.EscortSupports[i].position;
                        frame.escortCross=i==4;
                    }
                }
            }
            frame.cellar=crisis && crisis.InCellar;
            if(frame.cellar)frame.pipes=conduits.Where(c=>c).Select(c=>c.transform.position).ToArray();
            if(book && book.IsOpen){frame.place=book.OpenPlaceName;frame.bookTab=book.Tab;}
            frame.recoveringName=GameState.Reached(VillageCrisis.DayFault) && !GameState.Reached(VillageCrisis.RestoredName);
            frame.houseWindow=GameState.Reached(HeartJourney.Window);frame.houseCups=GameState.Reached(HeartJourney.Cups);
            frame.restored=GameState.Reached(HeartJourney.Restored);frame.ended=GameState.Reached(HeartJourney.Ended);
            foreach(var c in clearings) {
                if(!c)continue;
                if(c.Active){var pipe=c.Conductor;frame.arena=true;frame.hasSupport=true;frame.brokenSupport=pipe.ConductoRoto;
                    frame.support=pipe.ConductoRoto?pipe.PuntoDePulso:pipe.PuntoDeGolpe;}
                if(c.ShowingTracks){var marker=c.GetComponentsInChildren<HeartStation>().First(i=>i.Action==HeartAction.Defences);
                    var axis=Vector3.ProjectOnPlane(marker.transform.position-c.Conductor.transform.position,Vector3.up).normalized;
                    frame.tracks=true;frame.across=marker.transform.position+Vector3.Cross(Vector3.up,axis)*2.05f;}
            }
            frame.zone = view && view.Zone ? view.Zone.ZoneId : "";
            if(keeper && keeper.Estado==EnsayoConservador.Fase.Defensa) {
                frame.arena=true;
                frame.center=keeper.transform.position;
                frame.fightingSeal=keeper.DueloDelSello;
                frame.breach=keeper.BrechaAbierta;
                foreach(var a in attacks) {
                    if(!a || !a.Ocupado || a.Estado==AtaquesConservador.Fase.Retirada)continue;
                    var mark=warningMark?.GetValue(a) as Transform;
                    if(mark)frame.avisos.Add(new Aviso{patron=a.Actual.ToString(),origen=mark.position,rumbo=mark.forward,hastaImpacto=a.Estado==AtaquesConservador.Fase.Aviso?a.DuracionAviso-a.Tiempo:0});
                }
                if(charge && charge.Ocupado && !charge.EnCarrera && rushDirection?.GetValue(charge) is Vector3 rush)
                    frame.avisos.Add(new Aviso{patron="Embate",origen=charge.transform.position,rumbo=rush,hastaImpacto=EmbateConservador.Aviso(2)-charge.Tiempo});
                foreach(var r in cracks) {
                    if(!r || !r.enabled)continue;
                    r.GetPropertyBlock(properties);
                    float near=Mathf.Max(0,properties.GetFloat("_Cierre"));
                    float far=Mathf.Min(properties.GetFloat("_Longitud"),properties.GetFloat("_Frente")+.9f);
                    if(far>=near)frame.grietas.Add(new Grieta{inicio=r.transform.TransformPoint(0,0,near),fin=r.transform.TransformPoint(0,0,far)});
                }
                frame.knots=keeper.LigadurasRotas;
                if(seal){frame.seal=seal.transform.position;frame.cut=seal.Cortado;}
                var support=keeper.SoporteMarcado;
                if(support && !support.Restaurado) {
                    frame.hasSupport=true;frame.brokenSupport=support.ConductoRoto;
                    frame.support=frame.brokenSupport?support.PuntoDePulso:support.PuntoDeGolpe;
                }
                var steps=keeper.Pasos;
                if(steps && steps.Activo) {
                    frame.climbing=true;frame.step=steps.Tramo;frame.tied=steps.TieneNudo;
                    frame.footing=steps.Pie(true);frame.falseFooting=steps.Pie(false);
                    if(frame.tied)frame.knot=steps.PuntoDeNudo;
                }
            }
            var p=cat.transform.position;
            frame.x=p.x; frame.y=p.y; frame.z=p.z; frame.yaw=cat.transform.eulerAngles.y;
            var current=interact ? interact.Current : null;
            if (current != null)
            {
                frame.targetId=Id(current); frame.target=current.Prompt;
                frame.targetX=current.InteractionPoint.x; frame.targetZ=current.InteractionPoint.z;
                frame.availability=interact.CurrentAvailability.ToString(); frame.reason=interact.BlockedReason;
            }
            if (frame.scene=="Valdara" && guideCurrent!=null) {
                var g=guideCurrent.Invoke(null,new object[]{frame.combat,false,false,p});
                frame.guideTarget=guideTarget?.GetValue(g) as string;
                var message=guideText?.GetValue(g) as string;
                if(!string.IsNullOrEmpty(message)) frame.objective=message;
            }
            foreach(var item in stations)
            {
                if(!item || !item.isActiveAndEnabled) continue;
                var pos=item.InteractionPoint;
                float d=Vector3.Distance(p,pos);
                string id=Id(item);
                if(id=="valdara.casa.puerta" && item is Door door)frame.doorOpen=door.IsOpen;
                bool campaign=id.StartsWith("corazon.final.") || id.StartsWith("valdara.final.") ||
                    id.StartsWith("subbosque.") || id.StartsWith("valdara.crisis.") || id=="valdara.casa.puerta";
                if(d>16f && !campaign && id!=frame.guideTarget) continue;
                frame.contacts.Add(new Contacto {id=id,ready=interact && item.GetAvailability(interact,out _)==Availability.Ready,name=item.name,x=pos.x,y=pos.y,z=pos.z,distance=d});
            }
            foreach(var enemy in rivals)
            {
                if(!enemy || !enemy.isActiveAndEnabled)continue;
                var pos=enemy.transform.position;
                float d=Vector3.Distance(p,pos);
                if(d>24f)continue;
                frame.enemies.Add(new Rival{name=enemy.name,state=enemy.Current.ToString(),pattern=enemy.CurrentPattern.ToString(),
                    x=pos.x,y=pos.y,z=pos.z,distance=d,stateTime=enemy.StateTime,hearts=enemy.Health ? enemy.Health.Current : 0});
            }
        }
        try
        {
            string tmp=destination+".tmp";
            File.WriteAllText(tmp,JsonUtility.ToJson(frame));
            if(File.Exists(destination))File.Replace(tmp,destination,null);else File.Move(tmp,destination);
        }
        catch(IOException e) { Debug.LogWarning(e.Message); enabled=false; }
        catch(UnauthorizedAccessException e) { Debug.LogWarning(e.Message); enabled=false; }
    }
}
